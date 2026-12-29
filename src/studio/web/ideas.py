"""The user's own ideas: checking what the page sends, saving it, reading it back."""

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

from . import directions, films, language, styles

KINDS = ("context", "lines")
MAX_LINES = 80
MAX_READ = 200_000
# title: (name shown in errors, longest text allowed)
TEXTS = {
    "title": ("Titlul", 100),
    "context": ("Ce s-a întâmplat", 8000),
    "characters": ("Personajele", 1000),
    "ending": ("Finalul", 1000),
    "mustHave": ("Ce nu trebuie să lipsească", 1000),
    "notes": ("Notele", 2000),
}
TEXT_FILES = ("lines.md", "suggestions.md", "cold-read.md")
RESERVED = {"con", "prn", "aux", "nul"} | {f"{p}{n}" for p in ("com", "lpt") for n in range(10)}


def text(value: object, label: str, limit: int) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{label}: trebuie să fie text.")
    value = value.replace("\r\n", "\n").strip()
    if len(value) > limit:
        raise ValueError(f"{label}: cel mult {limit} de caractere.")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError(f"{label}: conține caractere invalide.") from None
    return value


def clean(body: object) -> dict[str, Any]:
    """The idea as it goes to disk; ValueError carries the Romanian reason."""
    if not isinstance(body, dict):
        raise ValueError("Cerere greșită.")
    kind, film_type = body.get("kind"), body.get("type")
    if kind not in KINDS:
        raise ValueError("Alege: o idee sau replicile.")
    if not isinstance(film_type, str) or film_type not in films.TYPES:
        raise ValueError("Alege tipul filmului.")
    texts = {key: text(body.get(key), *rule) for key, rule in TEXTS.items()}
    if not texts["title"]:
        raise ValueError("Scrie un titlu.")
    lines: list[dict[str, str]] = []
    if kind == "context":
        if not texts["context"]:
            raise ValueError("Povestește ideea sau întâmplarea.")
    else:
        rows = body.get("lines")
        if not isinstance(rows, list) or not rows:
            raise ValueError("Adaugă cel puțin o replică.")
        if len(rows) > MAX_LINES:
            raise ValueError(f"Cel mult {MAX_LINES} de replici.")
        for number, row in enumerate(rows, 1):
            if not isinstance(row, dict):
                raise ValueError("Cerere greșită.")
            who = text(row.get("who"), f"Replica {number}, personajul", 40)
            line = text(row.get("text"), f"Replica {number}, textul", 500)
            if not who or not line:
                raise ValueError(f"Replica {number}: completează personajul și textul.")
            lines.append({"who": who, "text": line})
    keep = body.get("keepExact", True)
    if not isinstance(keep, bool):
        raise ValueError("Cerere greșită.")
    return {
        "version": 1,
        "kind": kind,
        "type": film_type,
        **texts,
        "lines": lines,
        "keepExact": keep,
        "language": language.pick(body.get("language")),
    }


def slugify(title: str) -> str:
    """A folder name: ASCII letters, digits and dashes, never one Windows reserves."""
    plain = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", plain).strip("-")[:50].rstrip("-") or "idee"
    return f"idee-{slug}" if slug in RESERVED | films.WORK_COPIES else slug


def new_folder(root: Path, title: str) -> Path:
    videos = root / "videos"
    videos.mkdir(exist_ok=True)
    base = slug = slugify(title)
    number = 1
    while True:
        try:
            (videos / slug).mkdir()  # fails if anything has this name, so nothing is overwritten
            return videos / slug
        except FileExistsError:
            number += 1
            slug = f"{base}-{number}"


def save(root: Path, body: object) -> str:
    idea = clean(body)
    chosen = body.get("look") if isinstance(body, dict) else None
    style = styles.pick(directions.SHORTS, chosen, idea["type"], root)
    data = json.dumps(idea, ensure_ascii=False, indent=2).encode("utf-8")
    folder = new_folder(root, idea["title"])
    (folder / "idea.json").write_bytes(data)
    (folder / "type.txt").write_bytes(f"{idea['type']}\n".encode())
    styles.save(folder, style, style is not None and styles.ready(root, directions.SHORTS, style))
    language.save(folder, idea["language"])
    return folder.name


def read(root: Path, slug: str) -> dict[str, Any] | None:
    """The saved idea and the texts written from it; None when there is no such idea."""
    folder = next((f for f in films.folders(root) if f.name == slug), None)
    if folder is None:
        return None
    base = folder.resolve()

    def saved(path: Path) -> str | None:
        # resolve() follows links: a file that points outside this folder is not shown
        if not (path.is_file() and path.resolve().is_relative_to(base)):
            return None
        with path.open("rb") as source:
            return source.read(MAX_READ).decode("utf-8-sig", "replace")

    try:
        idea = json.loads(saved(folder / "idea.json") or "")
    except (OSError, ValueError):
        return None
    if not isinstance(idea, dict):
        return None
    names = [*TEXT_FILES, *sorted(f"scripts/{p.name}" for p in folder.glob("scripts/*.md"))]
    files = [
        {"name": name, "text": content}
        for name in names
        if (content := saved(folder / name)) is not None
    ]
    kind, _ = films.film_type(root, folder)
    return {"slug": slug, "type": kind, "idea": idea, "files": files}
