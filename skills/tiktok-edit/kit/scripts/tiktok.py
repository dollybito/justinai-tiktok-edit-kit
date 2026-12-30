"""Các lệnh gộp, in ra ít nhất có thể để tiết kiệm token.

  python scripts/tiktok.py start [--en]          # gỡ băng, đồng bộ, xem source, viết plan nháp
  python scripts/tiktok.py set '<json>'          # sửa plan, không cần mở plan.json
  python scripts/tiktok.py close "Tên video"   # người dùng đã chốt: cất vào output_final/<tháng>/, video và thumbnail riêng, dọn chỗ
  python scripts/tiktok.py find "từ khoá"      # tìm video đã lưu theo nội dung, ngày
  python scripts/tiktok.py reopen <thư mục>    # mở lại video đã lưu để sửa
  python scripts/tiktok.py board               # bảng hình mỗi cảnh một khung, gửi người dùng duyệt trước khi dựng
  python scripts/tiktok.py build [--listen] [--at 8 12]   # dựng bản thử (ghi đè), tự kiểm tra, ra ảnh xem lại
  python scripts/tiktok.py back 2              # quay lại kịch bản của bản đã giao số 2, rồi build
  python scripts/tiktok.py deliver             # bản thử đã ổn: đưa vào output_final, thay bản cũ
"""
import re, sys
from common import *

NOISE = re.compile(r"INFO:|WARNING|W0000|objc\[|ctranslate|HF Hub|TensorFlow|^\s*$")
def sh(name, *a, ok=(0,)):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / name), *map(str, a)], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT)
    if r.returncode not in ok or (name == "qc.py" and "mục đạt" not in r.stdout):   # qc thoát 1 khi có mục LỖI, nhưng hỏng giữa chừng cũng là 1
        raise SystemExit(f"LỖI ở {name}:\n" + "\n".join([l for l in (r.stdout + "\n" + r.stderr).splitlines() if not NOISE.search(l)][-8:]))
    return [l for l in r.stdout.splitlines() if not NOISE.search(l)]

def words(): return [w for g in load(WORK / "transcript.json")["segments"] for w in g["words"]]

def show(p):
    W_, t = words(), 0
    for k, g in enumerate(p["segments"], 1):
        tx = " ".join(w["w"] + ("(?)" if w["p"] < .5 else "") for w in W_ if g["start"] <= (w["s"] + w["e"]) / 2 < g["end"] and not w.get("cut")); d = g["end"] - g["start"]
        ex = g["view"] + (f" x{g['zoom']}" if g.get("zoom", 1) != 1 else "") + (f" {Path(g['broll']).name}" if g.get("broll") else "")
        print(f"{k}. {t:.1f}s +{d:.1f} [{ex}] {tx}" + ("  <dài>" if d > 3.3 else "")); t += d
    print(f"Tổng {t:.1f}s")

def write(p):
    """Mỗi đoạn một dòng cho gọn."""
    j = lambda x: json.dumps(x, ensure_ascii=False); L = []
    for k, v in p.items():
        if k in ("segments", "overlays", "sfx") and v: L.append(f' "{k}": [\n  ' + ",\n  ".join(map(j, v)) + "\n ]")
        else: L.append(f' "{k}": {j(v)}')
    (WORK / "plan.json").write_text("{\n" + ",\n".join(L) + "\n}\n")

def start(a):
    had = (WORK / "plan.json").exists(); out = sh("transcribe.py", *(["--engine", "parakeet"] if "--en" in a else []), *(["--no-denoise"] if "--raw-audio" in a else []))
    for l in out:
        if re.search(r"^  .*(: (face|screen|audio) |Khớp|minh hoạ|CẢNH BÁO|Lọc tạp âm)|đã cất", l): print(l.strip())
    sh("auto_plan.py", "--force") if not (WORK / "plan.json").exists() else print("Giữ plan đang có (video chưa đổi)")
    W_ = words(); cut = [f"{w['w']} ({w['s']:.1f}s)" for w in W_ if w.get("cut")]
    if cut: print("Đã bỏ tiếng đệm, câu lặp:", ", ".join(cut))
    g = [f"{x['start']:.1f}-{x['end']:.1f}" for x in load(WORK / "transcript.json")["gaps"] if x["kind"] != "lặng"]
    if g: print("Ngắt có tiếng, có thể sót từ (giây gốc):", ", ".join(g))
    r = [l for l in sh("best_take.py") if l.strip()]
    if r: print("Câu nói nhiều lần (đang giữ hết, bỏ lần kém bằng drop):"); print("\n".join(r))
    p = load(WORK / "plan.json"); write(p); show(p); print("Từ khoá:", ", ".join(p["keywords"]) or "chưa có")
    if __import__("source").items(): print("Source:"); print("\n".join(sh("source.py")[:-1])); print("Nhìn: workspace/source_sheet.jpg")

