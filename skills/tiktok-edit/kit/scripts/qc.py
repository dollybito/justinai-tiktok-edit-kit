"""Tự kiểm tra video sau khi dựng. Thoát mã 1 nếu có lỗi phải sửa.  python scripts/qc.py [file.mp4]"""
import sys, re
import cv2, numpy as np
from common import *
import zones
from media import scene_at, xcorr

res = []
def ck(name, ok, info=""): res.append(dict(name=name, ok=bool(ok), info=info)); print(("ĐẠT  " if ok else "LỖI  ") + name + (f": {info}" if info else ""))
def pipe(args, shape):
    p = subprocess.Popen([FFMPEG, "-v", "error", *args, "-f", "rawvideo", "-"], stdout=subprocess.PIPE, cwd=WORK); n = int(np.prod(shape))
    while len(b := p.stdout.read(n)) == n: yield np.frombuffer(b, np.uint8).reshape(shape)
    p.wait()

B = load(WORK / "build.json"); AT, args = [], []
for a in sys.argv[1:]:
    if a.startswith("--"): mode = a
    elif locals().get("mode") == "--at": AT.append(float(a))
    else: args.append(a)
f = Path(args[0]).resolve() if args else ROOT / B["file"]; ing = load(WORK / "ingest.json")
d = json.loads(run([FFPROBE, "-v", "error", "-count_packets", "-show_streams", "-of", "json", f])); v = next(s for s in d["streams"] if s["codec_type"] == "video"); au = next(s for s in d["streams"] if s["codec_type"] == "audio")
ck("Khung hình 1080x1920, 30fps", (v["width"], v["height"], v["r_frame_rate"], v["pix_fmt"]) == (W, H, "30/1", "yuv420p"), f"{v['width']}x{v['height']} {v['r_frame_rate']} {v['pix_fmt']}")
nf = int(v["nb_read_packets"]); ck("Đủ số khung hình", nf == B["frames"], f"{nf}/{B['frames']}")
dv, da = nf / FPS, float(au["duration"]); ck("Hình và tiếng dài bằng nhau", abs(dv - da) < .06 and abs(float(v.get("start_time", 0)) - float(au.get("start_time", 0))) < .03, f"{dv:.2f}s / {da:.2f}s")

ck("Video là bản dựng mới nhất", f.stat().st_mtime >= (WORK / "plan.json").stat().st_mtime, "plan.json đã đổi sau khi dựng, chạy lại build.py" if f.stat().st_mtime < (WORK / "plan.json").stat().st_mtime else "")

# Khung đen hoặc trống, và khung bị đứng
blank, still, prev, st, DF = [], [], None, 0, []
for i, g in enumerate(pipe(["-i", str(f), "-vf", "scale=108:192,format=gray"], (192, 108))):
    if np.percentile(g, 99.5) - np.percentile(g, .5) < 8: blank.append(i)
    st = st + 1 if prev is not None and np.abs(g.astype(int) - prev).mean() < .02 else 0
    if st == 45: still.append(round((i - 45) / FPS, 1))
    DF.append(0 if prev is None else float(np.abs(g.astype(int) - prev).mean())); prev = g.astype(int)
runs_ = np.split(np.array(blank), np.where(np.diff(blank) > 1)[0] + 1) if blank else []
bad = [(round(r[0] / FPS, 2), len(r)) for r in runs_ if len(r) > 5]
ck("Không có khung đen hoặc trống", not bad, "; ".join(f"giây {t} ({n} khung)" for t, n in bad))
if still: print("  Lưu ý: hình đứng yên hơn 1.5s tại giây", still)

# Tiếng trong file cuối khớp đường tiếng dựng
x = read_audio(f, 8000); y = read_audio(WORK / "voice.wav", 8000); n = min(len(x), len(y)); F = np.fft.rfft(x[:n], 2 * n) * np.conj(np.fft.rfft(y[:n], 2 * n)); c = np.fft.irfft(F); k = int(np.argmax(c)); k = k - 2 * n if k > n else k
ck("Tiếng không bị lệch khi xuất", abs(k / 8000) < .02, f"{1000*k/8000:.0f} ms")

