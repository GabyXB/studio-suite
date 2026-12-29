"""The three directions, new edits and ads, the approval and the buttons that start Claude."""

import json
import os
import sys
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from test_web import ask, put
from test_web_chat_page import panel  # noqa: F401  (a fixture)

from studio.web import chat_guard, chat_studio, directions, films, projects, verdict
from studio.web.server import Refused, Server

AD = {"direction": "reclame", "title": "Snipers", "product": "Clipuri", "promise": "Repede"}
EDIT = {"direction": "montaj", "title": "Interviu", "message": "Vino", "rights": "a mea"}


@pytest.fixture
def web(panel: Server) -> Iterator[Server]:  # noqa: F811
    put(panel.root / ".claude/skills/video-what-if/SKILL.md", "x")
    put(panel.root / "raw/filmari/a.mp4", "film")
    yield panel


def post(web: Server, path: str, body: object) -> tuple[int, dict[str, Any]]:
    status, _, data = ask(web, path, "POST", body, {"X-Studio": "1"})
    return status, json.loads(data)


def get(web: Server, path: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(ask(web, path)[2])
    return data


def skill(root: Path, name: str, **more: object) -> None:
    home = root / ".claude/skills" / name
    put(home / "SKILL.md", "x")
    put(home / "scripts/run.py", "print('run')")
    said = {"script": "scripts/run.py", "actions": ["stills", "video", "check"], **more}
    put(home / "panel.json", json.dumps(said))


def said(web: Server, talk: str) -> str:
    events = web.chats.get(talk).load()
    return str(next(e["text"] for e in events if e["type"] == "user"))


# ---- directions ----


def test_direction_from_files(tmp_path: Path) -> None:
    assert directions.of(tmp_path) == "shorts"
    put(tmp_path / "edit.json", "{}")
    assert directions.of(tmp_path) == "montaj"
    put(tmp_path / "brief.md", "x")
    assert directions.of(tmp_path) == "reclame"
    put(tmp_path / "direction.txt", "montaj\n")
    assert directions.of(tmp_path) == "montaj"
    put(tmp_path / "direction.txt", "altceva")
    assert directions.of(tmp_path) == "reclame"


def test_listing_keeps_directions_apart(web: Server) -> None:
    put(web.root / "videos/mike/edit.json", '{"segments": [[1, 2.5, 1], [4, 5, 1]]}')
    put(web.root / "videos/ad/brief.md", "# Reclamă: Snipers\n")
    data = get(web, "/api/studio")
    assert {f["slug"]: f["direction"] for f in data["films"]} == {
        "goat": "shorts",
        "mike": "montaj",
        "ad": "reclame",
    }
    assert next(f["title"] for f in data["films"] if f["slug"] == "ad") == "Snipers"
    assert data["directions"]["montaj"] == {"skill": False, "commands": False}
    page = get(web, "/api/film/mike")
    assert (page["idea"]["edit"]["cuts"], page["idea"]["edit"]["seconds"]) == (2, 2.5)
    assert [s["id"] for s in page["stages"]] == ["idee", "cadre", "film"]
    assert len(get(web, "/api/film/goat")["stages"]) == 5


def test_panel_json(web: Server) -> None:
    root = web.root
    put(root / "videos/mike/edit.json", "{}")
    folder = root / "videos/mike"
    assert films.film_type(root, folder) == (None, "")
    skill(root, "video-edit")
    assert films.film_type(root, folder)[0] == "edit"
    args = films.command(root, "edit", "stills", "mike")
    assert args[0] == sys.executable and args[-2:] == ["stills", "videos/mike"]
    with pytest.raises(FileNotFoundError):
        films.command(root, "edit", "plan", "mike")
    with pytest.raises(Refused):
        web.jobs.add("mike", "plan", None, None, None)
    web.jobs.add("mike", "stills", None, None, None)
    # shorts are not touched by it
    assert films.film_type(root, root / "videos/goat")[0] == "what-if"


@pytest.mark.parametrize(
    "bad",
    [
        {"script": "../video-what-if/SKILL.md"},
        {"script": "missing.py"},
        {"python": "missing/python"},
        {"actions": ["rm"]},
        {"actions": None},
    ],
)
def test_panel_json_refused(web: Server, bad: dict[str, object]) -> None:
    skill(web.root, "video-ad", **bad)
    assert directions.tool(web.root, "reclame") is None


def test_chat_cannot_point_an_edit_outside(web: Server) -> None:
    root = web.root
    skill(root, "video-edit")
    given = {"action": "stills", "film": "mike"}
    put(root / "videos/mike/edit.json", '{"source": "raw/filmari/a.mp4", "credit": "x: https://y"}')
    assert chat_studio.parse(root, films.command, given).kind == "edit"
    put(root / "videos/mike/edit.json", '{"broll": [{"file": "../../secret.mp4"}]}')
    with pytest.raises(chat_guard.Denied):
        chat_studio.parse(root, films.command, given)


# ---- new edits and ads ----


def test_new_ad(web: Server) -> None:
    status, made = post(web, "/api/projects", {**AD, "length": "15", "notes": "a\n## b"})
    assert (status, made) == (201, {"slug": "snipers"})
    folder = web.root / "videos/snipers"
    text = (folder / "brief.md").read_text(encoding="utf-8")
    assert "## Dovada, cu sursa\n> lipsește" in text and "\n> ## b" in text
    assert directions.of(folder) == "reclame"
    assert post(web, "/api/projects", {**AD, "length": "15"})[1] == {"slug": "snipers-2"}


def test_new_edit_uses_only_listed_footage(web: Server) -> None:
    put(web.root / "raw/arhiva/old.mp4", "x")
    assert [f["path"] for f in get(web, "/api/footage")["footage"]] == ["raw/filmari/a.mp4"]
    good = {**EDIT, "length": "auto", "source": "raw/filmari/a.mp4"}
    assert post(web, "/api/projects", good)[0] == 201
    assert "> raw/filmari/a.mp4" in (web.root / "videos/interviu/brief.md").read_text("utf-8")
    for source in ("raw/arhiva/old.mp4", "../a.mp4", None):
        assert post(web, "/api/projects", {**good, "source": source})[0] == 400


@pytest.mark.parametrize(
    "change", [{"title": " "}, {"promise": ""}, {"length": "99"}, {"direction": "shorts"}]
)
def test_project_refused(web: Server, change: dict[str, object]) -> None:
    before = len(films.folders(web.root))
    assert post(web, "/api/projects", {**AD, "length": "15", **change})[0] == 400
    assert len(films.folders(web.root)) == before


def test_no_raw_folder(tmp_path: Path) -> None:
    assert projects.footage(tmp_path) == []


# ---- the user's approval ----


def test_approval_belongs_to_one_render(web: Server) -> None:
    folder = web.root / "videos/goat"
    assert post(web, "/api/verdict", {"slug": "goat", "version": None, "approved": True})[0] == 400
    put(folder / "final.mp4", "one")
    page = get(web, "/api/film/goat")
    assert page["stages"][-1]["text"] == "Te așteaptă"
    order = {"slug": "goat", "version": page["verdict"]["version"], "approved": True}
    status, page = post(web, "/api/verdict", order)
    assert status == 200 and page["verdict"]["approved"]
    assert page["stages"][-1] == {"id": "film", "state": "done", "text": "Aprobat"}
    put(folder / "final.mp4", "a new render")
    page = get(web, "/api/film/goat")
    assert page["verdict"]["older"] and not page["verdict"]["approved"]
    assert page["stages"][-1]["text"] == "Te așteaptă"
    assert post(web, "/api/verdict", order)[0] == 409  # the page showed the old one


def test_approval_waits_for_remarks_and_can_be_withdrawn(web: Server) -> None:
    folder = web.root / "videos/goat"
    put(folder / "final.mp4", "one")
    put(folder / "remarks.md", "- [ ] 0:01.0 Mai lent\n")
    order = {"slug": "goat", "version": verdict.version(folder), "approved": True}
    assert post(web, "/api/verdict", order)[0] == 400
    put(folder / "remarks.md", "- [x] 0:01.0 Mai lent\n")
    assert post(web, "/api/verdict", order)[0] == 200
    assert not post(web, "/api/verdict", {**order, "approved": False})[1]["verdict"]["approved"]


@pytest.mark.parametrize("name", ["approval.json", "Approval.JSON"])
def test_claude_cannot_approve(web: Server, name: str) -> None:
    with pytest.raises(chat_guard.Denied):
        chat_guard.check(web.root, "Write", {"file_path": f"videos/goat/{name}", "content": "{}"})


def test_broken_approval_is_no_approval(web: Server) -> None:
    folder = web.root / "videos/goat"
    put(folder / "final.mp4", "one")
    for text in ("[]", "{", '{"final": null}'):
        put(folder / "approval.json", text)
        assert not verdict.read(folder)["approved"]


# ---- the buttons that start Claude ----


def test_make_a_film(web: Server) -> None:
    order = {"type": "what-if", "direction": "o capră\nşi luna", "character": "", "length": "short"}
    status, made = post(web, "/api/make", order)
    assert status == 202
    text = said(web, made["chat"])
    assert text.startswith("/video-what-if o capră şi luna\n")
    assert "no stops" in text and "near the lower limit" in text and "Character" not in text
    text = said(web, post(web, "/api/make", {"type": "what-if", "showLines": True})[1]["chat"])
    assert "No idea given" in text and "Stop after step 4" in text


@pytest.mark.parametrize("bad", [{"type": "edit"}, {"type": "what-if", "length": "x"}])
def test_make_refused(web: Server, bad: dict[str, object]) -> None:
    assert post(web, "/api/make", bad)[0] == 400
    assert web.chats.list() == []


def test_refused_start_leaves_no_conversation(web: Server) -> None:
    # paper-collage has no skill in this folder, so the chat refuses the command
    assert post(web, "/api/make", {"type": "paper-collage"})[0] == 400
    assert web.chats.list() == [] and not list(web.chats.data.glob("*/meta.json"))


def test_continue(web: Server) -> None:
    folder = web.root / "videos/goat"
    head = "Status: {}\n\n| Who | Line |\n|---|---|\n| a | Hi |\n"
    put(folder / "lines.md", head.format("not yet"))
    status, answer = post(web, "/api/continue", {"slug": "goat"})
    assert (status, answer["error"]) == (400, "Aprobă întâi replicile.")
    put(folder / "lines.md", head.format("approved by the user on 2026-12-27."))
    assert post(web, "/api/continue", {"slug": "goat"})[0] == 400  # only written in the file
    version = get(web, "/api/film/goat")["lines"]["version"]
    order = {"slug": "goat", "version": version, "approved": True}
    assert post(web, "/api/approve", order)[0] == 200
    text = said(web, post(web, "/api/continue", {"slug": "goat"})[1]["chat"])
    assert text.startswith("/video-what-if videos/goat\n") and "step 6" in text
    put(folder / "final.mp4", "one")
    assert post(web, "/api/continue", {"slug": "goat"})[0] == 400
    put(folder / "remarks.md", "- [ ] 0:01.0 Mai lent\n")
    text = said(web, post(web, "/api/continue", {"slug": "goat"})[1]["chat"])
    assert "Fix only the open remarks" in text


def test_ads_wait_for_their_skill(web: Server) -> None:
    post(web, "/api/projects", {**AD, "length": "30"})
    status, answer = post(web, "/api/continue", {"slug": "snipers"})
    assert status == 400 and "/video-ad" in answer["error"]
    skill(web.root, "video-ad")
    os.utime(web.root / "videos/snipers")
    text = said(web, post(web, "/api/continue", {"slug": "snipers"})[1]["chat"])
    assert text.startswith("/video-ad videos/snipers\n")


def test_new_remark_withdraws_the_approval(web: Server) -> None:
    put(web.root / "videos/goat/final.mp4", "one")
    order = {"slug": "goat", "version": verdict.version(web.root / "videos/goat"), "approved": True}
    assert post(web, "/api/verdict", order)[1]["verdict"]["approved"]
    page = post(web, "/api/remarks", {"slug": "goat", "t": 1.0, "text": "Mai lent"})[1]
    assert not page["verdict"]["approved"]
    row = {"slug": "goat", "version": page["remarks"]["version"], "line": 4, "done": True}
    page = post(web, "/api/remarks", {**row, "line": page["remarks"]["items"][0]["line"]})[1]
    assert not page["verdict"]["approved"]  # closing the remark does not approve by itself


def test_delete_a_conversation(web: Server) -> None:
    talk = post(web, "/api/chats", {})[1]["id"]
    folder = web.chats.get(talk).folder
    web.chats.get(talk).busy = True
    assert post(web, f"/api/chats/{talk}/delete", {})[0] == 409 and folder.is_dir()
    web.chats.get(talk).busy = False
    assert post(web, f"/api/chats/{talk}/delete", {})[0] == 200
    assert not folder.exists() and web.chats.list() == []
    assert post(web, f"/api/chats/{talk}/delete", {})[0] == 404


# ---- steps that only Claude may start ----

STEPS = ["words", "cuts", "draft", "prep", "sound"]


def order(web: Server, action: str, film: str = "mike", **options: object) -> list[str]:
    given = {"action": action, "film": film, "options": options}
    return chat_studio.parse(web.root, films.command, given).args


@pytest.fixture
def edit(web: Server) -> Server:
    """A new edit: only what the page writes, before the first step."""
    skill(web.root, "video-edit", steps=STEPS)
    put(web.root / "videos/mike/brief.md", "# Montaj: Mike\n")
    put(web.root / "videos/mike/direction.txt", "montaj\n")
    return web


def test_step_runs_from_the_brief_alone(edit: Server) -> None:
    clip = "raw/filmari/a.mp4"
    assert order(edit, "words", source=clip, language="en")[-4:] == [
        "words",
        "videos/mike",
        clip,
        "en",
    ]
    assert order(edit, "cuts", source=str(edit.root / clip))[-1] == clip
    assert order(edit, "prep")[-2:] == ["prep", "videos/mike"]
    schema = chat_studio.described(edit.root)["inputSchema"]["properties"]["action"]
    assert set(STEPS) < set(schema["enum"])
    text, ok = edit.chats.runner.run(
        {"action": "draft", "film": "mike"}, threading.Event(), lambda _: None
    )
    assert ok and text.startswith("run")


@pytest.mark.parametrize(
    ("action", "options"),
    [
        ("rm", {}),
        ("words --x", {}),
        ("prep", {"source": "raw/filmari/a.mp4"}),
        ("cuts", {"source": "raw/filmari/a.mp4", "language": "en"}),
        ("words", {"args": "x"}),
        ("words", {"language": "en"}),
        ("words", {"source": "raw/filmari/a.mp4", "language": "--en"}),
        ("words", {"source": "../a.mp4"}),
        ("words", {"source": "C:/Windows/a.mp4"}),
        ("words", {"source": "https://example.com/a.mp4"}),
        ("words", {"source": "raw/filmari/missing.mp4"}),
        ("words", {"source": "videos/mike/brief.md"}),
        ("words", {"source": ["raw/filmari/a.mp4"]}),
    ],
)
def test_step_refused(edit: Server, action: str, options: dict[str, object]) -> None:
    put(edit.root.parent / "a.mp4", "outside")
    with pytest.raises(chat_guard.Denied):
        order(edit, action, **options)


def test_step_checks_the_files_of_the_edit(edit: Server) -> None:
    put(edit.root / "videos/mike/edit.json", '{"source": "../../secret.mp4"}')
    with pytest.raises(chat_guard.Denied):
        order(edit, "prep")


def test_steps_are_not_buttons(edit: Server) -> None:
    assert get(edit, "/api/film/mike")["actions"] == ["stills", "video", "check"]
    for step in STEPS:
        assert post(edit, "/api/queue", {"slug": "mike", "action": step})[0] == 400
        with pytest.raises(FileNotFoundError):
            films.command(edit.root, "edit", step, "mike")


def test_steps_stay_in_their_direction(edit: Server) -> None:
    skill(edit.root, "video-ad")
    put(edit.root / "videos/ad/brief.md", "x")
    for film in ("goat", "ad"):
        with pytest.raises(chat_guard.Denied):
            order(edit, "words", film)
    assert order(edit, "plan", "goat")[-2:] == ["plan", "videos/goat"]


@pytest.mark.parametrize("bad", ["words", ["Words"], ["a b"], ["--x"], ["../x"], ["plan"], [1]])
def test_bad_steps_refused(web: Server, bad: object) -> None:
    skill(web.root, "video-edit", steps=bad)
    assert directions.tool(web.root, "montaj") is None


def test_new_sound_withdraws_the_approval(edit: Server) -> None:
    script = "from pathlib import Path\nPath('videos/mike/final.mp4').write_text('new mix')\n"
    put(edit.root / ".claude/skills/video-edit/scripts/run.py", script)
    final = edit.root / "videos/mike/final.mp4"
    put(final, "one")
    said = {"slug": "mike", "version": verdict.version(final.parent), "approved": True}
    assert post(edit, "/api/verdict", said)[1]["verdict"]["approved"]
    given = {"action": "sound", "film": "mike"}
    assert edit.chats.runner.run(given, threading.Event(), lambda _: None)[1]
    page = get(edit, "/api/film/mike")
    assert page["verdict"]["older"] and not page["verdict"]["approved"]
