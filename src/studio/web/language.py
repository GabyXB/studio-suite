"""The language of a new film, chosen in the panel: videos/<film>/language.txt holds "en" or "ro".

The writer agent works in English unless it is told otherwise, so the choice goes into the first
message of every conversation about the film.
"""

from pathlib import Path

NAME = "language.txt"
NAMES = {"en": "engleză", "ro": "română"}
ROMANIAN = (
    "Language: Romanian. Every spoken line and every word on screen is natural spoken Romanian, "
    "with diacritics. This replaces the English rule of video-writer: in lines.md the Line column "
    "is in Romanian and there is no Romanian column. Tell this to every agent you start."
)
PAID = (
    " If the film's voice-engine.json says elevenlabs, write the acting in production.json for "
    "whole takes, as .claude/skills/video-common/elevenlabs.md says. Never start those voices: "
    "they cost credits and only the user starts them, on the film's page."
)
VOICES = (
    " The local voice model does not know Romanian. If the film has spoken lines and no "
    "voice-engine.json with elevenlabs, stop before the voices and tell the user to choose "
    "ElevenLabs voices on the film's page, then to go on from there."
)
FOOTAGE = (
    " This is the language spoken in the clip: give ro to the words step. Never translate or "
    "replace what the speaker says."
)


def pick(chosen: object) -> str:
    if chosen in (None, ""):
        return "en"
    if not isinstance(chosen, str) or chosen not in NAMES:
        raise ValueError("Alege limba: engleză sau română.")
    return chosen


def line(code: str, footage: bool = False) -> str:
    """The choice in one line, for Claude."""
    if code == "ro":
        return ROMANIAN + (FOOTAGE if footage else VOICES + PAID)
    return "Language: English, in the spoken lines and on screen." + ("" if footage else PAID)


def save(folder: Path, code: str) -> None:
    (folder / NAME).write_bytes(f"{code}\n".encode())


def of(folder: Path) -> str | None:
    """None for films made before the choice existed."""
    try:
        code = (folder / NAME).read_text(encoding="utf-8-sig").strip()
    except (OSError, UnicodeDecodeError):
        return None
    return code if code in NAMES else None
