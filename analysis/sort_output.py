"""Our films, newest first, into output/1-filme/; references by type and rank into references/_pe-tipuri/. Hard links: no extra disk space.

Run again after every new film or ranking change: python3 -X utf8 analysis/sort_output.py
"""
import contextlib
import io
import json
import os
import re
import unicodedata
from pathlib import Path

with contextlib.redirect_stdout(io.StringIO()):
    from ranking import R, T, avg, build, order, rank, tot

OURS, REFS = Path('output/1-filme'), Path('references/_pe-tipuri')
files = {v['id']: v['file'] for v in json.loads(Path('analysis/inventory.json').read_text(encoding='utf-8'))}

NAMES = {'v13': 'editare cu Claude, efecte numite si aratate', 'v16': 'reclama de 9 secunde', 'v14': '17 efecte cu lista', 'v09': 'comparatie rapida cu vorbitor'}


def slug(text, n=48):
    s = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')[:n].rstrip('-')


def put(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    os.link(src, dst)


for old in [*OURS.glob('*.mp4'), *REFS.glob('*/*.mp4')]:  # only links made here; the original keeps the data
    if old.stat().st_nlink > 1: old.unlink()

md = ['# Videouri sortate', '', 'Generat de `analysis/sort_output.py`. Fișierele sunt legături către originale: nu ocupă spațiu în plus.', '', '## 1. Generate de noi (01 = cel mai nou)', '']
found = sorted([*Path('.claude/skills').glob('video-*/examples/*/final.mp4'), *Path('videos').glob('*/final.mp4')], key=lambda f: -f.stat().st_mtime)
seen = set()
for f in found:
    if f.parent.name.startswith('_'): continue  # a test, not a film
    skill = next((p for p in f.parts if p.startswith('video-')), None)
    note = f.parent / 'type.txt'  # films in videos/ may name their type here
    kind = skill[6:] if skill else note.read_text(encoding='utf-8').strip() if note.exists() else 'pet-confession'
    if f.parent.name in seen: continue  # working copy of a film already listed
    seen.add(f.parent.name)
    name = f'{len(seen):02}_{f.parent.name}_{kind}.mp4'  # 01 = newest
    put(f, OURS / name)
    md.append(f'- `output/1-filme/{name}`')
md += ['', '## 2. Referințe, pe tip și clasament', '', 'Prag: S 85+, A 70+, B 55+, C sub 55. Tipurile sunt în ordinea construirii.']
for i, kind in enumerate(build, 1):
    folder = f'{i:02}-{kind}'
    md += ['', f'### {folder} · media {avg(kind):.0f}', '', T[kind][0] + '.', '', '| Loc | Notă | Video | Loc general | De ce |', '|---|---|---|---|---|']
    for j, k in enumerate([k for k in order if R[k][6] == kind], 1):
        title = Path(f'analysis/referinte/{k}/analysis.md').read_text(encoding='utf-8').splitlines()[0].split(':', 1)[-1]
        title = NAMES.get(k) or re.sub(rf'^\W*{k}\W*', '', title)
        name = f'{j:02}_{rank(tot[k])}{tot[k]}_{k}_{slug(title)}.mp4'
        put(files[k], REFS / folder / name)
        md.append(f'| {j} | **{tot[k]} {rank(tot[k])}** | `{name}` | {order.index(k) + 1} | {R[k][8]} |')
(REFS / 'CLASAMENT.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
print(len(seen), 'generated,', len(R), 'references')
