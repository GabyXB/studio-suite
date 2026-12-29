"""The ElevenLabs page of the panel. The service is simulated; the key is made up."""

import json
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from test_elevenlabs import ANA, BOB, COPY, KEY, Service, calls, folder, service
from test_web import ask, fake, put

from studio import elevenlabs
from studio.web import chat_guard, chat_setup
from studio.web.server import Server, make_server

__all__ = ["folder", "service"]
# the same program as in the panel, sent to the simulated service
START = """
import pathlib, sys, time
from studio import elevenlabs
elevenlabs.API, elevenlabs.KEY_FILE = sys.argv[1], pathlib.Path(sys.argv[2])
while pathlib.Path("wait").exists():
    time.sleep(0.02)
elevenlabs.main(sys.argv[3:])
"""


@pytest.fixture
def panel(
    service: Service, folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Server]:
    put(folder / "type.txt", "what-if\n")

    def command(*args: str) -> list[str]:
        return [sys.executable, "-c", START, elevenlabs.API, str(elevenlabs.KEY_FILE), *args]

    monkeypatch.setattr(elevenlabs, "command", command)
    s = make_server(tmp_path, 0, command=fake, logs=tmp_path / "logs")
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s
    s.chats.close()
    s.jobs.stop()
    s.shutdown()
    s.server_close()


def post(panel: Server, path: str, body: object) -> tuple[int, dict[str, Any]]:
    status, _, data = ask(panel, path, "POST", body, {"X-Studio": "1"})
    assert KEY.encode() not in data
    return status, json.loads(data)


def get(panel: Server, path: str) -> tuple[int, dict[str, Any]]:
    status, _, data = ask(panel, path)
    assert KEY.encode() not in data
    return status, json.loads(data)


def end(panel: Server) -> dict[str, Any]:
    for _ in range(600):
        queue = get(panel, "/api/queue")[1]
        if not queue["job"]["running"] and not queue["waiting"]:
            return dict(queue["job"])
        time.sleep(0.05)
    raise AssertionError("still running")


def test_key(panel: Server, tmp_path: Path) -> None:
    assert get(panel, "/api/voice")[1] == {"key": True, "limit": 150, "sample": None}
    assert post(panel, "/api/voice/key", {"key": None}) == (200, {"key": False})
    assert get(panel, "/api/voice")[1]["key"] is False
    assert get(panel, "/api/voice/list")[0] == 502
    assert post(panel, "/api/voice/test", {"voice": ANA, "text": "Hi."})[0] == 409
    status, answer = post(panel, "/api/voice/key", {"key": "wrong key"})
    assert status == 400 and "wrong key" not in answer["error"]
    assert post(panel, "/api/voice/key", {"key": f" {KEY}\n"}) == (200, {"key": True})
    assert ask(panel, "/api/voice/key", "POST", {"key": KEY})[0] == 403  # not from our page
    inside = [p for p in tmp_path.rglob("*") if p.is_file() and p != elevenlabs.KEY_FILE]
    assert not [p for p in inside if KEY.encode() in p.read_bytes()]


def test_list(panel: Server) -> None:
    status, data = get(panel, "/api/voice/list")
    assert status == 200 and [v["id"] for v in data["voices"]] == [ANA, BOB]
    assert data["account"]["tier"] == "free"


def test_short_sample_runs_once(panel: Server, service: Service, tmp_path: Path) -> None:
    order = {"voice": ANA, "text": "-- Hello."}
    for bad in ({"voice": ANA, "text": "x" * 151}, {"voice": "../x", "text": "Hi."}, {}):
        assert post(panel, "/api/voice/test", bad)[0] == 400
    put(tmp_path / "wait", "")
    status, queue = post(panel, "/api/voice/test", order)
    assert status == 202 and queue["job"]["action"] == "eleven-test"
    assert post(panel, "/api/voice/test", order)[0] == 409
    assert post(panel, "/api/voice/test", {"voice": BOB, "text": "Hi."})[0] == 409
    assert KEY not in " ".join(map(str, panel.jobs.process.args))  # type: ignore[union-attr]
    (tmp_path / "wait").unlink()
    job = end(panel)
    assert job["code"] == 0 and "9 credite consumate" in job["tail"]
    assert [c["body"]["text"] for c in calls(service)] == ["-- Hello."]
    status, headers, data = ask(panel, "/api/voice/sample")
    assert status == 200 and data[:4] == b"RIFF"
    assert KEY not in "".join(p.read_text(encoding="utf-8") for p in panel.jobs.logs.iterdir())


def test_copy_of_a_person_says_nothing(panel: Server, service: Service) -> None:
    post(panel, "/api/voice/test", {"voice": COPY, "text": "Hi."})
    job = end(panel)
    assert job["code"] == 1 and "persoane reale" in job["tail"] and not calls(service)


