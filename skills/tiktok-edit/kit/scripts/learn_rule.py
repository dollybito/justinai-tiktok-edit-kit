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
rules.append(f"- **{topic}** ({time.strftime('%d/%m/%Y')}): {text}")
SKILL.write_text(t[:a] + "\n" + "\n".join(rules) + "\n" + t[b:]); print("Đã ghi vào Skill:", rules[-1])
same = [r for r in rules[:-1] if r.startswith(f"- **{topic}**")]
if same: print("Cùng chủ đề đã có quy tắc sau, đọc lại xem có mâu thuẫn không và sửa quy tắc cũ nếu cần:\n" + "\n".join(same))
