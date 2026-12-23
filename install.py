"""Cài bộ công cụ edit video TikTok của JustinAI lên máy Mac hoặc Windows.

Dùng (Claude tự chạy, xem INSTALL.md):
    python install.py                                  # cài vào thư mục mặc định ~/Claude Code/Video Editor
    python install.py "D:/Video Editor"                # cài vào thư mục khác
    python install.py --check                          # chỉ kiểm tra máy đã cài đủ chưa

Chỉ dùng thư viện có sẵn của Python. Chạy lại bao nhiêu lần cũng được: phần đã có thì giữ nguyên,
riêng Skill thì thay bằng bản mới trong kho (bản cũ cất vào ~/.claude/skills/_backup/)."""
import json, os, platform, shutil, subprocess, sys, tarfile, time, urllib.request, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent
HOME = Path.home()
SKILLS = Path(os.environ.get("CLAUDE_SKILLS_DIR", HOME / ".claude" / "skills"))   # đổi chỗ chỉ để thử cài
IS_WIN, IS_MAC = os.name == "nt", sys.platform == "darwin"
MY_SKILLS = ["tiktok-edit", "tiktok-thumbnail", "hairline-create", "hairline-adopt"]
SFX_ZIP = "https://codeload.github.com/Barty-Bart/motion-graphics/zip/refs/heads/main"   # Skill sound-effects (âm thanh CC0)
FFMPEG_WIN = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"

def say(*a): print(*a, flush=True)
def run(cmd, **kw):
    say("   $", " ".join(map(str, cmd)))
    return subprocess.run([str(c) for c in cmd], check=True, **kw)
def fetch(url, dst):
    dst.parent.mkdir(parents=True, exist_ok=True); say("   tải", url)
    req = urllib.request.Request(url, headers={"User-Agent": "tiktok-kit-installer"})
    with urllib.request.urlopen(req, timeout=600) as r, open(dst, "wb") as f: shutil.copyfileobj(r, f)
    return dst
def py(proj): return proj / ".venv" / ("Scripts/python.exe" if IS_WIN else "bin/python")

def step_skills(proj):
    say("1/8 Cài Skill vào", SKILLS)
    SKILLS.mkdir(parents=True, exist_ok=True); stamp = time.strftime("%Y%m%d-%H%M%S")
    for name in MY_SKILLS:
        src, dst = REPO / "skills" / name, SKILLS / name
        if not src.exists(): continue
        if dst.exists():
            bak = SKILLS / "_backup" / f"{name}-{stamp}"; bak.parent.mkdir(exist_ok=True); shutil.move(str(dst), str(bak))
        shutil.copytree(src, dst)
    for name in ("tiktok-edit", "tiktok-thumbnail"): (SKILLS / name / "project_path.txt").write_text(str(proj) + "\n", encoding="utf-8")

def merge_motifs(new, old):
    """Thêm vào sổ của máy các video mới có trong kho, không xoá dòng nào máy đã ghi."""
    have = old.read_text(encoding="utf-8"); add = [b for b in new.read_text(encoding="utf-8").split("\n## ")[1:] if f"## {b.splitlines()[0]}" not in have.splitlines()]
    if add: old.write_text(have.rstrip() + "\n" + "".join(f"\n## {b.strip()}\n" for b in add), encoding="utf-8")

def step_project(proj):
    say("2/8 Dựng thư mục dự án", proj)
    for d in ("input_raw/source", "input_raw/thumbnail", "workspace", "output_final", "assets/motion_refs", "assets/thumbnail_refs", ".tools/bin"):
        (proj / d).mkdir(parents=True, exist_ok=True)
    for kit in (REPO / "skills/tiktok-edit/kit", REPO / "skills/tiktok-thumbnail/kit"):
        for f in kit.rglob("*"):
            if f.is_file():
                t = proj / f.relative_to(kit)
                if f.name == "used_motifs.md" and t.exists(): merge_motifs(f, t); continue   # sổ hình đã dùng: giữ phần máy này tự ghi
                t.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, t)   # script, mẫu, font luôn lấy bản mới nhất trong kho
    for f in ("CLAUDE.md",):
        if not (proj / f).exists(): shutil.copy2(REPO / "project_template" / f, proj / f)

