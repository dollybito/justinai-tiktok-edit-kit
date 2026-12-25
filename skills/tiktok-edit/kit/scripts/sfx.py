"""Phối hiệu ứng âm thanh từ kho CC0 của skill sound-effects. KHÔNG dùng nhạc nền.
Dùng chung manifest.json, bảng loại cue và bộ mặc định của skill đó; chỉ bỏ phần nhạc."""
import html, shutil
import numpy as np
from common import *

LIB = next((p for p in (Path.home() / ".claude/skills/sound-effects/sfx", ROOT / "assets/sfx") if (p / "manifest.json").exists()), None)
# Đỉnh âm lượng từng loại, luôn trong khoảng -14 đến -18 dB
LEVEL = dict(impact=-14, whoosh=-16, transition=-16, pop=-15, ding=-16, click=-16, glitch=-17, riser=-17, tick=-18, typing=-18)
LEVEL["ui-blip"] = -18
MAXLEN = dict(whoosh=.7, transition=.7, pop=.5, click=.3, tick=.25, impact=1.1, ding=1.2, riser=1.5, glitch=.6)
PRIO = dict(reveal=6, build_up=5, appear=4, success=4, scene_cut=3, click=3, typing=3, error_or_tech=3, movement=2, hover_or_small_ui=1)
VN = dict(whoosh="vút", transition="chuyển cảnh", pop="pop", ding="ding", click="click", tick="tick", impact="nhấn mạnh", riser="dâng lên", typing="gõ phím", glitch="nhiễu", **{"ui-blip": "bíp nhẹ"})

# Tiếng đúng với hành động (bước chân, giấy, đồ rơi...), CC0, Justin 25/12/2026. Gọi thẳng tên loại: cue(t,"book_drop"). Danh sách: python scripts/sfx.py
ADIR = ROOT / "assets/sfx_action"; ACT = load(ADIR / "manifest.json") if (ADIR / "manifest.json").exists() else {}
for _n, _v in ACT.items(): LEVEL[_n], MAXLEN[_n], VN[_n] = _v["db"], _v["len"], _v["vn"]
def path(f): return ADIR / f[7:] if f.startswith("action/") else LIB / f

def manifest():
    if not LIB: raise SystemExit("Chưa có kho âm thanh. Chạy: npx skills add Barty-Bart/motion-graphics --skill sound-effects -g -a claude-code -y --copy")
    m = load(LIB / "manifest.json")
    kit = {k["category"]: k["file"] for k in m["default_kit"] if k.get("file")}
    info = {b["file"]: b for b in m["bundled"]}
    info.update({k["file"]: dict(k, attribution=k["credit"], duration_s=0) for k in m["default_kit"] if k.get("file")})
    info = {f: v for f, v in info.items() if v["license"].startswith("CC0")}   # chỉ dùng CC0
    for n, v in ACT.items():
        m["category_map"][n] = n
        for f in v["files"]: info["action/" + f] = dict(file="action/" + f, category=n, license="CC0", duration_s=v["len"])
    return m, kit, info

def options(cat, m, kit, info):
    if cat in ACT:   # đổi được sang tiếng khác cùng nhóm
        L = ["action/" + f for f in ACT[cat]["files"]]; return L + ["action/" + f for n, v in ACT.items() if n != cat and v["group"] == ACT[cat]["group"] for f in v["files"]]
    cats = m["alt_categories"].get(cat, [cat])
    L = [kit[c] for c in cats if c in kit] + sorted((f for f, v in info.items() if v["category"] in cats and f not in kit.values()), key=lambda f: info[f].get("duration_s") or 9)
    return list(dict.fromkeys(L))

_c = {}
def clip(f):
    if f not in _c:
        x = read_audio(path(f)); p = np.abs(x).max() or 1; _c[f] = x / p
    return _c[f]
def onset(x, th):
    return int(np.argmax(np.abs(x) > th))

