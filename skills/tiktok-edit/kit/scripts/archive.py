"""Cất video đã chốt vào output_final theo tháng, và theo dõi phần đã đưa lên Google Drive (cùng cách chia tháng).

output_final/2026-12/
   videos/2026-12-24_cong-thuc-prompt.mp4         thumbnails/2026-12-24_cong-thuc-prompt.jpg      
   source/2026-12-24_cong-thuc-prompt/            originals/ (file trong input_raw), du_an.zip (kịch bản dựng), noi-dung.txt

Mọi thứ đều lên Drive. Chốt xong thì máy chỉ giữ thumbnail, du_an.zip, noi-dung.txt và danh sách (Justin 24/12/2026, cách C)

  python scripts/archive.py draft <tên video>               # bản cũ đã có bản mới thay: chuyển sang drafts/
  python scripts/archive.py drive-done                     # sau mỗi lần chốt: đưa hết lên Drive, tải ngược về so khớp, rồi xoá file nặng trên máy
  python scripts/archive.py drive-push [--month 2026-12]   # chỉ đưa lên và so khớp, không xoá
  python scripts/archive.py drive-free                     # chỉ in danh sách file nặng đủ điều kiện xoá, không xoá
  python scripts/archive.py drive-auto on|off              # người dùng đã duyệt cho tự xoá hay chưa
  python scripts/archive.py drive-month 2027-01 <id>       # ghi nhận thư mục tháng vừa tạo trên Drive
  python scripts/archive.py drive-status
  python scripts/archive.py drive-fetch <tên video> [thư mục] [--video]   # lấy raw từ Drive về (thêm --video: cả video thành phẩm)
  python scripts/archive.py drive-set <link thư mục TikTok trên Drive> "<đường dẫn trong My Drive>"
"""
import csv, hashlib, os, re, subprocess, sys, threading, time, unicodedata, zipfile
from concurrent.futures import ThreadPoolExecutor
from common import *
LIB = OUT; DB = LIB / ".drive.json"; COLS = ["Ngày", "Tên video", "Nội dung", "Từ khoá", "Giây", "Video", "Thumbnail"]; UP = ("videos", "thumbnails"); DRAFT = "drafts"   # ba thư mục này lên Drive; drafts: bản cũ đã được bản khác thay
KEEP = ("plan.json", "thumb.json", "thumb_art.svg", "transcript.json", "transcript.srt", "ingest.json", "input_sig.json", "source.json", "build.json", "qc.json")
REGEN = ("delivered", "thumb_pick", "thumb_render", "thumb_sheet.jpg", "thumb_check.jpg", "thumbnail.jpg", "ban_thu.mp4", "render", "clean", "sfx_preview", "sfx_report.html", "mix.wav", "voice.wav", "voice_raw.wav", "captions.ass", "contact_sheet.jpg", "source_sheet.jpg", "transcript_index.txt")

def slug(t):
    t = unicodedata.normalize("NFD", t.replace("đ", "d").replace("Đ", "D")); t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:60].strip("-")
real = lambda d: sorted(p for p in d.rglob("*") if p.is_file() and not p.name.startswith("."))

def spoken():
    from build import Plan
    P = Plan(load(WORK / "plan.json")); out = []
    for g in P.seg: out += [P.fix.get(i, w["w"]) for i, w in enumerate(P.words) if g["start"] <= (w["s"] + w["e"]) / 2 < g["end"] and not w.get("cut")]
    return " ".join(x for x in out if x), P.p.get("keywords", []), round(P.total, 1)

def listing(path, row):
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig"))) if path.exists() else []
    rows = sorted([r for r in rows if r["Video"] != row["Video"]] + [row], key=lambda r: r["Video"])
    with path.open("w", encoding="utf-8-sig", newline="") as f: w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(rows)

