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
# Kho tiếng chuyên nghiệp Sonniss (Justin 31/12/2026): chỉ nằm trên máy này. Giấy phép cho dùng trong video, KHÔNG cho phát lại file tiếng: không chép vào Skill, bộ công cụ hay GitHub. Thêm bằng scripts/sfx_import.py
PDIR = ROOT / "assets/sfx_pro"; PRO = load(PDIR / "manifest.json") if (PDIR / "manifest.json").exists() else {}
for _n, _v in PRO.items():
    if "db" in _v: LEVEL[_n], MAXLEN[_n], VN[_n] = _v["db"], _v["len"], _v["vn"]
ALT = dict(music_box="ding", power_up="ding", sparkle="ding", bass_drop="impact", type_key="tick", type_carriage="ratchet", phone_dial="gears", tape_measure="ratchet", counter="tick", robot_motor="gears", card_shuffle="paper_rustle", wood_blocks="wood_tap", velcro="paper_tear", spray="steam", suitcase_open="latch", deny="bonk", wind_up="ratchet")
# Tiếng lướt gió cho chuyển động lớn (Justin 31/12/2026: khung mặt bung ra mà không nghe tiếng). Đỉnh tiếng rơi đúng giây ghi, nghe được trên loa điện thoại
W1, W2, W3, W4 = "transition/fs-786514-swoosh-v2.ogg", "whoosh/fs-169867-swoosh.ogg", "kit/whoosh.ogg", "whoosh/fs-683101-quick-woosh.ogg"
SWEEP = dict(expand=dict(vn="bung to ra (khung mặt kín màn hình)", db=-14, len=1.1, files=[W1, W3], add=[["whoosh/fs830856.ogg", -19, .03], ["pro/whoosh/woosh-sweep-slide-infographics-basic.flac", -21, .02]]),
             shrink=dict(vn="thu nhỏ lại (khung mặt về chỗ cũ)", db=-16, len=.9, files=[W3, W4], add=[["whoosh/fs830856.ogg", -20, .02]]),
             glide=dict(vn="lướt sang cảnh khác", db=-16, len=1.5, files=[W2, W1], add=[["transition/fs-816262-broomstick-whoosh-3-quiet-okm1.ogg", -20]]),
             fall=dict(vn="vật rơi, gió rít nhẹ", db=-16, len=1.5, files=[W2], add=[]))
for _n, _v in SWEEP.items(): LEVEL[_n], MAXLEN[_n], VN[_n] = _v["db"], _v["len"], _v["vn"]
BASE = ("impact", "whoosh", "transition", "pop", "ding", "click", "tick", "typing", "riser", "glitch", "ui-blip")
def path(f): return PDIR / f[4:] if f.startswith("pro/") else ADIR / f[7:] if f.startswith("action/") else LIB / f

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
    for n in BASE: m["category_map"].setdefault(n, n)   # gọi thẳng loại tiếng cho lớp đi kèm
    for n, v in PRO.items():
        m["category_map"].setdefault(n, n)
        for q in v["files"]: info["pro/" + q["file"]] = dict(file="pro/" + q["file"], category=n, license="Sonniss GDC 2026", duration_s=q["dur"])
    for n in SWEEP: m["category_map"].setdefault(n, n)
    for n, alt in ALT.items():   # máy không có kho riêng: dùng tiếng CC0 gần nhất
        if n not in PRO: m["category_map"].setdefault(n, alt)
    return m, kit, info

def pro(cat): return ["pro/" + q["file"] for q in PRO.get(cat, {}).get("files", []) if (PDIR / q["file"]).exists()]
def options(cat, m, kit, info): return list(dict.fromkeys(pro(cat) + options_(cat, m, kit, info)))
def options_(cat, m, kit, info):
    if cat in SWEEP: return [W1, W2, W3, W4]
    if cat in PRO and cat not in ACT and cat not in BASE: return []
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