def step_python(proj):
    say("3/8 Python 3.12 và thư viện (lần đầu mất vài phút)")
    exe = "uv.exe" if IS_WIN else "uv"
    uv = os.environ.get("UV") or shutil.which("uv") or next((str(p) for p in (HOME / ".local/bin" / exe, HOME / ".cargo/bin" / exe) if p.exists()), None)
    if not uv:
        boot = proj / ".tools/bootstrap"
        if not (boot / ("Scripts/uv.exe" if IS_WIN else "bin/uv")).exists():
            run([sys.executable, "-m", "venv", boot]); run([boot / ("Scripts/python.exe" if IS_WIN else "bin/python"), "-m", "pip", "-q", "install", "uv"])
        uv = boot / ("Scripts/uv.exe" if IS_WIN else "bin/uv")
    if not py(proj).exists(): run([uv, "venv", "--python", "3.12", proj / ".venv"])
    run([uv, "pip", "install", "-q", "--python", py(proj), "-r", proj / "scripts/requirements.txt"])
    run([py(proj), "-m", "playwright", "install", "chromium"], stdout=subprocess.DEVNULL)

def step_ffmpeg(proj):
    say("4/8 FFmpeg (dựng video, phụ đề)")
    t = proj / ".tools"
    if IS_WIN:
        exe = t / "ffmpeg/bin/ffmpeg.exe"
        if exe.exists(): return
        z = fetch(FFMPEG_WIN, t / "ffmpeg.zip")
        with zipfile.ZipFile(z) as zf:
            for m in zf.namelist():
                if m.endswith(("bin/ffmpeg.exe", "bin/ffprobe.exe")):
                    exe.parent.mkdir(parents=True, exist_ok=True); (exe.parent / Path(m).name).write_bytes(zf.read(m))
        z.unlink()
    else:
        if (t / "ffmpeg/bin/ffmpeg").exists(): return
        arch = {"Darwin": "osx-arm64" if platform.machine() == "arm64" else "osx-64"}.get(platform.system(), "linux-64")
        mm = t / "bin/micromamba"
        if not mm.exists():
            b = fetch(f"https://micro.mamba.pm/api/micromamba/{arch}/latest", t / "mm.tar.bz2")
            with tarfile.open(b) as tf: mm.parent.mkdir(parents=True, exist_ok=True); mm.write_bytes(tf.extractfile("bin/micromamba").read())
            mm.chmod(0o755); b.unlink()
        run([mm, "create", "-y", "-q", "-r", t / "mamba", "-p", t / "ffmpeg", "-c", "conda-forge", "ffmpeg"])

def step_native(proj):
    say("5/8 Bộ tách nền và bớt vang giọng")
    if not IS_MAC:
        say("   Windows: dùng bộ tách nền của Google (có sẵn trong kho), bỏ qua bước bớt vang giọng (chỉ có trên Mac)"); return
    if not shutil.which("swiftc"):
        say("   Chưa có Xcode Command Line Tools: dùng bộ tách nền của Google. Muốn nét hơn thì chạy `xcode-select --install` rồi cài lại"); return
    for n in ("personseg", "voiceiso"):
        o = proj / ".tools/bin" / n; src = proj / f"scripts/native/{n}.swift"
        if not o.exists() or src.stat().st_mtime > o.stat().st_mtime:   # bản cập nhật có mã mới thì dựng lại
            try: run(["swiftc", "-O", proj / f"scripts/native/{n}.swift", "-o", o], stderr=subprocess.DEVNULL)
            except subprocess.CalledProcessError: say(f"   Không dựng được {n}, dùng cách thay thế")

