"""Render một template HTML thành video nền trong suốt (ProRes 4444).
Dùng Hyperframes; nếu lỗi thì tự chuyển sang Playwright + FFmpeg.

  python scripts/render_template.py hook_title --dur 3 --vars '{"title":"..."}' --out workspace/overlays/hook.mov
  python scripts/render_template.py --demo            # render thử mọi template
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path
from common import *
import zones, joints, physics

HF = ROOT / ".tools/hyperframes/node_modules/.bin" / ("hyperframes.cmd" if os.name == "nt" else "hyperframes")

def brand_files(d):
    """Chép font, màu, logo thương hiệu vào thư mục render."""
    css = ""
    for f in sorted((KIT / "fonts").iterdir()):
        if f.suffix in (".ttf", ".otf"):
            shutil.copy(f, d / f.name)
            wt = next((w for k, w in (("SemiBold", 600), ("Bold", 700), ("Medium", 500)) if k in f.stem), 400)   # một họ chữ, đủ các độ đậm thật
            css += f"@font-face{{font-family:'{BRAND['fonts']['family']}';font-weight:{wt};src:url('{f.name}')}}\n"
    css += ":root{" + "".join(f"--c-{k}:{v};" for k, v in COL.items())
    css += f"--f-head:{BRAND['fonts']['heading_css']};--f-body:{BRAND['fonts']['body_css']}}}"
    (d / "brand_vars.css").write_text(css)
    for k in ("on_dark", "on_light"):
        shutil.copy(KIT / BRAND["logo"][k], d / f"logo_{k}.svg")

def stage(name, vars_, dur):
    """Gom template, font, logo, dữ liệu vào một thư mục riêng để render."""
    src = TPL / name
    if not (src / "index.html").exists():
        raise SystemExit(f"Không có template '{name}'. Hiện có: {', '.join(list_templates())}")
    dur = round(dur * FPS) / FPS
    if "draw" in vars_: vars_ = dict(vars_, draw=str(vars_["draw"]), code=Path(absp(vars_["draw"])).read_text())   # hình vẽ riêng của cảnh: đổi nét vẽ thì render lại
    h = hashlib.sha1()
    for f in sorted([*src.rglob("*"), *(TPL / "_shared").rglob("*"), KIT / "brand.json"]):
        if f.is_file(): h.update(f.read_bytes())
    h.update(json.dumps([vars_, dur], sort_keys=True).encode())
    key = f"{name}-{h.hexdigest()[:10]}"
    d = WORK / "render" / key
    if d.exists(): return d, dur
    d.mkdir(parents=True)
    for f in [*src.iterdir(), *(TPL / "_shared").iterdir()]:
        if f.is_file(): shutil.copy(f, d / f.name)
    brand_files(d)
    (d / "vars.js").write_text(f"window.VARS={json.dumps(vars_, ensure_ascii=False)};window.DUR={dur};")
    html = (d / "index.html").read_text()
    html = re.sub(r'data-duration="[^"]*"', f'data-duration="{dur}"', html, count=1)
    if q := vars_.get("lay"):   # thu và dời cả hình theo khung có mặt người (build.LAY), vẫn là nét vector nên không mờ
        html, n1 = re.subn(r'(<div id="root"[^>]*>)', rf'\1<div style="position:absolute;left:0;top:0;width:1080px;height:1920px;transform-origin:0 0;transform:translate({q[1]}px,{q[2]}px) scale({q[0]})">', html, count=1)
        html, n2 = re.subn(r'<script src="vars.js">', '</div><script src="vars.js">', html, count=1)
        if n1 + n2 != 2: raise SystemExit(f"Không dời được hình của template {name}")
    (d / "index.html").write_text(html)
    return d, dur

def list_templates():
    return sorted(p.parent.name for p in TPL.glob("*/meta.json") if (p.parent / "index.html").exists())

_PW = {}
def _page():
    if "page" not in _PW:
        from playwright.sync_api import sync_playwright
        _PW["pw"] = sync_playwright().start()
        _PW["browser"] = _PW["pw"].chromium.launch()
        _PW["page"] = _PW["browser"].new_page(viewport={"width": W, "height": H})
    return _PW["page"]
def close_browser():
    if _PW: _PW["browser"].close(); _PW["pw"].stop(); _PW.clear()

def inspect(d, dur):
    """Đọc mốc âm thanh của template và đo chữ có nằm trong vùng an toàn không."""
    pg = _page(); errs = []
    on = lambda e: errs.append(str(e)); pg.on("pageerror", on)
    pg.goto((d / "index.html").as_uri()); pg.evaluate("document.fonts.ready")
    pg.remove_listener("pageerror", on)
    if errs: raise SystemExit(f"Template lỗi: {errs[0]}")
    cues = pg.evaluate("window.__cues||[]")
    boxes = pg.evaluate("""t=>{window.__timelines.root.seek(t);return [...document.querySelectorAll('.safe')].map(e=>{
      const r=document.createRange(); r.selectNodeContents(e); const a=e.getBoundingClientRect(), b=e.tagName==='IMG'?a:r.getBoundingClientRect();
      return {text:(e.textContent||e.id).trim().slice(0,40),x0:Math.min(a.left,b.left),y0:a.top,x1:Math.max(a.right,b.right),y1:a.bottom}})}""", max(0, dur - .3))
    bad = [b for b in boxes if b["x0"] < SAFE["x0"] - 1 or b["x1"] > SAFE["x1"] + 1 or b["y0"] < SAFE["y0"] - 1 or b["y1"] > SAFE["y1"] + 1]
    # mọi chữ trong hình vẽ: có bị nút hay thanh của TikTok đè lên không (Justin 24/12/2026)
    hit = {}
    for t in sorted({dur * .55, dur * .78, max(0, dur - .5)}):   # ba lúc: chữ hiện muộn vẫn bắt được, trước khi thẻ mờ đi
        for b in pg.evaluate("""t=>{window.__timelines.root.seek(t);return [...document.querySelectorAll('svg text')].map(e=>{let o=1;for(let q=e;q&&q.nodeType===1;q=q.parentNode)o*=+getComputedStyle(q).opacity;
          const r=e.getBoundingClientRect();return {text:e.textContent.trim().slice(0,40),o,x0:r.left,y0:r.top,x1:r.right,y1:r.bottom}})}""", t):
            if b["text"] and b["o"] > .9 and b["x1"] > b["x0"] and b["x1"] > 0 and b["x0"] < W and b["y1"] > 0 and b["y0"] < H and (n := zones.covered(b["x0"], b["y0"], b["x1"], b["y1"])): hit[b["text"]] = dict(b, text=f"'{b['text']}' ({n})")
    bad = [b for b in bad if b["text"] not in hit] + list(hit.values())
    return cues, bad, measure(pg, dur)

def measure(pg, dur):
    """Khung thật (điểm ảnh có màu) của lớp phủ khi đã hiện đủ, ngay trước lúc mờ đi: để kiểm tra chồng nhau và khoảng cách tới đầu."""
    import io
    import numpy as np
    from PIL import Image
    pg.evaluate("t=>{window.__timelines.root.seek(t)}", max(0, dur - .45))
    a = np.array(Image.open(io.BytesIO(pg.screenshot(omit_background=True, type="png"))).convert("RGBA"))[:, :, 3]
    ys, xs = np.where(a > 24)
    return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(ys) else None

def render_hf(d, out):
    env = {**os.environ, "DO_NOT_TRACK": "1", "HYPERFRAMES_FFMPEG_PATH": FFMPEG, "HYPERFRAMES_FFPROBE_PATH": FFPROBE}
    r = subprocess.run([str(HF), "render", str(d), "-o", str(out), "--format", "mov", "-f", str(FPS), "--quiet"],
                       capture_output=True, text=True, env=env, timeout=400)
    if r.returncode or not Path(out).exists():
        raise RuntimeError((r.stderr or r.stdout)[-900:])

def render_pw(d, dur, out):
    pg = _page(); pg.goto((d / "index.html").as_uri()); pg.evaluate("document.fonts.ready")
    ff = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "png", "-i", "-",
                           "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", str(out)], stdin=subprocess.PIPE)
    for i in range(round(dur * FPS)):
        pg.evaluate("t=>{window.__timelines.root.seek(t)}", i / FPS)  # ngoặc {}: timeline GSAP có .then(), trả về sẽ treo
        ff.stdin.write(pg.screenshot(omit_background=True, type="png"))
    ff.stdin.close()
    if ff.wait(): raise SystemExit("FFmpeg không ghi được lớp phủ")

def render(name, vars_, dur, out=None, engine="auto"):
    d, dur = stage(name, vars_, dur)
    out = Path(out) if out else d / "out.mov"
    out.parent.mkdir(parents=True, exist_ok=True)
    cues, bad, box = inspect(d, dur)
    limbs = joints.check(_page(), dur) if name == "draw" else []   # tay chân nhân vật (Justin 25/12/2026)
    phys = physics.check(_page(), dur, Path(absp(vars_["draw"])).read_text()) if name == "draw" and vars_.get("physics") and vars_.get("draw") else []   # vật lý (Justin 02/01/2027)
    used = "cache"
    if not (out.exists() and out.parent == d):
        used = "hyperframes"
        try:
            if engine == "playwright": raise RuntimeError("chọn playwright")
            render_hf(d, out)
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as e:
            if engine == "hyperframes": raise SystemExit(f"Hyperframes lỗi: {e}")
            if engine == "auto": print(f"  Hyperframes không chạy được, dùng Playwright. Lý do: {str(e)[-300:]}")
            used = "playwright"; render_pw(d, dur, out)
    return dict(file=str(out), dur=dur, cues=cues, unsafe=bad, engine=used, box=box, joints=limbs, physics=phys)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name", nargs="?"); ap.add_argument("--vars", default="{}"); ap.add_argument("--dur", type=float, default=3)
    ap.add_argument("--out"); ap.add_argument("--engine", default="auto", choices=["auto", "hyperframes", "playwright"])
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    if a.demo:
        pass_ = True
        for n in ([a.name] if a.name else list_templates()):
            r = render(n, load(TPL / n / "meta.json")["vars"], a.dur, engine=a.engine)
            png = WORK / "render" / f"demo_{n}.png"
            run([FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", f"color=0x4C4C4C:s={W}x{H}", "-ss", a.dur * .7, "-i", r["file"],
                 "-filter_complex", "[0][1]overlay", "-frames:v", "1", png])
            print(n, r["engine"], "cue:", len(r["cues"]), "ngoài vùng an toàn:", r["unsafe"] or "không")
    else:
        v = load(a.vars) if a.vars.endswith(".json") else json.loads(a.vars)
        print(json.dumps(render(a.name, v, a.dur, a.out, a.engine), ensure_ascii=False, indent=1))
    close_browser()
