"""Nghe lại giọng trong bản dựng theo từng khúc ngắn (cắt ở chỗ đổi cảnh), để so với lời cần có.
Nghe một mạch cả video thì máy hay bỏ sót nguyên một khúc dài.
  python scripts/listen.py <file.wav> '[[0,14.2],[14.2,27.5]]'     # in @@[["từ", ...], ...]
  python scripts/listen.py --control <tiếng gốc chưa xử lý, cùng nhát cắt, cùng tốc độ.wav>   # ghi workspace/listen_control.json"""
import sys, difflib
from common import *
import numpy as np

def spans(B, least=12):
    out, a = [], 0.0; end = sum(g["n"] for g in B["segments"]) / FPS
    for b in [g["f0"] / FPS for g in B["segments"][1:]] + [end]:
        if b - a >= least or b == end: out.append((a, b)); a = b
    return out
def hear(wav, sp):
    from concurrent.futures import ThreadPoolExecutor
    f = lambda q: json.loads(run([sys.executable, str(Path(__file__)), str(wav), json.dumps(q)], cwd=ROOT).split("@@")[1]) if q else []
    with ThreadPoolExecutor(2) as ex: a, b = ex.map(f, (sp[::2], sp[1::2]))   # hai tiến trình riêng, đủ nhanh mà không quá tải RAM
    return [w for i in range(len(sp)) for w in (a if i % 2 == 0 else b)[i // 2]]
def wanted(B):
    from transcribe import norm as nw
    W_ = [w for s in load(WORK / "transcript.json")["segments"] for w in s["words"]]
    return [nw(x) for g in B["segments"] for w in W_ if g["start"] <= (w["s"] + w["e"]) / 2 < g["end"] and not w.get("cut") for x in w["w"].split()]

if __name__ == "__main__":
    if sys.argv[1] == "--control":
        from transcribe import norm as nw
        B = load(WORK / "build.json"); m = difflib.SequenceMatcher(None, wanted(B), [nw(w) for w in hear(sys.argv[2], spans(B))], autojunk=False).ratio()
        save(WORK / "listen_control.json", {"match": round(m, 4), "cuts": [[g["start"], g["end"]] for g in B["segments"]]}); print(f"tiếng gốc khớp {m*100:.1f}%"); raise SystemExit
    from faster_whisper import WhisperModel
    x = read_audio(sys.argv[1], 16000); m = WhisperModel("large-v3", device="cpu", compute_type="int8", cpu_threads=5); out = []
    for a, b in json.loads(sys.argv[2]):
        y = np.concatenate([np.zeros(4800, np.float32), x[int(a * 16000):int(b * 16000)], np.zeros(8000, np.float32)])
        s, _ = m.transcribe(y, language="vi", beam_size=1, temperature=0, condition_on_previous_text=False, initial_prompt="Claude, Haiku, Sonnet, Opus, Fable, model, token, hạn mức, Effort.")
        out.append([w for q in s for w in q.text.split()])
    print("@@" + json.dumps(out))
