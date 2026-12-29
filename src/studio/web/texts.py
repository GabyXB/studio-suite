"""The two texts the film page writes: lines.md (the locked lines) and remarks.md.

Every write changes only the cells or rows it must, keeps the rest of the file byte for byte, and
replaces the file in one step. `version` is a fingerprint of the file the page was drawn from.
"""

import hashlib
import json
import math
import os
import re
import secrets
import threading
import time
from pathlib import Path
from typing import Any

from . import films

LINES, REMARKS = "lines.md", "remarks.md"
# the user's own word about the lines: written only by the button, refused to the chat
LINES_APPROVAL = "lines-approval.json"
MAX_LINE, MAX_REMARK, MAX_SECONDS = 500, 1000, 36_000
MAX_FILE = 1 << 20
LOCK = threading.Lock()  # read, compare and write are one step for the panel's own requests
STATUS = re.compile(r"^Status:[^\r\n]*", re.M)
APPROVED = re.compile(r"Status:\s*approved by the user", re.I)
# "Cutia se dă înapoi! **[SETUP]**": a note of the writer behind the words, never spoken
MARK = re.compile(r"\s*\*\*\[[^\[\]*]{1,40}\]\*\*$")
REMARK = re.compile(r"- \[([ xX])\] (\d+):([0-5]\d(?:\.\d)?) (.+)")
REMARKS_HEAD = (
    "# Remarci: {title}\n\n"
    "Timpul este din final.mp4 (minute:secunde). [ ] = de rezolvat, [x] = rezolvat.\n\n"
)


class Changed(Exception):
    """The file is not the one the page was drawn from."""


def folder(root: Path, slug: object) -> Path | None:
    """The film's folder; None for unknown names and for links that lead somewhere else."""
    found = next((f for f in films.folders(root) if f.name == slug), None)
    if found is None or found.resolve() != root.resolve() / "videos" / found.name:
        return None
    return found


def load(path: Path) -> tuple[str, str] | None:
    """(text, version), or None when there is no such file inside its own folder."""
    if not path.is_file() or path.resolve().parent != path.parent.resolve():
        return None
    data = path.read_bytes()
    if len(data) > MAX_FILE:
        raise ValueError(f"{path.name} este prea mare.")
    try:
        return data.decode("utf-8"), hashlib.sha256(data).hexdigest()
    except UnicodeDecodeError:
        raise ValueError(f"{path.name} nu este text UTF-8.") from None


def replace(path: Path, text: str) -> None:
    if path.is_symlink():
        raise ValueError(f"{path.name} este o legătură spre alt loc.")
    temporary = path.with_name(f"{path.name}.{secrets.token_hex(4)}.tmp")
    try:
        temporary.write_bytes(text.encode("utf-8"))
        for attempt in range(5):
            try:
                os.replace(temporary, path)
                break
            except PermissionError:  # Windows: another program is reading the file right now
                if attempt == 4:
                    raise
                time.sleep(0.05)
    finally:
        temporary.unlink(missing_ok=True)