def test_film(panel: Server, service: Service, folder: Path, tmp_path: Path) -> None:
    start = {"slug": "goat", "action": "eleven"}
    page = get(panel, "/api/film/goat")[1]["eleven"]
    assert page == {"engine": "local", "voices": {}, "key": True, "characters": 27} | {
        "scene": False,
        "takes": 1,
        "made": {},
    }
    assert post(panel, "/api/queue", start)[0] == 409  # nobody chose it
    choice = {"slug": "goat", "engine": "elevenlabs", "voices": {"ana": ANA}}
    assert post(panel, "/api/voice/film", choice)[0] == 400
    choice["voices"] = {"ana": ANA, "bob": BOB}
    status, film = post(panel, "/api/voice/film", choice)
    assert status == 200 and film["eleven"]["engine"] == "elevenlabs"
    put(tmp_path / "wait", "")
    assert post(panel, "/api/queue", start)[0] == 202
    assert post(panel, "/api/queue", start)[0] == 409
    assert post(panel, "/api/voice/film", {**choice, "engine": "local"})[0] == 409  # it is running
    (tmp_path / "wait").unlink()
    assert end(panel)["code"] == 0 and len(calls(service)) == 2
    # one take per speaker, not line by line
    assert all(c["path"].endswith("/with-timestamps") for c in calls(service))
    assert all(len(p["parts"]) for p in get(panel, "/api/film/goat")[1]["cast"])
    assert post(panel, "/api/voice/film", {**choice, "engine": "local"})[0] == 200
    assert "eleven-" not in (folder / "production.json").read_text(encoding="utf-8")


PROGRESS = Path(__file__).parents[1] / "src/studio/web/ui/progress.js"
needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node runs the page's own code")


def progress(*jobs: dict[str, Any]) -> list[dict[str, Any]]:
    """What the page would show for these jobs."""
    code = PROGRESS.read_text(encoding="utf-8") + (
        "\nimport fs from 'node:fs';"
        "\nconst jobs = JSON.parse(fs.readFileSync(0, 'utf8'));"
        "\nprocess.stdout.write(JSON.stringify(jobs.map(voiceProgress)));"
    )
    node = [str(shutil.which("node")), "--input-type=module", "-e", code]
    ran = subprocess.run(node, input=json.dumps(jobs).encode(), capture_output=True, check=True)
    return list(json.loads(ran.stdout))


@needs_node
def test_progress_of_a_real_log(panel: Server, folder: Path) -> None:
    voices = {"ana": ANA, "bob": BOB}
    post(panel, "/api/voice/film", {"slug": "goat", "engine": "elevenlabs", "voices": voices})
    post(panel, "/api/queue", {"slug": "goat", "action": "eleven"})
    job = end(panel)
    lines = job["tail"].splitlines(keepends=True)
    running = [{**job, "running": True, "code": None, "tail": "".join(lines[:n])} for n in range(5)]
    shown = progress(*running, job)
    assert [s["text"] for s in shown] == [
        "Se încarcă…",
        "0%, replica 1 din 3",
        "33%, replica 2 din 3",
        "66%, replica 3 din 3",
        "100%, se salvează…",
        "Gata: 3 din 3 replici.",
    ]
    assert shown[0]["value"] is None and shown[1]["value"] == 0
    # everything is on the disk already
    post(panel, "/api/queue", {"slug": "goat", "action": "eleven"})
    assert progress(end(panel))[0]["text"] == "Gata: replicile erau deja făcute."


@needs_node
def test_progress_that_ends_badly() -> None:
    made = (
        "12 replici, 12 de făcut, 90 caractere\nvoice/eleven-0a.wav: 2.1 s, 5 credite consumate\n"
    )
    wait, own, python, stopped = progress(
        {"action": "eleven"},
        {"running": False, "code": 1, "tail": made + "ElevenLabs nu răspunde."},
        {"running": False, "code": 1, "tail": "Traceback\nPermissionError: [WinError 5]"},
        {"running": False, "code": 1, "stopped": True, "tail": made},
    )
    assert wait["state"] == "wait"
    assert own["text"].startswith("A eșuat: ElevenLabs nu răspunde. 1 din 12 sunt gata")
    assert "WinError" not in python["text"] and "Jurnal" in python["text"]
    assert stopped["text"].startswith("Oprită. 1 din 12")


def test_film_without_lines(panel: Server, tmp_path: Path) -> None:
    put(tmp_path / "videos" / "cut" / "edit.json", "{}")
    choice = {"slug": "cut", "engine": "elevenlabs", "voices": {}}
    assert post(panel, "/api/voice/film", choice)[0] == 409


def test_chat_has_no_key_and_does_not_choose(panel: Server, tmp_path: Path) -> None:
    key, choice = str(elevenlabs.KEY_FILE), "videos/goat/voice-engine.json"
    root = tmp_path / "project"
    root.mkdir()
    for path in (key, "../profile/elevenlabs.key", str(Path.home() / ".studio-video/x.key")):
        with pytest.raises(chat_guard.Denied):
            chat_guard.readable(root, path)
    with pytest.raises(chat_guard.Denied, match="numai utilizatorul"):
        chat_guard.writable(tmp_path, choice)
    assert KEY not in json.dumps([chat_setup.environment(), chat_setup.settings()])
