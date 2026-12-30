"""Ghép các đoạn quay đã chọn thành một video quay mặt, xoay đúng chiều và xử lý giọng kỹ cho từng đoạn.

  python scripts/join_takes.py workspace/takes/pick.json --audio     # chỉ làm giọng, in số đo
  python scripts/join_takes.py workspace/takes/pick.json             # ra input_raw/camera_ghep.mp4
pick.json: {"rotate": 2, "clips": [["MVI_7733.MP4", 37.4, 47.9], ...]}   (rotate 2: xoay ngược kim đồng hồ 90 độ, 1: xuôi, 0: không; "wide": true là quay ngang, giữ khổ 1920x1080)
Giọng mỗi file: vá chỗ vỡ tiếng, lọc ồn nền, tách vang phòng, chỉnh âm sắc về cùng một mẫu, dịu tiếng xì, hạ hơi thở, đưa về cùng độ to.
Bản ghép đã sạch: chạy tiếp start --raw-audio và đặt "isolate": false trong plan để không lọc hai lần."""
import sys
import numpy as np, soundfile as sf
from scipy.signal import welch
from common import *
from media import _lag, _frames, probe

ISO = ROOT / ".tools/bin/voiceiso"; T = WORK / "takes"; SRC = INPUT / "source"; TARGET = -20.0
# dải (tâm Hz, mức mong muốn so với dải 300-3000 Hz): âm sắc giọng nam gần micro, ấm mà rõ
BANDS = [(120, 90, 170, -10.5), (230, 170, 320, -4.0), (450, 320, 640, -2.5), (900, 640, 1300, -6.0), (1900, 1300, 2700, -8.5), (3800, 2700, 5400, -11.5), (7500, 5400, 10500, -17.5)]   # theo phổ giọng nói trung bình dài hạn, nhấn nhẹ 2-4 kHz cho rõ lời

def stereo(f,a,d):
    r=subprocess.run([FFMPEG,"-v","error","-ss",f"{a:.4f}","-t",f"{d:.4f}","-i",str(f),"-vn","-ac","2","-ar","48000","-f","f32le","-"],capture_output=True).stdout
    return np.frombuffer(r,np.float32).reshape(-1,2).T.astype(np.float64)
def stft(x,N=1024,H=256):
    w=np.hanning(N+1)[:-1]; x=np.pad(x,((0,0),(N,N))); n=(x.shape[1]-N)//H
    i=np.arange(N)[None]+H*np.arange(n)[:,None]; return np.fft.rfft(x[:,i]*w,axis=-1)      # C,T,F
def istft(X,L,N=1024,H=256):
    w=np.hanning(N+1)[:-1]; y=np.fft.irfft(X,N,axis=-1)*w; T=X.shape[-2]; o=np.zeros(T*H+N); g=np.zeros_like(o)
    for t in range(T): o[t*H:t*H+N]+=y[t]; g[t*H:t*H+N]+=w*w
    return (o/np.maximum(g,1e-3))[N:N+L]
def wpe(x,K=14,D=4,it=3):
    X0=stft(x).astype(np.complex64); B=172; X=X0[:,:,:B]; C,T,F=X.shape; Y=X.copy(); Xt=np.zeros((F,T,C*K),np.complex64)
    for k in range(K):
        d=D+k
        for c in range(C): Xt[:,d:,k*C+c]=X[c,:T-d].T
    XF=X.transpose(2,1,0)                                   # F,T,C
    for _ in range(it):
        lam=np.maximum((np.abs(Y)**2).mean(0).T,1e-10); lam=np.maximum(lam,lam.max(1,keepdims=True)*1e-6)   # F,T
        W=Xt/lam[...,None]; R=np.einsum("fti,ftj->fij",W.conj(),Xt,optimize=True); P=np.einsum("fti,ftj->fij",W.conj(),XF,optimize=True)
        R+=np.eye(C*K)[None]*(np.trace(R,axis1=1,axis2=2).real[:,None,None]/(C*K)*1e-4+1e-12)
        G=np.linalg.solve(R,P); Y=(XF-Xt@G).transpose(2,1,0)
    X0[:,:,:B]=Y; return X0

def ff(i, o, af): run([FFMPEG, "-v", "error", "-y", "-i", i, "-af", af, "-ar", SR, "-ac", "1", "-c:a", "pcm_f32le", o])
def rd(p): x, _ = sf.read(p, dtype="float32"); return x if x.ndim == 1 else x.mean(1)
def align(x, y):
    L = _lag(x, y); y = y[-L:] if L < 0 else np.concatenate([np.zeros(L, np.float32), y])
    return np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)], L