def close(title, f):
    s = slug(title)
    if not s: raise SystemExit("Cần tên video, ví dụ: close \"Công thức prompt 5 phần\"")
    text, kw, dur = spoken(); day = time.strftime("%Y-%m-%d"); name = f"{day}_{s}"; n = 2
    M = LIB / day[:7]
    while (M / "source" / name).exists() or (M / "videos" / f"{name}.mp4").exists(): name = f"{day}_{s}-{n}"; n += 1
    d = M / "source" / name; (d / "originals").mkdir(parents=True); [(M / k).mkdir(exist_ok=True) for k in UP]
    v = M / "videos" / f"{name}.mp4"; t = M / "thumbnails" / f"{name}.jpg"; shutil.move(f, v); th = f.with_name(f.stem + "_thumbnail.jpg")
    if th.exists(): shutil.move(th, t)
    for p in real(INPUT): q = d / "originals" / p.relative_to(INPUT); q.parent.mkdir(parents=True, exist_ok=True); shutil.move(p, q)
    ps = [p for p in [WORK / k for k in KEEP] + sorted(WORK.glob("track_*.json")) + (real(WORK / "broll") if (WORK / "broll").exists() else []) + sorted((WORK / "draw").glob("*.js")) + [WORK / "takes/pick.json", WORK / "takes/person.json", WORK / "demo/cuts.json"] if p.exists()]
    used = {WORK / m for m in re.findall(r'"workspace/([^"]+)"', (WORK / "plan.json").read_text())}; ps += sorted(p for p in used if p.is_file() and p not in ps)
    log_motifs(name, [p.read_text() for p in sorted((WORK / "draw").glob("*.js"))])
    with zipfile.ZipFile(d / "du_an.zip", "w", zipfile.ZIP_DEFLATED) as z: [z.write(p, p.relative_to(WORK)) for p in ps]
    with zipfile.ZipFile(d / "du_an.zip") as z:
        if z.testzip() or len(z.namelist()) != len(ps): raise SystemExit("File nén kịch bản bị hỏng, chưa dọn workspace")
    [p.unlink() for p in ps]
    for k in REGEN: p = WORK / k; shutil.rmtree(p) if p.is_dir() else p.unlink(missing_ok=True)   # file tạm, dựng lại được
    (d / "noi-dung.txt").write_text(f"{title}\nNgày: {day[8:]}/{day[5:7]}/{day[:4]}\nThời lượng: {dur} giây\nTừ khoá: {', '.join(kw)}\n\nLời nói:\n{text}\n")
    row = dict(zip(COLS, [day, title, text, ", ".join(kw), dur, str(v.relative_to(LIB)), str(t.relative_to(LIB)) if t.exists() else ""]))
    listing(LIB / "DANH_SACH.csv", row); print(f"Đã lưu: {rel(v)}" + (f" và {rel(t)}" if t.exists() else " (chưa có thumbnail)"))
    r = WORK / "reopened.txt"
    if r.exists(): o = r.read_text().strip(); r.unlink(); (any(k.split("/")[1] == "videos" and Path(k).stem == o for k in db()["files"]) or list(LIB.glob(f"20??-??/videos/{o}.mp4"))) and draft(o)
    if db()["root"]: print("Chạy nền tiếp: archive.py drive-done")

# ---- Sổ hình đã dùng: video sau không lặp lại hình và mô típ của video trước (Justin 24/12/2026)
MOTIFS = KIT / "used_motifs.md"
def log_motifs(name, codes):
    """Ghi ý tưởng từng cảnh (dòng chú thích đầu file draw) vào sổ."""
    t = MOTIFS.read_text() if MOTIFS.exists() else "# Hình và mô típ đã dùng, không dùng lại\n"
    ls = [c.strip().splitlines()[0].lstrip("/ ").strip() for c in codes if c.strip().startswith("//")]
    if ls and f"## {name}\n" not in t: MOTIFS.write_text(t.rstrip() + f"\n\n## {name}\n" + "\n".join(f"- {l}" for l in ls) + "\n")
def _sh(c): w = re.findall(r"[A-Za-z_]+|-?\d+\.?\d*|\S", re.sub(r"^\s*//.*$", "", c, flags=re.M)); return {tuple(w[i:i + 6]) for i in range(len(w) - 5)}
def reused(lim=.45):
    """Cảnh đang vẽ giống cảnh của video đã lưu. Bỏ qua chính video đó khi mở lại để sửa."""
    tr = WORK / "transcript.json"; me = tr.read_bytes() if tr.exists() else b""; lb = WORK / "draw/_lib.txt"; lib = _sh(lb.read_text()) if lb.exists() else set(); cur = {f.stem: _sh(f.read_text()) - lib for f in sorted((WORK / "draw").glob("*.js"))}; out = []
    for z in sorted(LIB.glob("20??-??/source/*/du_an.zip")):
        with zipfile.ZipFile(z) as f:
            ns = f.namelist()
            if "transcript.json" in ns and f.read("transcript.json") == me: continue
            for n in ns:
                if not (n.startswith("draw/") and n.endswith(".js")): continue
                o = _sh(f.read(n).decode()) - lib   # bỏ phần bút dùng chung, chỉ so hình vẽ
                for k, c in cur.items():
                    r = len(o & c) / max(1, min(len(o), len(c)))
                    if r >= lim: out.append((k, round(r * 100), Path(n).stem, z.parent.name))
    return out

