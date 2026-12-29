"""Advert builder: production.json -> timeline, stills, film, one film per opening. Reuses the shared film builder. Run from the project root:

    uv run python .claude/skills/video-ad/scripts/ad.py plan|stills|video|check <folder> [--hook a|b|...|all] [--shot 03 --at 0,0.5] [--shots 01-03]

production.json holds every opening: a shot with "hook": "b" is used only in version b, a shot without "hook" in all of them.
The version is built in <folder>/build/hook-<x>/ and the film is copied to <folder>/final-<x>.mp4; hook a is also <folder>/final.mp4.
check also reads claims.md: every number that is said or shown needs a row there.
"""
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'video-common' / 'scripts'))
import film_builder  # noqa: E402

sound = film_builder.sound
SR = sound.SR
PROFILES = {'ad15': {'length': (13, 18), 'shot': (1.2, 3.2), 'pace': (1.4, 2.8), 'longest': 4.6}, 'ad20': {'length': (18, 24), 'shot': (1.4, 3.4), 'pace': (1.4, 2.8), 'longest': 4.6}, 'ad30': {'length': (26, 33), 'shot': (1.4, 3.6), 'pace': (1.4, 2.8), 'longest': 5}}
NUMBERS = ('two three four five six seven eight nine ten eleven twelve twenty thirty forty fifty sixty hundred thousand million half double twice '
           # Romanian; "nouă" is left out because it also means "new", as "one" is in English
           'doi două trei patru cinci șase șapte opt zece unsprezece doisprezece douăsprezece treisprezece paisprezece cincisprezece '
           'douăzeci treizeci patruzeci cincizeci șaizeci șaptezeci optzeci nouăzeci sută sute mie mii milion milioane jumătate dublu dublă').split()
film_builder.TIME_KEYS |= {'press', 'hit'}
SHOTS = []  # the timeline of the film being built, for the music


# ---------- sound: a crowd that sings, and a dark pulse that drops on the product ----------
def _env(d, k): return np.exp(-sound._t(d) * k)


def _roar(d, seed=50):
    slow = np.interp(np.arange(int(d * SR)), np.linspace(0, d * SR, 24), np.random.default_rng(seed).uniform(.6, 1, 24))
    return sound._norm((sound.band(sound._noise(d, seed), 380, 1500) + .5 * sound.band(sound._noise(d, seed + 1), 1500, 4200)) * slow)


sound.SFX.update({
    'roar': lambda: _roar(2.6) * np.minimum(1, sound._t(2.6) / .05) * np.minimum(1, (2.6 - sound._t(2.6)) / 1.1),
    'boom': lambda: sound._norm(sound.sweep(130, 34, .9, .05) * _env(.9, 4.5) + .25 * sound.band(sound._noise(.9, 51), 60, 1400) * _env(.9, 18)),
    'suck': lambda: sound._norm(sound.band(sound._noise(.7, 52), 300, 5200) * (sound._t(.7) / .7) ** 3.2),
    'beep': lambda: sound._norm(np.sin(2 * np.pi * 1320 * sound._t(.07)) * np.minimum(1, sound._t(.07) / .004) * _env(.07, 30)),
    'lock': lambda: sound._norm(np.concatenate([sound.SFX['beep'](), np.zeros(int(.035 * SR)), np.sin(2 * np.pi * 1980 * sound._t(.16)) * _env(.16, 16)])),
    'cut': lambda: sound._norm(sound.band(sound._noise(.1, 53), 2200, 9000) * _env(.1, 55) + .5 * sound.sweep(900, 300, .1, .02) * _env(.1, 45)),
    'press': lambda: sound._norm(sound.sweep(300, 90, .14, .02) * _env(.14, 30) + .5 * sound.band(sound._noise(.14, 54), 1500, 6000) * _env(.14, 120)),
    'count': lambda: sound._norm(sum(np.pad(sound.SFX['tick'](), (int(a * SR), int((.8 - a) * SR)))[: int(.84 * SR)] for a in .8 * (np.arange(14) / 14) ** 1.6)),
})
hz = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731


