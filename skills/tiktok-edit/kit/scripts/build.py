"""Dựng video từ workspace/plan.json. Xem cấu trúc plan trong SKILL.md.

  python scripts/build.py            # ra workspace/ban_thu.mp4
  python scripts/build.py --still 3.5 8.2        # xem nhanh vài khung hình, không xuất cả video
"""
import argparse, re, sys, time
import cv2, numpy as np
from common import *
import zones
from media import scene_at, voice_path
import captions, joints, reframe, sfx, source, studio, transitions
import compose as cp
import render_template as rt
import world, opening

BG = tuple(int(COL["bg"][i:i + 2], 16) for i in (5, 3, 1))
HEAD_TOP, CHIN = int(os.environ.get("HEAD_TOP", 716)), 600   # đỉnh đầu người tách nền ở y 716, đầu tới cằm khoảng 600px: đủ to để khung quay phủ hết bề ngang, không mất tay (Justin 23/12/2026)
def person_fit(P, tk, iw, ih, t):
    """(phóng, x, y, vùng ghế) cố định cho cả lần quay, không bám theo mặt từng khung nên người không trôi. plan.person: [{from, x, top, chin, junk}] theo điểm ảnh gốc."""
    L = [q for q in P.p.get("person", []) if q["from"] <= t + .3]   # cảnh hay bắt đầu ngay trước chỗ đổi lần quay
    if L: q = max(L, key=lambda q: q["from"])
    else:   # chưa đo thì suy từ mặt: đỉnh đầu cao hơn tâm mặt khoảng 1,12 lần cỡ mặt
        A = np.array(tk["pts"]); x, y, h = np.median(A[:, 1]) * iw, np.median(A[:, 2]) * ih, np.median(A[:, 3]) * ih; q = dict(x=x, top=y - 1.12 * h, chin=y + .5 * h)
    if BAND: s = CHIN / (q["chin"] - q["top"]); return s, W / 2 - q["x"] * s, HEAD_TOP - q["top"] * s, None
    s = max(W / iw * 1.03, CHIN / (q["chin"] - q["top"]), min(W / iw * 1.07, (W / 2 - 44) / q["x"])); top = HEAD_TOP
    return s, min(0, max(W - iw * s, W / 2 - q["x"] * s)), max(top - q["top"] * s, H - ih * s), q.get("junk")
# Người nói nằm trong dải liền sát đáy, giữ nguyên nền lúc quay, cao 1/3 video (Justin 24/12/2026: không tách nền, không để khung lơ lửng giữa màn hình). PERSON=big: người tách nền cỡ lớn, chỉ để lấy khung hình thumbnail
BAND = None if os.environ.get("PERSON") == "big" else (1280, 640)   # y, cao: đúng 1/3 video (Justin 24/12/2026 tối, trước đó là 1450, 470)
if BAND: HEAD_TOP, CHIN = BAND[0] + 41, 456
SLIDE = .6   # giây dải người trượt lên, xuống
# Hình vẽ luôn vẽ trong khung chuẩn y 208 đến 1268. Lúc dựng tự thu và dời vào vùng không bị giao diện TikTok che: số lấy từ zones.py (Justin 24/12/2026)
LAY = zones.LAY if BAND else {}
def lay(P, o, at):
    """Phép dời của lớp phủ theo kiểu cảnh nó nằm trên."""
    f = round(at * FPS) + 1; v = next((g.get("view", "face") for g in P.seg if g["f0"] <= f < g["f0"] + g["n"]), None)
    if o["template"] == "step_band": return (1, 0, zones.BAND_DEMO - o.get("vars", {}).get("y", 700)) if BAND and v == "screenfull" else None   # dải bước chạy hết bề ngang, chỉ dời theo đáy màn hình demo
    return LAY.get(v) if o["template"] in ("draw", "series_title", "headline", "illus", "scene") else None
PANEL = (24, 290, 1032, 970)
SC_FY = 1010   # tâm mặt khi view = screencard: người đứng dưới thẻ màn hình và dải bước
SF_H = zones.DEMO_H   # view = screenfull: màn hình demo cao 1140, thu và dời theo zones.DEMO, không có người, dải bước nằm ngay dưới (Justin 22 và 24/12/2026)
SPLIT_S, SPLIT_F = (0, 285, W, 700), (0, 985, W, 935)   # view = split: màn hình trên, mặt dưới

captions_norm = lambda t: re.sub(r"[^\w%]", "", __import__("unicodedata").normalize("NFC", t).lower())

