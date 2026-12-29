import json, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel
from faster_whisper.vad import VadOptions, get_speech_timestamps
src, model, out = sys.argv[1:4]
raw = subprocess.run(["ffmpeg","-v","error","-i",src,"-ac","1","-ar","16000","-f","f32le","-"],capture_output=True,check=True).stdout
a = np.frombuffer(raw, np.float32)
m = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=6)
segs,_ = m.transcribe(a, word_timestamps=True, vad_filter=True, condition_on_previous_text=False, language="en")
w = [[round(float(x.start),2),round(float(x.end),2),x.word.strip(),round(float(x.probability),2)] for s in segs for x in s.words]
json.dump(w, open(out,"w",encoding="utf-8"), ensure_ascii=False)
line=[]
for i,x in enumerate(w):
    line.append(x[2])
    gap = w[i+1][0]-x[1] if i+1<len(w) else 9
    if gap>=0.35 or x[2][-1] in ".?!":
        print(f"[{i-len(line)+1}-{i}] {w[i-len(line)+1][0]:.2f}-{x[1]:.2f} gap {gap:.2f}: {' '.join(line)}"); line=[]
print("low prob:", [(i,x[2],x[3]) for i,x in enumerate(w) if x[3]<.5])
for s in get_speech_timestamps(a, VadOptions()):
    b,e=s["start"]/16000,s["end"]/16000
    c=sorted([max(b,x[0]),min(e,x[1])] for x in w if x[1]>b and x[0]<e); t=b
    for p,q in c+[[e,e]]:
        if p-t>.6: print(f"speech without words {t:.2f}-{p:.2f}")
        t=max(t,q)
