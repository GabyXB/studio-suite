# ruff: noqa: E501
"""Escalation-story builder. Same commands and timing marks as the pet package, whose builder it reuses:

    uv run python .claude/skills/video-escalation-story/scripts/escalation.py plan|stills|video|check <folder> [--shot 07 --at 0,0.5] [--shots 01-06]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'video-common' / 'scripts'))
import film_builder  # noqa: E402


def chunks(line, words, start):
    """'I told one|tiny *lie*' -> one caption slab per part; each word appears when it is spoken."""
    if not line['text'].strip():
        return []
    parts, out, i = [p.split() for p in line['text'].split('|')], [], 0
    total = sum(map(len, parts))
    at = lambda j: words[min(len(words) - 1, round(j * len(words) / total))]  # noqa: E731
    for p in parts:
        first, key, ws = at(i)['s'] - .03, False, []
        for j, w in enumerate(p):
            key = key or w.startswith('*')
            ws.append({'w': w.replace('*', ''), 'key': key, 'd': max(0, at(i + j)['s'] - .03 - first)})
            if re.search(r'\*\W*$', w):
                key = False
        last = words[max(0, min(len(words), round((i + len(p)) * len(words) / total)) - 1)]
        out.append({'t0': start + first, 'end': start + last['e'], 'words': ws, 'key': line.get('key', '#ff5a45')})
        i += len(p)
    return out


film_builder.chunks, film_builder.ASSETS, film_builder.PAGE, film_builder.__doc__ = chunks, HERE.parents[1] / 'assets', 'escalation.html', __doc__
film_builder.LIMITS = {'shot': (1.4, 2.6), 'pace': (1.5, 3.0), 'longest': 3.8}

if __name__ == '__main__':
    film_builder.main()