def edit(a):
    """seg: sửa theo số đoạn. split: cắt đoạn tại cụm từ. drop: bỏ đoạn. ov: sửa thẻ theo số. Khoá khác: thay cả mục (caption_fix, sfx_swaps thì gộp thêm)."""
    from build import Plan
    q = json.loads(a[0] if a and a[0] != "-" else sys.stdin.read()); p = load(WORK / "plan.json"); S = p["segments"]
    for k, v in q.pop("seg", {}).items():
        if not 1 <= int(k) <= len(S): raise SystemExit(f"Không có đoạn {k}")
        S[int(k) - 1].update(v); [S[int(k) - 1].pop(x) for x, y in v.items() if y is None]
    for k, v in q.pop("ov", {}).items():
        o = p["overlays"][int(k) - 1]; va = v.pop("vars", None); o.update(v)
        if va: o.setdefault("vars", {}).update(va)
        if any(x in v for x in ("at", "at_word", "at_src", "at_seg")): [o.pop(x) for x in ("at", "at_word", "at_src", "at_seg") if x in o and x not in v]
    dr = set(q.pop("drop", [])); sp = q.pop("split", []); p["segments"] = S = [g for i, g in enumerate(S, 1) if i not in dr]
    for k, v in q.items():
        if k in ("caption_fix", "sfx_swaps"): p.setdefault(k, {}).update(v)
        elif k in ("overlays", "keywords", "caption_breaks", "sfx", "logo", "segments", "speed", "isolate", "studio"): p[k] = v
        else: raise SystemExit(f"Không hiểu mục '{k}'")
    for x in sp:
        P = Plan(p); i = P.ref(x); w = P.words[i]; t = round((P.words[i - 1]["e"] + w["s"]) / 2, 3) if i and w["s"] - P.words[i - 1]["e"] < .4 else round(w["s"] - .05, 3)
        for n, g in enumerate(p["segments"]):
            if g["start"] + .3 < t < g["end"] - .3: p["segments"][n:n + 1] = [dict(g, end=t), dict({k: v for k, v in g.items() if k != "move"}, start=t)]; break
        else: print(f"Không cắt được tại '{x}': quá sát mép đoạn hoặc đã bị bỏ")
    P = Plan(p)   # kiểm tra mọi cụm từ đều tìm được trước khi ghi
    for o in p["overlays"] + p.get("sfx", []): P.when(o); P.when(o, "to"); [P.ref(i) for i in o.get("times_word", [])]
    write(p); show(p)
    import build as B
    ov = [dict(zip(("at", "dur", "hide"), B.timing(P, o))) for o in p["overlays"]]
    B.caption_file(P, ov); cap = [(l.split(",")[1][5:], re.sub(r"\{[^}]*\}", "", l.split(",", 9)[9]), "\\fs" in l.replace("\\fscx", "").replace("\\fscy", "")) for l in (WORK / "captions.ass").read_text().splitlines() if l.startswith("Dialogue")]
    print("Phụ đề (soát chỗ ngắt trước khi dựng): " + " / ".join(t.replace("\\N", " ⏎ ") + (" <nhỏ chữ>" if sm else "") for _, t, sm in cap))
    for k, o in enumerate(p["overlays"], 1): print(f"Thẻ {k}: {o['template']} lúc {P.when(o):.1f}s")

def board(a):
    """Bảng hình để người dùng duyệt. Chưa dựng video."""
    for l in sh("storyboard.py"):
        if any(x in l for x in ("NGOÀI VÙNG", "TAY CHÂN", "THIẾU", "MÁY QUAY", "Bảng hình")): print(l)
    for k, r, n, v in __import__("archive").reused(): print(f"LẶP HÌNH  cảnh {k} giống {r}% cảnh {n} của video {v}: nghĩ hình mới")