# Hai góc máy: so lại tiếng của từng đoạn màn hình với camera
cache, off = {}, []
def seg_audio(sc, role, t, d):
    s = sc["sources"][role]; p = s["file"]
    if p not in cache: cache[p] = read_audio(absp(p), 8000)
    a = round((t - sc["t0"] + s["offset"]) * 8000); return cache[p][max(0, a):a + round(d * 8000)]
two = False
for g in B["segments"]:
    sc = scene_at(ing, g["start"]); o = sc["sources"].get("screen")
    if g.get("view") in ("screen", "split") and o and o.get("has_audio") and sc["master"] != "screen":
        two = True; mid = (g["start"] + g["end"]) / 2; t = max(sc["t0"], min(mid - 4, sc["t0"] + sc["duration"] - 8)); t = max(t, sc["t0"] - o["offset"])
        a, b = seg_audio(sc, sc["master"], t, 8), seg_audio(sc, "screen", t, 8)
        if min(len(a), len(b)) < 24000: continue
        o_, pk, ratio = xcorr(a, b); off.append((o_, pk if ratio > 1.3 else 0, g["i"] + 1))
if two:
    sure = [o for o in off if o[1] > .2]; worst = max((abs(o[0]) for o in sure), default=None)
    ck("Hai góc máy khớp tiếng", worst is not None and worst <= .045, f"lệch lớn nhất {worst*1000:.0f} ms trên {len(sure)}/{len(off)} đoạn" if worst is not None else "không đo được, xem bằng mắt rồi chỉnh offset")

# Mặt người nói có nằm trọn trong khung không
from media import faces
lost, seen = [], 0; cover = [(o["at"], o["at"] + o["dur"]) for o in B["overlays"] if o.get("hide") and o["template"] != "hook_title"]
for g in B["segments"]:
    t = (g["f0"] + g["n"] / 2) / FPS
    if g.get("view", "face") != "face" or any(a <= t < b for a, b in cover): continue
    r = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{t:.3f}", "-i", str(f), "-frames:v", "1", "-vf", "scale=360:640", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout; b = faces(np.frombuffer(r, np.uint8).reshape(640, 360, 3).copy()); seen += 1
    if not b or not .28 < max(b, key=lambda q: q[3])[0] < .72: lost.append(f"{t:.1f}")
if seen: ck("Mặt nằm giữa khung hình", not lost, f"lệch hoặc mất mặt ở giây {', '.join(lost)}: chỉnh face_xy, hoặc đổi sang thẻ/B-roll" if lost else f"{seen} đoạn")

# Từng chỗ cắt: tiếng bụp, cụt chữ, hình nháy, mặt giật (Justin 24/12/2026)
import cuts
for n_, ok_, i_ in cuts.check(f, B, DF): ck(n_, ok_, i_)

