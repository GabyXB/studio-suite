"""Styles added from the panel, with a simulated Claude and a reference made by ffmpeg."""

import http.client
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from test_web import ask
from test_web_chat_page import panel, post  # noqa: F401

from studio.web import auto, custom, directions, films, styles
from studio.web.server import Server


@pytest.fixture
def said(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    texts: list[str] = []

    def start(chats: object, title: str, text: str, film: object) -> dict[str, str]:
        texts.append(text)
        return {"chat": "c1"}

    monkeypatch.setattr(auto, "_start", start)
    return texts


def raw(server: Server, data: bytes, headers: dict[str, str]) -> tuple[int, dict[str, str]]:
    line = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=20)
    line.request("POST", "/api/styles/upload", data, headers)
    reply = line.getresponse()
    return reply.status, json.loads(reply.read() or b"{}")


class Chats:
    def __init__(self, root: Path) -> None:
        self.root = root


def written(root: Path, style: str, **more: str) -> None:
    home = custom.folder(root, style.removeprefix("x-"))
    (home / "analysis.md").write_text("# How it is made", encoding="utf-8")
    data = {"name": "Titluri mari", "look": "cuvinte cât ecranul", "fit": "good", **more}
    (home / "style.json").write_text(json.dumps(data), encoding="utf-8")


def test_every_listed_style_is_in_exactly_one_group(tmp_path: Path) -> None:
    listing = styles.listing(tmp_path)
    for direction, groups in listing["groups"].items():
        placed = [key for group in groups for key in group["styles"]]
        wanted = {s["id"] for s in listing["styles"] if s["direction"] == direction}
        if direction == directions.SHORTS:
            hidden = {s["type"] for s in styles.STYLES.values() if s.get("hidden")}
            made = {s["type"] for s in styles.STYLES.values() if s["direction"] == direction}
            wanted = set(films.TYPES) - hidden - made | {  # looks share a type: by id
                s["id"] if s["type"] == "looks" else s["type"]
                for s in listing["styles"]
                if s["direction"] == direction
            }
        else:
            wanted |= {r["id"] for r in listing["references"] if direction in r["directions"]}
        assert sorted(placed) == sorted(wanted), direction


def test_a_style_from_a_description(tmp_path: Path, said: list[str]) -> None:
    body = {"direction": "reclame", "description": "Text uriaș,\ntăieturi pe ritm"}
    made = auto.new_style(Chats(tmp_path), body)  # type: ignore[arg-type]
    assert made["chat"] == "c1" and "style.json" in said[0] and "Text uriaș" in said[0]
    [row] = custom.rows(tmp_path)
    assert row["state"] == "pending"
    with pytest.raises(ValueError):
        styles.pick("reclame", made["id"], root=tmp_path)

    written(tmp_path, made["id"], fit="partial", not_matched="filmarea reală")
    style = styles.pick("reclame", made["id"], root=tmp_path)
    assert style and "filmarea reală" in styles.line(style)
    with pytest.raises(ValueError):
        styles.pick("montaj", made["id"], root=tmp_path)
    assert any(s["id"] == made["id"] and s["ready"] for s in styles.listing(tmp_path)["styles"])
    film = tmp_path / "videos" / "un-film"
    film.mkdir()
    styles.save(film, style, known=True)
    assert (styles.of(film) or {}).get("id") == made["id"]


def test_a_short_style_needs_a_real_type(tmp_path: Path, said: list[str]) -> None:
    made = auto.new_style(Chats(tmp_path), {"direction": "shorts", "description": "x"})  # type: ignore[arg-type]
    written(tmp_path, made["id"], type="nu-exista")
    assert custom.rows(tmp_path)[0]["state"] == "broken"
    written(tmp_path, made["id"], type="motion-reel")
    assert styles.pick("shorts", made["id"], "motion-reel", tmp_path)
    with pytest.raises(ValueError):
        styles.pick("shorts", made["id"], "what-if", tmp_path)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg")
def test_a_style_from_a_video(tmp_path: Path, said: list[str]) -> None:
    clip = tmp_path / "clip.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=red:s=180x320:d=2", "-f", "lavfi",
         "-i", "color=blue:s=180x320:d=2", "-filter_complex", "concat=n=2", str(clip)],
        check=True,
    )  # fmt: skip
    with clip.open("rb") as sent:
        key = custom.upload(tmp_path, sent, clip.stat().st_size)
    made = auto.new_style(Chats(tmp_path), {"direction": "montaj", "upload": key})  # type: ignore[arg-type]
    home = custom.folder(tmp_path, key)
    assert made["id"] == f"x-{key}" and custom.poster(tmp_path, made["id"])
    assert (home / "sheet-1.jpg").is_file()
    assert "Hard cuts: 1" in (home / "measures.md").read_text(encoding="utf-8")
    assert "measures.md" in said[0]
    with pytest.raises(ValueError):  # the same file is not used twice
        custom.intake(tmp_path, {"direction": "montaj", "upload": key})


@pytest.mark.parametrize(
    "link",
    ["http://example.com/a.mp4", "file:///c:/x", "https://127.0.0.1/a", "https://10.0.0.1/a"],
)
def test_only_public_https_links(link: str) -> None:
    with pytest.raises(ValueError):
        custom.check_link(link)


def test_an_empty_form_makes_nothing(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        custom.intake(tmp_path, {"direction": "shorts"})
    assert not (tmp_path / "videos").exists()


def test_upload_then_new_style_in_the_panel(panel: Server, said: list[str]) -> None:  # noqa: F811
    root = panel.chats.root
    assert raw(panel, b"not a video", {})[0] == 403  # not from the page of the panel
    status, answer = raw(panel, b"not a video", {"X-Studio": "1"})
    assert status == 200 and custom.reference(custom.folder(root, answer["upload"]))
    status, refused = post(panel, "/api/styles/new", {"direction": "montaj", **answer})
    assert status == 400 and "film" in refused["error"] and not said

    status, made = post(panel, "/api/styles/new", {"direction": "montaj", "description": "d"})
    assert status == 202 and made["chat"] == "c1"
    picture = custom.folder(root, made["id"][2:]) / "poster.jpg"
    picture.write_bytes(b"jpg")
    assert ask(panel, f"/api/styles/poster/{made['id']}")[0] == 200
    assert ask(panel, "/api/styles/poster/x-../../.env")[0] == 404
