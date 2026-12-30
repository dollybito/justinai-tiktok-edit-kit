"""Rút quãng nghỉ và bỏ chỗ nói hỏng trong các đoạn quay đã chọn (Justin 23/12/2026: không để ngập ngừng, quãng nghỉ dài).

  python scripts/tighten.py workspace/takes/pick.json      # ghi thêm "cuts": từng khúc nhỏ được giữ
pick.json: clips như cũ, thêm "stops": {"0": [48.17, ...]} là giây bắt đầu quãng nghỉ hết câu (giữ dài hơn), "bad": {"1": [[59.62, 61.2]]} là khúc bỏ hẳn."""
import sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt
from common import *
MID, STOP, SKIP = .28, .42, .095   # quãng nghỉ còn lại: giữa câu, hết câu hoặc sang bước mới; bớt được dưới SKIP thì để nguyên
PRE = .09   # chỉ chừa chừng này trước từ sau, phần còn lại dành cho đuôi từ trước tắt hẳn. Justin 31/12/2026: vẫn rút nghỉ, nhưng không giật cục (bản cũ cắt lúc đuôi từ còn vang)
LEAD, TAIL, END = .10, .34, .45   # trước tiếng đầu và sau tiếng cuối mỗi lần quay; END: sau tiếng cuối cùng của video, để từ ngân hết
def left(real, stop): t = STOP if stop else MID; return t if real - t >= SKIP else real

def gaps(n, a, b, mn=.09):
    """Quãng lặng thật trên giọng đã khử vang. Tiếng lách tách dưới 60 ms nằm giữa hai quãng lặng cũng tính là lặng."""
    x, sr = sf.read(WORK / f"takes/voice_{Path(n).stem}.wav", dtype="float32"); y = sosfiltfilt(butter(4, [150, 9000], "band", fs=sr, output="sos"), x[round(a * sr):round(b * sr)]); h = sr // 200
    d = 20 * np.log10(np.sqrt((y[:len(y) // h * h].reshape(-1, h) ** 2).mean(1)) + 1e-7); q = d < np.percentile(d, 85) - 26; o = []; i = 0
    while i < len(q):
        j = i
        while j < len(q) and q[j] == q[i]: j += 1
        if q[i]: o.append([a + i / 200, a + j / 200])
        i = j
    m = []
    for g in o:
        if m and g[0] - m[-1][1] < .06 and max(g[1] - g[0], m[-1][1] - m[-1][0]) > .12: m[-1][1] = g[1]
        else: m.append(g)
    return [(x, y) for x, y in m if y - x >= mn]

def cuts(k, n, a, b, stops, bad, last=False):
    keep = [[a, b]]
    def rm(x, y):
        nonlocal keep; r = []
        for s, e in keep: r += [[s, min(e, x)], [max(s, y), e]] if x < e and y > s else [[s, e]]
        keep = [q for q in r if q[1] - q[0] > .08]
    for x, y in bad: rm(x, y); b = min(b, x) if y >= b - .01 else b
    for x, y in gaps(n, a, b):
        if x <= a + .03: rm(a - 1, y - LEAD); continue
        if y >= b - .03: rm(x + (END if last else TAIL), b + 1); continue
        t = left(y - x, any(abs(x - s) < .12 for s in stops))
        if y - x > t: rm(x + t - PRE, y - PRE)   # giữ đuôi chữ trước nhiều hơn một chút
    F = 25; o = []
    for s, e in keep:   # khớp khung hình 25/giây
        s = round(s * F) / F; e = round(e * F) / F
        if e - s >= .08: o.append([round(s, 3), round(e, 3)])
    return o

if __name__ == "__main__":
    J = load(sys.argv[1]); J["cuts"] = []; tot = 0
    for k, (n, a, b) in enumerate(J["clips"]):
        c = cuts(k, n, a, b, J.get("stops", {}).get(str(k), []), J.get("bad", {}).get(str(k), []), k == len(J["clips"]) - 1); J["cuts"].append(c); d = sum(y - x for x, y in c); tot += d; print(f"  {n}: {b - a:.1f}s -> {d:.1f}s, {len(c)} khúc")
    Path(sys.argv[1]).write_text(json.dumps(J, ensure_ascii=False)); print(f"Tổng {tot:.1f}s")
