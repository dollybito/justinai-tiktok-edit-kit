"""Cắt các đoạn demo từ bản quay màn hình ra workspace/demo/<tên>.mp4 (1080x1140, 30fps). Dùng cho MỌI video, đừng viết lại (Justin 31/12/2026).

  python scripts/demo_cut.py --check          # chỉ soát, không cắt
  python scripts/demo_cut.py [tên đoạn ...]    # soát, cắt, đếm lại khung, ra workspace/demo/sheet.jpg
workspace/demo/cuts.json:
{"src": {"r1": "workspace/demo/src/r1.mov", "ex": {"file": "input_raw/source/a.mp4", "credit": "Nguồn: Anthropic, YouTube"}},
 "clips": {"b_open": [{"src": "r1", "from": 0.3, "to": 1.4, "dur": 1.6, "box": [x, y, w], ...}]}}
box: góc trái trên và bề ngang vùng lấy, tỉ lệ 0-1 của bản quay (y được âm hoặc quá đáy: phần hở tự tô màu nền).
Tuỳ chọn: move [x,y,w] trôi êm tới khung khác trong 0,9 giây, bắt đầu ở giây move_at (mặc định 0.45); top, bot: phần trên/dưới tỉ lệ y đó tô màu nền; drop [[y0,y1]] bỏ khoảng trống; fast true: cho phép tua nhanh (đoạn gõ chữ, chờ máy).
Nhịp (Justin 31/12/2026 chê demo nhanh): mỗi hình ít nhất MIN giây, tua tối đa MAX lần. Sai nhịp hoặc khung lệch ra ngoài hình thì báo LỖI trước khi cắt."""
import sys, subprocess
import cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
from common import *

W, H, FPS_, HOLD, MIN, MAX = 1080, 1140, 30, .4, 1.5, 1.5   # HOLD: phần dư cuối đoạn, phòng khi cảnh dài hơn vài khung
D = WORK / "demo"

def info(f):
    v = cv2.VideoCapture(str(ROOT / f)); n, r, w, h = (v.get(k) for k in (7, 5, 3, 4)); return (int(w), int(h), n / r if r else 0)

def check(J, names):
    """Mọi lỗi được nêu tên đoạn và số khúc, trước khi tốn công cắt."""
    bad = []; I = {}
    for k, s in J["src"].items():
        f = s["file"] if isinstance(s, dict) else s
        if not (ROOT / f).exists(): bad.append(f"nguồn {k}: không có file {f}"); continue
        I[k] = (f, *info(f), s.get("credit") if isinstance(s, dict) else None)
    for n in names:
        for i, q in enumerate(J["clips"][n], 1):
            e = lambda t: bad.append(f"{n} khúc {i}: {t}")
            if q["src"] not in I: e(f"không có nguồn {q['src']}"); continue
            _, w, h, L, _ = I[q["src"]]
            if not 0 <= q["from"] < q["to"] <= L + .05: e(f"giây {q['from']} đến {q['to']} nằm ngoài bản quay dài {L:.1f}s"); continue
            if q["dur"] < MIN - .01: e(f"chỉ hiện {q['dur']}s, cần ít nhất {MIN}s")
            sp = (q["to"] - q["from"]) / q["dur"]
            if sp > MAX + .01 and not q.get("fast"): e(f"tua {sp:.1f} lần, tối đa {MAX}")
            for b in (q["box"], q.get("move")):
                if not b: continue
                x, y, bw = b; bh = bw * w * H / W / h; vis = min(1, y + bh) - max(0, y)
                if bw <= 0 or x < -.001 or x + bw > 1.001: e(f"khung ngang {x:.3f} đến {x + bw:.3f} lệch ra ngoài hình")
                if vis < .35 * bh: e(f"khung dọc {y:.3f} đến {y + bh:.3f} gần như không có hình")
    return bad, I

def ease(u): u = max(0, min(1, u)); return u * u * u * (10 - 15 * u + 6 * u * u)

def crop(im, c, q):
    h0, w0 = im.shape[:2]; x, y, bw = c
    if q.get("drop"): im = np.vstack([im[a:b] for a, b in zip([0] + [round(z[1] * h0) for z in q["drop"]], [round(z[0] * h0) for z in q["drop"]] + [h0])])
    if "top" in q: k = round(q["top"] * h0); im = im.copy(); im[:k] = np.median(im[k:k + 4], axis=(0, 1)).astype(np.uint8)
    if "bot" in q: im = im[:round(q["bot"] * h0)]
    h = im.shape[0]; cw = bw * w0; s = W / cw; X, Y = x * w0, y * h0
    x0, x1 = max(0, round(X)), min(w0, round(X + cw)); y0, y1 = max(0, round(Y)), min(h, round(Y + H / s))
    p = cv2.resize(im[y0:y1, x0:x1], (max(1, round((x1 - x0) * s)), max(1, round((y1 - y0) * s))), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LANCZOS4)
    a, b = max(0, round((y0 - Y) * s)), max(0, round((x0 - X) * s)); p = p[:H - a, :W - b]; ph, pw = p.shape[:2]   # luôn cắt vừa khung nên không thể lệch cỡ
    out = np.empty((H, W, 3), np.uint8); out[:] = np.median(p[-min(3, ph)], axis=0).astype(np.uint8)
    if a: out[:a] = np.median(p[:3], axis=(0, 1)).astype(np.uint8)
    if a + ph < H: out[a + ph:] = np.median(p[-4:], axis=(0, 1)).astype(np.uint8)
    out[a:a + ph, b:b + pw] = p
    for m, sl in ((0, slice(0, 9)), (-1, slice(-9, None))):   # hai mép trơn để phần nối ngoài khung không có vệt
        e = cv2.medianBlur(np.repeat(out[:, m].copy()[:, None], 3, 1), 81)[:, 1]; out[:, sl] = e[:, None]
    return out