def draft(name):
    """Chuyển một bản cũ (đã có bản khác thay) sang drafts của tháng đó, cả trên máy lẫn trên Drive. Không xoá gì."""
    n = Path(name).stem; b = db(); ks = sorted({str(p.relative_to(LIB)) for k in UP for p in LIB.glob(f"20??-??/{k}/{n}.*")} | {k for k in b["files"] if k.split("/")[1] in UP and Path(k).stem == n}); mv = {}
    if not any(k.endswith(".mp4") for k in ks): raise SystemExit("Không thấy video này trong output_final hay trên Drive")
    base = mount(b) if any(k in b["files"] for k in ks) else None
    for k in ks:
        w = f"{k[:7]}/{DRAFT}/{Path(k).name}"; a, t = LIB / k, LIB / w
        if t.exists() or w in b["files"]: raise SystemExit(f"Đã có {w}, không đè")
        if k in b["files"]:
            d = month_dir(base, b, k[:7]); x, y = d / k[8:], d / w[8:]; i = b["files"][k]["id"]; y.parent.mkdir(exist_ok=True)
            if y.exists() or gid(x) != i: raise SystemExit(f"Trên Drive không chuyển được {k}, chưa đổi gì với file này")
            x.rename(y)
            if not wait(lambda: gid(y) == i, 60): raise SystemExit(f"Trên Drive chưa chuyển xong {k}, xem lại")
            b["files"][w] = b["files"].pop(k); save(DB, b)
        if a.exists(): t.parent.mkdir(exist_ok=True); shutil.move(a, t)
        mv[k] = w
    p = LIB / "DANH_SACH.csv"; rows = list(csv.DictReader(p.open(encoding="utf-8-sig")))
    for x in rows:
        if x["Video"] in mv: x["Video"] = mv[x["Video"]]; x["Thumbnail"] = mv.get(x["Thumbnail"], x["Thumbnail"]); x["Tên video"] += "" if "(bản cũ)" in x["Tên video"] else " (bản cũ)"
    with p.open("w", encoding="utf-8-sig", newline="") as f: w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(rows)
    print("Đã chuyển sang bản cũ:", ", ".join(mv.values()))

def find(q):
    k = slug(q).split("-"); p = LIB / "DANH_SACH.csv"; on = load(DB)["files"] if DB.exists() else {}
    hit = [r for r in (csv.DictReader(p.open(encoding="utf-8-sig")) if p.exists() else []) if all(x in slug_long(" ".join(r.values())) for x in k)]
    for r in hit: print(f"{r['Ngày']} | {r['Tên video']} | {r['Giây']}s | output_final/{r['Video']}" + ("" if (LIB / r["Video"]).exists() else " (không còn trên máy)") + (" | có trên Drive" if r["Video"] in on else ""))
    print(f"{len(hit)} video")
def slug_long(t): return "-".join(slug(x) for x in t.split())

def reopen(path):
    """Mở lại video đã lưu để sửa. Chỉ chép ra, bản lưu giữ nguyên."""
    n = Path(path).stem; d = next(iter(LIB.glob(f"20??-??/source/{n}/du_an.zip")), None); d = d and d.parent   # nhận tên video hoặc đường dẫn
    if not d: raise SystemExit("Không thấy file dựng của video này trong output_final")
    if real(INPUT) or (WORK / "plan.json").exists(): raise SystemExit("Đang có video khác dở dang. Chốt video đó trước rồi mới mở lại video cũ")
    fetch(n); shutil.copytree(d / "originals", INPUT, dirs_exist_ok=True); zipfile.ZipFile(d / "du_an.zip").extractall(WORK); (WORK / "reopened.txt").write_text(n); print("Đã mở lại, sửa bằng set rồi build như thường")

# ---- Google Drive: chép vào thư mục của app Google Drive trên máy, app tự đẩy lên. Chỉ ghi sổ khi file đã có mã trên Drive
def db(): return load(DB) if DB.exists() else dict(root=None, path=None, folders={}, files={})
def todo(month=None):
    """File còn phải đưa lên hoặc chưa so khớp với bản trên Drive."""
    b = db(); ms = [month] if month else sorted(m.name for m in LIB.glob("20??-??"))
    ok = lambda k, p: (v := b["files"].get(k, {})).get("ok") and v.get("sig") == sig(p)
    return ms, [p for m in ms for k in (*UP, DRAFT, "source") for p in real(LIB / m / k) if not ok(str(p.relative_to(LIB)), p)]
