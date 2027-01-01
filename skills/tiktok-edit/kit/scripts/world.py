"""Đoạn view "world": cả đoạn là một thế giới liền, máy quay đi giữa các trạm, khung người nói đổi hình (Justin 31/12/2026).
Trong plan: {"view":"world","world":"workspace/draw/01_ten.js","clips":{"demo":{"file":"workspace/demo/a.mp4","start":0,"at":2.3,"dur":5,"crop":[0,130,1080,840]}}}
Cách viết file cảnh: đầu file assets/motion_templates/_world/pre.js. Mọi hình ra dạng khung jpg trong workspace/render, build.py ghép tiếp phụ đề và tiếng.
  python scripts/world.py            # soát mọi đoạn world trong plan: máy quay, tay chân, chữ"""
import hashlib, re, sys
import cv2, numpy as np
from common import *
import render_template as rt, joints, physics, zones

WT = TPL / "_world"; DR = TPL / "draw"; R = WORK / "render"
# Giới hạn cho đỡ mỏi mắt (Justin 31/12/2026: "tém lại một chút", người xem có cả người lớn tuổi)
CALM = dict(move=.8, rest=1.0, share=.36, speed=2600, zoom=2.2, face=.5, bursts=3, soft=250, turn=.01, spin=2.5, drift=1.5)   # mỗi lần đi ≥ giây, nghỉ ≥ giây, tổng thời gian đi ≤, tốc độ ≤ px/giây, phóng ≤ lần, khung mặt đổi ≥ giây, bung kín ≤ lần mỗi phút
_h = lambda *a: hashlib.sha1(json.dumps(a, sort_keys=True, default=str).encode()).hexdigest()[:12]
JOBS = max(3, min(6, (os.cpu_count() or 4) - 4))   # số tiến trình chạy cùng lúc, chừa máy cho việc khác

def dur(g): return g["n"] / FPS
def words(P, g):
    """Lời nói của đoạn, tính bằng giây từ đầu đoạn."""
    return [[P.fix.get(i, w["w"]), round(max(0, w["s"] - g["start"]) / P.sp, 3), round((min(g["end"], w["e"]) - g["start"]) / P.sp, 3)] for i, w in enumerate(P.words) if not w.get("cut") and g["start"] <= (w["s"] + w["e"]) / 2 < g["end"] and P.fix.get(i, w["w"])]

