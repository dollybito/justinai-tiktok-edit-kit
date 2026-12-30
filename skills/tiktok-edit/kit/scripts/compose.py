"""Ghép người đã tách nền, lớp minh hoạ phía sau người, thẻ màn hình quay có phóng to.
Dùng trong build.py cho view = cutout (người trên nền thương hiệu) và screencard (thẻ màn hình + người phía dưới)."""
import hashlib
import cv2, numpy as np
from common import *

SEG = ROOT / ".tools/bin/personseg"   # macOS: Vision của Apple (nét nhất). Windows hoặc máy chưa dựng được: dùng máy tách nền của Google (MediaPipe) bên dưới
SEG_MODEL = ROOT / "assets/models/selfie_multiclass_256x256.tflite"

def _guided(I, p, r=6, eps=1e-3):
    """Làm mép mặt nạ bám theo mép tóc, vai trong ảnh thật (guided filter, chỉ dùng OpenCV cơ bản)."""
    f = lambda x: cv2.boxFilter(x, -1, (2 * r + 1, 2 * r + 1))
    mI, mp_ = f(I), f(p); a = (f(I * p) - mI * mp_) / (f(I * I) - mI * mI + eps); b = mp_ - a * mI
    return f(a) * I + f(b)

class PySeg:
    """Tách người bằng MediaPipe (chạy được cả Windows và Mac). Trả mặt nạ xám 0..255 cùng cỡ ảnh đưa vào."""
    def __init__(s):
        import mediapipe as mp
        from mediapipe.tasks.python import vision, BaseOptions
        s.mp = mp; s.m = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
            base_options=BaseOptions(model_asset_path=str(SEG_MODEL)), output_confidence_masks=True, output_category_mask=False))
    def __call__(s, bgr):
        h, w = bgr.shape[:2]; rgb = np.ascontiguousarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
        r = s.m.segment(s.mp.Image(image_format=s.mp.ImageFormat.SRGB, data=rgb))
        bg = cv2.resize(r.confidence_masks[0].numpy_view().astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)   # lớp 0 là nền
        g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        m = np.clip(_guided(g, np.clip(1 - bg, 0, 1)), 0, 1)
        m = np.clip((m - .15) / .7, 0, 1)   # mép gọn, không loang
        return (m * 255).astype(np.uint8)

def use_vision(): return SEG.exists() and os.environ.get("TIKTOK_SEG") != "mediapipe"
hexbgr = lambda h: tuple(int(h[i:i + 2], 16) for i in (5, 3, 1))
BGS = {"ivory": hexbgr(COL["bg_light"]), "charcoal": hexbgr(COL["grey_dark"]), "black": hexbgr(COL["bg"])}
# Nền ảnh thật sau người (Justin 22/12/2026): căn phòng làm việc sáng, ấm, tối giản; làm nhoè như chụp xoá phông để đồ hoạ trên đầu vẫn nổi
BGIMG = {"paper": ROOT / "assets/backgrounds/dot_grid.png", "room": ROOT / "assets/backgrounds/room_light.png", "grid": ROOT / "assets/backgrounds/dot_grid.png"}   # grid: nền chấm lưới sáng Justin chọn 22/12/2026 (mặc định)
_bgc = {}
def bg_image(name):
    if name == "paper" and name not in _bgc:   # giấy ngà có chấm mờ, cùng tông với cảnh vẽ tay (Justin 24/12/2026)
        im = cv2.resize(cv2.imread(str(BGIMG["grid"])), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32); d = (im - np.median(im)) * .7
        _bgc[name] = np.clip(np.array([240, 246, 248], np.float32) + d, 0, 255).astype(np.uint8)
    if name not in _bgc:
        im = cv2.resize(cv2.imread(str(BGIMG[name])), (W, H), interpolation=cv2.INTER_AREA)
        if name == "grid":   # chấm lưới mờ thêm 40% để không tranh với chữ và đồ hoạ
            _bgc[name] = cv2.addWeighted(im, .6, np.full_like(im, int(im.mean())), .4, 0); return _bgc[name]
        im = cv2.GaussianBlur(im, (0, 0), 7)
        im = cv2.addWeighted(im, .9, np.full_like(im, 248), .1, 0)   # sáng, nhẹ nhàng hơn một chút
        # vùng trên đầu (đồ hoạ, tiêu đề) phủ sáng mờ dần để chữ và hình đọc rõ, gần người thì thấy rõ căn phòng
        y = np.arange(H, dtype=np.float32)[:, None, None]; k = .5 * np.clip((1150 - y) / 450, 0, 1)
        _bgc[name] = (im * (1 - k) + np.array(BGS["ivory"], np.float32) * k).astype(np.uint8)
    return _bgc[name]
