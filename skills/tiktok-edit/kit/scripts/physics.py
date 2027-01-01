"""Tự bắt lỗi vật lý của cảnh vẽ (Justin duyệt 02/01/2027), soi đủ 30 hình mỗi giây. Chạy sẵn trong sketch, board, build; còn LỖI thì deliver từ chối.
  KHỰNG      vật đang trượt nhanh mà đứng lại lâu hơn một nhịp 12 hình rồi nhảy tiếp (người diễn 12 hình mỗi giây là cố ý)
  TỰ ĐI      vật nhúc nhích khi chưa ai cầm
  HỤT TAY    đang cầm mà bàn tay không chạm vật
  NHẢY CHỖ   vật đổi chỗ, đổi tốc độ đột ngột
  SAI RƠI    đang bay mà không theo một trọng lực
  ĐÈ NGƯỜI   vật chưa ai cầm mà vẽ đè lên thân người
  XUYÊN      vật lún vào tường, sàn
  LƠ LỬNG    vật đứng yên mà không có gì đỡ
  TRƯỢT CHÂN bàn chân đang đặt đất mà vẫn trôi
  CHƯA KHAI  cảnh có cầm nắm, có vật rơi mà không khai bằng prop()
Cách khai: đầu phần "KHAI VẬT LÝ" trong assets/motion_templates/draw/ink.js. Chỉ chạy khi plan có "physics": true (video cũ không có thì bỏ qua).
  python scripts/physics.py          # soát mọi cảnh trong plan.json"""
import re, sys
import numpy as np
from common import *

JS = """n=>{ const S0=document.getElementById('s'), W=window.__WORLDG||S0, wd=!!window.__WORLDG, seek=window.seekSync||(t=>window.__timelines.root.seek(t)), P=window.__props||[], HS=window.__hu||[], K=window.__walk||[], Q=window.__solid||[];
 const mv=[...S0.querySelectorAll('g[transform]')].filter(e=>!HS.some(h=>h.g.contains(e)&&h.g!==e)&&!e.closest('defs')&&(!wd||W.contains(e)));
 const vis=e=>{ for(let q=e;q&&q!==S0;q=q.parentNode){ if(wd){ if(q.getAttribute('display')==='none'||+(q.getAttribute('opacity')??1)<.3) return 0; } else { const c=getComputedStyle(q); if(c.display==='none'||+c.opacity<.3) return 0; } } return 1; };
 const R=e=>e===S0?{a:1,b:0,c:0,d:1,e:0,f:0}:B.multiply(e.getScreenCTM()); let B;
 const out={mv:mv.map(()=>[]),p:P.map(()=>[]),k:K.map(()=>[]),cam:[],box:P.map(()=>[]),hp:P.map(()=>[])};
 for(let i=0;i<n;i++){ const t=i/30; seek(t); B=W.getScreenCTM().inverse(); const c=window.__cam?window.__cam(t):{x:540,y:960,z:1}; out.cam.push([c.x,c.y,c.z]);
  const ap=(m,p)=>[m.a*p[0]+m.c*p[1]+m.e,m.b*p[0]+m.d*p[1]+m.f], at=(H,p)=>ap(R(H.g.parentNode),p);
  mv.forEach((e,j)=>{ const m=R(e); out.mv[j].push([m.e,m.f,vis(e)]); });
  P.forEach((p,j)=>{ const B0=B; B=p.e.parentNode.getScreenCTM().inverse(); const m=R(p.e), h=p.o.size||[70,70], C=[[-1,-1],[1,-1],[1,1],[-1,1]].map(s=>ap(m,[s[0]*h[0],s[1]*h[1]])), X=C.map(c=>c[0]), Y=C.map(c=>c[1]), q=(p.o.hold||[]).find(a=>t>=a[0]&&t<a[1]); let d=null;
   if(q&&q[2]){ const H=q[2], f=s=>{ const D=m.a*m.d-m.b*m.c||1e-9, u=s[0]-m.e, v=s[1]-m.f, x=(m.d*u-m.c*v)/D, y=(m.a*v-m.b*u)/D; return Math.hypot(Math.max(0,Math.abs(x)-h[0])*Math.hypot(m.a,m.b),Math.max(0,Math.abs(y)-h[1])*Math.hypot(m.c,m.d)); }; d=Math.min(f(at(H,H.w(...H['p'+q[3]]))),f(at(H,H.w(...H['w'+q[3]])))); }
   out.p[j].push([m.e,m.f,vis(p.e),d,Math.min(...X),Math.min(...Y),Math.max(...X),Math.max(...Y)]);
   out.hp[j].push(HS.map(H=>{ const a=at(H,H.w(...H.J['đầu'])), b=at(H,H.w(H.q.hx,H.q.hy)); return [a[0],a[1],b[0],b[1],vis(H.g),H.o.s]; })); out.box[j].push(Q.map(q=>{ const m=R(q.p), a=ap(m,[q.b[0],q.b[1]]), b=ap(m,[q.b[2],q.b[3]]); return [Math.min(a[0],b[0]),Math.min(a[1],b[1]),Math.max(a[0],b[0]),Math.max(a[1],b[1])]; })); B=B0; });
  K.forEach((k,j)=>out.k[j].push(k.f(t)));
 }
 out.props=P.map(p=>({name:p.name,hold:(p.o.hold||[]).map(a=>a.slice(0,2)),fly:(p.o.fly||[]).map(a=>a.slice(0,3)),slide:p.o.slide||[],hang:!!p.o.hang,size:p.o.size||[70,70],over:HS.map(H=>!!(H.g.compareDocumentPosition(p.e)&4))})); out.who=HS.map(H=>H.o.who||'người'); out.kn=K.map(k=>k.name); out.solid=Q.map(q=>({name:q.name,hard:q.hard})); out.fixed=(window.__fixed||[]).length; return out; }"""

