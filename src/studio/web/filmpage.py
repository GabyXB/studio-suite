"""Everything the film page shows, read from the files the workflow already leaves. Read only."""

import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

from .. import elevenlabs
from . import directions, films, language, styles, takes, texts, verdict

SHEETS = {"stills.jpg", "contact.jpg", "detail.jpg"}
MAX_READ = 200_000


def _json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def _text(folder: Path, name: str) -> str | None:
    path = folder / name
    if not path.is_file() or not path.resolve().is_relative_to(folder.resolve()):
        return None
    with path.open("rb") as source:
        return source.read(MAX_READ).decode("utf-8-sig", "replace")


def _url(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _time(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


# ---- idea ----


def _briefs(text: str) -> list[dict[str, str]]:
    """Title and "Pe scurt" of every brief in briefs.md."""
    found = []
    for section in re.split(r"^## ", text, flags=re.M)[1:]:
        title = re.sub(r"^\d+\.\s*", "", section.partition("\n")[0]).split(" (")[0].strip()
        if short := re.search(r"\*\*Pe scurt:\*\*\s*(.+)", section):
            found.append({"title": title, "text": short[1].strip()})
    return found


def _idea(folder: Path, title: str) -> dict[str, Any]:
    briefs = _briefs(_text(folder, "briefs.md") or "")
    chosen = next((b for b in briefs if b["title"].casefold() == title.casefold()), None)
    own = _json(folder / "idea.json")
    given = own.get("lines")
    names = ("cold-read.md", "script.md", "suggestions.md")
    return {
        "own": {k: v for k, v in own.items() if isinstance(v, str) and v},
        "ownLines": [x for x in given if isinstance(x, dict)] if isinstance(given, list) else [],
        "chosen": chosen,
        "briefs": [b for b in briefs if b is not chosen],
        "files": [{"name": n, "text": t} for n in names if (t := _text(folder, n)) is not None],
    }


def _edit(folder: Path) -> dict[str, Any] | None:
    """What edit.json cuts from the footage; None without a readable list of cuts."""
    data = _json(folder / "edit.json")
    cuts = data.get("segments")
    if not isinstance(cuts, list):
        return None
    try:
        seconds = round(sum(cut[1] - cut[0] for cut in cuts), 1)
    except (TypeError, IndexError, KeyError):
        return None
    said = {k: str(data.get(k) or "") for k in ("source", "credit")}
    return {**said, "cuts": len(cuts), "seconds": seconds}


# ---- lines ----


def _words(text: str) -> list[str]:
    return re.findall(r"[\w']+", re.sub(r"[*|]", " ", text).replace("\u2019", "'").casefold())


def _mark(rows: list[dict[str, Any]], production: list[dict[str, Any]]) -> None:
    """Sets "inFilm": are the words of this line, in order, in production.json?

    The director splits lines over shots and adds caption marks, so only words are compared.
    """
    speech: dict[str, list[str]] = {}
    for line in production:
        speech.setdefault(line["who"].casefold(), []).extend(_words(takes.said(line)))
    at: dict[str, int] = {}
    for row in rows:
        who, want = row["who"].casefold(), _words(row["en"])
        have, start = speech.get(who, []), at.get(who, 0)
        places = range(start, len(have) - len(want) + 1)
        found = next((i for i in places if have[i : i + len(want)] == want), None)
        row["inFilm"] = found is not None
        if found is not None:
            at[who] = found + len(want)


# "01  text", "01 Theo: text", "narrator: text"; "Status:" and the like start with a capital
PLAIN = re.compile(r"(?:\d{2}\s+(?:([^:|]{1,30}):\s+)?|([a-z][a-z' ]{0,20}):\s+)(.+)")


def _old_format(folder: Path) -> list[dict[str, Any]]:
    """Lines of a lines.md written before the table with a "Who" column: read only."""
    found: list[dict[str, Any]] = []
    column = None
    for row in (_text(folder, texts.LINES) or "").splitlines():
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if row.startswith("|"):
            if column is None:
                names = [c.lower() for c in cells]
                column = names.index("line") if "line" in names else None
            elif len(cells) > column and not re.fullmatch(r":?-+:?", cells[column]):
                found.append({"who": "", "en": cells[column], "ro": None})
        elif match := PLAIN.fullmatch(row.strip()):
            found.append({"who": match[1] or match[2] or "", "en": match[3], "ro": None})
    return found


def _lines(folder: Path, production: list[dict[str, Any]]) -> dict[str, Any]:
    problem = None
    try:
        locked = texts.lines(folder)
    except ValueError as error:
        locked, problem = None, str(error)
    if locked and locked["rows"]:
        if production:
            _mark(locked["rows"], production)
        return {"source": texts.LINES, **locked}
    rows = [{"who": x["who"], "en": takes.said(x), "ro": None} for x in production]
    source = "production.json" if rows else None
    if not rows and (rows := _old_format(folder)):
        source = "text"
    return {"source": source, "rows": rows, "problem": problem}


def _old(lines: dict[str, Any]) -> bool:
    """Does the film still say something else than lines.md?"""
    return any(row.get("inFilm") is False for row in lines["rows"])


# ---- stills ----


def _stills(root: Path, folder: Path) -> dict[str, Any]:
    build = folder / "build"
    images = sorted((build / "stills").glob("*.jpg"))
    starts: list[Any] = []
    try:
        page = (build / "page" / "production.js").read_text(encoding="utf-8")
        shots = json.loads(page[page.index("{") : page.rindex("}") + 1])["shots"]
        starts = [shot["start"] for shot in shots]
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        pass
    if len(starts) != len(images):  # only some shots were drawn: which ones is not written down
        starts = [None] * len(images)
    loose = [] if images else [p for p in sorted(build.glob("*.jpg")) if p.name not in SHEETS]
    sheet = build / "stills.jpg"
    return {
        "sheet": _url(root, sheet) if sheet.is_file() else None,
        "images": [
            *({"path": _url(root, p), "t": t} for p, t in zip(images, starts, strict=True)),
            *({"path": _url(root, p), "t": None} for p in loose),
        ],
        "old": 0 < _time(sheet) < _time(folder / "production.json"),
    }


# ---- stages ----


def _film_stage(folder: Path, remarks: list[dict[str, Any]], old: bool = False) -> tuple[str, str]:
    final = _time(folder / "final.mp4")
    if not final:
        return "none", "Nerandat"
    if old or final < _time(folder / "production.json"):
        return "wait", "De refăcut"
    if left := sum(not r["done"] for r in remarks):
        return "wait", "O remarcă" if left == 1 else f"{left} remarci"
    return ("done", "Aprobat") if verdict.read(folder)["approved"] else ("wait", "Te așteaptă")


def _voice_stage(folder: Path, production: list[dict[str, Any]]) -> tuple[str, str]:
    if not production:
        return "none", "Nefăcute"
    recorded = [x for x in production if isinstance(x.get("wav"), str)]
    if not recorded:
        made = any((folder / "build" / "voice").glob("*.wav"))
        return ("done", "Gata") if made else ("none", "Nefăcute")
    if missing := sum(not (folder / x["wav"]).is_file() for x in recorded):
        return "wait", f"Lipsesc {missing}"
    return "done", "Gata"


def _remarks(folder: Path) -> dict[str, Any]:
    try:
        return texts.remarks(folder)
    except ValueError as error:
        return {"version": None, "items": [], "problem": str(error)}


def page(root: Path, slug: str) -> dict[str, Any] | None:
    folder = texts.folder(root, slug)
    if folder is None:
        return None
    base = films.film(root, folder)
    data = _json(folder / "production.json")
    production = takes.spoken(data)
    lines, remarks, stills = _lines(folder, production), _remarks(folder), _stills(root, folder)
    idea = _idea(folder, base["title"])
    if lines["source"] == texts.LINES:
        text = ("done", "Gata") if lines["approved"] else ("wait", "Te așteaptă")
    else:
        text = ("done", "În film") if lines["rows"] else ("none", "Nescris")
    if base["final"]:  # rendering writes into the same file, so a hard-linked copy changes too
        base["final"]["linked"] = (folder / "final.mp4").stat().st_nlink > 1
    direction = base["direction"]
    idea["brief"], idea["edit"] = _text(folder, "brief.md"), _edit(folder)
    known = any(idea[k] for k in ("chosen", "briefs", "own", "brief", "edit"))
    stages = {
        "idee": ("done", "Gata") if known else ("none", "Nescris"),
        "replici": text,
        "voci": _voice_stage(folder, production),
        "cadre": ("done", "Gata") if stills["images"] or stills["sheet"] else ("none", "Nefăcute"),
        "film": _film_stage(folder, remarks["items"], _old(lines)),
    }
    if direction != directions.SHORTS and not lines["rows"]:  # its words are in the footage
        del stages["replici"], stages["voci"]
    skill = directions.SKILLS.get(direction)
    keys = ("slug", "title", "type", "direction", "production", "final", "work", "time")
    return {
        **{k: base[k] for k in keys},
        "ready": films.ready(folder, base["type"]),
        "actions": films.actions(root, base["type"]),
        "skill": {"name": skill, "there": directions.has_skill(root, direction)} if skill else None,
        "verdict": verdict.read(folder),
        "ownIdea": base["idea"],
        "idea": idea,
        "lines": lines,
        "cast": takes.cast(root, folder, data),
        "eleven": {
            **elevenlabs.choice(folder),
            "key": elevenlabs.has_key(),
            **_paid(folder, data),
        },
        "language": language.of(folder),
        "style": (styles.of(folder) or {}).get("name"),
        "stills": stills,
        "remarks": remarks,
        "stages": [{"id": k, "state": s, "text": t} for k, (s, t) in stages.items()],
    }


def _paid(folder: Path, data: Any) -> dict[str, Any]:
    """What the paid voices would cost, and the takes that are already made."""
    try:
        bill, made = elevenlabs.bill(data), elevenlabs.whole_takes(folder, data)
    except (elevenlabs.ElevenError, AttributeError):
        return {"scene": False, "takes": 1, "characters": 0, "made": {}}
    place = quote(f"videos/{folder.name}/voice/dubla-")
    for who, row in made.items():
        row["takes"] = [
            {"n": n, "url": f"/files/{place}{quote(who)}-{n}.wav"} for n in row["takes"]
        ]
    return {**bill, "made": made}


def need(folder: Path, base: dict[str, Any], lines: dict[str, Any], data: Any) -> Any:
    """The user's next press for this film: {"text", "stage"}; None when nothing waits for them."""
    if base["work"]:
        return None

    def say(text: str, stage: str) -> dict[str, str]:
        return {"text": text, "stage": stage}

    if base["final"]:
        if any(not r["done"] for r in _remarks(folder)["items"]):
            return say("Apasă „Rezolvă remarcile”.", "film")
        if verdict.read(folder)["approved"]:
            return None
        return say("Vezi filmul, apoi aprobă-l sau lasă o remarcă.", "film")
    if lines.get("approved") is False:
        return say("Citește replicile și apasă „Aprob textul”.", "replici")
    try:
        said = [line for _, line in elevenlabs.spoken(data)]
    except (elevenlabs.ElevenError, AttributeError):
        said = []
    paid = elevenlabs.choice(folder)["engine"] == "elevenlabs"
    if said and (paid or language.of(folder) == "ro"):  # the local voices know no Romanian
        if not all((folder / str(line.get("wav") or "-")).is_file() for line in said):
            return say("Alege vocile și apasă „Fă vocile cu ElevenLabs”.", "voci")
    fresh = base["direction"] != directions.SHORTS and not data
    return say(f"Apasă „{'Fă' if fresh else 'Continuă'} filmul”.", "idee")


def _thumb(root: Path, folder: Path) -> str | None:
    images = sorted((folder / "build" / "stills").glob("*.jpg"))
    images = images or [p for p in sorted((folder / "build").glob("*.jpg")) if p.name not in SHEETS]
    return _url(root, images[min(5, len(images) - 1)]) if images else None


def listing(root: Path) -> dict[str, Any]:
    """The side menu, newest first, work copies last; and the finished films for the previews."""
    rows = []
    for folder in films.folders(root):
        if texts.folder(root, folder.name) is None:
            continue
        base = films.film(root, folder)
        data = _json(folder / "production.json")
        lines = _lines(folder, takes.spoken(data))
        _, text = _film_stage(folder, _remarks(folder)["items"], _old(lines))
        if lines.get("approved") is False:
            text = "Text neaprobat"
        rows.append(
            {
                **{k: base[k] for k in ("slug", "title", "direction", "work", "time")},
                "thumb": _thumb(root, folder),
                "state": "Copie de lucru" if base["work"] else text,
                "need": need(folder, base, lines, data),
                "final": bool(base["final"]),
                "language": language.of(folder),
            }
        )
    rows.sort(key=lambda r: (r["work"], -r["time"]))
    others = {r["slug"] for r in rows if r["direction"] != directions.SHORTS}
    # output/<group>/<number>_<slug>_<type>.mp4: edits and ads are no preview of a short's design
    gallery = [
        f["path"]
        for f in films.gallery(root)
        if re.sub(r"^\d+_", "", f["name"]).rpartition("_")[0] not in others
    ]
    return {"films": rows, "gallery": gallery, "directions": directions.status(root)}
