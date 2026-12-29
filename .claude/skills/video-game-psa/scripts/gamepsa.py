"""Game-PSA builder. Same commands and timing marks as the pet package, whose builder it reuses:

    uv run python .claude/skills/video-game-psa/scripts/gamepsa.py plan|stills|video|check <folder> [--shot 07 --at 0,0.5] [--shots 01-06]
"""
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'video-common' / 'scripts'))
import film_builder  # noqa: E402
import sound  # noqa: E402

SR = sound.SR


def chunks(line, words, start):
    """'Your mission:|the *last* bun.' -> captions; each word knows when it is spoken (the page lights it up)."""
    if not line['text'].strip(): return []  # spoken only: a card or title shows it
    parts, out, i = [p.split() for p in line['text'].split('|')], [], 0
    total = sum(map(len, parts))
    at = lambda j: words[min(len(words) - 1, round(j * len(words) / total))]  # noqa: E731
    for p in parts:
        first, key, ws = at(i)['s'] - .03, False, []
        for j, w in enumerate(p):
            key = key or w.startswith('*')
            ws.append({'w': w.replace('*', ''), 'key': key, 'd': round(max(0, at(i + j)['s'] - .03 - first), 3)})
            if re.search(r'\*\W*$', w): key = False
        out.append({'t0': start + first, 'end': start + words[max(0, min(len(words), round((i + len(p)) * len(words) / total)) - 1)]['e'], 'words': ws})
        i += len(p)
    return out


def _t(d): return np.arange(int(d * SR)) / SR


def _square(midi, d, decay=7.0, duty=.5):
    """A soft-edged pulse wave: the old-console voice."""
    t, f = _t(d), 440 * 2 ** ((midi - 69) / 12)
    x = sum(np.sin(np.pi * k * duty) * np.cos(2 * np.pi * f * k * t) / k for k in range(1, 12))
    return x * np.exp(-t * decay) * np.minimum(1, t / .004)


def _tune(notes, step, decay=7.0):
    x = np.zeros(int((step * len(notes) + .5) * SR))
    for i, m in enumerate(notes):
        y = _square(m, .45, decay); a = int(i * step * SR); x[a:a + len(y)] += y
    return sound._norm(x)


def march(seconds, bpm=126):
    """Mission march in D minor: pulse bass, off-beat stabs, snare on 2 and 4. Loops every four bars."""
    out, beat = np.zeros(int((seconds + 1) * SR)), 60 / bpm
    bass = [38, 38, 45, 38, 38, 38, 45, 41, 34, 34, 41, 34, 33, 33, 40, 45]
    stab = [62, 65, 58, 57]
    lead = {0: 74, 6: 77, 7: 76, 8: 74, 14: 69}
    snare = sound.band(sound._noise(.12, 31), 1500, 7000) * np.exp(-_t(.12) * 38)
    for i in range(int(seconds / beat)):
        hits = [(i * beat, _square(bass[i % 16], .3, 9), .9), ((i + .5) * beat, _square(stab[(i // 4) % 4], .14, 16, .25), .28)]
        if i % 2: hits.append((i * beat, snare, .55))
        if i % 16 in lead: hits.append((i * beat, _square(lead[i % 16], .5, 4, .25), .3))
        for at, x, g in hits:
            a = int(at * SR); out[a:a + len(x)] += x[: len(out) - a] * g
    return sound._norm(out[: int(seconds * SR)], .8)


sound.music = march
sound.SFX.update({
    'blip': lambda: _tune([81], .05, 26),
    'select': lambda: _tune([69, 76, 81], .06, 14),
    'alert': lambda: _tune([79, 73, 79, 73], .11, 9),
    'fanfare': lambda: _tune([62, 66, 69, 74, 74], .11, 5),
    'fail': lambda: _tune([62, 61, 60, 50], .2, 4),
    'count': lambda: _tune([88, 88, 88, 88, 88], .06, 40),
})

film_builder.chunks, film_builder.ASSETS, film_builder.PAGE, film_builder.__doc__ = chunks, HERE.parents[1] / 'assets', 'psa.html', __doc__
film_builder.LIMITS = {'shot': (1.3, 3.0), 'pace': (1.6, 3.0), 'longest': 3.8}

if __name__ == '__main__': film_builder.main()