def step_extras(proj):
    say("6/8 Kho âm thanh (Skill sound-effects) và Hyperframes (tuỳ chọn)")
    if not (SKILLS / "sound-effects/sfx/manifest.json").exists():
        z = fetch(SFX_ZIP, proj / ".tools/sfx.zip")
        with zipfile.ZipFile(z) as zf:
            pre = next(n for n in zf.namelist() if n.endswith("skills/sound-effects/SKILL.md"))[:-len("SKILL.md")]
            for m in zf.namelist():
                if m.startswith(pre) and not m.endswith("/"):
                    o = SKILLS / "sound-effects" / m[len(pre):]; o.parent.mkdir(parents=True, exist_ok=True); o.write_bytes(zf.read(m))
        z.unlink()
    npm = shutil.which("npm")
    hf = proj / ".tools/hyperframes/node_modules/.bin" / ("hyperframes.cmd" if IS_WIN else "hyperframes")
    if npm and not hf.exists():
        try: run([npm, "install", "--silent", "--no-fund", "--no-audit", "--prefix", proj / ".tools/hyperframes", "hyperframes@0.10.56", "gsap@3"], env={**os.environ, "DO_NOT_TRACK": "1"})
        except subprocess.CalledProcessError: say("   Không cài được Hyperframes, dùng Playwright thay thế (không sao)")
    elif not npm: say("   Không có Node.js: hiệu ứng dựng bằng Playwright (không sao)")

def check(proj):
    say("8/8 Kiểm tra")
    bad = []
    if not py(proj).exists(): bad.append("chưa có Python của dự án (.venv)")
    ff = next((p for p in (proj / ".tools/ffmpeg/bin/ffmpeg.exe", proj / ".tools/ffmpeg/bin/ffmpeg") if p.exists()), None)
    if not ff: bad.append("chưa có FFmpeg")
    else:
        flt = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        if " ass " not in flt: bad.append("FFmpeg thiếu bộ vẽ phụ đề (ass)")
    for n in ("tiktok-edit", "tiktok-thumbnail", "sound-effects"):
        if not (SKILLS / n / "SKILL.md").exists(): bad.append(f"thiếu Skill {n}")
    if not bad:
        env = {**os.environ, "PYTHONUTF8": "1"}
        r = subprocess.run([py(proj), "scripts/render_template.py", "hook_title", "--demo"], cwd=proj, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        if r.returncode: bad.append("dựng thử hiệu ứng lỗi: " + (r.stderr or r.stdout)[-400:])
        r = subprocess.run([py(proj), "-c", "import sys; sys.path.insert(0,'scripts'); import compose, transcribe, thumbnail, cuts, storyboard, best_take; print('ok')"], cwd=proj, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        if "ok" not in r.stdout: bad.append("nạp script lỗi: " + r.stderr[-400:])
    say("\n".join(["CHƯA XONG:"] + ["  - " + b for b in bad]) if bad else
        f"XONG. Thư mục làm việc: {proj}\nMở thư mục này trong Claude Code, thả video quay mặt vào input_raw/ rồi nói: edit video TikTok")
    return not bad

def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    proj = Path(a[0]).expanduser().resolve() if a else HOME / "Claude Code" / "Video Editor"
    if "--check" in sys.argv: sys.exit(0 if check(proj) else 1)
    say(f"Cài bộ edit video TikTok vào {proj} ({'Windows' if IS_WIN else 'Mac' if IS_MAC else platform.system()})")
    step_skills(proj); step_project(proj); step_python(proj); step_ffmpeg(proj); step_native(proj); step_extras(proj)
    say("7/8 Ghi vị trí dự án vào Skill")
    subprocess.run([py(proj), "scripts/sync_skill.py"], cwd=proj, env={**os.environ, "PYTHONUTF8": "1", "TIKTOK_SKILL_DIR": str(SKILLS / "tiktok-edit")})
    sys.exit(0 if check(proj) else 1)

if __name__ == "__main__":
    if IS_WIN:
        for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8", errors="replace")
    main()