def choir(m, d, seed):
    """Forty people singing "oh" on one note: detuned, not quite together."""
    r, t, out = np.random.default_rng(seed), sound._t(d), np.zeros(int(d * SR))
    for _ in range(40):
        f, late = hz(m + r.choice([0, 0, -12, -12])) * 2 ** (r.normal(0, .17) / 12), r.uniform(0, .07)
        phase = 2 * np.pi * (f * t + .012 * f / 5 * np.sin(2 * np.pi * r.uniform(4.4, 5.8) * t + r.uniform(0, 6))) + r.uniform(0, 6)
        env = np.clip((t - late) / .09, 0, 1) * np.clip((d - t) / .16, 0, 1)
        out += sum(np.sin(k * phase) / k * np.exp(-((f * k - 520) / 420) ** 2) for k in range(1, 7)) * env
    return sound._norm(out)


def bass(m, d): t = sound._t(d); return sound._norm(sound.band(2 * ((hz(m) * t) % 1) - 1, 70, 1100) * np.minimum(1, t / .01) * np.minimum(1, (d - t) / .04))


def pad(m, d): t = sound._t(d); return sum(np.sin(2 * np.pi * hz(m) * k * (1 + c) * t) / k ** 1.7 for k in (1, 2, 3, 4) for c in (-.003, .003)) * np.minimum(1, t / .2) * np.minimum(1, (d - t) / .2) * .2


TUNE = [[(0, 1.5, 69), (1.5, .5, 72), (2, 1.8, 76)], [(0, 1.5, 74), (1.5, .5, 72), (2, 1.8, 69)], [(0, 1.5, 67), (1.5, .5, 72), (2, 1.8, 76)], [(0, 1, 74), (1, 1, 71), (2, 1.8, 67)]]
CHORDS = [(45, (60, 64, 69)), (41, (60, 65, 69)), (48, (60, 64, 67)), (43, (59, 62, 67))]
BEDS = ('crowd', 'far', 'search', 'drop', 'end', 'off')


# (semitones, bpm, first bar, arpeggio direction) over the same recipe. The first is what every film made before 29 Dec 2026 has.
ORIGINAL = (0, 100, 0, 1)
VARIANTS = ((-3, 92, 1, -1), (2, 108, 2, 1), (-5, 104, 3, -1), (4, 96, 0, -1), (-2, 112, 1, 1), (3, 88, 2, -1))
VARIANT = ORIGINAL  # set by plan() for the film being built


def variant(folder):
    """A film's own version of the bed: none of the last 3 ads had it. All hooks of a film share it."""
    film = film_builder.rules.root(folder)
    if film_builder.rules.old(film): return ORIGINAL
    saved = film / 'build' / 'ad-tune.json'
    if saved.exists(): return VARIANTS[json.loads(saved.read_text(encoding='utf-8'))['variant']]
    others = sorted((f for f in film.parent.glob('*/build/ad-tune.json') if f != saved), key=lambda f: f.stat().st_mtime, reverse=True)
    recent = [json.loads(f.read_text(encoding='utf-8'))['variant'] for f in others[:3]]
    free = [i for i in range(len(VARIANTS)) if i not in recent]
    pick = free[hashlib.sha256(film.name.encode('utf-8')).digest()[0] % len(free)]
    saved.parent.mkdir(parents=True, exist_ok=True)
    saved.write_text(json.dumps({'variant': pick}), encoding='utf-8')
    return VARIANTS[pick]


