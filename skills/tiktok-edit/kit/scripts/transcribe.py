"""Gỡ băng: đồng bộ file, nhận diện từng từ, đánh dấu khoảng lặng và chỗ nói vấp.

  python scripts/transcribe.py                     # tiếng Việt lẫn thuật ngữ Anh, model large-v3
  python scripts/transcribe.py --model medium      # nhanh hơn, kém chính xác hơn
  python scripts/transcribe.py --engine parakeet   # video thuần tiếng Anh, rất nhanh
"""
import argparse, re, time
import numpy as np
from common import *
from media import ingest, scene_at, voice_path

FILLER = {"ờ", "ờm", "ừm", "ừ", "ơ", "à", "ờ", "ừa", "hờ", "ưm", "um", "uh", "uhm", "umm", "erm", "hmm"}
GAP = 0.4   # khoảng lặng dài hơn mức này thì cắt

def whisper(path, model, lang):
    from faster_whisper import WhisperModel
    g = (KIT / "glossary.txt").read_text().strip()
    m = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=max(4, (os.cpu_count() or 8) - 2))
    segs, info = m.transcribe(read_audio(path, 16000), language=None if lang == "auto" else lang, word_timestamps=True, beam_size=5,
                              vad_filter=True, vad_parameters=dict(min_silence_duration_ms=400, speech_pad_ms=200),
                              condition_on_previous_text=False, hotwords=g[:600],
                              initial_prompt="Ờ, à, ừm, mình đang nói về " + ", ".join(g.split(", ")[:14]) + ".")
    for s in segs:
        ws = []
        for w in s.words or []:
            if not w.word.strip(): continue
            if ws and not w.word.startswith(" "): ws[-1]["w"] += w.word.strip(); ws[-1]["e"] = float(w.end); continue   # "70" + "%" là một từ
            ws.append(dict(w=w.word.strip(), s=float(w.start), e=float(w.end), p=round(float(w.probability), 2)))
        yield ws

def parakeet(path):
    from parakeet_mlx import from_pretrained
    tmp = WORK / "tmp_parakeet.wav"; run([FFMPEG, "-v", "error", "-y", "-i", path, "-vn", "-ac", "1", "-ar", "16000", tmp])
    r = from_pretrained("mlx-community/parakeet-tdt-0.6b-v3").transcribe(str(tmp)); tmp.unlink()
    for s in r.sentences:
        ws = []
        for t in s.tokens:   # token là mảnh từ, dấu cách ở đầu là từ mới
            if t.text.startswith(" ") or not ws: ws.append(dict(w=t.text.strip(), s=float(t.start), e=float(t.end), p=1.0))
            else: ws[-1]["w"] += t.text; ws[-1]["e"] = float(t.end)
        yield [w for w in ws if w["w"]]

norm = lambda w: re.sub(r"[^\w]", "", w.lower())

