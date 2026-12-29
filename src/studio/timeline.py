"""Turns lines and their voices into shots with exact frame counts."""

import math
from dataclasses import dataclass, field
from typing import Any

from .story import Shot
from .voice import Spoken

FPS = 30
LEAD = 0.1  # seconds before the first word of a shot
GAP = 0.12  # seconds between two lines


@dataclass
class TimedShot:
    shot: Shot
    frames: int
    starts: list[float]  # when each line starts, seconds from the start of the shot
    words: list[dict[str, Any]] = field(default_factory=list)  # {"who", "w", "s", "e"}

    @property
    def seconds(self) -> float:
        return self.frames / FPS


def time_shot(shot: Shot, spoken: list[Spoken]) -> TimedShot:
    t, starts, words = LEAD, [], []
    for i, (line, voice) in enumerate(zip(shot.lines, spoken, strict=True)):
        t += GAP if i else 0
        starts.append(t)
        for w in voice.words:
            words.append(
                {"who": line.who, "w": w["w"], "s": round(t + w["s"], 3), "e": round(t + w["e"], 3)}
            )
        t += voice.seconds
    return TimedShot(shot, max(1, math.ceil((t + shot.hold) * FPS)), starts, words)
