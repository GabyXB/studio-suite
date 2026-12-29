"""Decides, before every tool call of the chat, whether it may run (the CLI's PreToolUse hook).

Everything not named here is refused. The CLI's own permission rules (chat_setup.py) say the same
thing a second time, so a mistake in one of the two is not enough to get out of videos/.
"""

import json
import re
from collections.abc import Callable
from pathlib import Path, PurePosixPath
from typing import Any
from xml.etree import ElementTree

from . import directions, texts

STUDIO_TOOL = "mcp__studio__studio"
# nothing on this computer runs or loads these; scripts, pages and settings are not among them
WRITABLE = {".json", ".md", ".txt"}
# Claude Code loads these names by itself, as instructions, from any folder it works in
INSTRUCTIONS = {"claude.md", "claude.local.md", "agents.md", "skill.md"}
APPROVAL = "approval.json"  # the user's own word about a finished film (verdict.py)
VOICE_CHOICE = "voice-engine.json"  # paid voices: chosen by the user only (elevenlabs.py)
NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}")
FILE_KEYS = {"source", "src", "file", "path", "image", "video", "audio", "wav"}
SPEAKER = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_ -]{0,39}")
# ffmpeg filters of "voice_filter" that only change the sound: others can write files
SOUND = "highpass|lowpass|afftdn|acompressor|equalizer|volume|deesser|alimiter|loudnorm"
VOICE_FILTER = re.compile(
    rf"(?:{SOUND})(?:=[A-Za-z0-9=:.-]*)?(?:,(?:{SOUND})(?:=[A-Za-z0-9=:.-]*)?)*"
)
DRAWN = set("g path rect circle ellipse line polyline polygon text tspan".split())


class Denied(Exception):
    """The message is shown to the user and to Claude."""


def _secret(part: str) -> bool:
    low = part.lower()
    return low.startswith(".env") or low.endswith(".env")


def _resolve(root: Path, raw: object) -> Path:
    """The real place on disk, with links and short names followed."""
    if not isinstance(raw, str) or not raw.strip() or "\0" in raw:
        raise Denied("Cale lipsă sau greșită.")
    text = raw.replace("\\", "/")
    rest = text[2:] if re.match(r"[A-Za-z]:/", text) else text
    if ":" in rest or text.startswith(("//", "~")):  # streams, drive-relative, network, home
        raise Denied(f"Cale nepermisă: {raw}")
    parts = [p for p in rest.split("/") if p not in ("", ".")]
    if any(p != ".." and p != p.rstrip(". ") for p in parts):  # Windows drops these endings
        raise Denied(f"Cale nepermisă: {raw}")
    if any(_secret(p) for p in parts):
        raise Denied("Fișierele .env nu pot fi citite sau scrise din chat.")
    try:
        real = (root / text).resolve()
    except (OSError, ValueError, RuntimeError) as error:
        raise Denied(f"Cale nepermisă: {raw}") from error
    if any(_secret(p) for p in real.parts):
        raise Denied("Fișierele .env nu pot fi citite sau scrise din chat.")
    return real


def readable(root: Path, raw: object, own_results: Path | None = None) -> Path:
    root = root.resolve()
    real = _resolve(root, raw)
    if own_results and real.is_relative_to(own_results.resolve()):
        return real  # long tool answers that Claude Code saved for this same conversation
    if not real.is_relative_to(root):
        raise Denied("Chatul citește numai din proiect.")
    if ".git" in (p.lower() for p in real.relative_to(root).parts):
        raise Denied("Folderul .git nu se citește din chat.")
    return real


