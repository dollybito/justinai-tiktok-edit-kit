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
BGIMG = {"room": ROOT / "assets/backgrounds/room_light.png", "grid": ROOT / "assets/backgrounds/dot_grid.png"}   # grid: nền chấm lưới sáng Justin chọn 22/12/2026 (mặc định)
_bgc = {}
def bg_image(name):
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
# Chỉnh màu mặt người: bớt ám xanh xám, da ấm vừa, tương phản rõ hơn. Nền thật thì thêm viền tối nhẹ.
GRADE = "colorbalance=rs=.015:gs=-.01:bs=-.035:rm=.025:gm=-.005:bm=-.03:rh=.01:bh=-.02,eq=contrast=1.08:saturation=1.1:gamma=0.97,curves=all='0/0.02 0.25/0.225 0.75/0.775 1/0.985'"
VIGNETTE = "vignette=angle=PI/5.5"
ROOM_GRADE = "colorbalance=rs=-.01:gs=0:bs=.01:rm=-.01:bm=.01,eq=brightness=.045:contrast=.96:saturation=.9,curves=all='0/0.03 0.5/0.57 1/1'"   # da sáng, trắng hơn (Justin 22/12/2026), hợp nền sáng
CARD_X, CARD_Y, CARD_W, CARD_H = 0, 0, 1080, 560   # màn hình đúng tỉ lệ bản quay (3840x1990), sát mép trên, tràn bề ngang, góc vuông, không hở trắng (Justin 22/12/2026)
MW = 720   # bề ngang ảnh đưa vào máy tách nền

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
        if s.prev is not None: m = .65 * m + .35 * s.prev   # bớt nhấp nháy ở mép tóc
        s.prev = m; m = m.astype(np.uint8); s.out.append(m); return m
    def save(s, n):
        if s.cache is None and len(s.out) == n: s.f.parent.mkdir(parents=True, exist_ok=True); np.savez_compressed(s.f, m=np.stack(s.out))

def person(c, img, mask, fx, fy, scale, tx, ty, alpha=1.0):
    """Đặt người (đã có mặt nạ) lên khung c: điểm mặt (fx,fy) của ảnh rơi vào (tx,ty), phóng scale lần so với ảnh gốc."""
    ih, iw = img.shape[:2]; s = scale
    ty = max(ty, H - (1 - fy) * ih * s)   # thân người luôn chạm đáy khung, không lơ lửng
    M = np.float32([[s, 0, tx - fx * iw * s], [0, s, ty - fy * ih * s]])
    fg = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    k = iw / mask.shape[1]; Mm = M.copy(); Mm[:, :2] *= k   # mặt nạ nhỏ hơn ảnh: phóng thẳng khi đặt
    a = cv2.warpAffine(mask, Mm, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)   # ngoài khung gốc là trong suốt, không kéo vệt
    a = cv2.GaussianBlur(a, (3, 3), 0).astype(np.float32)[..., None] / 255 * alpha
    c[:] = (fg * a + c * (1 - a)).astype(np.uint8)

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
