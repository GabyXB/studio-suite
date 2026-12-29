"""What-if builder. Same commands and timing marks as the pet package, whose builder it reuses:

    uv run python .claude/skills/video-what-if/scripts/whatif.py plan|stills|video|check <folder> [--shot 07 --at 0,0.5] [--shots 01-06]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'video-common' / 'scripts'))
import film_builder  # noqa: E402


def chunks(line, words, start):
    """'If a snail|ate *paper*' -> captions whose words appear one by one; the key colour comes from the line's "key"."""
    if not line["text"].strip(): return []  # spoken only: a big title shows it
    parts, out, i = [p.split() for p in line['text'].split('|')], [], 0
    total = sum(map(len, parts))
    at = lambda j: words[min(len(words) - 1, round(j * len(words) / total))]  # noqa: E731
    for p in parts:
        first, key, ws = at(i)['s'] - .03, False, []
        for j, w in enumerate(p):
            key = key or w.startswith('*')
            ws.append({'w': w.replace('*', ''), 'key': key, 'd': max(0, at(i + j)['s'] - .03 - first)})
            if re.search(r'\*\W*$', w): key = False
        out.append({'t0': start + first, 'end': start + words[max(0, min(len(words), round((i + len(p)) * len(words) / total)) - 1)]['e'], 'words': ws, 'key': line.get('key', '#ffd43b')})
        i += len(p)
    return out


film_builder.chunks, film_builder.ASSETS, film_builder.PAGE, film_builder.__doc__ = chunks, HERE.parents[1] / 'assets', 'whatif.html', __doc__
film_builder.LIMITS = {'shot': (1.2, 2.6), 'pace': (1.8, 3.4), 'longest': 3.6}

if __name__ == '__main__': film_builder.main()
