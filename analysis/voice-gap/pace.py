"""Why a film feels rushed: speech speed, shots, new facts, linking words, air after key moments. Run from the project root.
FACTS (new things the viewer must understand) and KEYS (end of a key line, s) are marked by hand from the transcripts: a reading, not a measurement."""
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = ['analysis', 'analysis/voice-gap']
sys.argv = ['x', 'none']
from identity import emb, read  # noqa: E402
from prep import cuts  # noqa: E402

FACTS = dict(v28=8, v29=8, v21=11, v34=5, v24=5, naptrap=19, fullstop=12)
KEYS = dict(v28=[.7, 8.8, 13.0, 18.4], v29=[21.2, 25.5, 37.4], v21=[8.1, 13.7, 22.2, 40.0], v34=[3.3, 10.3, 16.2], v24=[3.1, 10.1, 14.8],
            naptrap=[3.8, 6.9, 19.9, 23.8, 34.9, 37.8], fullstop=[2.5, 6.8, 13.9, 15.7, 25.9, 27.5])
OURS = dict(naptrap='raw/arhiva/filme-copii-2026-12-23/nap-trap.mp4', fullstop='raw/arhiva/filme-copii-2026-12-23/full-stop.mp4')
LINK = {'so', 'then', 'because', 'but', 'and', 'anyway', 'when', 'if', 'while', 'after', 'before', 'that', 'which', 'cause', 'until', 'now', 'still', 'too', 'again', 'as'}
D = Path('analysis/voice-gap/data')
M = {**json.loads((D / 'measure.json').read_text(encoding='utf-8')), **json.loads((D / 'fullstop.json').read_text(encoding='utf-8'))}
W = json.loads((D / 'words.json').read_text(encoding='utf-8'))
print('film     s    shots/10s med_shot  lines/10s words/line facts/10s w/s_in  silent%  gap_med gap_spread  link/100w  air after key (s)')
for f in FACTS:
    s = M[f]['summary']; T = s['dur']
    if f in OURS: e = [0] + [t for t, _ in cuts(OURS[f], 30)] + [T]; L = [b - a for a, b in zip(e, e[1:]) if b - a > .06]
    else: L = [x[2] for x in json.load(open(f'analysis/{f}/prep/facts.json'))['shots']]
    words = [re.sub(r'\W', '', w[2]).lower() for w in W[f]]
    g = [c - b for b, c in M[f]['gaps'] if c - b >= .15]
    air = []
    for k in KEYS[f]:
        near = [c - b for b, c in M[f]['gaps'] if abs(b - k) < .5]; air.append(round(max(near, default=0), 1))
    print(f"{f:8} {T:4.0f} {10 * len(L) / T:8.1f} {np.median(L):8.2f} {10 * s['n_sent'] / T:9.1f} {len(words) / s['n_sent']:9.1f} {10 * FACTS[f] / T:9.1f} {s['wps_in']:7.1f} {100 - s['speech_pct']:7.0f} {np.median(g):8.2f} {np.percentile(g, 90) / np.percentile(g, 10):8.1f} {100 * sum(w in LINK for w in words) / len(words):10.0f}      {air}")
print('same film, first half against second half (what one voice looks like):')
for f in ['v19', 'v25', 'v37', 'v29', 'v05']:
    x = read(f'analysis/voice-gap/stems/{f}.voice.wav'); h = len(x) // 2; print(' ', f, round(float(emb(x[:h]) @ emb(x[h:])), 2))
