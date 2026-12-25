"""Chép script, template, bộ thương hiệu vào Skill và cập nhật danh mục template trong SKILL.md.
Chạy sau mỗi lần sửa script hoặc thêm template, để Skill dựng lại được hệ thống ở bất kỳ thư mục nào."""
import shutil
from common import *
S = Path(os.environ.get("TIKTOK_SKILL_DIR", Path.home() / ".claude/skills/tiktok-edit")); K = S / "kit"; n = 0; S2 = S.parent / "tiktok-thumbnail"   # thumbnail là Skill riêng
for d in ("scripts", "assets/brand_kit", "assets/motion_templates", "assets/thumbnail_templates", "assets/models", "assets/luts", "assets/backgrounds", "assets/sfx_action"):
    for f in (ROOT / d).rglob("*"):
        if f.is_file() and "__pycache__" not in f.parts and f.name != ".DS_Store" and "_ref" not in f.name:
            t = (S2 / "kit" if "thumbnail" in str(f.relative_to(ROOT)) else K) / f.relative_to(ROOT)
            if not t.exists() or t.read_bytes() != f.read_bytes(): t.parent.mkdir(parents=True, exist_ok=True); shutil.copy(f, t); n += 1
for s in (S, S2): s.mkdir(parents=True, exist_ok=True); (s / "project_path.txt").write_text(str(ROOT) + "\n")
rows = ["| Template | Dùng khi | Phụ đề | Dữ liệu mẫu |", "|---|---|---|---|"]
for m in sorted(TPL.glob("*/meta.json")):
    d = load(m); rows.append(f"| `{d['name']}` | {d['use']} | {'ẩn' if d.get('captions') == 'hide' else 'giữ'} | `{json.dumps(d['vars'], ensure_ascii=False).replace('|', chr(92) + '|')}` |")
p = S / "SKILL.md"; t = p.read_text(); A, B = "<!-- TEMPLATES:START -->", "<!-- TEMPLATES:END -->"; a, b = t.index(A) + len(A), t.index(B)
p.write_text(t[:a] + "\n" + "\n".join(rows) + "\n" + t[b:]); print(f"Đã cập nhật Skill: {n} file đổi, {len(rows)-2} template trong danh mục")
