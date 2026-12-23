"""Thumbnail dọc 1080x1920 cho TikTok và YouTube Shorts. Dùng cùng Skill tiktok-thumbnail.

  python scripts/thumbnail.py pick [video]     # bảng ảnh để chọn: ảnh trong input_raw/thumbnail/ trước, rồi khung hình nét trong video
  python scripts/thumbnail.py make '{"image":3,"title":"Dòng 1|dòng 2"}'   # image: số trong bảng, đường dẫn ảnh, hoặc hình vẽ .svg 1080x1040
  python scripts/thumbnail.py deliver          # đạt rồi thì đưa vào output_final
Khoá khác của make: layout, zoom, x, y (dời ảnh), logo (đường dẫn logo khác). Lần sau chỉ đưa khoá muốn đổi, null để xoá.
"""
import re, sys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from common import *
import render_template as rt, source
from media import faces

TT, PICK, CFG, JPG, OWN = ROOT / "assets/thumbnail_templates", WORK / "thumb_pick", WORK / "thumb.json", WORK / "thumbnail.jpg", INPUT / "thumbnail"
# Đo trên ảnh chụp app ngày 21/12/2026: trang cá nhân cắt còn 3:4 ở giữa (y 240-1680), số lượt xem ở góc dưới bên trái
BOX = dict(x0=72, y0=290, x1=1008, y1=1645); VIEWS = (0, 1500, 560, 1680)

def face(im):
    s = 640 / max(im.shape[:2]); b = faces(cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)[..., ::-1])
    return max(b, key=lambda x: x[3])[:4] if b else None

def grab(file, t, need):
    import build as B
    r = B.Reader(absp(file), t, 1, need); im = r.read().copy(); r.close(); return im

