"""Học chuyển động từ video mẫu trong assets/motion_refs/.

  python scripts/learn_motion.py mau.mp4                      # tổng quan: tìm các lúc có chuyển động
  python scripts/learn_motion.py mau.mp4 --start 1.2 --end 2.2 # soi kỹ một đoạn, ra từng khung hình
  python scripts/learn_motion.py --new ten_template           # tạo khung template mới để viết
  python scripts/learn_motion.py mau.mp4 --start 1.2 --end 2.2 --compare workspace/render/x/out.mov   # so mẫu và bản của mình
Kết quả ở workspace/motion/<tên>/: sheet_*.jpg để nhìn, analysis.json để lấy số."""
import argparse, shutil
import cv2, numpy as np
from common import *
REF = ROOT / "assets/motion_refs"

def grab(f, a, b, fps, w=None):
    i = probe(f); w = w or min(720, i["width"]); h = round(w * i["height"] / i["width"] / 2) * 2
    r = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{a:.4f}", "-i", str(f), "-t", f"{b-a:.4f}", "-vf", f"fps={fps},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, h, w, 3)

def sheet(F, t0, fps, out, cols=8, tw=230):
    T = []
    for k, f in enumerate(F):
        x = cv2.resize(f, (tw, round(f.shape[0] * tw / f.shape[1])), interpolation=cv2.INTER_AREA); cv2.rectangle(x, (0, 0), (84, 22), (0, 0, 0), -1); cv2.putText(x, f"{t0+k/fps:.2f}s", (4, 16), 0, .5, (30, 250, 197), 1, cv2.LINE_AA); T.append(x)
    while len(T) % cols: T.append(np.zeros_like(T[0]))
    cv2.imwrite(str(out), np.vstack([np.hstack(T[i:i + cols]) for i in range(0, len(T), cols)]))

def events(F, fps):
    """Các khoảng có chuyển động mạnh, tách khỏi phần đứng yên."""
    g = F[..., 1].astype(np.int16); d = np.array([0] + [np.abs(b - a).mean() for a, b in zip(g, g[1:])])
    th = max(.15, np.median(d) * 2.5, d.max() * .05); on = d > th; E = []; i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j + 1 < len(on) and on[j:min(len(on), j + 4)].any(): j += 1
            E.append((i, j, float(d[i:j + 1].max()))); i = j + 1
        else: i += 1
    return d, E

EASE = {f"power{n}.out": (lambda x, n=n: 1 - (1 - x) ** (n + 1)) for n in (1, 2, 3, 4)}
EASE["power2.inOut"] = lambda x: np.where(x < .5, 4 * x ** 3, 1 - (2 - 2 * x) ** 3 / 2); EASE["none"] = lambda x: x
for _c in np.arange(.8, 4.1, .3): EASE[f"back.out({_c:.1f})"] = lambda x, c=_c: 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def fit(t, v):
    """Tìm easing, lúc bắt đầu và thời lượng khớp nhất với đường đi đo được."""
    best = (1e9,); tol = 1e-9
    for D in np.arange(.1, 1.55, 1 / 30):
        for t0 in np.arange(t[0] - D * .6, t[0] + .05, 1 / 60):
            x = np.clip((t - t0) / D, 0, 1)
            for n, e in EASE.items():
                q = e(x); m, u = q - q.mean(), v - v.mean(); k = (m @ u) / (m @ m + tol); err = float(((u - k * m) ** 2).mean())
                if err < best[0] * .98: best = (err, n, D, t0, k, v.mean() - k * q.mean())
    err, n, D, t0, k, c = best
    return dict(gsap_ease=n, duration=round(float(D), 2), begins=round(float(t0), 3), distance=k, final=c + k, fit_error=round(float(np.sqrt(err) / (abs(k) + tol)), 4))

