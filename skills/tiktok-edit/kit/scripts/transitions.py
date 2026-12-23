"""Chuyển cảnh theo từng ô: cảnh cũ và cảnh mới cùng hiện, ô nào tới lượt thì đổi màu rồi mở ra cảnh mới.
Thông số nằm trong assets/motion_templates/<tên>/meta.json (kind = transition)."""
import numpy as np
from common import *

def colour(k):
    """'lime' hoặc 'olive@0.55' (màu thương hiệu, pha với nền tối)."""
    n, _, a = k.partition("@"); a = float(a or 1); f = lambda h: np.array([int(h[i:i + 2], 16) for i in (5, 3, 1)], np.float32)
    return f(COL[n]) * a + f(COL["bg"]) * (1 - a)

def cells(p):
    """Màu từng ô, giây bắt đầu phủ, giây bắt đầu mở. Số ngẫu nhiên cố định để dựng lại vẫn y hệt."""
    r = np.random.default_rng(7); c = p["cell"]; nx, ny = int(np.ceil(W / c)), int(np.ceil(H / c)); names = list(p["shades"]); w = np.array([p["shades"][k] for k in names], float); w /= w.sum()
    col = np.array([colour(k) for k in names])[r.choice(len(names), (ny, nx), p=w)]
    x, y = np.meshgrid(np.arange(nx) / (nx - 1), 1 - np.arange(ny) / (ny - 1)); d = (x + y) / 2; jit = lambda: np.clip(r.normal(0, p["jitter"], d.shape), -2 * p["jitter"], 2 * p["jitter"])
    X = np.linspace(0, 1, 400); Y = [smooth(u) for u in X]   # vệt mở chậm dần về cuối, giống mọi chuyển động khác
    a = np.maximum(0, p["sweep_in"] * (.5 * d + .5 * np.arccos(1 - 2 * d) / np.pi) + jit())
    return col, a, np.maximum(a + p["in"], p["gap"] + p["sweep_out"] * np.interp(d, Y, X) + jit())

class Wipe:
    """Ô đứng yên tại chỗ, chỉ đậm dần rồi nhạt dần theo vệt quét. blend(f, A, B) trả về khung đã trộn."""
    def __init__(s, meta, centre, name):
        s.name = name; s.p = meta["params"]; s.n = round(meta["dur"] * FPS); s.c = centre; s.f0 = centre - round(meta["cover"] * FPS); s.L = cells(s.p)
    def blend(s, f, A, B):
        t = (f - s.f0 + .5) / FPS; c = s.p["cell"]; col, a, b = s.L; b = np.minimum(b, s.n / FPS - s.p["out"])
        soft = lambda u: (lambda v: v * v * (3 - 2 * v))(np.clip(u, 0, 1)); big = lambda g: np.repeat(np.repeat(g, c, 0), c, 1)[-H:, :W].astype(np.float32)
        ka = big(soft((t - a) / s.p["in"]))[..., None]; kb = big(soft((t - b) / s.p["out"]))[..., None]; C = big(col)
        return np.round((A * (1 - ka) + C * ka) * (1 - kb) + B * kb).astype(np.uint8)

class Compositor:
    """Trong lúc chuyển cảnh, Python tự đặt thẻ lên từng bên, vì thẻ của cảnh cũ và cảnh mới khác nhau. FFmpeg bỏ qua đoạn này."""
    def __init__(s, wipes, ovs, base): s.w = wipes; s.ovs = ovs; s.base = base; s.memo = {}
    def at(s, f): return next((w for w in s.w if w.f0 <= f < w.f0 + w.n), None)
    def layer(s, o, f, w):
        key = (id(o), w.f0)
        if key not in s.memo:
            a = round(o["at"] * FPS); i0 = max(0, w.f0 - 1 - a); r = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{i0 / FPS:.5f}", "-i", o["file"], "-frames:v", str(w.n + 3), "-pix_fmt", "bgra", "-f", "rawvideo", "-"], capture_output=True)
            s.memo[key] = (a + i0, np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W, 4))
        a, F = s.memo[key]; return F[min(max(0, f - a), len(F) - 1)]
    def full(s, f, w, bg=None):
        """Khung hình f đủ cả thẻ. bg: nền đã có sẵn."""
        c = s.base(f) if bg is None else bg
        for o in s.ovs:
            if not o["at"] - .001 <= f / FPS <= o["at"] + o["dur"] - .5 / FPS: continue
            L = s.layer(o, f, w); k = L[..., 3:].astype(np.float32) / 255; c = np.round(L[..., :3] * k + c * (1 - k)).astype(np.uint8)
        return c
    def frame(s, f, bg):
        w = s.at(f)
        if not w: return bg
        m = s.memo.setdefault(("giu", w.f0), {}); other = w.c if f < w.c else w.c - 1
        if other not in m: m[other] = s.full(other, w)
        live = s.full(f, w, bg); return w.blend(f, live, m[other]) if f < w.c else w.blend(f, m[other], live)
