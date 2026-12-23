"""Theo dõi khuôn mặt và vùng thao tác trên màn hình để crop về 9:16.
Kết quả lưu ở workspace/track_*.json, build.py tự gọi khi cần."""
import sys
import numpy as np
from common import *
from media import frames, faces

TFPS = 5

def _smooth(a, n):
    k = np.hanning(n + 2)[1:-1]; k /= k.sum(); p = n // 2
    return np.convolve(np.pad(a, p, mode="edge"), k, "valid")[:len(a)]

def track_face(file):
    """Đường đi của khuôn mặt, đã lọc rung. Cột: thời gian, x, y, chiều cao mặt (tỉ lệ 0-1)."""
    out = WORK / f"track_face_{Path(file).stem}.json"; src = absp(file)
    if out.exists() and (c := load(out)).get("sig") == sig(src): return c
    P, last = [], None
    for i, f in enumerate(frames(src, TFPS)):
        b = faces(f)
        if b:
            # nhiều người trong hình: bám người gần vị trí cũ nhất, ưu tiên mặt to
            c = min(b, key=lambda x: (abs(x[0] - last[0]) if last else 0) - 2 * x[3]); last = c; P.append([i / TFPS, c[0], c[1], c[3]])
        else: P.append([i / TFPS, np.nan, np.nan, np.nan])
    a = np.array(P); ok = ~np.isnan(a[:, 1]); rate = float(ok.mean()) if len(a) else 0
    if ok.sum() < 3: d = dict(rate=rate, pts=[[0, .5, .42, .25]])
    else:
        for c in (1, 2, 3):
            v = np.interp(a[:, 0], a[ok, 0], a[ok, c])
            v = np.array([np.median(v[max(0, i - 2):i + 3]) for i in range(len(v))])
            # vùng chết: mặt nhúc nhích nhẹ thì khung đứng yên, tránh cảm giác trôi
            dz, cur, o = (.018, v[0], []) if c < 3 else (.02, np.median(v), [])
            for x in v:
                if abs(x - cur) > dz: cur = x - np.sign(x - cur) * dz
                o.append(cur)
            a[:, c] = _smooth(np.array(o), 7)
        d = dict(rate=rate, pts=a.round(4).tolist())
    d["sig"] = sig(src); save(out, d); return d

def track_screen(file):
    """Chỗ đang có thay đổi trên màn hình (con trỏ, gõ chữ), dùng khi phải phóng to bản 16:9."""
    out = WORK / f"track_screen_{Path(file).stem}.json"; src = absp(file)
    if out.exists() and (c := load(out)).get("sig") == sig(src): return c
    prev, P, x, y = None, [], .5, .5
    for i, f in enumerate(frames(src, TFPS, long_side=480)):
        g = f.mean(2)
        if prev is not None:
            d = np.abs(g - prev); d[d < 12] = 0; s = d.sum(); area = (d > 0).mean()
            if s > 400 and area < .35:   # thay đổi cả màn hình là chuyển trang, không bám theo
                x = float((d.sum(0) * np.arange(d.shape[1])).sum() / s / d.shape[1]); y = float((d.sum(1) * np.arange(d.shape[0])).sum() / s / d.shape[0])
        prev = g; P.append([i / TFPS, x, y])
    a = np.array(P) if P else np.array([[0, .5, .5]])
    if len(a) > 12:
        for c in (1, 2): a[:, c] = _smooth(np.array([np.median(a[max(0, i - 4):i + 5, c]) for i in range(len(a))]), 11)
    d = dict(pts=a.round(4).tolist(), sig=sig(src)); save(out, d); return d

def at(track, t, col):
    p = np.array(track["pts"]); return np.interp(t, p[:, 0], p[:, col])

if __name__ == "__main__":
    ing = load(WORK / "ingest.json")
    for s in ing["scenes"]:
        for r, o in s["sources"].items():
            if r == "face": print(o["file"], f"thấy mặt ở {track_face(o['file'])['rate']*100:.0f}% khung hình")
            if r == "screen": track_screen(o["file"]); print(o["file"], "đã dò vùng thao tác")
