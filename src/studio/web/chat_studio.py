"""The chat's only way to run something: one tool, fixed commands, no shell, one job at a time.

It uses the panel's own Jobs object as its queue: a command started here shows up as the panel's
job, the panel's buttons answer "busy" meanwhile, and the other way round.
"""

import os
import re
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import directions, films, projects
from .chat_guard import NAME, SPEAKER, Denied, check_film, readable

if TYPE_CHECKING:
    from .server import Jobs

COMMON = Path(".claude/skills/video-common/scripts")
KINDS = ("habit", "character", "place", "growth", "ending", "form")
VARIETY = ("variety_deal", "variety_check", "variety_used", "variety_rejected")
ACTIONS = (*films.ACTIONS, "voices", *VARIETY)
OPTIONS: dict[str, tuple[str, ...]] = {
    "stills": ("shot", "at"),
    "video": ("shots",),
    "voices": ("only", "n", "use", "dry_run"),
    "variety_deal": ("type", "n", "seed"),
    "variety_used": ("note", "end", *KINDS),
    "variety_rejected": ("text", *KINDS),
}
# the only options that a step named in panel.json may have; the scripts take them in this order
STEP_OPTIONS = {"words": ("source", "language"), "cuts": ("source",)}
LANGUAGE = re.compile(r"[a-z]{2,3}")
IDS = r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}"
SHAPES = {
    "shot": re.compile(rf"{IDS}(,{IDS}){{0,60}}"),
    "shots": re.compile(IDS),
    "at": re.compile(r"\d{1,3}(\.\d{1,3})?(,\d{1,3}(\.\d{1,3})?){0,30}"),
    **{kind: re.compile(IDS) for kind in KINDS},
}
TAIL = 6000
LONGEST = 2 * 3600
TOOL: dict[str, Any] = {
    "name": "studio",
    "description": (
        "Runs one existing studio script; replaces every `uv run python ...` or `python -X utf8 "
        "...` command from the skills. One job at a time: the call waits for its turn and returns "
        "the end of the script's output. film = folder name under videos/ (not needed for "
        "variety_deal, variety_rejected). The film type comes from videos/<film>/type.txt. "
        "Options: stills {shot:'07,09', at:'0,0.5,1'}; video {shots:'01-06'}; voices "
        "{only:'who,who', n:4, use:{'who':2}, dry_run:true}; variety_deal {type, n, seed}; "
        "variety_used {note, end, habit, character, place, growth, ending, form}; "
        "variety_rejected {text, habit, ...}; plan, check, variety_check take none. "
        "Edits of real footage also have the steps of their own script: words "
        "{source:'raw/clip.mp4', language:'en'}, cuts {source}; draft, prep and sound take none. "
        "sound replaces final.mp4, like video, so the user's approval of the film is lost."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": list(ACTIONS)},
            "film": {"type": "string"},
            "options": {"type": "object"},
        },
        "required": ["action"],
        "additionalProperties": False,
    },
}


def steps(root: Path) -> list[str]:
    """Every step that a panel.json of this project names."""
    tools = [directions.tool(root, direction) for direction in directions.SKILLS]
    return sorted({step for tool in tools if tool for step in tool.steps} - set(ACTIONS))


def described(root: Path) -> dict[str, Any]:
    """TOOL as Claude sees it: its actions and the steps of this project."""
    schema = TOOL["inputSchema"]
    action = {"type": "string", "enum": [*ACTIONS, *steps(root)]}
    properties = {**schema["properties"], "action": action}
    return {**TOOL, "inputSchema": {**schema, "properties": properties}}


@dataclass
class Call:
    action: str
    film: str
    kind: str
    args: list[str]


def _number(options: dict[str, Any], key: str, low: int, high: int) -> list[str]:
    value = options.get(key)
    if value is None:
        return []
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise Denied(f"{key}: un număr întreg între {low} și {high}.")
    return [f"--{key}={value}"]


