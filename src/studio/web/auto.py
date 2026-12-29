"""The buttons that let Claude work alone: "Fă filmul", "Continuă filmul", "Rezolvă remarcile".

Each one opens a conversation of the panel's chat and sends the first message, so the work has the
chat's limits (chat_guard.py), can be watched live and is stopped with the chat's Stop.
"""

from pathlib import Path
from typing import Any

from . import custom, directions, films, ideas, language, styles, texts, verdict
from .chat import ChatError, Chats

LENGTHS = {
    "auto": "whatever fits this film type",
    "short": "near the lower limit of this film type",
    "long": "near the upper limit of this film type",
}
RULES = """\
- Do not ask the user questions. Work in order and start the agent that workflow.md names for each \
step, always the cold reader. If something is refused or missing, do what can be done without it \
and say so at the end.
- One film only, of this direction only.
- The user alone approves the finished film, in the panel. Never write that they approved it.
- Nothing is published. At the end tell the user in Romanian, briefly: the film's folder, what \
`check` measured, what you could not verify."""
STOP = "- Stop after step 4 of workflow.md: the user reads lines.md and approves it in the panel."
NO_STOP = "- The user asked for no stops: skip step 5 of workflow.md and go on to step 11."


def _start(chats: Chats, title: str, text: str, film: str | None) -> dict[str, Any]:
    talk = chats.create()
    try:
        chats.rename(talk["id"], title[:100])
        chats.send(talk["id"], text, (), film)
    except ChatError:
        chats.discard(talk["id"])  # nothing was said in it
        raise
    return {"chat": talk["id"]}


def _keep(style: dict[str, Any]) -> str:
    return (
        f"- Write videos/<film>/{styles.NAME} with the id {style['id']} on its first line and the "
        "style above on the second, so later steps know it."
    )


def make(chats: Chats, body: dict[str, Any]) -> dict[str, Any]:
    return _start(chats, *compose(chats.root, body), None)


def new_style(chats: Chats, body: dict[str, Any]) -> dict[str, Any]:
    """A style from a description or a video: the panel measures, Claude writes it down."""
    key, source = custom.intake(chats.root, body)
    title = f"Stil nou: {source['name'] or source['description'][:60] or source['link'] or 'video'}"
    started = _start(chats, title[:100], custom.task(chats.root, key, source), None)
    custom.save(chats.root, key, source, started["chat"])
    return {**started, "id": f"x-{key}"}


def compose(root: Path, body: dict[str, Any]) -> tuple[str, str]:
    """(title, message) of a new short: a design and, maybe, an idea, a character, a length."""
    kind, length, show = body.get("type"), body.get("length", "auto"), body.get("showLines", False)
    if not isinstance(kind, str) or kind not in films.TYPES:
        raise ValueError("Alege designul filmului.")
    if not isinstance(length, str) or length not in LENGTHS or not isinstance(show, bool):
        raise ValueError("Cerere greșită.")
    idea = " ".join(ideas.text(body.get("direction"), "Direcția", 1000).split())
    character = " ".join(ideas.text(body.get("character"), "Personajul", 200).split())
    style = styles.pick(directions.SHORTS, body.get("look"), kind, root)
    known = style is not None and styles.ready(root, directions.SHORTS, style)
    if style and style["id"] in styles.STYLES and not known:
        raise ValueError(f"Pachetul stilului „{style['name']}” lipsește din proiect.")
    code = language.pick(body.get("language"))
    asked = idea or "No idea given: start with step 0 of workflow.md and find one not used before."
    rows = [
        f"/video-{kind} {asked}",
        "",
        "Started with the panel's button for a whole film. Follow workflow.md.",
        *([f"- Character wanted by the user: {character}"] if character else []),
        f"- Length: {LENGTHS[length]}.",
        f"- {language.line(code)}",
        f"- Write videos/<film>/{language.NAME} with only the word {code} in it.",
        *([f"- {styles.line(style, known)}", _keep(style)] if style else []),
        STOP if show else NO_STOP,
        RULES,
    ]
    return f"Film nou: {idea or kind}"[:100], "\n".join(rows)


def go_on(chats: Chats, root: Path, folder: Path) -> dict[str, Any]:
    """The next steps of a film that exists: from its idea, its approved text or its remarks."""
    slug, title = folder.name, films.film(root, folder)["title"]
    place, direction = f"videos/{slug}", directions.of(folder)
    kind, _ = films.film_type(root, folder)
    left = [r for r in texts.remarks(folder)["items"] if not r["done"]]
    if direction != directions.SHORTS:
        skill = directions.SKILLS[direction]
        if not directions.has_skill(root, direction):
            raise ValueError(f"Comanda /{skill} nu este gata încă.")
        order = f"/{skill} {place}"
    elif kind:
        order = f"/video-{kind} {place}"
    else:
        raise ValueError("Filmul nu are un tip cunoscut.")
    if verdict.version(folder):
        if not left:
            raise ValueError("Filmul e randat și nu are remarci de rezolvat.")
        task = (
            f"The film exists. Fix only the open remarks in {place}/remarks.md (rows with [ ]; the "
            "times are seconds of final.mp4), change nothing else, then render and check again. "
            "Leave the rows open: the user closes them after watching."
        )
    elif direction != directions.SHORTS:
        task = f"Start from {place}/brief.md. Continue from the first step that is not done."
    else:
        lines = texts.lines(folder)
        if lines and not lines["approved"]:
            raise ValueError("Aprobă întâi replicile.")
        if lines:
            task = "The user approved lines.md in the panel. Continue with step 6 of workflow.md, "
            task += "or with the first later step that is not done. Do not change the lines."
        elif (folder / "idea.json").is_file():
            task = f"The user's own idea is in {place}/idea.json: skip step 1.\n{STOP}"
        else:
            task = "Continue from the first step of workflow.md that is not done."
    if code := language.of(folder):
        task += f"\n- {language.line(code, direction == directions.EDITS)}"
    if (style := styles.of(folder)) and not verdict.version(folder):
        task += f"\n- {styles.line(style, styles.ready(root, direction, style))}"
    text = f"{order}\n\nStarted with the panel's button for this film. {task}\n{RULES}"
    return _start(chats, f"{'Remarci' if left else 'Continuă'}: {title}", text, slug)
