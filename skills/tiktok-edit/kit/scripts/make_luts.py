"""Tạo bảng màu HDR (HLG/PQ của iPhone) sang màu thường, để hình không bị bạc màu."""
import numpy as np
from common import ROOT
N = 33; d = ROOT / "assets/luts"; d.mkdir(parents=True, exist_ok=True)
M = np.array([[1.6605, -.5876, -.0728], [-.1246, 1.1329, -.0083], [-.0182, -.1006, 1.1187]])
def hlg(e):
    a, b, c = .17883277, .28466892, .55991073
    s = np.where(e <= .5, e ** 2 / 3, (np.exp((e - c) / a) + b) / 12)
    y = (s * [.2627, .678, .0593]).sum(-1, keepdims=True)
    return s * np.maximum(y, 1e-6) ** .2 * 1000 / 203
def pq(e):
    m1, m2, c1, c2, c3 = .1593017578, 78.84375, .8359375, 18.8515625, 18.6875
    p = e ** (1 / m2); return (np.maximum(p - c1, 0) / (c2 - c3 * p)) ** (1 / m1) * 10000 / 203
def sdr(l):
    y = np.maximum((l * [.2627, .678, .0593]).sum(-1, keepdims=True), 1e-6)
    k = .75; t = np.where(y <= k, y, k + (1 - k) * (1 - np.exp(-(y - k) / (1 - k))))   # giữ nguyên vùng tối và giữa, nén vùng sáng
    r = np.clip((l * t / y) @ M.T, 0, 1); return np.clip(r, 0, 1) ** (1 / 2.4)
g = np.linspace(0, 1, N); b, gg, r = np.meshgrid(g, g, g, indexing="ij"); rgb = np.stack([r, gg, b], -1).reshape(-1, 3)
for n, f in (("hlg", hlg), ("pq", pq)):
    (d / f"{n}_to_sdr.cube").write_text(f"LUT_3D_SIZE {N}\n" + "\n".join("%.6f %.6f %.6f" % tuple(x) for x in sdr(f(rgb))))
