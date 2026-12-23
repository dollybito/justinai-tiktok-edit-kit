"""Cất video đã chốt vào output_final theo tháng, và theo dõi phần đã đưa lên Google Drive (cùng cách chia tháng).

output_final/2026-12/
   videos/2026-12-21_chuc-trung-thu.mp4         thumbnails/2026-12-21_chuc-trung-thu.jpg      hai thư mục này lên Drive
   source/2026-12-21_chuc-trung-thu/            chỉ ở trên máy: originals/ (file trong input_raw), du_an.zip (kịch bản dựng), noi-dung.txt

  python scripts/archive.py drive-push [--month 2026-12]   # chép video và thumbnail lên Drive qua app Google Drive, mặc định các tháng đã qua
  python scripts/archive.py drive-month 2027-01 <id>       # ghi nhận thư mục tháng vừa tạo trên Drive
  python scripts/archive.py drive-status
  python scripts/archive.py drive-set <link thư mục TikTok trên Drive> "<đường dẫn trong My Drive>"
"""
import csv, re, subprocess, sys, time, unicodedata, zipfile
from common import *
LIB = OUT; DB = LIB / ".drive.json"; COLS = ["Ngày", "Tên video", "Nội dung", "Từ khoá", "Giây", "Video", "Thumbnail"]; UP = ("videos", "thumbnails")   # chỉ hai thư mục này lên Drive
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
    if not s: raise SystemExit("Cần tên video, ví dụ: close \"Chúc Trung thu công ty\"")
    text, kw, dur = spoken(); day = time.strftime("%Y-%m-%d"); name = f"{day}_{s}"; n = 2
    M = LIB / day[:7]
    while (M / "source" / name).exists() or (M / "videos" / f"{name}.mp4").exists(): name = f"{day}_{s}-{n}"; n += 1
    d = M / "source" / name; (d / "originals").mkdir(parents=True); [(M / k).mkdir(exist_ok=True) for k in UP]
    v = M / "videos" / f"{name}.mp4"; t = M / "thumbnails" / f"{name}.jpg"; shutil.move(f, v); th = f.with_name(f.stem + "_thumbnail.jpg")
    if th.exists(): shutil.move(th, t)
    for p in real(INPUT): q = d / "originals" / p.relative_to(INPUT); q.parent.mkdir(parents=True, exist_ok=True); shutil.move(p, q)
    ps = [p for p in [WORK / k for k in KEEP] + sorted(WORK.glob("track_*.json")) + (real(WORK / "broll") if (WORK / "broll").exists() else []) if p.exists()]
    with zipfile.ZipFile(d / "du_an.zip", "w", zipfile.ZIP_DEFLATED) as z: [z.write(p, p.relative_to(WORK)) for p in ps]
    with zipfile.ZipFile(d / "du_an.zip") as z:
        if z.testzip() or len(z.namelist()) != len(ps): raise SystemExit("File nén kịch bản bị hỏng, chưa dọn workspace")
    [p.unlink() for p in ps]
    for k in REGEN: p = WORK / k; shutil.rmtree(p) if p.is_dir() else p.unlink(missing_ok=True)   # file tạm, dựng lại được
    (d / "noi-dung.txt").write_text(f"{title}\nNgày: {day[8:]}/{day[5:7]}/{day[:4]}\nThời lượng: {dur} giây\nTừ khoá: {', '.join(kw)}\n\nLời nói:\n{text}\n")
    row = dict(zip(COLS, [day, title, text, ", ".join(kw), dur, str(v.relative_to(LIB)), str(t.relative_to(LIB)) if t.exists() else ""]))
    listing(LIB / "DANH_SACH.csv", row); print(f"Đã lưu: {rel(v)}" + (f" và {rel(t)}" if t.exists() else " (chưa có thumbnail)"))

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
    shutil.copytree(d / "originals", INPUT, dirs_exist_ok=True); zipfile.ZipFile(d / "du_an.zip").extractall(WORK); print("Đã mở lại, sửa bằng set rồi build như thường")