def runs(T):
    o = []
    for t in T:
        if o and t - o[-1][1] < .12: o[-1][1] = t
        else: o.append([t, t])
    return " ; ".join(f"{a:.2f}" + (f" đến {b:.2f}" if b > a else "") for a, b in o)

def check(pg, dur, code=""):
    """Trang đã mở sẵn cảnh. Trả về danh sách câu báo lỗi."""
    n = max(4, int(dur * FPS)); R = pg.evaluate(JS, n); t = np.arange(n) / FPS; bad = []; C = np.array(R["cam"])
    if re.search(r"\.[LR]k\s*=|\bfall\(", code) and not R["props"] and not R["fixed"]: bad.append("CHƯA KHAI vật được cầm hoặc rơi: thêm prop(...), vật gắn chặt một chỗ thì fixed(...)")
    jud = {}
    for L in R["mv"]:
        A = np.array(L); d = np.hypot(np.diff(A[:, 0]), np.diff(A[:, 1])); d[(A[1:, 2] < 1) | (A[:-1, 2] < 1)] = np.nan; d[np.abs(A[1:, 0] - C[1:, 0]) * C[1:, 2] > 760] = np.nan
        i = 1
        while i < len(d):   # đứng im kẹp giữa hai bước nhảy lớn; 12 hình mỗi giây thì chỉ đứng 1 đến 2 khung
            k = i
            while k < len(d) and d[k] < .15: k += 1
            if 3 <= k - i <= 6 and d[i - 1] > 10 and k < len(d) and d[k] > 10: jud.setdefault(round(t[i], 2), []).append(d[i - 1])
            i = max(k, i + 1)
    if len(jud) >= 2: bad.append(f"KHỰNG giây {runs(sorted(jud))}: nhảy tới {max(max(v) for v in jud.values()):.0f}px mỗi lần")
    for p, L, BX, HP in zip(R["props"], R["p"], R["box"], R["hp"]):
        BX = [dict(s, b=np.array([x[k] for x in BX]).reshape(n, 4).T) for k, s in enumerate(R["solid"])]
        nm = p["name"]; A = np.array([[*x[:3], *x[4:]] for x in L]); D = [x[3] for x in L]; st = np.hypot(np.diff(A[:, 0]), np.diff(A[:, 1])); v = (A[1:, 2] > 0) & (A[:-1, 2] > 0); ins = lambda x, W: any(q[0] - .034 <= x <= q[1] + .09 for q in W); vis = A[:, 2] > 0   # ins: trễ tối đa một nhịp 12 hình
        act = p["hold"] + p["fly"] + p["slide"]; idle = np.array([vis[i] and not ins(t[i], act) for i in range(n)])
        e = [t[i + 1] for i in range(n - 1) if v[i] and st[i] > 1.5 and not ins(t[i + 1], act)]
        if e: bad.append(f"TỰ ĐI {nm} giây {runs(e)}, chưa ai chạm")
        e = [(t[i], D[i]) for i in range(n) if vis[i] and D[i] is not None and D[i] > 24]
        if e: bad.append(f"HỤT TAY {nm} giây {runs([x[0] for x in e])} (cách {max(x[1] for x in e):.0f}px)")
        V = np.c_[np.diff(A[:, 0]), np.diff(A[:, 1])] * FPS; J = np.hypot(*np.diff(V, axis=0).T); ok = v[1:] & v[:-1]; hit = [x for q in p["fly"] for x in q[:2]]
        mvs = [(t[i + 1], A[i + 1, :2] - A[i, :2]) for i in range(n - 1) if v[i] and st[i] > .05]; hb = [x for q in p["hold"] for x in q]   # trong tay: so hai nhịp liền nhau
        e = [(a[0], float(np.hypot(*(a[1] - b[1])))) for b, a in zip([(-1, np.zeros(2))] + mvs, mvs) if ins(a[0], p["hold"]) and not ins(a[0], p["fly"]) and not any(abs(a[0] - x) < .1 for x in hit)]
        e = [x for x in e if x[1] > 95]
        e += [(t[i + 1], J[i] / FPS) for i in range(n - 2) if ok[i] and J[i] > 700 and ins(t[i + 1], p["fly"]) and not ins(t[i + 1], p["hold"]) and not any(abs(t[i + 1] - b) < .05 for b in hit)]
        if e: bad.append(f"NHẢY CHỖ {nm} giây {runs(sorted(x[0] for x in e))}: nhảy {max(x[1] for x in e):.0f}px một nhịp")
        for q in p["fly"]:
            a, b = q[:2]; I = [i for i in range(n - 2) if a + .01 < t[i] and t[i + 2] < b - .01 and ok[i]]
            if len(q) > 2 or len(I) < 4: continue   # "paper": giấy chao xuống, không rơi thẳng
            g = np.array([V[i + 1, 1] - V[i, 1] for i in I]) * FPS; h = np.array([V[i, 0] for i in I])
            if g.mean() < 1200 or g.std() > .15 * abs(g.mean()) + 90: bad.append(f"SAI RƠI {nm} giây {a:.2f} đến {b:.2f}: không nhanh dần đều (gia tốc {g.min():.0f} tới {g.max():.0f})")
            elif h.std() > 60: bad.append(f"SAI RƠI {nm} giây {a:.2f} đến {b:.2f}: tốc độ ngang đổi giữa không trung")
        for B in BX:
            if not B["hard"]: continue
            x0, y0, x1, y1 = B["b"]; dp = np.minimum(np.minimum(A[:, 5], x1) - np.maximum(A[:, 3], x0), np.minimum(A[:, 6], y1) - np.maximum(A[:, 4], y0)); e = [i for i in range(n) if vis[i] and dp[i] > 20]
            if len(e) > 1: bad.append(f"XUYÊN {nm} lún vào {B['name']} giây {runs(t[e])} (sâu {max(dp[e]):.0f}px)")
        if not p["hang"]:
            sup = np.zeros(n, bool)
            for B in BX:
                x0, y0, x1, y1 = B["b"]; cx = (A[:, 3] + A[:, 5]) / 2; sup |= (cx > x0 - 20) & (cx < x1 + 20) & (A[:, 6] > y0 - 22) & (A[:, 6] < (y0 + 22 if B["hard"] else y1 + 22))
            e = t[idle & ~sup]
            if len(e) > 3: bad.append(f"LƠ LỬNG {nm} giây {runs(e)}: không có gì đỡ, đặt lên sàn hoặc khai rest(...)")
        for k in range(len(R["who"])):
            if not p["over"][k]: continue
            H = [x[k] for x in HP]
            w, h = p["size"]; e = [t[i] for i in range(n) if idle[i] and H[i][4] and abs(A[i, 0] - H[i][2]) < w + 52 * H[i][5] and A[i, 1] + h > H[i][1] and A[i, 1] - h < H[i][3] + 250 * H[i][5]]
            if e: bad.append(f"ĐÈ NGƯỜI {nm} vẽ đè lên {R['who'][k]} giây {runs(e)}")
    for nm, L in zip(R["kn"], R["k"]):
        A = np.array(L)
        for f in range(A.shape[1]):
            e = [t[i + 1] for i in range(n - 1) if A[i, f, 1] > -1 and A[i + 1, f, 1] > -1 and abs(A[i + 1, f, 0] - A[i, f, 0]) > 4]
            if e: bad.append(f"TRƯỢT CHÂN {nm} giây {runs(e)}")
    return bad