class Plan:
    def __init__(s, p):
        s.phys = bool(p.get("physics"))   # soát vật lý cảnh vẽ; video cũ không có cờ này thì dựng y như trước (Justin 02/01/2027)
        if s.phys: p = dict(p, overlays=[dict(o, vars=dict(o.get("vars", {}), physics=True)) if o["template"] == "draw" else o for o in p.get("overlays", [])])
        s.p = p; s.ing = load(WORK / "ingest.json"); s.tr = load(WORK / "transcript.json")
        s.words = [w for g in s.tr["segments"] for w in g["words"]]
        f = 0; s.seg = []; s.sp = float(p.get("speed", .98))   # tốc độ lời nói, mặc định 0.98 (Justin 24/12/2026), giữ cao độ
        r0 = r1 = 0   # đoạn nối liền nhau: làm tròn theo cả mạch, không cộng dồn sai số (Justin 29/12/2026: giọng bị khựng ở chỗ chuyển cảnh)
        for i, g in enumerate(p["segments"]):
            if not i or abs(p["segments"][i - 1]["end"] - g["start"]) > 1e-3: r0, r1 = g["start"], f
            n = max(1, r1 + round((g["end"] - r0) / s.sp * FPS) - f)
            s.seg.append(dict(g, i=i, f0=f, n=n)); f += n
        s.n = f; s.total = f / FPS; s.fix = {}
        for k, v in p.get("caption_fix", {}).items():   # khoá là số thứ tự từ, hoặc chính cụm từ nghe sai (sửa mọi chỗ)
            if str(k).isdigit(): s.fix[int(k)] = v; continue
            q = s._tok(k); hit = [i for i in range(len(s.words) - len(q) + 1) if [captions_norm(w["w"]) for w in s.words[i:i + len(q)]] == q]
            if not hit: raise SystemExit(f"caption_fix: không có '{k}' trong lời nói")
            for i in hit:
                tail = re.search(r"[.,?!:;]*$", s.words[i + len(q) - 1]["w"])[0]; nv = v.split(); nv = nv if len(nv) == len(q) else [v] + [""] * (len(q) - 1)
                last = max([j for j, x in enumerate(nv) if x], default=None)
                if last is not None and tail and not re.search(r"[.,?!:;]$", nv[last]): nv[last] += tail
                s.fix.update({i + j: x for j, x in enumerate(nv)})
    _tok = staticmethod(lambda t: [captions_norm(x) for x in t.split() if captions_norm(x)])
    def ref(s, x):
        """Số thứ tự từ, hoặc cụm từ trong lời nói. Cụm lặp lại thì ghi 'cụm#2'."""
        if isinstance(x, int): return x
        t, _, k = x.partition("#"); q = s._tok(t); k = int(k or 1)
        for fixed in (True, False):
            F = [(i, z) for i, w in enumerate(s.words) if not w.get("cut") and any(g["start"] <= (w["s"] + w["e"]) / 2 < g["end"] for g in s.seg) for z in s._tok(s.fix.get(i, w["w"]) if fixed else w["w"])]
            hit = [F[i][0] for i in range(len(F) - len(q) + 1) if [z for _, z in F[i:i + len(q)]] == q]
            if len(hit) >= k and q: return hit[k - 1]
        raise SystemExit(f"Không tìm thấy '{x}' trong lời nói của bản dựng. Chép đúng chữ trong danh sách đoạn")
    def out(s, t):
        """Thời gian gốc -> thời gian trong video đã cắt."""
        for g in s.seg:
            if g["start"] - 1e-6 <= t < g["end"]: return g["f0"] / FPS + (t - g["start"]) / s.sp
        nxt = [g for g in s.seg if g["start"] >= t]
        return nxt[0]["f0"] / FPS if nxt else s.total
    def when(s, o, key="at"):
        if key == "at" and "at_cut" in o:   # hiệu ứng chuyển cảnh: lúc che kín màn hình rơi đúng nhát cắt vào đoạn này
            if not 2 <= o["at_cut"] <= len(s.seg): raise SystemExit(f"at_cut phải từ 2 đến {len(s.seg)}")
            t = s.seg[o["at_cut"] - 1]["f0"] / FPS - load(TPL / o["template"] / "meta.json").get("cover", 0)
            if t < 0: raise SystemExit(f"'{o['template']}' dài quá, không đặt được ở nhát cắt vào đoạn {o['at_cut']}")
            return t
        if key in o: return o[key]
        if key + "_seg" in o: return s.seg[o[key + "_seg"] - 1]["f0"] / FPS   # bắt đầu đúng khung đầu của đoạn số này (khớp với màn hình trượt vào)
        if key + "_word" in o: return s.out(s.words[s.ref(o[key + "_word"])]["s"])
        if key + "_src" in o: return s.out(o[key + "_src"])

def src_info(P, g, role):
    sc = scene_at(P.ing, g["start"]); o = sc["sources"].get(role)
    if not o: raise SystemExit(f"Đoạn {g['i']} cần nguồn '{role}' nhưng cảnh {sc['id']} không có file này")
    return o, g["start"] - sc["t0"] + o.get("offset", 0)

