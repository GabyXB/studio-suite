"""Method D, second half: cut one-pass takes into the lines of a film.
cut_lines.py <film folder> <who=takeid> [...] [--use who=2] : transcribes every take, cuts at the quietest point between lines,
scores (words right, same voice, pitch movement), writes voice/<shot>-<line>.wav (24 kHz mono) from the best take and sets "wav"
on that line in production.json. Normally started by .claude/skills/video-common/scripts/voices.py."""
import difflib, json, os, re, subprocess, sys
from pathlib import Path
import librosa, numpy as np, soundfile as sf
R = Path(__file__).resolve().parents[2]; D = R / 'raw/voice-lab/takes/design'
sys.path.insert(0, str(R / 'analysis/voice-gap'))
from identity import emb, read, table  # noqa: E402
film = Path(sys.argv[1]); pairs = [a.split('=') for a in sys.argv[2:] if '=' in a and not a.startswith('--')]
use = dict(a.split('=') for a in sys.argv[sys.argv.index('--use') + 1:]) if '--use' in sys.argv else {}
pairs = [p for p in pairs if p[0] not in use or not p[1].isdigit()]
prod = json.loads((film / 'production.json').read_text(encoding='utf8'))
norm = lambda s: re.sub(r"[^a-z0-9']", '', s.lower())
NUM = {'1': 'one', '19': 'nineteen', '60': 'sixty', '3': 'three', 'neighbour': 'neighbor', "neighbour's": "neighbor's"}
def words(wav):
    out = wav.with_suffix('.words.json')
    if not out.exists() or out.stat().st_mtime < wav.stat().st_mtime:
        E = R / 'analysis/editing'
        subprocess.run([str(E / 'venv/Scripts/python.exe'), '-X', 'utf8', str(R / 'raw/edit-test/transcribe.py'), str(wav), str(E / 'models/turbo-int8'), str(out)], check=True, capture_output=True)
    got = []
    for a, b, w, _ in json.loads(out.read_text(encoding='utf8')):
        got.append([a, (a + b) / 2 if '%' in w else b, NUM.get(norm(w), norm(w))])
        if '%' in w: got.append([(a + b) / 2, b, 'percent'])  # "3%" was said as two words
    return got
def onset(y, sr):
    """Drops faint noise before the first word (more than 0.2 s under 5 % of the line's level); keeps 0.08 s."""
    n = sr // 100; e = np.array([np.sqrt((y[i:i + n] ** 2).mean()) for i in range(0, max(1, len(y) - n), n)]); first = int(np.flatnonzero(e > .05 * e.max())[0]) if e.max() > 0 else 0
    return y[(first - 8) * n:] if first > 20 else y
def f0(x):
    f, _, _ = librosa.pyin(x, fmin=65, fmax=900, sr=16000, hop_length=256); f = f[~np.isnan(f)]
    return 12 * np.log2(np.median(f) / 100) if len(f) else 0
def inside(x):
    """How far the pitch moves inside one line, in semitones (10th to 90th percentile)."""
    f, v, _ = librosa.pyin(x, fmin=65, fmax=600, sr=16000, frame_length=1024, hop_length=320); f = f[v]
    return float(np.ptp(np.percentile(12 * np.log2(f / 100), [10, 90]))) if len(f) > 7 else 0.0
def save(who, names):
    """Reads production.json again (cutting takes minutes), sets only "wav" on this speaker's lines, replaces the file in one step."""
    path = film / 'production.json'; raw = path.read_bytes(); now = json.loads(raw.decode('utf8'))
    found = [((s['id'], k), l) for s in now['shots'] for k, l in enumerate(s.get('lines', []), 1) if l['who'] == who]
    if [key for key, _ in found] != list(names): sys.exit(f'{who}: the lines in production.json changed while cutting; run again')
    for key, l in found: l['wav'] = names[key]
    text = json.dumps(now, ensure_ascii=False, indent=1) + ('\n' if raw.endswith(b'\n') else '')
    tmp = path.with_name('production.json.tmp'); tmp.write_text(text, encoding='utf8', newline='\r\n' if b'\r\n' in raw else '\n'); os.replace(tmp, path)
