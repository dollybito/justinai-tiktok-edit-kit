"""Tự bắt lỗi tay chân của người vẽ (Justin 25/12/2026): đi hết cảnh, soi từng hình (12 hình mỗi giây) và báo chỗ khớp sai.
  python scripts/joints.py [số thẻ ...]                  # soát các cảnh trong plan.json
  python scripts/joints.py --file <cảnh.js> [--dur 5]    # soát thẳng một file vẽ
LỖI: tay với không tới vật, chân với không tới chỗ đứng, khuỷu chĩa lên, khuỷu lật bên, khớp nhảy. Xem lại: điểm đặt tay xa hơn cánh tay (tay chỉ duỗi thẳng ra), chân trượt, tay che mặt."""
import sys
from common import *

NAMES = dict(reach="tay với hụt", short="điểm đặt tay xa hơn cánh tay", foot="chân với hụt", up="khuỷu chĩa lên", flip="khuỷu lật bên đột ngột", jump="khớp nhảy", slide="chân trượt", face="tay che mặt")
HARD = ("reach", "foot", "up", "flip", "jump")
# ngưỡng (px trên màn hình) và phải kéo dài ít nhất bao nhiêu hình mới tính
LIM = dict(short=(30, 3), reach=(14, 2), foot=(16, 2), up=(16, 2), flip=(70, 1), jump=(260, 1), slide=(7, 4), face=(1, 5))
STATE = """t=>{window.__timelines.root.seek(t);return (window.__hu||[]).map((H,i)=>{const m=H.g.getScreenCTM(),P=p=>[m.a*p[0]+m.c*p[1]+m.e,m.b*p[0]+m.d*p[1]+m.f],q=H.q;let o=1,cp=false;
 for(let e=H.g;e&&e.nodeType===1;e=e.parentNode){const c=getComputedStyle(e);o*=+c.opacity;if(c.display==='none')o=0;if(e.getAttribute('clip-path'))cp=true}
 const hd=P(H.J['đầu']),k=Math.hypot(m.a,m.b);return {who:(H.o.who||'người')+(i?'#'+(i+1):''),o,cp,k,f:Math.sign(m.a)||1,tu:H.tu,hip:P([q.hx,q.hy]),head:hd,
 arm:['l','r'].map(n=>({s:P(H['s'+n]),e:P(H['e'+n]),w:P(H['w'+n]),p:P(H['p'+n]),miss:(H['m'+n]||0)*k,sh:(H['n'+n]||0)*k,bk:q['z'+n]>.5,u:q['u'+n],fo:q['o'+n]})),
 leg:H.F.map((F,j)=>({k:P(F.k),b:P(F.b),miss:(F.far||0)*k,g:P(F.slip),y:F.slip[1],an:q[j?'far':'fal']||0}))}})}"""

