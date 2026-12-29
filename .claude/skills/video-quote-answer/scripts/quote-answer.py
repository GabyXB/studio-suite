"""Style S3, "quote, then the answer": one line in quotation marks, one cut on the music. No voice.

    uv run python .claude/skills/video-quote-answer/scripts/quote-answer.py plan|stills|video|check <folder>
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "video-styles-common" / "scripts"))
import style_kit  # noqa: E402

ART = ("couch", "clock", "none")


def rules(film: dict) -> list[str]:
    shots, wrong = film["shots"], []
    if [s.get("part") for s in shots] != ["quote", "answer"]:
        return ["exactly two shots: part quote, then part answer"]
    bpm = film.get("tune", {}).get("bpm")
    if not bpm:
        return ['"tune" with a bpm is needed: the cut falls on a beat']
    for s in shots:
        if s.get("lines"):
            wrong.append("this style has no voice: no lines")
        if not 1 <= len(s.get("say", "").split()) <= 18:
            wrong.append(f"{s['id']}: 1 to 18 words")
        if s.get("art", "none") not in ART:
            wrong.append(f"{s['id']}: art must be one of {', '.join(ART)}")
    beats = shots[0].get("dur", 0) * bpm / 60
    if abs(beats - round(beats)) * 60 / bpm > 1 / 30:
        wrong.append(f"01: dur must be a whole number of beats at {bpm} bpm, so the cut is on one")
    return wrong


def pictures(film: dict) -> bool:
    return any(s.get("art", "none") != "none" for s in film["shots"])


STYLE = style_kit.Style(
    "S3",
    HERE.parents[1],
    "quote.html",
    {"shot": (3.0, 6.0), "pace": (0, 0.1), "longest": 6.0, "length": (7, 11)},
    rules,
    __doc__,
    pictures,
)

if __name__ == "__main__":
    STYLE.main()
