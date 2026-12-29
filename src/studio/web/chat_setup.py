"""How the chat's Claude Code is started: flags, environment, settings, agents, instructions.

Three separate barriers, so that one mistake is not enough:
1. --tools: there is no shell, web or other tool in the session, for subagents neither.
2. chat_guard.py: asked before every tool call, from the main conversation and from subagents.
3. The CLI's own rules here: "dontAsk" refuses whatever is not allowed (writes outside videos/,
   reads outside the project).
Only the "project" settings are loaded: the user's own settings, hooks, plugins and permissions,
and .claude/settings.local.json, stay out.
"""

import json
import os
import shutil
from pathlib import Path
from typing import Any

from .chat_guard import APPROVAL, STUDIO_TOOL, VOICE_CHOICE, skills
from .texts import LINES_APPROVAL

MODELS = {"opus": "Opus", "sonnet": "Sonnet", "haiku": "Haiku", "fable": "Fable"}
DEFAULT_MODEL = "opus"
TOOLS = ("Read", "Write", "Edit", "Glob", "Grep", "Agent", "Skill")
BLOCKED = ("Bash", "PowerShell", "WebFetch", "WebSearch", "NotebookEdit", "Monitor")
SECRET = ("**/.env", "**/.env.*", "**/.env*", "**/*.env")
# built-in commands that only talk about this conversation; the others can change settings or files
COMMANDS = ("compact", "context", "usage")
PROMPT = f"""\
# You are in the chat of the Studio Suite panel
The user talks to you from a web page. Answer in the user's language, in Markdown.
This chat may change only the films. These limits are enforced by the panel; do not look for a way
around a refusal, tell the user what was refused.
- Read: files of this project, never .env files.
- Write and Edit: only .json, .md and .txt files inside videos/<film>/ (not in build/).
- There is no shell, no web and no Python. Where a skill, an agent file or workflow.md says
  `uv run python ...`, `python -X utf8 ...` or `voices.py` / `variety.py`, call the tool
  `{STUDIO_TOOL}` instead: {{"action": "plan|stills|video|check|voices|variety_deal|variety_check|
  variety_used|variety_rejected", "film": "<folder name in videos/>", "options": {{...}}}}.
  Write videos/<film>/type.txt (the film type, for example what-if) before the first plan.
- Edits of real footage (/video-edit): the steps that its SKILL.md starts with `$PY $S <step>` are
  actions of the same tool: words, cuts, draft, prep and sound, besides the four above. The clip and
  the language go in options: {{"source": "raw/clip.mp4", "language": "en"}}; the clip must be in
  this project. A new folder needs direction.txt with the word montaj, and brief.md, first.
  Other scripts, such as analysis/sort_output.py, cannot run here: tell the user.
- Never write approval.json or lines-approval.json, and never write in lines.md that the user
  approved it: the user approves the lines and the film with the buttons on the film's page. If the
  user says "ok" to the lines here, ask them to press „Aprob textul”.
- ffmpeg commands (contact sheets) cannot run here: look at build/stills.jpg, or make detailed
  stills with the options shot and at.
- One studio job runs at a time, also shared with the panel's buttons; the call waits for its turn.
- Subagents have the same limits and the same studio tool. Tell them so when you start one.
- A line "[Panel: ...]" before a message is written by the panel, not by the user.
"""


def _agent(path: Path) -> tuple[str, dict[str, Any]] | None:
    """A project agent with its shell replaced by the studio tool; None when it is not readable."""
    try:
        _, head, body = path.read_text(encoding="utf-8-sig").split("---\n", 2)
    except (OSError, ValueError):
        return None
    fields = {k.strip(): v.strip() for k, _, v in (x.partition(":") for x in head.splitlines())}
    if not fields.get("name") or not fields.get("description"):
        return None
    asked = [t.strip() for t in fields.get("tools", "").split(",") if t.strip()] or list(TOOLS)
    tools = [t for t in asked if t in TOOLS]
    if "Bash" in asked or "tools" not in fields:
        tools.append(STUDIO_TOOL)
    note = "\n\n" + PROMPT if STUDIO_TOOL in tools or "Write" in tools else ""
    agent: dict[str, Any] = {
        "description": fields["description"],
        "prompt": body.strip() + note,
        "tools": tools,
    }
    agent.update({k: fields[k] for k in ("model", "effort") if fields.get(k)})
    return fields["name"], agent


def agents(root: Path) -> dict[str, Any]:
    return dict(a for p in sorted((root / ".claude/agents").glob("*.md")) if (a := _agent(p)))


def settings() -> dict[str, Any]:
    return {
        "permissions": {
            "deny": [
                *(f"{tool}({pattern})" for tool in ("Read", "Edit") for pattern in SECRET),
                f"Edit(videos/*/{APPROVAL})",
                f"Edit(videos/*/{LINES_APPROVAL})",
                f"Edit(videos/*/{VOICE_CHOICE})",
                *BLOCKED,
            ],
            "disableBypassPermissionsMode": "disable",
        },
        "disableSkillShellExecution": True,
        "enableAllProjectMcpServers": False,
    }


def command(root: Path, data: Path, model: str, session: str | None) -> list[str]:
    """Long values go through files in the panel's own folder, so no quoting can break them."""
    claude = shutil.which("claude")
    if not claude:
        raise FileNotFoundError("Nu găsesc comanda „claude”. Instalează Claude Code.")
    data.mkdir(parents=True, exist_ok=True)
    files = {
        "agents.json": json.dumps(agents(root)),
        "settings.json": json.dumps(settings()),
        "mcp.json": json.dumps({"mcpServers": {"studio": {"type": "sdk", "name": "studio"}}}),
        "prompt.md": PROMPT,
    }
    for name, text in files.items():
        (data / name).write_text(text, encoding="utf-8")
    allowed = ["Agent", "Edit(videos/**)", STUDIO_TOOL, *(f"Skill({s})" for s in skills(root))]
    return [
        claude,
        "-p",
        *("--input-format", "stream-json", "--output-format", "stream-json"),
        *("--verbose", "--include-partial-messages", "--forward-subagent-text"),
        *("--model", model if model in MODELS else DEFAULT_MODEL),
        *("--setting-sources", "project"),
        *("--settings", str(data / "settings.json")),
        *("--strict-mcp-config", "--mcp-config", str(data / "mcp.json")),
        *("--agents", str(data / "agents.json")),
        *("--append-system-prompt-file", str(data / "prompt.md")),
        *("--permission-mode", "dontAsk"),
        *("--tools", ",".join(TOOLS)),
        *("--allowedTools", ",".join(allowed)),
        *("--disallowedTools", ",".join(BLOCKED)),
        *(("--resume", session) if session else ()),
    ]


def environment() -> dict[str, str]:
    """Without API keys (the subscription is used) and without traces of a Claude Code around us."""
    keep = ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN")
    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper() in keep or not k.upper().startswith(("CLAUDE", "ANTHROPIC_"))
    }
    return {
        **env,
        "CLAUDE_CODE_EMIT_SESSION_STATE_EVENTS": "1",
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",  # its notes are written outside videos/
        # subagents and long studio jobs stay inside the turn, so Stop reaches them
        "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1",
        "CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS": "0",
    }
