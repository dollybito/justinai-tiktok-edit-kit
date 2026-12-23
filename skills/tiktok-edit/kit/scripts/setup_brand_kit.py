"""Tạo font Plus Jakarta Sans (giấy phép OFL) và 2 bản logo cho assets/brand_kit từ file gốc trên máy."""
import json, re, shutil, subprocess, sys
from pathlib import Path
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "assets/brand_kit"
SRC_FONT = Path(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] else Path.home() / "Library/Fonts"   # thư mục chứa PlusJakartaSans-*.ttf
SRC_LOGO = Path(sys.argv[2]) if len(sys.argv) > 2 else None

(KIT / "fonts").mkdir(parents=True, exist_ok=True)
(KIT / "logo").mkdir(parents=True, exist_ok=True)
for style in ("Medium", "SemiBold", "Bold"):
    f = TTFont(SRC_FONT / f"PlusJakartaSans-{style}.ttf"); fam = f"JAI Jakarta {style}"; n = f["name"]   # tên riêng để phụ đề không nhầm với bản cài trên máy
    for rec in list(n.names):
        if rec.nameID in (1, 2, 3, 4, 6, 16, 17, 21, 22, 25): n.removeNames(nameID=rec.nameID)
    for nid, val in ((1, fam), (2, "Regular"), (3, fam), (4, fam), (6, fam.replace(" ", ""))):
        n.setName(val, nid, 3, 1, 0x409); n.setName(val, nid, 1, 0, 0)
    o = f["OS/2"]; o.usWinAscent, o.usWinDescent = f["hhea"].ascent, -f["hhea"].descent   # phụ đề tính cỡ chữ theo số này
    o.fsSelection = (o.fsSelection & ~0x21) | 0x40; f["head"].macStyle = 0
    out = KIT / "fonts" / f"JAI-Jakarta-{style}.ttf"; f.save(out); print("font", out.name)
if SRC_LOGO:
    svg = SRC_LOGO.read_text()
    (KIT / "logo/logo_nen_sang.svg").write_text(svg)
    dark = svg.replace('fill="#070A0F"', 'fill="#FFFFFF"').replace('fill="#9ABF00"', 'fill="#C5FA1B"')
    (KIT / "logo/logo_nen_toi.svg").write_text(dark)
    print("logo ok")