# Phụ đề: font, dấu tiếng Việt, vùng an toàn (đo trên điểm ảnh thật)
from fontTools.ttLib import TTFont
import unicodedata
cm = TTFont(KIT / BRAND["fonts"]["caption_file"]).getBestCmap(); ass = (WORK / "captions.ass").read_text(); lines = [re.sub(r"\{[^}]*\}", "", l.split(",", 9)[9]).replace("\\N", " ") for l in ass.splitlines() if l.startswith("Dialogue")]
miss = {ch for l in lines for ch in l if ord(ch) not in cm}; ck("Phụ đề đủ dấu tiếng Việt", not miss and all(l == unicodedata.normalize("NFC", l) for l in lines), "thiếu " + " ".join(miss) if miss else f"{len(lines)} cụm")
r = subprocess.run([FFMPEG, "-v", "verbose", "-f", "lavfi", "-i", f"color=black:s={W}x{H}:r=2:d={dv:.2f}", "-vf", "ass=captions.ass:fontsdir=../assets/brand_kit/fonts", "-f", "null", "-"], capture_output=True, text=True, cwd=WORK)
want = BRAND["fonts"]["caption_family"].replace(" ", ""); sel = re.findall(r"fontselect:.*?->\s*(\S+)", r.stderr); ck("Dùng đúng font thương hiệu", bool(sel) and all(want.lower() in s.lower().replace("-", "") for s in sel), ", ".join(sorted(set(sel))))
bb = [W, H, 0, 0]
for g in pipe(["-f", "lavfi", "-i", f"color=black:s={W}x{H}:r=6:d={dv:.3f}", "-vf", "ass=captions.ass:fontsdir=../assets/brand_kit/fonts,format=gray"], (H, W)):
    ys, xs = np.where(g[::2, ::2] > 60)
    if len(ys): bb = [min(bb[0], xs.min() * 2), min(bb[1], ys.min() * 2), max(bb[2], xs.max() * 2), max(bb[3], ys.max() * 2)]
ck("Phụ đề trong vùng an toàn", bb[0] >= SAFE["x0"] and bb[1] >= SAFE["y0"] and bb[2] <= SAFE["x1"] and bb[3] <= SAFE["y1"], f"x {bb[0]}-{bb[2]} (cho phép {SAFE['x0']}-{SAFE['x1']}), y {bb[1]}-{bb[3]} (cho phép {SAFE['y0']}-{SAFE['y1']})")
un = [(o["template"], o["unsafe"][0]["text"]) for o in B["overlays"] if o["unsafe"]]; ck("Thẻ và chữ động trong vùng an toàn", not un, "; ".join(f"{a}: {b}" for a, b in un) or f"{len(B['overlays'])} thẻ")
jt = B.get("limbs", []); ck("Tay chân nhân vật đúng khớp", not jt, "; ".join(jt[:4]))
if (ph := B.get("physics")) is not None: ck("Vật lý đúng", not ph, "; ".join(ph[:5]))   # Justin 02/01/2027
if op := B.get("opening"):   # 3 giây đầu (Justin 31/12/2026)
    import opening
    e = opening.errors(op); ck("Mở đầu: chữ rõ ngay, hình đổi trong 3 giây", not e, "; ".join(e) or f"'{op['title']}', giây {op['change']} {op['why']}")
if wd := B.get("world"):   # cảnh liền có máy quay: đi chậm, nghỉ đủ cho đỡ mỏi mắt (Justin 31/12/2026)
    bad = [f"đoạn {q['seg']} {x}" for q in wd for x in q["calm"]]; ck("Máy quay êm, không mỏi mắt", not bad, "; ".join(bad[:4]) or "; ".join(q["note"] for q in wd))
    hs = [h for q in wd for h in q.get("heard", [])]; ck("Khung mặt bung, thu có tiếng nghe rõ", all(h[2] > -34 for h in hs), "; ".join(f"giây {h[0]:.1f} {h[2]} dB" for h in hs) or "khung mặt không đổi cỡ")
    un = [x for q in wd for x in q["unsafe"]]; ck("Chữ trong cảnh liền không bị TikTok che", not un, "; ".join(un[:4]))
# Bố cục như thiết kế web: lớp chữ và hình không chồng nhau, không dí sát nhau, đồ hoạ chừa khoảng thở phía trên đầu (Justin 22/12/2026)
HEAD_TOP = 1152;   # mép trên phụ đề cảnh có mặt: đồ hoạ dừng ở y 1111, dải người nói ở y 1280
GAP_HEAD, GAP_ITEM = 40, 32 # GAP_HEAD, GAP_ITEM = 48, 32
cut = [(g["f0"] / FPS, (g["f0"] + g["n"]) / FPS) for g in B["segments"] if g.get("view") == "cutout"]
full_card = lambda b: b[2] - b[0] > 1000 and b[3] - b[1] > 1800   # thẻ phủ kín màn hình (nền đen) che cả người, không tính
ob = [(j, o) for j, o in enumerate(B["overlays"]) if o.get("box") and not full_card(o["box"]) and o["template"] not in ("cta_end", "step_band")]
lay = []
for j, o in ob:
    a0, a1 = o["at"] + .3, o["at"] + o["dur"] - .45
    if any(a0 < y and x < a1 for x, y in cut) and o["box"][3] > HEAD_TOP - GAP_HEAD: lay.append(f"lớp {j+1} ({o['template']}) xuống tới y {o['box'][3]}, cần cách phụ đề (y {HEAD_TOP}) ít nhất {GAP_HEAD}px")
