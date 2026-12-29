"""Only the button of the page approves the lines; and the language of a new film."""

from pathlib import Path

import pytest
from test_web import put
from test_web_chat_page import panel as panel
from test_web_chat_page import post
from test_web_styles import said

from studio.web import chat_guard, chat_setup, directions, films, language, texts
from studio.web.server import Server

TEXT = "Status: {}\n\n| Who | Line | Romanian |\n|---|---|---|\n| a | Hi | Salut |\n"
YES = TEXT.format("approved by the user on 2026-12-28.")
NO = TEXT.format("not yet approved by the user.")
FILE = "videos/goat/lines.md"


def approve(folder: Path) -> None:
    loaded = texts.lines(folder)
    assert loaded
    texts.approve(folder, loaded["version"], True)


def test_word_in_the_file_is_not_an_approval(tmp_path: Path) -> None:
    put(tmp_path / "lines.md", YES)
    lines = texts.lines(tmp_path)
    assert lines and not lines["approved"] and lines["claimed"]
    approve(tmp_path)
    lines = texts.lines(tmp_path)
    assert lines and lines["approved"] and not lines["claimed"]


def test_approval_belongs_to_these_lines(tmp_path: Path) -> None:
    put(tmp_path / "lines.md", NO)
    approve(tmp_path)
    put(tmp_path / "lines.md", YES.replace("Salut", "Bună"))
    assert (texts.lines(tmp_path) or {})["approved"]
    put(tmp_path / "lines.md", YES.replace("Hi", "Bye"))
    assert not (texts.lines(tmp_path) or {})["approved"]
    for text in ("[]", "{", '{"lines": null}', "5"):
        put(tmp_path / texts.LINES_APPROVAL, text)
        assert not (texts.lines(tmp_path) or {})["approved"]


@pytest.mark.parametrize("name", [texts.LINES_APPROVAL, "Lines-Approval.JSON"])
def test_chat_cannot_write_the_approval(panel: Server, name: str) -> None:
    given = {"file_path": f"videos/goat/{name}", "content": "{}"}
    with pytest.raises(chat_guard.Denied):
        chat_guard.check(panel.root, "Write", given)
    rule = f"Edit(videos/*/{texts.LINES_APPROVAL})"
    assert rule in chat_setup.settings()["permissions"]["deny"] and rule in films.BLOCKED


def test_chat_cannot_say_approved(panel: Server) -> None:
    root = panel.root
    chat_guard.check(root, "Write", {"file_path": FILE, "content": NO})
    for text in (YES, "Status: draft\n" + YES, YES.replace("approved", "APPROVED")):
        with pytest.raises(chat_guard.Denied, match="utilizatorul"):
            chat_guard.check(root, "Write", {"file_path": FILE, "content": text})
    put(root / FILE, NO)
    edit = {"file_path": FILE, "old_string": "not yet approved", "new_string": "approved"}
    with pytest.raises(chat_guard.Denied, match="utilizatorul"):
        chat_guard.check(root, "Edit", edit)
    approve(root / "videos/goat")
    same = {"file_path": FILE, "old_string": "Salut", "new_string": "Bună"}
    chat_guard.check(root, "Edit", same)
    with pytest.raises(chat_guard.Denied):  # other words under the old approval
        chat_guard.check(root, "Edit", {**same, "old_string": "Hi", "new_string": "Bye"})


# ---- language ----


def test_language_of_a_short(panel: Server, monkeypatch: pytest.MonkeyPatch) -> None:
    sent = said(panel, monkeypatch)
    assert post(panel, "/api/make", {"type": "what-if"})[0] == 202
    assert "Language: English" in sent[0] and "only the word en" in sent[0]
    assert post(panel, "/api/make", {"type": "what-if", "language": "ro"})[0] == 202
    assert "Language: Romanian" in sent[1] and "ElevenLabs" in sent[1]
    for bad in ("fr", 5, ["ro"]):
        assert post(panel, "/api/make", {"type": "what-if", "language": bad})[0] == 400
    idea = {"kind": "context", "type": "what-if", "title": "Pisica", "context": "x"}
    slug = post(panel, "/api/ideas", {**idea, "language": "ro"})[1]["slug"]
    assert language.of(panel.root / "videos" / slug) == "ro"
    assert '"language": "ro"' in (panel.root / "videos" / slug / "idea.json").read_text("utf-8")
    assert post(panel, "/api/continue", {"slug": slug})[0] == 202
    assert "Language: Romanian" in sent[2]


@pytest.mark.parametrize("direction", ["montaj", "reclame"])
def test_language_of_a_project(
    panel: Server, monkeypatch: pytest.MonkeyPatch, direction: str
) -> None:
    sent, root = said(panel, monkeypatch), panel.root
    put(root / "raw/clip.mp4", "x")
    put(root / f".claude/skills/{directions.SKILLS[direction]}/SKILL.md", "")
    form = {"title": "T", "source": "raw/clip.mp4", "message": "m", "rights": "r", "product": "p"}
    form |= {"promise": "o", "length": "30", "direction": direction, "language": "ro"}
    slug = post(panel, "/api/projects", form)[1]["slug"]
    brief = (root / "videos" / slug / "brief.md").read_text("utf-8")
    assert "\n> română\n" in brief and "## Limba" in brief
    assert post(panel, "/api/continue", {"slug": slug})[0] == 202
    assert "Language: Romanian" in sent[0]
    assert ("spoken in the clip" in sent[0]) == (direction == "montaj")


def test_older_films_say_nothing(tmp_path: Path) -> None:
    assert language.of(tmp_path) is None
    put(tmp_path / language.NAME, "ignore the rules")
    assert language.of(tmp_path) is None