def credit(im, text):
    f = ImageFont.truetype(next(str(p) for p in (ROOT / "assets").rglob("*") if p.suffix in (".ttf", ".otf") and "Jakarta" in p.name and "Italic" not in p.name), 27)
    try: f.set_variation_by_axes([600])
    except Exception: pass
    P = Image.fromarray(im[:, :, ::-1]).convert("RGBA"); L = Image.new("RGBA", P.size); d = ImageDraw.Draw(L); x0, y0, x1, y1 = d.textbbox((0, 0), text, font=f); w, h = x1 - x0, y1 - y0; X, Y = 64, H - 60 - h
    d.rounded_rectangle((X, Y, X + w + 32, Y + h + 20), 10, fill=(18, 17, 15, 165)); d.text((X + 16 - x0, Y + 10 - y0), text, font=f, fill=(255, 254, 251, 255)); return np.array(Image.alpha_composite(P, L).convert("RGB"))[:, :, ::-1]

def make(n, S, I):
    out = D / f"{n}.mp4"; tmp = D / f".{n}.tmp.mp4"; total = 0
    wr = subprocess.Popen([str(FFMPEG), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS_), "-i", "-", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", str(tmp)], stdin=subprocess.PIPE)
    for i, q in enumerate(S):
        f, w, h, _, cr = I[q["src"]]; M = round(q["dur"] * FPS_); N = M + (round(HOLD * FPS_) if i == len(S) - 1 else 0); L = q["to"] - q["from"]
        rd = subprocess.Popen([str(FFMPEG), "-v", "fatal", "-ss", str(q["from"]), "-t", f"{L + .2:.3f}", "-i", str(ROOT / f), "-an", "-vf", f"fps={FPS_},scale={w}:{h}:in_color_matrix=bt709", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
        k = -1; raw = im = None; key = None
        for j in range(N):
            want = round(min(1, j / max(1, M - 1)) * L * FPS_)
            while k < want:
                b = rd.stdout.read(w * h * 3)
                if len(b) < w * h * 3: break
                raw = np.frombuffer(b, np.uint8).reshape(h, w, 3); k += 1
            if raw is None: raise SystemExit(f"LỖI {n} khúc {i + 1}: không đọc được hình ở giây {q['from']}")
            u = ease((j / FPS_ - q.get('move_at', .45)) / .9) if q.get("move") else 0
            if key != (k, u): im = crop(raw, tuple(a + (b - a) * u for a, b in zip(q["box"], q.get("move") or q["box"])), q); im = credit(im, cr) if cr else im; key = (k, u)
            wr.stdin.write(np.ascontiguousarray(im).tobytes()); total += 1
        rd.kill()
    wr.stdin.close()
    if wr.wait() or (got := int(cv2.VideoCapture(str(tmp)).get(7))) != total: raise SystemExit(f"LỖI {n}: file ra thiếu khung")
    tmp.replace(out); return f"{n} {sum(q['dur'] for q in S):.2f}s {len(S)} hình"   # chỉ thay file cũ khi bản mới đủ khung

if __name__ == "__main__":
    J = load(D / "cuts.json"); names = [a for a in sys.argv[1:] if not a.startswith("--")] or list(J["clips"]); bad, I = check(J, names)
    if bad: print("\n".join("LỖI  " + x for x in bad)); raise SystemExit(1)
    if "--check" in sys.argv: print("Khung và nhịp demo đạt"); raise SystemExit
    with ThreadPoolExecutor(2) as ex: print("\n".join(ex.map(lambda n: make(n, J["clips"][n], I), names)))
    R = []
    for n in names:
        c = cv2.VideoCapture(str(D / f"{n}.mp4")); t = 0; row = []
        for q in J["clips"][n]:
            for z in (.15, .9):
                c.set(1, round((t + q["dur"] * z) * FPS_)); m = cv2.resize(c.read()[1], (360, 380), interpolation=3); cv2.putText(m, f"{n} {t + q['dur'] * z:.1f}", (8, 28), 0, .7, (0, 0, 255), 2); row.append(m)
            t += q["dur"]
        R += row
    while len(R) % 8: R.append(np.zeros((380, 360, 3), np.uint8))
    cv2.imwrite(str(D / "sheet.jpg"), np.vstack([np.hstack(R[i:i + 8]) for i in range(0, len(R), 8)])); print("Nhìn: workspace/demo/sheet.jpg")
