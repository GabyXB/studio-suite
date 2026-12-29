"""Style S5, "message thread": a dark chat, one message per shot, the joke is the last one.
Reaction faces under the thread, or a recorded voice.

    uv run python .claude/skills/video-chat-story/scripts/chat-story.py plan|stills|video|check <folder>
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "video-styles-common" / "scripts"))
import style_kit  # noqa: E402

SIDES = ("them", "me")
FACES = ("flat", "shock", "panic", "angry", "laugh")  # drawn by chat.html


def reading(shot: dict) -> float:
    """Seconds a message needs: the typing dots, a moment to notice it, then the words."""
    return shot.get("typing", 0) + 0.6 + 0.25 * len(shot.get("say", "").split())


def rules(film: dict) -> list[str]:
    shots, wrong = film["shots"], []
    if not film.get("chat", {}).get("name"):
        wrong.append("chat.name is needed")
    if not 5 <= len(shots) <= 12:
        wrong.append("5 to 12 messages")
    for s in shots:
        if "react" in s and s["react"] not in FACES:
            wrong.append(f"{s['id']}: react must be one of {', '.join(FACES)}")
        if s.get("side") not in SIDES:
            wrong.append(f'{s["id"]}: side must be "them" or "me"')
        if not 1 <= len(s.get("say", "").split()) <= 14:
            wrong.append(f"{s['id']}: 1 to 14 words")
        if s.get("dur", 0) < reading(s) - 1e-6:
            wrong.append(f"{s['id']}: too fast to read, dur at least {reading(s):.2f}")
    if shots[-1].get("dur", 0) < reading(shots[-1]) + 1.2:
        wrong.append("the last message is the joke: hold it at least 1.2 s longer than the reading")
    return wrong


def pictures(film: dict) -> bool:
    return sum("react" in s for s in film["shots"]) >= 3


STYLE = style_kit.Style(
    "S5",
    HERE.parents[1],
    "chat.html",
    {"shot": (1.0, 3.5), "pace": (0, 0.1), "longest": 6.0, "length": (15, 30)},
    rules,
    __doc__,
    pictures,
)

if __name__ == "__main__":
    STYLE.main()