def writable(root: Path, raw: object) -> Path:
    root = root.resolve()
    real = _resolve(root, raw)
    if not real.is_relative_to(root / "videos"):
        raise Denied("Chatul scrie numai în videos/.")
    parts = real.relative_to(root / "videos").parts
    if len(parts) < 2 or not NAME.fullmatch(parts[0]):
        raise Denied("Scrie în folderul unui film: videos/<film>/...")
    if any(p.startswith(".") for p in parts) or parts[1].lower() == "build":
        raise Denied("Folderele ascunse și build/ sunt făcute numai de comenzile studioului.")
    if real.suffix.lower() not in WRITABLE or real.name.lower() in INSTRUCTIONS:
        raise Denied("În filme se scriu numai fișiere .json, .md și .txt.")
    if real.name.lower() == APPROVAL:
        raise Denied("Filmul îl aprobă numai utilizatorul, din pagina filmului.")
    if real.name.lower() == texts.LINES_APPROVAL:
        raise Denied("Replicile le aprobă numai utilizatorul, din pagina filmului.")
    if real.name.lower() == VOICE_CHOICE:
        raise Denied("Vocile ElevenLabs le alege numai utilizatorul, din pagina filmului.")
    try:
        if real.exists() and (not real.is_file() or real.stat().st_nlink > 1):
            raise Denied("Fișierul este legat de altul din afara filmului.")
    except OSError as error:
        raise Denied(f"Cale nepermisă: {raw}") from error
    return real


def check_files(root: Path, data: object) -> None:
    """The scripts of edits and ads open the files named here: only files of this project."""
    if isinstance(data, list):
        for item in data:
            check_files(root, item)
    elif isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, str) and key in FILE_KEYS:
                if not _resolve(root.resolve(), value).is_relative_to(root.resolve()):
                    raise Denied(f"Fișierul trebuie să fie în proiect: {value}")
            else:
                check_files(root, value)


def _check_svg(text: object) -> None:
    """A drawing goes into the page as it is, so only plain shapes: no scripts, links or styles."""
    fault = Denied("edit.json: desenul svg poate avea numai forme simple.")
    if not isinstance(text, str) or re.search(r"[&]|<[!?]", text):
        raise fault
    try:
        parts = list(ElementTree.fromstring(f"<g>{text}</g>").iter())
    except ElementTree.ParseError as error:
        raise fault from error
    for part in parts:
        for name, value in part.attrib.items():
            if not re.fullmatch(r"[A-Za-z][A-Za-z-]*", name) or re.match(
                r"on|href|style", name, re.I
            ):
                raise fault
            if re.search(r"url\(|[<>]", value, re.I):
                raise fault
        if part.tag not in DRAWN:
            raise fault


def check_edit(data: object) -> None:
    """edit.py puts these values into ffmpeg filters and into the HTML of its page."""
    if isinstance(data, list):
        for item in data:
            check_edit(item)
    elif isinstance(data, dict):
        for key, value in data.items():
            if key == "svg":
                _check_svg(value)
            elif key == "voice_filter":
                if not isinstance(value, str) or not VOICE_FILTER.fullmatch(value):
                    raise Denied("edit.json: voice_filter are un filtru nepermis.")
            elif key == "crop" and (isinstance(value, bool) or not isinstance(value, int)):
                raise Denied("edit.json: crop trebuie să fie un număr întreg.")
            else:
                check_edit(value)
    elif isinstance(data, str) and re.search(r'[<>"]', data):
        raise Denied('edit.json: textele nu pot avea <, > sau ". Folosește „ și ”.')


def check_film(root: Path, folder: Path, own: bool) -> None:
    """Before any script opens a film. `own`: an edit or an ad, whose scripts open more files."""
    for name in (
        ("production.json", "edit.json", directions.AD_STYLE) if own else ("production.json",)
    ):
        if own and not (folder / name).is_file():
            continue
        try:
            data = json.loads((folder / name).read_text(encoding="utf-8-sig"))
        except (OSError, ValueError, RecursionError) as error:
            raise Denied(f"Filmul nu are un {name} corect.") from error
        if name == "production.json":
            check_production(folder, data)
        elif name == "edit.json":
            check_edit(data)
        if own:
            check_files(root, data)


