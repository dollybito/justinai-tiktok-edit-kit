"""Viết bản nháp workspace/plan.json từ bản gỡ băng: cắt từ đệm, câu lặp, khoảng lặng; đổi khung hình mỗi 2-3 giây.
Claude đọc lại rồi sửa plan.json cho đúng nội dung (tiêu đề hook, thẻ, B-roll, từ khoá)."""
import argparse, re
import numpy as np
from common import *
from media import scene_at, voice_path
import source

PRE, POST, GAP = .07, .12, .40
DO = set("mở bấm chọn nhập kéo thả gõ click file excel màn hình cài tải dán copy chép upload tạo vào".split())
norm = lambda w: re.sub(r"[^\w]", "", w.lower())

def runs(words):
    out, cur = [], []
    for w in words:
        if w.get("cut"):
            if cur: out.append(cur); cur = []
            continue
        if cur and (w["s"] - cur[-1]["e"] > GAP or w["i"] != cur[-1]["i"] + 1 or w["scene"] != cur[-1]["scene"]): out.append(cur); cur = []
        cur.append(w)
    if cur: out.append(cur)
    return out

def quiet(x, sc, t, lo, hi):
    """Dời điểm cắt tới chỗ êm nhất trong khoảng cho phép để không nghe tiếng 'cụp'."""
    a, b = int(max(0, lo - sc["t0"]) * 16000), int(max(0, hi - sc["t0"]) * 16000)
    if b - a < 480: return t
    s = np.convolve(x[a:b] ** 2, np.ones(240) / 240, "same"); c = np.abs(np.arange(len(s)) / 16000 + lo - t)
    return lo + int(np.argmin(np.log10(s + 1e-8) + 12 * c)) / 16000

def split(r, first):
    """Chia đoạn dài thành khúc 2-3 giây, ưu tiên ngắt ở dấu câu."""
    out, cur, end = [], [], r[-1]["e"]
    for w in r:
        cur.append(w); d = w["e"] - cur[0]["s"]; left = end - w["e"]
        if left < .9: continue
        if (re.search(r"[.?!]$", w["w"]) and d >= 1.2) or (re.search(r"[,;:]$", w["w"]) and d >= 1.4): out.append(cur); cur = []
        elif d >= 3:   # quá dài: lùi về dấu câu gần nhất nếu có
            j = next((j for j in range(len(cur) - 1, 0, -1) if re.search(r"[.?!,;:]$", cur[j - 1]["w"]) and cur[j - 1]["e"] - cur[0]["s"] >= .9), len(cur))
            out.append(cur[:j]); cur = cur[j:]
    if cur: out.append(cur)
    return out

