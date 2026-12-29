"""Word times of clean speech with local Whisper small: words.py <out.json> [--lang xx] <wav> ..."""
import json
import subprocess
import sys

import numpy as np
from faster_whisper import WhisperModel

out, args, lang = sys.argv[1], sys.argv[2:], 'en'
m = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=8)
try: res = json.load(open(out, encoding='utf-8'))
except OSError: res = {}
for f in args:
    lang = 'ro' if 'v05' in f else 'en'
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    segs, _ = m.transcribe(np.frombuffer(raw, np.float32), language=lang, word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
    name = f.replace('\\', '/').split('/')[-1].removesuffix('.wav').removesuffix('.mp3').removesuffix('.voice')
    res[name] = [[round(w.start, 2), round(w.end, 2), w.word.strip()] for s in segs for w in s.words]
    print(name, len(res[name]), ' '.join(w[2] for w in res[name]), flush=True)
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