def prio(k): return PRIO.get(k, 4.5 if k in ACT and ACT[k]["group"] in ("va", "than", "giay", "tay") else 3.5 if k in ACT or k in PRO else 0)
def choose(events, swaps):
    """Bỏ cue chồng nhau, gán âm thanh, áp dụng lựa chọn đổi tiếng của người dùng."""
    m, kit, info = manifest(); ev = []; turn = {}
    def layer(q, e):   # lớp đi kèm: [loại, dB, lệch giây]
        if "/" in q[0]: return dict(file=q[0], category="sweep" if e["type"] in SWEEP else info[q[0]]["category"], db=q[1] if len(q) > 1 else -22, off=q[2] if len(q) > 2 else 0)   # chỉ đích danh một file
        c = m["category_map"].get(q[0])
        if not c: raise SystemExit(f"Không có loại tiếng '{q[0]}' (lớp kèm của {e.get('desc', '')})")
        L = pro(c) or (["action/" + f for f in ACT[c]["files"]] if c in ACT else [f for f in options_(c, m, kit, info) if info[f]["category"] == c or f == kit.get(c)]); k = turn.get(c, 0); turn[c] = k + 1
        return dict(file=L[k % len(L)], category=c, db=q[1] if len(q) > 1 else -22, off=q[2] if len(q) > 2 else 0)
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
        if L := pro(cat): L = L + ([f] if f and len(L) < 3 and f not in L else []); f = L[k % len(L)]   # có tiếng chuyên nghiệp thì ưu tiên, xoay vòng cho khỏi lặp
        if cat in SWEEP: f = SWEEP[cat]["files"][k % len(SWEEP[cat]["files"])]; e["with"] = [q for q in SWEEP[cat]["add"] if q[0] in info] + list(e.get("with", []))
        s = swaps.get(e["id"])
        if s == "none": f = None
        elif s:
            if s not in info: raise SystemExit(f"Không có âm thanh '{s}' trong kho")
            f = s
        if f and e.get("with"): e["layers"] = [layer(q, e) for q in e["with"]]
        e.update(file=f, category=cat if cat in SWEEP else info[f]["category"] if f else cat, options=opt)
    return ev, info