TRY = WORK / "ban_thu.mp4"; DONE = WORK / "delivered"   # bản thử luôn ghi đè; delivered chỉ giữ kịch bản (vài KB) của các bản đã đưa người dùng
def last(): return max([int(p.stem[1:]) for p in DONE.glob("v*.json")], default=0)

def build_(a):
    at = []
    if "--at" in a:
        for x in a[a.index("--at") + 1:]:
            if x.startswith("--"): break
            at.append(x)
    for p in (TRY, WORK / "qc.json"): p.unlink(missing_ok=True)   # dựng hoặc kiểm tra hỏng giữa chừng thì không giao nhầm bản cũ
    for l in sh("build.py", "--out", TRY):
        if "CẢNH BÁO" in l: print(l.strip())
    for l in sh("qc.py", *(["--listen"] if "--listen" in a else []), *(["--at", *at] if at else []), ok=(0, 1)):
        if l.startswith("LỖI") or "mục đạt" in l or "nên thêm" in l or ("Lời nói" in l and "Khác" in l): print(l.strip())
    for k, r, n, v in __import__("archive").reused(): print(f"LẶP HÌNH  cảnh {k} giống {r}% cảnh {n} của video {v}: nghĩ hình mới")
    print("Bản thử, chưa giao. Nhìn ảnh, ổn thì chạy: deliver")

def deliver(a):
    """Chỉ giao bản đã đạt mọi mục kiểm tra và đúng với kịch bản hiện tại. Ngoài các thư mục tháng, output_final chỉ có một video đang làm và thumbnail của nó."""
    if not TRY.exists() or not (WORK / "qc.json").exists() or (WORK / "plan.json").stat().st_mtime > TRY.stat().st_mtime: raise SystemExit("Kịch bản đã đổi hoặc chưa dựng, chạy build trước")
    if bad := [r["name"] for r in load(WORK / "qc.json") if not r["ok"]]: raise SystemExit("Chưa giao được, còn lỗi: " + ", ".join(bad))
    n = last() + 1; f = OUT / f"tiktok_v{n}.mp4"; OUT.mkdir(exist_ok=True); DONE.mkdir(exist_ok=True)
    shutil.move(TRY, f); [p.unlink() for p in OUT.glob("tiktok_*.mp4") if p != f]; th = sorted(OUT.glob("tiktok_*_thumbnail.jpg")); [p.rename(OUT / f"{f.stem}_thumbnail.jpg") for p in th[-1:]]
    shutil.copy(WORK / "plan.json", DONE / f"v{n}.json"); b = load(WORK / "build.json"); b["file"] = rel(f); save(WORK / "build.json", b)
    h = WORK / "sfx_report.html"; h.write_text(h.read_text().replace('"ban_thu.mp4"', f'"../output_final/{f.name}"')); print("Đã giao:", rel(f), "(giữ thumbnail đang có)" if th else "| Chưa có thumbnail: làm tiếp bằng Skill tiktok-thumbnail")

def back(a):
    """Quay lại kịch bản của một bản đã giao: back 2"""
    p = DONE / f"v{a[0]}.json"
    if not p.exists(): raise SystemExit("Không có bản này")
    shutil.copy(p, WORK / "plan.json"); (WORK / "plan.json").touch(); show(load(p)); print("Đã quay lại, chạy build")

def close(a):
    import archive
    if not a or not archive.slug(a[0]): raise SystemExit('Cần tên video: close "Công thức prompt 5 phần"')
    if not (WORK / "plan.json").exists(): raise SystemExit("Không có video nào đang làm")
    f = OUT / f"tiktok_v{last()}.mp4"
    if not f.exists() or (WORK / "plan.json").read_bytes() != (DONE / f"v{last()}.json").read_bytes(): raise SystemExit("Bản người dùng đã xem khác kịch bản hiện tại. Chạy build, xem lại, deliver rồi mới chốt")
    archive.close(a[0], f)
def find(a): __import__("archive").find(" ".join(a))
def reopen(a): __import__("archive").reopen(a[0])

if __name__ == "__main__":
    c = {"start": start, "set": edit, "board": board, "build": build_, "deliver": deliver, "back": back, "close": close, "find": find, "reopen": reopen}.get(sys.argv[1] if len(sys.argv) > 1 else "")
    c(sys.argv[2:]) if c else print(__doc__)