for k, (i, p) in enumerate(ob):
    for j, q in ob[k + 1:]:
        if min(p["at"] + p["dur"], q["at"] + q["dur"]) - max(p["at"], q["at"]) < .3: continue
        A, Bx = p["box"], q["box"]
        if not (A[2] + GAP_ITEM <= Bx[0] or Bx[2] + GAP_ITEM <= A[0] or A[3] + GAP_ITEM <= Bx[1] or Bx[3] + GAP_ITEM <= A[1]): lay.append(f"lớp {i+1} và {j+1} chồng hoặc sát nhau dưới {GAP_ITEM}px")
ck("Chữ và hình không chồng nhau, có khoảng thở", not lay, "; ".join(lay[:4]) or f"{len(ob)} lớp, cách phụ đề ≥ {GAP_HEAD}px, cách nhau ≥ {GAP_ITEM}px")
if load(WORK / "plan.json").get("logo", True): L = BRAND["logo"]; ck("Logo trong vùng an toàn", L["x"] >= SAFE["x0"] and L["y"] >= SAFE["y0"] and L["x"] + L["width"] <= SAFE["x1"])

# Nghe lại bản dựng: so lời thật trong video với lời cần có, bắt được "ờ" còn sót hoặc chữ bị cắt cụt
if "--listen" in sys.argv:
    import difflib
    from transcribe import FILLER, norm as nw
    import listen; heard = listen.hear(WORK / "voice.wav", listen.spans(B))   # nghe theo khúc ngắn, tiến trình riêng
    W_ = [w for s in load(WORK / "transcript.json")["segments"] for w in s["words"]]
    want_ = [nw(x) for g in B["segments"] for i, w in enumerate(W_) if g["start"] <= (w["s"] + w["e"]) / 2 < g["end"] and not w.get("cut") for x in (w["w"] + "").split()]
    got = [nw(w) for w in heard]
    fl = [w for w in got if w in FILLER and w not in want_]; m = difflib.SequenceMatcher(None, want_, got, autojunk=False); r_ = m.ratio()
    diff = [f"'{' '.join(want_[a:b])}' thành '{' '.join(got[c:d])}'" for t, a, b, c, d in m.get_opcodes() if t != "equal"]
    # Máy nghe tiếng Việt không hoàn hảo: nếu đã đo tiếng gốc cùng nhát cắt (listen_control.json) thì được kém tiếng gốc tối đa 2 điểm; không được mất cụm từ 3 chữ liền
    ctl = load(WORK / "listen_control.json") if (WORK / "listen_control.json").exists() else {}; ctl = ctl.get("match") if ctl.get("cuts") == [[g["start"], g["end"]] for g in B["segments"]] else None
    need = min(.9, ctl - .02) if ctl else .9; lost = [" ".join(want_[a:b]) for t, a, b, c, d in m.get_opcodes() if t != "equal" and (b - a) - (d - c) >= 3]
    ck("Lời nói sau khi cắt còn nguyên", r_ > need and not fl and not lost, f"khớp {r_*100:.1f}%" + (f" (tiếng gốc chưa xử lý: {ctl*100:.1f}%)" if ctl else "") + (f", mất cụm: {lost}" if lost else "") + (f", còn tiếng đệm: {fl}" if fl else "") + (". Khác: " + "; ".join(diff[:6]) if diff else ""))