# Người giữ đúng màu lúc quay, không chỉnh màu (Justin 23/12/2026: bản làm sáng da bị trắng bệt)
VIGNETTE = "vignette=angle=PI/5.5"
CARD_X, CARD_Y, CARD_W, CARD_H = 0, 0, 1080, 560   # màn hình đúng tỉ lệ bản quay (3840x1990), sát mép trên, tràn bề ngang, góc vuông, không hở trắng (Justin 22/12/2026)
MW = 1080   # tách nền ở đúng cỡ khung quay để mép tóc và ngón tay gọn (Justin 23/12/2026: bản 720 bị thô)

class Masker:
    """Mặt nạ người cho từng khung, lưu lại theo đoạn để dựng lại không phải tách lại."""
    _p = {}
    def __init__(s, key):
        key += "" if use_vision() else "|mediapipe"   # mặt nạ hai máy tách nền lưu riêng
        s.f = WORK / "masks" / (hashlib.sha1(key.encode()).hexdigest()[:16] + ".npz"); s.out = []; s.prev = None
        s.cache = np.load(s.f)["m"] if s.f.exists() else None
    _py = None
    def proc(s, w, h):
        if (w, h) not in s._p: s._p[(w, h)] = subprocess.Popen([str(SEG), str(w), str(h)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        return s._p[(w, h)]
    def get(s, i, img):
        if s.cache is not None and i < len(s.cache): return s.cache[i]
        h = round(MW * img.shape[0] / img.shape[1] / 2) * 2; small = cv2.resize(img, (MW, h), interpolation=cv2.INTER_AREA)
        if use_vision():
            p = s.proc(MW, h); p.stdin.write(cv2.cvtColor(small, cv2.COLOR_BGR2BGRA).tobytes()); p.stdin.flush()
            m = np.frombuffer(p.stdout.read(MW * h), np.uint8).reshape(h, MW).astype(np.float32)
        else:
            if Masker._py is None: Masker._py = PySeg()
            m = Masker._py(small).astype(np.float32)
        if s.prev is not None and s.prev.shape == m.shape: m = np.where(np.abs(m - s.prev) < 70, .65 * m + .35 * s.prev, m)   # bớt nhấp nháy ở mép tóc, chỗ tay đang vung thì không kéo bóng mờ
        s.prev = m; m = m.astype(np.uint8); s.out.append(m); return m
    def save(s, n):
        if s.cache is None and len(s.out) == n: s.f.parent.mkdir(parents=True, exist_ok=True); np.savez_compressed(s.f, m=np.stack(s.out))

def clean_edge(img, mask, junk=None):
    """Viền sạch: bỏ mảnh ghế, đồ vật lẻ; mép gọn lại; màu ở mép lấy từ phía trong người nên không còn ám màu tường."""
    if mask.shape[:2] != img.shape[:2]: mask = cv2.resize(mask, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_CUBIC)   # bản quay ngang rộng hơn mặt nạ
    a = mask.astype(np.float32) / 255
    if junk:   # [x0,x1,y0,y1] theo ảnh gốc: chỗ có lưng ghế lộ sau vai, chỉ giữ áo tối và da sáng
        x0, x1, y0, y1 = junk; q = cv2.GaussianBlur(img[y0:y1, x0:x1], (0, 0), 1.2).astype(np.int16); v = q.max(2); r = a[y0:y1, x0:x1]; el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
        bad = cv2.morphologyEx(((v > 92) & (v < 205) & (q[..., 2] - q[..., 0] > 12) & (r > .15)).astype(np.uint8), cv2.MORPH_OPEN, el(5))
        if bad.any():   # quanh mảnh ghế: người chỉ còn là phần áo tối, theo đúng đường sáng tối của vai; bỏ sợi viền mỏng còn dính
            near = np.clip(cv2.GaussianBlur(cv2.dilate(bad, el(45)).astype(np.float32), (0, 0), 6) * 1.6, 0, 1); d = np.where(v >= 205, 1, np.clip((106 - v) / 24, 0, 1)).astype(np.float32); p = cv2.copyMakeBorder(d, 20, 20, 20, 20, cv2.BORDER_REPLICATE)
            p = cv2.dilate(cv2.erode(p, el(13)), el(13))[20:-20, 20:-20]; a[y0:y1, x0:x1] = r * (1 - near) + np.minimum(r, cv2.GaussianBlur(np.minimum(d, p), (0, 0), 1.6)) * near
    n, lb, st, _ = cv2.connectedComponentsWithStats((a > .5).astype(np.uint8), connectivity=4)
    if n > 2:
        k = 1 + int(np.argmax(st[1:, 4])); keep = np.isin(lb, [i for i in range(1, n) if i == k or st[i, 4] > 2500]).astype(np.uint8); a *= cv2.dilate(keep, np.ones((9, 9), np.uint8))
    core = cv2.erode((a > .97).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32); f = img.astype(np.float32)
    ys, xs = np.where((a > .02) & (core < 1))
    if len(ys):   # chỉ tính trong khung bao người
        y0, y1, x0, x1 = max(0, ys.min() - 20), ys.max() + 20, max(0, xs.min() - 20), xs.max() + 20; F_, C_ = f[y0:y1, x0:x1], core[y0:y1, x0:x1]
        d = cv2.GaussianBlur(C_, (0, 0), 5); ext = cv2.GaussianBlur(F_ * C_[..., None], (0, 0), 5) / np.maximum(d, 1e-3)[..., None]
        w = cv2.GaussianBlur((1 - C_) * (d > .004), (0, 0), 1.2)[..., None]; f[y0:y1, x0:x1] = F_ * (1 - w) + ext * w
    return f.clip(0, 255).astype(np.uint8), (np.clip((a - .12) / .86, 0, 1) * 255).astype(np.uint8)

def person(c, img, mask, s, tx, ty, alpha=1.0, junk=None):
    """Đặt người lên khung c: ảnh gốc phóng s lần, góc trên trái ở (tx, ty). Khung quay luôn phủ hết bề ngang nên tay bị cắt bởi chính mép video, không bị cắt giữa khung."""
    img, mask = clean_edge(img, mask, junk); M = np.float32([[s, 0, tx], [0, s, ty]])
    fg = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    a = cv2.warpAffine(mask, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0).astype(np.float32)[..., None] / 255 * alpha
    c[:] = (fg * a + c * (1 - a)).astype(np.uint8)

def band(c, img, mask, s, tx, ty, y, h, drop, st):
    """Dải người nói sát đáy, nền tường thật. Khung quay dọc hẹp hơn dải nên hai bên được nối dài bằng chính màu và vân của bức tường."""
    iw = img.shape[1]; x0, w = round(tx), round(iw * s); M = np.float32([[s, 0, 0], [0, s, ty - y]])
    f = cv2.warpAffine(cv2.GaussianBlur(img, (0, 0), .4 / s), M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32); m = cv2.warpAffine(mask, M, (w, h), flags=cv2.INTER_LINEAR)
    m = cv2.GaussianBlur(cv2.dilate(m, np.ones((25, 25), np.uint8)).astype(np.float32) / 255, (0, 0), 8)[..., None]
    q = lambda x, v: np.stack([np.ones_like(x), x, v, x * x, v * v, x * v], -1); gx, gy = np.meshgrid(np.arange(w) / w * 2 - 1, np.arange(h) / h * 2 - 1); k = m[::8, ::8, 0] < .02
    A = np.linalg.lstsq(q(gx, gy)[::8, ::8][k], f[::8, ::8][k], rcond=None)[0]; A = st["wall"] = .1 * A + .9 * st["wall"] if "wall" in st else A
    X, Y = np.meshgrid((np.arange(W) - x0) / w * 2 - 1, np.arange(h) / h * 2 - 1); e = np.maximum(np.abs(X) - 1, 0); X = np.sign(X) * (np.minimum(np.abs(X), 1) + .25 * (1 - np.exp(-e / .25)))
    o = (q(X, Y) @ A).astype(np.float32); r = (f - (q(gx, gy) @ A)) * (1 - m); r *= 1 - np.clip(cv2.GaussianBlur(cv2.dilate((cv2.GaussianBlur(np.abs(r).max(2), (0, 0), 3) > 9).astype(np.float32), np.ones((31, 31), np.uint8)), (0, 0), 8), 0, 1)[..., None]   # tay vung ra mép không bị soi gương sang phần nối dài
    R = min(W, x0 + w); a = min(x0, w); b = min(W - R, w)
    if a > 0: o[:, x0 - a:x0] += r[:, :a][:, ::-1]
    if b > 0: o[:, R:R + b] += r[:, -b:][:, ::-1]
    d = np.minimum(np.arange(w), np.arange(w)[::-1]) / 36; al = np.clip(d, 0, 1)[None, :, None]; al = al * al * (3 - 2 * al); inn = q(gx, gy) @ A + r
    L = max(0, -x0); o[:, x0 + L:R] = (f * al + inn * (1 - al))[:, L:L + R - x0 - L]; o = o.clip(0, 255).astype(np.uint8); o[:2] = (20, 15, 11)
    if drop < h: c[y + drop:y + h] = o[:h - drop]

class Layer:
    """Đọc lớp minh hoạ nền trong suốt (ProRes 4444) theo khung hình của cả video."""
    def __init__(s, o):
        s.o = o; s.f0 = round(o["at"] * FPS); s.n = round(o["dur"] * FPS); s.p = None; s.cur = None
    def frame(s, f):
        k = f - s.f0
        if not 0 <= k < s.n: return None
        if s.p is None or k != s.cur:
            if s.p: s.p.kill()
            s.p = subprocess.Popen([FFMPEG, "-v", "fatal", "-ss", f"{k / FPS:.4f}", "-i", s.o["file"], "-f", "rawvideo", "-pix_fmt", "bgra", "-"], stdout=subprocess.PIPE); s.cur = k
        b = s.p.stdout.read(W * H * 4); s.cur += 1
        return np.frombuffer(b, np.uint8).reshape(H, W, 4) if len(b) == W * H * 4 else None

def blend(c, rgba):
    a = rgba[..., 3:].astype(np.float32) / 255; c[:] = (rgba[..., :3] * a + c * (1 - a)).astype(np.uint8)

def _bez(x1, y1, x2, y2):
    def f(x):
        if x <= 0: return 0.
        if x >= 1: return 1.
        a, b = 0., 1.
        for _ in range(40):
            u = (a + b) / 2; bx = 3*(1-u)**2*u*x1 + 3*(1-u)*u*u*x2 + u**3
            a, b = (u, b) if bx < x else (a, u)
        u = (a + b) / 2; return 3*(1-u)**2*u*y1 + 3*(1-u)*u*u*y2 + u**3
    return f
glide = _bez(.45, 0, .15, 1)   # trượt dài (màn hình demo rơi xuống): vào nhẹ, tốc độ đỉnh thấp, chậm dần rất lâu; khớp KIT ease "glide" trong step_band
GLIDE_T = 1.1

def card_state(keys, t):
    """keys: [[giây, cx, cy, zoom], ...] tính từ đầu đoạn. Tới mốc thì đã tới nơi; trôi êm 0,9 giây trước mốc."""
    st = list(keys[0][1:])
    for a, b in zip(keys, keys[1:]):
        t0 = max(a[0], b[0] - .9)
        if t >= b[0]: st = list(b[1:]); continue
        if t > t0:
            u = smooth((t - t0) / (b[0] - t0)); x, y, z = a[1:]; X, Y, Z = b[1:]
            st = [x + (X - x) * u, y + (Y - y) * u, z * (Z / z) ** u]
        break
    return st

def card(c, im, keys, t, slide, rect=None, drop=None):
    """Màn hình quay đúng tỉ lệ, góc vuông, trượt từ trên xuống khi vào, phóng êm vào chỗ cần theo keys. Người đứng sau, phía dưới."""
    from build import place
    X0, Y0, cw, ch = rect or (CARD_X, CARD_Y, CARD_W, CARD_H); cx, cy, z = card_state(keys, t); p = np.empty((ch, cw, 3), np.uint8); place(p, im, (0, 0, cw, ch), cx, cy, z)
    y = (Y0 - round((1 - glide(t / GLIDE_T)) * drop) if drop else Y0 - round((1 - smooth(t / .9)) * (Y0 + ch))) if slide else Y0   # drop: quãng trượt, bằng đáy thanh bước để màn hình và thanh bước rơi xuống như một khối
    a, b = max(0, y), min(H, y + ch)
    if b > a: c[a:b, X0:X0 + cw] = p[a - y:b - y]
