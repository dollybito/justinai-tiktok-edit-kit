"""Tìm file trong input_raw, phân vai (mặt / màn hình / tiếng rời) và khớp sóng âm."""
import sys
import numpy as np
from common import *

HINT = {"screen": ("screen", "cap", "manhinh", "man_hinh", "man-hinh", "demo", "recording", "record"),
        "face": ("face", "mat", "cam", "talking", "selfie", "img_")}

_det = None
def detector():
    global _det
    if _det is None:
        import mediapipe as mp
        from mediapipe.tasks.python import vision, BaseOptions
        _det = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(
            base_options=BaseOptions(model_asset_path=str(ROOT / "assets/models/blaze_face_short_range.tflite")),
            min_detection_confidence=0.5))
    return _det

def faces(rgb):
    """Trả về [(tâm x, tâm y, rộng, cao)] theo tỉ lệ 0-1, mặt lớn nhất trước."""
    import mediapipe as mp
    h, w = rgb.shape[:2]
    r = detector().detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
    b = [((d.bounding_box.origin_x + d.bounding_box.width / 2) / w, (d.bounding_box.origin_y + d.bounding_box.height / 2) / h,
          d.bounding_box.width / w, d.bounding_box.height / h) for d in r.detections]
    return sorted(b, key=lambda x: -x[2] * x[3])