def check_production(folder: Path, data: object) -> None:
    """The builder and voices.py turn speaker names, shot ids and "wav" into file paths."""
    if not isinstance(data, dict):
        raise Denied("production.json trebuie să fie un obiect.")
    cast, shots = data.get("cast") or {}, data.get("shots") or []
    if not isinstance(cast, dict) or not isinstance(shots, list):
        raise Denied("production.json: cast sau shots au altă formă decât cea cunoscută.")
    names = [str(name) for name in cast]
    for shot in shots:
        lines = shot.get("lines") or [] if isinstance(shot, dict) else None
        if not isinstance(lines, list) or not all(isinstance(x, dict) for x in lines):
            raise Denied("production.json: un cadru are altă formă decât cea cunoscută.")
        if "id" in shot and not NAME.fullmatch(str(shot["id"])):
            raise Denied(f"production.json: id de cadru nepermis: {shot['id']}")
        names += [str(line["who"]) for line in lines if "who" in line]
        for wav in (line["wav"] for line in lines if line.get("wav")):
            if not _resolve(folder.resolve(), wav).is_relative_to(folder.resolve()):
                raise Denied(f"production.json: sunetul trebuie să fie în folderul filmului: {wav}")
    for name in names:
        if not SPEAKER.fullmatch(name):
            raise Denied(f"production.json: nume de personaj nepermis: {name}")


def _new_text(path: Path, name: str, given: dict[str, Any]) -> str:
    """The file as it would be after this Write or Edit."""
    if name == "Write":
        return str(given.get("content", ""))
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        raise Denied(f"{path.name} nu poate fi citit.") from error
    old, new = (str(given.get(k, "")).replace("\r\n", "\n") for k in ("old_string", "new_string"))
    if not old or old not in text:
        raise Denied(f"{path.name}: textul de înlocuit trebuie copiat exact din fișier.")
    return text.replace(old, new, -1 if given.get("replace_all") else 1)


def _new_json(path: Path, name: str, given: dict[str, Any], test: Callable[[object], None]) -> None:
    text = _new_text(path, name, given)
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        return  # a half-finished file: the builder refuses it too, and it is checked before a run
    test(data)


def _new_lines(path: Path, name: str, given: dict[str, Any]) -> None:
    text = _new_text(path, name, given)
    if texts.claims(text) and not texts.approves(path.parent, text):
        raise Denied(
            "Replicile le aprobă numai utilizatorul, din pagina filmului. Scrie în lines.md "
            "„Status: not yet approved by the user.”"
        )


def skills(root: Path) -> list[str]:
    return sorted(p.parent.name for p in (root / ".claude" / "skills").glob("*/SKILL.md"))


def _pattern(value: object) -> None:
    text = str(value or "").replace("\\", "/")
    if ".." in PurePosixPath(text).parts or text.startswith(("/", "~")) or ":" in text:
        raise Denied("Căutarea rămâne în proiect.")
    if ".env" in text.lower():
        raise Denied("Fișierele .env nu pot fi căutate din chat.")


def _mentions(text: object) -> None:
    """Claude Code may attach a file named with "@" by itself, without a tool call."""
    if re.search(r"(?<!\w)@[\"\w./\\~]", str(text or "")):
        raise Denied("Scrie calea fișierului fără @ în față.")


def check(root: Path, tool: str, given: dict[str, Any], own_results: Path | None = None) -> None:
    """Raises Denied when this call is not allowed."""
    if tool in ("Write", "Edit"):
        path = writable(root, given.get("file_path"))
        if path.name.lower() == "production.json":
            _new_json(path, tool, given, lambda data: check_production(path.parent, data))
        elif path.name.lower() == texts.LINES:
            _new_lines(path, tool, given)
        elif path.name.lower() == "edit.json":
            _new_json(path, tool, given, check_edit)
    elif tool == "Read":
        readable(root, given.get("file_path"), own_results)
    elif tool in ("Glob", "Grep"):
        readable(root, given.get("path") or ".", own_results)
        _pattern(given.get("pattern" if tool == "Glob" else "glob"))
    elif tool in ("Agent", "Task"):
        _mentions(given.get("prompt"))
        if any(given.get(key) for key in ("isolation", "cwd", "mode")):  # a worktree is a write
            raise Denied("Ajutoarele lucrează numai în proiect, fără copie separată.")
    elif tool == "Skill":
        if given.get("skill") not in skills(root):
            raise Denied("În chat merg numai skill-urile acestui proiect.")
        _mentions(given.get("args"))
    elif tool != STUDIO_TOOL:
        raise Denied(f"Chatul nu poate folosi {tool}.")
