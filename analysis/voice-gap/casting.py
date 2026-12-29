"""Identity checks behind VOICE-GAP.md: equal-length comparison with the references, best matching dad takes, same voice across films, reused clips."""
import itertools
import json
import sys
from pathlib import Path

import librosa
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from identity import emb, read, table  # noqa: E402

R = Path(__file__).parents[2]
D, S = R / 'raw/voice-lab/takes/design', R / 'analysis/voice-gap/stems'
M = json.loads((R / 'analysis/voice-gap/data/measure.json').read_text(encoding='utf-8'))
LINES = {'c01': 0, 'c02': 2, 'c03': 2, 'c05': 1, 'c06': 2, 'c07': 1, 'c08': 1, 'c10': 0}
med = lambda E: float(np.median((np.array(E) @ np.array(E).T)[np.triu_indices(len(E), 1)]))
trim = lambda x: librosa.effects.trim(x, top_db=40)[0]
takes = {(l, i): trim(read(D / f'{l}_{i}.wav')) for l in LINES for i in range(3)}
E = {k: emb(x) for k, x in takes.items()}
now = [E[l, i] for l, i in LINES.items()]
print('sample 8 dad, median pair', round(med(now), 2), 'lengths', [round(len(takes[l, i]) / 16000, 1) for l, i in LINES.items()])
C, _ = table(now); names = list(LINES)
print('     ' + ' '.join(names)); [print(n, ' '.join(f'{v:4.2f}' for v in r)) for n, r in zip(names, C)]
print('same line, other take:', round(float(np.median([E[l, a] @ E[l, b] for l in LINES for a, b in [(0, 1), (0, 2), (1, 2)]])), 2))
best = sorted(((med([E[l, i] for l, i in zip(LINES, c)]), c) for c in itertools.product(range(3), repeat=8)), reverse=True)[:3]
for m, c in best: print('best set', round(m, 2), dict(zip(LINES, c)))
rng = np.random.default_rng(1)
for f in 'v28 v29 v21 v34 v24 v19 v25 v36 v11'.split():   # same line lengths as the dad's, cut at random from speech
    x = read(S / f'{f}.voice.wav'); x = np.concatenate([x[int(r['start'] * 16000):int((r['start'] + r['dur']) * 16000)] for r in M[f]['sentences']])
    v = []
    for _ in range(12):
        e = []
        for l, i in LINES.items():
            n = min(len(takes[l, i]), len(x) // 3); a = rng.integers(0, len(x) - n); e.append(emb(x[a:a + n]))
        v.append(med(e))
    print(f'{f} equal lengths: {np.median(v):.2f}')
fs = list(M); A = [emb(read(S / f'{f}.voice.wav')) for f in fs[:12]]
print('films    ' + ' '.join(fs[:12])); [print(f'{n:8}', ' '.join(f'{v:4.2f}' for v in r)) for n, r in zip(fs, np.array(A) @ np.array(A).T)]
def same(f, a, b, d):   # highest correlation of clip a with the surroundings of b; near 1 = the same recording used twice
    x = read(S / f'{f}.voice.wav'); p = x[int(a * 16000):int((a + d) * 16000)]; q = x[max(0, int((b - .3) * 16000)):int((b + d + .3) * 16000)]
    c = np.correlate(q, p, 'valid'); e = np.sqrt(np.convolve(q ** 2, np.ones(len(p)), 'valid') * (p ** 2).sum()); return float((c / e).max())
print('v28 "Patrick" x3', [round(same('v28', *z), 2) for z in [(.05, 8.2, .45), (.05, 21.2, .45), (8.2, 21.2, .45)]], ' v21 "Daddy, mommy" x2', round(same('v21', 26.7, 28.0, .6), 2))
