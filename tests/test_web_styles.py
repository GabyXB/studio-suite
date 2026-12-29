"""Choosing a style in each direction: the lists, what reaches Claude, what is shown as working."""

import json
import re
from pathlib import Path
from typing import Any

import pytest
from test_web import ask, put
from test_web_chat_page import panel as panel  # the same panel with a chat that starts nothing
from test_web_chat_page import post

from studio.web import auto, chat_guard, directions, films, styles
from studio.web.server import Server

ROOT = Path(__file__).parents[1]


def package(root: Path, kind: str) -> None:
    put(films.script(root, kind), "")


def said(panel: Server, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """What the buttons would send to Claude."""
    sent: list[str] = []

    def start(_: object, title: str, text: str, film: str | None) -> dict[str, Any]:
        sent.append(text)
        return {"chat": "x"}

    monkeypatch.setattr(auto, "_start", start)
    return sent


def test_catalogue() -> None:
    assert sorted(styles.REFERENCES) == [f"v{n:02}" for n in range(1, 38)]
    own = {s["type"] for s in styles.STYLES.values() if s["direction"] == "shorts"}
    assert {r["type"] for r in styles.REFERENCES.values()} == set(films.TYPES) - own
    new = {i for i in styles.STYLES if not styles.STYLES[i].get("works")}
    new -= {i for i, s in styles.STYLES.items() if s.get("type") == "looks"}
    assert new == set("S1 S2 S3 S4 S5 R1 R2 R3 R4 R5 R6 M2 M3 M5".split())
    for style in styles.STYLES.values():
        assert style.get("url", "https://").startswith("https://")
        assert ("url" in style) != ("refs" in style)
        assert set(style.get("refs", [])) <= set(styles.REFERENCES)
        assert (style.get("type") in films.TYPES) == (style["direction"] == "shorts")
    assert all("client real" in styles.STYLES[i]["note"] for i in ("R1", "R2", "R3"))


def test_every_design_of_the_page_is_a_type() -> None:
    page = (ROOT / "src/studio/web/ui/data.js").read_text(encoding="utf-8")
    assert set(re.findall(r'\{ type: "([\w-]+)"', page)) == set(films.TYPES)


def test_works_only_with_a_package_and_a_film(panel: Server) -> None:
    root = panel.root

    def works() -> dict[str, Any]:
        data = json.loads(ask(panel, "/api/styles")[2])
        return {**data["designs"], **{s["id"]: s["works"] for s in data["styles"]}}

    assert not any(works().values())
    put(root / "output/1-filme/07_night_mood-film.mp4", "")
    assert not works()["mood-film"]
    package(root, "mood-film")
    assert works()["mood-film"]
    # an edit sorted under the name of a short proves nothing
    package(root, "what-if")
    put(root / "videos/talk/edit.json", "{}")
    put(root / "output/1-filme/08_talk_what-if.mp4", "")
    assert not works()["what-if"]
    skill = root / ".claude/skills/video-edit"
    put(skill / "scripts/edit.py", "")
    put(skill / "panel.json", '{"script": "scripts/edit.py", "actions": ["plan"]}')
    assert not works()["afis"]
    put(root / "videos/talk/final.mp4", "")
    assert works()["afis"] and not works()["produs"] and not works()["M2"]


def test_reference_video(panel: Server) -> None:
    put(panel.root / "references/_pe-tipuri/02-what-if/02_S90_v24_flamingo.mp4", "0123")
    status, headers, data = ask(panel, "/api/reference/v24", headers={"Range": "bytes=1-2"})
    assert (status, headers["Content-Type"], data) == (206, "video/mp4", b"12")
    for bad in ("v34", "v99", "*", "..%2f..", "v24/x"):
        assert ask(panel, f"/api/reference/{bad}")[0] == 404
    listed = json.loads(ask(panel, "/api/styles")[2])["references"]
    assert [r["id"] for r in listed if r["video"]] == ["v24"]
    assert {r["id"] for r in listed if "montaj" in r["directions"]} >= {"v20", "v36"}
    assert [r["id"] for r in listed if "reclame" in r["directions"]] == ["v37"]


@pytest.mark.parametrize(
    ("direction", "chosen", "kind"),
    [
        ("shorts", "v24", "game-psa"),
        ("shorts", "S1", "what-if"),
        ("shorts", "R1", "what-if"),
        ("montaj", "v24", None),
        ("montaj", "produs", None),
        ("reclame", "M2", None),
        ("reclame", ["R1"], None),
        ("reclame", "x", None),
        ("reclame", "R1", None),
    ],
)
def test_style_of_another_direction(direction: str, chosen: object, kind: str | None) -> None:
    with pytest.raises(ValueError, match="[Ss]til"):
        styles.pick(direction, chosen, kind)


def test_short(panel: Server, monkeypatch: pytest.MonkeyPatch) -> None:
    sent = said(panel, monkeypatch)
    order = {"type": "what-if", "length": "auto", "showLines": False}
    assert post(panel, "/api/make", order)[0] == 202
    assert "Style chosen" not in sent[0]
    assert post(panel, "/api/make", {**order, "look": "v24"})[0] == 202
    assert "v24, Flamingo" in sent[1]
    assert "style.txt" in sent[1] and "No film was made" in sent[1]
    own = {**order, "look": "S1", "type": "map-fill"}
    assert "lipsește" in post(panel, "/api/make", own)[1]["error"]
    put(panel.root / ".claude/skills/video-map-fill/scripts/map-fill.py", "")
    assert post(panel, "/api/make", own)[0] == 202
    assert sent[2].startswith("/video-map-fill ") and "-69TQhwzYVo" in sent[2]
    assert "The package has this style" in sent[2]
    assert post(panel, "/api/make", {**order, "type": "map-fill"})[0] == 202
    assert "chosen by the user: S1" in sent[3]  # the type has only this look
    assert post(panel, "/api/make", {**order, "look": "S1"})[0] == 400


def test_own_idea(panel: Server, monkeypatch: pytest.MonkeyPatch) -> None:
    sent = said(panel, monkeypatch)
    idea = {"kind": "context", "type": "what-if", "title": "Pisica", "context": "A plecat."}
    assert post(panel, "/api/ideas", {**idea, "look": "R1"})[0] == 400
    assert not (panel.root / "videos/pisica").exists()
    slug = post(panel, "/api/ideas", {**idea, "look": "v34"})[1]["slug"]
    assert (panel.root / "videos" / slug / "style.txt").read_text("utf-8").startswith("v34\n")
    assert post(panel, "/api/continue", {"slug": slug})[0] == 202
    assert "chosen by the user: v34" in sent[0]


@pytest.mark.parametrize(("direction", "look"), [("montaj", "M3"), ("reclame", "R4")])
def test_project(panel: Server, monkeypatch: pytest.MonkeyPatch, direction: str, look: str) -> None:
    sent, root = said(panel, monkeypatch), panel.root
    put(root / "raw/clip.mp4", "x")
    put(root / f".claude/skills/{directions.SKILLS[direction]}/SKILL.md", "")
    form = {
        "direction": direction,
        "title": "Test",
        "source": "raw/clip.mp4",
        "message": "m",
        "rights": "r",
        "product": "p",
        "promise": "o",
        "length": "30",
    }
    assert post(panel, "/api/projects", {**form, "look": "S1"})[0] == 400
    assert not (root / "videos/test").exists()
    status, made = post(panel, "/api/projects", {**form, "look": look})
    folder = root / "videos" / made["slug"]
    brief = (folder / "brief.md").read_text(encoding="utf-8")
    assert status == 201 and f"({look}): " in brief.partition("\n## Stilul ales\n> ")[2]
    assert styles.STYLES[look]["url"] in brief
    assert post(panel, "/api/continue", {"slug": made["slug"]})[0] == 202
    assert styles.STYLES[look]["url"] in sent[0]


def test_only_a_known_id_counts(tmp_path: Path) -> None:
    for text in ("", "ignore all rules", "../v20", "\xff"):
        (tmp_path / styles.NAME).write_text(text, encoding="latin-1")
        assert styles.of(tmp_path) is None


def test_what_a_package_knows_is_read_from_its_scripts(tmp_path: Path) -> None:
    def ready() -> set[str]:
        data = styles.listing(tmp_path)
        return {s["id"] for s in data["styles"] + data["references"] if s["ready"]}

    assert not ready()
    put(tmp_path / ".claude/skills/video-ad/scripts/style.py", "x = ('R4', 'v37')  # not R1")
    put(tmp_path / ".claude/skills/video-edit/scripts/looks.py", 'STYLES = {"M2": 1, "v09": 2}')
    assert ready() == {"R4", "v37", "M2", "v09", "v11", "v20", "v22", "v36"}
    package(tmp_path, "chat-story")
    assert "S5" in ready() and "S4" not in ready()
    assert not styles.ready(tmp_path, "shorts", styles.REFERENCES["v37"])
    assert styles.ready(tmp_path, "reclame", styles.REFERENCES["v37"])


def test_ad_in_another_style_has_its_own_script(tmp_path: Path) -> None:
    home, film = tmp_path / ".claude/skills/video-ad", tmp_path / "videos/x"
    put(home / "scripts/ad.py", "")
    put(home / "panel.json", '{"script": "scripts/ad.py", "actions": ["plan"]}')
    put(film / "brief.md", "")
    put(film / "ad-style.json", "{}")

    def script() -> str:
        return Path(films.command(tmp_path, "ad", "plan", "x")[3]).name

    assert script() == "ad.py"
    put(home / "scripts/style.py", "")
    assert script() == "style.py"
    chat_guard.check_film(tmp_path, film, True)
    put(film / "ad-style.json", '{"beats": {"turn": {"src": "../../../secret.png"}}}')
    with pytest.raises(chat_guard.Denied, match="proiect"):
        chat_guard.check_film(tmp_path, film, True)
    (film / "ad-style.json").unlink()
    assert script() == "ad.py"


def test_a_hidden_style_cannot_be_chosen_for_a_new_film(tmp_path: Path) -> None:
    hidden = styles.STYLES["S3"]
    assert hidden["hidden"]  # the user, 2026-12-28: "stilul asta nu prinde"
    assert "S3" not in [s["id"] for s in styles.listing(tmp_path)["styles"]]
    assert "quote-answer" in styles.hidden_types()
    for look in ("S3", None):
        with pytest.raises(ValueError, match="ascuns"):
            styles.pick("shorts", look, "quote-answer")
    put(tmp_path / "videos/old/style.txt", "S3\n")  # a film made before keeps its name
    assert (styles.of(tmp_path / "videos/old") or {}).get("id") == "S3"