def prio(k): return PRIO.get(k, 4.5 if k in ACT and ACT[k]["group"] in ("va", "than", "giay", "tay") else 3.5 if k in ACT else 0)
def choose(events, swaps):
    """Bỏ cue chồng nhau, gán âm thanh, áp dụng lựa chọn đổi tiếng của người dùng."""
    m, kit, info = manifest(); ev = []
    for e in sorted(events, key=lambda e: (e["t"], -prio(e["type"]))):
        if ev and e["t"] - ev[-1]["t"] < .12 and not (e["type"] != ev[-1]["type"] and e["type"] in ACT and ev[-1]["type"] in ACT and e["t"] - ev[-1]["t"] >= .06):
            if prio(e["type"]) > prio(ev[-1]["type"]): ev[-1] = e
            continue
        ev.append(dict(e))
    seen = {}
    for e in ev:
        if e["type"] not in m["category_map"]: raise SystemExit(f"Không có loại tiếng '{e['type']}' (cảnh {e.get('desc', '')}). Xem danh sách: scripts/sfx.py")
        cat = m["category_map"][e["type"]]; opt = options(cat, m, kit, info)
        own = [f for f in opt if f == kit.get(cat) or (info[f]["category"] == cat and .05 < (info[f].get("duration_s") or 9) < 1.2)] or opt
        k = seen.get(cat, 0); seen[cat] = k + 1
        # lần đầu dùng tiếng mặc định, lặp lại thì xen 1 tiếng khác cùng loại cho đỡ máy móc
        f = own[0] if k % 3 != 2 or len(own) < 2 else own[1]
        if cat in ACT: f = "action/" + ACT[cat]["files"][k % len(ACT[cat]["files"])]   # bước chân, giấy: xoay vòng các bản thu cho tự nhiên
        s = swaps.get(e["id"])
        if s == "none": f = None
        elif s:
            if s not in info: raise SystemExit(f"Không có âm thanh '{s}' trong kho CC0")
            f = s
        e.update(file=f, category=info[f]["category"] if f else cat, options=opt)
    return ev, info

