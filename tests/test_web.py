import http.client
import json
import sys
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from studio.web import films
from studio.web.server import Server, make_server

# stands in for the type's script: says what it got, then waits until the test lets it end
FAKE = """
import pathlib, sys, time
print("fake", *sys.argv[1:], flush=True)
while not pathlib.Path("go").exists():
    time.sleep(0.02)
sys.exit(3)
"""


def fake(root: Path, kind: str, action: str, slug: str) -> list[str]:
    return [sys.executable, "-c", FAKE, kind, action, slug]


def put(path: Path, data: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")


@pytest.fixture
def server(tmp_path: Path) -> Iterator[Server]:
    root = tmp_path / "root"
    put(root / "videos" / "goat" / "production.json", json.dumps({"title": "Motor-Goat"}))
    put(root / "videos" / "goat" / "type.txt", "what-if\n")
    put(root / "videos" / "goat" / "build" / "stills.jpg", "jpg")
    put(root / "videos" / "mystery" / "production.json", "{}")
    put(root / "videos" / "_copy" / "production.json", "{}")
    put(root / "videos" / "empty" / "notes.txt", "")
    put(root / "output" / "02-what-if" / "goat.mp4", "0123456789")
    put(root / "secret.mp4", "secret")
    put(root / ".env", "secret")
    s = make_server(root, 0, command=fake, logs=tmp_path / "logs")
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s
    s.jobs.stop()
    s.shutdown()
    s.server_close()


def ask(
    server: Server,
    path: str,
    method: str = "GET",
    body: object = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, http.client.HTTPMessage, bytes]:
    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
    data = None if body is None else json.dumps(body)
    connection.request(method, path, data, headers or {})
    response = connection.getresponse()
    result = response.status, response.headers, response.read()
    connection.close()
    return result


def post(server: Server, body: object, **headers: str) -> tuple[int, dict[str, Any]]:
    status, _, data = ask(server, "/api/job", "POST", body, {"X-Studio": "1", **headers})
    return status, json.loads(data)


def test_listing(server: Server) -> None:
    status, _, data = ask(server, "/api/films")
    assert status == 200
    listing = json.loads(data)
    by_slug = {f["slug"]: f for f in listing["films"]}
    goat = by_slug["goat"]
    assert goat["title"] == "Motor-Goat"
    assert (goat["type"], goat["typeSource"]) == ("what-if", "type.txt")
    assert goat["images"][0]["path"] == "videos/goat/build/stills.jpg"
    assert goat["final"] is None and not goat["work"]
    assert by_slug["mystery"]["type"] is None
    assert by_slug["_copy"]["work"]
    assert not by_slug["empty"]["production"]
    assert [f["path"] for f in listing["gallery"]] == ["output/02-what-if/goat.mp4"]


def test_type_from_page_copy_only_when_exact(server: Server) -> None:
    root = server.root
    folder = root / "videos" / "mystery"
    put(root / ".claude/skills/video-pet-confession/assets/pet.html", "<pet>")
    put(folder / "build" / "page" / "index.html", "<pet> changed")
    assert films.film_type(root, folder) == (None, "")
    put(folder / "build" / "page" / "index.html", "<pet>")
    assert films.film_type(root, folder)[0] == "pet-confession"


def test_new_types_listed() -> None:
    assert {"kinetic-speaker", "paper-collage"} <= set(films.TYPES)


def test_real_command_table() -> None:
    root = Path(__file__).parents[1]
    for kind, (_, template) in films.TYPES.items():
        assert Path(films.command(root, kind, "check", "x")[1]).is_file()
        assert (root / ".claude" / "skills" / f"video-{kind}" / "assets" / template).is_file()


@pytest.mark.parametrize(
    "path",
    [
        "/files/secret.mp4",
        "/files/output/../secret.mp4",
        "/files/output/%2e%2e/secret.mp4",
        "/files/output/..%5csecret.mp4",
        "/files/videos/../.env",
        "/files/videos/goat/production.json",
        "/files//etc/passwd",
        "/files/C:/Windows/win.ini",
        "/files/output/%00.mp4",
    ],
)
def test_traversal_blocked(server: Server, path: str) -> None:
    status, _, data = ask(server, path)
    assert status == 404 and b"secret" not in data


def test_range(server: Server) -> None:
    path = "/files/output/02-what-if/goat.mp4"
    status, headers, data = ask(server, path, headers={"Range": "bytes=2-5"})
    assert (status, data, headers["Content-Range"]) == (206, b"2345", "bytes 2-5/10")
    assert ask(server, path, headers={"Range": "bytes=7-"})[2] == b"789"
    assert ask(server, path, headers={"Range": "bytes=-3"})[2] == b"789"
    assert ask(server, path, headers={"Range": "bytes=20-"})[0] == 416
    status, headers, data = ask(server, path)
    assert (status, data, headers["Accept-Ranges"]) == (200, b"0123456789", "bytes")


@pytest.mark.parametrize(
    "body",
    [
        {"slug": "nope", "action": "plan"},
        {"slug": "../videos/goat", "action": "plan"},
        {"slug": "empty", "action": "plan", "type": "what-if"},
        {"slug": "goat", "action": "delete"},
        {"slug": "goat", "action": "plan", "type": "game-psa"},
        {"slug": "mystery", "action": "plan"},
        {"slug": "mystery", "action": "plan", "type": "../x"},
        ["goat", "plan"],
    ],
)
def test_invalid_request_rejected(server: Server, body: object) -> None:
    assert post(server, body)[0] == 400
    assert server.jobs.status() is None


def test_check_needs_final(server: Server) -> None:
    assert post(server, {"slug": "goat", "action": "check"})[0] == 409


def test_other_websites_rejected(server: Server) -> None:
    job = {"slug": "goat", "action": "plan"}
    assert ask(server, "/api/job", "POST", job)[0] == 403
    assert post(server, job, Origin="http://evil.example")[0] == 403
    assert post(server, job, Host="evil.example")[0] == 403
    assert ask(server, "/api/films", headers={"Host": "evil.example"})[0] == 403
    assert server.jobs.status() is None


def test_one_job_at_a_time_runs_to_the_end(server: Server) -> None:
    origin = f"http://127.0.0.1:{server.server_port}"
    status, data = post(server, {"slug": "goat", "action": "plan"}, Origin=origin)
    assert status == 202 and data["job"]["running"]
    status, data = post(server, {"slug": "mystery", "action": "plan", "type": "what-if"})
    assert status == 409 and "goat" in data["error"]

    put(server.root / "go", "")
    deadline = time.monotonic() + 10
    while (job := json.loads(ask(server, "/api/job")[2])["job"])["running"]:
        assert time.monotonic() < deadline
        time.sleep(0.02)
    assert job["code"] == 3
    assert "fake what-if plan goat" in job["tail"]
    assert Path(job["log"]).is_file()
    assert post(server, {"slug": "goat", "action": "stills"})[0] == 202