def frames(path, fps, start=0.0, dur=None, long_side=640):
    """Đọc khung hình cỡ nhỏ để phân tích."""
    i = probe(path); s = long_side / max(i["width"], i["height"])
    w, h = int(i["width"] * s) // 2 * 2, int(i["height"] * s) // 2 * 2
    cmd = [FFMPEG, "-v", "fatal", "-ss", f"{start:.4f}", "-i", str(path)]
    if dur: cmd += ["-t", f"{dur:.4f}"]
    cmd += ["-an", "-vf", f"fps={fps},scale={w}:{h}", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = w * h * 3
    while len(b := p.stdout.read(n)) == n:
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    p.stdout.close(); p.wait()

def classify(path, info):
    name = path.stem.lower()
    for role, keys in HINT.items():
        if any(k in name for k in keys): return role, "theo tên file"
    d = info["duration"]; hit = []
    for t in np.linspace(d * .08, d * .9, 8):
        f = next(frames(path, 1, t, 1.5), None)
        if f is not None:
            b = faces(f); hit.append(bool(b) and b[0][3] > 0.12)
    return ("face" if np.mean(hit or [0]) >= .5 else "screen"), "theo khuôn mặt trong hình"

def _feat(x, sr):
    """Độ to theo từng 1ms, bỏ xu hướng chậm: chịu được 2 micro khác nhau."""
    from scipy.signal import butter, sosfiltfilt
    x = sosfiltfilt(butter(3, [150, 3400], "band", fs=sr, output="sos"), x)
    hop = sr // 1000
    e = np.log(np.sqrt(np.mean(x[:len(x) // hop * hop].reshape(-1, hop) ** 2, 1)) + 1e-4)
    k = np.ones(200) / 200
    e = e - np.convolve(e, k, "same")
    return (e - e.mean()) / (e.std() + 1e-9)

def xcorr(a, b, sr=8000):
    """offset sao cho: thời gian trong b = thời gian trong a + offset. Kèm độ tin cậy."""
    from scipy.signal import correlate
    A, B = _feat(a, sr), _feat(b, sr)
    c = correlate(B, A, mode="full", method="fft")
    lag = np.arange(-len(A) + 1, len(B))
    ov = np.minimum(len(A), len(B) - lag) - np.maximum(0, -lag)   # độ dài phần trùng nhau
    c = np.where(ov > 2000, c / np.maximum(ov, 1) * np.minimum(1, ov / 8000), 0)
    i = int(np.argmax(c)); pk = c[i]
    m = np.abs(lag - lag[i]) > 300
    second = c[m].max() if m.any() else 1e-9
    y = c[max(0, i - 1):i + 2]
    frac = 0 if len(y) < 3 or (y[0] - 2 * y[1] + y[2]) == 0 else .5 * (y[0] - y[2]) / (y[0] - 2 * y[1] + y[2])
    return (lag[i] + frac) / 1000, float(pk), float(pk / max(second, 1e-9))

def sync(master, other, log=print):
    a, b = read_audio(master, 8000), read_audio(other, 8000)
    if np.sqrt(np.mean(b ** 2)) < 1e-4: return None
    off, pk, ratio = xcorr(a, b)
    ok = pk > .25 and ratio > 1.5
    drift = None
    if ok:   # đo lại ở đầu và cuối đoạn chung để phát hiện trôi tiếng
        s0, s1 = max(0, -off), min(len(a) / 8000, len(b) / 8000 - off); span = min(20, (s1 - s0) / 2)
        if span >= 6:
            r = []
            for s in (s0, s1 - span):
                x = a[int(s * 8000):int((s + span) * 8000)]; y = b[int((s + off) * 8000):int((s + off + span) * 8000)]
                r.append(xcorr(x, y)[0])
            drift = r[1] - r[0]
    return dict(offset=round(off, 4), confidence=round(pk, 3), ratio=round(ratio, 2), ok=bool(ok), drift=None if drift is None else round(drift, 4))

# ---- Lọc tạp âm giọng nói chính (Bước 1, trước khi gỡ băng, cắt ghép và chèn SFX)
DENOISE = "highpass=f=80,afftdn=nr={nr}:nf={nf}:tn=1"
def _frames(x, sr):
    w = int(sr * .03); return 20 * np.log10(np.sqrt((x[:len(x) // w * w].reshape(-1, w) ** 2).mean(1)) + 1e-9)
def _lag(x, y):
    """Bản lọc trễ bao nhiêu mẫu so với bản gốc (afftdn trễ khoảng 25 ms)."""
    n = min(len(x), len(y), SR * 30); c = np.fft.irfft(np.fft.rfft(x[:n], 2 * n) * np.conj(np.fft.rfft(y[:n], 2 * n))); k = int(np.argmax(c))
    return k - 2 * n if k > n else k

def voice_path(src):
    """File giọng nói đã lọc tạp âm của một nguồn, khớp từng mẫu với hình; chưa có thì làm. Tắt lọc: trả về file gốc."""
    f = absp(src["file"]); dn = src.get("denoise")
    if not dn or not dn.get("on"): return f
    out = WORK / "clean" / f"{f.stem}_{sig(f)}_{dn['nr']}_{dn['nf']}.wav"
    if not out.exists():
        import soundfile as sf
        out.parent.mkdir(exist_ok=True); [p.unlink() for p in out.parent.glob(f"{f.stem}_*.wav")]   # bản lọc cũ của file này
        x = read_audio(f, SR); tmp = out.with_suffix(".tmp.wav")
        run([FFMPEG, "-v", "error", "-y", "-i", f, "-vn", "-ac", "1", "-ar", SR, "-af", DENOISE.format(**dn), "-c:a", "pcm_f32le", tmp])
        y, _ = sf.read(tmp, dtype="float32"); tmp.unlink(); L = _lag(x, y)
        y = np.concatenate([y[-L:], np.zeros(-L, np.float32)]) if L < 0 else np.concatenate([np.zeros(L, np.float32), y])   # bù độ trễ
        sf.write(out, np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)], SR, subtype="PCM_24")
    return out

def denoise(src, on=True):
    """Đo nền ồn ở chỗ lặng rồi chọn độ lọc: ồn nhiều lọc mạnh hơn. Tự kiểm: giọng không được nhỏ đi quá 2 dB, tiếng phải khớp hình."""
    name = Path(src["file"]).name
    if not on: src["denoise"] = dict(on=False); return f"  Lọc tạp âm {name}: tắt theo yêu cầu"
    x = read_audio(absp(src["file"]), SR); e = _frames(x, SR); q, sp = e < np.percentile(e, 15), e > np.percentile(e, 70)
    floor, voice = float(e[q].mean()), float(e[sp].mean()); snr = voice - floor
    if floor < -65 or snr > 45: src["denoise"] = dict(on=False, floor=round(floor, 1)); return f"  Lọc tạp âm {name}: nền đã sạch ({floor:.0f} dB), giữ nguyên"
    src["denoise"] = dn = dict(on=True, nr=12 if snr > 30 else 18 if snr > 20 else 25, nf=round(min(-20, max(-80, floor + 10))))
    y = read_audio(voice_path(src), SR); e1 = _frames(y, SR)[:len(e)]; m = len(e1)
    dn.update(floor=round(floor, 1), quiet_change=round(float(e1[q[:m]].mean()) - floor, 1), voice_change=round(float(e1[sp[:m]].mean()) - voice, 1), lag=_lag(x, y))
    msg = f"  Lọc tạp âm {name}: chỗ lặng bớt {-dn['quiet_change']:.1f} dB, giọng đổi {dn['voice_change']:+.1f} dB"
    if dn["lag"] or dn["voice_change"] < -2: dn["on"] = False; msg += ". CẢNH BÁO: bản lọc lệch hình hoặc làm nhỏ giọng, dùng tiếng gốc"
    return msg

def ingest(clean=True):
    # input_raw/source/ là hình và clip minh hoạ, đọc ở source.py
    files = sorted(p for p in INPUT.iterdir() if p.suffix.lower() in VIDEO_EXT | AUDIO_EXT and not p.name.startswith("."))
    if not files: raise SystemExit("Thư mục input_raw/ chưa có video. Hãy thả file quay vào đó.")
    items = []
    for p in files:
        i = probe(p)
        role, why = ("audio", "file tiếng rời") if not i["has_video"] else classify(p, i)
        items.append(dict(file=rel(p), role=role, why=why, **i)); print(f"  {p.name}: {role} ({why}), {i['duration']:.1f}s")
    rank = {"audio": 0, "face": 1, "screen": 2}
    items.sort(key=lambda x: (rank[x["role"]], x["file"]))
    left = [x for x in items if x["has_audio"]]; silent = [x for x in items if not x["has_audio"]]
    scenes, t0, warn, extra = [], 0.0, [], []
    while left:
        m = left.pop(0)
        if m["role"] == "screen" and m["why"] != "theo tên file" and scenes:   # không có mặt, không khớp tiếng: là clip minh hoạ
            extra.append(m["file"]); print(f"  {Path(m['file']).name}: không khớp tiếng với video chính, dùng làm source minh hoạ. Nếu file này có lời nói cần giữ thì thêm chữ 'cap' vào tên"); continue
        src = {m["role"]: dict(m, offset=0.0)}; rest = []
        for o in left:
            if o["role"] in src: rest.append(o); continue
            s = sync(absp(m["file"]), absp(o["file"]))
            if s and s["ok"]:
                src[o["role"]] = dict(o, **s); print(f"  Khớp {Path(o['file']).name} với {Path(m['file']).name}: lệch {s['offset']:+.3f}s, tin cậy {s['confidence']}, trôi {s['drift']}s")
                if s["drift"] and abs(s["drift"]) > 1 / FPS: warn.append(f"{o['file']} trôi tiếng {s['drift']*1000:.0f}ms từ đầu đến cuối")
            else: rest.append(o)
        left = rest
        scenes.append(dict(id=f"s{len(scenes)+1}", master=m["role"], sources=src, duration=m["duration"]))
    for o in silent:
        if o["why"] != "theo tên file": extra.append(o["file"]); print(f"  {Path(o['file']).name}: không có tiếng, dùng làm source minh hoạ"); continue
        warn.append(f"{o['file']} không có tiếng nên không khớp tự động được. Khi quay Cap hãy bật micro, hoặc cho biết giây bắt đầu khớp.")
        if len(scenes) == 1 and o["role"] not in scenes[0]["sources"]:
            scenes[0]["sources"][o["role"]] = dict(o, offset=0.0, ok=False)
    if not scenes: raise SystemExit("Chưa có file nào có tiếng nói. Cần ít nhất một video quay mặt hoặc một file thu âm lời đọc trong input_raw/.")
    # Nhiều cảnh không liên quan thì đặt nối tiếp trên một trục thời gian chung
    for s in scenes: s["t0"] = round(t0, 4); t0 += s["duration"]
    for s in scenes: print(denoise(s["sources"][s["master"]], clean))
    d = dict(scenes=scenes, duration=round(t0, 4), warnings=warn, extra=extra)
    save(WORK / "ingest.json", d)
    for x in warn: print("  CẢNH BÁO:", x)
    return d

def scene_at(ing, t):
    return next((s for s in reversed(ing["scenes"]) if t >= s["t0"] - 1e-6), ing["scenes"][0])

if __name__ == "__main__": ingest()
