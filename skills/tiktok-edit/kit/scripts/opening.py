"""Soát 3 giây đầu (Justin 31/12/2026): khung hình đầu tiên đã đọc được tiêu đề, và hình phải đổi ít nhất một lần trong 3 giây.
Đo trên chính các lớp hình vẽ, nên phụ đề đổi chữ và miệng người nói không được tính là "hình đổi".
Mở lại video cũ để sửa một chỗ nhỏ, không đụng phần mở đầu: ghi "opening_check": false trong plan."""
from pathlib import Path
import io
import numpy as np
from PIL import Image
from common import *
import render_template as rt, world

LIMIT, EDGE = 3.0, .35       # phải có thay đổi trước giây LIMIT; trước EDGE thì coi như thuộc khung đầu
SHARE = .008                 # phần diện tích khung hình khác đi thì mới tính; nét rung và tia sáng nhỏ dưới mức này
BIG = 66                     # chữ cao từ đây (px) mới là tiêu đề
MOVING = ("broll", "screenfull", "screen", "split", "screencard")

def shrink(im): return np.asarray(im.convert("RGB").resize((108, round(108 * im.height / im.width)), Image.BOX)).astype(int)
def share(a, b): return float((np.abs(a - b).max(2) > 48).mean())

TEXT = """()=>[...document.querySelectorAll('body *')].filter(e=>!['SCRIPT','STYLE'].includes(e.tagName)&&(e.tagName==='text'||[...e.childNodes].some(n=>n.nodeType===3&&n.data.trim()))).map(e=>{let o=1;for(let q=e;q&&q.nodeType===1;q=q.parentNode){const c=getComputedStyle(q);o*=c.display==='none'||c.visibility==='hidden'?0:+c.opacity}
  const r=e.getBoundingClientRect();return {t:e.textContent.trim().slice(0,40),o,h:r.height,x:(r.left+r.right)/2,y:(r.top+r.bottom)/2}}).filter(b=>b.t.length>2&&b.x>0&&b.x<1080&&b.y>0&&b.y<1920)"""

def pages(P, L):
    """(trang, giây bắt đầu, cách tua, dài bao lâu) của mọi hình vẽ có mặt trong 3 giây đầu."""
    out = [(world.stage(P, g), g["f0"] / FPS, "t=>{window.seekSync(t)}", g["n"] / FPS) for g in P.seg if g.get("view") == "world" and g["f0"] / FPS < LIMIT]
    return out + [(Path(o["file"]).parent, o["at"], "t=>{window.__timelines.root.seek(t)}", o["dur"]) for o in L if o["at"] < LIMIT]

def check(P, L):
    """L: các lớp phủ đã dựng. Trả về dict(title, change, why): chữ đọc được ở khung đầu, giây hình đổi lần đầu, lý do."""
    title, ch = "", []
    ch += [(g["f0"] / FPS, "sang cảnh khác") for g in P.seg[1:] if EDGE < g["f0"] / FPS <= LIMIT]
    ch += [(o["at"], "hình mới hiện ra") for o in L if EDGE < o["at"] <= LIMIT]
    g = P.seg[0]
    if g.get("view") in MOVING and Path(str(g.get("broll", "x.mp4"))).suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp", ".heic"): ch.append((EDGE, "mở bằng cảnh quay thật"))
    pg = rt._page()
    for d, at, seek, n in pages(P, L):
        pg.goto((Path(d) / "index.html").resolve().as_uri()); pg.evaluate("document.fonts.ready.then(()=>true)")
        if at < .05:
            pg.evaluate(seek, 0); big = [b for b in pg.evaluate(TEXT) if b["o"] > .9 and b["h"] >= BIG]
            if big and not title: title = max(big, key=lambda b: b["h"])["t"]
        shot = lambda t: (pg.evaluate(seek, t), shrink(Image.open(io.BytesIO(pg.screenshot(type="png")))))[1]
        a = None; t = EDGE
        while t <= min(LIMIT - at, n - .45) + 1e-6:   # tiêu đề tự tắt đi ở cuối thẻ thì không tính là hình đổi
            b = shot(t); a = b if a is None else a
            if share(a, b) > SHARE: ch.append((at + t, "hình thay đổi")); break
            t += .15
    ch.sort(); return dict(title=title, change=round(ch[0][0], 2) if ch else None, why=ch[0][1] if ch else "")

def errors(r):
    """Lời báo lỗi, trống là đạt."""
    e = []
    if not r["title"]: e.append("khung đầu tiên chưa đọc được tiêu đề to (chữ phải rõ ngay từ giây 0, không hiện mờ dần)")
    if r["change"] is None: e.append(f"{LIMIT:.0f} giây đầu hình không đổi: đưa khoảnh khắc hay nhất của cảnh lên sớm hơn")
    return e