def gid(p):
    """Mã trên Drive của một file hoặc thư mục. None: chưa lên xong."""
    r = subprocess.run(["xattr", "-p", "com.google.drivefs.item-id#S", str(p)], capture_output=True, text=True, timeout=30); v = r.stdout.strip()
    return v if r.returncode == 0 and re.fullmatch(r"[\w-]{20,}", v) else None
def wait(f, sec):
    t = time.time()
    while not (v := f()) and time.time() - t < sec: time.sleep(2)
    return v
def mount(b):
    """Thư mục TikTok của app Google Drive, chỉ nhận khi đúng mã đã ghi."""
    for g in (Path.home() / "Library/CloudStorage").glob("GoogleDrive-*"):
        for my in ("My Drive", "Drive của tôi"):
            try:
                if gid(g / my / b["path"]) == b["root"]: return g / my / b["path"]
            except subprocess.TimeoutExpired: raise SystemExit("App Google Drive không phản hồi. Nhờ người dùng mở app Google Drive, chờ một phút rồi chạy lại")
    raise SystemExit("KHÔNG THẤY thư mục TikTok trong app Google Drive. Nhờ người dùng mở app, kiểm tra đã đăng nhập, rồi chạy lại")

def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        while c := f.read(1 << 22): h.update(c)
    return h.hexdigest()
JX = """ObjC.import("Foundation");function run(a){var u=$.NSURL.fileURLWithPath(a[1]),e=$();if(a[0]=="evict")return $.NSFileManager.defaultManager.evictUbiquitousItemAtURLError(u,e)?"1":"0";
var v=$();u.getResourceValueForKeyError(v,"NSURLUbiquitousItemIsUploadedKey",e);return ObjC.unwrap(v)?"1":"0"}"""
def jx(c, p): return subprocess.run(["osascript", "-l", "JavaScript", "-e", JX, c, str(p)], capture_output=True, text=True, timeout=60).stdout.strip() == "1"
def evict(p):
    """Bỏ bản chép tạm của app Google Drive trên máy, bản trên Drive còn nguyên. App từ chối khi file chưa lên xong."""
    return wait(lambda: jx("evict", p) and p.stat().st_blocks == 0, 60)
def month_dir(base, b, m):
    """Thư mục tháng, nhận theo mã. Nằm ngay trong thư mục TikTok, hoặc trong thư mục quý như Q4-2026 (Drive được sắp lại theo quý, thấy ngày 29/12/2026)."""
    i = b["folders"].get(m); top = [x for x in base.iterdir() if x.is_dir()]
    return i and next((x for x in top + [y for q in top if re.fullmatch(r"Q[1-4]-20\d\d", q.name) for y in q.iterdir() if y.is_dir()] if gid(x) == i), None)
def room(n):
    if shutil.disk_usage(LIB).free < n + 3e9: raise OSError(f"máy không đủ chỗ, cần trống {(n + 3e9) / 1e9:.1f} GB")
def same_back(t, h, n):
    """Bằng chứng file đã nằm trên Drive: bỏ bản tạm, tải ngược từ Drive về, so từng byte với bản gốc."""
    if not evict(t): return False
    room(n); ok = md5(t) == h; evict(t); return ok