def _shaped(options: dict[str, Any], keys: tuple[str, ...]) -> list[str]:
    out = []
    for key in keys:
        if (value := options.get(key)) is not None:
            if not isinstance(value, str) or not SHAPES[key].fullmatch(value):
                raise Denied(f"{key}: valoare nepermisă.")
            out.append(f"--{key}={value}")
    return out


def _words(options: dict[str, Any], key: str) -> str:
    value = options.get(key)
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > 500
        or not value.isprintable()
    ):
        raise Denied(f"{key}: un singur rând, cel mult 500 de caractere.")
    return value.strip()


def _speaker(name: object) -> str:
    if not isinstance(name, str) or not SPEAKER.fullmatch(name):
        raise Denied("voices: nume de personaj nepermis.")
    return name


def _film(root: Path, name: object, action: str) -> tuple[Path, str]:
    folder = next((f for f in films.folders(root) if f.name == name), None)
    if folder is None or not NAME.fullmatch(folder.name):
        raise Denied("Film necunoscut: folosește numele folderului din videos/.")
    home = root.resolve() / "videos" / folder.name
    for place in (folder, folder / "build", folder / "build" / "page", folder / "voice"):
        if place.exists() and place.resolve() != home / place.relative_to(folder):
            raise Denied("Folderul filmului este o legătură spre alt loc.")
    if action == "variety_used":
        return folder, ""
    kind, _ = films.film_type(root, folder)
    own = kind in directions.KINDS.values()  # edits and ads: other files, checked below
    if own and not films.ready(folder, kind):
        raise Denied("Filmul nu are edit.json, production.json sau brief.md.")
    check_film(root, folder, own)
    if action == "check" and not (folder / "final.mp4").is_file():
        raise Denied("Nu există final.mp4 de verificat.")
    if action in films.ACTIONS and not kind:
        raise Denied(f"Scrie întâi tipul în videos/{folder.name}/type.txt.")
    return folder, kind or ""


def _step(root: Path, kind: str, step: str, slug: str, options: dict[str, Any]) -> list[str]:
    """A step of the film's own direction; at most a clip of this project and a language."""
    direction = next((d for d, k in directions.KINDS.items() if k == kind), "")
    tool = directions.tool(root, direction)
    if tool is None or step not in tool.steps:
        raise Denied(f"studio: filmul {slug} nu are pasul {step}.")
    args = tool.command(step, slug)
    source, language = options.get("source"), options.get("language")
    if source is not None:
        clip = readable(root, source)
        if clip.suffix.lower() not in projects.FOOTAGE or not clip.is_file():
            raise Denied(f"source: nu este o filmare din proiect: {source}")
        args.append(clip.relative_to(root.resolve()).as_posix())
    if language is not None:
        if not isinstance(language, str) or not LANGUAGE.fullmatch(language):
            raise Denied("language: două sau trei litere mici, de exemplu en sau ro.")
        if source is None:  # the script reads them by position
            raise Denied("language: se dă numai împreună cu source.")
        args.append(language)
    return args