def mix(ev, n):
    """Đặt từng tiếng đúng mẫu âm thanh của khung hình tương ứng."""
    out = np.zeros(n, np.float32)
    for e in ev:
        if not e["file"]: continue
        c = e["category"]; x = clip(e["file"]); t = round(round(e["t"] * FPS) * SPF)
        if c == "riser":   # kết thúc đúng lúc điểm nhấn xuất hiện
            x = x[-int(MAXLEN[c] * SR):]; p = t - len(x)
        else:
            lead = onset(x, .1 if c in ("whoosh", "transition") else .35)
            x = x[max(0, lead - 48):int(lead + (e.get("dur") or MAXLEN.get(c, 1)) * SR)]
            p = t - 48 - (2 * SPF if c in ("whoosh", "transition") else 0)   # vút bắt đầu sớm 2 khung hình
        x = x.copy(); k = min(len(x) // 3, int(.12 * SR)); x[-k:] *= np.linspace(1, 0, k) ** 2; x[:24] *= np.linspace(0, 1, 24)
        g = e.get("db", LEVEL.get(c, -16)); x *= 10 ** (g / 20) / (np.abs(x).max() or 1); e["db"] = g
        a, b = max(0, p), min(n, p + len(x))
        if b > a: out[a:b] += x[a - p:b - p]
        e["frame"] = round(e["t"] * FPS)
    return out

def report(ev, info, video):
    d = WORK / "sfx_preview"; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    used = {f for e in ev for f in [e["file"], *e["options"]] if f}
    for f in used: (d / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy(path(f), d / f)
    q = lambda s: html.escape(str(s), quote=True); rows = []
    for i, e in enumerate(ev, 1):
        o = "".join(f'<option value="{q(f)}"{" selected" if f == e["file"] else ""}>{q(VN.get(info[f]["category"], ""))} · {q(Path(f).stem)}</option>' for f in e["options"])
        rows.append(f'''<tr data-id="{q(e["id"])}" data-t="{e["t"]:.2f}" data-old="{q(e["file"] or "none")}"><td class=n>{i}</td><td><button onclick="ctx({e["t"]:.3f})">▶ {e["t"]:.2f}s</button></td>
<td>{q(e["desc"])}<small>khung hình {e.get("frame", "")} · {e.get("db", "")} dB</small></td><td><select onchange="ch()"><option value="none"{"" if e["file"] else " selected"}>Không có tiếng</option>{o}</select><button class=g onclick="one(this)">Nghe riêng</button></td></tr>''')
    v = os.path.relpath(video, WORK)
    (WORK / "sfx_report.html").write_text(f'''<!doctype html><html lang=vi><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Kiểm tra SFX</title><style>
body{{font:16px/1.45 "Plus Jakarta Sans",system-ui;background:{COL["bg"]};color:#fff;margin:0;padding:32px;display:grid;grid-template-columns:320px minmax(0,1fr);gap:36px;max-width:1240px}}video{{width:320px;position:sticky;top:32px;background:#000}}
h1{{font-size:28px;margin:0 0 6px;font-weight:600}}p{{color:#bababa;margin:0 0 20px}}table{{width:100%;border-collapse:collapse}}td{{padding:14px 10px 14px 0;border-top:1px solid #1f1f1f;vertical-align:top}}small{{display:block;color:#989898}}.n{{color:#989898;width:28px}}
button{{font:inherit;font-weight:500;background:{COL["lime"]};color:{COL["bg"]};border:0;padding:7px 12px;cursor:pointer}}.g{{background:#1f1f1f;color:#fff;margin-left:8px}}select{{font:inherit;background:#111;color:#fff;border:1px solid #4c4c4c;padding:6px;max-width:260px}}button:focus-visible,select:focus-visible{{outline:2px solid #fff}}
.changed td{{background:#161616}}#out{{width:100%;box-sizing:border-box;background:#111;color:#fff;border:1px solid #4c4c4c;padding:12px;font:inherit;min-height:90px;margin-top:24px}}@media(max-width:800px){{body{{grid-template-columns:1fr}}body{{padding:16px}}video{{position:static;width:min(320px,100%)}}table,tbody{{display:block}}tr{{display:flex;flex-wrap:wrap;gap:8px;padding:12px 0;border-top:1px solid #1f1f1f}}td{{border:0;padding:0}}td:last-child{{width:100%;display:flex;gap:8px}}select{{min-width:0;flex:1}}.g{{margin:0}}}}</style>
<div><video id=v controls playsinline src="{q(v)}"></video></div><div><h1>Kiểm tra hiệu ứng âm thanh</h1><p>Bấm mốc giây để nghe trong video. Muốn đổi thì chọn tiếng khác, rồi sao chép câu ở cuối trang gửi cho Claude.</p>
<table>{"".join(rows)}</table><textarea id=out readonly aria-label="Yêu cầu đổi tiếng">Chưa đổi tiếng nào.</textarea><p><button onclick="out.select();navigator.clipboard?navigator.clipboard.writeText(out.value):document.execCommand('copy')">Sao chép yêu cầu</button></p></div>
<script>let h;const v=document.getElementById('v'),out=document.getElementById('out');function ctx(t){{clearTimeout(h);v.currentTime=Math.max(0,t-.7);v.play();h=setTimeout(()=>v.pause(),2000)}}
function one(b){{const f=b.previousElementSibling.value;if(f!=='none')new Audio('sfx_preview/'+f).play()}}
function ch(){{const L=[];document.querySelectorAll('tr[data-id]').forEach(r=>{{const f=r.querySelector('select').value,c=f!==r.dataset.old;r.classList.toggle('changed',c);if(c)L.push(`- ${{r.dataset.id}} (giây ${{r.dataset.t}}): ${{f}}`)}});out.value=L.length?'Đổi SFX cho bản nháp TikTok:\\n'+L.join('\\n'):'Chưa đổi tiếng nào.'}}</script></html>''')

if __name__ == "__main__":   # danh sách tiếng theo hành động
    for n, v in ACT.items(): print(f"{n:16} {v['vn']}" + (f" ({len(v['files'])} bản thu)" if len(v["files"]) > 1 else ""))