# ---- Google Drive: chép vào thư mục của app Google Drive trên máy, app tự đẩy lên. Chỉ ghi sổ khi file đã có mã trên Drive
def db(): return load(DB) if DB.exists() else dict(root=None, path=None, folders={}, files={})
def todo(month=None):
    b, now = db(), time.strftime("%Y-%m"); ms = [month] if month else sorted(m.name for m in LIB.glob("20??-??") if m.name < now)
    return ms, [p for m in ms for k in UP for p in real(LIB / m / k) if b["files"].get(str(p.relative_to(LIB)), {}).get("sig") != sig(p)]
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

def push(month):
    b = db(); ms, fi = todo(month)
    if not fi: return print("Không còn gì phải đưa lên Drive")
    base = mount(b); bad = []
    for m in ms:
        ps = [p for p in fi if p.relative_to(LIB).parts[0] == m]
        if not ps: continue
        if m not in b["folders"]: bad.append(m); print(f"TẠO THƯ MỤC THÁNG: {m[5:]}/{m[:4]} | cha: {b['root']} | xong chạy: drive-month {m} <id>"); continue
        d = wait(lambda: next((x for x in base.iterdir() if x.is_dir() and gid(x) == b["folders"][m]), None), 90)
        if not d: bad.append(m); print(f"Chưa thấy thư mục tháng {m} trong app Google Drive, chờ vài phút rồi chạy lại"); continue
        sent = []
        for p in ps:
            k = str(p.relative_to(LIB)); t = d / p.parent.name / p.name; t.parent.mkdir(exist_ok=True)
            if t.exists() and k not in b["files"] and t.stat().st_size != p.stat().st_size: bad.append(k); print(f"BỎ QUA {k}: trên Drive đã có file khác trùng tên"); continue
            if not t.exists() or k in b["files"]: shutil.copyfile(p, t)
            sent.append((k, p, t))
        for k, p, t in sent:
            v = wait(lambda: gid(t), 60 + p.stat().st_size / 2e5)   # chịu được mạng chậm 200 KB mỗi giây
            if v and t.stat().st_size == p.stat().st_size: b["files"][k] = dict(id=v, sig=sig(p), day=time.strftime("%Y-%m-%d")); save(DB, b); print(f"Đã lên: {k} ({p.stat().st_size} byte, mã {v})")
            else: bad.append(k); print(f"CHƯA XONG: {k}, app đang tải, chạy lại sau")
    print("Xong hết" if not bad else f"Còn {len(bad)} mục chưa xong")

if __name__ == "__main__":
    a = sys.argv[1:]; c = a[0] if a else ""; b = db(); LIB.mkdir(exist_ok=True)
    if c == "drive-set":
        m = re.search(r"folders/([\w-]{15,})", a[1])
        if not m or len(a) < 3: raise SystemExit("Cần link thư mục TikTok trên Drive và đường dẫn của nó trong My Drive")
        if b["root"] and b["root"] != m[1]: save(LIB / f".drive_{b['root'][:8]}.json", b); b = dict(folders={}, files={})
        b.update(root=m[1], path=a[2]); save(DB, b); print("Đã ghi:", mount(b))
    elif c == "drive-push": push(a[a.index("--month") + 1] if "--month" in a else None)
    elif c == "drive-month":
        if not re.fullmatch(r"20\d\d-\d\d", a[1]): raise SystemExit("Tháng viết dạng 2027-01")
        b["folders"][a[1]] = a[2]; save(DB, b); print("ok")
    elif c == "drive-status":
        print("Drive:", b["path"] if b["root"] else "chưa có link")
        for m in sorted(LIB.glob("20??-??")): n = len(todo(m.name)[1]); print(f"{m.name}: " + (f"còn {n} file chưa lên Drive" if n else "đã đủ trên Drive"))
    else: print(__doc__)