def report(n, L):
    for x in L: print(f"{n} VẬT LÝ: LỖI {x}")

if __name__ == "__main__":
    import build as B, world as Wd, render_template as rt
    P = B.Plan(load(WORK / "plan.json")); k = m = 0
    if not P.phys: raise SystemExit('Plan này không có "physics": true (video cũ), bỏ qua phần soát vật lý')
    for g in P.seg:
        if g.get("view") != "world": continue
        pg = rt._page(); Wd.open_(pg, Wd.stage(P, g)); L = check(pg, g["n"] / FPS, absp(g["world"]).read_text()); report(f"đoạn {g['i'] + 1}", L); k += len(L); m += 1
    for j, o in enumerate(P.p.get("overlays", []), 1):
        if o["template"] != "draw": continue
        at, dur, _ = B.timing(P, o); v = dict(o.get("vars", {}))
        if "times_word" in o: v["times"] = [round(max(0, P.out(P.words[P.ref(x)]["s"]) - at), 2) for x in o["times_word"]]
        d, dur = rt.stage("draw", v, dur); rt.inspect(d, dur); L = check(rt._page(), dur, absp(v["draw"]).read_text()); report(f"cảnh {j}", L); k += len(L); m += 1
    rt.close_browser(); print(f"Soát vật lý {m} cảnh, {k} lỗi"); sys.exit(1 if k else 0)