def lufs(p): return float(subprocess.run([FFMPEG, "-nostats", "-i", str(p), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Integrated loudness:")[1].split("I:")[1].split("LUFS")[0])
def tone(x):
    e = _frames(x, SR); w = int(SR * .03); k = np.repeat(e > np.percentile(e, 60), w); fr, p = welch(x[:len(k)][k], SR, nperseg=4096)
    b = lambda a, c: 10 * np.log10(p[(fr >= a) & (fr < c)].sum() + 1e-15); r = b(300, 3000); return [b(a, c) - r for _, a, c, _ in BANDS]
def stats(x): e = _frames(x, SR); return float(np.percentile(e, 10)), float(np.percentile(e, 85))

EB = [80, 125, 200, 315, 500, 800, 1250, 2000, 3150, 5000, 8000, 12000, 16000]
TG = [-24, -9, -6.5, -5, -6, -8.5, -8, -9.5, -12, -16.5, -23, -33]   # âm sắc giọng thu gần micro: đủ dải cao nên nghe thoáng, không bị bịt
FLOOR, DRY = .06, 1.3   # giữ 6% hơi phòng thật, hạ đuôi vang mạnh tay hơn 1.3 lần: Justin 27/12/2026 chê bản .12 và 1.0 còn hơi vang. .03 và 1.6 thì dễ khô, bí
def ltas(x):
    e = _frames(x, SR); w = int(SR * .03); k = np.repeat(e > np.percentile(e, 55), w); fr, p = welch(x[:len(k)][k], SR, nperseg=4096); r = 10 * np.log10(p[(fr >= 300) & (fr < 3000)].sum())
    return np.array([10 * np.log10(p[(fr >= a) & (fr < b)].sum() + 1e-15) - r for a, b in zip(EB, EB[1:])])
def natural(w, i):
    """Giọng thật (w, đã khử vang) được hạ vang theo bản tách giọng (i) như một bộ chỉnh âm lượng mềm theo từng dải, thay vì lấy thẳng bản tách (nghe méo, bí)."""
    from scipy.ndimage import uniform_filter
    A, B = stft(w[None])[0], stft(i[None])[0]; g = np.minimum(np.abs(B) / (np.abs(A) + 1e-9), 1.2); G = np.maximum(uniform_filter(np.where(g < 1, g ** DRY, g), (3, 5)), FLOOR)
    m = np.clip((np.arange(513) * SR / 1024 - 4000) / 3000, 0, 1); return istft(G * A * (1 - m) + (B + FLOOR * .5 * A) * m, len(w)).astype(np.float32)   # trên 4-7 kHz lấy bản tách để không kéo theo tiếng xì
def shape(x, k=.85, mx=10):
    from scipy.ndimage import gaussian_filter1d
    c = np.sqrt(np.array(EB[:-1]) * np.array(EB[1:])); g = np.clip((np.array(TG) - ltas(x)) * k, -8, mx); f = np.maximum(np.arange(513) * SR / 1024, 20)
    h = gaussian_filter1d(np.interp(np.log(f), np.log(c), g), 2); return istft(stft(x[None])[0] * 10 ** (h / 20), len(x)).astype(np.float32), g

def clean(name, tag=""):
    """Khử vang phòng bằng 2 micro của máy quay (WPE), dùng bản tách giọng của macOS làm khuôn để hạ vang mềm trên chính giọng thật, rồi trả lại dải cao cho giọng trong và rõ."""
    f = SRC / name; out = T / f"voice_{f.stem}{tag}.wav"
    if out.exists(): return out
    t = T / f"tmp_{f.stem}{tag}"; a, b, c, d = (Path(f"{t}_{k}.wav") for k in "abcd"); x = read_audio(f, SR); n0, v0 = stats(x)
    st = stereo(f, 0, len(x) / SR); w = istft(wpe(st, 10).mean(0), st.shape[1]).astype(np.float32); w = np.pad(w, (0, max(0, len(x) - len(w))))[:len(x)]; sf.write(a, w, SR, subtype="FLOAT")
    r = subprocess.run([str(ISO), str(a), str(b), "100", "0"], capture_output=True, text=True) if ISO.exists() else None   # 0: chế độ giọng chất lượng cao
    if r is not None and not r.returncode and b.exists(): y = natural(w, align(x, rd(b))[0])
    else: y = w; print("  CẢNH BÁO: không tách được vang", name)
    y, g = shape(y); sf.write(c, y, SR, subtype="FLOAT"); ff(c, d, "highpass=f=75:poles=2,deesser=i=0.35:m=0.5:f=0.5")
    ff(d, c, f"volume={TARGET - lufs(d):.2f}dB,alimiter=limit=0.7:level=false:latency=true"); y, _ = align(x, rd(c)); sf.write(out, y, SR, subtype="PCM_24")
    n1, v1 = stats(y); print(f"  {f.stem}: nền so với giọng {v0 - n0:.0f} -> {v1 - n1:.0f} dB, độ to {lufs(f):.1f} -> {lufs(out):.1f} LUFS, âm sắc {' '.join(f'{v:+.1f}' for v in g)}, lệch {_lag(x, y)} mẫu")
    [p.unlink(missing_ok=True) for p in (a, b, c, d)]; return out

def skin(n, a, b, rot):
    """Màu da trung bình (R, G, B) của một đoạn, đo giữa khuôn mặt ở vài khung hình."""
    import cv2
    from media import faces
    S = []
    for t in np.linspace(a + .5, b - .5, 5):
        r = subprocess.run([FFMPEG, "-v", "fatal", "-ss", f"{t:.2f}", "-i", str(SRC / n), "-frames:v", "1", "-vf", rot + "scale=360:640", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        im = np.frombuffer(r, np.uint8).reshape(640, 360, 3).copy(); f = faces(im)
        if f: x, y, w, h = f[0]; q = im[int((y - h * .05) * 640):int((y + h * .3) * 640), int((x - w * .3) * 360):int((x + w * .3) * 360)].reshape(-1, 3); S.append(np.median(q, 0))
    return np.median(S, 0) if S else None

def morph(A, B, u):
    """Khung trung gian giữa hai tư thế gần giống nhau (dòng quang học), để chỗ rút quãng nghỉ không bị giật mặt."""
    import cv2
    q = 4; g = [cv2.cvtColor(cv2.resize(i, None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY) for i in (A, B)]
    D = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); h, w = A.shape[:2]; o = []
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    for i, j, im, k in ((0, 1, A, u), (1, 0, B, 1 - u)):
        f = cv2.resize(D.calc(g[i], g[j], None), (w, h), interpolation=cv2.INTER_LINEAR) * q
        o.append(cv2.remap(im, X - f[..., 0] * k, Y - f[..., 1] * k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32))
    # chỗ hai khung khác hẳn nhau (tay vừa đưa lên) thì chuyển dứt khoát, không chồng mờ hai hình
    e = cv2.GaussianBlur(cv2.resize(np.abs(o[0] - o[1]).max(2), (w // q, h // q), interpolation=cv2.INTER_AREA), (0, 0), 7); k = cv2.resize(np.clip((e - 10) / 12, 0, 1), (w, h))[..., None]
    v = u * (1 - k) + (1. if u >= .5 else 0.) * k
    return (o[0] * (1 - v) + o[1] * v).astype(np.uint8)

ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "13", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
def video(k, J):
    """Một clip: giữ đúng các khúc trong cuts. Mặc định đúng màu lúc quay; pick.json có "grade": {"file": gamma} thì chỉnh sáng nhẹ cho các lần quay đều nhau (Justin 24/12/2026: chỉnh nhẹ, không quá tối, không quá sáng)."""
    n, a, b = J["clips"][k]; a = round(a * 25) / 25; C = J["cuts"][k]; V = {0: "", 1: "transpose=1,", 2: "transpose=2,"}[J.get("rotate", 0)]; out = T / f"part_{k}.mp4"; w, h = (1920, 1080) if J.get("wide") else (1080, 1920); F = 25; gm = J.get("grade", {}).get(n); gr = f",lutrgb=r='255*pow(val/255,1/{gm})':g='255*pow(val/255,1/{gm})':b='255*pow(val/255,1/{gm})',hue=s=1.05" if gm else ""
    rd_ = subprocess.Popen([FFMPEG, "-v", "fatal", "-ss", f"{a:.3f}", "-t", f"{b - a + .3:.3f}", "-i", str(SRC / n), "-an", "-vf", f"{V}scale={w}:{h}:in_color_matrix=bt709,fps={F}{gr}", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    wr = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(F), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", *ENC, str(out)], stdin=subprocess.PIPE)
    R_ = [(p, p + round((y - x) * F)) for x, y in C for p in [round((x - a) * F)]]   # số khung bằng đúng số khung tiếng, nếu không môi lệch dần
    buf = []; i = 0; N = 2; total = 0; last = None   # N khung mỗi bên chỗ cắt được vẽ lại
    def flush(L):
        nonlocal total
        for f in L: wr.stdin.write(f.tobytes()); total += 1
    for r, (x, y) in enumerate(R_):
        cur = []
        while i < y:
            q = rd_.stdout.read(w * h * 3)
            if len(q) == w * h * 3: last = np.frombuffer(q, np.uint8).reshape(h, w, 3)
            if i >= x: cur.append(last)
            i += 1
            if len(cur) > 3 * N and buf == [] : flush(cur[:-2 * N]); cur = cur[-2 * N:]
            elif buf and len(cur) == N + 1:   # đủ khung hai bên: vẽ lại chỗ nối
                if x - R_[r - 1][1] > 0 and len(buf) > N:
                    A, B = buf[-N - 1], cur[N]; m = 2 * N + 1; mid = [morph(A, B, (z + 1) / m) for z in range(2 * N)]; buf = buf[:-N] + mid[:N]; cur = mid[N:] + [cur[N]]
                flush(buf); buf = []
        flush(buf); buf = cur
    flush(buf); rd_.kill(); wr.stdin.close(); wr.wait(); assert total == sum(y - x for x, y in R_), (k, total); return total

def room(J, n, db=-62.0):
    """Hơi phòng rất nhỏ, đều suốt video, lấy đúng âm sắc khúc yên nhất lúc quay: khoảng lặng không im bặt nên giọng không nghe như bị ngắt (Justin 29/12/2026)."""
    best = None; h = SR // 20
    for name in dict.fromkeys(c[0] for c in J["clips"]):
        x = read_audio(SRC / name, SR); e = np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1)); m = [e[k:k + 16].max() for k in range(len(e) - 16)]; k = int(np.argmin(m))
        if best is None or m[k] < best[0]: best = (m[k], x[k * h:(k + 16) * h])
    A = np.sqrt(np.mean(np.abs(stft(best[1][None])[0]) ** 2, 0)); r = np.random.default_rng(1); Z = stft(r.standard_normal(n).astype(np.float32)[None])[0]
    y = istft(Z * A[None], n).astype(np.float32); return y * 10 ** (db / 20) / np.sqrt((y ** 2).mean())

if __name__ == "__main__":
    J = load(sys.argv[1]); C = J["clips"]; J.setdefault("cuts", [[[a, a + round((b - a) * 25) / 25]] for _, a, b in C])
    if "--part" in sys.argv: print(video(int(sys.argv[-1]), J)); raise SystemExit(0)
    [clean(n) for n in dict.fromkeys(c[0] for c in C)]
    if "--audio" in sys.argv: raise SystemExit(0)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex: ns = list(ex.map(lambda k: int(run([sys.executable, __file__, sys.argv[1], "--part", str(k)]).split()[-1]), range(len(C))))
    k = round(.025 * SR); N = sum(ns) * SR // 25; y = np.zeros(N + 2 * k, np.float32); o = k; t = 0; u = np.sin(np.linspace(0, np.pi / 2, 2 * k)) ** 2   # nối mềm: hai bên chồng nhau 50 ms, tổng luôn bằng 1 nên không hụt, không bụp
    for i, (n, a, b) in enumerate(C):
        x = rd(clean(n)); print(f"  {t:6.2f}s  {n}  {ns[i] / 25:.2f}s"); t += ns[i] / 25
        for s, e in J["cuts"][i]:
            n_ = round((e - s) * 25) * SR // 25; p = np.pad(x, k)[round(s * SR):round(s * SR) + n_ + 2 * k].copy(); p[:2 * k] *= u; p[-2 * k:] *= u[::-1]; y[o - k:o - k + len(p)] += p; o += n_
    w = T / "voice_join.wav"; y = y[k:k + N]; sf.write(w, y + room(J, len(y)), SR, subtype="PCM_24"); out = INPUT / "camera_ghep.mp4"; ls = T / "parts.txt"; ls.write_text("".join(f"file 'part_{i}.mp4'\n" for i in range(len(C))))
    run([FFMPEG, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", ls, "-i", w, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", out]); [(T / f"part_{i}.mp4").unlink() for i in range(len(C))]; ls.unlink()
    print(f"Xong: {rel(out)}, {t:.2f}s")
