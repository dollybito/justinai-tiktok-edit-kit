"""Bảng hình để người dùng duyệt trước khi dựng: mỗi cảnh một khung hình, kèm số, giây và câu đang nói (Justin 24/12/2026).
  python scripts/storyboard.py        # ra workspace/storyboard.jpg (dài quá thì thêm storyboard_2.jpg, ...)
Chụp thẳng từ hình vẽ, không xuất video nên nhanh. Cảnh muốn chụp ở giây khác: thêm "board": <giây trong cảnh> vào overlay.
Mỗi cảnh vẽ ghi thêm (Justin 25/12/2026):
  "doing": "Linh giật lùi, đánh rơi cốc"                      # nhân vật hay đồ vật đang LÀM gì, viết bằng động từ
  "beats": [[0.4, "tạ rơi"], ["cụm từ", "Khoa quay sang"]]    # điều thay đổi trên hình, cách nhau không quá 3 giây; mốc là giây trong cảnh hoặc cụm từ trong lời"""
import io
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from common import *
import build as B, compose as cp, joints, physics, render_template as rt

CW, CH, PAD, COLS, ROWS, TXT = 420, 747, 36, 3, 4, 330   # khung nhỏ, lề, số cột, số hàng mỗi trang, chỗ cho chữ

def scenes(P):
    """[(giây bắt đầu, dài, các lớp phủ)]: gộp lớp cùng lúc; khúc chỉ có mặt người nói cũng là một cảnh."""
    L = []
    for k, o in enumerate(P.p.get("overlays", []), 1):
        if load(TPL / o["template"] / "meta.json").get("kind") == "transition": continue
        at, dur, hide = B.timing(P, o); L.append((at, dur, k, o))
    L.sort(key=lambda x: x[0]); out, end = [], 0.0
    for at, dur, k, o in L:
        if at - end > .8: out.append([end, at - end, []])
        if out and out[-1][2] and at < out[-1][0] + out[-1][1] - .4: s = out[-1]; s[2].append((at, dur, k, o)); s[1] = max(s[1], at + dur - s[0])
        else: out.append([at, dur, [(at, dur, k, o)]])
        end = max(end, at + dur)
    if P.total - end > .8: out.append([end, P.total - end, []])
    res = []   # phần demo màn hình chung một dải bước: mỗi khúc màn hình là một khung riêng
    for s in out:
        G = [g for g in P.seg if g.get("view") == "screenfull" and s[0] - .1 <= g["f0"] / FPS < s[0] + s[1] - .1]
        if len(G) < 2: res.append(s); continue
        for g in G: a, n = g["f0"] / FPS, g["n"] / FPS; res.append([a, n, [q for q in s[2] if q[0] < a + n - .1 and q[0] + q[1] > a + .1]])
    for g in P.seg:   # đoạn world: mỗi shot() trong file cảnh là một khung
        if g.get("view") != "world": continue
        a, n = g["f0"] / FPS, g["n"] / FPS; res = [s for s in res if s[2] or s[0] + s[1] <= a + .1 or s[0] >= a + n - .1]; T = B.world.info(P, g)["shots"]; E = [0] + [(x[0] + y[0]) / 2 for x, y in zip(T, T[1:])] + [n]
        res += [[a + E[i], E[i + 1] - E[i], [], (g, t, d)] for i, (t, d) in enumerate(T)]
    return sorted(res, key=lambda s: s[0])

def shot(P, s):
    if len(s) > 3:
        g, t, _ = s[3]; I = B.world.info(P, g); im = B.world.one(P, g, min(g["n"] - 1, round(t * FPS))); return cv2.resize(im, (CW, CH), interpolation=cv2.INTER_AREA), [], I["limbs"] if t == I["shots"][0][0] else []
    at, dur, L = s; o0 = L[0][3] if L else {}; t = min(P.total - .05, at + (o0.get("board") or min(dur * .9, max(dur - .5, dur * .6)))); f = min(P.n - 1, round(t * FPS))
    g = next(g for g in P.seg if g["f0"] <= f < g["f0"] + g["n"]); im = next(B.segment_frames(P, g, None, f - g["f0"])).copy(); bad = []; limbs = []
    for a, d_, k, o in L:
        if not a <= t < a + d_: continue
        v = dict(o.get("vars", {}))
        if "times_word" in o: v["times"] = [round(max(0, P.out(P.words[P.ref(x)]["s"]) - a), 2) for x in o["times_word"]]
        if q := B.lay(P, o, a): v["lay"] = q
        d, dd = rt.stage(o["template"], v, d_); _, un, _ = rt.inspect(d, dd); bad += [b["text"] for b in un]; pg = rt._page(); limbs.extend(joints.check(pg, dd) if o["template"] == "draw" else []); P.phys and o["template"] == "draw" and physics.report(f"thẻ {k}", physics.check(pg, dd, absp(v["draw"]).read_text())); pg.evaluate("t=>{window.__timelines.root.seek(t)}", min(t - a, dd - .05))
        q = cv2.imdecode(np.frombuffer(pg.screenshot(omit_background=True, type="png"), np.uint8), cv2.IMREAD_UNCHANGED)
        if q.shape[2] == 3: im = q.copy()
        else: y1 = B.BAND[0] if B.BAND and o.get("layer") == "behind" else H; cp.blend(im[:y1], q[:y1])   # lớp sau người không đè lên dải mặt
    return cv2.resize(im, (CW, CH), interpolation=cv2.INTER_AREA), bad, limbs