class Reader:
    """Đọc đúng n khung hình 30fps bắt đầu từ giây start, đã chỉnh màu HDR nếu có."""
    def __init__(s, file, start, n, need, rate=1.0, grade=None):
        i = probe(file); k = min(1, need * 1.35 / min(i["width"], i["height"])) if need else 1
        s.w, s.h = round(i["width"] * k / 2) * 2, round(i["height"] * k / 2) * 2; s.n = n; s.last = None; s.got = 0
        vf = ([f"setpts=PTS/{rate:.5f}"] if rate != 1 else []) + [f"fps={FPS}", f"scale={s.w}:{s.h}:flags=bicubic" + ("" if i["transfer"] else ":in_color_matrix=bt709")]
        hdr = {"arib-std-b67": "hlg", "smpte2084": "pq"}.get(i["transfer"])
        if hdr: vf += ["format=rgb48le", f"lut3d=file='{hdr}_to_sdr.cube'"]
        if grade == "real": vf += [cp.VIGNETTE]   # màu da giữ đúng như lúc quay
        pad = max(0, -start)   # file bắt đầu trễ hơn: giữ khung đầu
        s.pad = round(pad * FPS); start = max(0, start)
        s.p = subprocess.Popen([FFMPEG, "-v", "fatal", "-ss", f"{start:.5f}", "-i", str(file), "-an", "-vf", ",".join(vf),
                                "-frames:v", str(n), "-pix_fmt", "bgr24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, cwd=ROOT / "assets/luts")
    def read(s):
        if s.pad and s.last is not None: s.pad -= 1; return s.last
        b = s.p.stdout.read(s.w * s.h * 3)
        if len(b) == s.w * s.h * 3: s.last = np.frombuffer(b, np.uint8).reshape(s.h, s.w, 3); s.got += 1
        if s.last is None: raise SystemExit("Nguồn video không có hình ở đoạn này")
        return s.last
    def close(s): s.p.stdout.close(); s.p.terminate(); s.p.wait()

class Still:
    """Hình tĩnh, dùng như một clip."""
    def __init__(s, file, need):
        im = source.image(file); k = min(1, need * 1.35 / min(im.shape[:2])); s.im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im
    def read(s): return s.im
    def close(s): pass

def place(dst, img, rect, cx, cy, zoom, ay=.5, fit="cover"):
    """Đặt ảnh vào khung rect sao cho điểm (cx,cy) của ảnh rơi vào giữa, có làm mịn dưới 1 pixel."""
    x, y, w, h = rect; ih, iw = img.shape[:2]
    s = (max if fit == "cover" else min)(w / iw, h / ih) * zoom
    def off(c, size, box, a):
        o = box * a - c * size * s
        return min(0, max(box - size * s, o)) if size * s >= box - .01 else (box - size * s) / 2
    M = np.float32([[s, 0, off(cx, iw, w, .5) + (s - 1) / 2], [0, s, off(cy, ih, h, ay) + (s - 1) / 2]])
    r = cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC if s > 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    dst[y:y + h, x:x + w] = r

def rounded(w, h, r=24):
    m = np.zeros((h, w), np.uint8); cv2.rectangle(m, (r, 0), (w - r, h), 255, -1); cv2.rectangle(m, (0, r), (w, h - r), 255, -1)
    for a, b in ((r, r), (w - r - 1, r), (r, h - r - 1), (w - r - 1, h - r - 1)): cv2.circle(m, (a, b), r, 255, -1, cv2.LINE_AA)
    return m[..., None].astype(np.float32) / 255

def logos():
    """Đổi logo SVG sang ảnh trong suốt, cả bản nền tối và nền sáng."""
    out = {}; L = BRAND["logo"]
    for k in ("on_dark", "on_light"):
        png = WORK / "render" / f"logo_{k}_{L['width']}.png"; svg = KIT / L[k]
        if not png.exists() or png.stat().st_mtime < svg.stat().st_mtime:
            png.parent.mkdir(parents=True, exist_ok=True); pg = rt._page()
            pg.set_content(f"<body style='margin:0;background:transparent'><img style='display:block;width:{L['width']}px' src='data:image/svg+xml;base64,{__import__('base64').b64encode(svg.read_bytes()).decode()}'>")
            pg.wait_for_function("document.images[0].complete"); pg.locator("img").screenshot(path=str(png), omit_background=True)
        out[k] = cv2.imread(str(png), cv2.IMREAD_UNCHANGED).astype(np.float32)
    return out

def zoom_at(g, i):
    """zoom: mức phóng. move: cut = vào thẳng, punch = trôi êm vào cận rồi chậm dần tới khi dừng, push = đẩy chậm suốt đoạn."""
    z = g.get("zoom", 1.0); m = g.get("move", "cut")
    if m == "punch": return 1 + (z - 1) * smooth(i / min(1.4 * FPS, max(1, g["n"] - 1)))
    if m == "push": return z * (1 + .06 * i / max(1, g["n"]))
    return z

def demo_frame(c, p, prev=None):
    """Đặt màn hình demo vào vùng an toàn. Phần hở phía trên và hai bên lấy đúng màu mép màn hình đang quay: trang trắng thì trắng, trang tối thì tối (Justin 24/12/2026)."""
    k, a, b = zones.DEMO; q = cv2.resize(p, (round(W * k), round(SF_H * k)), interpolation=cv2.INTER_AREA); h, w = q.shape[:2]
    col = np.median(q[2:10].reshape(-1, 3), 0)   # màu chiếm nhiều nhất ở mép trên
    if prev is not None and np.abs(col - prev).max() < 6: col = prev   # nhiễu nén nhỏ thì giữ nguyên, không để nền nhấp nháy
    c[:b] = col; c[b:b + h, :a] = np.median(q[:, 1:5], 1)[:, None]; c[b:b + h, a + w:] = np.median(q[:, -5:-1], 1)[:, None]; c[b:b + h, a:a + w] = q
    return col

def segment_frames(P, g, logo, only=None, behind=()):
    v = g.get("view", "face"); n = g["n"]; R = {}; sp = P.sp
    if v == "world":   # một thế giới liền, máy quay đi giữa các trạm (Justin 31/12/2026)
        if only is not None: yield world.one(P, g, only)
        else: yield from world.frames(P, g)
        return
    cut = v in ("cutout", "screencard")   # người đã tách nền, đặt trên nền thương hiệu
    if v in ("face", "split", "cutout", "screencard"): R["face"] = src_info(P, g, "face")
    if v in ("screen", "split"): R["screen"] = src_info(P, g, "screen")
    if v in ("broll", "screencard", "screenfull"): R["broll"] = (dict(file=g["broll"]), g.get("broll_start", 0)) if g.get("broll") else src_info(P, g, "screen")   # demo không ghi broll thì lấy màn hình Cap
    need = 1080 * max(1, g.get("zoom", 1)); rd = {}; rd_ = {}
    for k, (o, t) in R.items():
        if source.is_image(o["file"]): rd[k] = Still(absp(o["file"]), need)
        else: rd[k] = Reader(absp(o["file"]), t, n, 2400 if k == "broll" and v in ("screencard", "screenfull") else need, rate=sp * (g.get("broll_speed", 1) if k == "broll" else 1),
                             grade=("cut" if cut else "real") if k == "face" and v in ("face", "cutout", "screencard") else None)
    tk = {k: (reframe.track_face if k == "face" else reframe.track_screen)(o["file"]) for k, (o, _) in R.items() if k != "broll"}
    pick = mk = None; mask = rounded(PANEL[2], PANEL[3]); bgn = g.get("bg", "grid"); bgc = cp.bg_image(bgn) if bgn in cp.BGIMG and cut else cp.BGS.get(bgn, cp.BGS["ivory"])   # cảnh đồ hoạ toàn màn hình vẫn nền trơn
    ms = cp.Masker(f"{sig(absp(R['face'][0]['file']))}|{R['face'][1]:.4f}|{n}|{sp}") if cut else None
    nxt = next((x for x in P.seg if x["f0"] > g["f0"]), None)
    st = float(P.p.get("studio", 1)) if ms else 0; sr = studio.ref(studio.takes(R["face"][0]["file"]), R["face"][1]) if st else None   # màu studio ấm, đo riêng từng lần quay (Justin 27/12/2026)
    fade_out = cut and g.get("person_out", nxt is not None and nxt.get("view") == "card")
    prv = next((x for x in reversed(P.seg) if x["f0"] < g["f0"]), None); slide_in = cut and prv is not None and prv.get("view") == "card"
    for i in range(n):
        fr = {k: r.read() for k, r in rd.items()}
        if only is not None and i != only: continue
        c = np.empty((H, W, 3), np.uint8); c[:] = bgc if cut or v in ("card", "screenfull") else BG; z = zoom_at(g, i)
        if v == "screenfull":   # khung tĩnh theo keys, không trôi; chỉ phóng vừa đủ để chữ đọc được
            cx_, cy_, z_ = cp.card_state(g.get("keys", [[0, .5, .5, 1]]), i / FPS); p = np.empty((SF_H, W, 3), np.uint8)
            place(p, fr["broll"], (0, 0, W, SF_H), cx_, cy_, z_)
            rd_["edge"] = demo_frame(c, p, rd_.get("edge")); yield c; continue
        if cut:
            for L in behind:
                im = L.frame(g["f0"] + i)
                if im is not None: cp.blend(c, im)
            im = fr["face"]; ih, iw = im.shape[:2]; m = ms.get(i, im)
            if st: im = studio.grade(im, m, [float(reframe.at(tk["face"], R["face"][1] + i * sp / FPS, k)) for k in (1, 2)], sr, st)
            if i == 0 or "fit" not in rd_: rd_["fit"] = person_fit(P, tk["face"], iw, ih, R["face"][1])
            s_, x_, y_, junk = rd_["fit"]
            # demo (screencard): màn hình đúng tỉ lệ 3840x1990 ở trên (1080x560), dải bước ngay dưới, người đứng thấp hơn ở dưới (Justin 22/12/2026)
            # màn hình demo nằm SAU người: vẽ màn hình trước, người đè lên, không bao giờ che đầu (Justin 22/12/2026)
            if v == "screencard": cp.card(c, fr["broll"], g.get("keys", [[0, .5, .5, 1]]), i / FPS, g.get("card_in", False), g.get("card_rect"), g.get("card_drop"))
            # sang cảnh đồ hoạ toàn màn hình: người mờ dần và hạ nhẹ trong 0,6 giây cuối, không biến mất đột ngột (Justin 22/12/2026)
            al, dy = 1.0, 0
            if fade_out:
                u = smooth(min(1, (n - 1 - i) / (.6 * FPS))); al, dy = u, round(50 * (1 - u))
            if BAND and v == "cutout":   # trượt lên khi vào, trượt xuống khi sang cảnh đồ hoạ
                u = min(1.0 if not slide_in else smooth(min(1, (i + 1) / (SLIDE * FPS))), smooth(min(1, (n - 1 - i) / (SLIDE * FPS))) if fade_out else 1.0)
                cp.band(c, im, m, s_, x_, y_, *BAND, round(BAND[1] * (1 - u)), rd_); yield c; continue
            cp.person(c, im, m, s_, x_, y_ + dy + (g.get("card_push", 0) if v == "screencard" else 0), al, junk)
            yield c; continue
        if "face" in fr:
            t = R["face"][1] + i * sp / FPS; x, y, fh = (float(reframe.at(tk["face"], t, k)) for k in (1, 2, 3))
            if "face_xy" in g: x, y = g["face_xy"]
            rect = (0, 0, W, H) if v == "face" else SPLIT_F
            auto = float(np.clip(.19 / max(fh, .05), 1, 1.35)) if v == "face" else 1.0   # người ngồi xa thì phóng thêm
            place(c, fr["face"], rect, x, y, z * auto, ay=g.get("face_y", .40) if v == "face" else .50)
        if "screen" in fr:
            im = fr["screen"]; t = R["screen"][1] + i * sp / FPS; foc = g.get("focus")
            x, y = foc[:2] if foc else (float(reframe.at(tk["screen"], t, 1)), float(reframe.at(tk["screen"], t, 2)))
            sz = g.get("screen_zoom", 1.15) * (z if v == "screen" else 1)
            if im.shape[0] > im.shape[1] and v == "screen": place(c, im, (0, 0, W, H), .5, .5, z)   # Cap xuất sẵn khổ dọc
            elif v == "screen":
                if g.get("fit") == "wide": place(c, im, (0, 400, W, 608), .5, .5, 1)
                else:
                    p = np.empty((PANEL[3], PANEL[2], 3), np.uint8); place(p, im, (0, 0, PANEL[2], PANEL[3]), x, y, sz)
                    a, b, w, h = PANEL; c[b:b + h, a:a + w] = (p * mask + c[b:b + h, a:a + w] * (1 - mask)).astype(np.uint8)
            else: place(c, im, SPLIT_S, x, y, g.get("screen_zoom", 1.15))
        if "broll" in fr:
            im = fr["broll"]; x, y = g.get("focus", (.5, .5)); ih, iw = im.shape[:2]
            if "move" not in g and source.is_image(g["broll"]): z *= 1 + .06 * i / max(1, n)   # hình tĩnh thì đẩy chậm cho có chuyển động
            if g.get("fit", "wide" if iw > ih * .8 else "cover") == "wide":   # hình ngang: thấy trọn, nằm phía trên phụ đề
                h = min(970, round(1032 * ih / iw)); a, b, w = 24, 290 + (970 - h) // 2, min(1032, round(h * iw / ih)); a = (W - w) // 2
                p = np.empty((h, w, 3), np.uint8); place(p, im, (0, 0, w, h), x, y, z); m = rounded(w, h) if mk is None else mk; mk = m
                c[b:b + h, a:a + w] = (p * m + c[b:b + h, a:a + w] * (1 - m)).astype(np.uint8)
            else: place(c, im, (0, 0, W, H), x, y, z)
        if logo and v not in ("card", "broll"):   # không đè logo lên chữ của trang web
            L = BRAND["logo"]; x, y = L["x"], L["y"]; h, w = logo["on_dark"].shape[:2]; roi = c[y:y + h, x:x + w]
            if pick is None:
                pick = "on_light" if roi.mean() > 135 else "on_dark"; plate = v == "face"
            if plate: c[y - 22:y + h + 22, x:x + w + 48] = BG; x += 24   # trên mặt người: đặt logo trên mảng màu thương hiệu cho rõ
            a = logo["on_dark" if plate else pick]; roi = c[y:y + h, x:x + w]; k = a[..., 3:] / 255; c[y:y + h, x:x + w] = (a[..., :3] * k + roi * (1 - k)).astype(np.uint8)
        yield c
    if ms and only is None: ms.save(n)
    for r in rd.values(): r.close()

def masks(P, g):
    """Chỉ tách nền một đoạn rồi lưu lại."""
    o, t = src_info(P, g, "face"); ms = cp.Masker(f"{sig(absp(o['file']))}|{t:.4f}|{g['n']}|{P.sp}")
    if ms.cache is not None: return
    r = Reader(absp(o["file"]), t, g["n"], 1080, rate=P.sp)
    for i in range(g["n"]): ms.get(i, r.read())
    r.close(); ms.save(g["n"])

ISO = ROOT / ".tools/bin/voiceiso"
def isolate(raw, x, mix=90):
    """Tách giọng khỏi tiếng vang phòng bằng bộ lọc Voice Isolation có sẵn của macOS, bù độ trễ cho khớp môi. Không có thì giữ nguyên."""
    import soundfile as sf
    if not ISO.exists(): return raw
    out = WORK / "voice_iso.wav"; r = subprocess.run([str(ISO), str(raw), str(out), str(mix)], capture_output=True, text=True)
    if r.returncode or not out.exists(): print("  Bớt vang: không chạy được, giữ giọng đã lọc tạp âm"); return raw
    y, _ = sf.read(out, dtype="float32"); y = y if y.ndim == 1 else y.mean(1); N = min(len(x), SR * 30)
    c = np.fft.irfft(np.fft.rfft(x[:N], 2 * N) * np.conj(np.fft.rfft(y[:N], 2 * N))); k = int(np.argmax(np.abs(c))); L = k - 2 * N if k > N else k
    y = y[-L:] if L < 0 else np.concatenate([np.zeros(L, np.float32), y])
    sf.write(out, np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)], SR); return out

