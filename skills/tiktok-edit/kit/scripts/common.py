"""Đường dẫn, thương hiệu và tiện ích dùng chung."""
import json, os, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT, WORK, OUT = ROOT / "input_raw", ROOT / "workspace", ROOT / "output_final"
KIT, TPL = ROOT / "assets/brand_kit", ROOT / "assets/motion_templates"
W, H, FPS, SR = 1080, 1920, 30, 48000
SPF = SR // FPS  # số mẫu âm thanh trong 1 khung hình

import sys
IS_WIN, IS_MAC = os.name == "nt", sys.platform == "darwin"
FFDIR = next((d for d in (ROOT / ".tools/ffmpeg/bin", ROOT / ".tools/ffmpeg/Library/bin") if d.exists()), ROOT / ".tools/ffmpeg/bin")   # Mac: bản conda-forge; Windows: bản BtbN

def _bin(name):
    local = FFDIR / (name + (".exe" if IS_WIN else ""))
    return str(local) if local.exists() else (shutil.which(name) or name)

FFMPEG, FFPROBE = _bin("ffmpeg"), _bin("ffprobe")
if IS_WIN:   # Windows mặc định không đọc ghi chữ tiếng Việt bằng UTF-8: ép UTF-8 cho file, màn hình và các script con
    os.environ["PYTHONUTF8"] = "1"
    _rt, _wt = Path.read_text, Path.write_text
    Path.read_text = lambda s, encoding="utf-8", errors=None: _rt(s, encoding, errors)
    Path.write_text = lambda s, data, encoding="utf-8", errors=None, newline=None: _wt(s, data, encoding, errors, newline)
    for _st in (sys.stdout, sys.stderr):
        try: _st.reconfigure(encoding="utf-8", errors="replace")
        except Exception: pass
if FFDIR.exists(): os.environ["PATH"] = str(FFDIR) + os.pathsep + os.environ.get("PATH", "")   # thư viện khác gọi "ffmpeg" theo tên
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
BRAND = json.loads((KIT / "brand.json").read_text())
COL = BRAND["colors"]
_s = BRAND["safe_zone"]
SAFE = dict(x0=round(W * _s["left"]), y0=round(H * _s["top"]), x1=round(W * (1 - _s["right"])), y1=round(H * (1 - _s["bottom"])))
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".aif", ".aiff"}

def run(cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode:
        raise SystemExit(f"LỖI khi chạy {Path(str(cmd[0])).name}:\n{r.stderr[-1800:]}")
    return r.stdout

def probe(path):
    d = json.loads(run([FFPROBE, "-v", "error", "-show_streams", "-show_format", "-of", "json", path]))
    v = next((s for s in d["streams"] if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    out = dict(duration=float(d["format"].get("duration", 0)), has_video=bool(v), has_audio=bool(a))
    if v:
        w, h = v["width"], v["height"]
        rot = next((abs(int(float(x["rotation"]))) for x in v.get("side_data_list", []) if "rotation" in x), 0)
        if rot % 180 == 90: w, h = h, w
        n, m = (v.get("avg_frame_rate") or "30/1").split("/")
        out.update(width=w, height=h, fps=float(n) / float(m or 1) if float(m or 1) else 30.0, transfer=v.get("color_transfer", ""))
    return out

def read_audio(path, sr=SR, start=None, dur=None):
    import numpy as np
    cmd = [FFMPEG, "-v", "error"]
    if start is not None: cmd += ["-ss", f"{start:.6f}"]
    cmd += ["-i", str(path)]
    if dur is not None: cmd += ["-t", f"{dur:.6f}"]
    cmd += ["-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode: raise SystemExit(f"Không đọc được âm thanh {path}: {r.stderr.decode()[-500:]}")
    return np.frombuffer(r.stdout, np.float32).copy()

def sig(p):
    """Dấu nhận dạng file: đổi nội dung thì đổi theo, kể cả khi trùng tên."""
    s = Path(p).stat(); return f"{s.st_size}-{s.st_mtime_ns}"

def load(p): return json.loads(Path(p).read_text())
def save(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=1))
def rel(p):
    p = Path(p)
    return str(p.relative_to(ROOT)) if p.is_absolute() and p.is_relative_to(ROOT) else str(p)
def absp(p): return p if Path(p).is_absolute() else ROOT / p

def smooth(x):
    """Giống KIT.smooth: vào nhẹ rồi chậm dần rất lâu tới khi dừng, không bao giờ vượt đích."""
    if x <= 0: return 0.
    if x >= 1: return 1.
    a, b = 0., 1.
    for _ in range(30):
        u = (a + b) / 2
        if .75 * (1 - u) ** 2 * u + .24 * (1 - u) * u * u + u ** 3 < x: a = u
        else: b = u
    return 3 * u * u - 2 * u ** 3

def whisper_model(name="large-v3", threads=None):
    """Bộ nhận diện lời nói. Mac chip Apple: chạy bằng GPU (nhanh gấp nhiều lần, cùng model); máy khác hoặc GPU lỗi thì chạy CPU."""
    from faster_whisper import WhisperModel
    if IS_MAC:
        try: return WhisperModel(name, device="mps", compute_type="float16")
        except Exception: pass
    return WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=threads or max(4, (os.cpu_count() or 8) - 2))
