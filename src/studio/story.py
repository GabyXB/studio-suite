"""The story file that Claude writes and the rest of the code turns into a video."""

from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Pose = Literal["stand", "cheer", "yell", "panic", "point", "shrug"]
Face = Literal[
    "smile", "happy", "grin", "focus", "shock", "scared", "wince", "worry", "sideeye", "awkward"
]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Character(Strict):
    voice: str
    speed: float = Field(1.1, ge=0.7, le=1.6)
    look: dict[str, Any]  # passed to makeKid() in the kit


class CastMember(Strict):
    who: str
    at: tuple[float, float] = (0.0, 0.0)  # x, z in studs
    yaw: float = 0.0  # degrees; 0 faces +z
    pose: Pose = "stand"
    face: Face = "smile"


class Line(Strict):
    who: str
    text: str = Field(min_length=1)


class Shot(Strict):
    id: str = Field(pattern=r"^[a-z0-9_-]+$")
    set: Literal["street", "room"]
    time: Literal["day", "night"] = "day"
    cast: list[CastMember] = Field(min_length=1)
    camera: Literal["close", "medium", "wide"] = "medium"
    on: str
    lines: list[Line] = []
    hold: float = Field(0.25, ge=0, le=5)  # seconds after the last line

    @model_validator(mode="after")
    def people_are_in_the_shot(self) -> "Shot":
        here = {c.who for c in self.cast}
        if self.on not in here:
            raise ValueError(f'shot {self.id}: camera is on "{self.on}", who is not in the cast')
        return self


class Story(Strict):
    title: str
    lang: Literal["en"] = "en"  # Romanian waits for a voice
    characters: dict[str, Character]
    shots: list[Shot] = Field(min_length=1)

    @model_validator(mode="after")
    def names_match(self) -> "Story":
        ids = [s.id for s in self.shots]
        if len(ids) != len(set(ids)):
            raise ValueError("shot ids must be unique")
        for s in self.shots:
            for who in [c.who for c in s.cast] + [line.who for line in s.lines]:
                if who not in self.characters:
                    raise ValueError(f'shot {s.id}: unknown character "{who}"')
        return self


def load(folder: Path) -> Story:
    return Story.model_validate_json((folder / "story.json").read_text(encoding="utf-8"))
