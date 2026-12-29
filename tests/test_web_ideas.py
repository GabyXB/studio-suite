import http.client
import json
import socket
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from test_web import ask, fake, put

from studio.web import films, ideas
from studio.web.server import DRAIN, Server, make_server


@pytest.fixture
def server(tmp_path: Path) -> Iterator[Server]:
    root = tmp_path / "root"
    put(root / "videos" / "goat" / "production.json", "{}")
    put(root / "secret.md", "secret")
    s = make_server(root, 0, command=fake, logs=tmp_path / "logs")
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s
    s.jobs.stop()
    s.shutdown()
    s.server_close()


CONTEXT = {
    "kind": "context",
    "type": "what-if",
    "title": "Pisica și ușa",
    "context": "Pisica mea cere să iasă, apoi se răzgândește.",
    "ending": "Rămâne în prag.",
}
LINES = {
    "kind": "lines",
    "type": "pet-confession",
    "title": "The door",
    "lines": [{"who": "Cat", "text": "Open it."}, {"who": "Human", "text": "Again?"}],
    "keepExact": False,
}


def save(server: Server, body: object, **headers: str) -> tuple[int, dict[str, Any]]:
    status, _, data = ask(server, "/api/ideas", "POST", body, {"X-Studio": "1", **headers})
    return status, json.loads(data)


def made(server: Server) -> list[str]:
    return sorted(p.name for p in (server.root / "videos").iterdir())


@pytest.mark.parametrize(("body", "slug"), [(CONTEXT, "pisica-si-usa"), (LINES, "the-door")])
def test_save_and_list(server: Server, body: dict[str, Any], slug: str) -> None:
    assert save(server, body) == (201, {"slug": slug})
    folder = server.root / "videos" / slug
    saved = json.loads((folder / "idea.json").read_text(encoding="utf-8"))
    assert set(saved) == {
        "version", "kind", "type", "title", "context", "characters", "ending",
        "mustHave", "lines", "keepExact", "notes", "language",
    }  # fmt: skip
    assert (saved["version"], saved["language"], saved["title"]) == (1, "en", body["title"])
    assert saved["lines"] == body.get("lines", [])
    assert saved["keepExact"] is body.get("keepExact", True)
    assert (folder / "type.txt").read_text(encoding="utf-8").strip() == body["type"]
    listed = {f["slug"]: f for f in json.loads(ask(server, "/api/films")[2])["films"]}
    assert listed[slug]["idea"] and not listed[slug]["production"]
    assert listed[slug]["title"] == body["title"] and not listed["goat"]["idea"]


@pytest.mark.parametrize(
    "change",
    [
        {"kind": "other"},
        {"type": "nope"},
        {"type": ["what-if"]},
        {"title": "  "},
        {"title": "x" * 101},
        {"title": 5},
        {"context": ""},
        {"notes": "x" * 2001},
        {"notes": "\ud800"},
        {"keepExact": "yes"},
        {"kind": "lines", "lines": []},
        {"kind": "lines", "lines": [["Cat", "Hi"]]},
        {"kind": "lines", "lines": [{"who": "Cat", "text": " "}]},
        {"kind": "lines", "lines": [{"who": "Cat", "text": "Hi"}] * 81},
    ],
)
def test_bad_input(server: Server, change: dict[str, Any]) -> None:
    status, data = save(server, {**CONTEXT, **change})
    assert status == 400 and data["error"]
    assert made(server) == ["goat"]


def test_slugs(server: Server) -> None:
    for title, slug in [
        ("Goat", "goat-2"),
        ("goat!", "goat-3"),
        ("CON", "idee-con"),
        ("lpt1", "idee-lpt1"),
        ("../../evil", "evil"),
        ("日本", "idee"),
        ("empty chair", "idee-empty-chair"),
    ]:
        assert save(server, {**CONTEXT, "title": title}) == (201, {"slug": slug})
    assert not (server.root / "videos" / "goat" / "idea.json").exists()
    assert len(ideas.slugify("a" * 90)) == 50


def test_forbidden_origins_and_body_limit(server: Server) -> None:
    assert ask(server, "/api/ideas", "POST", CONTEXT)[0] == 403
    assert save(server, CONTEXT, Origin="http://evil.example")[0] == 403
    assert save(server, CONTEXT, Host="evil.example")[0] == 403
    assert save(server, {**CONTEXT, "junk": "x" * 70_000})[0] == 413
    assert save(server, {**CONTEXT, "junk": "x" * 2_000_000})[0] in (413,)
    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
    connection.request("POST", "/api/ideas", "{not json", {"X-Studio": "1"})
    assert connection.getresponse().status == 400
    connection.close()
    assert made(server) == ["goat"]
    assert save(server, {**CONTEXT, "junk": "x" * 30_000})[0] == 201
    # the job route keeps its small limit
    job = {"slug": "goat", "action": "plan", "junk": "x" * 2000}
    assert ask(server, "/api/job", "POST", job, {"X-Studio": "1"})[0] == 413