def fetch(name, to=None, video=False):
    """Lấy file không còn trên máy từ Drive về đúng chỗ cũ, so với dấu đã ghi lúc đưa lên. Chỉ của một video."""
    b = db(); n = Path(name).stem; base = None; c = 0
    L = [(k, v) for k, v in b["files"].items() if f"/source/{n}/" in k or video and Path(k).stem == n]
    L = [(k, v, (Path(to) / k.split("/", 2)[2] if to else LIB / k)) for k, v in L]; L = [x for x in L if not x[2].exists()]
    if L: room(sum(v["size"] for _, v, _ in L))
    if L: base = mount(b); D = {m: month_dir(base, b, m) for m in {v.get("same_as", k)[:7] for k, v, _ in L}}
    def one(x):
        k, v, t = x; w = v.get("same_as", k); d = D[w[:7]]
        if not d or not (d / w[8:]).exists(): return f"Không thấy {w} trên Drive"
        s = d / w[8:]; t.parent.mkdir(parents=True, exist_ok=True); q = t.with_name(t.name + ".part")
        try: shutil.copyfile(s, q)
        except OSError as e: q.unlink(missing_ok=True); return f"{w} chưa tải được về: {e}"
        if q.stat().st_size != v["size"] or md5(q) != v["md5"]: q.unlink(); return f"{w} lấy về không giống bản gốc, chưa dùng"
        ns = int(v["sig"].split("-")[1]); os.utime(q, ns=(ns, ns)); q.rename(t)
    with ThreadPoolExecutor(5) as ex: bad = [e for e in ex.map(one, sorted(L, key=lambda x: -x[1]["size"])) if e]
    for w in {v.get("same_as", k) for k, v, _ in L}: jx("evict", D[w[:7]] / w[8:])
    if bad: raise SystemExit("\n".join(bad) + "\nChạy lại để lấy nốt")
    c = len(L)
    if c: print(f"Đã lấy {c} file từ Drive về, giống hệt bản gốc")

LOCK = threading.RLock()
def push(month=None):
    """Đưa mọi thứ lên Drive (raw, file dựng, video, thumbnail, bản cũ), rồi tải ngược về so từng file. Chạy lại được, làm tiếp chỗ dở."""
    b = db(); ms, fi = todo(month); bad = []
    if not b["root"]: raise SystemExit("Chưa nối Google Drive, video chỉ cất trên máy")
    if not fi: print("Không còn gì phải đưa lên Drive"); return True
    base = mount(b); D = {}
    for m in ms:
        if not any(p.relative_to(LIB).parts[0] == m for p in fi): continue
        if m not in b["folders"]: bad.append(m); print(f"TẠO THƯ MỤC THÁNG: {m[5:]}/{m[:4]} | cha: {b['root']} | xong chạy: drive-month {m} <id>"); continue
        D[m] = wait(lambda: month_dir(base, b, m), 90)
        if not D[m]: bad.append(m); D.pop(m); print(f"Chưa thấy thư mục tháng {m} trong app Google Drive, chờ vài phút rồi chạy lại")
    fi = [p for p in fi if p.relative_to(LIB).parts[0] in D]; key = lambda p: str(p.relative_to(LIB)); orig = lambda k: "/originals/" in k
    def put(k, **v):
        with LOCK: b["files"][k] = v; save(DB, b)
    with ThreadPoolExecutor(4) as ex: H = dict(zip(fi, ex.map(md5, fi)))
    first = {v["md5"]: k for k, v in b["files"].items() if orig(k) and v.get("ok") and not v.get("same_as")}; dup = []; up = []
    for p in fi:
        k, h = key(p), H[p]
        if orig(k) and first.setdefault(h, k) != k: dup.append(p)   # raw trùng hệt: chỉ giữ một bản trên Drive
        else: up.append(p)
    def one(p):
        k, h = key(p), H[p]; n = p.stat().st_size; sg = sig(p); t = D[k[:7]] / k[8:]; old = b["files"].get(k)
        try:
            t.parent.mkdir(parents=True, exist_ok=True)
            if not (t.exists() and t.stat().st_size == n and same_back(t, h, n)):   # chưa có, hoặc có mà nội dung khác
                if t.exists() and not old: raise OSError("trên Drive đã có file khác trùng tên, không đè")
                room(n); shutil.copyfile(p, t); time.sleep(3)
                if not wait(lambda: gid(t) and jx("uploaded", t), 120 + n / 1e5): raise OSError("app chưa tải xong, chạy lại sau")
                if not any(same_back(t, h, n) for _ in range(2)): raise OSError("tải ngược về không khớp")
            put(k, id=gid(t), sig=sg, size=n, md5=h, ok=True, day=time.strftime("%Y-%m-%d")); print(f"Đã lên và khớp: {k} ({n / 1e6:.1f} MB)", flush=True)
        except (OSError, subprocess.SubprocessError) as e: bad.append(k); print(f"CHƯA XONG {k}: {e}", flush=True)
    up.sort(key=lambda p: -p.stat().st_size)
    with ThreadPoolExecutor(3) as ex: list(ex.map(one, up))
    for p in dup:
        k = key(p); s = b["files"].get(first[H[p]], {})
        if s.get("ok"): put(k, **{**s, "sig": sig(p), "same_as": first[H[p]]})
        else: bad.append(k)
    if dup: print(f"{len(dup)} file raw trùng hệt video khác, dùng chung một bản trên Drive")
    print("Xong hết" if not bad else f"Còn {len(bad)} mục chưa xong"); return not bad