def _one_line(value: object, label: str, limit: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{label}: trebuie să fie text.")
    value = " ".join(value.split())
    if len(value) > limit:
        raise ValueError(f"{label}: cel mult {limit} de caractere.")
    if not value.isprintable():
        raise ValueError(f"{label}: conține caractere invalide.")
    return value


# ---- lines.md ----


def _cells(row: str) -> list[tuple[int, int]]:
    """Where each cell of a table row starts and ends; `\\|` is text, not a border."""
    if not row.startswith("|"):
        return []
    borders = [m.start() for m in re.finditer(r"(?<!\\)\|", row)]
    return [(a + 1, b) for a, b in zip(borders, borders[1:], strict=False)]


def _table(text: str) -> tuple[int, list[dict[str, Any]]]:
    """(where the table starts, its rows with the position of the English and Romanian cells)."""
    rows: list[dict[str, Any]] = []
    columns: dict[str, int] = {}
    start = at = 0
    for raw in text.splitlines(keepends=True):
        row, here = raw.rstrip("\r\n"), at
        at += len(raw)
        cells = _cells(row)
        values = [row[a:b].replace("\\|", "|").strip() for a, b in cells]
        if not columns:
            names = [v.lower() for v in values]
            if "who" in names and "line" in names:
                columns = {n: names.index(n) for n in ("who", "line", "romanian") if n in names}
                start = here
            continue
        if not cells:
            break
        if all(re.fullmatch(r":?-+:?", v) for v in values):
            continue
        if len(values) <= max(columns.values()):
            raise ValueError("Tabelul din lines.md are un rând incomplet.")
        spans = {
            key: (here + cells[columns[name]][0], here + cells[columns[name]][1])
            for key, name in (("en", "line"), ("ro", "romanian"))
            if name in columns
        }
        rows.append(
            {
                "who": values[columns["who"]],
                "en": MARK.sub("", values[columns["line"]]),
                "mark": (MARK.search(values[columns["line"]]) or [""])[0],
                "ro": values[columns["romanian"]] if "romanian" in columns else None,
                "spans": spans,
            }
        )
    return start, rows


def _spoken(rows: list[dict[str, Any]]) -> str:
    """A fingerprint of who says what. A new translation does not change it."""
    said = json.dumps([[row["who"], row["en"]] for row in rows], ensure_ascii=False)
    return hashlib.sha256(said.encode("utf-8", "surrogatepass")).hexdigest()


def _approved(folder: Path, rows: list[dict[str, Any]]) -> bool:
    try:
        loaded = load(folder / LINES_APPROVAL)
        saved = json.loads(loaded[0]) if loaded else None
    except (OSError, ValueError, RecursionError):
        return False
    return bool(rows) and isinstance(saved, dict) and saved.get("lines") == _spoken(rows)


def claims(text: str) -> bool:
    """Does lines.md say that the user approved it? Agents read this row; it proves nothing."""
    return any(APPROVED.match(row[0]) for row in STATUS.finditer(text))


def approves(folder: Path, text: str) -> bool:
    """Did the user approve exactly the lines of this text?"""
    try:
        return _approved(folder, _table(text)[1])
    except ValueError:
        return False


def lines(folder: Path) -> dict[str, Any] | None:
    loaded = load(folder / LINES)
    if loaded is None:
        return None
    text, version = loaded
    _, rows = _table(text)
    approved = _approved(folder, rows)
    return {
        "version": version,
        "approved": approved,
        "claimed": not approved and claims(text),
        "rows": [{k: row[k] for k in ("who", "en", "ro")} for row in rows],
    }


def _open(path: Path, version: object) -> str:
    loaded = load(path)
    if loaded is None or loaded[1] != version:
        raise Changed(f"{path.name} s-a schimbat între timp.")
    return loaded[0]


def _with_status(text: str, status: str) -> str:
    line = f"Status: {status}"
    if STATUS.search(text):
        return STATUS.sub(lambda _: line, text, count=1)
    start, _ = _table(text)
    end = "\r\n" if "\r\n" in text else "\n"
    return f"{text[:start]}{line}{end}{end}{text[start:]}"


def save_lines(folder: Path, version: object, edits: object) -> None:
    """edits: [{"n": row from 0, "en": text, "ro": text}]. New English withdraws the approval."""
    if not isinstance(edits, list) or not edits:
        raise ValueError("Nu ai schimbat nicio replică.")
    with LOCK:
        text = _open(folder / LINES, version)
        _, rows = _table(text)
        changes: dict[tuple[int, int], str] = {}
        spoken = False
        for edit in edits:
            n = edit.get("n") if isinstance(edit, dict) else None
            if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < len(rows):
                raise ValueError("Replică necunoscută.")
            for key in ("en", "ro"):
                if key not in edit or key not in rows[n]["spans"]:
                    continue
                value = _one_line(edit[key], f"Replica {n + 1}", MAX_LINE)
                if key == "en" and not value:
                    raise ValueError(f"Replica {n + 1}: textul rostit este gol.")
                if value != rows[n][key]:
                    mark = rows[n]["mark"] if key == "en" else ""
                    cell = (value + mark).replace("|", "\\|")
                    changes[rows[n]["spans"][key]] = f" {cell} "
                    spoken = spoken or key == "en"
        for (a, b), value in sorted(changes.items(), reverse=True):
            text = text[:a] + value + text[b:]
        status = STATUS.search(text)
        if spoken and status and APPROVED.match(status[0]):
            today = time.strftime("%Y-%m-%d")
            text = _with_status(text, f"changed on {today}, not yet approved by the user.")
        if changes:
            replace(folder / LINES, text)


def approve(folder: Path, version: object, approved: object) -> None:
    if not isinstance(approved, bool):
        raise ValueError("Cerere greșită.")
    with LOCK:
        text = _open(folder / LINES, version)
        rows = _table(text)[1]
        if not rows:
            raise ValueError("lines.md nu are replici de aprobat.")
        today = time.strftime("%Y-%m-%d")
        status = "approved by the user" if approved else "approval withdrawn by the user"
        said = {"lines": _spoken(rows) if approved else None, "at": today}
        replace(folder / LINES_APPROVAL, json.dumps(said, indent=2) + "\n")
        replace(folder / LINES, _with_status(text, f"{status} on {today}."))


# ---- remarks.md ----


def remarks(folder: Path) -> dict[str, Any]:
    """Rows the page cannot read stay in the file and are left alone."""
    loaded = load(folder / REMARKS)
    if loaded is None:
        return {"version": None, "items": []}
    items = []
    for number, row in enumerate(loaded[0].splitlines()):
        if found := REMARK.fullmatch(row.rstrip()):
            done, minutes, seconds, text = found.groups()
            t = int(minutes) * 60 + float(seconds)
            items.append({"line": number, "t": t, "text": text, "done": done != " "})
    return {"version": loaded[1], "items": items}


def add_remark(folder: Path, title: str, seconds: object, text: object) -> None:
    if (
        isinstance(seconds, bool)
        or not isinstance(seconds, int | float)
        or not math.isfinite(seconds)
        or not 0 <= seconds <= MAX_SECONDS
    ):
        raise ValueError("Secunda nu este bună.")
    said = _one_line(text, "Remarca", MAX_REMARK)
    if not said:
        raise ValueError("Scrie remarca întâi.")
    tenths = int(seconds * 10)
    row = f"- [ ] {tenths // 600}:{tenths // 10 % 60:02d}.{tenths % 10} {said}"
    with LOCK:
        path = folder / REMARKS
        loaded = load(path)
        if loaded is None and path.exists():
            raise ValueError("remarks.md nu se poate citi.")
        old = loaded[0] if loaded else REMARKS_HEAD.format(title=" ".join(title.split()))
        end = "\r\n" if "\r\n" in old else "\n"
        replace(path, old + ("" if not old or old.endswith("\n") else end) + row + end)


def mark_remark(folder: Path, version: object, line: object, done: object) -> None:
    if not isinstance(done, bool) or not isinstance(line, int) or isinstance(line, bool):
        raise ValueError("Cerere greșită.")
    with LOCK:
        rows = _open(folder / REMARKS, version).splitlines(keepends=True)
        if not 0 <= line < len(rows) or not REMARK.fullmatch(rows[line].rstrip()):
            raise ValueError("Remarcă necunoscută.")
        rows[line] = f"- [{'x' if done else ' '}]{rows[line][5:]}"
        replace(folder / REMARKS, "".join(rows))
