"""Films one after another, the daily ones, and what each film waits for. Claude is a stand-in."""

import json
import time
from pathlib import Path
from typing import Any

import pytest
from test_web import ask, put
from test_web_chat_page import panel as panel
from test_web_chat_page import post
from test_web_styles import package

from studio.web import filmpage, films, language, texts, verdict
from studio.web.series import CLOSED, Series
from studio.web.server import Server


@pytest.fixture(autouse=True)
def quick(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(Series, "pause", 0.02)


@pytest.fixture
def ready(panel: Server) -> Server:
    put(panel.root / ".claude/skills/video-what-if/SKILL.md", "x")
    return panel


def get(panel: Server) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(ask(panel, "/api/series")[2])
    return data


def add(panel: Server, idea: str) -> None:
    body = {"type": "what-if", "direction": idea, "language": "ro"}
    assert post(panel, "/api/series/add", body)[0] == 200


def stop(panel: Server, chat: str) -> None:
    time.sleep(0.5)  # the stand-in has to be waiting already
    assert post(panel, f"/api/chats/{chat}/stop", {})[0] == 202


def until(panel: Server, *states: str) -> dict[str, Any]:
    for _ in range(400):
        now = get(panel)
        if [i["state"] for i in now["items"]] == list(states):
            return now
        time.sleep(0.02)
    raise AssertionError(now)


def test_one_at_a_time_and_only_when_asked(ready: Server) -> None:
    add(ready, "first wait")
    add(ready, "second")
    time.sleep(0.1)
    assert [i["state"] for i in get(ready)["items"]] == ["waiting", "waiting"]
    assert post(ready, "/api/series/run", {"on": True})[0] == 200
    now = until(ready, "working", "waiting")
    chat = now["items"][0]["chat"]
    assert post(ready, "/api/series/remove", {"id": 1})[0] == 400  # Claude is at it
    stop(ready, chat)
    until(ready, "stopped", "done")
    assert post(ready, "/api/series/remove", {"id": 1})[0] == 200
    assert [i["id"] for i in get(ready)["items"]] == [2]


def test_pause_after_the_current_film(ready: Server) -> None:
    add(ready, "first wait")
    add(ready, "second")
    post(ready, "/api/series/run", {"on": True})
    chat = until(ready, "working", "waiting")["items"][0]["chat"]
    assert not post(ready, "/api/series/run", {"on": False})[1]["running"]
    stop(ready, chat)
    until(ready, "stopped", "waiting")
    time.sleep(0.1)
    until(ready, "stopped", "waiting")


def test_a_failure_stops_the_list(ready: Server) -> None:
    add(ready, "first crash")
    add(ready, "second")
    post(ready, "/api/series/run", {"on": True})
    now = until(ready, "failed", "waiting")
    assert not now["running"] and now["note"] and now["items"][0]["note"]


def test_the_limit_puts_the_film_back_and_goes_on_after_the_reset(
    ready: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("studio.web.series.MARGIN", 2)
    add(ready, "first usagecap")
    add(ready, "second")
    post(ready, "/api/series/run", {"on": True})
    for _ in range(400):
        now = get(ready)
        if now["items"][0].get("retry") and now["note"]:
            break
        time.sleep(0.02)
    assert now["running"] and "Reiau" in now["note"]
    assert [i["state"] for i in now["items"]] == ["waiting", "waiting"]
    assert until(ready, "done", "done")["note"] == ""


def test_bad_orders(ready: Server) -> None:
    for body in (
        {},
        {"type": "nope"},
        {"type": "what-if", "language": "fr"},
        {"slug": "nope"},
        {"slug": "../goat"},
        {"slug": 5},
    ):
        assert post(ready, "/api/series/add", body)[0] == 400
    assert post(ready, "/api/series/run", {"on": True})[0] == 400  # nothing to do
    assert post(ready, "/api/series/run", {"on": 1})[0] == 400
    assert post(ready, "/api/series/remove", {"id": True})[0] == 400
    for daily in ({"on": 1, "limit": 1}, {"on": True, "limit": 6}, {"on": True, "limit": True}):
        assert post(ready, "/api/series/daily", daily)[0] == 400
    assert post(ready, "/api/series/add", {"slug": "goat"})[0] == 200
    assert post(ready, "/api/series/add", {"slug": "goat"})[0] == 400  # twice
    assert ask(ready, "/api/series/run", "POST", {"on": True})[0] == 403  # not from the page
    assert not get(ready)["daily"]["on"]


def test_film_that_cannot_start_does_not_hold_the_others(ready: Server) -> None:
    head = "Status: not yet\n\n| Who | Line |\n|---|---|\n| a | Hi |\n"
    put(ready.root / "videos/goat/lines.md", head)
    post(ready, "/api/series/add", {"slug": "goat"})
    add(ready, "second")
    post(ready, "/api/series/run", {"on": True})
    assert "replicile" in until(ready, "failed", "done")["items"][0]["note"]


def test_daily_stops_at_its_limit(ready: Server) -> None:
    package(ready.root, "what-if")
    put(ready.root / "output/shorts/01_goat_what-if.mp4", "x")
    daily = {"on": True, "limit": 2, "language": "ro"}
    assert post(ready, "/api/series/daily", daily)[0] == 200
    now = until(ready, "done", "done")
    time.sleep(0.1)
    now = until(ready, "done", "done")
    assert now["daily"]["today"] == 2 and all(i["daily"] for i in now["items"])
    assert now["items"][0]["order"] == {"type": "what-if", "language": "ro"}
    assert not post(ready, "/api/series/daily", {**daily, "on": False})[1]["daily"]["on"]


def test_after_the_panel_was_closed(ready: Server, tmp_path: Path) -> None:
    add(ready, "first wait")
    add(ready, "second")
    post(ready, "/api/series/run", {"on": True})
    until(ready, "working", "waiting")
    again = Series(ready.root, ready.chats)
    assert [i["state"] for i in again.items] == ["stopped", "waiting"]
    assert again.items[0]["note"] == CLOSED and not again.running and again.thread is None
    put(tmp_path / "bad.json", '{"items": 5}')
    assert Series(ready.root, ready.chats, tmp_path / "bad.json").items == []


def test_folder_of_a_new_film(ready: Server) -> None:
    put(ready.root / "videos/new-one/type.txt", "what-if")
    rows = [
        {"type": "text", "name": "Write", "label": "Scrie videos/goat/type.txt"},
        {"type": "tool", "name": "Read", "label": "Citește videos/goat/type.txt"},
        {"type": "tool", "name": "Write", "label": "Scrie videos/nowhere/type.txt"},
        {"type": "tool", "name": "Write", "label": "Scrie videos/new-one/type.txt"},
    ]
    assert ready.series._found(rows, time.time()) == "new-one"
    assert ready.series._found(rows, time.time() + 60) is None  # an older folder is not its film


def need(root: Path, slug: str = "goat") -> Any:
    return next(f for f in filmpage.listing(root)["films"] if f["slug"] == slug)["need"]


def test_what_a_film_waits_for(ready: Server) -> None:
    root = ready.root
    folder = root / "videos/goat"
    assert need(root)["stage"] == "idee"
    head = "Status: not yet\n\n| Who | Line |\n|---|---|\n| a | Hi |\n"
    put(folder / "lines.md", head)
    assert need(root)["stage"] == "replici"
    (folder / "lines.md").unlink()
    line = {"who": "a", "text": "Salut."}
    put(folder / "production.json", json.dumps({"shots": [{"id": "1", "lines": [line]}]}))
    assert need(root)["stage"] == "idee"
    put(folder / language.NAME, "ro")
    assert need(root)["stage"] == "voci"
    line["wav"] = "voice/eleven-1.wav"
    put(folder / "voice/eleven-1.wav", "x")
    put(folder / "production.json", json.dumps({"shots": [{"id": "1", "lines": [line]}]}))
    assert need(root)["stage"] == "idee"
    put(folder / "final.mp4", "x")
    assert "aprobă" in need(root)["text"]
    put(folder / "remarks.md", "- [ ] 0:01.0 Mai lent\n")
    assert "remarcile" in need(root)["text"]
    put(folder / "remarks.md", "- [x] 0:01.0 Mai lent\n")
    verdict.save(folder, verdict.version(folder), True)
    assert need(root) is None


def test_examples_of_the_packages_are_no_films(ready: Server) -> None:
    put(ready.root / "videos/_style-S1/production.json", "{}")
    assert [f.name for f in films.folders(ready.root)] == ["goat"]
    assert ask(ready, "/api/film/_style-S1")[0] == 404


def test_title_from_the_lines(ready: Server) -> None:
    put(ready.root / "videos/new-one/lines.md", "# Piftia soacrei\n\nStatus: draft\n")
    assert films.film(ready.root, ready.root / "videos/new-one")["title"] == "Piftia soacrei"
    put(ready.root / "videos/new-one/production.json", '{"title": "Alt titlu"}')
    assert films.film(ready.root, ready.root / "videos/new-one")["title"] == "Alt titlu"


def test_notes_of_the_writer_are_not_words(tmp_path: Path) -> None:
    put(
        tmp_path / "lines.md",
        "| Who | Line |\n|---|---|\n| A | Cutia! **[SETUP]** |\n| A | Da. |\n",
    )
    page = texts.lines(tmp_path)
    assert page and [r["en"] for r in page["rows"]] == ["Cutia!", "Da."]
    texts.save_lines(tmp_path, page["version"], [{"n": 0, "en": "Alta!"}])
    assert "| Alta! **[SETUP]** |" in (tmp_path / "lines.md").read_text(encoding="utf-8")


def test_a_folder_name_is_not_shown_as_a_title(ready: Server) -> None:
    def title(slug: str, **data: str) -> object:
        put(ready.root / f"videos/{slug}/production.json", json.dumps(data))
        return films.film(ready.root, ready.root / f"videos/{slug}")["title"]

    assert title("not-waiting-up") == "Not waiting up"
    assert title("_edit-test") == "_edit-test"
    assert title("umbrella-man", title="The first umbrella") == "The first umbrella"
    assert title("umbrella-man-v2", title="The first umbrella") == "The first umbrella (varianta 2)"


def test_planned_edit_waits_for_its_form(ready: Server) -> None:
    assert post(ready, "/api/series/add", {"kind": "montaj", "look": "M3"})[0] == 200
    assert post(ready, "/api/series/add", {"kind": "reclame", "look": "R4"})[0] == 200
    for bad in (
        {"kind": "montaj"},
        {"kind": "montaj", "look": "R4"},
        {"kind": "reclame", "look": "R1"},
    ):
        assert post(ready, "/api/series/add", bad)[0] == 400
    first = get(ready)["items"][0]
    assert (first["state"], first["look"], first["slug"]) == ("draft", "M3", None)
    assert post(ready, "/api/series/run", {"on": True})[0] == 400  # nothing can be made yet
    put(ready.root / "videos/talk/direction.txt", "montaj")
    put(ready.root / "videos/talk/brief.md", "# Montaj: Interviu\n")
    for wrong in ({"id": 1, "slug": "goat"}, {"id": 2, "slug": "talk"}, {"id": 9, "slug": "talk"}):
        assert post(ready, "/api/series/fill", wrong)[0] == 400
    assert post(ready, "/api/series/fill", {"id": 1, "slug": "talk"})[0] == 200
    assert post(ready, "/api/series/fill", {"id": 1, "slug": "talk"})[0] == 400
    first, second = get(ready)["items"]
    assert (first["state"], first["title"]) == ("waiting", "Interviu")
    assert second["state"] == "draft"
    assert Series(ready.root, ready.chats).items[1]["state"] == "draft"


def test_a_failed_row_is_done_once_its_film_is_rendered(ready: Server) -> None:
    add(ready, "first crash")
    post(ready, "/api/series/run", {"on": True})
    until(ready, "failed")
    put(ready.root / "videos/goat/final.mp4", "old")
    series = ready.series
    series.items[0].update(slug="goat", started=time.time() + 60)
    assert get(ready)["items"][0]["state"] == "failed"  # that film is from before this try
    series.items[0]["started"] = 0
    row = get(ready)["items"][0]
    assert row["state"] == "done" and not row["note"]


def test_a_row_points_to_the_folder_that_got_the_film(ready: Server) -> None:
    add(ready, "first wait")
    post(ready, "/api/series/run", {"on": True})
    chat = until(ready, "working")["items"][0]["chat"]
    for name in ("dropped", "made"):
        put(ready.root / "videos" / name / "briefs.md", name)
    put(ready.root / "videos/made/final.mp4", "film")
    talk = ready.series.chats.get(chat)
    with talk.changed:
        for name in ("dropped", "made"):
            label = f"videos/{name}/briefs.md"
            talk.load().append({"type": "tool", "name": "Write", "label": label})
    stop(ready, chat)
    for _ in range(400):
        row = get(ready)["items"][0]
        if row["state"] != "working":
            break
        time.sleep(0.02)
    assert row["slug"] == "made"
    ready.series.items[0].update(state="done", slug="dropped")  # written by the older code
    assert get(ready)["items"][0]["slug"] == "made"
