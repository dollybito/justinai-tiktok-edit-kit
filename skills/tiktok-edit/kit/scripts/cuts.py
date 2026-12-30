"""Soát từng chỗ cắt: tiếng có bụp hay cụt chữ không, hình có nháy hay giật không (Justin 24/12/2026).
qc.py gọi tự động sau mỗi lần dựng.  python scripts/cuts.py [file.mp4]    # xem số đo từng chỗ cắt"""
import sys
import numpy as np
from common import *

POP, CHOP, FLASH, JUMP = 10.0, -8.0, 4, .18   # ngưỡng: tiếng bụp (lần so với xung quanh), cụt chữ (dB so với giọng), cảnh nháy (số khung), mặt nhảy (so với bề ngang mặt)

def points(B):
    """Mọi chỗ cắt trong video: giữa hai đoạn không liền nhau, và chỗ ghép nhiều lần quay (takes/pick.json)."""
    S = B["segments"]; out = [b["f0"] / FPS for a, b in zip(S, S[1:]) if abs(a["end"] - b["start"]) > 1e-3]; pk = WORK / "takes/pick.json"
    if pk.exists() and (INPUT / "camera_ghep.mp4").exists():
        t = 0.0
        for C in load(pk).get("cuts", []):
            for a, b in C:
                g = next((g for g in S if g["start"] <= t < g["end"]), None)
                if g and t > 0: out.append(g["f0"] / FPS + (t - g["start"]) / (g["end"] - g["start"]) * g["n"] / FPS)
                t += round((b - a) * 25) / 25
    o = []
    for t in sorted(out):
        if t > .1 and (not o or t - o[-1] > .02): o.append(round(t, 3))
    return o

def sound(y, T, sr=SR):
    """[(giây, độ bụp, mức tiếng ngay trước chỗ cắt so với giọng)]"""
    d = np.abs(np.diff(y, 2, prepend=0, append=0)); w = sr // 100; e = 20 * np.log10(np.sqrt((y[:len(y) // w * w].reshape(-1, w) ** 2).mean(1)) + 1e-7); loud = np.percentile(e, 85); base = np.percentile(d, 50); r = []
    for t in T:
        i = round(t * sr); a, b = max(0, i - sr // 40), i + sr // 40; q = d[a:b]
        if len(q) < sr // 25: continue
        k = a + int(q.argmax()); m = sr // 2000; near = np.concatenate([d[max(0, k - 8 * m):max(0, k - m)], d[k + m:k + 8 * m]])   # tiếng bụp: một gai rất ngắn, hai bên êm; phụ âm thì cả vùng đều gắt
        pop = d[k] / (np.percentile(near, 95) + base) if len(near) else 0
        z = y[max(0, i - round(.031 * sr)):i - round(.008 * sr)]; r.append((t, round(float(pop), 1), round(float(20 * np.log10(np.sqrt((z ** 2).mean()) + 1e-7) - loud), 1)))
    return r

def flashes(D):
    """D: độ khác của từng khung so với khung trước. Hai lần đổi hẳn cảnh cách nhau vài khung là hình nháy."""
    c = [i for i in range(1, len(D)) if D[i] > 28 and D[i] > 5 * (np.median(D[max(1, i - 6):i + 7]) + .5)]
    return [(round(a / FPS, 2), b - a) for a, b in zip(c, c[1:]) if b - a < FLASH]

def jumps(f, B, T):
    """Mặt người nói nhảy chỗ ở nhát cắt mà kiểu khung không đổi."""
    from media import faces
    view = lambda t: next((g for g in B["segments"] if g["f0"] <= round(t * FPS) < g["f0"] + g["n"]), {}); r = []
    for t in T:
        a, b = view(t - .05), view(t + .05)
        if a.get("view", "face") not in ("face", "cutout", "split", "screencard") or a.get("view", "face") != b.get("view", "face") or a.get("zoom", 1) != b.get("zoom", 1): continue
        if any(o.get("hide") and o["at"] < t < o["at"] + o["dur"] for o in B["overlays"]): continue
        F = []
        for k in (round(t * FPS) - 2, round(t * FPS) + 1):
            p = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{(k + .1) / FPS:.4f}", "-i", str(f), "-frames:v", "1", "-vf", "scale=540:960", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            if len(p) == 540 * 960 * 3: F.append([q for q in faces(np.frombuffer(p, np.uint8).reshape(960, 540, 3).copy()) if a["view"] != "cutout" or q[1] > .667])   # cảnh có dải người ở đáy: bỏ qua mặt nhân vật vẽ phía trên
        if len(F) == 2 and all(F):
            (x, y, w, _), (x2, y2, w2, _) = F[0][0], F[1][0]; r.append((t, round(float(np.hypot((x2 - x) * 540, (y2 - y) * 960) / (w * 540)), 2)))
    return r

def frame_diff(f):
    p = subprocess.Popen([FFMPEG, "-v", "error", "-i", str(f), "-vf", "scale=108:192,format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE); D, q = [], None
    while len(b := p.stdout.read(108 * 192)) == 108 * 192:
        g = np.frombuffer(b, np.uint8).astype(int); D.append(0 if q is None else float(np.abs(g - q).mean())); q = g
    return D

def check(f, B, D=None):
    """[(tên mục, đạt, ghi chú)] cho qc.py"""
    T = points(B); s = sound(read_audio(WORK / "voice.wav"), T); fl = flashes(D if D is not None else frame_diff(f)); j = jumps(f, B, T)
    bad = [f"giây {t:.1f}" for t, p, _ in s if p > POP]; ch = [f"giây {t:.1f}" for t, _, l in s if l > CHOP]; jp = [f"giây {t:.1f}" for t, d in j if d > JUMP]
    return [("Tiếng không bụp ở chỗ cắt", not bad, ", ".join(bad) or f"{len(s)} chỗ cắt"), ("Không cắt cụt chữ", not ch, ", ".join(ch) + ": nới đoạn thêm 0,1 giây" if ch else f"{len(s)} chỗ cắt"),
            ("Hình không nháy", not fl, ", ".join(f"giây {t} ({n} khung)" for t, n in fl)), ("Mặt không giật ở chỗ cắt", not jp, ", ".join(jp) + ": che bằng cảnh vẽ hoặc đổi cỡ khung ở đúng chỗ đó" if jp else f"{len(j)} chỗ cắt có mặt")]

if __name__ == "__main__":
    B = load(WORK / "build.json"); f = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / B["file"]; T = points(B)
    print("tiếng (giây, bụp, mức trước cắt):", sound(read_audio(WORK / "voice.wav"), T)); print("mặt:", jumps(f, B, T)); print("nháy:", flashes(frame_diff(f)))
    for n, ok, i in check(f, B): print("ĐẠT " if ok else "LỖI ", n, i)