def free(do=False):
    """Xoá file nặng trên máy (raw, video thành phẩm, bản cũ) của các video đã đủ và khớp trên Drive. Thiếu hay lệch một file thì giữ nguyên cả video đó. Giữ lại thumbnail, du_an.zip, noi-dung.txt, danh sách."""
    b = db()
    if not b["root"]: raise SystemExit("Chưa nối Google Drive, không xoá gì")
    base = mount(b); tot = 0; _, miss = todo(); seen = {}
    def there(k):
        w = b["files"][k].get("same_as", k)
        if w not in seen: d = month_dir(base, b, w[:7]); q = d / w[8:] if d else None; seen[w] = bool(q and q.exists() and gid(q) == b["files"][w]["id"] and q.stat().st_size == b["files"][w]["size"])
        return seen[w]
    for s in sorted(LIB.glob("20??-??/source/*")):
        if not s.is_dir(): continue
        n = s.name; M = s.parent.parent; al = real(s) + [p for k in (*UP, DRAFT) for p in real(M / k) if p.stem == n]; hv = [p for p in al if "originals" in p.relative_to(s.parent.parent).parts or p.suffix == ".mp4"]
        if not hv: continue
        if any(p in miss for p in al) or not all(there(str(p.relative_to(LIB))) for p in al): print(f"GIỮ LẠI {n}: chưa đủ hoặc chưa khớp trên Drive"); continue
        z = sum(p.stat().st_size for p in hv); tot += z; print(f"{'Đã xoá trên máy' if do else 'Sẽ xoá'}: {n} | {sum('originals' in p.parts for p in hv)} file raw, {sum(p.suffix == '.mp4' and 'originals' not in p.parts for p in hv)} video | {z / 1e9:.2f} GB")
        if do:
            [p.unlink() for p in hv]; [q.unlink() for q in (s / "originals").rglob(".DS_Store")]
            for q in sorted((s / "originals").rglob("*"), reverse=True) + [s / "originals"]:
                if q.is_dir() and not any(q.iterdir()): q.rmdir()
    print(f"Tổng {tot / 1e9:.1f} GB")

def done():
    """Chạy sau mỗi lần chốt: đưa hết lên Drive, so khớp, rồi xoá file nặng trên máy. Chỉ tự xoá khi người dùng đã duyệt lần đầu (drive-auto on)."""
    push(); auto = db().get("auto_free"); free(bool(auto))
    if not auto: print("Chưa xoá gì: chờ người dùng duyệt danh sách, rồi chạy drive-auto on")

if __name__ == "__main__":
    a = sys.argv[1:]; c = a[0] if a else ""; b = db(); LIB.mkdir(exist_ok=True)
    if c == "drive-set":
        m = re.search(r"folders/([\w-]{15,})", a[1])
        if not m or len(a) < 3: raise SystemExit("Cần link thư mục TikTok trên Drive và đường dẫn của nó trong My Drive")
        if b["root"] and b["root"] != m[1]: save(LIB / f".drive_{b['root'][:8]}.json", b); b = dict(folders={}, files={})
        b.update(root=m[1], path=a[2]); save(DB, b); print("Đã ghi:", mount(b))
    elif c == "draft": draft(a[1])
    elif c == "drive-push": push(a[a.index("--month") + 1] if "--month" in a else None)
    elif c == "drive-done": done()
    elif c == "drive-free": free()
    elif c == "drive-auto": b["auto_free"] = a[1] == "on"; save(DB, b); print("Tự xoá trên máy sau khi khớp:", "bật" if b["auto_free"] else "tắt")
    elif c == "drive-month":
        if not re.fullmatch(r"20\d\d-\d\d", a[1]): raise SystemExit("Tháng viết dạng 2027-01")
        b["folders"][a[1]] = a[2]; save(DB, b); print("ok")
    elif c == "drive-fetch": x = [q for q in a[2:] if q != "--video"]; fetch(a[1], x[0] if x else None, "--video" in a)
    elif c == "drive-status":
        print("Drive:", b["path"] if b["root"] else "chưa có link")
        for m in sorted(LIB.glob("20??-??")): n = len(todo(m.name)[1]); print(f"{m.name}: " + (f"còn {n} file chưa lên Drive" if n else "đã đủ trên Drive"))
    else: print(__doc__)
