"""Phụ đề động .ass: cụm 3-5 từ, từ khoá tô lime, luôn nằm trong vùng an toàn."""
import re
from PIL import ImageFont
from common import *
import zones

C = BRAND["caption"]; FONT = KIT / BRAND["fonts"]["caption_file"]
CY = {"face": 1290, "split": 985, "screen": 1345, "broll": 1290, "screencard": 1365, **zones.CAP}   # tâm dòng phụ đề theo bố cục
INK, PAPER = "#12110F", "#F8F6F0"   # mực và giấy ngà của hình vẽ tay, dùng cho phụ đề trên cảnh world nền sáng
norm = lambda w: re.sub(r"[^\w%]", "", w.lower())

def ass_color(h): return f"&H00{h[5:7]}{h[3:5]}{h[1:3]}&".upper()
# libass tính cỡ chữ theo ascender+descender, PIL theo em: cần hệ số để đo đúng
def _scale():
    from fontTools.ttLib import TTFont
    f = TTFont(FONT); o = f["OS/2"]; return f["head"].unitsPerEm / (o.usWinAscent + o.usWinDescent)
SCALE = _scale()
_f = ImageFont.truetype(str(FONT), 100)
def width(text, size): return _f.getlength(text) * size / 100 * SCALE + len(text) * C["spacing"] + 2 * C["outline"]

