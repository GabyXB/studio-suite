"""The three directions of the studio: generated shorts, edits of real footage, ads.

They stay apart: a film belongs to one direction and is shown and started only there. Edits and
ads are started by their own skills; panel.json in the skill's folder says what the panel may run:
{"script": "scripts/edit.py", "python": "analysis/editing/venv/Scripts/python.exe",
 "actions": ["plan", "stills", "video", "check"], "steps": ["words", "cuts"]}
"python" and "steps" are optional; paths are relative. "actions" are the page's buttons; "steps" are
more commands of the same script, which only Claude may start, from the chat (chat_studio.py).
"""

import json
import re
import sys
from dataclasses import dataclass, replace
from pathlib import Path

SHORTS, EDITS, ADS = "shorts", "montaj", "reclame"
# direction: its skill; the type of its films, where shorts have one of films.TYPES
SKILLS = {EDITS: "video-edit", ADS: "video-ad"}
KINDS = {EDITS: "edit", ADS: "ad"}
# the script that knows the styles beside the package's own look
STYLE_SCRIPTS = {EDITS: "looks.py", ADS: "style.py"}
AD_STYLE = "ad-style.json"  # an ad in one of those styles is written here, not in production.json
ACTIONS = ("plan", "stills", "video", "check")
STEP = re.compile(r"[a-z0-9][a-z0-9_-]{0,39}")


@dataclass
class Tool:
    python: str
    script: Path
    actions: tuple[str, ...]
    steps: tuple[str, ...]

    def command(self, action: str, slug: str) -> list[str]:
        return [self.python, "-X", "utf8", str(self.script), action, f"videos/{slug}"]


def of(folder: Path) -> str:
    """direction.txt decides; without it, the files that only one direction has."""
    try:
        named = (folder / "direction.txt").read_text(encoding="utf-8-sig").strip()
    except (OSError, UnicodeDecodeError):
        named = ""
    if named in (SHORTS, *SKILLS):
        return named
    if (folder / "brief.md").is_file():  # an ad with filmed footage has edit.json too
        return ADS
    return EDITS if (folder / "edit.json").is_file() else SHORTS


def has_skill(root: Path, direction: str) -> bool:
    return (root / ".claude" / "skills" / SKILLS[direction] / "SKILL.md").is_file()


def tool(root: Path, direction: str) -> Tool | None:
    """What the panel may run for this direction; None while its skill does not say."""
    if direction not in SKILLS:
        return None
    home = (root / ".claude" / "skills" / SKILLS[direction]).resolve()
    try:
        said = json.loads((home / "panel.json").read_text(encoding="utf-8-sig"))
        script = (home / said["script"]).resolve()
        actions = tuple(a for a in ACTIONS if a in said["actions"])
        steps = said.get("steps", [])
        if not isinstance(steps, list) or not all(
            isinstance(s, str) and STEP.fullmatch(s) and s not in ACTIONS for s in steps
        ):
            return None
        # not resolved: python.exe of a virtual environment may be a link, and must stay one
        python = root.resolve() / said["python"] if said.get("python") else Path(sys.executable)
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return None
    if not script.is_relative_to(home) or not script.is_file() or not python.is_file():
        return None
    return Tool(str(python), script, actions, tuple(steps)) if actions else None


def styled(folder: Path, tool: Tool) -> Tool:
    """An ad in another style has its own script beside the usual one, with the same commands."""
    own = tool.script.with_name(STYLE_SCRIPTS[ADS])
    if of(folder) == ADS and (folder / AD_STYLE).is_file() and own.is_file():
        return replace(tool, script=own)
    return tool


def status(root: Path) -> dict[str, dict[str, bool]]:
    return {d: {"skill": has_skill(root, d), "commands": tool(root, d) is not None} for d in SKILLS}
