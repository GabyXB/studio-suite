"""kinetic-speaker builder.

    uv run python .claude/skills/video-kinetic-speaker/scripts/kinetic.py plan|stills|video|check <folder> [--shot 07 --at 0,0.5]

A line without a "wav" gets placeholder word times estimated from its letters, so the page can be
laid out and judged before casting. When voices exist, give each line a "wav" (see film_builder.recorded).
"""

import re
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "video-common" / "scripts"))
import film_builder  # noqa: E402

_say, _plan, _main = film_builder.say, film_builder.plan, film_builder.main


def placeholder(line, who, folder):
    """Silence as long as the line would roughly take, with a time for every written word."""
    if line.get("wav"):
        return _say(line, who, folder)
    speed, words, t = line.get("speed", who.get("speed", 1.0)), [], 0.0
    for raw in re.sub(r"[*|]", " ", line["text"]).split():
        length = (0.13 + 0.052 * len(re.sub(r"\W", "", raw))) / speed
        words.append({"w": raw, "s": t, "e": t + length})
        t += length + (0.28 if re.search(r"[.?!]\W*$", raw) else 0.12 if raw.endswith(",") else 0.02)
    return np.zeros(int((words[-1]["e"] + 0.05) * film_builder.sound.SR)), words


def chunks(line, words, start):
    """Keeps a time for every word (offsets from the chunk start): the page drives mouth and big words from them."""
    parts, out, i = [p.split() for p in line["text"].split("|")], [], 0
    total = sum(map(len, parts))
    for part in parts:
        ws = [words[min(len(words) - 1, round((i + j) * len(words) / total))] for j in range(len(part))]
        t0 = ws[0]["s"]
        out.append(
            {
                "t0": start + t0,
                "end": start + ws[-1]["e"],
                "words": [{"w": w.strip("*"), "d": q["s"] - t0, "e": q["e"] - t0} for w, q in zip(part, ws, strict=True)],
            }
        )
        i += len(part)
    return out


def plan(folder):
    result = _plan(folder)
    for script in (HERE.parents[1] / "assets").glob("*.js"):
        shutil.copy(script, result.work)
    return result


def main():
    _main()


film_builder.say, film_builder.chunks, film_builder.plan = placeholder, chunks, plan
film_builder.ASSETS, film_builder.PAGE, film_builder.__doc__ = HERE.parents[1] / "assets", "kinetic.html", __doc__
film_builder.TIME_KEYS = film_builder.TIME_KEYS | {"still", "times", "box"}
film_builder.LIMITS = {"shot": (2.2, 4.6), "pace": (1.0, 2.6), "longest": 5.8, "length": (30, 65)}

if __name__ == "__main__":
    main()
