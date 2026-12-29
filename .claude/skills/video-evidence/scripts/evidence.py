"""Style S4, "did X cause this?": a question, then the evidence, one diagram for each sentence.

    uv run python .claude/skills/video-evidence/scripts/evidence.py plan|stills|video|check <folder>

The voice is written in the data ("lines"). Nothing is spoken here: the words set the timing and are
shown as captions. A line that already has a recorded "wav" is used. Every diagram that states a
number names its source.
"""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "video-styles-common" / "scripts"))
import style_kit  # noqa: E402

KINDS = ("question", "number", "bars", "timeline", "chain", "list", "globe", "verdict")


def rules(film: dict) -> list[str]:
    shots, wrong = film["shots"], []
    sources = film.get("sources", {})
    for s in shots:
        name, d = s["id"], s.get("diagram") or {}
        if len(s.get("lines", [])) != 1:
            wrong.append(f"{name}: exactly one sentence")
            continue
        if d.get("kind") not in KINDS:
            wrong.append(f"{name}: diagram.kind must be one of {', '.join(KINDS)}")
        said = s["lines"][0]["text"] + " " + str(d)
        if re.search(r"\d", said) and s.get("source") not in sources:
            wrong.append(f"{name}: it states a number, so it needs a source from \"sources\"")
    kinds = [(s.get("diagram") or {}).get("kind") for s in shots]
    if kinds[0] != "question":
        wrong.append("the first shot is the question")
    if "verdict" not in kinds[-3:]:
        wrong.append("one of the last three shots is the verdict")
    return wrong


STYLE = style_kit.Style(
    "S4",
    HERE.parents[1],
    "evidence.html",
    {"shot": (4.0, 7.0), "pace": (1.4, 2.6), "longest": 9.0, "length": (150, 210)},
    rules,
    __doc__,
)

if __name__ == "__main__":
    STYLE.main()