def groups(words):
    """words: [{w,s,e,view,hide}] theo thời gian đầu ra. Ngắt theo câu, chỗ nghỉ, đổi cảnh; rồi chia đều 3-5 từ."""
    ph, cur = [], []
    for w in words:
        if cur and (w["s"] - cur[-1]["e"] > (.8 if len(cur) == 1 and not re.search(r"[.?!,]$", cur[-1]["w"]) else .35) or w["view"] != cur[-1]["view"] or w["hide"] != cur[-1]["hide"] or w.get("mode") != cur[-1].get("mode") or re.search(r"[.?!:;]$", cur[-1]["w"])
                    or (cur[-1]["w"].endswith(",") and len(cur) >= 3)): ph.append(cur); cur = []
        cur.append(w)
    if cur: ph.append(cur)
    # thẻ vừa tắt mà câu chỉ còn 1-2 từ thì bỏ luôn, tránh chữ lẻ loi
    ph = [q for k, q in enumerate(ph) if not (k and len(q) <= 2 and not q[0]["hide"] and ph[k - 1][0]["hide"] and q[0]["s"] - ph[k - 1][-1]["e"] < .35 and not re.search(r"[.?!]$", ph[k - 1][-1]["w"]))]
    out, mx = [], C["max_words"]
    for q in ph:   # chọn cách chia gần 4 từ nhất, không cắt đôi từ khoá, theo điểm ngắt Claude đặt
        n = len(q); best = [0] + [1e9] * n; prev = [0] * (n + 1)
        for j in range(1, n + 1):
            for i in range(max(0, j - mx), j):
                mid = sum(50 for x in q[i + 1:j] if x.get("brk")); split = 0 if i == 0 or q[i].get("brk") else (12 * bool(q[i].get("glue")) + 40 * bool(q[i].get("cw"))) - (5 if q[i - 1]["w"].endswith(",") else 0)
                c = best[i] + (j - i - 4) ** 2 + mid + split + (7 if j - i > 1 and width(" ".join(x["w"] for x in q[i:j]), C["size"]) > 2 * (SAFE["x1"] - W // 2) - 24 else 0)   # ưu tiên một dòng
                if c < best[j]: best[j], prev[j] = c, i
        cuts = [n]
        while cuts[-1]: cuts.append(prev[cuts[-1]])
        cuts = cuts[::-1]; out += [q[x:y] for x, y in zip(cuts, cuts[1:])]
    i = 1
    while i < len(out):   # còn lẻ 1 từ thì nhập với cụm trước nếu cùng câu, cùng cảnh
        x, y = out[i - 1], out[i]
        if min(len(x), len(y)) == 1 and len(x) + len(y) <= mx and y[0]["s"] - x[-1]["e"] < .35 and not y[0].get("brk") and x[-1]["view"] == y[0]["view"] and x[-1]["hide"] == y[0]["hide"] and x[-1].get("mode") == y[0].get("mode") and not re.search(r"[.?!]$", x[-1]["w"]): out[i - 1] = x + y; del out[i]
        else: i += 1
    return [g for g in out if not g[0]["hide"]], 2 * (SAFE["x1"] - W // 2) - 24   # căn giữa khung, hai bên chừa đều để nút TikTok bên phải không che

def keyset(words, keywords):
    """Đánh dấu từ thuộc cụm từ khoá (khớp cả cụm nhiều từ)."""
    n = [norm(w["w"]) for w in words]; hit = set()
    for k in keywords:
        p = [norm(x) for x in k.split()]
        for i in range(len(n) - len(p) + 1):
            if n[i:i + len(p)] == p: hit |= set(range(i, i + len(p)))
    return hit

def build(words, keywords, path, total):
    hit = keyset(words, keywords)
    for i, w in enumerate(words): w["k"] = i; w["glue"] = i in hit and i - 1 in hit and not words[i - 1]["w"].endswith((".", ","))
    cw = [k.strip() for k in (KIT / "compounds.txt").read_text().replace("\n", ",").split(",") if k.strip()] if (KIT / "compounds.txt").exists() else []   # từ ghép không được tách đôi giữa hai cụm hay hai dòng
    n = [norm(w["w"]) for w in words]
    for k in cw:
        q = [norm(x) for x in k.split()]
        for i in range(len(n) - len(q) + 1):
            if n[i:i + len(q)] == q and not any(words[j]["w"][-1] in ".,?!" for j in range(i, i + len(q) - 1)):
                for j in range(i + 1, i + len(q)): words[j]["cw"] = True
    gs, maxw = groups(words); size = C["size"]
    cx = W // 2
    tc = lambda t: f"{int(t//3600)}:{int(t%3600//60):02}:{t%60:05.2f}"
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{BRAND['fonts']['caption_family']},{size},{ass_color(COL['white'])},{ass_color(COL['white'])},{ass_color(COL['bg'])},{ass_color(COL['bg'])},0,0,0,0,100,100,{C['spacing']},0,1,{C['outline']},0,5,0,0,0,1
Style: Ink,{BRAND['fonts']['caption_family']},{size},{ass_color(INK)},{ass_color(COL['bg'])},{ass_color(PAPER)},{ass_color(COL['white'])},0,0,0,0,100,100,{C['spacing']},0,1,9,0,5,0,0,0,1
Style: Box,{BRAND['fonts']['caption_family']},{size},{ass_color(COL['white'])},{ass_color(COL['white'])},{ass_color(COL['bg'])},{ass_color(COL['bg'])},0,0,0,0,100,100,{C['spacing']},0,4,0,22,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for n, g in enumerate(gs):
        s = g[0]["s"]; nxt = gs[n + 1][0]["s"] if n + 1 < len(gs) else total
        e = min(g[-1]["e"] + .25, nxt, g[-1].get("limit", total))
        tok = [w["w"] for w in g]
        line, fs = [list(range(len(g)))], size
        if width(" ".join(tok), fs) > maxw:   # quá rộng thì chia 2 dòng cân nhau
            k = min(range(1, len(tok)), key=lambda k: max(width(" ".join(tok[:k]), fs), width(" ".join(tok[k:]), fs)) + 260 * bool(g[k].get("cw"))) if len(tok) > 1 else 0
            if k: line = [list(range(k)), list(range(k, len(tok)))]
            while max(width(" ".join(tok[i] for i in l), fs) for l in line) > maxw and fs > 40: fs -= 2
        esc = lambda x: x.replace("{", "(").replace("}", ")")
        base, ink = g[0].get("mode") or (CY.get(g[0]["view"], 1290), False); c0, c1 = (INK, COL["lime_deep"]) if ink else (COL["white"], COL["lime"])   # nền giấy sáng: chữ mực viền ngà, từ khoá xanh đậm
        col = lambda i: ("{\\c" + ass_color(c1) + "}" + esc(tok[i]) + "{\\c" + ass_color(c0) + "}") if g[i]["k"] in hit else esc(tok[i])
        txt = "\\N".join(" ".join(col(i) for i in l) for l in line)
        cy = base - (max(0 if g[0]['view'] in ('card', 'screenfull') else round(fs * .62), base + round(fs * 1.18) - zones.BOTTOM) if len(line) > 1 else 0)   # 2 dòng: đẩy lên vừa đủ để đáy vẫn trong vùng an toàn; cảnh có mặt thì luôn đẩy nửa dòng để không chạm dải người
        fx = f"{{\\pos({cx},{cy})\\fad(130,0)" + (f"\\fs{fs}" if fs != size else "") + "}"
        ev.append(f"Dialogue: 0,{tc(s)},{tc(max(e, s + .12))},{'Ink' if ink else 'Box' if g[0]['view'] == 'broll' else 'Cap'},,0,0,0,,{fx}{txt}")
    Path(path).write_text(head + "\n".join(ev) + "\n"); return len(ev)