def main(a):
    tr, ing = load(WORK / "transcript.json"), load(WORK / "ingest.json"); words = []
    for g in tr["segments"]: words += [dict(w, scene=g["scene"]) for w in g["words"]]
    if not words: raise SystemExit("Bản gỡ băng không có từ nào, kiểm tra âm thanh của file trong input_raw/")
    au = {s["id"]: read_audio(voice_path(s["sources"][s["master"]]), 16000) for s in ing["scenes"]}
    by = {s["id"]: s for s in ing["scenes"]}; R = runs(words); segs = []; prev_end = -1
    for r in R:
        sc = by[r[0]["scene"]]; x = au[sc["id"]]; i0, i1 = r[0]["i"], r[-1]["i"]
        pe = words[i0 - 1]["e"] if i0 and words[i0 - 1]["scene"] == sc["id"] else sc["t0"]
        ns = words[i1 + 1]["s"] if i1 + 1 < len(words) and words[i1 + 1]["scene"] == sc["id"] else sc["t0"] + sc["duration"]
        s = max(pe, r[0]["s"] - PRE, prev_end); e = min(ns, r[-1]["e"] + POST)
        s = quiet(x, sc, s, max(pe - .03, s - .05, prev_end), min(r[0]["s"] + .02, s + .05)); e = quiet(x, sc, e, max(r[-1]["e"] - .02, e - .06), min(ns + .02, e + .05, sc["t0"] + sc["duration"]))
        parts = split(r, not segs)
        for k, p in enumerate(parts):
            b = s if k == 0 else cut; cut = e if k == len(parts) - 1 else (p[-1]["e"] + parts[k + 1][0]["s"]) / 2
            segs.append(dict(start=round(b, 3), end=round(cut, 3), _w=p))
        prev_end = e
    has = lambda g, role: (lambda s: s and s.get("ok", True) and s["offset"] + g["start"] - scene_at(ing, g["start"])["t0"] >= 0 and s["offset"] + g["end"] - scene_at(ing, g["start"])["t0"] <= s["duration"])(scene_at(ing, g["start"])["sources"].get(role))
    n_face = 0; run_scr = 0; SRC = source.items(); n_src = 0
    for k, g in enumerate(segs):
        toks = {norm(w["w"]) for w in g["_w"]}; face, scr = has(g, "face"), has(g, "screen"); edge = k == 0 or k == len(segs) - 1
        want = scr and (not face or (not edge and (toks & DO or run_scr == 0 and k % 3 == 2) and run_scr < 2))
        if not face and not scr:   # chỉ có lời đọc: chạy source lần lượt, Claude sắp lại cho khớp nội dung
            if SRC: g.update(view="broll", broll=SRC[n_src % len(SRC)]["file"], zoom=1.0, move="push"); n_src += 1
            else: g.update(view="card", zoom=1.0)
        elif want: g["view"] = "screenfull"; run_scr += 1; g["zoom"] = 1.0
        else:
            g["view"] = "face"; run_scr = 0
            # đóng mở bằng cận cảnh, giữa thì xen rộng và cận để mỗi nhát cắt đều có chủ ý
            g["zoom"], g["move"] = (1.2, "cut") if edge else ((1.0, "cut") if n_face % 2 else (1.16, "cut")); n_face += 1
        g["text"] = " ".join(w["w"] for w in g.pop("_w"))
    if SRC: print(f"Có {len(SRC)} source người dùng tự chuẩn bị, chạy scripts/source.py để xem rồi đặt vào đúng câu")
    for g, nx in zip(segs, segs[1:]):   # mẩu dưới 1 giây thì đi cùng khung hình với đoạn sau
        if g["end"] - g["start"] < 1 and has(g, "face" if nx["view"] == "face" else "screen") and nx["view"] in ("face", "screenfull"): g.update(view=nx["view"], zoom=nx["zoom"], move="cut")
    gl = {x.strip().lower() for x in (KIT / "glossary.txt").read_text().replace("\n", ",").split(",") if x.strip()}
    txt = " ".join(g["text"] for g in segs).lower()
    keys = sorted({k for k in gl if len(k) > 1 and re.search(rf"(?<!\w){re.escape(k)}(?!\w)", txt)}) + re.findall(r"\d+(?:[.,]\d+)? ?(?:%|phút|giờ|tiếng|triệu|bước|lần)", txt)
    plan = dict(segments=segs, keywords=list(dict.fromkeys(keys)), caption_fix={}, caption_breaks=[], overlays=[], sfx=[], sfx_swaps={}, logo=True, physics=True)   # physics: soát vật lý cảnh vẽ (Justin 02/01/2027)
    p = Path(a.out)
    if p.exists() and not a.force: p = p.with_name("plan_moi.json"); print("Đã có plan.json, giữ nguyên. Ghi bản nháp mới vào", rel(p))
    save(p, plan); tot = sum(g["end"] - g["start"] for g in segs); src = ing["duration"]
    print(f"{rel(p)}: {len(segs)} đoạn, {src:.1f}s còn {tot:.1f}s")
    for k, g in enumerate(segs): print(f"  {k+1:>2} {g['start']:7.2f}-{g['end']:7.2f} ({g['end']-g['start']:.1f}s) {g['view']:<6} x{g['zoom']} {g['text']}")
    odd = [f"{w['i']}:{w['w']}" for w in words if not w.get("cut") and (w["p"] < .5 or norm(w["w"]) == "ai" and w["w"].strip(".,?!") != "AI")]
    if odd: print("  Đọc lại và sửa bằng caption_fix (nghe không chắc, hoặc 'ai' có thể là 'AI'):", ", ".join(odd))
    for k, g in enumerate(segs):
        if g["view"] != "card" and g["end"] - g["start"] > 3.3: print(f"  Lưu ý: đoạn {k+1} dài hơn 3s, nên thêm thẻ hoặc B-roll")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(WORK / "plan.json")); ap.add_argument("--force", action="store_true"); main(ap.parse_args())