def silences(x, sr=16000, win=.02):
    """Khoảng lặng thật sự, đo bằng năng lượng âm thanh so với nền phòng."""
    h = int(sr * win); db = 20 * np.log10(np.sqrt(np.mean(x[:len(x) // h * h].reshape(-1, h) ** 2, 1)) + 1e-6)
    floor, loud = np.percentile(db, 8), np.percentile(db, 90); th = min(floor + max(8, (loud - floor) * .3), loud - 12)
    q = db < th; out = []; i = 0
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]: j += 1
            if (j - i) * win >= .3: out.append([round(i * win, 3), round(j * win, 3)])
            i = j
        else: i += 1
    return out

def mark(words):
    """Gợi ý chỗ cắt: tiếng đệm và cụm bị nói lặp. Từ láy (vd 'từ từ') chỉ ghi chú, không tự cắt."""
    n = [norm(w["w"]) for w in words]; cuts = []
    for i, w in enumerate(words):
        if n[i] in FILLER: w["cut"] = "đệm"
    i = 0
    while i < len(words):
        for k in range(6, 0, -1):
            if i + 2 * k <= len(words) and n[i:i + k] == n[i + k:i + 2 * k] and all(n[i:i + k]):
                if k >= 2 or words[i + 1]["s"] - words[i]["e"] > .25:
                    for j in range(i, i + k): words[j]["cut"] = "lặp"
                else: words[i]["note"] = "có thể là từ láy, hãy đọc lại"
                i += k - 1; break
        i += 1

def snap(words, sil):
    """Whisper hay đặt mốc từ lấn vào khoảng lặng. Kéo mốc về đúng chỗ có tiếng để cắt không sót 'ờ' hay mất chữ."""
    for a, b in zip(sil, sil[1:]):   # tiếng đệm đứng riêng giữa 2 khoảng lặng: lấy trọn cụm tiếng đó
        lo, hi = a[1], b[0]
        if hi - lo > 1.0: continue
        for i, w in enumerate(words):
            if norm(w["w"]) in FILLER and w["s"] < hi and w["e"] > a[0] + .05 and (i + 1 == len(words) or words[i + 1]["e"] > hi - .02):
                w["s"], w["e"] = lo, hi
                for x in words[i + 1:]:
                    if x["s"] >= b[1]: break
                    x["s"] = b[1]; x["e"] = max(x["e"], b[1] + .12)
                break
    for a, b in sil:
        for i, w in enumerate(words):
            if w["e"] <= a + .02 or w["s"] >= b - .02: continue
            pre, post = a - w["s"], w["e"] - b
            if pre >= .1 and pre >= post: w["e"] = a + .04
            else: w["s"] = b - .02; w["e"] = max(w["e"], b + .1)
    for x, y in zip(words, words[1:]):   # giữ thứ tự, mỗi từ ít nhất 60ms
        if y["s"] < x["e"]:
            if y["e"] - x["s"] < .12: y["e"] = x["s"] + .16
            m = min(max(x["e"], x["s"] + .06), y["e"] - .06); x["e"] = y["s"] = m
    for w in words: w["s"], w["e"] = round(w["s"], 3), round(w["e"], 3)

def srt(segs):
    f = lambda t: f"{int(t//3600):02}:{int(t%3600//60):02}:{int(t%60):02},{int(round(t%1*1000))%1000:03}"
    return "\n".join(f"{i}\n{f(s['start'])} --> {f(s['end'])}\n{s['text']}\n" for i, s in enumerate(segs, 1))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="large-v3"); ap.add_argument("--lang", default="vi")
    ap.add_argument("--engine", default="whisper", choices=["whisper", "parakeet"]); ap.add_argument("--sync-only", action="store_true"); ap.add_argument("--no-denoise", action="store_true")
    a = ap.parse_args()
    # Video mới thì cất hồ sơ video cũ, không trộn plan của hai video
    now = sorted(sig(p) for p in INPUT.iterdir() if p.suffix.lower() in VIDEO_EXT | AUDIO_EXT); mark_ = WORK / "input_sig.json"
    if mark_.exists() and load(mark_) != now and (WORK / "plan.json").exists():
        d = WORK / "archive" / time.strftime("%Y%m%d-%H%M%S"); d.mkdir(parents=True)
        for n in ("plan.json", "build.json", "transcript.json", "transcript_index.txt", "captions.ass", "qc.json"):
            if (WORK / n).exists(): (WORK / n).rename(d / n)
        for q in [WORK / "delivered", *OUT.glob("tiktok_*"), WORK / "thumb.json", WORK / "thumb_art.svg", WORK / "thumbnail.jpg"]:   # video trước chưa chốt: cất riêng để bản giao của video mới không đè mất
            if q.exists(): shutil.move(q, d / q.name)
        (WORK / "ban_thu.mp4").unlink(missing_ok=True)
        print("Có video nguồn mới, đã cất hồ sơ video trước vào", rel(d))
    save(mark_, now)
    print("Đọc và đồng bộ file:"); ing = ingest(not a.no_denoise)
    if a.sync_only: raise SystemExit(0)
    segs, sil = [], []
    for sc in ing["scenes"]:
        f = voice_path(sc["sources"][sc["master"]]); t = time.time()   # giọng đã lọc tạp âm
        print(f"Gỡ băng {f.name} ...", flush=True)
        if a.engine == "parakeet" and not (IS_MAC and __import__("platform").machine() == "arm64"): a.engine, a.lang = "whisper", "en"   # Windows, Mac chip Intel: dùng Whisper tiếng Anh
        for ws in (parakeet(f) if a.engine == "parakeet" else whisper(f, a.model, a.lang)):
            if not ws: continue
            for w in ws: w["s"] = round(w["s"] + sc["t0"], 3); w["e"] = round(w["e"] + sc["t0"], 3)
            segs.append(dict(scene=sc["id"], start=ws[0]["s"], end=ws[-1]["e"], text=" ".join(w["w"] for w in ws), words=ws))
        sil += [[round(x + sc["t0"], 3), round(y + sc["t0"], 3)] for x, y in silences(read_audio(f, 16000))]
        print(f"  xong sau {time.time()-t:.0f}s cho {sc['duration']:.0f}s video")
    words = [w for s in segs for w in s["words"]]
    for i, w in enumerate(words): w["i"] = i
    snap(words, sil); mark(words)
    for s in segs: s["start"], s["end"] = s["words"][0]["s"], s["words"][-1]["e"]
    gaps = [dict(start=x["e"], end=y["s"], dur=round(y["s"] - x["e"], 2)) for x, y in zip(words, words[1:]) if y["s"] - x["e"] > GAP]
    for g in gaps:   # trống lời nhưng vẫn có tiếng: thường là "ờ", hơi thở, hoặc từ bị bỏ sót
        q = sum(max(0, min(g["end"], b) - max(g["start"], s)) for s, b in sil); g["kind"] = "lặng" if q > .6 * g["dur"] else "có tiếng, nghe lại"
    save(WORK / "transcript.json", dict(engine=a.engine, model=a.model, segments=segs, silences=sil, gaps=gaps))
    (WORK / "transcript.srt").write_text(srt(segs))
    # Bản đọc nhanh cho Claude: số thứ tự từ + chỗ ngắt
    L = []
    for s in segs:
        L.append(f"[{s['start']:.2f}-{s['end']:.2f}] " + " ".join(f"{w['i']}:{w['w']}" + (f"<{w['cut']}>" if w.get("cut") else "") + ("<?>" if w["p"] < .4 else "") for w in s["words"]))
    (WORK / "transcript_index.txt").write_text("\n".join(L))
    print(f"{len(words)} từ, {sum('cut' in w for w in words)} từ nên cắt, {len(gaps)} khoảng ngắt > {GAP}s")
    print("Đã ghi workspace/transcript.json, transcript.srt, transcript_index.txt")