for who, take in pairs:
    lines = [((s['id'], k), re.sub(r'[*|]', ' ', l.get('say', l['text']))) for s in prod['shots'] for k, l in enumerate(s.get('lines', []), 1) if l['who'] == who]
    if not lines: sys.exit(f'{who}: no lines in this film')
    label = [f'{i}-{k}' for (i, k), _ in lines]
    best = None
    for wav in sorted(D.glob(f'{take}_*.wav')):
        n = wav.stem.split('_')[-1]
        if who in use and use[who] != n: continue
        got = words(wav); want = [(i, norm(w)) for i, (_, t) in enumerate(lines) for w in t.split() if norm(w)]
        m = difflib.SequenceMatcher(None, [w for _, w in want], [g[2] for g in got], autojunk=False); hit = {a + k: b + k for a, b, z in m.get_matching_blocks() for k in range(z)}
        span = {}
        for a, b in hit.items(): i = want[a][0]; s = span.setdefault(i, [b, b]); s[0] = min(s[0], b); s[1] = max(s[1], b)
        right = len(hit) / len(want); miss = [want[a][1] for a in range(len(want)) if a not in hit]
        if len(span) < len(lines): print(f'{who} take {n}: rejected, line missing:', [lines[i][1] for i in range(len(lines)) if i not in span], f'| {wav}'); continue
        x, sr = sf.read(wav); cuts = [0]; k = int(.05 * sr); e = np.convolve(x ** 2, np.ones(k) / k, 'same')
        for i in range(len(lines) - 1):
            a, b = got[span[i][1]][1] - .1, got[span[i + 1][0]][0] + .05; a, b = int(a * sr), max(int(b * sr), int(a * sr) + k)
            q = e[a:b]; low = np.flatnonzero(q <= q.min() + 1e-7 + .02 * np.median(e)); cuts.append(a + int(low[len(low) // 2]))
        cuts.append(len(x)); parts = []
        for a, b in zip(cuts, cuts[1:]):
            y, _ = librosa.effects.trim(x[a:b], top_db=42, frame_length=1024, hop_length=256); y = onset(y, sr); pad = np.zeros(int(.03 * sr)); parts.append(np.concatenate([pad, y, pad]))
        lo = [librosa.resample(y.astype(np.float32), orig_sr=sr, target_sr=16000) for y in parts]
        same, worst = 1.0, 1.0  # one line only: nothing to compare with
        if len(lo) > 1: C, rest = table([emb(y) for y in lo]); same = float(np.median(C[np.triu_indices(len(C), 1)])); worst = min(rest)
        p = [f0(y) for y in lo]
        move = float(np.median([inside(y) for y in lo]))
        score = right * 3 + same + min(np.ptp(p), 14) / 28 + min(move, 12) / 12 + (0 if worst > .4 else -.3)
        key = (bool(worst > .4), right >= .95, score)  # same voice and right words come first; among takes that pass, livelier lines win
        measured = f'same voice {same:.2f} worst {worst:.2f}' if len(lo) > 1 else 'same voice not measurable (one line)'
        print(f"{who} take {n}: words {right:.0%} missed {miss} | {measured} | pitch range {np.ptp(p):.1f} st | inside a line {move:.1f} st | {len(x) / sr:.1f} s | score {score:.2f} | {wav}")
        print('    ' + ' '.join(f"{i}:{len(y) / sr:.1f}s/{v:.0f}st" for i, y, v in zip(label, parts, p)), flush=True)
        if best is None or key > best[0]: best = (key, n, parts, sr)
    if best is None: sys.exit(f'{who}: no usable take')
    (film / 'voice').mkdir(exist_ok=True)
    names = {key: f'voice/{i}.wav' for (key, _), i in zip(lines, label)}
    for name, y in zip(names.values(), best[2]): sf.write(film / name, librosa.resample(y, orig_sr=best[3], target_sr=24000) if best[3] != 24000 else y, 24000)
    save(who, names)
    how = 'by hand (--use)' if who in use else 'by measurement, not by ear: listen before accepting it'
    if not (best[0][0] and best[0][1]): how += '; WARNING: it fails the words or same-voice gate'
    print(f'{who} uses take {best[1]}, chosen {how}')
