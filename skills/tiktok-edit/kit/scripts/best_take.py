"""Câu nói nhiều lần thì tìm lần hay nhất thay vì mặc định lấy lần cuối (Justin 24/12/2026). start tự gọi, chỉ gợi ý, không tự cắt.
  python scripts/best_take.py        # đọc workspace/transcript.json
Chấm mỗi lần nói: đủ chữ (40), nghe rõ từng chữ (30), trôi chảy không ngập ngừng (20), giọng đều và đủ to (10)."""
import difflib, re
import numpy as np
from common import *
from transcribe import FILLER, norm

def phrases(segs):
    """Chia lời thành câu: hết câu, hoặc nghỉ hơn 0,6 giây."""
    out = []
    for s in segs:
        cur = []
        for w in s["words"]:
            if cur and w["s"] - cur[-1]["e"] > .6: out.append((s["scene"], cur)); cur = []
            cur.append(w)
            if re.search(r"[.?!…]$", w["w"]): out.append((s["scene"], cur)); cur = []
        if cur: out.append((s["scene"], cur))
    return [dict(scene=c, w=w, n=[norm(x["w"]) for x in w if norm(x["w"]) and norm(x["w"]) not in FILLER]) for c, w in out]

def same(a, b):
    """Cùng một câu nói lại: gần như trùng lời, hoặc một bản là khúc đầu bị bỏ dở của bản kia."""
    x, y = sorted((a, b), key=len)
    if len(x) < 4: return False
    m = lambda p, q: difflib.SequenceMatcher(None, p, q, autojunk=False).ratio()
    return m(x, y) >= .72 or (len(x) >= 5 and m(x, y[:len(x)]) >= .8)

def groups(P):
    G = []
    for i, p in enumerate(P):
        g = next((g for g in reversed(G) if any(same(P[j]["n"], p["n"]) for j in g)), None)
        if g is not None: g.append(i)
        else: G.append([i])
    return [g for g in G if len(g) > 1]

def score(p, ref, level, usual):
    w = p["w"]; full = min(1, sum(b.size for b in difflib.SequenceMatcher(None, ref, p["n"], autojunk=False).get_matching_blocks()) / len(ref))
    if p["n"][-2:] == ref[-2:]: full = max(full, min(1, len(p["n"]) / len(ref)))   # nói trọn câu nhưng đổi vài chữ thì không coi là thiếu
    pr = np.array([x["p"] for x in w]); clear = float(.7 * pr.mean() + .3 * np.percentile(pr, 15)); fil = sum(norm(x["w"]) in FILLER for x in w); rep = sum(a == b for a, b in zip(p["n"], p["n"][1:]))
    hes = sum(max(0, b["s"] - a["e"] - .3) for a, b in zip(w, w[1:])); flow = max(0, 1 - .3 * fil - .2 * rep - .5 * hes); vol = max(0, 1 - abs(level - usual) / 12)
    why = [t for ok, t in ((full < .85, "thiếu hoặc khác lời"), (clear < .75, "có chữ nghe không rõ"), (fil, "có ờ, ừm"), (hes > .4, "ngập ngừng"), (vol < .6, "nhỏ hoặc to khác thường")) if ok]
    return round(40 * full + 30 * clear + 20 * flow + 10 * vol), why

def find(tr, audio):
    """audio(scene) -> (mảng 16 kHz, giây bắt đầu của scene)"""
    P = phrases(tr["segments"]); lv = []
    for p in P:
        x, t0 = audio(p["scene"]); q = x[int((p["w"][0]["s"] - t0) * 16000):int((p["w"][-1]["e"] - t0) * 16000)]; lv.append(20 * np.log10(np.sqrt((q ** 2).mean()) + 1e-7) if len(q) else -90)
    usual = float(np.median(lv)) if lv else 0; out = []
    G = groups(P); hit = {i for g in G for i in g}
    for g in G:
        far = all(P[b]["w"][0]["s"] - P[a]["w"][-1]["e"] > 20 for a, b in zip(g, g[1:])) and not any(k in hit and k not in g for i in g for k in (i - 1, i + 1))   # nói lại cả khúc thì câu bên cạnh cũng lặp; lẻ một câu mà cách xa thì có thể là nhắc lại có chủ ý
        L = [len(P[i]["n"]) for i in g]; full = [i for i in g if len(P[i]["n"]) <= 1.35 * np.median(L) or len(g) == 2]; ref = P[max(full, key=lambda i: len(P[i]["n"]))]["n"]
        R = [(i, *score(P[i], ref, lv[i], usual)) for i in g]; best = max(R, key=lambda r: (r[1], r[0]))   # bằng điểm thì lấy lần sau
        out.append(dict(text=" ".join(x["w"] for x in P[best[0]]["w"]), far=far, best=g.index(best[0]) + 1, takes=[dict(scene=P[i]["scene"], start=P[i]["w"][0]["s"], end=P[i]["w"][-1]["e"], score=s, why=w) for i, s, w in R]))
    return out

def show(R):
    for r in R:
        t = r["text"]; print(f"Nói {len(r['takes'])} lần: \"{t[:70]}{'…' if len(t) > 70 else ''}\"")
        if r["far"]: print("   Cách xa nhau, có thể là nhắc lại có chủ ý: " + ", ".join(f"giây {q['start']:.1f}" for q in r["takes"]) + ". Đọc cả đoạn, đúng là nhắc lại thì giữ hết"); continue
        for k, q in enumerate(r["takes"], 1): print(f"   {'GIỮ' if k == r['best'] else 'bỏ '} lần {k}: giây {q['start']:.1f}-{q['end']:.1f}, {q['score']} điểm" + (f" ({', '.join(q['why'])})" if q["why"] else ""))
        a = sorted((q["score"] for q in r["takes"]), reverse=True)
        if a[0] - a[1] < 3: print("   Điểm sát nhau: xem hình mặt ở hai lần rồi chọn")

if __name__ == "__main__":
    from media import voice_path
    ing = load(WORK / "ingest.json"); by = {s["id"]: s for s in ing["scenes"]}; C = {}
    def au(i):
        if i not in C: C[i] = (read_audio(voice_path(by[i]["sources"][by[i]["master"]]), 16000), by[i]["t0"])
        return C[i]
    show(find(load(WORK / "transcript.json"), au))