def check(pg, dur):
    """Trang đã mở sẵn cảnh. Trả về [{loại, ai, từ, tới, mức}]."""
    from math import hypot
    n = int(dur * 12); prev, hit = {}, {}
    def add(kind, who, t, v): hit.setdefault((kind, who), []).append((t, v))
    for i in range(n + 1):
        t = min(dur - .01, i / 12 + .01)
        S = pg.evaluate(STATE, t)
        if not S: return []
        for h in S:
            w, k = h["who"], h["k"]; a = prev.get(w); prev[w] = h
            if h["o"] < .5 or not -60 < h["head"][0] < W + 60: prev.pop(w); continue
            for j, A in enumerate(h["arm"]):
                nm = f"{w} tay {'trái' if j == 0 else 'phải'}"; s, e, r = A["s"], A["e"], A["w"]
                if A["miss"] > LIM["reach"][0]: add("reach", nm, t, A["miss"])
                if A["sh"] > LIM["short"][0]: add("short", nm, t, A["sh"])
                dx, dy = r[0] - s[0], r[1] - s[1]
                if not A["bk"] and abs(dx) > abs(dy) and dy < 60 * k and abs(dx) > 60 * k and A["fo"] > .85 and A["u"] > .85:
                    u = max(0, min(1, (e[0] - s[0]) / dx)); up = (s[1] + dy * u) - e[1]
                    if up > LIM["up"][0] * k: add("up", nm, t, up)
                if (r[0] - h["head"][0]) ** 2 + (r[1] - h["head"][1]) ** 2 < (34 * k) ** 2 and not A["bk"]: add("face", nm, t, 1)
                if a:
                    B = a["arm"][j]; hx, hy = h["hip"][0] - a["hip"][0], h["hip"][1] - a["hip"][1]   # tính theo thân người, bỏ phần cả người di chuyển
                    de, dw = (hypot(X[0] - Y[0] - hx, X[1] - Y[1] - hy) / k for X, Y in ((e, B["e"]), (r, B["w"])))
                    if de > LIM["flip"][0] and de > dw * 1.6 + 12: add("flip", nm, t, de)
                    if max(de, dw) > LIM["jump"][0]: add("jump", nm, t, max(de, dw))
            if h["cp"]: continue   # chân khuất sau bàn
            for j, L in enumerate(h["leg"]):
                nm = f"{w} chân {'trái' if j == 0 else 'phải'}"
                if L["miss"] > LIM["foot"][0]: add("foot", nm, t, L["miss"])
                if a:
                    B = a["leg"][j]; d = hypot(L["g"][0] - B["g"][0], L["g"][1] - B["g"][1])
                    if L["y"] > -3 and B["y"] > -3 and abs(L["an"]) < 4 and abs(B["an"]) < 4 and d > LIM["slide"][0]: add("slide", nm, t, d)
    out = []
    for (kind, who), L in hit.items():
        run = [L[0]]   # gom các hình liền nhau thành một lỗi
        for x in L[1:] + [(1e9, 0)]:
            if x[0] - run[-1][0] < .13: run.append(x); continue
            if len(run) >= LIM[kind][1]: out.append(dict(kind=kind, who=who, a=round(run[0][0], 2), b=round(run[-1][0], 2), v=round(max(y[1] for y in run)), hard=kind in HARD))
            run = [x]
    return sorted(out, key=lambda e: (not e["hard"], e["a"]))

def text(L, hard=None):
    return "; ".join(f"{e['who']} {NAMES[e['kind']]} giây {e['a']}" + (f" đến {e['b']}" if e["b"] > e["a"] else "") + (f" ({e['v']}px)" if e["kind"] != "face" else "") for e in L if hard is None or e["hard"] == hard)

def report(n, L):
    if L: print(f"{n} TAY CHÂN: " + " | ".join(x for x in (("LỖI " + text(L, True)) if text(L, True) else "", ("xem lại " + text(L, False)) if text(L, False) else "") if x))

if __name__ == "__main__":
    import render_template as rt
    a = sys.argv[1:]; bad = 0
    if a[:1] == ["--file"]:
        dur = float(a[a.index("--dur") + 1]) if "--dur" in a else 5.0; fs = [x for x in a[1:] if x.endswith(".js")]
        T = [float(x) for x in a[a.index("--times") + 1].split(",")] if "--times" in a else [.6, 1.5, 2.4, 3.3, 4.1]
        jobs = [(Path(f).stem, "draw", dict(draw=Path(f).resolve(), ink=True, card=True, times=T), dur) for f in fs]
    else:
        import build as B
        P = B.Plan(load(WORK / "plan.json")); jobs = []; ks = [x for x in a if x.isdigit()]
        for j, o in enumerate(P.p["overlays"], 1):
            if o["template"] != "draw" or ks and str(j) not in ks: continue
            at, dur, _ = B.timing(P, o); v = dict(o.get("vars", {}))
            if "times_word" in o: v["times"] = [round(max(0, P.out(P.words[P.ref(x)]["s"]) - at), 2) for x in o["times_word"]]
            jobs.append((f"cảnh {j}", "draw", v, dur))
    for n, tp, v, dur in jobs:
        d, dur = rt.stage(tp, v, dur)
        try: rt.inspect(d, dur)
        except SystemExit as e: print(n, e); bad += 1; continue
        L = check(rt._page(), dur); report(n, L); bad += any(e["hard"] for e in L)
    rt.close_browser(); print(f"Soát tay chân {len(jobs)} cảnh, {bad} cảnh có lỗi"); sys.exit(1 if bad else 0)
