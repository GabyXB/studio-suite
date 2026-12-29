"""Listening files from sample 8's own takes. A: only the gaps change. B: A plus music and effects. C: A with one voice for the dad. Plus two short reference excerpts."""
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

R = Path(__file__).parents[2]
sys.path.insert(0, str(R / '.claude/skills/video-common/scripts'))
import sound  # noqa: E402

SR, OUT, D, V = 48000, R / 'output/3-voci/incercari-vechi/3-comparatie', R / 'raw/voice-lab/takes/design', Path(__file__).parent / 'onevoice'
WH, TH = R / 'raw/voice-lab/samples/qwen-inter/00_whee.wav', R / 'raw/voice-lab/takes/thud.wav'
# (take, silence after it): the situation decides, sample 8 had .9 everywhere
PLAN = [('c01_0', .30), ('c02_2', .25), ('c03_2', .05), (WH, .35), ('c05_1', .10), ('c06_2', .15), (TH, .75), ('c07_1', .60), ('c08_1', .80), ('c09_1', .40), ('c10_0', .40), ('c11_2', 0)]


def level(f):
    x, _ = librosa.effects.trim(librosa.load(f, sr=SR)[0], top_db=40)
    x = x * (.09 / np.sqrt((x[np.abs(x) > .02] ** 2).mean()))
    return x * min(1, .95 / np.abs(x).max())


def voice(swap=None):
    parts, at, t = [], {}, 0
    for f, gap in PLAN:
        name = f if isinstance(f, str) else f.stem
        src = f if not isinstance(f, str) else (swap / f'{f}.wav' if swap and (swap / f'{f}.wav').exists() else D / f'{f}.wav')
        x = level(src); at[name] = (t, t + len(x) / SR)
        parts += [x, np.zeros(int(gap * SR), np.float32)]; t += len(x) / SR + gap
    return np.concatenate(parts + [np.zeros(SR // 2, np.float32)]), at


def save(name, x):
    w = OUT / 'tmp.wav'; sf.write(w, x, SR)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(w), '-af', 'alimiter=limit=0.95:level=false', '-b:a', '192k', str(OUT / name)], check=True); w.unlink()
    print(name, round(len(x) / SR, 1), 's', flush=True)


a, at = voice()
print({k: (round(p, 2), round(q, 2)) for k, (p, q) in at.items()})
save('A-doar-pauze.mp3', a)
bed = np.zeros_like(a)


def put(x, t, g):
    i = max(0, int(t * SR)); x = x[:len(bed) - i]; bed[i:i + len(x)] += x * g


def tune(t0, t1, bpm, g):
    x = sound.music(t1 - t0, bpm); k = int(.12 * SR); x[-k:] *= np.linspace(1, 0, k); put(x, t0, g)


tune(0, at['00_whee'][0], 112, .10)                       # sneaky bed; stops when she rides away
tune(at['c06_2'][0], at['thud'][0], 168, .13)             # the run, cut by the fall
tune(at['c09_1'][0], len(a) / SR - .1, 112, .09)          # comes back with the girl; none under the sad line
fx = {k: v() for k, v in sound.SFX.items()}
put(fx['pop'], at['c02_2'][0] - .08, .12)
put(fx['whoosh'], at['00_whee'][0] - .1, .16)
put(fx['scratch'], at['00_whee'][1] + .02, .10)
for i in range(5): put(fx['step'], at['c06_2'][0] + .75 + i * .17, .08)
put(fx['slam'], at['thud'][0], .22)
put(fx['squeak'], at['c09_1'][0] - .2, .06)
put(fx['ding'], at['c11_2'][1] + .05, .08)
on = np.abs(a) > .02; r = lambda z: 20 * np.log10(np.sqrt((z ** 2).mean()) + 1e-9)
print('voice over bed, dB:', round(float(r(a[on]) - r(bed[on])), 1))
save('B-pauze-plus-muzica-si-efecte.mp3', a + bed)
save('C-pauze-plus-un-singur-tata.mp3', voice(V)[0])
for name, f, s, e in [('REF-1-v28-animal-voce.mp3', 'v28', 0, 11.95), ('REF-2-v34-what-if-voce.mp3', 'v34', 6.9, 16.4)]:
    x = librosa.load(Path(__file__).parent / f'stems/{f}.voice.wav', sr=SR, offset=s, duration=e - s)[0]
    save(name, x * min(.09 / np.sqrt((x[np.abs(x) > .02] ** 2).mean()), .95 / np.abs(x).max()))
