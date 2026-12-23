"""Quay trang web thành B-roll dọc 1080x1920: khung điện thoại, chữ lớn, cuộn mượt, tô sáng đoạn cần nhấn.

  python scripts/broll_web.py                      # làm hết link trong input_raw/links.txt
  python scripts/broll_web.py --url https://... --highlight "câu cần tô" --dur 4
Mỗi dòng links.txt:  URL | đoạn cần tô sáng | số giây      (hai phần sau có thể bỏ trống)
"""
import argparse, re
import cv2, numpy as np
from common import *

VW, VH, DPR = 400, 711, 2.7   # rộng 400px như điện thoại, ảnh ra đúng 1080px
BLOCK = re.compile(r"just a moment|verify you are human|verifying you are|captcha|access denied|unusual traffic|are you a robot|attention required|403 forbidden", re.I)
FIND = r"""q=>{const n=s=>s.normalize('NFC').toLowerCase().replace(/[“”]/g,'"').replace(/[‘’]/g,"'");const w=document.createTreeWalker(document.body,4);let t='',map=[],x;
while(x=w.nextNode()){const r=x.parentElement;if(!r||['SCRIPT','STYLE','NOSCRIPT'].includes(r.tagName)||!r.getClientRects().length)continue;const v=x.data;let sp=/\s$/.test(t);for(let i=0;i<v.length;i++){const c=/\s/.test(v[i])?' ':v[i];if(c===' '&&sp)continue;sp=c===' ';t+=c;map.push([x,i])}}
const full=n(t);t=full.length===map.length?full:Array.from({length:t.length},(_,i)=>{const c=n(t[i]);return c.length===1?c:t[i]}).join('');const k=t.indexOf(n(q).replace(/\s+/g,' ').trim());if(k<0||t.length!==map.length)return null;const L=n(q).replace(/\s+/g,' ').trim().length;
const r=document.createRange();r.setStart(map[k][0],map[k][1]);r.setEnd(map[k+L-1][0],map[k+L-1][1]+1);
const b=[...r.getClientRects()].filter(a=>a.width>2&&a.height>6).map(a=>[a.left,a.top+scrollY,a.right,a.bottom+scrollY]).sort((a,b)=>a[1]-b[1]||a[0]-b[0]);const o=[];
for(const a of b){const p=o[o.length-1];if(p&&Math.abs((p[1]+p[3])/2-(a[1]+a[3])/2)<(a[3]-a[1])*.6){p[0]=Math.min(p[0],a[0]);p[2]=Math.max(p[2],a[2]);p[1]=Math.min(p[1],a[1]);p[3]=Math.max(p[3],a[3])}else o.push(a)}return o}"""
# Ẩn bảng cookie và thanh dính (chỉ ẩn khỏi hình, không bấm đồng ý gì)
CLEAN = r"""()=>{for(const e of document.querySelectorAll('body *')){const s=getComputedStyle(e);if((s.position==='fixed'||s.position==='sticky')&&e.getBoundingClientRect().height>0){if(s.position==='sticky')e.style.setProperty('position','static','important');else e.style.setProperty('display','none','important')}}
for(const e of [document.documentElement,document.body]){e.style.setProperty('overflow','visible','important')}}"""
ease = lambda x: (lambda x: x * x * (3 - 2 * x))(min(1, max(0, x)))