def curve(F, fps, s):
    """Theo dõi khối mới xuất hiện so với khung hình đầu, rồi khớp đường cong chuyển động."""
    base = F[0].astype(np.int16); H_, W_ = base.shape[:2]; k = 1080 / W_; R, T, AR = [], [], []
    for i, f in enumerate(F):
        m = cv2.morphologyEx((np.abs(f.astype(np.int16) - base).max(2) > 60).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5))); ys, xs = np.where(m)
        if len(ys) < 60: continue
        R.append([np.percentile(xs, 1), np.percentile(xs, 99), np.percentile(ys, 1), np.percentile(ys, 99)]); T.append(i / fps)
    if len(T) < 4: return dict(note="không thấy khối nào mới xuất hiện trong đoạn này, chọn --start ngay trước khi nó hiện")
    A, t = np.array(R) * k, np.array(T); H2 = H_ * k; fin = A[-1]; rg = np.ptp(A, 0)
    w, h = A[:, 1] - A[:, 0], A[:, 3] - A[:, 2]; grow = (np.ptp(w) > .12 * w[-1]) and (np.ptp(h) > .12 * h[-1]) and A[0, 2] > 8 and A[0, 3] < H2 - 8 and A[0, 0] > 8 and A[0, 1] < 1072
    if max(rg) < 14: return dict(property="opacity hoặc đổi màu, không dịch chuyển", first=round(s + t[0], 3), box_1080=[round(v) for v in (fin[0], fin[2], w[-1], h[-1])])
    if grow: name, v = "scale", w / w[-1]
    else:   # bám cạnh đi trước, vì cạnh kia có thể còn nằm ngoài khung hình
        c = int(np.argmax(rg)); name = "x" if c < 2 else "y"; c = (0 if A[0, 0] > fin[0] else 1) if c < 2 else (2 if A[0, 2] > fin[2] else 3); v = A[:, c]
    r = fit(t, v); d = r.pop("distance"); r["from"] = round(float(1 - d), 2) if name == "scale" else round(float(-d)); r["final"] = round(float(r["final"]), 2); r["begins"] = round(s + r["begins"], 3)
    return dict(property=name, **r, note="from: " + ("tỉ lệ lúc bắt đầu" if name == "scale" else "độ lệch px (khổ 1080) so với vị trí cuối"), box_1080=[round(float(x)) for x in (fin[0], fin[2], w[-1], h[-1])])

