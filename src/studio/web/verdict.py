"""The user's approval of a finished film: videos/<film>/approval.json.

Only a click in the panel writes it; the chat's guard refuses this name. It is tied to one
final.mp4: after a new render the film waits for the user again. Nothing is published.
"""

import json
import time
from pathlib import Path
from typing import Any

from . import texts

NAME = "approval.json"


def version(folder: Path) -> str | None:
    """Which final.mp4 this is, without reading all of it."""
    try:
        info = (folder / "final.mp4").stat()
    except OSError:
        return None
    return f"{info.st_size}-{info.st_mtime_ns}"


def read(folder: Path) -> dict[str, Any]:
    """{"version", "approved", "at", "older"}; older: an earlier render had been approved."""
    now = version(folder)
    try:
        loaded = texts.load(folder / NAME)
        saved = json.loads(loaded[0]) if loaded else {}
        approved, at = saved.get("final"), saved.get("at")
    except (OSError, ValueError, AttributeError, RecursionError):
        approved = at = None
    same = now is not None and approved == now
    return {
        "version": now,
        "approved": same,
        "at": at if isinstance(at, str) and approved else None,
        "older": bool(approved) and not same,
    }


def withdraw(folder: Path) -> None:
    """A new remark means the film is not approved any more."""
    if read(folder)["approved"] and any(not r["done"] for r in texts.remarks(folder)["items"]):
        save(folder, version(folder), False)


def save(folder: Path, seen: object, approved: object) -> None:
    """`seen`: the version the page was showing, so nobody approves a film they did not see."""
    if not isinstance(approved, bool):
        raise ValueError("Cerere greșită.")
    with texts.LOCK:
        now = version(folder)
        if now is None:
            raise ValueError("Filmul nu este randat încă.")
        if seen != now:
            raise texts.Changed("Filmul s-a schimbat între timp. Uită-te la versiunea nouă.")
        if approved and any(not r["done"] for r in texts.remarks(folder)["items"]):
            raise ValueError("Mai sunt remarci nerezolvate la film.")
        said = {"final": now if approved else None, "at": time.strftime("%Y-%m-%d")}
        texts.replace(folder / NAME, json.dumps(said, indent=2) + "\n")
