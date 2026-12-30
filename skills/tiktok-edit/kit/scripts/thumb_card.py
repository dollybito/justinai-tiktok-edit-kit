"""Đổi thẻ phía trên của khung thumbnail theo loại video (Justin 31/12/2026: không phải video nào cũng thuộc series).

  python scripts/thumb_card.py "Tính năng mới" "Claude *Khám phá*"                              # video về tính năng: nhãn + tên tính năng
  python scripts/thumb_card.py "Series" "AI *Vỡ Lòng*" "Cho Dân *Văn Phòng*"             # chỉ cho tập thuộc series
  python scripts/thumb_card.py "Tính năng mới" "Claude *Khám phá*" "" "Giới thiệu"     # thêm dòng nhỏ phía trên tên
Vẽ lại phần nền giấy và thẻ trên đỉnh đầu của workspace/thumb_frame.png, người giữ nguyên. Xong chạy thumbnail.py make."""
import sys
import cv2, numpy as np
from common import *
import compose, render_template as rt

# Nhãn đen và thẻ tiêu đề: JetBrains Mono viết hoa hết (Justin 31/12/2026). Câu hook bên dưới vẫn là Plus Jakarta Sans
import base64
_f = lambda n: base64.b64encode((KIT / "fonts_mono" / n).read_bytes()).decode()
CSS = "".join(f"@font-face{{font-family:JBM;font-weight:{w};src:url(data:font/ttf;base64,{_f(n)})}}" for w, n in ((700, "JetBrainsMono-Bold.ttf"), (800, "JetBrainsMono-ExtraBold.ttf"))) + """
#kick,.l1,.l2{font-family:JBM!important;text-transform:uppercase;font-variant-ligatures:none}
#kick{font-size:34px;letter-spacing:.05em;word-spacing:-.15em} .l1{font-size:88px;font-weight:800;letter-spacing:-.03em;word-spacing:-.2em;line-height:1.2} .l1 em{padding:0 16px;margin-left:0} .l2{font-weight:700;font-size:58px;letter-spacing:-.02em;word-spacing:-.15em;line-height:1.2}"""

def card(kicker, line1, line2="", lead=""):   # lead: dòng nhỏ nằm trên tên, ví dụ "Giới thiệu". Khung rộng theo chữ (Justin 31/12/2026: đã thử khung cố định rồi quay lại bản này)
    d, _ = rt.stage("series_title", {"kicker": kicker, "line1": line1, "line2": line2 or lead or " ", "y": 250, "squares": False, "exit": False}, 3)
    pg = rt._page(); pg.goto((Path(d) / "index.html").as_uri()); pg.evaluate("document.fonts.ready.then(()=>1)")
    pg.evaluate("()=>{window.__timelines.root.seek(2.4)}")
    pg.add_style_tag(content=CSS + ("#card{display:flex;flex-direction:column-reverse;align-items:center;padding:26px 44px 38px} .l2{font-size:46px;margin:0 0 20px}" if lead else "" if line2 else "#l2{display:none}"))
    pg.evaluate("Promise.all([700,800].map(w=>document.fonts.load(w+' 40px JBM','Ổ'))).then(()=>1)")
    b = pg.evaluate("(()=>{const b=document.querySelector('#card').getBoundingClientRect();return [b.left,b.top,b.right,b.bottom]})()")
    f = WORK / "thumb_card.png"; pg.screenshot(path=str(f), omit_background=True); rt.close_browser(); return cv2.imread(str(f), -1), b

if __name__ == "__main__":
    a = sys.argv[1:]; F = WORK / "thumb_frame.png"; im = cv2.imread(str(F)); bg = compose.bg_image("paper"); old = cv2.imread(str(ROOT / "assets/backgrounds/series_paper.png"))
    c, b = card(*a[:4]); assert b[0] >= 72 and b[2] <= 1008, f"thẻ rộng quá: {b}"
    # phần trên đỉnh đầu: hàng đầu tiên có người, chừa 6 px
    e = (np.abs(im[640:].astype(int) - old[640:]).sum(2) > 24).sum(1) > 3; y = 640 + int(np.argmax(e)) - 6
    al = c[..., 3:].astype(np.float32) / 255; new = bg * (1 - al) + c[..., :3].astype(np.float32) * al
    k = np.clip((y - np.arange(H, dtype=np.float32)) / 40, 0, 1)[:, None, None]; cv2.imwrite(str(F), np.clip(im * (1 - k) + new * k, 0, 255).astype(np.uint8))
    print("Thẻ", [round(v) for v in b])