def _par(jobs, name):
    J = [subprocess.Popen([sys.executable, str(ROOT / "scripts/world.py"), *map(str, j)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for j in jobs]
    for p in J:
        o, e = p.communicate()
        if p.returncode: raise SystemExit(f"{name} lỗi:\n" + (e or o)[-900:])

def faces(P, g):
    """Khung người nói 1080x1920 đã có màu studio, tường phía trên nối dài. Trả về (thư mục, độ lệch mặt mỗi 0,2 giây)."""
    import build as B, reframe
    o, t = B.src_info(P, g, "face"); st = float(P.p.get("studio", 1)); d = R / ("face-" + _h("v2", sig(absp(o["file"])), round(t, 4), g["n"], P.sp, st)); tk = reframe.track_face(o["file"]); i = probe(absp(o["file"])); k = 1080 / min(i["width"], i["height"]); iw, ih = i["width"] * k, i["height"] * k
    A = np.array([[float(reframe.at(tk, t + x / 5 * P.sp, q)) for q in (1, 2, 3)] for x in range(int(dur(g) * 5) + 2)]); x0, y0, h = np.median(A, 0)
    s = max(1080 / iw, .3167 * 1080 * 1.42 / (h * ih)); top = max(0, 1146 - y0 * ih * s); s = max(s, (1920 - top) / ih) if iw > ih else max(s, 1080 / iw); top = 1920 - ih * s if top + ih * s < 1920 else top
    d.mkdir(parents=True, exist_ok=True); save(d / "meta.json", dict(file=str(o["file"]), t=t, n=g["n"], sp=P.sp, st=st, s=s, x=x0 * iw * s - 540, top=round(top)))
    return d, [[round((a[0] - x0) * iw * s, 1), round(a[1] * ih * s + top - 1146, 1)] for a in A]

def _face(d, k, n):
    """Một phần các khung (tiến trình con)."""
    import build as B, compose as cp, reframe, studio
    m = load(Path(d) / "meta.json"); N = m["n"]; lo, hi = N * k // n, N * (k + 1) // n; a0 = max(0, lo - 4); r = B.Reader(absp(m["file"]), m["t"] + a0 * m["sp"] / FPS, hi - a0, 1080, rate=m["sp"])
    ms = cp.Masker(f"{d}|{k}|{n}"); tk = reframe.track_face(m["file"]); sr = studio.ref(studio.takes(m["file"]), m["t"]) if m["st"] else None; s, top = m["s"], m["top"]; rng = np.random.default_rng(1)
    nz = [cv2.GaussianBlur(rng.normal(0, 3.2, (top + 74, W, 1)).astype(np.float32), (0, 0), .8)[..., None] for _ in range(4)] if top else None
    for i in range(a0, hi):
        im = r.read(); j = i - a0; mk = ms.get(j, im)
        if i < lo: continue
        if m["st"]: im = studio.grade(im, mk, [float(reframe.at(tk, m["t"] + i * m["sp"] / FPS, q)) for q in (1, 2)], sr, m["st"])
        c = cv2.warpAffine(im, np.float32([[s, 0, -m["x"]], [0, s, top]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        if top:   # tường phía trên: lấy màu hàng tường ngay dưới mép, làm mờ, thêm hạt như máy quay
            q = cv2.GaussianBlur(c[top + 64:top + 124].astype(np.float32).mean(0, keepdims=True), (0, 0), 60); T_ = top + 74; y = np.linspace(0, 1, T_)[:, None, None]; w = np.clip((np.arange(T_) - top - 4) / 70, 0, 1)[:, None, None]
            c[:T_] = np.clip((q * (.90 + .10 * y) + nz[i % 4]) * (1 - w) + c[:T_] * w, 0, 255)
        cv2.imwrite(f"{d}/{i:05d}.jpg", c, [1, 92])
    r.close()

def clips(P, g, make=False):
    """Khung hình của các clip chèn trong cảnh. make: xuất khung thật (chỉ cần lúc dựng)."""
    out = {}
    for name, c in (g.get("clips") or {}).items():
        f = absp(c["file"]); n = round(c["dur"] * FPS); d = R / ("clip-" + _h(sig(f), c)); a = [FFMPEG, "-v", "error", "-y"]
        at = c["at"] if not isinstance(c["at"], str) else next((w[1] for w in words(P, g) if w[0].lower().startswith(c["at"].lower())), 0)
        if not f.exists(): raise SystemExit(f"Đoạn {g['i'] + 1}: không thấy clip {c['file']}")
        if make and not (d / "ok").exists():
            d.mkdir(parents=True, exist_ok=True); vf = [f"setpts=PTS/{c.get('rate', 1)}", f"fps={FPS}"] + ([f"crop={c['crop'][2]}:{c['crop'][3]}:{c['crop'][0]}:{c['crop'][1]}"] if c.get("crop") else [])
            run([*a, "-ss", c.get("start", 0), "-i", f, "-vf", ",".join(vf), "-frames:v", n, "-q:v", 2, "-start_number", 0, d / "%05d.jpg"]); k = len(list(d.glob("*.jpg")))
            if not k: raise SystemExit(f"Clip {c['file']} không có hình ở giây {c.get('start', 0)}")
            [shutil.copy(d / f"{k-1:05d}.jpg", d / f"{j:05d}.jpg") for j in range(k, n)]; (d / "ok").write_text("1")   # clip ngắn hơn thì giữ khung cuối
        out[name] = dict(dir=f"../{d.name}", at=round(at, 3), n=n)
    return out

def ensure(P, g):
    """Xuất hình người nói và clip trước khi chụp cảnh."""
    clips(P, g, True)
    if re.search(r"\bface\(", absp(g["world"]).read_text()):
        d, _ = faces(P, g)
        if not (d / "ok").exists(): _par([("--face", d, k, JOBS) for k in range(JOBS)], "Lấy hình người nói"); (d / "ok").write_text("1")

def stage(P, g):
    """Dựng trang của đoạn, trả về thư mục."""
    code = absp(g["world"]).read_text(); fd, trk = faces(P, g) if re.search(r"\bface\(", code) else (None, [[0, 0]]); cl = clips(P, g); ws = words(P, g)
    src = [(f.name, f.read_text()) for f in (WT / "pre.js", WT / "post.js", DR / "index.html", DR / "ink.js", DR / "hairline.js", TPL / "_shared/kit.js", KIT / "brand.json")]; op = g["f0"] == 0; d = R / ("world-" + _h(code, src, ws, trk, cl, str(fd), g["n"], op, P.phys))
    if (d / "index.html").exists(): return d
    d.mkdir(parents=True, exist_ok=True); rt.brand_files(d)
    for f in ("hairline.js", "ink.js"): shutil.copy(DR / f, d / f)
    for f in ("kit.js", "kit.css", "gsap.min.js"): shutil.copy(TPL / "_shared" / f, d / f)
    h = (DR / "index.html").read_text(); cut = h.index("if(V.card) R(S,-700"); h = h[:cut]
    for a, b in (("const {V,D}=KIT", "const {V,D}=KIT; let LV=[]; const _none=0"), ('S=document.getElementById("s"), NS', "NS"), ("/* Chỉ có bút vẽ", 'let S=document.getElementById("s"); /* Chỉ có bút vẽ')):
        if a not in h: raise SystemExit(f"Template draw đã đổi, không ghép được cảnh world ({a[:30]})")
        h = h.replace(a, b, 1)
    h, n = re.subn(r'const live=\(t,d,fn,ease="none"\)=>\{.*?\};\n', "const live=(t,d,fn)=>{ fn(0); LV.push([t,d,fn]); };\n", h, count=1)
    if n != 1: raise SystemExit("Template draw đã đổi, không ghép được cảnh world (live)")
    j = lambda x: json.dumps(x, ensure_ascii=False)
    (d / "vars.js").write_text(f"window.VARS={{ink:true,open:{'true' if op else 'false'}}};window.DUR={dur(g)};window.WORDS={j(ws)};window.TRK={j(trk)};window.CLIPS={j(cl)};" + (f"window.FACES={{dir:'../{fd.name}',n:{g['n']}}};" if fd else ""))
    (d / "index.html").write_text(h + (WT / "pre.js").read_text() + "\n" + code + "\n" + (WT / "post.js").read_text() + "\n</script></body></html>"); return d

def open_(pg, d):
    er = []; on = lambda e: er.append(str(e)); pg.on("pageerror", on); pg.goto((Path(d) / "index.html").resolve().as_uri()); pg.evaluate("window.ready"); pg.remove_listener("pageerror", on)
    if er: raise SystemExit(f"Cảnh world lỗi: {er[0]}")

STATE = joints.STATE.replace("const m=H.g.getScreenCTM(),", "const sm=H.g.getScreenCTM(), m=window.__WORLDG.getScreenCTM().inverse().multiply(sm),").replace("let o=1,cp=false;", "let o=1,cp=false; {const hx=sm.a*H.J['đầu'][0]+sm.c*H.J['đầu'][1]+sm.e; if(hx<-60||hx>1140) o=0;}")
def limbs(pg, d):
    """Soát tay chân theo toạ độ của thế giới vẽ, bỏ phần máy quay đi."""
    a, b = joints.STATE, joints.W; joints.STATE, joints.W = STATE, 10 ** 6
    try: return joints.check(pg, d)
    finally: joints.STATE, joints.W = a, b

def calm(pg, g, I):
    """Đo máy quay. Trả về (lời báo lỗi, tóm tắt)."""
    n = int(dur(g) * 60); C = np.array(pg.evaluate("n=>Array.from({length:n},(_,i)=>{const c=__cam(i/60);return [c.x,c.y,c.z,c.i0,c.r]})", n)); hop = np.diff(C[:, 3]) != 0; dz = np.diff(np.log(C[:, 2])); z = C[1:, 2]; rs = np.abs(np.diff(C[:, 4])) * 60; rs[hop] = 0
    v = np.hypot(np.diff(C[:, 0]) * z, np.diff(C[:, 1]) * z) * 60 + np.abs(dz) * 60 * 620; v[hop] = 0; mv = v > 60; E = np.flatnonzero(np.diff(np.r_[0, mv.astype(int), 0])).reshape(-1, 2); bad = []
    M = [(a / 60, b / 60, float(v[a:b].max()), float(np.exp(abs(np.log(C[min(b, n - 1), 2] / C[a, 2]))))) for a, b in E]
    for a, b, p, k in M:
        if b - a < CALM["move"] * .85 and p > 250: bad.append(f"giây {a:.1f} máy quay đi quá gấp ({b-a:.1f}s, cần ≥ {CALM['move']}s)")
        if p > CALM["speed"]: bad.append(f"giây {a:.1f} máy quay quá nhanh ({p:.0f}px/s, tối đa {CALM['speed']})")
        if k > CALM["zoom"]: bad.append(f"giây {a:.1f} phóng quá mạnh ({k:.1f} lần)")
    if np.abs(C[:, 4]).max() > CALM["turn"]: bad.append(f"máy quay xoay {np.abs(C[:, 4]).max():.1f} độ (tối đa {CALM['turn']})")
    if len(rs) and rs.max() > CALM["spin"]: bad.append(f"giây {rs.argmax()/60:.1f} máy quay xoay quá nhanh ({rs.max():.1f} độ/giây)")
    if pg.evaluate("WD.drift") > CALM["drift"]: bad.append(f"độ trôi quá {CALM['drift']}")
    G = [m for m in M if m[2] > CALM["soft"]]   # lần đi rõ; đẩy chậm thì không cần nghỉ trước sau
    for (a, b, _, _), (c, *_x) in zip(G, G[1:]):
        if c - b < CALM["rest"]: bad.append(f"giây {b:.1f} máy quay chưa nghỉ đủ ({c-b:.1f}s, cần ≥ {CALM['rest']}s)")
    share = float((v > 60).mean()) if len(mv) else 0
    if share > CALM["share"]: bad.append(f"máy quay đi {share*100:.0f}% thời gian (tối đa {CALM['share']*100:.0f}%)")
    F = I["face"]; full = [f for f in F[1:] if f[2] == 0]
    bad += [f"giây {f[0]:.1f} khung mặt đổi quá nhanh ({f[1]}s)" for f in F[1:] if f[1] < CALM["face"]]
    if len(full) > max(1, round(CALM["bursts"] * dur(g) / 60)): bad.append(f"mặt bung kín {len(full)} lần (tối đa {CALM['bursts']} lần mỗi phút)")
    for t in I["cuts"]:
        f = pg.evaluate("t=>{const f=__face(t);return f?[f.u,f.w]:null}", t)
        if not f or f[0] > .02: bad.append(f"giây {t:.1f} máy quay nhảy chỗ lúc mặt chưa kín màn hình")
    return bad, f"máy quay đi {len(G)} lần rõ, {len(M)-len(G)} lần đẩy chậm, {share*100:.0f}% thời gian, xoay tối đa {np.abs(C[:, 4]).max():.1f} độ, nhanh nhất {max([m[2] for m in M], default=0):.0f}px/s"

def texts(pg, I):
    """Chữ trong hình có bị giao diện TikTok đè không, đo ở các khung của bảng hình."""
    hit = {}
    for t, _ in I["shots"]:
        for b in pg.evaluate("""t=>{window.seekSync(t);return [...document.querySelectorAll('svg text')].map(e=>{let o=1;for(let q=e;q&&q.nodeType===1;q=q.parentNode){const c=getComputedStyle(q);o*=c.display==='none'?0:+c.opacity}
          const r=e.getBoundingClientRect();return {t:e.textContent.trim().slice(0,30),o,h:r.height,x0:r.left,y0:r.top,x1:r.right,y1:r.bottom}})}""", t):
            if b["t"] and b["o"] > .9 and b["h"] > 30 and 0 < b["x0"] + b["x1"] < 2 * W and 0 < b["y0"] + b["y1"] < 2 * H and (n := zones.covered(b["x0"], b["y0"], b["x1"], b["y1"])): hit[b["t"]] = f"'{b['t']}' giây {t:.1f} ({n})"
    return list(hit.values())

def swells(I):
    """Khung mặt bung kín hay thu lại mà cảnh chưa đặt tiếng thì tự thêm. Trả về giây ở giữa từng lần đổi."""
    F, out = I["face"], []
    for a, b in zip(F, F[1:]):
        if (a[2] == 0) == (b[2] == 0): continue
        t = round(b[0] + .47 * b[1], 3); kind = "expand" if b[2] == 0 else "shrink"; out.append([t, kind])
        if not any(c["type"] in ("expand", "shrink") and abs(c["t"] - t) < .4 for c in I["cues"]): I["cues"].append(dict(t=t, type=kind, desc="khung mặt bung kín màn hình" if kind == "expand" else "khung mặt thu lại"))
    return out

def info(P, g):
    """Mốc tiếng, phụ đề, khung bảng hình và kết quả soát của đoạn (lưu lại, không soát hai lần)."""
    d = stage(P, g); f = d / "info.json"
    if f.exists(): return load(f)
    pg = rt._page(); open_(pg, d); I = pg.evaluate("window.__info()"); I["shots"] = sorted(I["shots"]) or [[dur(g) / 2, ""]]; I["calm"], I["note"] = calm(pg, g, I); I["limbs"] = limbs(pg, dur(g)); I["physics"] = physics.check(pg, dur(g), absp(g["world"]).read_text()) if P.phys else []; I["unsafe"] = texts(pg, I); I["swells"] = swells(I); save(f, I); return I

def one(P, g, i):
    d = stage(P, g); f = d / f"{i:05d}.jpg"
    if (d / "ok").exists(): return cv2.imread(str(f))
    ensure(P, g); pg = rt._page()
    if pg.url != (d / "index.html").resolve().as_uri(): open_(pg, d)
    pg.evaluate("t=>seek(t)", i / FPS); return cv2.imdecode(np.frombuffer(pg.screenshot(type="png"), np.uint8), 1)

def frames(P, g):
    d = stage(P, g)
    if not (d / "ok").exists(): ensure(P, g); _par([("--render", d, k, JOBS, g["n"]) for k in range(JOBS)], "Dựng cảnh world"); (d / "ok").write_text("1")
    for i in range(g["n"]): yield cv2.imread(str(d / f"{i:05d}.jpg"))

def _render(d, k, n, N):
    pg = rt._page(); open_(pg, d)
    for i in range(N * k // n, N * (k + 1) // n): pg.evaluate("t=>seek(t)", i / FPS); pg.screenshot(path=f"{d}/{i:05d}.jpg", type="jpeg", quality=97)
    rt.close_browser()

def captions(P, g):
    """[(giây trong đoạn, (y phụ đề, chữ mực, ẩn))]: chỗ đặt và màu phụ đề đổi theo cảnh."""
    if not absp(g["world"]).exists(): return [(0, (1142, True, False))]
    I = info(P, g); F = I["face"]; full = lambda t: next((f[2] == 0 for f in reversed(F) if t >= f[0] + f[1] / 2), bool(F) and F[0][2] == 0); on = lambda t, L: any(a <= t < b for a, b in L)
    T = sorted({0, *[f[0] + f[1] / 2 for f in F], *[x for L in (I["dark"], I["nocap"]) for q in L for x in q if x is not None]}); out = []
    for t in T:
        if not 0 <= t < dur(g): continue
        t_ = t + 1e-4; m = (1290, False, on(t_, I["nocap"])) if full(t_) else (I["capY"], not on(t_, I["dark"]), on(t_, I["nocap"]))
        if not out or out[-1][1] != m: out.append((round(t, 3), m))
    return out

def report(P):
    for g in P.seg:
        if g.get("view") != "world": continue
        I = info(P, g); print(f"đoạn {g['i']+1}: {I['note']}"); [print("  MÁY QUAY:", x) for x in I["calm"]]; joints.report(f"đoạn {g['i']+1}", I["limbs"]); physics.report(f"đoạn {g['i']+1}", I["physics"]); I["unsafe"] and print("  NGOÀI VÙNG:", "; ".join(I["unsafe"]))

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--face"]: _face(a[1], int(a[2]), int(a[3]))
    elif a[:1] == ["--render"]: _render(a[1], int(a[2]), int(a[3]), int(a[4]))
    else:
        import build as B
        report(B.Plan(load(WORK / "plan.json"))); rt.close_browser()
