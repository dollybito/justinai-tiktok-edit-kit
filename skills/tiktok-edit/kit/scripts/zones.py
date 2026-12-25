"""Vùng an toàn, vùng bị che của TikTok và cách tính chỗ đặt chữ, hình (Justin 24/12/2026).
Mọi con số vị trí trong build.py, captions.py, sketch.py, storyboard.py lấy từ đây. Giải thích: references/vung_an_toan.md của Skill.
  python scripts/zones.py                              # in bảng vùng và chỗ đặt của từng kiểu cảnh
  python scripts/zones.py show <hình hoặc video> [giây]  # vẽ giao diện TikTok đè lên khung hình, ra workspace/zones_check.jpg
  python scripts/zones.py measure <ảnh chụp TikTok> <video đã đăng> [giây]   # đo lại từ ảnh chụp mới: tỉ lệ, phần bị cắt hai bên"""
import sys
from common import *

# Đo từ ảnh chụp điện thoại màn dài (19,5:9), khớp 99,5% với khung hình gốc. Toạ độ điểm ảnh của video 1080x1920: x0, y0, x1, y1
CROP = (54, 1026)                 # điện thoại màn dài phóng video cho kín chiều cao: mỗi bên mất 54px
HARD = {                          # luôn có trên màn hình
    "giờ, pin": (0, 0, 1080, 131), "thanh Following / For You": (0, 174, 1080, 259),
    "ảnh đại diện": (904, 997, 1010, 1100), "tim, bình luận, lưu, chia sẻ": (918, 1181, 1010, 1742), "đĩa nhạc": (909, 1795, 1004, 1888),
    "tên kênh, mô tả": (0, 1584, 900, 1920)}
SOFT = {                          # có lúc có, người xem tắt được
    "nhãn LIVE | Story": (412, 287, 669, 343), "quà nhấp nháy": (72, 397, 231, 560)}
TOP, BOTTOM = 270, 1550           # chữ và hình chính nằm giữa hai mức này
CLEAR_TOP = 343                   # né luôn cả nhãn LIVE | Story, dùng khi đủ chỗ (cảnh toàn màn hình)
RAIL = (904, 980)                 # từ y 980 trở xuống không đặt chữ quá x 904

# Hình luôn vẽ trong khung chuẩn này; tiêu đề ở y 208, phần cao nhất của chữ có dấu khoảng y 186
ART = (186, 1268)
def fit(top, bottom, most=1.0):
    """Thu (nếu cần) và dời khung vẽ chuẩn vào khoảng y top..bottom, giữ giữa x 540. Trả về (tỉ lệ, dời ngang, dời dọc)."""
    s = min(most, (bottom - top) / (ART[1] - ART[0])); return round(s, 4), round(W / 2 * (1 - s), 1), round(top - ART[0] * s, 1)

BAND_Y = 1280                     # dải người nói bắt đầu ở đây
CAP = {"cutout": 1201, "card": 1435, "screenfull": 1437}   # tâm phụ đề
DEMO = (.93, 38, 190)             # màn hình demo toàn khung: thu và dời, để đầu trang không nằm dưới thanh Following / For You
DEMO_H = 1140; BAND_DEMO = round(DEMO[2] + DEMO_H * DEMO[0])   # chiều cao khung demo, mép trên dải bước
LAY = {"cutout": fit(TOP, 1110), "card": fit(CLEAR_TOP - 4, 1345), "screenfull": DEMO}

def covered(x0, y0, x1, y1):
    """Tên thứ che lên ô chữ này, hoặc None."""
    if x0 < CROP[0] or x1 > CROP[1]: return "mép màn hình cắt mất"
    if y0 < TOP - 2: return "thanh Following / For You"
    for n, (a, b, c, d) in HARD.items():
        if x0 < c and x1 > a and y0 < d and y1 > b: return n

def paint(im):
    """Vẽ mô phỏng giao diện TikTok lên khung hình 1080x1920: đỏ luôn che, vàng có lúc che, xám là phần bị cắt hai bên."""
    import cv2
    o = im.copy()
    for z, c in ((SOFT, (0, 190, 255)), (HARD, (40, 40, 230))):
        for a, b, q, d in z.values(): cv2.rectangle(o, (a, b), (q, d), c, -1)
    o[:, :CROP[0]] = 110; o[:, CROP[1]:] = 110
    return cv2.addWeighted(o, .42, im, .58, 0)

def frame(p, t=0):
    import cv2
    c = cv2.VideoCapture(str(p)); c.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, f = c.read()
    if not ok: raise SystemExit(f"Không đọc được {p} ở giây {t}")
    return f

def measure(shot, video, at=None):
    """Dò ảnh chụp TikTok ứng với khung nào của video, suy ra tỉ lệ phóng và phần bị cắt. Dùng phần giữa ảnh, chỗ không có nút."""
    import cv2, numpy as np
    from PIL import Image
    s = cv2.cvtColor(np.array(Image.open(shot).convert("RGB")), cv2.COLOR_RGB2GRAY); h, w = s.shape; x, y = int(w * .36), int(h * .22); T = s[y:int(h * .51), x:int(w * .74)]
    dur = probe(video)["duration"]; ts = [at] if at is not None else list(np.arange(.5, dur, 1.0)); best = (-1,)
    def go(ts, ss):
        nonlocal best
        for t in ts:
            if not 0 <= t < dur: continue
            g = cv2.cvtColor(frame(video, t), cv2.COLOR_BGR2GRAY)
            for k in ss:
                q = cv2.resize(g, None, fx=w / W * k, fy=w / W * k, interpolation=cv2.INTER_AREA)
                if q.shape[0] < T.shape[0] or q.shape[1] < T.shape[1]: continue
                _, v, _, l = cv2.minMaxLoc(cv2.matchTemplate(q, T, cv2.TM_CCOEFF_NORMED))
                if v > best[0]: best = (v, w / W * k, t, x - l[0], y - l[1])
    go(ts, np.arange(1, 1.22, .02)); go(np.arange(best[2] - .8, best[2] + .9, .2), best[1] * W / w + np.arange(-.02, .021, .002))
    v, k, t, dx, dy = best
    print(f"khớp {v*100:.1f}% ở giây {t:.1f}" + ("" if v > .93 else "  KHÔNG CHẮC: chọn ảnh có hình rõ, hoặc ghi thêm giây"))
    print(f"video = (ảnh x + {-dx}) / {k:.4f}, (ảnh y + {-dy}) / {k:.4f}. Thấy được x {round(-dx/k)} đến {round((w-dx)/k)}")
    return k, dx, dy

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["show"]:
        import cv2
        im = cv2.imread(a[1]) if Path(a[1]).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") else frame(a[1], float(a[2]) if len(a) > 2 else 0)
        cv2.imwrite(str(WORK / "zones_check.jpg"), paint(im)); print("workspace/zones_check.jpg")
    elif a[:1] == ["measure"]: measure(a[1], a[2], float(a[3]) if len(a) > 3 else None)
    else:
        for t, z in (("LUÔN CHE", HARD), ("CÓ LÚC CHE", SOFT)):
            for n, b in z.items(): print(f"{t:11} {n:30} x {b[0]}-{b[2]}  y {b[1]}-{b[3]}")
        for n, (s, dx, dy) in LAY.items(): print(f"{n:11} hình {s*100:.0f}%, từ y {round(ART[0]*s+dy)} đến {round(ART[1]*s+dy)}, phụ đề y {CAP[n]}")
