"""Mỗi chỗ rút nghỉ: bớt bao nhiêu, độ to hai bên mép (dB so với giọng), nghỉ còn lại."""
import sys,json,numpy as np,soundfile as sf
from pathlib import Path
J=json.load(open(sys.argv[1])); t=0
for i,(n,a,b) in enumerate(J["clips"]):
    x,sr=sf.read(f"workspace/takes/voice_{Path(n).stem}.wav",dtype="float32"); C=J["cuts"][i]
    ref=np.percentile([20*np.log10(np.sqrt((x[k:k+960]**2).mean())+1e-7) for k in range(int(a*sr),int(b*sr)-960,960)],85)
    L=lambda s,e:20*np.log10(np.sqrt((x[int(s*sr):int(e*sr)]**2).mean())+1e-7)-ref
    if i: print(f"{t:6.2f} == sang lần quay {n}")
    print(f"  {n} đầu {L(C[0][0]-.025,C[0][0]+.025):.0f} dB, cuối {L(C[-1][1]-.025,C[-1][1]+.025):.0f} dB")
    for (s,e),(s2,e2) in zip(C,C[1:]):
        t+=e-s; print(f"{t:6.2f} gốc {e:.2f}->{s2:.2f} bớt {s2-e:.2f}s | mép trước {L(e-.03,e+.03):.0f} mép sau {L(s2-.03,s2+.03):.0f}")
    t+=C[-1][1]-C[-1][0]
