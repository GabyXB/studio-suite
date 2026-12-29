"""Paper-collage builder.

    uv run python .claude/skills/video-paper-collage/scripts/collage.py plan|stills|video|check <folder>
        [--shot 07 --at 0,0.5]

A line with "wav" uses that file. A line without one is silent, with placeholder timing.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'video-common' / 'scripts'))
import film_builder  # noqa: E402

real_say = film_builder.say


def say(line, who, folder):
    if line.get('wav'):
        return real_say(line, who, folder)
    words = line.get('say', line['text']).replace('*', '').replace('|', ' ').split()
    secs = (len(words) / 3 + .6) / line.get('speed', who.get('speed', 1.0))
    step = (secs - .2) / len(words)
    times = [{'w': w, 's': .05 + i * step, 'e': .05 + (i + 1) * step} for i, w in enumerate(words)]
    return np.zeros(round(secs * film_builder.sound.SR)), times


film_builder.say, film_builder.__doc__ = say, __doc__
film_builder.ASSETS, film_builder.PAGE = HERE.parents[1] / 'assets', 'collage.html'
film_builder.LIMITS = {'shot': (2.2, 4.4), 'pace': (1.0, 2.6), 'longest': 5.5, 'length': (30, 65)}

if __name__ == '__main__':
    film_builder.main()
