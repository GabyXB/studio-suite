"""Another agent (Gemini through Antigravity, or Codex) writes the lines of a short.

It only answers with text: the panel writes lines.md itself. The agent runs in an empty temporary
folder: agy with every tool denied; codex read-only, without shell, plugins or the user's config.
The user approves the lines as usual and Claude makes the film from them.
"""

import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any

from . import auto, directions, films, ideas, language, styles, texts, verdict
from .chat_studio import kill_tree

NAMES = {"gemini": "Gemini", "codex": "Codex"}
COMMANDS = {"gemini": "agy", "codex": "codex"}
NOTES = "writer.json"  # what was asked, so another variant answers the same request
NOT_APPROVED = "**Status: NOT yet approved by the user.**"
SECONDS, MAX_PROMPT = 600, 24_000  # Windows caps a command line at 32767 characters
DENY = ("command", "write_file", "read_file", "read_url", "execute_url", "mcp")
AGY_SETTINGS = json.dumps({"permissions": {"deny": [f"{tool}(*)" for tool in DENY]}})
CODEX_OFF = (
    "shell_tool", "unified_exec", "view_image", "apps", "plugins", "multi_agent",
    "browser_use", "browser_use_external", "computer_use", "in_app_browser", "image_generation",
)  # fmt: skip
BUSY = threading.Lock()


def program(engine: str) -> str | None:
    """The command's path. The Codex desktop app keeps its CLI off PATH and says where in its
    config; the path changes with every update."""
    found = shutil.which(COMMANDS[engine])
    if found or engine != "codex":
        return found
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    try:
        config = (home / "config.toml").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    named = re.search(r"^CODEX_CLI_PATH\s*=\s*(['\"])(.+?)\1", config, re.M)
    if not named:
        return None
    path = named[2] if named[1] == "'" else named[2].replace("\\\\", "\\")
    return path if Path(path).is_file() else None


def available() -> list[dict[str, str]]:
    return [{"id": key, "name": NAMES[key]} for key in NAMES if program(key)]


