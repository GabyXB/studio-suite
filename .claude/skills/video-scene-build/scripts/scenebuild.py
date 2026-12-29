"""Scene-build builder. Same commands as the pet package, whose builder it reuses:

    uv run python .claude/skills/video-scene-build/scripts/scenebuild.py plan|stills|video|check <folder> [--shot 07 --at 0,0.5] [--shots 01-06]
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'video-common' / 'scripts'))
import film_builder  # noqa: E402
from sound import SR, _noise, _norm, _t, band, sweep  # noqa: E402

FILM_KEYS = ('scene', 'recap')  # film-wide fields of production.json that the page needs
plan_pet = film_builder.plan


def plan(folder):
    p = plan_pet(folder)
    extra = {k: p.film[k] for k in FILM_KEYS if k in p.film}
    with (p.work / 'production.js').open('a', encoding='utf-8') as f:
        f.write(';\nObject.assign(window.FILM, ' + json.dumps(extra) + ');')
    if (own := folder / 'scene.js').exists():  # a place made for this film: `name(root) { ... },` goes into SCENES of this film's copy of the page
        page = p.work / 'index.html'
        head, mark, tail = page.read_text(encoding='utf-8').partition('// ---------------------------------------------------------------- sky, sea, rain, beam')
        cut = head.rindex('};')
        page.write_text(head[:cut] + own.read_text(encoding='utf-8') + head[cut:] + mark + tail, encoding='utf-8')
    return p


def _bell(midi, d=1.3):
    """Music-box note."""
    t, f = _t(d), 440 * 2 ** ((midi - 69) / 12)
    parts = [(1, 1, 3.2), (2.0, .35, 5), (3.01, .18, 8), (5.4, .06, 14)]
    return sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * dec) for k, a, dec in parts) * np.minimum(1, t / .002)


def music(seconds, bpm=84):
    """Slow sea waltz in A minor over a low drone; loops with the picture."""
    out, beat = np.zeros(int((seconds + 2) * SR)), 60 / bpm
    bars = [(45, 69, 72, 76), (41, 69, 72, 77), (43, 67, 71, 74), (40, 68, 71, 76)]
    for i in range(int(seconds / beat)):
        bass, *top = bars[(i // 3) % 4]
        x = _bell(bass, 1.6) * 1.1 if i % 3 == 0 else _bell(top[(i % 3 + (i // 12)) % 3]) * .45
        a = int(i * beat * SR)
        out[a:a + len(x)] += x[: len(out) - a]
    t = _t(seconds)
    drone = sum(np.sin(2 * np.pi * f * t) for f in (55, 82.5, 110.3)) * .09 * (1 + .4 * np.sin(2 * np.pi * t / 7))
    return _norm(out[: len(t)] + drone, .75)


def _thunder():
    d = 2.6
    crack = band(_noise(d, 61), 300, 5000) * np.exp(-_t(d) * 14)
    roll = band(_noise(d, 62), 25, 180) * np.exp(-_t(d) * 1.4) * (1 + .7 * np.sin(2 * np.pi * 3.1 * _t(d)))
    return _norm(crack * .5 + roll * 2.2)


def _whale():
    d = 2.4
    t = _t(d)
    f = 92 + 58 * np.sin(np.pi * t / d) ** 2 + 4 * np.sin(2 * np.pi * 5 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return _norm((np.sin(ph) + .45 * np.sin(2 * ph) + .2 * np.sin(3 * ph)) * np.sin(np.pi * t / d) ** .7)


def _wipe():
    d = .45
    return _norm(band(_noise(d, 63), 700, 6000) * np.sin(np.pi * _t(d) / d) ** 2)


SCALE = [57, 60, 62, 64, 67, 69, 72, 74, 76, 81]  # one note per step, rising: the lamps on the card light on them
film_builder.sound.SFX.update({f'note{i + 1}': (lambda m=m: _norm(_bell(m + 12))) for i, m in enumerate(SCALE)})
film_builder.sound.SFX.update({
    'thunder': _thunder, 'whale': _whale, 'wipe': _wipe,
    'splash': lambda: _norm(band(_noise(1.8, 64), 250, 4200) * np.minimum(1, _t(1.8) / .12) * np.exp(-_t(1.8) * 2.2)),
    'boom': lambda: _norm(sweep(95, 32, 1.4, .2) * np.exp(-_t(1.4) * 2.6)),
})
rain_pet = film_builder.sound.rain
film_builder.sound.rain = lambda d: rain_pet(d + 2 / SR)  # film_builder.mix can ask for one sample more than rain() returns
film_builder.sound.music = music
film_builder.plan, film_builder.ASSETS, film_builder.PAGE, film_builder.__doc__ = plan, HERE.parents[1] / 'assets', 'scene.html', __doc__
film_builder.LIMITS = {'shot': (1.8, 4.0), 'pace': (1.7, 3.1), 'longest': 4.5}

if __name__ == '__main__':
    film_builder.main()