def parse(root: Path, command: Callable[[Path, str, str, str], list[str]], given: object) -> Call:
    """Turns the tool's input into a fixed command, or raises Denied."""
    if not isinstance(given, dict) or set(given) - {"action", "film", "options"}:
        raise Denied("studio: câmpuri necunoscute.")
    action, options = given.get("action"), given.get("options") or {}
    known = (*ACTIONS, *steps(root))
    if not isinstance(action, str) or action not in known or not isinstance(options, dict):
        raise Denied(f"studio: acțiunile sunt {', '.join(known)}.")
    allowed = OPTIONS if action in ACTIONS else STEP_OPTIONS
    if unknown := set(options) - set(allowed.get(action, ())):
        raise Denied(
            f"studio {action}: opțiuni necunoscute: {', '.join(sorted(map(str, unknown)))}"
        )
    python = [sys.executable, "-X", "utf8"]
    variety = [*python, str(root / COMMON / "variety.py")]
    if action == "variety_deal":
        kind = options.get("type")
        if kind not in films.TYPES:
            raise Denied(f"type: unul dintre {', '.join(films.TYPES)}.")
        extra = _number(options, "n", 1, 10) + _number(options, "seed", 0, 2**32 - 1)
        return Call(action, "", str(kind), [*variety, "deal", str(kind), *extra])
    if action == "variety_rejected":
        text = _words(options, "text")
        return Call(action, "", "", [*variety, "rejected", *_shaped(options, KINDS), "--", text])
    folder, kind = _film(root, given.get("film"), action)
    slug = folder.name
    if action not in ACTIONS:
        args = _step(root, kind, action, slug, options)
    elif action in films.ACTIONS:
        args = command(root, kind, action, slug) + _shaped(options, OPTIONS.get(action, ()))
    elif action == "voices":
        args = [*python, str(root / COMMON / "voices.py"), f"videos/{slug}"]
        if options.get("only") is not None:
            args.append("--only=" + ",".join(map(_speaker, str(options["only"]).split(","))))
        args += _number(options, "n", 1, 8)
        use = options.get("use") or {}
        if not isinstance(use, dict):
            raise Denied("use: {personaj: numărul variantei}.")
        for who, take in use.items():
            args.append(f"--use={_speaker(who)}={_number({'use': take}, 'use', 0, 99)[0][6:]}")
        if options.get("dry_run") is True:
            args.append("--dry-run")
    elif action == "variety_check":
        args = [*variety, "check", f"videos/{slug}"]
    else:
        said = [
            f"--{k}={_words(options, k)}" for k in ("note", "end") if options.get(k) is not None
        ]
        args = [*variety, "used", *said, *_shaped(options, KINDS), "--", slug]
    return Call(action, slug, kind, args)


class Runner:
    def __init__(self, root: Path, jobs: "Jobs") -> None:
        self.root, self.jobs = root, jobs

    def _start(self, call: Call) -> tuple[subprocess.Popen[bytes], Path] | None:
        jobs = self.jobs
        with jobs.lock:
            if jobs.process and jobs.process.poll() is None:
                return None
            jobs.logs.mkdir(parents=True, exist_ok=True)
            name = f"{time.strftime('%Y%m%d-%H%M%S')}-{call.film or 'studio'}-{call.action}.log"
            log = jobs.logs / name
            env = {**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}
            with log.open("wb") as out:
                process = subprocess.Popen(
                    call.args,
                    cwd=self.root,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=out,
                    stderr=subprocess.STDOUT,
                )
            jobs.process = process
            jobs.info = {
                "slug": call.film,
                "action": call.action,
                "type": call.kind,
                "log": str(log),
            }
            return process, log

    def run(
        self, given: object, cancelled: threading.Event, tell: Callable[[str], None]
    ) -> tuple[str, bool]:
        """(text for Claude, went well). Waits for the panel's running job first."""
        try:
            call = parse(self.root, self.jobs.command, given)
            waiting = False
            while (started := self._start(call)) is None:
                if not waiting:
                    tell("queued")
                    waiting = True
                if cancelled.wait(0.5):
                    return "Stopped by the user before it started.", False
        except Denied as denied:
            return str(denied), False
        except OSError as error:
            return f"Nu am putut porni: {error}", False
        process, log = started
        tell("running")
        end = time.monotonic() + LONGEST
        while process.poll() is None:
            if cancelled.wait(0.2) or time.monotonic() > end:
                kill_tree(process)
                return "Stopped before it finished.", False
        with log.open("rb") as file:
            file.seek(max(0, file.seek(0, os.SEEK_END) - TAIL))
            tail = file.read().decode("utf-8", "replace").strip()
        return f"{tail}\n[exit {process.returncode}]", process.returncode == 0


def kill_tree(process: "subprocess.Popen[bytes]") -> None:
    """Ends a process we started, with its children (node, ffmpeg)."""
    if process.poll() is not None:
        return
    if os.name == "nt":
        kill = ["taskkill", "/T", "/F", "/PID", str(process.pid)]
        subprocess.run(kill, capture_output=True, check=False)
    else:
        process.kill()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass
