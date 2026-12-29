"""Style S2, "build it step by step": one simple 3D model; each fix brings the next problem.

    uv run python .claude/skills/video-step-build/scripts/step-build.py plan|stills|video|check <folder>

The voice is written in the data ("lines"). Nothing is spoken here: the words set the timing and are
shown as captions. A line that already has a recorded "wav" is used.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "video-styles-common" / "scripts"))
import style_kit  # noqa: E402

SHAPES = ("box", "beam", "cyl", "nose", "arch", "cable", "boat")
BADGES = ("", "Problem", "Fix")


def rules(film: dict) -> list[str]:
    wrong = [] if film.get("title") else ["title is needed"]
    parts = {p.get("id"): p for p in film.get("parts", [])}
    if not parts or len(parts) != len(film.get("parts", [])) or None in parts:
        wrong.append("parts need their own ids")
    wrong += [
        f"part {i}: unknown shape" for i, p in parts.items() if p.get("shape") not in SHAPES
    ]
    built: set[str] = set()
    for s in film["shots"]:
        name = s["id"]
        if len(s.get("lines", [])) != 1:
            wrong.append(f"{name}: exactly one line")
        if len(s.get("cam", [])) != 4:
            wrong.append(f"{name}: cam is [azimuth, elevation, distance, look height]")
        if s.get("badge", "") not in BADGES:
            wrong.append(f"{name}: badge is Problem or Fix")
        for key in ("add", "remove", "wobble", "sag"):
            for i in s.get(key, []):
                if i not in parts:
                    wrong.append(f'{name}: {key} names unknown part "{i}"')
        wrong += [f"{name}: removes {i} before it is built" for i in s.get("remove", [])
                  if i not in built]
        built = (built | set(s.get("add", []))) - set(s.get("remove", []))
    problems = [s.get("badge") for s in film["shots"]]
    if problems.count("Problem") < 4 or problems.count("Fix") < 4:
        wrong.append("the style is a chain: at least 4 Problem shots and 4 Fix shots")
    return wrong


STYLE = style_kit.Style(
    "S2",
    HERE.parents[1],
    "build.html",
    {"shot": (3.0, 6.5), "pace": (1.2, 2.6), "longest": 7.5, "length": (65, 100)},
    rules,
    __doc__,
)

if __name__ == "__main__":
    STYLE.main()
