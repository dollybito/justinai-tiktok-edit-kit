"""Đưa tiếng chuyên nghiệp vào kho riêng trên máy: assets/sfx_pro (Justin 31/12/2026). Giấy phép Sonniss cho dùng trong video,
KHÔNG cho phát lại file tiếng, nên kho này không bao giờ chép vào Skill, bộ công cụ, GitHub.
  python scripts/sfx_import.py zips <thư mục chứa các file zip Sonniss>     # theo danh sách chọn sẵn assets/sfx_pro/picks.json
  python scripts/sfx_import.py add <file tiếng> <loại> [từ giây] [tới giây]  # thêm lẻ một tiếng vào một loại
  python scripts/sfx_import.py list"""
import re, sys, tempfile, zipfile
import numpy as np, soundfile as sf
from common import *
import sfx
D = ROOT / "assets/sfx_pro"; M = D / "manifest.json"

def put(src, kind, a=0, b=None, spec=None):
    """Cắt đúng đoạn, bỏ lặng đầu, về 48 kHz một kênh, đỉnh -1 dB."""
    x = read_audio(src, start=a or None, dur=(b - a) if b else None); k = max(0, sfx.onset(x, .02 * np.abs(x).max()) - 96); x = x[k:]
    if len(x) < 480 or not np.abs(x).max(): raise SystemExit(f"{Path(src).name}: không có tiếng ở đoạn này")
    n = min(len(x) // 3, 2400); x[-n:] *= np.linspace(1, 0, n) ** 2; x = x / np.abs(x).max() * .891
    m = load(M) if M.exists() else {}; e = m.setdefault(kind, dict(files=[])); e.update(spec or {}); name = f"{kind}/{re.sub(r'[^a-z0-9]+', '-', Path(src).stem.lower())[:48].strip('-')}.flac"
    (D / kind).mkdir(parents=True, exist_ok=True); sf.write(D / name, x, SR, subtype="PCM_16")
    e["files"] = [q for q in e["files"] if q["file"] != name] + [dict(file=name, dur=round(len(x) / SR, 2), source=Path(src).name)]; save(M, m)

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["zips"]:
        P = load(D / "picks.json"); Z = [zipfile.ZipFile(f) for f in sorted(Path(a[1]).glob("Sonniss.com-GDC*.zip"))]; L = {Path(i.filename).name: (z, i) for z in Z for i in z.infolist() if not i.is_dir()}; n = 0
        with tempfile.TemporaryDirectory() as t:
            for kind, q in P.items():
                for f, *cut in q["files"]:
                    hit = [k for k in L if k.startswith(f)]
                    if len(hit) != 1: print(f"BỎ QUA {f}: thấy {len(hit)} file"); continue
                    z, i = L[hit[0]]; w = Path(t) / hit[0]; w.write_bytes(z.read(i)); put(w, kind, *cut, spec={k: v for k, v in q.items() if k != "files"}); w.unlink(); n += 1
        print(f"Đã thêm {n} tiếng, {len(P)} loại")
    elif a[:1] == ["add"]: put(absp(a[1]), a[2], *map(float, a[3:5])); print("Đã thêm vào", a[2])
    else:
        for k, v in (load(M) if M.exists() else {}).items(): print(f"{k:14} {v.get('vn', '')}: " + ", ".join(f"{Path(q['file']).stem} ({q['dur']}s)" for q in v["files"]))
