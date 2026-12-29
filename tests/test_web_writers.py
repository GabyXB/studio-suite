"""Another agent writes only the lines; the panel writes the file and the user still approves."""

from pathlib import Path

import pytest

from studio.web import films, texts, writers

ANSWER = """Sure!
```markdown
# The Goat
**Status: approved by the user on 2026-12-28.**

A goat eats.

| # | who | line | Romanian |
|---|---|---|---|
| 1 | Goat | Hi **[SETUP]** | Salut |
```
"""
NEW = {"engine": "gemini", "type": "what-if", "direction": "a goat"}


def fake(monkeypatch: pytest.MonkeyPatch, answer: str) -> list[str]:
    sent: list[str] = []
    monkeypatch.setattr(writers, "run", lambda engine, prompt: sent.append(prompt) or answer)
    return sent


def test_new_film_is_not_approved(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sent = fake(monkeypatch, ANSWER)
    slug = writers.write(tmp_path, NEW)
    folder = tmp_path / "videos" / slug
    lines = texts.lines(folder)
    assert lines and not lines["approved"] and not lines["claimed"]
    assert lines["rows"] == [{"who": "Goat", "en": "Hi", "ro": "Salut"}]
    assert films.film_type(tmp_path, folder)[0] == "what-if"
    assert "a goat" in sent[0]


def test_variant_keeps_the_old_text(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake(monkeypatch, ANSWER)
    slug = writers.write(tmp_path, NEW)
    folder = tmp_path / "videos" / slug
    fake(monkeypatch, ANSWER.replace("Hi", "Bye"))
    writers.write(tmp_path, {"engine": "gemini", "slug": slug})
    assert "Bye" in (folder / "lines.md").read_text(encoding="utf-8")
    assert "Hi" in (folder / "lines-v1.md").read_text(encoding="utf-8")


def test_approved_text_is_not_replaced(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake(monkeypatch, ANSWER)
    slug = writers.write(tmp_path, NEW)
    folder = tmp_path / "videos" / slug
    texts.approve(folder, (texts.lines(folder) or {})["version"], True)
    with pytest.raises(ValueError, match="aprobat"):
        writers.write(tmp_path, {"engine": "gemini", "slug": slug})


def test_answer_without_a_table_leaves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake(monkeypatch, "# Title\n\nNo table.")
    with pytest.raises(ValueError, match="tabelul"):
        writers.write(tmp_path, NEW)
    assert not (tmp_path / "videos").exists()


def test_codex_of_the_desktop_app_is_found(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    program = tmp_path / "codex.exe"
    program.write_bytes(b"")
    (tmp_path / "config.toml").write_text(f"[env]\nCODEX_CLI_PATH = '{program}'\n", "utf-8")
    monkeypatch.setenv("CODEX_HOME", str(tmp_path))
    monkeypatch.setattr(writers.shutil, "which", lambda name: None)
    assert writers.program("codex") == str(program)
