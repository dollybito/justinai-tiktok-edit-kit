"""Màu "studio ấm" cho hình người nói, áp dụng tự động cho mọi video và thumbnail (Justin 27/12/2026: ấm, trầm nhẹ, tự nhiên, không quá đà).
Da mịn nhẹ và về cùng một tông ấm ở mọi lần quay, đèn chính mềm phía trước, tường nâu ấm tối dần ra mép. Không đổi hình dáng khuôn mặt.
  python scripts/studio.py <video> [giây ...]     # so trước và sau, ra workspace/studio_check.jpg
Tắt: plan "studio": false. Chỉnh độ mạnh chung: "studio": 0.6"""
import sys, hashlib
import cv2, numpy as np
from common import *

LOOK = dict(soft=.45, cast=.65, skin=(62, 15.8, 17.3), wall=(11.3, 25), key=.07, shade=.09, bg=.27, con=.27, warm=.45)
G = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
def sm(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
lab_ = lambda im: cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)

def look_at(im, face):
    """Màu da (trán, má) và màu tường hai bên của một khung."""
    h, w = im.shape[:2]; x, y, fw, fh = face
    q = im[int(max(0, y - fh * .02) * h):int((y + fh * .22) * h), int(max(0, x - fw * .28) * w):int((x + fw * .28) * w)]
    e = np.concatenate([lab_(im[:h // 2, :w // 8]).reshape(-1, 3), lab_(im[:h // 2, -w // 8:]).reshape(-1, 3)])
    return np.concatenate([np.median(lab_(q).reshape(-1, 3), 0), np.median(e, 0), [fw, fh]])

def takes(file):
    """Đo cả file mỗi 0,5 giây, tách theo lần quay (màu tường nhảy), mỗi lần quay lấy trung vị: màu không trôi trong một lần quay. Trả về [(từ giây, số đo)]."""
    from media import faces, frames
    f = WORK / "studio" / (hashlib.sha1((sig(absp(file)) + "|3").encode()).hexdigest()[:16] + ".json")
    if f.exists(): return [(t, np.float32(v)) for t, v in load(f)]
    R = []
    for i, a in enumerate(frames(absp(file), 2, long_side=960)):
        b = faces(a)
        if b and b[0][3] > .08: R.append((i / 2, look_at(a[..., ::-1], b[0])))
    if not R: return []
    g = [[R[0]]]
    for p, q in zip(R, R[1:]):
        if np.abs(p[1][3:6] - q[1][3:6]).max() > 1.2: g.append([])
        g[-1].append(q)
    g = [x for x in g if len(x) > 1] or [R]; md = lambda x: np.median([v for _, v in x], 0); J_ = [g[0]]
    for x in g[1:]:   # cùng một lần quay mà số đo tường chỉ xê dịch chút ít thì gộp lại, để tường không đổi sáng giữa câu
        d = np.abs(md(x) - md(J_[-1]))[3:6]
        if d[0] < 4.5 and d[1] < .4 and d[2] < 1: J_[-1] = J_[-1] + x
        else: J_.append(x)
    g = J_; out = [(0 if k == 0 else x[0][0] - .5, np.median([v for _, v in x], 0)) for k, x in enumerate(g)]
    f.parent.mkdir(parents=True, exist_ok=True); save(f, [[t, [round(float(z), 4) for z in v]] for t, v in out]); return out

def ref(T, t):
    """Số đo của lần quay đang chiếu. Ô cuối: video ghép nhiều lần quay mà tường sáng tối khác hẳn nhau thì lần nào lệch chuẩn (L 60) quá 20% được đưa về cho đều."""
    if not T: return None
    L = [v for a, v in T if a <= t + .3]; v = L[-1] if L else T[0][1]; W = [x[3] for _, x in T]; q = 60 / max(float(v[3]), 1)
    return np.append(v, np.float32(np.clip(q, .6, 1.6) if max(W) > 1.2 * min(W) and abs(q - 1) > .2 else 1))

def grade(im, mask, xy, r, k=1.0, o=LOOK):
    """im BGR, mask người, xy tâm mặt (0-1), r số đo của lần quay (ref). k độ mạnh."""
    if r is None: return im
    h, w = im.shape[:2]; f = im.astype(np.float32) / 255; fx, fy, fw, fh = xy[0] * w, xy[1] * h, r[6] * w, r[7] * h
    m = cv2.resize(mask, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255; u = h / 1080
    P = np.clip((G(m, 1.3 * u) - .12) / .8, 0, 1); bg = 1 - np.clip(G(cv2.erode(P, np.ones((3, 3))), 1.0 * u), 0, 1)
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32); L, a, b = cv2.split(cv2.cvtColor(f, cv2.COLOR_BGR2LAB))
    # 1. da mịn nhẹ, giữ lỗ chân lông và nét mắt môi
    skin = sm(a, 6, 13) * sm(b, 8, 16) * sm(L, 30, 45) * (P > .5); oval = np.exp(-(((X - fx) / (fw * .62)) ** 4 + ((Y - fy - fh * .02) / (fh * .85)) ** 4)); skin = G((skin * oval).astype(np.float32), 4 * u)
    base = cv2.bilateralFilter(L, 0, 7, 7 * u); L = L + (base + (L - G(L, 1.2 * u)) * .75 - L) * skin * o["soft"]
    # 2. người và tường cân màu riêng: da về một tông ấm, tường về nâu ấm. Tường không phải tông ấm sẵn thì để nguyên
    tl, ta, tb = o["skin"]; wa, wb = o["wall"]; lim = lambda v, n: float(np.clip(v, -n, n)); warm = r[4] > 4 and r[5] > 10
    a = a - P * lim(r[1] - ta, 6) * o["cast"] - bg * (lim(r[4] - wa, 5) if warm else 0); b = b - P * lim(r[2] - tb, 7) * o["cast"] - bg * (lim(r[5] - wb, 8) if warm else 0)
    L = L * (1 + P * (np.clip(tl / r[0], .92, 1.06) - 1))
    if len(r) > 8 and r[8] != 1: L = L * (1 + bg * (r[8] - 1))   # tường các lần quay sáng đều nhau (29/12/2026)
    # 3. đèn chính mềm phía trước, phía kia trầm hơn một chút
    key = np.exp(-(((X - fx + fw * .28) / (fw * 1.05)) ** 2 + ((Y - fy + fh * .12) / fh) ** 2)); L = L * (1 + P * (o["key"] * key - o["shade"] * sm(X, fx - fw * .1, fx + fw * 1.1)))
    # 4. tường trầm dần ra mép, còn quầng sáng sau vai
    halo = np.exp(-(((X - fx - fw * .9) / (fw * 1.9)) ** 2 + ((Y - fy - fh * .1) / (fh * 1.5)) ** 2)); L = L * (1 - bg * o["bg"] * (1 - .75 * halo))
    # 5. tương phản mềm, vùng tối ngả ấm, nét nhẹ
    x = np.clip(L / 100, 0, 1); s = x + o["con"] * (x - .5) * (1 - np.abs(2 * x - 1)); L = np.where(s > .86, .86 + (s - .86) * .7, s) * 100
    q = np.clip(cv2.cvtColor(cv2.merge([v.astype(np.float32) for v in (L, a, b)]), cv2.COLOR_LAB2BGR), 0, 1); d = q.mean(2, keepdims=True)
    q = q + np.float32([-.012, .001, .010]) * o["warm"] * (1 - sm(d, .05, .45)); q = np.clip(q + (q - G(q, 1.4 * u)) * .35 * P[..., None], 0, 1)
    if k != 1: q = f + (q - f) * k
    return (q * 255 + .5).clip(0, 255).astype(np.uint8)

if __name__ == "__main__":
    import compose as cp; from media import faces
    v = sys.argv[1]; T = takes(v); c = cv2.VideoCapture(str(absp(v))); d = c.get(7) / c.get(5); rows = []
    for t, r in T: print(f"  từ {t:.1f}s  da {r[:3].round(1)}  tường {r[3:6].round(1)}")
    for t in [float(x) for x in sys.argv[2:]] or np.linspace(d * .08, d * .92, 4):
        c.set(0, t * 1000); im = c.read()[1]; b = faces(im[..., ::-1])
        if not b: continue
        g = grade(im, cp.Masker(f"studio|{v}|{t}").get(0, im), b[0][:2], ref(T, t)); rows.append(np.hstack([cv2.resize(z, (960, round(960 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA) for z in (im, g)]))
    cv2.imwrite(str(WORK / "studio_check.jpg"), np.vstack(rows), [1, 92]); print("workspace/studio_check.jpg")
