"""Ghi một quy tắc rút ra từ góp ý vào SKILL.md để lần sau tự áp dụng.
  python scripts/learn_rule.py "Phụ đề" "Không để phụ đề che miệng, dời xuống y=1340"
  python scripts/learn_rule.py --list"""
import sys, time, re
from common import *
SKILL = Path(os.environ.get("TIKTOK_SKILL_DIR", Path.home() / ".claude/skills/tiktok-edit")) / "SKILL.md"
A, B = "<!-- RULES:START -->", "<!-- RULES:END -->"
t = SKILL.read_text(); a, b = t.index(A) + len(A), t.index(B); rules = [l for l in t[a:b].splitlines() if l.startswith("- ")]
if len(sys.argv) < 2 or sys.argv[1] == "--list": print("\n".join(rules) or "Chưa có quy tắc nào"); raise SystemExit
topic, text = sys.argv[1].strip(), " ".join(sys.argv[2].split())
if any(text.lower() in r.lower() for r in rules): print("Quy tắc này đã có"); raise SystemExit
new = f"- **{topic}** ({time.strftime('%d/%m/%Y')}): {text}"
body = t[a:b].rstrip().splitlines(); same = [r for r in rules if r.startswith(f"- **{topic}**")]
# giữ nguyên các nhóm: cùng chủ đề thì đặt ngay dưới mục đó, chủ đề mới thì vào cuối (nhóm "Mới ghi")
body.insert(max(i for i, l in enumerate(body) if l in same) + 1 if same else len(body), new)
SKILL.write_text(t[:a] + "\n".join(body) + "\n" + t[b:]); print("Đã ghi vào Skill:", new)
if same: print("Đã có mục cùng tên. Gộp vào một mục, bỏ ý cũ bị thay:\n" + "\n".join(same))