# Âm lượng
e = subprocess.run([FFMPEG, "-nostats", "-i", str(f), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Integrated loudness:")[1]; lu = float(re.search(r"I:\s+(-?[\d.]+)", e)[1]); tp = float(re.search(r"Peak:\s+(-?[\d.]+)", e)[1])
ck("Âm lượng giọng", -18 <= lu <= -13 and tp <= -.8, f"{lu} LUFS, đỉnh {tp} dB")
lv = [s["db"] for s in B["sfx"] if s.get("file")]; ck("SFX trong mức -14 đến -18 dB", all(-18 <= x <= -14 for x in lv), f"{len(lv)} tiếng, {min(lv)} đến {max(lv)} dB" if lv else "không có tiếng nào")
if (k_ := len({round(s["t"] * 2) for s in B["sfx"] if s.get("file")}) / dv) > 1: print(f"  Tiếng dày: {k_:.1f} thời điểm có tiếng mỗi giây (nên thêm khoảng lặng, dưới 1)")
long = [(g["i"] + 1, round(g["end"] - g["start"], 1)) for g in B["segments"] if g["end"] - g["start"] > 3.6]; hid = [(o["at"], o["at"] + o["dur"]) for o in B["overlays"] if o.get("hide") and o["template"] != "hook_title"]
cut = [g["f0"] / FPS for g in B["segments"] if not any(a < g["f0"] / FPS < b for a, b in hid)] + [o["at"] + c["t"] for o in B["overlays"] for c in o["cues"]] + [o["at"] for o in B["overlays"]] + [o["at"] + o["dur"] for o in B["overlays"]] + [s["t"] for s in B["sfx"] if s["id"].startswith("w")] + [dv]; cut = sorted(set(min(c, dv) for c in cut))
gap = max((b - a, a) for a, b in zip(cut, cut[1:])); print(f"  Nhịp: lâu nhất không đổi hình {gap[0]:.1f}s, từ giây {gap[1]:.1f}" + (" (nên thêm thẻ, zoom hoặc B-roll)" if gap[0] > 3.4 else ""))

# Bảng khung hình để Claude tự nhìn lại
# mỗi cảnh, mỗi thẻ một khung; --at 8 12 thì chỉ xem quanh các giây đó
if AT: M = [min(dv - .05, max(0, x + d)) for x in AT for d in (-.4, 0, .6)]
else:
    M = sorted([(g["f0"] + g["n"] / 2) / FPS for g in B["segments"] if g.get("view") != "world"] + [(g["f0"] + x) / FPS for g in B["segments"] if g.get("view") == "world" for x in range(20, g["n"], 45)] + [o["at"] + o["dur"] * .75 for o in B["overlays"]]); M = [t for i, t in enumerate(M) if not i or t - M[i - 1] > .35]
    if len(M) > 24: M = [M[round(i * (len(M) - 1) / 23)] for i in range(24)]
T = []
for t in M:
    p = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{t:.3f}", "-i", str(f), "-frames:v", "1", "-vf", "scale=216:384", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    im = np.frombuffer(p, np.uint8).reshape(384, 216, 3).copy(); im = zones.paint(cv2.resize(im, (W, H))); im = cv2.resize(im, (216, 384), interpolation=cv2.INTER_AREA); cv2.putText(im, f"{t:.1f}s", (5, 376), 0, .5, (30, 250, 197), 2); T.append(im)
while len(T) % 6: T.append(np.zeros_like(T[0]))
cv2.imwrite(str(WORK / "contact_sheet.jpg"), np.vstack([np.hstack(T[i:i + 6]) for i in range(0, len(T), 6)])); save(WORK / "qc.json", res)
n = sum(not r["ok"] for r in res); print(f"\n{len(res)-n}/{len(res)} mục đạt. Khung hình: workspace/contact_sheet.jpg"); sys.exit(1 if n else 0)
