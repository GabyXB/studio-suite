"""Mood-film builder: one unbroken camera, a painted night, almost no words.

    uv run python .claude/skills/video-mood-film/scripts/mood.py plan|stills|video|check <folder> [--shot 07 --at 0,0.5] [--shots 01-06]

A "shot" here is only a stretch of the one take: there are no cuts.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'video-common' / 'scripts'))
import film_builder  # noqa: E402
import numpy as np  # noqa: E402
from sound import SR, _noise, _norm, _t, band, sweep  # noqa: E402

plan_shared = film_builder.plan


def plan(folder):
    p = plan_shared(folder)
    extra = {k: p.film[k] for k in ('world', 'camera', 'messages') if k in p.film}
    with (p.work / 'production.js').open('a', encoding='utf-8') as f:
        f.write(';\nObject.assign(window.FILM, ' + json.dumps(extra, ensure_ascii=False) + ');')
    return p


def _engine(d=17.6, near=3.3, seed=71):
    """A diesel engine that arrives, is loudest beside the camera, then idles down to a stop."""
    t = _t(d)
    f = 47 * np.interp(t, [0, d - 3, d], [1, 1, .55])
    ph = 2 * np.pi * np.cumsum(f) / SR
    hum = sum(np.sin(k * ph + k) / k ** .8 for k in (1, 2, 3, 4.03, 6.02)) * (1 + .25 * np.sin(ph / 2))
    road = band(_noise(d, seed), 120, 1400) * 6
    return _norm((hum + road * .5) * np.interp(t, [0, near - 1.2, near, near + 1.5, d - 1, d], [.05, .4, 1, .5, .35, 0]))


def _hiss(d=.9):
    return _norm(band(_noise(d, 72), 1800, 9000) * np.minimum(1, _t(d) / .04) * np.exp(-_t(d) * 4.5))


def _away(d=6.0):
    t = _t(d)
    ph = 2 * np.pi * np.cumsum(np.interp(t, [0, 2, d], [30, 58, 46])) / SR
    x = sum(np.sin(k * ph) / k for k in (1, 2, 3, 4.03)) + band(_noise(d, 73), 120, 1200) * 2.5
    return _norm(x * np.interp(t, [0, .4, 1.6, d], [0, .8, 1, 0]))


def _ping():
    t = _t(.7)
    return _norm(sum(np.where(t > a, np.sin(2 * np.pi * f * (t - a)) * np.exp(-np.maximum(0, t - a) * 9), 0) for a, f in ((0, 880), (.09, 1318))))


film_builder.sound.SFX.update({
    'engine': _engine, 'hiss': _hiss, 'away': _away, 'ping': _ping,
    'sent': lambda: _norm(sweep(520, 940, .14, .05) * np.exp(-_t(.14) * 18)),
    'switch': lambda: _norm(band(_noise(.09, 74), 900, 7000) * np.exp(-_t(.09) * 90) + .6 * sweep(420, 180, .09, .01) * np.exp(-_t(.09) * 60)),
    'curtain': lambda: _norm(band(_noise(.4, 75), 1500, 7000) * np.sin(np.pi * _t(.4) / .4) ** 2),
})
rain_shared = film_builder.sound.rain
film_builder.sound.rain = lambda d: rain_shared(d + 2 / SR)  # mix can ask for one sample more
film_builder.plan, film_builder.ASSETS, film_builder.PAGE, film_builder.__doc__ = plan, HERE.parents[1] / 'assets', 'mood.html', __doc__
film_builder.LIMITS = {'shot': (1.5, 6.0), 'pace': (0, 1.5), 'longest': 6.0, 'length': (25, 45)}

if __name__ == '__main__':
    film_builder.main()
