"""Painted-documentary builder: old free pictures cut into layers, one narrator, a true story.

    uv run python .claude/skills/video-painted-documentary/scripts/docu.py plan|stills|video|check <folder> [--shot 07 --at 0,0.5] [--shots 01-06]

Pictures come from <folder>/art/ and are listed in production.json under "art".
"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'video-common' / 'scripts'))
import film_builder  # noqa: E402
import numpy as np  # noqa: E402
from sound import SR, _noise, _norm, _t, band, sweep  # noqa: E402

plan_shared, chunks_shared = film_builder.plan, film_builder.chunks


def chunks(line, words, start):
    """Adds to every word its own spoken time: the words are written while they are said."""
    caps, i = chunks_shared(line, words, start), 0
    total = sum(len(c['words']) for c in caps)
    for c in caps:
        for w in c['words']:
            w['said'] = start + words[min(len(words) - 1, round(i * len(words) / total))]['s']
            i += 1
    return caps


def plan(folder):
    p = plan_shared(folder)
    for s in p.shots:
        for c in p.captions:
            if s['start'] - .05 <= c['t0'] < s['start'] + s['dur']:
                for w in c['words']:
                    w['at'] = s['start'] + w['said']
    art = p.film['art']
    missing = [v['file'] for v in art.values() if not (folder / 'art' / v['file']).exists()]
    if missing:
        sys.exit(f'missing in {folder / "art"}: {", ".join(missing)}')
    (p.work / 'art').mkdir(exist_ok=True)
    for v in art.values():
        shutil.copy(folder / 'art' / v['file'], p.work / 'art')
    extra = {'art': art, 'captions': p.captions, **({'grade': p.film['grade']} if 'grade' in p.film else {})}
    with (p.work / 'production.js').open('a', encoding='utf-8') as f:
        f.write(';\nObject.assign(window.FILM, ' + json.dumps(extra, ensure_ascii=False) + ');')
    return p


def _hooves(d=1.6):
    x = np.zeros(int(d * SR))
    for i in range(int(d / .11)):
        k = int((i * .11 + (.03 if i % 2 else 0)) * SR)
        n = sweep(520 - 120 * (i % 3), 190, .07, .012) * np.exp(-_t(.07) * 55) + .4 * band(_noise(.07, 80 + i), 600, 3000) * np.exp(-_t(.07) * 80)
        x[k:k + len(n)] += n[: len(x) - k] * (.6 + .4 * (i % 2))
    return _norm(x * np.interp(_t(d), [0, d * .6, d], [.4, 1, .7]))


def _crowd(d=2.2):
    t = _t(d)
    x = sum(band(_noise(d, 90 + i), f, f * 1.5) * (1 + .8 * np.sin(2 * np.pi * r * t + i)) for i, (f, r) in enumerate([(280, 3.1), (520, 4.3), (900, 5.2), (1500, 3.7)]))
    return _norm(x * np.sin(np.pi * np.clip(t / d, 0, 1)) ** .6)


film_builder.sound.SFX.update({
    'hooves': _hooves, 'crowd': _crowd,
    'boom': lambda: _norm(sweep(95, 34, 1.1, .08) * np.exp(-_t(1.1) * 4.5) + .15 * band(_noise(1.1, 98), 60, 400) * np.exp(-_t(1.1) * 9)),
    'umbrella': lambda: _norm(band(_noise(.32, 95), 300, 4200) * np.exp(-((_t(.32) - .05) / .04) ** 2) + .8 * sweep(190, 70, .32, .05) * np.exp(-_t(.32) * 16)),
    'whack': lambda: _norm(band(_noise(.25, 96), 500, 5000) * np.exp(-_t(.25) * 60) + sweep(300, 90, .25, .02) * np.exp(-_t(.25) * 24)),
    'stamp': lambda: _norm(sweep(170, 60, .22, .03) * np.exp(-_t(.22) * 22) + .4 * band(_noise(.22, 97), 200, 1800) * np.exp(-_t(.22) * 50)),
})
rain_shared = film_builder.sound.rain
film_builder.sound.rain = lambda d: rain_shared(d + 2 / SR)  # mix can ask for one sample more
film_builder.plan, film_builder.chunks = plan, chunks
film_builder.ASSETS, film_builder.PAGE, film_builder.__doc__ = HERE.parents[1] / 'assets', 'docu.html', __doc__
film_builder.LIMITS = {'shot': (1.6, 4.2), 'pace': (1.7, 3.3), 'longest': 6.0, 'length': (35, 70)}

if __name__ == '__main__':
    film_builder.main()