def music(seconds, bpm=None):
    """The bed follows "bed" on each shot; bars are counted from the shot's "drop" so that the beat lands on the product."""
    key, tempo, turn, step = VARIANT
    out, beat = np.zeros(int((seconds + 6) * SR)), 60 / (bpm or tempo)
    now, spans = 'crowd', []
    for s in SHOTS:
        now = s.get('bed', now)
        if now not in BEDS: sys.exit(f'{s["id"]}: unknown bed "{now}"; use {", ".join(BEDS)}')
        spans.append((s['start'], now))
    drop = next((s['start'] + s['drop']['t'] for s in SHOTS if 'drop' in s), 0)
    at = lambda t: 'drop' if now_is(t) == 'search' and t >= drop - .02 else now_is(t)  # noqa: E731
    now_is = lambda t: next((b for a, b in reversed(spans) if a <= t + 1e-6), spans[0][1])  # noqa: E731

    def add(t, x, g):
        a = int(t * SR)
        if a < 0: x, a = x[-a:], 0
        if a < len(out): out[a:a + len(x)] += x[: len(out) - a] * g
    kick, hat = sound._norm(sound.sweep(190, 52, .3, .035) * _env(.3, 11) + .3 * sound.band(sound._noise(.3, 56), 900, 5000) * _env(.3, 130)), sound.band(sound._noise(.05, 55), 5000, 14000) * _env(.05, 90)
    first = -int(np.ceil(drop / (4 * beat)))
    for b in range(first, int((seconds - drop) / (4 * beat)) + 1):
        bar = (b + turn) % 4
        t0, (root, chord) = drop + b * 4 * beat, CHORDS[bar]
        root, chord = root + key, [m + key for m in chord]
        for off, d, m in TUNE[bar]:
            t = t0 + off * beat; mood = at(t)
            level = {'crowd': .55, 'far': .1, 'end': .6}.get(mood, 0)
            if level and t < seconds: add(t, choir(m + key, d * beat + .1, 100 + b * 10 + int(off * 2)), level)
        for i in range(4):
            t = t0 + i * beat; mood = at(t)
            if t < -beat or t > seconds: continue
            if mood in ('drop', 'end'):
                add(t, kick, .5); add(t + beat / 2, hat, .5); add(t + beat / 4, hat, .2); add(t + beat * 3 / 4, hat, .2)
                for k in (.5, .75): add(t + k * beat, bass(root - 12, beat * .24), .34)
                add(t, bass(root - 12, beat * .2), .2); [add(t + beat * .5, pad(m, beat * .5), .5) for m in chord]
                for k in range(4): add(t + k * beat / 4, sound._pluck(chord[(step * (i * 4 + k)) % 3] + 12 * (1 + (i + k) % 2)), .2 if mood == 'drop' else .1)
            elif mood == 'crowd': add(t, kick, .4); add(t, bass(root - 12, beat * .9), .2)
            elif mood == 'far': add(t, sound.band(kick, 20, 120), .35)
            elif mood == 'search': [add(t + k * beat / 4, hat, .25 + .1 * k) for k in range(4)]; add(t, bass(root - 12, beat * .15), .18)
    out = out[: int(seconds * SR)]
    fade = int(.35 * SR); out[-fade:] *= np.linspace(1, 0, fade)
    return (.95 * np.tanh(out / (np.percentile(np.abs(out), 99.5) + 1e-9) * .8)).astype(np.float32)


# ---------- versions ----------
base_plan, base_video, base_check, base_mix = film_builder.plan, film_builder.video, film_builder.check, film_builder.mix


def version(folder, hook):
    """The one film for this opening, written to build/hook-<x>/production.json with absolute paths to the recorded voice."""
    film = json.loads((folder / 'production.json').read_text(encoding='utf-8'))
    film['shots'] = [s for s in film['shots'] if s.get('hook') in (None, hook)]
    for line in (x for s in film['shots'] for x in s.get('lines', []) if x.get('wav')): line['wav'] = (folder / line['wav']).resolve().as_posix()
    out = folder / 'build' / f'hook-{hook}'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'production.json').write_text(json.dumps(film, ensure_ascii=False, indent=1), encoding='utf-8')
    return out