def look(f):
    """Màu chính, khung thẻ, bán kính bo góc và bóng đổ ở khung hình cuối."""
    k = 1080 / f.shape[1]; H_, W_ = f.shape[:2]; px = f.reshape(-1, 3).astype(np.float32); sm = px[:: max(1, len(px) // 20000)]; _, l, c = cv2.kmeans(sm, 6, None, (3, 20, 1.0), 2, cv2.KMEANS_PP_CENTERS); n = np.bincount(l.ravel(), minlength=6); B = []
    for i in np.argsort(-n):
        m = (np.abs(f.astype(np.float32) - c[i]).max(2) < 22).astype(np.uint8); q, lb, st, _ = cv2.connectedComponentsWithStats(m)
        for j in range(1, q):
            x, y, w, h, ar = st[j]
            if w * h < W_ * H_ * .01 or ar < .55 * w * h or w > .985 * W_: continue
            g = lb[y:y + h, x:x + w] == j; z = min(w, h) // 2; D = []
            for a in (g, g[:, ::-1], g[::-1], g[::-1, ::-1]): hit = np.where(np.array([a[u, u] for u in range(z)]))[0]; D.append(hit[0] if len(hit) else z)
            e = dict(box=[round(v * k) for v in (x, y, w, h)], color="#%02X%02X%02X" % tuple(int(v) for v in c[i][::-1]), radius=round(float(np.median(D)) * 3.414 * k))
            gy = f.mean(2); cx = x + w // 2; far = int(130 / k); dn, up = gy[y + h + 2:y + h + far, cx], gy[max(0, y - far):max(0, y - 2), cx][::-1]
            if len(dn) > 20 and len(up) > 20:
                ref = min(dn[-5:].mean(), 255); dd, du = ref - dn[:4].mean(), ref - up[:4].mean()
                if dd > 4: ext = lambda q_: int(np.argmax(ref - q_ < max(1.5, .05 * dd)) * k); e["shadow"] = dict(alpha_below=round(float(dd / ref), 2), alpha_above=round(float(max(0, du) / ref), 2), reach_below=ext(dn), reach_above=ext(up))
            B.append(e)
    return dict(colors=[f"#{int(c[i][2]):02X}{int(c[i][1]):02X}{int(c[i][0]):02X} {100*n[i]/n.sum():.0f}%" for i in np.argsort(-n)], cards_1080=sorted(B, key=lambda b: -b["box"][2] * b["box"][3])[:6])

SK = '''<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=1080,height=1920">
<link rel="stylesheet" href="brand_vars.css"><link rel="stylesheet" href="kit.css">
<style>.t{font-size:88px}</style></head><body>
<div id="root" data-composition-id="root" data-width="1080" data-height="1920" data-start="0" data-duration="3">
<div id="stage" class="zone"><div class="card" id="card"><div class="h t safe" id="t"></div></div></div></div>
<script src="vars.js"></script><script src="gsap.min.js"></script><script src="kit.js"></script>
<script>
const {V,D,$,$$}=KIT;
$("#t").innerHTML=KIT.lines(V.title);
KIT.run(tl=>{
  KIT.rise(tl,"#card",0,{y:70});
  KIT.cue(0,"appear","thẻ hiện");
});
</script></body></html>
'''

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("ref", nargs="?"); ap.add_argument("--start", type=float); ap.add_argument("--end", type=float); ap.add_argument("--new"); ap.add_argument("--compare"); a = ap.parse_args()
    if a.new:
        d = TPL / a.new
        if d.exists(): raise SystemExit(f"Template {a.new} đã có")
        d.mkdir(); (d / "index.html").write_text(SK); (d / "meta.json").write_text(json.dumps(dict(name=a.new, use="(điền: dùng khi nào)", captions="hide", vars=dict(title="Dòng 1|*nhấn mạnh*")), ensure_ascii=False)); print("Đã tạo", rel(d)); raise SystemExit
    L = [p for p in sorted(REF.iterdir()) if p.suffix.lower() in VIDEO_EXT | {".gif"}]
    if not a.ref: raise SystemExit("Video mẫu hiện có: " + (", ".join(p.name for p in L) or "chưa có, hãy thả vào assets/motion_refs/"))
    f = Path(a.ref) if Path(a.ref).exists() else REF / a.ref; i = probe(f); out = WORK / "motion" / f.stem; out.mkdir(parents=True, exist_ok=True); fps = min(60, round(i["fps"])) or 30
    s, e = a.start or 0, a.end or i["duration"]
    if a.start is None:
        F = grab(f, 0, min(e, 90), 15, 360); d, E = events(F, 15); sheet(F[:: max(1, len(F) // 40)], 0, 15 / max(1, len(F) // 40), out / "sheet_overview.jpg")
        print(f"{f.name}: {i['width']}x{i['height']}, {i['fps']:.0f}fps, {i['duration']:.1f}s. Xem {rel(out / 'sheet_overview.jpg')}")
        for x, y, p in E: print(f"  chuyển động {max(0, x/15-.1):.2f}s đến {y/15+.1:.2f}s, độ mạnh {p:.1f}")
        print("Soi kỹ từng đoạn bằng --start và --end"); raise SystemExit
    F = grab(f, s, min(e, s + 4), fps)
    if a.compare:
        M = grab(Path(a.compare), 0, e - s, fps, F.shape[2]); n = min(len(F), len(M), 24); q = np.linspace(0, min(len(F), len(M)) - 1, n).astype(int); hh = min(F.shape[1], M.shape[1])
        sheet([np.vstack([F[k][:hh], M[k][:hh]]) for k in q], 0, (n - 1) / max(.01, q[-1] / fps), out / "compare.jpg"); print("Hàng trên là mẫu, hàng dưới là bản của mình:", rel(out / "compare.jpg")); raise SystemExit
    sheet(F[:64], s, fps, out / "sheet_detail.jpg"); cv2.imwrite(str(out / "final.png"), F[-1]); r = dict(file=f.name, start=s, end=e, fps=fps, motion=curve(F, fps, s), look=look(F[-1])); save(out / "analysis.json", r)
    print(json.dumps(r, ensure_ascii=False, indent=1)); print("Xem", rel(out / "sheet_detail.jpg"), "và", rel(out / "final.png"))