def said(P, at, dur):
    return " ".join(P.fix.get(i, w["w"]) or "" for i, w in enumerate(P.words) if not w.get("cut") and any(g["start"] <= (w["s"] + w["e"]) / 2 < g["end"] for g in P.seg) and at - .05 <= P.out((w["s"] + w["e"]) / 2) < at + dur - .05)

MAXGAP = 3.0   # quá số giây này mà hình không có gì thay đổi thì nhắc
def action(P, s):
    """(đang làm gì, [(giây trong cảnh, điều thay đổi)], lời nhắc) của một cảnh có hình vẽ; cảnh khác thì trả về None."""
    if len(s) > 3: return s[3][2], [], [] if s[3][2] else ["thiếu lời tả trong shot()"]
    L = [q for q in s[2] if q[3]["template"] == "draw"]
    if not L: return None
    doing, beats, miss = [], [], []
    for at, dur, k, o in L:
        if o.get("doing"): doing.append(o["doing"].strip())
        else: miss.append(f"thẻ {k} thiếu doing (nhân vật đang làm gì)")
        for b in o.get("beats", []):
            t = b[0] if isinstance(b[0], (int, float)) else P.out(P.words[P.ref(b[0])]["s"]) - at
            beats.append((round(max(0, at + t - s[0]), 1), b[1]))
    beats.sort(); T = [0, *[b[0] for b in beats], s[1]]; g, a = max((y - x, x) for x, y in zip(T, T[1:]))
    if s[1] > MAXGAP and g > MAXGAP: miss.append(f"{g:.1f} giây không có gì thay đổi, từ giây {a:.1f} của cảnh")
    return "; ".join(doing), beats, miss

def wrap(d, t, f, w, n):
    L, cur, W_ = [], "", t.split()
    for i, x in enumerate(W_):
        if d.textlength((cur + " " + x).strip(), font=f) <= w: cur = (cur + " " + x).strip()
        else: L.append(cur); cur = x
    L.append(cur)
    if len(L) > n: L = L[:n]; L[-1] = L[-1].rsplit(" ", 1)[0] + "…"
    return L

if __name__ == "__main__":
    P = B.Plan(load(WORK / "plan.json")); S = scenes(P); fp = str(KIT / BRAND["fonts"]["caption_file"]); f1, f2 = ImageFont.truetype(fp, 30), ImageFont.truetype(fp, 25)
    for p in WORK.glob("storyboard*.jpg"): p.unlink()
    CWT, CHT = CW + PAD, CH + TXT; files = []; per = COLS * ROWS
    for pg_ in range(0, len(S), per):
        part = S[pg_:pg_ + per]; rows = -(-len(part) // COLS); im = Image.new("RGB", (PAD + COLS * CWT, PAD + rows * CHT), "#E9E6DE"); d = ImageDraw.Draw(im)
        for i, s in enumerate(part):
            a, bad, limbs = shot(P, s); ac = action(P, s); x, y = PAD + i % COLS * CWT, PAD + i // COLS * CHT; im.paste(Image.fromarray(a[:, :, ::-1]), (x, y)); d.rectangle((x, y, x + CW, y + CH), outline="#070A0F", width=2)
            n = pg_ + i + 1; tx = said(P, s[0], s[1]); m = int(s[0] // 60); d.text((x, y + CH + 10), f"{n}", font=f1, fill="#070A0F"); d.text((x + CW, y + CH + 14), f"{m}:{s[0] % 60:04.1f}", font=f2, fill="#6B6B63", anchor="ra")
            yy = y + CH + 48
            for tt, col, mx in ((tx, "#070A0F", 3 if ac else 4), (("Làm: " + ac[0]) if ac and ac[0] else "", "#5E7500", 2), ("Đổi: " + " · ".join(f"{b[0]:.1f}s {b[1]}" for b in ac[1]) if ac and ac[1] else "", "#6B6B63", 3)):
                if not tt: continue
                for l in wrap(d, tt, f2, CW, mx): d.text((x, yy), l, font=f2, fill=col); yy += 32
                yy += 8
            print(f"{n}. {s[0]:.1f}s dài {s[1]:.1f}s", "thẻ " + ",".join(str(q[2]) for q in s[2]) if s[2] else "chỉ có người nói", "| NGOÀI VÙNG: " + str(bad) if bad else ""); joints.report(f"cảnh {n}", limbs)
            if ac and ac[2]: print(f"cảnh {n} THIẾU: " + "; ".join(ac[2]))
        f = WORK / f"storyboard{'' if not pg_ else '_' + str(pg_ // per + 1)}.jpg"; im.save(f, quality=88); files.append(rel(f))
    B.world.report(P); rt.close_browser(); print("Bảng hình:", ", ".join(files))