def one(f, c, db, t, dur=None):
    """(mẫu bắt đầu, sóng) của một tiếng đặt đúng khung hình."""
    x = clip(f)
    if c in SWEEP or c == "sweep":   # đỉnh tiếng rơi đúng giây t; bù cho tiếng toàn âm trầm vì loa điện thoại không phát được
        L = int((dur or MAXLEN.get(c, 1)) * SR); pk = int(np.abs(x).argmax()); a = max(0, pk - int(L * .55)); x = x[a:a + L].copy(); p = t - (pk - a); k = min(len(x) // 3, int(.3 * SR)); x[-k:] *= np.linspace(1, 0, k) ** 2; k = min(pk - a, int(.09 * SR)); x[:k] *= np.linspace(0, 1, k) if k else 1
        F = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / SR); hp = np.abs(np.fft.irfft(F * (q > 250), len(x))).max(); up = min(10 ** (7 / 20), .8 / max(hp, 1e-6)) if c != "sweep" else 1
        return p, x * 10 ** (db / 20) * max(1, up)
    if c == "riser": x = x[-int(MAXLEN[c] * SR):]; p = t - len(x)   # kết thúc đúng lúc điểm nhấn xuất hiện
    else:
        lead = onset(x, .1 if c in ("whoosh", "transition") else .35)
        x = x[max(0, lead - 48):int(lead + (dur or MAXLEN.get(c, 1)) * SR)]
        p = t - 48 - (2 * SPF if c in ("whoosh", "transition") else 0)   # vút bắt đầu sớm 2 khung hình
    x = x.copy(); k = min(len(x) // 3, int(.12 * SR)); x[-k:] *= np.linspace(1, 0, k) ** 2; x[:24] *= np.linspace(0, 1, 24)
    return p, x * 10 ** (db / 20) / (np.abs(x).max() or 1)

ROOM = .24   # độ vang phòng ngắn chung cho mọi tiếng, để các tiếng nghe như ở cùng một chỗ
def mix(ev, n, room=False):
    """Đặt từng tiếng đúng khung hình. Hai kênh: pan -1 trái, 1 phải, pan2 là chỗ tới; layers là các lớp kèm nhỏ hơn (Justin 31/12/2026)."""
    out = np.zeros((n, 2), np.float32)
    for e in ev:
        if not e["file"]: continue
        g = e["db"] = e.get("db", LEVEL.get(e["category"], -16)); t = round(round(e["t"] * FPS) * SPF); e["frame"] = round(e["t"] * FPS); P0 = max(-.8, min(.8, e.get("pan", 0))); P1 = max(-.8, min(.8, e.get("pan2", P0)))
        for f, c, db, off, d in [(e["file"], e["category"], g, 0, e.get("dur"))] + [(q["file"], q["category"], min(q["db"], g - 2), q["off"], None) for q in e.get("layers", [])]:
            p, x = one(f, c, db, t + round(off * SR), d); th = (np.linspace(P0, P1, len(x)) + 1) * np.pi / 4; y = (np.stack([x * np.cos(th), x * np.sin(th)], 1) * 2 ** .5).astype(np.float32); a, b = max(0, p), min(n, p + len(x))
            if b > a: out[a:b] += y[a - p:b - p]
    if room:   # nền phòng rất nhẹ cho cảnh liền, để chỗ không có hiệu ứng không bị trống (không phải nhạc)
        f = LIB / "ambience/fs-426767-apartment-room-tone-wav.ogg"
        if f.exists(): r = read_audio(f); r = np.concatenate([r, r[::-1]]) / np.sqrt((r ** 2).mean()); r = np.tile(r, (n + SR * 8) // len(r) + 1); bed = np.stack([r[:n], r[SR * 7:SR * 7 + n]], 1) * 10 ** (-54 / 20) * np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / (.3 * SR))[:, None]
        else: room = False
    if not np.abs(out).max(): return out
    k = int(.42 * SR); ir = np.random.default_rng(3).normal(0, 1, (k, 2)) * np.exp(-np.arange(k) / SR / .085)[:, None]; ir[:int(.012 * SR)] = 0; N = 1 << (n + k).bit_length(); fr = np.fft.rfftfreq(N, 1 / SR)[:, None]
    wet = np.fft.irfft(np.fft.rfft(out.mean(1, keepdims=True), N, 0) * np.fft.rfft(ir, N, 0) / (1 + (fr / 3800) ** 2), axis=0)[:n]
    if room: out = out + bed.astype(np.float32)
    return out + (wet * ROOM * np.sqrt((out ** 2).sum() / max((wet ** 2).sum(), 1e-9))).astype(np.float32)

def report(ev, info, video):
    d = WORK / "sfx_preview"; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    used = {f for e in ev for f in [e["file"], *e["options"]] if f and path(f).exists()}
    for f in used: (d / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy(path(f), d / f)
    q = lambda s: html.escape(str(s), quote=True); rows = []
    for i, e in enumerate(ev, 1):
        o = "".join(f'<option value="{q(f)}"{" selected" if f == e["file"] else ""}>{q(VN.get(info[f]["category"], ""))} · {q(Path(f).stem)}</option>' for f in e["options"])
        rows.append(f'''<tr data-id="{q(e["id"])}" data-t="{e["t"]:.2f}" data-old="{q(e["file"] or "none")}"><td class=n>{i}</td><td><button onclick="ctx({e["t"]:.3f})">▶ {e["t"]:.2f}s</button></td>
<td>{q(e["desc"])}<small>khung hình {e.get("frame", "")} · {e.get("db", "")} dB{" · " + ("trái" if e["pan"] < 0 else "phải") if abs(e.get("pan", 0)) > .1 else ""}{" · kèm " + ", ".join(VN.get(q["category"], q["category"]) for q in e["layers"]) if e.get("layers") else ""}</small></td><td><select onchange="ch()"><option value="none"{"" if e["file"] else " selected"}>Không có tiếng</option>{o}</select><button class=g onclick="one(this)">Nghe riêng</button></td></tr>''')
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
    for n, v in ACT.items(): print(f"{n:16} {v['vn']}" + (f" ({len(v['files']) + len(pro(n))} bản thu)" if len(v["files"]) + len(pro(n)) > 1 else ""))
    for n, v in PRO.items():
        if n not in ACT and n not in BASE: print(f"{n:16} {v['vn']}" + (f" ({len(v['files'])} bản thu)" if len(v["files"]) > 1 else "") + "  [kho riêng]")