def long_post(server: Server, late: bytes) -> bytes:
    """A refused 2 MB body whose end comes late, or never; the first bytes of the answer."""
    with socket.create_connection(("127.0.0.1", server.server_port), timeout=10) as client:
        head = f"POST /api/ideas HTTP/1.1\r\nHost: 127.0.0.1:{server.server_port}\r\n"
        client.sendall(f"{head}X-Studio: 1\r\nContent-Length: {2 * DRAIN}\r\n\r\n".encode())
        client.sendall(b"x" * DRAIN)
        time.sleep(0.3)  # the server has read all that it keeps
        for start in range(0, len(late), 1 << 16):
            client.sendall(late[start : start + (1 << 16)])
        with client.makefile("rb") as answer:
            return answer.read()[:12]


def test_refusal_arrives_after_a_long_body(server: Server) -> None:
    assert long_post(server, b"x" * DRAIN) == b"HTTP/1.1 413"


def test_unfinished_body_does_not_hold_the_server(
    server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("studio.web.server.DISCARD_SECONDS", 0.5)
    began = time.monotonic()
    assert long_post(server, b"") == b"HTTP/1.1 413"
    assert time.monotonic() - began < 5


def test_text_route(server: Server) -> None:
    save(server, CONTEXT)
    folder = server.root / "videos" / "pisica-si-usa"
    for name in ("lines.md", "cold-read.md", "scripts/a.md", "other.md", "scripts/b.txt"):
        put(folder / name, f"<b>{name}</b>")
    status, _, data = ask(server, "/api/ideas/pisica-si-usa")
    found = json.loads(data)
    assert status == 200 and found["type"] == "what-if"
    assert found["idea"]["title"] == CONTEXT["title"]
    assert [f["name"] for f in found["files"]] == ["lines.md", "cold-read.md", "scripts/a.md"]
    assert found["files"][0]["text"] == "<b>lines.md</b>"


@pytest.mark.parametrize(
    "slug", ["goat", "nope", "..", "%2e%2e", "../secret.md", "goat%5c..%5c..", "a/lines.md", ""]
)
def test_text_route_traversal(server: Server, slug: str) -> None:
    status, _, data = ask(server, f"/api/ideas/{slug}")
    assert status == 404 and b"secret" not in data


def test_link_out_of_folder_not_shown(server: Server) -> None:
    save(server, CONTEXT)
    link = server.root / "videos" / "pisica-si-usa" / "lines.md"
    try:
        link.symlink_to(server.root / "secret.md")
    except OSError:
        pytest.skip("symlinks need extra rights on this Windows")
    assert b"secret" not in ask(server, "/api/ideas/pisica-si-usa")[2]


def test_script_job(server: Server) -> None:
    save(server, CONTEXT)
    job = {"slug": "pisica-si-usa", "action": "script"}
    assert ask(server, "/api/job", "POST", job)[0] == 403
    status, _, data = ask(server, "/api/job", "POST", job, {"X-Studio": "1"})
    assert status == 202 and json.loads(data)["job"]["running"]
    put(server.root / "go", "")
    deadline = time.monotonic() + 10
    while (state := json.loads(ask(server, "/api/job")[2])["job"])["running"]:
        assert time.monotonic() < deadline
        time.sleep(0.02)
    assert "fake what-if script pisica-si-usa" in state["tail"]
    no_idea = {"slug": "goat", "action": "script", "type": "what-if"}
    assert ask(server, "/api/job", "POST", no_idea, {"X-Studio": "1"})[0] == 400


def test_script_command_line(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("shutil.which", lambda name: f"C:/bin/{name}.exe")
    args = films.command(tmp_path, "what-if", "script", "pisica-si-usa")
    assert args[:2] == ["C:/bin/claude.exe", "-p"]
    assert args[2] == films.PROMPT.format(slug="pisica-si-usa")
    assert "\n" not in args[2] and "Pisica mea" not in " ".join(args)
    flags = dict(zip(args[3:-1:2], args[4::2], strict=True))
    assert args[-1] == "--strict-mcp-config"
    assert flags["--permission-mode"] == "default"
    assert flags["--tools"] == "Read,Write,Edit,Glob,Grep,Task,Agent"
    allowed = "Read(./**),Task,Agent,Edit(videos/pisica-si-usa/**)"
    assert flags["--allowedTools"] == allowed
    assert flags["--setting-sources"] == "project"
    blocked = set(flags["--disallowedTools"].split(","))
    assert {"Bash", "WebFetch", "WebSearch", "Read(**/.env*)"} <= blocked
    assert {"Edit(videos/*/voice-engine.json)", "Edit(videos/**/*.html)"} <= blocked


def test_claude_missing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    put(tmp_path / "videos" / "x" / "idea.json", "{}")
    put(tmp_path / "videos" / "x" / "type.txt", "what-if")
    monkeypatch.setattr("shutil.which", lambda name: None)
    s = make_server(tmp_path, 0, logs=tmp_path / "logs")
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        job = {"slug": "x", "action": "script"}
        status, _, data = ask(s, "/api/job", "POST", job, {"X-Studio": "1"})
        assert status == 500 and "claude" in json.loads(data)["error"]
        assert s.jobs.status() is None
    finally:
        s.shutdown()
        s.server_close()
