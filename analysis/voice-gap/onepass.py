"""Cut the one-pass dad takes into lines at the quietest point between them; voice similarity and pitch per line against sample 8."""
import json, os, sys
from pathlib import Path
import librosa, numpy as np, soundfile as sf
from identity import emb, read, table
R = Path(__file__).parents[2]; T = Path(os.environ['CLAUDE_JOB_DIR']) / 'tmp'; D = R / 'raw/voice-lab/takes/design'
IDS, LAST = ['c01', 'c02', 'c03', 'c05', 'c06', 'c07', 'c08', 'c10'], [12, 22, 32, 37, 40, 45, 56, 59]
def f0(p):
    x, sr = librosa.load(p, sr=16000); f, v, _ = librosa.pyin(x, fmin=65, fmax=800, sr=sr, hop_length=256)
    s = 12 * np.log2(f[~np.isnan(f)] / 100); return np.median(s), np.percentile(s, 95) - np.percentile(s, 5)
def show(name, files):
    C, rest = table([emb(read(f)) for f in files]); P = [f0(f) for f in files]
    print(f"{name}: same voice {np.median(C[np.triu_indices(len(C), 1)]):.2f} | pitch between lines sd {np.std([p[0] for p in P]):.1f} st, range {max(p[0] for p in P) - min(p[0] for p in P):.1f}, inside a line {np.median([p[1] for p in P]):.1f}")
    print('   ' + '  '.join(f'{i}:{r:.2f}/{p[0]:.0f}st/{p[1]:.0f}' for i, r, p in zip(IDS, rest, P)), flush=True)
show('sample 8', [D / f'{n}.wav' for n in ('c01_0', 'c02_2', 'c03_2', 'c05_1', 'c06_2', 'c07_1', 'c08_1', 'c10_0')])
for n in range(3):
    x, sr = sf.read(D / f'onepass-dad_{n}.wav'); w = json.load(open(T / f'op-dad-{n}.json', encoding='utf8'))
    cuts = [0]
    for i in LAST[:-1]:
        a, b = int((w[i][1] - .05) * sr), int((w[i + 1][0] + .05) * sr); k = int(.06 * sr)
        e = np.convolve(x[a:b] ** 2, np.ones(k) / k, 'same'); cuts.append(a + int(np.argmin(e)))
    cuts.append(len(x)); o = R / f'raw/voice-lab/takes/onepass{n}'; o.mkdir(exist_ok=True)
    for i, a, b in zip(IDS, cuts, cuts[1:]):
        y, _ = librosa.effects.trim(x[a:b], top_db=38, frame_length=1024, hop_length=256); sf.write(o / f'{i}.wav', y, sr)
    show(f'one pass {n}', [o / f'{i}.wav' for i in IDS])