def voice(P):
    """Cắt ghép giọng nói chính xác tới từng mẫu âm thanh, rồi chuẩn hoá độ to."""
    sp = P.sp; x = np.zeros(round(P.n * SPF * sp) + SR, np.float32); cache = {}; k = 240
    runs = []   # các đoạn nối liền nhau trong cùng một file: chép tiếng một mạch, không hụt hay lặp ở chỗ chuyển cảnh
    for g in P.seg:
        q = runs[-1] if runs else None
        if q and abs(q["end"] - g["start"]) < 1e-3 and scene_at(P.ing, q["start"]) is scene_at(P.ing, g["start"]): q["end"] = g["end"]; q["n"] += g["n"]
        else: runs.append(dict(start=g["start"], end=g["end"], f0=g["f0"], n=g["n"]))
    for g in runs:
        sc = scene_at(P.ing, g["start"]); f = voice_path(sc["sources"][sc["master"]])   # giọng đã lọc tạp âm ở Bước 1
        if f not in cache: cache[f] = read_audio(f)
        a = round((g["start"] - sc["t0"]) * SR); s = cache[f][max(0, a):a + round(g["n"] * SPF * sp)].copy()
        if len(s) > 2 * k: s[:k] *= np.linspace(0, 1, k); s[-k:] *= np.linspace(1, 0, k)   # chỉ làm mờ mép ở chỗ thật sự cắt tiếng
        o = round(g["f0"] * SPF * sp); x[o:o + len(s)] = s
    for t in P.p.get("declick", []):   # gai tiếng "bụp" rất ngắn: giây trong video gốc, tự tìm đỉnh quanh đó rồi nối mượt 3 phần nghìn giây
        g = next((g for g in P.seg if g["start"] <= t < g["end"]), None)
        if g:
            c = round(g["f0"] * SPF * sp + (t - g["start"]) * SR); h = SR // 40; d = np.abs(np.diff(x[c - h:c + h], 2, prepend=0, append=0)); d[:4] = d[-4:] = 0; m = c - h + int(d.argmax()); r = SR // 650
            q = x[m - r:m + r + 1].copy(); x[m - r:m + r + 1] = q + (np.linspace(q[0], q[-1], len(q)) - q) * np.clip(np.hanning(len(q)) * 3, 0, 1)
    import soundfile as sf
    raw, out = WORK / "voice_raw.wav", WORK / "voice.wav"; sf.write(raw, x, SR)
    if P.p.get("isolate", True): raw = isolate(raw, x)   # bớt vang phòng (Justin 22/12/2026); video ghép từ join_takes.py đã tách vang sẵn thì "isolate": false
    x = x[:round(P.n * SPF * sp)]; tempo = f"atempo={sp:.4f}," if sp != 1 else ""
    chain = "highpass=f=70,acompressor=threshold=-24dB:ratio=2.5:attack=8:release=160"
    lufs = lambda p, c="anull": float(subprocess.run([FFMPEG, "-nostats", "-i", str(p), "-af", f"{c},ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Integrated loudness:")[1].split("I:")[1].split("LUFS")[0])
    gain = min(30, -18 - lufs(raw, chain))   # đo mono, phát stereo to hơn 3dB: ra khoảng -15 LUFS
    run([FFMPEG, "-v", "error", "-y", "-i", raw, "-af", f"{tempo}{chain},volume={gain:.2f}dB,alimiter=limit=0.6:level=false:latency=true", "-ar", SR, out])
    y, _ = sf.read(out, dtype="float32"); N = P.n * SPF; return np.pad(y, (0, max(0, N - len(y))))[:N]

CY_ = lambda g: captions.CY.get(g.get("view", "face"))
def hear(P, fx, vo):
    """Tiếng lúc khung mặt bung, thu có nghe được trên loa điện thoại không: chỉ tính âm trên 250 Hz."""
    for w in P.world:
        w["heard"] = []
        for t, k in w["swells"]:
            a = max(0, int((t - .3) * SR)); x = fx[a:a + int(.6 * SR)].mean(1); X = np.fft.rfft(x) * (np.fft.rfftfreq(len(x), 1 / SR) > 250); y = np.fft.irfft(X, len(x)); n = int(.05 * SR); w["heard"].append([t, k, round(float(20 * np.log10(np.sqrt((y[:len(y) // n * n].reshape(-1, n) ** 2).mean(1)).max() + 1e-9)), 1)])

def caption_file(P, ovs):
    # Từ nào còn nằm trong đoạn được giữ thì thành phụ đề
    cw = []; chg = []; brks = {P.ref(x) for x in P.p.get("caption_breaks", [])}; fix = P.fix
    for g in P.seg:
        md = world.captions(P, g) if g.get("view") == "world" else None
        if md: chg += [g["f0"] / FPS + t for t, _ in md[1:]]
        for i, w in enumerate(P.words):
            m = (w["s"] + w["e"]) / 2
            if g["start"] <= m < g["end"] and not w.get("cut") and fix.get(i, w["w"]):
                s = g["f0"] / FPS + max(0, w["s"] - g["start"]) / P.sp; e = g["f0"] / FPS + (min(g["end"], w["e"]) - g["start"]) / P.sp
                cw.append(dict(w=fix.get(i, w["w"]), brk=i in brks, s=s, e=e, view=g.get("view", "face"), hide=any(o["hide"] and o["at"] - .05 <= s < o["at"] + o["dur"] - .05 for o in ovs)))
                if md: q = [x for t, x in md if t <= s - g["f0"] / FPS + .12][-1]; cw[-1].update(mode=q[:2], hide=cw[-1]["hide"] or q[2])
    for a in cw:   # phụ đề phải tắt trước khi thẻ che chữ hiện ra
        turn = [y["f0"] / FPS - .015 for x, y in zip(P.seg, P.seg[1:]) if CY_(x) != CY_(y) and y["f0"] / FPS > a["s"]] + [t for t in chg if t > a["s"] + .12]; turn.sort()   # sang cảnh có chỗ đặt phụ đề khác thì tắt đúng lúc cắt
        a["limit"] = min([o["at"] for o in ovs if o["hide"] and o["at"] > a["s"]] + turn[:1] + [P.total])
    return captions.build(cw, P.p.get("keywords", []), WORK / "captions.ass", P.total)

def timing(P, o):
    """(giây hiện, dài bao lâu, có ẩn phụ đề không) của một hiệu ứng."""
    at = round(P.when(o) * FPS) / FPS; end = P.when(o, "to")
    meta = load(TPL / o["template"] / "meta.json"); n = o.get("dur") or ((end - at) if end else meta.get("dur", 3)); cap = meta.get("captions", "keep")
    if meta.get("kind") == "transition":   # mốc là giữa lúc chuyển; bám vào nhát cắt hoặc lúc thẻ hiện, tắt gần nhất
        c = round((at + meta["cover"] if "at_cut" in o else P.when(o)) * FPS); D = [g["f0"] for g in P.seg[1:]]
        for q in P.p.get("overlays", []):
            if load(TPL / q["template"] / "meta.json").get("kind") != "transition": x, y, _ = timing(P, q); D += [round(x * FPS), round((x + y) * FPS)]
        near = min(D, key=lambda x: abs(x - c), default=c); c = near if abs(near - c) <= 10 else c
        at = c / FPS - round(meta["cover"] * FPS) / FPS; n = round(meta["dur"] * FPS) / FPS
        if at < 0 or at + n > P.total: raise SystemExit(f"'{o['template']}' sát đầu hoặc cuối video quá, đổi chỗ khác")
    return at, min(n, P.total - at), o.get("captions", cap) == "hide"

def prepare(P, engine="auto"):
    """Render lớp phủ, phụ đề và danh sách cue âm thanh."""
    ovs, ev, warn = [], [], []; P.trans = []; P.behind = []; P.limbs = []; P.physics = []; P.world = []
    for g in P.seg:
        if g.get("view") != "world": continue
        I = world.info(P, g); a = g["f0"] / FPS; P.world.append(dict(seg=g["i"] + 1, note=I["note"], calm=I["calm"], unsafe=I["unsafe"], swells=[[round(a + t, 3), k] for t, k in I.get("swells", [])])); print(f"  đoạn {g['i']+1}: {I['note']}")
        warn += [f"đoạn {g['i']+1}: {x}" for x in I["calm"]] + ([f"đoạn {g['i']+1} có chữ ngoài vùng an toàn: {I['unsafe'][0]}"] if I["unsafe"] else [])
        if any(e["hard"] for e in I["limbs"]): P.limbs.append(f"đoạn {g['i']+1}: " + joints.text(I["limbs"], True)); warn.append(P.limbs[-1])
        P.physics += [f"đoạn {g['i']+1}: {x}" for x in I["physics"]]
        ev += [dict({k: v for k, v in c.items() if k != "t"}, id=f"w{g['i']+1}.{k+1}", t=a + c["t"]) for k, c in enumerate(I["cues"]) if a + c["t"] < P.total - .1]
    if old := [g["i"] + 1 for g in P.seg if g.get("view") in ("screen", "split", "screencard")]: warn.append(f"đoạn {old}: demo kiểu cũ, đổi view sang screenfull để cả màn hình nằm trong vùng an toàn (Justin 24/12/2026)")
    for g in P.seg:
        if g.get("view") == "broll":
            if not absp(g["broll"]).exists(): raise SystemExit(f"Đoạn {g['i'] + 1}: không thấy file {g['broll']}")
            if not source.is_image(g["broll"]) and (d := probe(absp(g["broll"]))["duration"] - g.get("broll_start", 0)) < g["n"] / FPS - .1: warn.append(f"đoạn {g['i'] + 1}: clip {Path(g['broll']).name} chỉ còn {d:.1f}s, hình sẽ đứng yên ở cuối")
    for j, o in enumerate(P.p.get("overlays", [])):
        at, dur, hide = timing(P, o); v = dict(o.get("vars", {}))
        if "times_word" in o: v["times"] = [round(max(0, P.out(P.words[P.ref(x)]["s"]) - at), 2) for x in o["times_word"]]   # mốc hiện từng món theo lời nói
        meta = load(TPL / o["template"] / "meta.json")
        if meta.get("kind") == "transition":
            w = transitions.Wipe(meta, round(at * FPS) + round(meta["cover"] * FPS), o["template"])
            if any(abs(q.f0 - w.f0) < w.n + 2 for q in P.trans): raise SystemExit("Hai chuyển cảnh sát nhau quá")
            P.trans.append(w); ev.append(dict(id=f"ov{j+1}.1", t=w.c / FPS, type="scene_cut", desc="chuyển cảnh " + o["template"])); print(f"  chuyển cảnh {o['template']} tại {w.c/FPS:.2f}s"); continue
        if q := lay(P, o, at): v["lay"] = q
        if at < .05: v["open"] = True   # tiêu đề mở đầu rõ ngay từ khung đầu
        r = rt.render(o["template"], v, dur, engine=engine)
        if any(e["hard"] for e in r["joints"]): P.limbs.append(f"thẻ {j+1}: " + joints.text(r["joints"], True)); warn.append(P.limbs[-1])
        P.physics += [f"thẻ {j+1}: {x}" for x in r["physics"]]
        if o.get("layer") == "behind":   # minh hoạ đặt sau lưng người đã tách nền, không đi qua lớp phủ
            P.behind.append(cp.Layer(dict(o, at=at, **r))); print(f"  lớp sau người {j+1}: {o['template']} tại {at:.2f}s"); ev += [dict(id=f"ov{j+1}.{k+1}", t=at + c["t"], type=c["type"], desc=f"{o['template']}: {c['desc']}") for k, c in enumerate(r["cues"]) if at + c["t"] < P.total - .1]; continue
        ovs.append(dict(o, at=at, **r, hide=hide)); print(f"  lớp phủ {j+1}: {o['template']} tại {at:.2f}s, dài {r['dur']:.2f}s ({r['engine']})")
        if r["unsafe"]: warn.append(f"lớp phủ {j+1} ({o['template']}) có chữ ngoài vùng an toàn: {r['unsafe'][0]['text']}")
        ev += [dict(id=f"ov{j+1}.{k+1}", t=at + c["t"], type=c["type"], desc=f"{o['template']}: {c['desc']}") for k, c in enumerate(r["cues"]) if at + c["t"] < P.total - .1]
    warn += P.physics; P.opening = None
    if P.p.get("opening_check", True):   # 3 giây đầu: chữ rõ ngay, hình có thay đổi (Justin 31/12/2026)
        P.opening = opening.check(P, ovs + [x.o for x in P.behind]); warn += opening.errors(P.opening)
    full = [o for o in ovs if o.get("vars", {}).get("full") or o["template"] == "cta_end"]
    for j, o in enumerate(ovs):   # thẻ kín màn hình biến mất cũng là một lần chuyển cảnh
        t = o["at"] + o["dur"]
        if o in full and t < P.total - .3 and not any(abs(q["at"] - t) < .15 for q in ovs): ev.append(dict(id=f"ov{j+1}.ra", t=t, type="scene_cut", desc="thẻ đóng, về lại hình"))
    for a, b in zip(P.seg, P.seg[1:]):
        t = b["f0"] / FPS
        if any(abs(w.c / FPS - t) < .3 for w in P.trans) or "world" in (a.get("view"), b.get("view")): continue   # cảnh world tự đặt tiếng
        if any(o["at"] - .1 < t < o["at"] + o["dur"] + .1 for o in full): continue   # nhát cắt bị thẻ che, không cần tiếng
        nm = dict(face="người nói", screen="màn hình Cap", split="chia đôi", broll="tư liệu", card="thẻ", cutout="người trên nền", screencard="thẻ màn hình", screenfull="màn hình toàn khung")
        if a.get("view", "face") != b.get("view", "face") or (b.get("view") == "broll" and a.get("broll") != b.get("broll")):
            ev.append(dict(id=f"seg{b['i']+1}", t=t, type="scene_cut", desc=f"chuyển sang {nm.get(b.get('view', 'face'))}"))
        elif b.get("zoom", 1) - a.get("zoom", 1) >= .1: ev.append(dict(id=f"seg{b['i']+1}", t=t, type="movement", desc="zoom cận cảnh", db=-18))
    for k, e in enumerate(P.p.get("sfx", [])): ev.append(dict(id=f"them{k+1}", t=P.when(e), type=e["type"], desc=e.get("desc", "thêm tay"), **{k_: e[k_] for k_ in ("dur", "db", "pan", "pan2", "with") if k_ in e}))
    print(f"  phụ đề: {caption_file(P, ovs)} cụm")
    return ovs, ev, warn

def graph(ovs, trans=()):
    cmd, fc, last = [], [], "0:v"
    for k, o in enumerate(ovs):
        cmd += ["-itsoffset", f"{o['at']:.5f}", "-i", o["file"]]; e = o["at"] + o["dur"] - .5 / FPS
        fc.append(f"[{k+1}:v]format=gbrap[o{k}];[{last}][o{k}]overlay=format=gbrp:eof_action=pass:enable='between(t,{o['at']-.001:.4f},{e:.4f})" + "".join(f"*not(between(t,{w.f0/FPS-.001:.4f},{(w.f0+w.n-.5)/FPS:.4f}))" for w in trans) + f"'[v{k}]"); last = f"v{k}"
    fc.append(f"[{last}]setparams=range=full:colorspace=gbr,ass=captions.ass:fontsdir=../assets/brand_kit/fonts[v]"); return cmd, ";".join(fc)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--plan", default=str(WORK / "plan.json")); ap.add_argument("--out")
    ap.add_argument("--masks", type=int, nargs="+"); ap.add_argument("--still", type=float, nargs="+"); ap.add_argument("--nocap", action="store_true"); ap.add_argument("--engine", default="auto")
    a = ap.parse_args(); t0 = time.time(); P = Plan(load(a.plan)); print(f"Dựng {len(P.seg)} đoạn, dài {P.total:.1f}s")
    cuts = [g["i"] for g in P.seg if g.get("view") in ("cutout", "screencard")]
    if a.masks is not None:
        for i in a.masks: masks(P, P.seg[i])
        raise SystemExit(0)
    if not a.still and cuts:   # tách nền các đoạn có người, 3 tiến trình cùng lúc
        J = [subprocess.Popen([sys.executable, __file__, "--plan", a.plan, "--masks", *map(str, cuts[k::3])]) for k in range(3) if cuts[k::3]]
        if any(p.wait() for p in J): raise SystemExit("Tách nền lỗi")
        print(f"  tách nền xong {len(cuts)} đoạn ({time.time()-t0:.0f}s)")
    ovs, ev, warn = prepare(P, a.engine); logo = logos() if P.p.get("logo", True) else None; rt.close_browser()
    ins, fc = graph(ovs, P.trans); one = lambda f: next(segment_frames(P, g := next(g for g in P.seg if g["f0"] <= f < g["f0"] + g["n"]), logo, f - g["f0"], P.behind))
    mixer = transitions.Compositor(P.trans, ovs, one)
    raw = ["-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-framerate", str(FPS)]
    if a.still:
        for t in a.still:
            f = min(P.n - 1, round(t * FPS)); im = mixer.frame(f, one(f))
            out = WORK / f"still_{t:05.2f}.png"
            fc2 = f"[0:v]setpts=PTS+{f/FPS:.5f}/TB[b];" + fc.replace("[0:v]", "[b]", 1)
            if a.nocap: fc2 = fc2.replace(",ass=captions.ass:fontsdir=../assets/brand_kit/fonts", "")   # khung sạch không phụ đề, dùng làm thumbnail
            r = subprocess.run([FFMPEG, "-v", "error", "-y", *raw, "-i", "-", *ins, "-filter_complex", fc2, "-map", "[v]", "-frames:v", "1", str(out)], input=im.tobytes(), capture_output=True, cwd=WORK)
            print(out.name if out.exists() and not r.returncode else r.stderr.decode()[-600:])
        raise SystemExit(0)
    import soundfile as sf
    vo = voice(P); ev, info = sfx.choose(ev, P.p.get("sfx_swaps", {})); fx = sfx.mix(ev, len(vo), bool(P.world)); hear(P, fx, vo); m = vo[:, None] + fx   # giọng ở giữa, hiệu ứng rải trái phải
    sf.write(WORK / "mix.wav", m, SR, subtype="PCM_24")
    out = absp(a.out) if a.out else WORK / "ban_thu.mp4"
    cmd = [FFMPEG, "-v", "error", "-y", *raw, "-i", "-", *ins, "-i", "mix.wav", "-filter_complex", fc + ";[v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[vo]",
           "-map", "[vo]", "-map", f"{len(ovs)+1}:a", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-maxrate", "16M", "-bufsize", "32M", "-r", str(FPS), "-g", "60", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
           "-c:a", "aac", "-b:a", "256k", "-af", "alimiter=limit=0.63:level=false:latency=true", "-ar", str(SR), "-frames:v", str(P.n), "-movflags", "+faststart", str(out)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE, cwd=WORK)
    try:
        for g in P.seg:
            for i, c in enumerate(segment_frames(P, g, logo, behind=P.behind)): ff.stdin.write(mixer.frame(g["f0"] + i, c).tobytes())
        ff.stdin.close()
    except BrokenPipeError: pass
    err = ff.stderr.read().decode()
    if ff.wait(): raise SystemExit("FFmpeg lỗi khi ghép: " + err[-1500:])
    sfx.report(ev, info, out)
    save(WORK / "build.json", dict(transitions=[dict(name=w.name, t=w.c / FPS, at=w.f0 / FPS, dur=w.n / FPS) for w in P.trans], file=rel(out), limbs=P.limbs, physics=P.physics if P.phys else None, world=P.world, opening=P.opening, frames=P.n, segments=P.seg, overlays=[{k: v for k, v in o.items() if k != "vars"} for o in ovs], sfx=[{k: v for k, v in e.items() if k != "options"} for e in ev], warnings=warn))
    for x in warn: print("  CẢNH BÁO:", x)
    print(f"Xong sau {time.time()-t0:.0f}s: {rel(out)}. Nghe thử SFX: workspace/sfx_report.html")
