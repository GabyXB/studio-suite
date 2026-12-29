"""Motion reel builder: production.json -> timeline, stills, film. Reuses the pet package builder. Run from the project root:

    uv run python .claude/skills/video-motion-reel/scripts/motion-reel.py plan|stills|video|check <folder> [--shot 07 --at 0,0.2,0.4] [--shots 01-06]

"voice": false in production.json makes a text-only film: the "lines" still set the timing, but nothing is spoken.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'video-common' / 'scripts'))
import film_builder  # noqa: E402

sound = film_builder.sound
SR = sound.SR
MIN_SIZE, SILENT_PACE = 64, 2.4  # px of the smallest text; words per second of a line nobody speaks


def _env(d, k): return np.exp(-sound._t(d) * k)


sound.SFX.update({
    'kick': lambda: sound._norm(sound.sweep(170, 46, .22, .03) * _env(.22, 16)),
    'click': lambda: sound._norm(sound.band(sound._noise(.03, 31), 1800, 7000) * _env(.03, 170)),
    'snap': lambda: sound._norm(sound.band(sound._noise(.09, 32), 900, 5000) * _env(.09, 60) + .5 * sound.sweep(520, 180, .09, .015) * _env(.09, 40)),
    'zip': lambda: sound._norm(sound.sweep(1500, 120, .3, .09) * sound._swell(.3, .25)),
    'blip': lambda: sound._norm(sound.sweep(380, 760, .11, .05) * sound._swell(.11, .2)),
    'roll': lambda: sound._norm(sound.band(sound._noise(.6, 33), 90, 700) * sound._swell(.6, .5) * (1 + .6 * np.sin(2 * np.pi * 11 * sound._t(.6)))),
})


def music(seconds, bpm=120):
    """Dry beat for type: kick on the beat, click off the beat, a plucked bass and a chord every bar."""
    out, beat = np.zeros(int((seconds + 1) * SR)), 60 / bpm
    kick, hat = sound.SFX['kick'](), sound.SFX['click']()
    bass, chords = [38, 38, 45, 41, 36, 36, 43, 41], [[62, 65, 69], [60, 65, 69], [60, 64, 67], [59, 62, 67]]
    for i in range(int(seconds / beat) + 1):
        notes = [(0, kick, .8 if i % 2 == 0 else .35), (.5, hat, .22), (0, sound._pluck(bass[i % 8]), .75), (.75, sound._pluck(bass[i % 8] + 12), .25)]
        if i % 4 == 2: notes += [(.5, sound._pluck(m), .18) for m in chords[(i // 4) % 4]]
        for off, x, g in notes:
            a = int((i + off) * beat * SR)
            if a < len(out): out[a:a + len(x)] += x[: len(out) - a] * g
    return sound._norm(out[: int(seconds * SR)], .8)


# (seconds as a share of the transition, sound, gain)
TRANSITION_SFX = {
    'morph': [(0, 'swish', .35), (.85, 'pop', .45)], 'take': [(0, 'snap', .6), (.9, 'thud', .6)],
    'flood': [(0, 'whoosh', .45), (.7, 'thud', .7)], 'through': [(0, 'whoosh', .55), (.9, 'kick', .8)],
    'squash': [(0, 'zip', .4), (.45, 'slam', .55)], 'shrink': [(0, 'swish', .45), (.95, 'snap', .6)],
    'roll': [(0, 'roll', .6), (.95, 'ding', .2)], 'flip': [(0, 'whoosh', .4), (.9, 'thud', .55)],
    'shatter': [(0, 'crunch', .35), (.55, 'riser', .2), (.93, 'kick', .8)],
}
silent = False
speak, plan_pet, check_pet = film_builder.say, film_builder.plan, film_builder.check


def say(line, who, folder):
    if not silent: return speak(line, who, folder)
    words = line.get('say', line['text']).replace('*', ' ').replace('|', ' ').split()
    step = 1 / line.get('pace', SILENT_PACE)
    return np.zeros(int(len(words) * step * SR)), [{'w': w, 's': i * step, 'e': (i + .9) * step} for i, w in enumerate(words)]


def hits(s):
    """A sound on every hit: the transition, every element that lands and every change of shape."""
    out = []
    for where, at0 in (('in', 0), ('out', None)):
        if tr := s.get(where):
            a = 0 if at0 == 0 else s['dur'] - tr['dur']
            out += [{'t': a + k * tr['dur'], 'name': n, 'gain': g} for k, n, g in TRANSITION_SFX.get(tr['type'], [])]
    for e in s['els']:
        en = e.get('enter') or {}
        if en.get('type') == 'slam': out.append({'t': en.get('t', 0) + .13, 'name': 'thud', 'gain': .6})
        if en.get('type') == 'drop': out.append({'t': en.get('t', 0) + .26, 'name': 'thud', 'gain': .55})
        if en.get('type') == 'pop': out.append({'t': en.get('t', 0), 'name': 'pop', 'gain': .4})
        if en.get('type') in ('rise', 'slide', 'flip', 'draw'): out.append({'t': en.get('t', 0), 'name': 'swish', 'gain': .2})
        if e.get('kind') == 'burst': out.append({'t': e['t'], 'name': 'snap', 'gain': .5})
        out += [{'t': m['t'], 'name': 'blip', 'gain': .35} for m in e.get('to', [])]
    return [h for h in out if h['t'] < s['dur']]


def plan(folder):
    global silent
    film = json.loads((folder / 'production.json').read_text(encoding='utf-8'))
    silent = film.get('voice') is False
    els = [e for s in film.get('shots', []) for e in s.get('els', [])]
    if silent and all(e.get('kind') in ('text', 'count') for e in els):
        film_builder.fail('only text and no voice: add shapes or a voice (the user: lame)')
    film_builder.LIMITS = {'shot': (1.2, 2.8), 'pace': (0, 9) if silent else (1.2, 3.0), 'longest': 3.8}
    p = plan_pet(folder)
    for s in p.shots:
        if s.get('auto_sfx', True): s['sfx'] = s.get('sfx', []) + hits(s)
    return p


def frame(path, n):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-vf', f'select=eq(n\\,{n}),scale=270:480,format=gray', '-frames:v', '1', '-f', 'rawvideo', '-'], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).astype(float)


def check(p, folder):
    small, short, outside = [], [], []
    for s in p.shots:
        for e in s['els']:
            if e.get('kind') not in ('text', 'count'): continue
            name = f"{s['id']} {e.get('text', 'count')!r}"
            longest = max(len(x.replace('*', '')) for x in e.get('text', '1234567').split('\n'))
            if min(e.get('size', 120), e.get('maxw', 860) / (.75 * longest)) < MIN_SIZE: small.append(name)
            if not 250 <= e.get('y', 960) <= 1520: outside.append(name)
            seen = (e.get('exit') or {}).get('t', s['dur']) - (e.get('enter') or {}).get('t', e.get('t', 0))
            if seen < max(.5, .2 * len(e.get('text', 'n').split())): short.append(f'{name} {seen:.2f} s')
    kinds = sorted({t['type'] for s in p.shots for t in (s.get('in'), s.get('out')) if t})
    need = p.film.get('min_transitions', 8)
    tests = [
        (f'text at least {MIN_SIZE} px', not small, '; '.join(small)), ('text between y 250 and 1520', not outside, '; '.join(outside)),
        ('text stays long enough to read', not short, '; '.join(short)), (f'at least {need} kinds of transition', len(kinds) >= need, ', '.join(kinds)),
    ]
    if p.shots[-1].get('out'):
        d = float(np.abs(frame(folder / 'final.mp4', 0) - frame(folder / 'final.mp4', p.frames - 1)).mean())
        tests.append(('last frame equals first (loop)', d < 2.5, f'mean difference {d:.2f}/255'))
    bad = False
    for name, ok, seen in tests: print('OK  ' if ok else 'FAIL', name, seen); bad |= not ok
    check_pet(p, folder)
    if bad: sys.exit(1)


film_builder.say, film_builder.plan, film_builder.check, film_builder.chunks = say, plan, check, lambda *a: []
film_builder.ASSETS, film_builder.PAGE, film_builder.__doc__ = HERE.parents[1] / 'assets', 'reel.html', __doc__
sound.music = music

if __name__ == '__main__': film_builder.main()