def run(engine: str, prompt: str) -> str:
    """The agent's final answer."""
    path = program(engine)
    if not path:
        raise ValueError(f"{NAMES[engine]} nu este instalat (comanda {COMMANDS[engine]}).")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as empty:
        answer = Path(empty) / "answer.md"
        if engine == "gemini":
            args = [path, "--settings", AGY_SETTINGS, "--sandbox"]
            args += ["--output-format", "json", f"--print={prompt}"]
            sent = b""
        else:
            args = [path, "exec", "--sandbox", "read-only", "--skip-git-repo-check"]
            args += ["--ignore-user-config", "--ignore-rules", "--ephemeral", "--no-subagents"]
            args += ["--web-search", "disabled"]
            args += [part for feature in CODEX_OFF for part in ("--disable", feature)]
            args += ["-o", str(answer), "-"]
            sent = prompt.encode("utf-8")
        process = subprocess.Popen(
            args, cwd=empty, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        try:
            out, errors = process.communicate(sent, timeout=SECONDS)
        except subprocess.TimeoutExpired:
            kill_tree(process)
            raise ValueError(f"{NAMES[engine]} nu a răspuns în {SECONDS // 60} minute.") from None
        text = ""
        if not process.returncode:
            if engine == "codex":
                text = answer.read_text(encoding="utf-8") if answer.is_file() else ""
            else:
                text = _agy_answer(out.decode("utf-8", "replace"))
    if not text.strip():
        said = (errors or out).decode("utf-8", "replace").strip()[-300:]
        raise ValueError(f"{NAMES[engine]} nu a dat niciun text. {said}")
    return text


def _agy_answer(out: str) -> str:
    try:
        data = json.loads(out[out.index("{") :])
    except ValueError:
        return ""
    if not isinstance(data, dict) or data.get("status") != "SUCCESS":
        return ""
    return str(data.get("response") or "")


def clean(answer: str) -> str:
    """lines.md from the answer: from the title on, never saying that the user approved it."""
    body = re.sub(r"^```[a-z]*\s*$", "", answer.replace("\r\n", "\n"), flags=re.M)
    start = re.search(r"^# .+$", body, re.M)
    if not start:
        raise ValueError("Răspunsul nu are titlu și tabel de replici. Încearcă din nou.")
    rest = texts.STATUS.sub("", body[start.end() :].replace("**Status:", "Status:")).strip("\n")
    rest = re.sub(r"^\*+$", "", rest, flags=re.M)  # what is left of a removed status row
    text = f"{start[0].strip()}\n\n{NOT_APPROVED}\n\n{rest.strip()}\n"
    if not texts._table(text)[1]:
        raise ValueError("Răspunsul nu are tabelul de replici. Încearcă din nou.")
    return text


def _read(path: Path, limit: int = 4000) -> str:
    return path.read_text(encoding="utf-8-sig")[:limit] if path.is_file() else ""


def prompt(root: Path, asked: dict[str, str], old: str = "") -> str:
    kind, code = asked["type"], asked["language"]
    skills = root / ".claude/skills"
    style = styles.find(root, asked["look"])
    rows = [
        "Write the spoken lines of one vertical comedy short. Answer with the Markdown of "
        "lines.md only, no comment before or after. Do not use any tool.",
        "Format: `# Title`, a two-sentence retelling, the cast with one steady attitude each, "
        "then the table `| # | who | line | Romanian | wants / feels | stressed word |`. "
        "Mark the setup line and the payoff with **[SETUP]** and **[PAYOFF]** after the words.",
        "The lines alone, read once by a stranger, must be clear and worth retelling.",
        f"Film type: {kind}.",
        f"Idea: {asked['idea'] or 'your own, from a real everyday habit, not a clever twist'}",
        f"Character wanted: {asked['character']}" if asked["character"] else "",
        f"Length: {auto.LENGTHS[asked['length']]}.",
        language.line(code),
        styles.line(style) if style else "",
        "## About this film type",
        _read(skills / f"video-{kind}/SKILL.md", 6000),
        "## Story and hooks",
        _read(skills / f"video-{kind}/references/story-and-hooks.md"),
        "## Humour rules",
        _read(skills / "video-common/humor.md"),
        "## Already used, do not repeat",
        _read(skills / "video-common/used-ideas.md"),
    ]
    if old:
        rows += ["## The current version. Write a clearly different one of the same idea.", old]
    return "\n".join(r for r in rows if r).replace("\0", "")[:MAX_PROMPT]


def write(root: Path, body: dict[str, Any]) -> str:
    """A new short with its lines, or another variant of the lines of the film `slug`."""
    engine = body.get("engine")
    if not isinstance(engine, str) or engine not in NAMES:
        raise ValueError("Alege cine scrie textul.")
    if not BUSY.acquire(blocking=False):
        raise ValueError("Se scrie deja un text. Așteaptă să termine.")
    try:
        if body.get("slug") is not None:
            return _again(root, engine, body["slug"])
        return _new(root, engine, body)
    finally:
        BUSY.release()


def _new(root: Path, engine: str, body: dict[str, Any]) -> str:
    auto.compose(root, body)  # refuses what "Fă filmul" would refuse
    kind, look = body["type"], body.get("look")
    style = styles.pick(directions.SHORTS, look, kind, root)
    asked = {
        "type": kind,
        "idea": " ".join(ideas.text(body.get("direction"), "Direcția", 1000).split()),
        "character": " ".join(ideas.text(body.get("character"), "Personajul", 200).split()),
        "length": body.get("length", "auto"),
        "language": language.pick(body.get("language")),
        "look": style["id"] if style else "",
    }
    text = clean(run(engine, prompt(root, asked)))
    folder = ideas.new_folder(root, text.partition("\n")[0].lstrip("# "))
    (folder / "type.txt").write_bytes(f"{kind}\n".encode())
    language.save(folder, asked["language"])
    styles.save(folder, style, style is not None and styles.ready(root, directions.SHORTS, style))
    _keep(folder, asked, engine)
    texts.replace(folder / texts.LINES, text)
    return folder.name


def _again(root: Path, engine: str, slug: object) -> str:
    folder = texts.folder(root, slug)
    if folder is None or directions.of(folder) != directions.SHORTS:
        raise ValueError("Variante de text există doar pentru shorts.")
    lines, loaded = texts.lines(folder), texts.load(folder / texts.LINES)
    started = verdict.version(folder) or (folder / "production.json").exists()
    if started or (lines and lines["approved"]):
        raise ValueError("Textul e aprobat sau filmul e început: nu îl mai înlocuiesc.")
    kind, _ = films.film_type(root, folder)
    if not kind or not loaded:
        raise ValueError("Filmul nu are încă un text.")
    try:
        asked = json.loads(_read(folder / NOTES, 20_000))["asked"]
    except (ValueError, KeyError, TypeError):
        style = styles.of(folder)
        asked = {"type": kind, "idea": "", "character": "", "length": "auto"}
        asked |= {"language": language.of(folder) or "en", "look": style["id"] if style else ""}
    text = clean(run(engine, prompt(root, asked, loaded[0][:5000])))
    number = 1
    while (folder / f"lines-v{number}.md").exists():
        number += 1
    (folder / f"lines-v{number}.md").write_bytes(loaded[0].encode("utf-8"))
    _keep(folder, asked, engine)
    texts.replace(folder / texts.LINES, text)
    return folder.name


def _keep(folder: Path, asked: dict[str, str], engine: str) -> None:
    data = json.dumps({"engine": engine, "asked": asked}, ensure_ascii=False, indent=2)
    (folder / NOTES).write_bytes(data.encode("utf-8"))