def from_video(n, video=None):
    """n khung hình trải đều phần được giữ, mỗi khoảng lấy khung nét nhất."""
    import build as B
    T = []
    if video: d = probe(absp(video))["duration"]; T = [(k // 3, video, (k + .5) / (n * 3) * d) for k in range(n * 3)]
    elif (WORK / "plan.json").exists():
        P = B.Plan(load(WORK / "plan.json"))
        for k in range(n * 3):
            t = (k + .5) / (n * 3) * P.total; g = next((g for g in P.seg if g["f0"] / FPS <= t < (g["f0"] + g["n"]) / FPS), P.seg[-1])
            role = next((r for r in ("face", "screen") if B.scene_at(P.ing, g["start"])["sources"].get(r)), None)
            if role: o, t0 = B.src_info(P, g, role); T.append((k // 3, o["file"], t0 + t - g["f0"] / FPS))
    def one(x):
        im = grab(x[1], x[2], 540); f = face(im); c = im
        if f: h, w = im.shape[:2]; c = im[int(max(0, f[1] - f[3] / 2) * h):int((f[1] + f[3] / 2) * h), int(max(0, f[0] - f[2] / 2) * w):int((f[0] + f[2] / 2) * w)]
        return (cv2.Laplacian(cv2.resize(c, (200, 200)), cv2.CV_64F).var() + (1e6 if f else 0)) if c.size else 0, im, x
    with ThreadPoolExecutor(4) as ex: R = list(ex.map(one, T))
    return [max((r for r in R if r[2][0] == k), key=lambda r: r[0])[1:] for k in sorted({x[0] for x in T})]

def pick(video=None):
    shutil.rmtree(PICK, ignore_errors=True); PICK.mkdir(parents=True); L, C, R = [], [], []
    for p in sorted(OWN.glob("*")) if OWN.exists() else []:
        if source.is_image(p): L.append(dict(file=rel(p))); C.append(source.image(p))
    own = len(L)
    for im, x in from_video(6 if own else 12, video): L.append(dict(file=x[1], t=round(x[2], 3))); C.append(im)
    if not L: raise SystemExit("Chưa có ảnh hay video nào. Vẽ hình theo chủ đề, hoặc nhờ người dùng thả ảnh vào input_raw/thumbnail/")
    for k, im in enumerate(C, 1):
        s = min(300 / im.shape[1], 400 / im.shape[0]); im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); c = np.full((410, 310, 3), 24, np.uint8); c[:im.shape[0], :im.shape[1]] = im
        cv2.rectangle(c, (0, 0), (52, 40), (0, 0, 0), -1); cv2.putText(c, str(k), (6, 30), 0, 1, (27, 250, 197), 2, cv2.LINE_AA); R.append(c)
    while len(R) % 6: R.append(np.zeros_like(R[0]))
    cv2.imwrite(str(WORK / "thumb_sheet.jpg"), np.vstack([np.hstack(R[i:i + 6]) for i in range(0, len(R), 6)])); save(PICK / "list.json", L)
    print(f"{own} ảnh của người dùng, {len(L) - own} khung hình từ video. Nhìn workspace/thumb_sheet.jpg để chọn")

def make(q):
    c = load(CFG) if CFG.exists() else {}; c.update(q); [c.pop(k) for k in list(c) if c[k] is None]
    if isinstance(c.get("image"), int):
        L = load(PICK / "list.json") if (PICK / "list.json").exists() else []
        if not 1 <= c["image"] <= len(L): raise SystemExit("Chạy pick trước để có bảng ảnh, rồi chọn số")
        c["image"] = L[c["image"] - 1]
    if isinstance(c.get("image"), str): c["image"] = dict(file=c["image"])
    if not c.get("image") or not c.get("title"): raise SystemExit('Cần "image" và "title"')
    c.setdefault("layout", "video_frame"); src = TT / c["layout"]; f_ = absp(c["image"]["file"])   # mặc định khung hình từ video (Justin 22/12/2026); straight_edge, pixel_edge chỉ khi Justin bảo
    if not (src / "meta.json").exists(): raise SystemExit("Không có mẫu " + c["layout"])
    if not Path(f_).exists(): raise SystemExit(f"Không thấy file {c['image']['file']}")
    meta = load(src / "meta.json"); ih = meta["image_h"]; bad = []; d = WORK / "thumb_render"; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    for p in [*src.iterdir(), *(TPL / "_shared").iterdir()]:
        if p.is_file(): shutil.copy(p, d / p.name)
    rt.brand_files(d); v = {k: c[k] for k in c if k not in ("image", "layout", "zoom", "x", "y", "ok", "logo")}
    if c.get("logo"): shutil.copy(absp(c["logo"]), d / ("logo_own" + Path(c["logo"]).suffix)); v["logo"] = "logo_own" + Path(c["logo"]).suffix
    if str(f_).lower().endswith(".svg"): shutil.copy(f_, d / "art.svg"); v["photo"] = "art.svg"
    else:
        im = grab(f_, c["image"]["t"], 0) if "t" in c["image"] else source.image(f_); h, w = im.shape[:2]; f = face(im); fx, fy, fh = meta["face"]
        k = max(W / w, ih / h); s = max(k, min(fh * ih / (f[3] * h), k * 1.6) if f else k) * max(1, c.get("zoom", 1)); cx, cy = f[:2] if f else (.5, .5)
        tx = min(0, max(W - w * s, fx * W - cx * w * s + c.get("x", 0) * W)); ty = min(0, max(ih - h * s, (fy if f else .5) * ih - cy * h * s + c.get("y", 0) * ih))
        g = cv2.GaussianBlur(im, (0, 0), .35 / s) if s < 1 else im
        cv2.imwrite(str(d / "photo.png"), cv2.warpAffine(g, np.float32([[s, 0, tx], [0, s, ty]]), (W, ih), flags=cv2.INTER_LINEAR if s < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)); v["photo"] = "photo.png"
        if s > 2: bad.append("ảnh gốc quá nhỏ, phóng lên bị mờ")
        if c["layout"] == "video_frame" and c.get("place", "gap") == "gap" and "zone" not in c:
            # khoảng trống dài nhất giữa thẻ series và đỉnh đầu: không có điểm tối nào, chừa 40px mỗi bên
            gg = cv2.cvtColor(cv2.imread(str(d / "photo.png")), cv2.COLOR_BGR2GRAY); top = int(((f[1] - f[3] / 2) * h * s + ty) if f else 1100)
            busy = (gg[:top] < 120).sum(1) > 15; best = (0, 0); y = 240
            while y < top:
                if busy[y]: y += 1; continue
                e = y
                while e < top and not busy[e]: e += 1
                if e - y > best[1] - best[0]: best = (y, e)
                y = e
            if best[1] - best[0] < 200: bad.append("không đủ khoảng trống trên đầu cho câu hook: chọn khung khác hoặc place chest")
            v["zone"] = [best[0] + 40, best[1] - 40]
        if f:
            y0, y1 = (f[1] - f[3] / 2) * h * s + ty, (f[1] + f[3] / 2) * h * s + ty
            if y0 < 240 or y1 > ih - 180: bad.append("mặt bị cắt trên trang cá nhân: chỉnh y hoặc zoom")
    (d / "vars.js").write_text(f"window.VARS={json.dumps(v, ensure_ascii=False)};window.DUR=1;")
    pg = rt._page(); pg.goto((d / "index.html").as_uri()); pg.evaluate("document.fonts.ready.then(()=>1)"); size = pg.evaluate("window.fit()")
    if not pg.evaluate("Promise.all([...document.images].map(i=>i.decode().then(()=>1,()=>0))).then(a=>a.every(Boolean))"): raise SystemExit("Có hình hoặc logo không mở được")
    S = pg.evaluate("[...document.querySelectorAll('.safe')].map(e=>{const b=e.getBoundingClientRect();return [b.left,b.top,b.right,b.bottom]})")
    png = d / "out.png"; pg.screenshot(path=str(png)); rt.close_browser()
    out = cv2.imread(str(png)); cv2.imwrite(str(JPG), out, [cv2.IMWRITE_JPEG_QUALITY, 94, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    if any(b[0] < BOX["x0"] or b[1] < BOX["y0"] or b[2] > BOX["x1"] or b[3] > BOX["y1"] for b in S): bad.append("chữ hoặc logo ra ngoài phần trang cá nhân còn hiện")
    if any(b[0] < VIEWS[2] and b[3] > VIEWS[1] for b in S): bad.append("chữ hoặc logo nằm dưới số lượt xem")
    if any(a[3] > b[1] and a[1] < b[3] for a, b in zip(S, S[1:])): bad.append("chữ đè lên logo")
    if size < 84: bad.append(f"chữ nhỏ ({size}px): rút gọn tiêu đề hoặc chia dòng đều hơn")
    if JPG.stat().st_size > 2e6: bad.append("file quá 2 MB")
    c["ok"] = not bad; save(CFG, c)
    # ảnh xem lại: bản đầy đủ, và cỡ thật trên trang cá nhân có số lượt xem
    v1 = cv2.resize(out, (540, 960), interpolation=cv2.INTER_AREA); g = np.full((960, 460, 3), 24, np.uint8)
    for y, w in ((30, 390), (600, 204)):
        t = cv2.resize(out[240:1680], (w, w * 4 // 3), interpolation=cv2.INTER_AREA); k, b = w / 306, w * 4 // 3; q = lambda x, y_: (round(x * k), b - round(y_ * k))
        cv2.polylines(t, [np.array([q(17, 40), q(17, 15), q(40, 27.5)])], True, (255, 255, 255), max(1, round(2.4 * k)), cv2.LINE_AA); cv2.putText(t, "12.4K", q(52, 18), 0, .95 * k, (255, 255, 255), max(1, round(2.4 * k)), cv2.LINE_AA); g[y:y + b, 35:35 + w] = t
    cv2.imwrite(str(WORK / "thumb_check.jpg"), np.hstack([v1, g])); print("LỖI: " + "; ".join(bad) if bad else f"Thumbnail đạt, chữ {size}px. Nhìn workspace/thumb_check.jpg (bên phải: trên trang cá nhân)")

def deliver():
    if not JPG.exists() or not CFG.exists() or not load(CFG).get("ok"): raise SystemExit("Chưa có thumbnail đạt, chạy make trước")
    V = sorted(OUT.glob("tiktok_v*.mp4"), key=lambda p: p.stat().st_mtime); OUT.mkdir(exist_ok=True)
    f = OUT / (f"{V[-1].stem}_thumbnail.jpg" if V else "thumbnail.jpg"); shutil.copy(JPG, f); [p.unlink() for p in OUT.glob("tiktok_*_thumbnail.jpg") if p != f]; print("Đã giao:", rel(f))

if __name__ == "__main__":
    a = sys.argv[1:]; c = a[0] if a else ""
    if c == "pick": pick(a[1] if len(a) > 1 else None)
    elif c == "make" and len(a) > 1: make(json.loads(a[1]))
    elif c == "deliver": deliver()
    else: print(__doc__)
