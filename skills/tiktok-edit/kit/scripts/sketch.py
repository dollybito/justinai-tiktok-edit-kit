"""Xem nhanh các cảnh vẽ riêng, không xuất video: mỗi cảnh một hàng vài thời điểm, có khung phụ đề và bóng người để soát bố cục.
  python scripts/sketch.py [số thẻ ...]      # ra workspace/sketch.jpg"""
import sys, io
import cv2, numpy as np
from common import *
import zones, joints, physics
import build as B, compose as cp, render_template as rt
if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x.isdigit()]; P = B.Plan(load(WORK / "plan.json")); N = 5; R = []
    for j, o in enumerate(P.p["overlays"], 1):
        if a and str(j) not in a: continue
        at, dur, _ = B.timing(P, o); v = dict(o.get("vars", {}))
        if "times_word" in o: v["times"] = [round(max(0, P.out(P.words[P.ref(x)]["s"]) - at), 2) for x in o["times_word"]]
        if q := B.lay(P, o, at): v["lay"] = q
        d, dur = rt.stage(o["template"], v, dur); _, bad, _ = rt.inspect(d, dur); pg = rt._page(); row = []
        if o["template"] == "draw": joints.report(f"cảnh {j}", joints.check(pg, dur)); P.phys and physics.report(f"cảnh {j}", physics.check(pg, dur, absp(v["draw"]).read_text()))
        for k in range(N):
            t = [.12, .32, .55, .78, .97][k] * (dur - (0 if v.get("card") else .42)); pg.evaluate("t=>{window.__timelines.root.seek(t)}", t)
            im = cv2.imdecode(np.frombuffer(pg.screenshot(omit_background=True, type="png"), np.uint8), cv2.IMREAD_UNCHANGED); c = cp.bg_image("grid").copy()
            if im.shape[2] == 3: c = im.copy()
            else: cp.blend(c, im)
            if not v.get("card"): c[1280:] = (120, 165, 200)
            cy = zones.CAP["card" if v.get("card") else "cutout"]; c = zones.paint(c); cv2.rectangle(c, (160, cy - 49), (920, cy + 49), (60, 60, 60), 3); cv2.putText(c, f"{j} {t:.1f}s", (30, 90), 0, 2, (0, 0, 220), 5)
            row.append(cv2.resize(c, (378, 672), interpolation=cv2.INTER_AREA))
        R.append(np.hstack(row)); print(j, Path(v.get("draw", o["template"])).stem, f"{at:.1f}s dài {dur:.1f}s", "NGOÀI VÙNG: " + str([b["text"] for b in bad]) if bad else "")
    cv2.imwrite(str(WORK / f"sketch{a[0] if a else str()}.jpg"), np.vstack(R)); rt.close_browser()