def plan(out):
    global VARIANT
    VARIANT = variant(out)
    folder, profile = out.parents[1], json.loads((out / 'production.json').read_text(encoding='utf-8')).get('profile', 'ad15')
    if profile not in PROFILES: sys.exit(f'unknown profile "{profile}"; use {", ".join(PROFILES)}')
    film_builder.LIMITS = PROFILES[profile]
    p = base_plan(out)
    for f in film_builder.ASSETS.glob('*.woff2'): shutil.copy(f, p.work / 'fonts')
    if (folder / 'assets').exists():
        (p.work / 'media').mkdir(exist_ok=True)
        for f in {e['src'] for s in p.shots for e in s.get('els', []) if e.get('src')}: shutil.copy(folder / 'assets' / f, p.work / 'media')
    SHOTS[:] = p.shots
    return p


def video(p, out, only):
    base_video(p, out, only)
    if only: return
    folder, hook = out.parents[1], out.name[5:]
    shutil.copy(out / 'final.mp4', folder / f'final-{hook}.mp4'); print(folder / f'final-{hook}.mp4')
    if hook == 'a': (folder / 'final.mp4').unlink(missing_ok=True); shutil.copy(out / 'final.mp4', folder / 'final.mp4')


def check(p, out):
    folder, bad = out.parents[1], False
    said = ' '.join(x['text'] for s in p.film['shots'] for x in s.get('lines', []))
    shown = ' '.join(str(e.get('text', e.get('b', ''))) for s in p.film['shots'] for e in [*s.get('els', []), *[t for e in s.get('els', []) for t in [*e.get('behind', []), e.get('caption', {})]]])
    found = sorted({w for w in re.findall(r"\d[\d.,]*|[^\W\d_]+", f'{said} {shown}'.lower().replace('*', '')) if w[0].isdigit() or w in NUMBERS})
    claims = (folder / 'claims.md').read_text(encoding='utf-8') if (folder / 'claims.md').exists() else ''
    missing = [w for w in found if not re.search(rf'(?<!\w){re.escape(w)}(?!\w)', claims.lower())]
    name = p.film.get('product', '')
    first = min((c['t0'] for c in _words(p) if name.lower() in c['w'].lower()), default=1e9) if name else 1e9
    tests = [('every number has a row in claims.md', bool(claims) and not missing, ', '.join(missing) or ', '.join(found)), ('product is named by 45% of the film', first <= .45 * p.seconds, f'{name} at {first:.1f} s')]
    for n, ok, seen in tests: print('OK  ' if ok else 'FAIL', n, seen); bad |= not ok
    for row in claims.splitlines():
        if 'DE CONFIRMAT' in row: print('ASK ', row.strip(' |')[:160])
    base_check(p, out)
    if bad: sys.exit(1)


def _words(p):
    for s in p.film['shots']:
        start = next(q['start'] for q in p.shots if q['id'] == s['id'])
        for line in s.get('lines', []):
            for w in line['text'].split(): yield {'w': w, 't0': start}


film_builder.plan, film_builder.video, film_builder.check = plan, video, check
film_builder.ASSETS, film_builder.PAGE, film_builder.__doc__ = HERE.parents[1] / 'assets', 'ad.html', __doc__
sound.music = music

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    args, hook = sys.argv[1:], 'a'
    if '--hook' in args: i = args.index('--hook'); hook = args[i + 1]; del args[i:i + 2]
    if len(args) < 2 or args[1].startswith('-'): film_builder.main(); sys.exit()
    folder = Path(args[1])
    every = sorted({s['hook'] for s in json.loads((folder / 'production.json').read_text(encoding='utf-8'))['shots'] if s.get('hook')}) or ['a']
    if hook != 'all' and hook not in every: sys.exit(f'no opening "{hook}"; this advert has {", ".join(every)}')
    failed = []
    for one in every if hook == 'all' else [hook]:
        if hook == 'all': print(f'== opening {one}')
        out = version(folder, one)
        sys.argv[1:] = [args[0], str(out), *args[2:]]
        try: film_builder.main()
        except SystemExit as e:
            if hook != 'all' or args[0] != 'check': raise
            failed += [one] if e.code else []
        if args[0] == 'stills' and one == every[0] and (sheet := out / 'build' / 'stills.jpg').exists(): shutil.copy(sheet, folder / 'build' / 'stills.jpg')
    if failed: sys.exit(f'check failed for: {", ".join(failed)}')
