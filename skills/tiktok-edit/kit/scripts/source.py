"""Xem source người dùng tự chuẩn bị: hình và clip minh hoạ trong input_raw/source/ (hình để thẳng trong input_raw/ cũng nhận).

  python scripts/source.py     # ra workspace/source.json và workspace/source_sheet.jpg để nhìn rồi chọn chỗ dùng
Dùng trong plan.json:  {"view":"broll","broll":"<file>","broll_start":0,"fit":"cover|wide","focus":[0.5,0.5]}
"""
import cv2, numpy as np
from common import *

IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".avif", ".tif", ".tiff", ".bmp", ".gif"}

def image(p):
    """Đọc ảnh thành BGR, ảnh iPhone (HEIC) thì đổi qua công cụ có sẵn của macOS. Nền trong suốt thành nền thương hiệu."""
    p = Path(p); im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED) if p.suffix.lower() == ".png" else cv2.imread(str(p))
    if im is None:
        o = WORK / "source" / f"{p.stem}-{sig(p)}.png"; o.parent.mkdir(parents=True, exist_ok=True)
        if not o.exists():
            try:   # ảnh iPhone (HEIC) trên mọi máy
                import pillow_heif; from PIL import Image; pillow_heif.register_heif_opener(); Image.open(p).convert("RGB").save(o)
            except Exception:
                if shutil.which("sips"): subprocess.run(["sips", "-s", "format", "png", str(p), "--out", str(o)], capture_output=True)
        im = cv2.imread(str(o)) if o.exists() else None
        if im is None: raise SystemExit(f"Không mở được hình {p.name}. Nhờ người dùng lưu lại thành JPG hoặc PNG")
    if im.dtype == np.uint16: im = (im / 257).astype(np.uint8)
    if im.ndim == 2: im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    if im.shape[2] == 4:
        a = im[..., 3:].astype(np.float32) / 255; bg = np.array([int(COL["bg"][i:i + 2], 16) for i in (5, 3, 1)], np.float32)
        im = (im[..., :3] * a + bg * (1 - a)).astype(np.uint8)
    return im

def is_image(p): return Path(p).suffix.lower() in IMG_EXT

def items():
    """Danh sách source, kèm clip mà bước đồng bộ xác định là minh hoạ."""
    f = [p for p in INPUT.rglob("*") if not any(x.startswith(".") for x in p.relative_to(INPUT).parts) and p.parent != INPUT / "thumbnail" and
         (is_image(p) or (p.suffix.lower() in VIDEO_EXT and p.parent != INPUT))]
    if (WORK / "ingest.json").exists(): f += [absp(x) for x in load(WORK / "ingest.json").get("extra", []) if absp(x).exists()]
    out = []
    for p in sorted(set(f)):
        if is_image(p): h, w = image(p).shape[:2]; d = None
        else: i = probe(p); w, h, d = i.get("width", 0), i.get("height", 0), round(i["duration"], 2)
        if w: out.append(dict(file=rel(p), kind="hình" if d is None else "clip", width=w, height=h, dur=d, shape="dọc" if h > w * 1.2 else "ngang" if w > h * 1.1 else "vuông"))
    return out

if __name__ == "__main__":
    L = items()
    if not L: raise SystemExit("Không có source riêng. Nếu có thì thả vào input_raw/source/")
    save(WORK / "source.json", L); rows = []
    for k, o in enumerate(L, 1):
        fr = [image(absp(o["file"]))] if o["kind"] == "hình" else []
        if o["kind"] == "clip":
            for t in (.1, .5, .9):
                r = subprocess.run([FFMPEG, "-v", "fatal", "-ss", f"{o['dur'] * t:.2f}", "-i", str(absp(o["file"])), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout
                if r: fr.append(cv2.imdecode(np.frombuffer(r, np.uint8), 1))
        c = np.full((300, 1200, 3), 24, np.uint8); x = 60
        for f in fr:
            s = min(360 / f.shape[1], 280 / f.shape[0]); f = cv2.resize(f, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); c[10:10 + f.shape[0], x:x + f.shape[1]] = f; x += f.shape[1] + 12
        cv2.putText(c, str(k), (10, 45), 0, 1.1, (27, 250, 197), 2, cv2.LINE_AA); rows.append(c)
        print(f"  {k}. {o['file']}: {o['kind']} {o['shape']} {o['width']}x{o['height']}" + (f", {o['dur']:.1f}s" if o["dur"] else ""))
    for a in range(0, len(rows), 6): cv2.imwrite(str(WORK / f"source_sheet{'' if not a else a // 6 + 1}.jpg"), np.vstack(rows[a:a + 6]))
    print("Nhìn workspace/source_sheet.jpg rồi đặt từng source vào đúng câu nói liên quan")
