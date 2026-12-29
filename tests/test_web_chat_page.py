"""The chat's addresses in the real server, with a stand-in for the claude command."""

import http.client
import json
import sys
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from test_web import ask, fake, put
from test_web_chat import FAKE

from studio.web import chat_http
from studio.web.server import DRAIN, Server, make_server


@pytest.fixture
def panel(tmp_path: Path) -> Iterator[Server]:
    root = tmp_path / "root"
    put(root / "videos/goat/production.json", '{"title": "Goat", "cast": {}, "shots": []}')
    put(root / "videos/goat/type.txt", "what-if\n")
    script = tmp_path / "fake.py"
    put(script, FAKE)

    def command(_: Path, data: Path, model: str, session: str | None) -> list[str]:
        return [sys.executable, str(script), model, session or ""]

    s = make_server(root, 0, command=fake, logs=tmp_path / "logs")
    s.chats.command = command
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s
    s.chats.close()
    s.jobs.stop()
    s.shutdown()
    s.server_close()


def post(panel: Server, path: str, body: object, **headers: str) -> tuple[int, dict[str, Any]]:
    status, _, data = ask(panel, path, "POST", body, {"X-Studio": "1", **headers})
    return status, json.loads(data)


def new(panel: Server) -> str:
    status, talk = post(panel, "/api/chats", {"model": "haiku"})
    assert status == 201
    return str(talk["id"])


def read(panel: Server, talk: str, last: str, query: str = "", **headers: str) -> list[Any]:
    """Events until the first of the type `last`."""
    connection = http.client.HTTPConnection("127.0.0.1", panel.server_port, timeout=15)
    connection.request("GET", f"/api/chats/{talk}/events{query}", headers=headers)
    answer = connection.getresponse()
    assert answer.status == 200
    assert answer.getheader("Content-Type") == "text/event-stream"
    assert answer.getheader("Content-Length") is None
    assert answer.getheader("Cache-Control") == "no-store"
    events: list[Any] = []
    while line := answer.readline():
        if line.startswith(b"data: "):
            events.append(json.loads(line[6:]))
            if events[-1]["type"] == last and events[-1].get("state") != "started":
                break
    answer.close()
    connection.close()
    return events


def test_message_and_events_through_the_server(panel: Server) -> None:
    talk = new(panel)
    status, _ = post(panel, f"/api/chats/{talk}/send", {"text": "hello", "film": "goat"})
    assert status == 202
    events = read(panel, talk, "turn")
    assert next(e for e in events if e["type"] == "user")["film"] == "goat"
    assert next(e for e in events if e["type"] == "message")["text"].endswith("hello")
    last = events[-1]["seq"]
    post(panel, f"/api/chats/{talk}/send", {"text": "again"})
    later = read(panel, talk, "turn", f"?after={last}")
    assert min(e["seq"] for e in later if "seq" in e) == last + 1
    header = {"Last-Event-ID": str(last)}  # what a browser sends when it reconnects
    assert read(panel, talk, "turn", "?after=0", **header)[0]["seq"] == last + 1
    listed = json.loads(ask(panel, "/api/chats")[2])
    assert [c["id"] for c in listed["chats"]] == [talk]


def test_odd_event_numbers_start_from_the_beginning(panel: Server) -> None:
    talk = new(panel)
    post(panel, f"/api/chats/{talk}/send", {"text": "hello"})
    read(panel, talk, "turn")
    for after in ("-1", "x", "9" * 5000, "%0d%0aX:1"):
        assert read(panel, talk, "turn", f"?after={after}")[0]["type"] == "user"


def test_chat_keeps_the_protections(panel: Server) -> None:
    talk = new(panel)
    evil = {"Host": "evil.example"}
    for path in ("/api/chats", f"/api/chats/{talk}/events"):
        assert ask(panel, path, headers=evil)[0] == 403
    for path in ("/api/chats", *(f"/api/chats/{talk}/{a}" for a in ("send", "stop", "model"))):
        body = {"text": "hello", "model": "haiku"}
        assert ask(panel, path, "POST", body)[0] == 403
        assert post(panel, path, body, Origin="http://evil.example")[0] == 403
        assert post(panel, path, body, **evil)[0] == 403
    assert not panel.chats.get(talk).busy and len(panel.chats.list()) == 1


def test_unknown_addresses(panel: Server) -> None:
    talk = new(panel)
    for path in (f"/api/chats/{'0' * 32}/events", "/api/chats/x/events", f"/api/chats/{talk}"):
        assert ask(panel, path)[0] == 404
    assert ask(panel, f"/api/chats/{talk}/events", "HEAD")[0] == 404
    assert post(panel, "/api/chatsx", {})[0] == 404
    assert post(panel, f"/api/chats/{talk}/erase", {})[0] == 404


def test_only_messages_may_be_long(panel: Server) -> None:
    talk = new(panel)
    long = {"text": "", "images": [{"name": "x", "type": "image/png", "data": "A" * 2 * DRAIN}]}
    status, answer = post(panel, f"/api/chats/{talk}/send", long)
    assert status == 400 and "imaginea" in answer["error"]  # read whole, then judged
    assert post(panel, f"/api/chats/{talk}/title", {"title": "x" * 2000})[0] == 413
    huge = {"X-Studio": "1", "Content-Length": str(chat_http.BODY + 1)}
    connection = http.client.HTTPConnection("127.0.0.1", panel.server_port, timeout=15)
    connection.putrequest("POST", f"/api/chats/{talk}/send")
    for name, value in huge.items():
        connection.putheader(name, value)
    connection.endheaders()
    connection.send(b" " * chat_http.BODY)
    assert connection.getresponse().status == 413
    connection.close()


def test_chat_command_and_panel_order_share_the_queue(panel: Server) -> None:
    order = {"slug": "goat", "action": "plan"}
    assert post(panel, "/api/queue", order)[0] == 202
    put(panel.root / "go", "")
    deadline = time.monotonic() + 10
    while (panel.jobs.status() or {})["running"]:
        assert time.monotonic() < deadline
        time.sleep(0.02)
    talk = new(panel)
    post(panel, f"/api/chats/{talk}/send", {"text": "studio"})
    states = [e["state"] for e in read(panel, talk, "turn") if e["type"] == "job"]
    assert states == ["running"]
    now = json.loads(ask(panel, "/api/queue")[2])
    assert "id" not in now["job"] and now["job"]["action"] == "plan"  # the chat's
    assert [d["slug"] for d in now["done"]] == ["goat"]  # the panel's finished job is kept
