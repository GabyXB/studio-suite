"""Films made before the panel: their lines and type, and every film page in a real browser."""

import os
import shutil
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

import pytest
from test_web import fake, put

from studio.web import filmpage, films, server

ROOT = Path(__file__).parents[1]
CHROME = next(
    (
        p
        for base in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")
        if (p := Path(os.environ.get(base, "-"), "Google/Chrome/Application/chrome.exe")).is_file()
    ),
    None,
)
TEXT = {".json", ".md", ".txt", ".html", ".js"}
SAID = '{"shots": [{"id": "01", "lines": [{"who": "theo", "text": "So I waved."}]}]}'


def film(root: Path, **files: str) -> Path:
    folder = root / "videos/old"
    for name, data in files.items():
        put(folder / name.replace("_", "."), data)
    return folder


@pytest.mark.parametrize(
    "text",
    ["01  The button is lit.\n", "01 Theo: So I waved.\n", "narrator: Look busy.\n",
     "| # | line |\n|---|---|\n| 01 | My mate left. |\n"],
)
def test_old_lines_without_the_table_are_no_error(tmp_path: Path, text: str) -> None:
    film(tmp_path, lines_md="# Old\nRetelling: not a line.\n\n" + text, production_json=SAID)
    page = filmpage.page(tmp_path, "old")
    assert page and page["lines"]["problem"] is None
    assert [r["en"] for r in page["lines"]["rows"]] == ["So I waved."]  # production.json wins


@pytest.mark.parametrize(
    ("text", "rows"),
    [
        ("01  The button is lit.\n02 Why?\n", [("", "The button is lit."), ("", "Why?")]),
        ("01 Theo (narrator): So I waved.\n", [("Theo (narrator)", "So I waved.")]),
        ("narrator: Look busy.\n", [("narrator", "Look busy.")]),
        ("| # | line |\n|---|---|\n| 01 | My mate left. |\n", [("", "My mate left.")]),
        ("Status: none\nIdea (user): cats.\n", []),
    ],
)
def test_old_lines_are_read_when_there_is_nothing_else(
    tmp_path: Path, text: str, rows: list[tuple[str, str]]
) -> None:
    film(tmp_path, lines_md=text)
    page = filmpage.page(tmp_path, "old")
    assert page and page["lines"]["problem"] is None
    assert [(r["who"], r["en"]) for r in page["lines"]["rows"]] == rows


def test_type_from_the_header_of_a_changed_page(tmp_path: Path) -> None:
    for kind, head in (("what-if", "// What-if engine."), ("evidence", "// One diagram.")):
        template = tmp_path / f".claude/skills/video-{kind}/assets/{films.TYPES[kind][1]}"
        put(template, f"<!doctype html>\n<script>\n{head}\nold();\n</script>\n")
    folder = film(tmp_path, production_json=SAID)
    put(folder / "build/page/index.html", "<script>\r\n// What-if engine.\r\nchanged();\r\n")
    assert films.film_type(tmp_path, folder) == ("what-if", "pagina din build/")
    put(folder / "build/page/index.html", "<script>\n// My own page.\n")
    assert films.film_type(tmp_path, folder) == (None, "")


class Red(HTMLParser):
    """The texts of the error boxes that are not hidden."""

    def __init__(self) -> None:
        super().__init__()
        self.open: str | None = None
        self.found: list[str] = []
        self.title = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        given = dict(attrs)
        if "error" in (given.get("class") or "").split() and "hidden" not in given:
            self.open = given.get("id") or tag

    def handle_endtag(self, tag: str) -> None:
        self.open = None

    def handle_data(self, data: str) -> None:
        if self.open and data.strip():
            self.found.append(f"{self.open}: {data.strip()}")


def mirror(root: Path) -> None:
    """The films without their heavy files, so the test never touches the real ones."""
    for folder in films.folders(ROOT):
        for path in folder.rglob("*"):
            if not path.is_file():
                continue
            target = root / path.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            if path.suffix in TEXT and path.stat().st_size < 1_000_000:
                shutil.copy2(path, target)
            else:
                target.touch()
                os.utime(target, (path.stat().st_atime, path.stat().st_mtime))
    for path in (ROOT / ".claude/skills").rglob("*"):
        if path.is_file() and path.suffix in {".html", ".json", ".md", ".py"}:
            target = root / path.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)


@pytest.mark.skipif(not CHROME or not films.folders(ROOT), reason="needs Chrome and local films")
def test_no_film_page_shows_a_red_error(tmp_path: Path) -> None:
    root = tmp_path / "root"
    mirror(root)
    panel = server.make_server(root, 0, command=fake, logs=tmp_path / "logs")
    threading.Thread(target=panel.serve_forever, daemon=True).start()

    def look(slug: str) -> list[str]:
        url = f"http://127.0.0.1:{panel.server_port}/ui/#film/{slug}/replici"
        command = [str(CHROME), "--headless=new", "--disable-gpu", "--dump-dom",
                   "--virtual-time-budget=5000", f"--user-data-dir={tmp_path / 'chrome' / slug}"]
        done = subprocess.run([*command, url], capture_output=True, timeout=90, check=True)
        dom = done.stdout.decode("utf-8", "replace")
        assert 'id="linesProblem"' in dom, f"{slug}: the page did not load"
        red = Red()
        red.feed(dom)
        return [f"{slug}: {text}" for text in red.found]

    try:
        slugs = [f.name for f in films.folders(root)]
        with ThreadPoolExecutor(4) as pool:
            wrong = [text for found in pool.map(look, slugs) for text in found]
        untyped = [
            slug
            for slug in slugs
            if (root / "videos" / slug / "build/page/index.html").is_file()
            and not slug.startswith("_")
            and not (filmpage.page(root, slug) or {}).get("type")
        ]
    finally:
        panel.shutdown()
        panel.server_close()
    assert not wrong, "\n".join(wrong)
    assert not untyped