def shoot(br, url, hl, dur, out):
    if not re.match(r"https?://|file://", url): url = "https://" + url
    cx = br.new_context(viewport=dict(width=VW, height=VH), device_scale_factor=DPR, is_mobile=True, has_touch=True, locale="vi-VN",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1", reduced_motion="reduce")
    pg = cx.new_page()
    try:
        try: r = pg.goto(url, wait_until="domcontentloaded", timeout=30000)
        except Exception as e: return dict(url=url, ok=False, why="không mở được: " + str(e).splitlines()[0][:120])
        try: pg.wait_for_load_state("networkidle", timeout=6000)
        except Exception: pass
        head = (pg.title() or "") + " " + pg.evaluate("(document.body?.innerText||'').slice(0,600)")
        if (r and r.status >= 400) or (BLOCK.search(head) and len(pg.evaluate("document.body.innerText")) < 1500):
            return dict(url=url, ok=False, why=f"trang chặn hoặc lỗi (mã {r.status if r else '?'}). Nhờ người dùng chụp màn hình trang này")
        pg.evaluate(CLEAN); full = pg.evaluate("Math.max(document.documentElement.scrollHeight,document.body.scrollHeight)")
        for y in range(0, min(full, 9000), 600): pg.evaluate("y=>window.scrollTo(0,y)", y); pg.wait_for_timeout(50)   # tải ảnh lười
        pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(300); pg.evaluate(CLEAN)
        box = pg.evaluate(FIND, hl) if hl else None; full = pg.evaluate("Math.max(document.documentElement.scrollHeight,document.body.scrollHeight)")
        # đích: đoạn tô sáng nằm khoảng 38% chiều cao, phía trên phụ đề
        tgt = (box[0][1] + box[-1][3]) / 2 - VH * .38 if box else min(VH * .9, full - VH)
        tgt = max(0, min(tgt, full - VH)); start = max(0, tgt - VH * .8) if box else 0
        hgt = min(full, tgt + VH) - start; png = WORK / "broll" / (out.stem + ".png"); png.parent.mkdir(parents=True, exist_ok=True)
        pg.screenshot(path=str(png), clip=dict(x=0, y=start, width=VW, height=max(VH, hgt)), full_page=True)
        title = pg.title()
    finally: cx.close()
    im = cv2.imread(str(png)); im = cv2.resize(im, (W, round(im.shape[0] * W / im.shape[1])), interpolation=cv2.INTER_AREA); k = W / VW
    if im.shape[0] < H: im = np.pad(im, ((0, H - im.shape[0]), (0, 0), (0, 0)), mode="edge")
    lime = np.array([int(COL["lime"][i:i + 2], 16) for i in (5, 3, 1)], np.float32) / 255
    n = round(dur * FPS); mv = min(1.1, dur * .35); y1 = min((tgt - start) * k, im.shape[0] - H); zc = (.5, .5); cues = []; zm = .035
    if box:
        pad = 5 * k / 2.7; R = [(max(0, int(a * k - pad * 2)), int((b - start) * k - pad), min(W, int(c * k + pad * 2)), int((d - start) * k + pad)) for a, b, c, d in box]
        zc = ((min(r[0] for r in R) + max(r[2] for r in R)) / 2 / W, ((R[0][1] + R[-1][3]) / 2 - y1) / H); per = min(.45, 1.1 / len(R)); t0 = mv + .1
        far = max(abs(v / W - .5) for r in R for v in (r[0], r[2])); zm = max(.02, min(.06, .49 / max(.1, far) - 1)); zc = (.5, zc[1])   # phóng vào mà không cắt mép chữ
        cues.append(dict(t=round(t0, 3), type="click", desc="tô sáng câu trên web"))
    ff = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-framerate", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                           "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(out)], stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS; y = y1 * ease(t / mv); z = 1 + zm * ease((t - mv) / max(.5, dur - mv)); f = im
        if box and t >= t0:
            y0a, y1a = max(0, R[0][1]), min(im.shape[0], R[-1][3]); f = im.copy()
            for j, (a, b, c, d) in enumerate(R):
                p = ease((t - t0 - j * per) / per); e = int(a + (c - a) * p)
                if e > a:
                    roi = f[max(0, b):d, a:e].astype(np.float32); dark = roi.mean() < 110
                    f[max(0, b):d, a:e] = (255 * lime * (1 - roi / 255) if dark else roi * lime).astype(np.uint8)
        cx_, cy_ = zc; M = np.float32([[z, 0, W * cx_ * (1 - z)], [0, z, -y * z + H * cy_ * (1 - z)]])
        ff.stdin.write(cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).tobytes())
    ff.stdin.close()
    if ff.wait(): raise SystemExit("Không ghi được B-roll")
    return dict(url=url, ok=True, file=rel(out), dur=n / FPS, title=title, highlight=bool(box), cues=cues, why="" if box or not hl else "không tìm thấy câu cần tô trên trang, chỉ cuộn")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--url"); ap.add_argument("--highlight", default=""); ap.add_argument("--dur", type=float, default=4); ap.add_argument("--name"); a = ap.parse_args()
    jobs = []
    if a.url: jobs = [(a.url, a.highlight, a.dur, a.name)]
    elif (INPUT / "links.txt").exists():
        for l in (INPUT / "links.txt").read_text().splitlines():
            p = [x.strip() for x in l.split("|")]
            if p[0] and not p[0].startswith("#"): jobs.append((p[0], p[1] if len(p) > 1 else "", float(p[2]) if len(p) > 2 and p[2] else a.dur, None))
    if not jobs: raise SystemExit("Không có link. Thêm vào input_raw/links.txt hoặc dùng --url")
    from playwright.sync_api import sync_playwright
    (WORK / "broll").mkdir(parents=True, exist_ok=True); idx = load(WORK / "broll/index.json") if (WORK / "broll/index.json").exists() else {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        for i, (u, h, d, nm) in enumerate(jobs, 1):
            r = shoot(br, u, h, d, WORK / "broll" / f"{nm or re.sub(r'[^a-z0-9]+', '-', re.sub(r'^[a-z]+://(www.)?', '', u.lower()))[:40].strip('-') + f'-{i}'}.mp4")
            print(("OK   " if r["ok"] else "LỖI  ") + (r.get("file") or u), r["why"])
            if r["ok"]: idx[r["file"]] = r
        br.close()
    save(WORK / "broll/index.json", idx)
