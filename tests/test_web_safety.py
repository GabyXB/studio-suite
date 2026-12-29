"""What the scripts are given: values that would leave the film's folder or run code are refused."""

import json
import sys
from pathlib import Path

import pytest
from test_web import ask, fake, put, server
from test_web_directions import skill

from studio.web import chat_guard
from studio.web.server import Refused, Server, make_server

__all__ = ["server"]
FILM = "videos/mike/edit.json"


@pytest.mark.parametrize(
    "bad",
    [
        {"voice_filter": "ametadata=mode=print:file=start.bat"},
        {"voice_filter": "volume=2,ametadata=mode=print:file=x"},
        {"voice_filter": "volume=2\nx"},
        {"voice_filter": 5},
        {"scenes": [{"footage": {"from": 1, "crop": "0,drawtext=textfile=x"}}]},
        {"scenes": [{"items": [{"kind": "big", "fill": 'red"/><img src=x onerror=alert(1)>'}]}]},
        {"scenes": [{"items": [{"kind": "cloud", "list": [["a", '1"', 2, 3]]}]}]},
        {"scenes": [{"items": [{"kind": "svg", "svg": "<script>1</script>"}]}]},
        {"scenes": [{"items": [{"kind": "svg", "svg": '<path d="M0 0" onload="x()"/>'}]}]},
        {"scenes": [{"items": [{"kind": "svg", "svg": '<image href="file:///c:/x"/>'}]}]},
        {"scenes": [{"items": [{"kind": "svg", "svg": '<g fill="url(http://x/y)"/>'}]}]},
        {"scenes": [{"items": [{"kind": "svg", "svg": "<g><img src=x></g>"}]}]},
        {"scenes": [{"items": [{"kind": "svg", "svg": None}]}]},
    ],
)
def test_edit_that_would_run_something(tmp_path: Path, bad: dict[str, object]) -> None:
    with pytest.raises(chat_guard.Denied):
        chat_guard.check_edit(bad)
    given = {"file_path": FILM, "content": json.dumps(bad)}
    with pytest.raises(chat_guard.Denied):
        chat_guard.check(tmp_path, "Write", given)


def test_ordinary_edit(tmp_path: Path) -> None:
    good = {
        "voice_filter": "highpass=f=85,afftdn=nr=10:nf=-42,acompressor=threshold=-30dB:ratio=2.5",
        "scenes": [
            {"footage": {"from": 1.5, "crop": 420}, "items": [{"kind": "big", "say": "we're, 5%"}]},
            {"items": [{"kind": "svg", "svg": '<path d="M1 2l3 4" fill="$accent"/>'}]},
        ],
    }
    chat_guard.check(tmp_path, "Write", {"file_path": FILM, "content": json.dumps(good)})


def test_edits_of_this_project_pass() -> None:
    root = Path(__file__).parents[1]
    for path in sorted((root / "videos").glob("*/edit.json")):
        chat_guard.check_edit(json.loads(path.read_text(encoding="utf-8-sig")))


def test_page_buttons_check_the_files_too(server: Server) -> None:
    root = server.root
    skill(root, "video-edit")
    put(root / FILM, '{"voice_filter": "ametadata=mode=print:file=x.bat"}')
    with pytest.raises(Refused, match="voice_filter"):
        server.jobs.add("mike", "stills", None, None, None)
    put(root / "videos/goat/production.json", '{"cast": {"../../x": {}}, "shots": []}')
    with pytest.raises(Refused, match="personaj"):
        server.jobs.add("goat", "plan", "what-if", None, None)


@pytest.mark.parametrize(
    "path",
    ["%5C%5Chost%5Cshare%5Ca.mp4", "//host/share/a.mp4", "C:/a.mp4", "videos%5Cgoat%5Ca.jpg"],
)
def test_file_of_another_computer_is_not_looked_at(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, path: str
) -> None:
    import threading

    s = make_server(tmp_path, 0, command=fake, logs=tmp_path / "logs")
    threading.Thread(target=s.serve_forever, daemon=True).start()
    looked: list[str] = []
    real = Path.resolve

    def resolve(self: Path, strict: bool = False) -> Path:
        looked.append(str(self))
        return real(self, strict)

    try:
        monkeypatch.setattr(Path, "resolve", resolve)
        assert ask(s, f"/files/{path}")[0] == 404
        assert not looked, sys.platform
    finally:
        s.chats.close()
        s.shutdown()
        s.server_close()
