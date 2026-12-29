"""Voice takes made by voices.py: which exist, what was heard in them, which one is in the film.

Read only. A take is chosen by running voices.py itself; its own functions name the takes here too.
"""

import difflib
import json
import re
import runpy
import sys
import wave
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

VOICES = Path(".claude/skills/video-common/scripts/voices.py")
SPEAKER = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_-]{0,39}")
# how cut_lines.py compares the transcript with the text
HEARD = {
    "19": "nineteen",
    "60": "sixty",
    "3": "three",
    "neighbour": "neighbor",
    "neighbour's": "neighbor's",
}


def said(line: dict[str, Any]) -> str:
    """The spoken text of a production.json line, without the caption marks."""
    text = line.get("text") or line.get("say") or ""  # said, but drawn in the picture
    return " ".join(re.sub(r"[*|]", " ", str(text)).split())


def spoken(production: dict[str, Any]) -> list[dict[str, Any]]:
    """Every spoken line, in film order. Tolerates files that are being written by hand."""
    shots = production.get("shots")
    found = [
        line
        for shot in (shots if isinstance(shots, list) else [])
        if isinstance(shot, dict) and isinstance(shot.get("lines"), list)
        for line in shot["lines"]
    ]
    return [x for x in found if isinstance(x, dict) and isinstance(x.get("who"), str)]


@lru_cache(maxsize=4)
def _script(path: str, changed: float) -> dict[str, Any]:
    return runpy.run_path(path, run_name="voices")  # main() does not run; no __pycache__ is left


def files(root: Path, slug: str, production: dict[str, Any], who: str) -> list[Path]:
    """The takes that fit the present text and directions of this speaker, numbered from 0."""
    path = root / VOICES
    try:
        script = _script(str(path), path.stat().st_mtime)
        take_id = script["build"](slug, production, [who])[who]["id"]
        count = script["have"](take_id)
        return [script["TAKES"] / f"{take_id}_{n}.wav" for n in range(count)]
    except (OSError, SystemExit, KeyError, TypeError, AttributeError, ValueError):
        return []  # voices.py refuses a speaker without persona or "how": then it has no takes


def use_command(root: Path, slug: str, who: str, number: int) -> list[str]:
    # --only: without it voices.py would also make missing takes for the other speakers.
    # --min-free: more memory than any card has, so it can only cut a take, never generate one.
    script = str(root / VOICES)
    start = [sys.executable, "-X", "utf8", script, f"videos/{slug}"]
    return [*start, f"--only={who}", f"--use={who}={number}", "--min-free=999999999"]


def _norm(word: str) -> str:
    word = re.sub(r"[^a-z0-9']", "", word.lower())
    return HEARD.get(word, word)


def heard(take: Path, texts: list[str]) -> dict[str, Any] | None:
    """What cut_lines.py will find: lines with no recognised word, and how many words it missed."""
    try:
        words = json.loads(take.with_suffix(".words.json").read_text(encoding="utf-8"))
        got = [_norm(w[2]) for w in words]
    except (OSError, ValueError, TypeError, IndexError, AttributeError):
        return None
    want = [
        (i, word)
        for i, text in enumerate(texts)
        for raw in text.split()
        if (word := re.sub(r"[^a-z0-9']", "", raw.lower()))
    ]
    match = difflib.SequenceMatcher(None, [w for _, w in want], got, autojunk=False)
    hits = {a + k for a, _, size in match.get_matching_blocks() for k in range(size)}
    present = {want[a][0] for a in hits}
    return {
        "lines": [text for i, text in enumerate(texts) if i not in present],
        "words": len(want) - len(hits),
    }


def _samples(path: Path) -> NDArray[np.int32]:
    with wave.open(str(path), "rb") as source:
        if source.getsampwidth() != 2 or source.getnchannels() != 1:
            raise wave.Error("not 16 bit mono")
        data = source.readframes(source.getnframes())
    return np.frombuffer(data, dtype="<i2").astype(np.int32)


def seconds(path: Path) -> float | None:
    try:
        with wave.open(str(path), "rb") as source:
            return round(source.getnframes() / source.getframerate(), 1)
    except (OSError, EOFError, wave.Error, ZeroDivisionError):
        return None


@lru_cache(maxsize=256)
def _inside(part: str, take: str, part_time: float, take_time: float) -> bool:
    """Is this cut line a piece of this take? cut_lines.py copies samples, so they are equal."""
    try:
        line, whole = _samples(Path(part)), _samples(Path(take))
    except (OSError, EOFError, wave.Error):
        return False
    if not len(line) or not np.abs(line).max():
        return False
    peak = int(np.abs(line).argmax())
    first, last = max(0, peak - 400), min(len(line), peak + 1600)
    places = np.flatnonzero(np.abs(whole - line[peak]) <= 2) - (peak - first)
    places = places[(places >= 0) & (places + last - first <= len(whole))]
    for k in range(0, last - first, 7):
        places = places[np.abs(whole[places + k] - line[first + k]) <= 2]
        if not len(places):
            return False
    return True


def cast(root: Path, folder: Path, production: dict[str, Any]) -> list[dict[str, Any]]:
    """Every speaking character with the voice files of the film and the takes to choose from."""
    lines, people = spoken(production), production.get("cast")
    result = []
    for who in dict.fromkeys(line["who"] for line in lines):
        own = [line for line in lines if line["who"] == who]
        person = people.get(who) if isinstance(people, dict) else None
        person = person if isinstance(person, dict) else {}
        wanted = [line["wav"] for line in own if isinstance(line.get("wav"), str)]
        parts = [folder / name for name in wanted]
        base = folder.resolve()
        parts = [p for p in parts if p.is_file() and p.resolve().is_relative_to(base)]
        made = files(root, folder.name, production, who) if SPEAKER.fullmatch(who) else []
        texts = [said({"text": line.get("say", line.get("text", ""))}) for line in own]
        used = None
        if parts:
            first = parts[0]
            for n, take in enumerate(made):
                if _inside(str(first), str(take), first.stat().st_mtime, take.stat().st_mtime):
                    used = n
                    break
        result.append(
            {
                "who": who,
                "persona": str(person.get("persona") or ""),
                "voice": str(person.get("voice") or ""),
                "lines": len(own),
                "recorded": len(wanted),
                "parts": [p.relative_to(folder).as_posix() for p in parts],
                "used": used,
                "takes": [{"seconds": seconds(t), "heard": heard(t, texts)} for t in made],
            }
        )
    return result
