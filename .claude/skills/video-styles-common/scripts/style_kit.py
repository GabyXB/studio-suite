"""Shared part of the generated-short styles S1-S5. It only configures the engine that every
video type uses (video-common/scripts/film_builder.py); it does not change it.

A film is one production.json. No voice is ever generated here: a line without "wav" only sets the
timing (words / pace). A line that already has a recorded "wav" is used as it is.
"""

import json
import shutil
import sys
from collections.abc import Callable
from contextlib import contextmanager
from pathlib import Path

import numpy as np

SKILLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SKILLS / "video-common" / "scripts"))
import film_builder  # noqa: E402
import sound  # noqa: E402

PACE = 2.2  # words per second of a line that nobody speaks yet
FONTS = ("video-motion-reel/assets/Display.ttf", "video-visual-essay/assets/Manrope.ttf")
BASE_JS = Path(__file__).resolve().parents[1] / "assets" / "base.js"
_ORIGINAL = {
    k: getattr(film_builder, k)
    for k in ("say", "plan", "check", "chunks", "ASSETS", "PAGE", "LIMITS", "__doc__")
}


def _decay(d, k):
    return np.exp(-sound._t(d) * k)


# the two chat sounds are copied from video-mood-film, which keeps them inside its own script
NEW_SFX = {
    "sent": lambda: sound._norm(sound.sweep(520, 940, 0.14, 0.05) * _decay(0.14, 18)),
    "ping": lambda: sound._norm(
        sum(
            np.where(
                sound._t(0.7) > a,
                np.sin(2 * np.pi * f * (sound._t(0.7) - a))
                * np.exp(-np.maximum(0, sound._t(0.7) - a) * 9),
                0,
            )
            for a, f in ((0, 880), (0.09, 1318))
        )
    ),
}


def plain(text: str) -> str:
    """A line as it is read on screen: without the caption marks."""
    return " ".join(text.replace("*", " ").replace("|", " ").replace("^", "").split())


def silent_say(line, who, folder):
    if line.get("wav"):
        return _ORIGINAL["say"](line, who, folder)
    words = plain(line.get("say", line["text"])).split()
    step = 1 / line.get("pace", PACE)
    times = [{"w": w, "s": i * step, "e": (i + 0.9) * step} for i, w in enumerate(words)]
    return np.zeros(int(len(words) * step * film_builder.sound.SR)), times


class Style:
    """One style: its page, its limits and the rules its data must keep."""

    def __init__(
        self,
        code: str,
        skill: Path,
        page: str,
        limits: dict,
        rules: Callable[[dict], list[str]],
        doc: str,
        pictures: Callable[[dict], bool] | None = None,  # None: its picture always moves
    ):
        self.pictures = pictures
        self.code, self.skill, self.page = code, skill, page
        self.limits, self.rules, self.doc = limits, rules, doc

    def problems(self, film: dict) -> list[str]:
        wrong = [] if film.get("style") == self.code else [f'"style" must be "{self.code}"']
        if not film.get("shots"):
            return [*wrong, "no shots"]
        ids = [s.get("id") for s in film["shots"]]
        if len(set(ids)) != len(ids) or not all(ids):
            wrong.append("every shot needs its own id")
        heard = any(x.get("wav") for s in film["shots"] for x in s.get("lines", []))
        if self.pictures and not heard and not self.pictures(film):
            wrong.append("only static text cards: add pictures or a recorded voice (the user: lame)")
        return wrong + self.rules(film)

    def _plan(self, folder: Path):
        film = json.loads((folder / "production.json").read_text(encoding="utf-8"))
        if wrong := self.problems(film):
            film_builder.fail("production.json:\n  " + "\n  ".join(wrong))
        p = _ORIGINAL["plan"](folder)
        extra = {k: v for k, v in film.items() if k not in ("shots", "cast", "tune", "palette")}
        with (p.work / "production.js").open("a", encoding="utf-8") as f:
            f.write(";\nObject.assign(window.FILM, " + json.dumps(extra, ensure_ascii=False) + ");")
        shutil.copy(BASE_JS, p.work)
        for font in FONTS:
            shutil.copy(SKILLS / font, p.work / "fonts")
        return p

    def configure(self) -> None:
        film_builder.sound.SFX.update(NEW_SFX)
        film_builder.say, film_builder.chunks = silent_say, lambda *a: []
        film_builder.plan = self._plan
        film_builder.ASSETS, film_builder.PAGE = self.skill / "assets", self.page
        film_builder.LIMITS, film_builder.__doc__ = self.limits, self.doc

    @contextmanager
    def configured(self):
        before = {k: getattr(film_builder, k) for k in _ORIGINAL}
        self.configure()
        try:
            yield film_builder
        finally:
            for k, v in before.items():
                setattr(film_builder, k, v)

    def plan(self, folder: Path):
        with self.configured():
            return film_builder.plan(folder)

    def main(self) -> None:
        self.configure()
        film_builder.main()
