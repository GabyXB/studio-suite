"""The film page: data from files, writes, takes and the queue. Temporary folders only."""

import json
import os
import shutil
import subprocess
import threading
import time
import wave
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from test_web import ask, fake, put

from studio.web import filmpage, server, takes, texts
from studio.web.server import Refused, Server, make_server

VOICES = Path(__file__).parents[1] / takes.VOICES
LINES = """# The Box
Two cats.

Status: chosen by the cold reader, not yet approved by the user.

| # | Who | Line | Romanian | Wants | Stressed |
|---|---|---|---|---|---|
| 1 | Mabel | See that? It's a box. | Vezi? E o cutie. | teaches | box |
| 2 | Kate | No \\| yes! | Nu \\| da! | begs | no |
| 3 | Mabel | Get in. | Intră. | orders | in |

Changed after the cold read: nothing | at all.
"""
PRODUCTION = {
    "title": "The Box",
    "cast": {"mabel": {"persona": "An old cat"}, "kate": {"persona": "A woman"}},
    "shots": [
        {
            "id": "01",
            "lines": [
                {"who": "mabel", "text": "See|*that?*", "how": "Slow.", "wav": "voice/01-1.wav"}
            ],
        },
        {"id": "02", "lines": [{"who": "mabel", "text": "It's a *box.*", "how": "Flat."}]},
        {"id": "03", "lines": [{"who": "kate", "text": "No|yes!", "how": "Loud."}]},
        {"id": "04", "lines": [{"who": "mabel", "text": "Get in.", "how": "Short."}]},
    ],
}


def sound(path: Path, samples: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(24000)
        out.writeframes(np.asarray(samples, dtype="<i2").tobytes())


@pytest.fixture
def panel(tmp_path: Path) -> Iterator[Server]:
    root = tmp_path / "root"
    film = root / "videos" / "box"
    put(film / "production.json", json.dumps(PRODUCTION))
    put(film / "type.txt", "pet-confession\n")
    (film / "lines.md").write_bytes(LINES.replace("\n", "\r\n").encode())
    put(film / "final.mp4", "0123456789")
    put(root / "videos" / "bare" / "notes.txt", "")
    put(root / "videos" / "goat" / "production.json", "{}")
    put(root / "videos" / "goat" / "type.txt", "what-if")
    put(root / "secret.md", "secret")
    (root / takes.VOICES).parent.mkdir(parents=True)
    shutil.copy(VOICES, root / takes.VOICES)
    s = make_server(root, 0, command=fake, logs=tmp_path / "logs")
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s
    s.jobs.stop()
    s.shutdown()
    s.server_close()


def get(panel: Server, path: str) -> tuple[int, dict[str, Any]]:
    status, _, data = ask(panel, path)
    return status, json.loads(data)


def post(panel: Server, path: str, body: object, **headers: str) -> tuple[int, dict[str, Any]]:
    status, _, data = ask(panel, path, "POST", body, {"X-Studio": "1", **headers})
    return status, json.loads(data)


def film(panel: Server, slug: str = "box") -> dict[str, Any]:
    return get(panel, f"/api/film/{slug}")[1]


def stage(page: dict[str, Any], name: str) -> str:
    return next(s["text"] for s in page["stages"] if s["id"] == name)


def until(true: Callable[[], object]) -> None:
    deadline = time.monotonic() + 10
    while not true():
        assert time.monotonic() < deadline
        time.sleep(0.02)


# ---- routes ----


def test_interface_is_served_beside_the_old_panel(panel: Server) -> None:
    status, headers, data = ask(panel, "/ui/")
    assert status == 200 and b"app.js" in data and "text/html" in headers["Content-Type"]
    assert ask(panel, "/ui")[1]["Location"] == "/ui/"
    assert ask(panel, "/ui/icon.svg")[1]["Content-Type"] == "image/svg+xml"
    assert b"app.js" not in ask(panel, "/")[2]


@pytest.mark.parametrize(
    "path",
    [
        "/ui/../server.py",
        "/ui/%2e%2e/server.py",
        "/ui/..%5cserver.py",
        "/ui/%00",
        "/api/film/..",
        "/api/film/%2e%2e%2fvideos",
        "/api/film/",
        "/api/take/box/mabel/0",
        "/api/take/../mabel/0",
        "/api/take/box/..%2f..%2fsecret/0",
        "/files/videos/box/lines.md",
        "/files/videos/box/x.svg",
    ],
)
def test_nothing_else_is_served(panel: Server, path: str) -> None:
    put(panel.root / "videos" / "box" / "x.svg", "<svg/>")
    status, _, data = ask(panel, path)
    assert status == 404 and b"secret" not in data


@pytest.mark.parametrize("path", [p for p in server.LIMITS if p != "/api/job"])
def test_new_routes_keep_the_protections(panel: Server, path: str) -> None:
    before = (panel.root / "videos/box/lines.md").read_bytes()
    body = {"slug": "box", "action": "plan", "t": 1, "text": "x"}
    assert ask(panel, path, "POST", body)[0] == 403
    assert post(panel, path, body, Origin="http://evil.example")[0] == 403
    assert post(panel, path, body, Host="evil.example")[0] == 403
    assert post(panel, path, {"text": "x" * server.LIMITS[path]})[0] == 413
    assert post(panel, path, ["box"])[0] == 400
    assert panel.jobs.status() is None
    assert (panel.root / "videos/box/lines.md").read_bytes() == before
    assert not (panel.root / "videos/box/remarks.md").exists()


def test_reading_needs_this_computers_name(panel: Server) -> None:
    for path in ("/ui/", "/api/studio", "/api/film/box", "/api/queue", "/api/take/box/mabel/0"):
        assert ask(panel, path, headers={"Host": "evil.example"})[0] == 403


# ---- the page's data ----


def test_page_shows_what_the_files_say(panel: Server) -> None:
    page = film(panel)
    assert page["title"] == "The Box" and page["lines"]["source"] == "lines.md"
    assert [r["en"] for r in page["lines"]["rows"]] == [
        "See that? It's a box.",
        "No | yes!",
        "Get in.",
    ]
    assert all(r["inFilm"] for r in page["lines"]["rows"])  # split over shots and marked there
    assert stage(page, "replici") == "Te așteaptă"
    assert stage(page, "voci") == "Lipsesc 1"
    assert stage(page, "cadre") == "Nefăcute"


def test_film_with_few_files_is_empty_not_invented(panel: Server) -> None:
    page = film(panel, "bare")
    assert page["title"] == "Bare" and page["final"] is None
    assert page["lines"]["rows"] == page["cast"] == page["stills"]["images"] == []
    assert page["idea"]["chosen"] is None and page["remarks"]["items"] == []
    assert {s["state"] for s in page["stages"]} == {"none"}
    rows = {f["slug"]: f for f in get(panel, "/api/studio")[1]["films"]}
    assert rows["bare"]["state"] == "Nerandat" and rows["bare"]["thumb"] is None


def test_broken_files_do_not_break_the_page(panel: Server) -> None:
    folder = panel.root / "videos" / "goat"
    for text in (
        '{"shots": 3}',
        '{"shots": [1, {"lines": [2, {"who": 4}]}], "cast": []}',
        "[",
        "[]",
    ):
        put(folder / "production.json", text)
        assert get(panel, "/api/film/goat")[0] == 200
    (folder / "lines.md").write_bytes(b"\xff\xfe")
    assert "UTF-8" in film(panel, "goat")["lines"]["problem"]
    put(folder / "lines.md", "no table")
    assert film(panel, "goat")["lines"]["problem"] is None  # neutral, not red


def test_idea_from_briefs(panel: Server) -> None:
    text = (
        "# Briefs\n\n## 1. The Door (cat)\n**Pe scurt:** Plouă.\n\n"
        "## 2. The Box (cat, again)\n**Pe scurt:** Cutia.\n- x\n\n## Ranking\n1. **The Box**\n"
    )
    put(panel.root / "videos/box/briefs.md", text)
    idea = film(panel)["idea"]
    assert idea["chosen"] == {"title": "The Box", "text": "Cutia."}
    assert [b["title"] for b in idea["briefs"]] == ["The Door"]


def test_stills_get_times_only_when_every_shot_has_one(panel: Server) -> None:
    build = panel.root / "videos/box/build"
    put(build / "page/production.js", 'window.FILM = {"shots": [{"start": 0}, {"start": 1.5}]}')
    put(build / "stills/000.jpg", "")
    assert [i["t"] for i in film(panel)["stills"]["images"]] == [None]
    put(build / "stills/001.jpg", "")
    assert [i["t"] for i in film(panel)["stills"]["images"]] == [0, 1.5]


# ---- editing lines ----


def test_edit_changes_only_its_cells(panel: Server) -> None:
    path = panel.root / "videos/box/lines.md"
    production = (panel.root / "videos/box/production.json").read_bytes()
    before, version = path.read_bytes(), film(panel)["lines"]["version"]
    edits = [{"n": 1, "en": "Maybe | later,\n ok!", "ro": "Poate."}]
    status, page = post(panel, "/api/lines", {"slug": "box", "version": version, "lines": edits})
    assert status == 200 and page["lines"]["rows"][1]["en"] == "Maybe | later, ok!"
    assert [r["inFilm"] for r in page["lines"]["rows"]] == [True, False, True]
    assert stage(page, "film") == "De refăcut"
    old = b"| No \\| yes! | Nu \\| da! |"
    new = b"| Maybe \\| later, ok! | Poate. |"
    assert path.read_bytes() == before.replace(old, new) != before
    assert (panel.root / "videos/box/production.json").read_bytes() == production
    assert sorted(p.name for p in path.parent.iterdir() if "tmp" in p.name) == []


def test_edit_refused_when_the_file_changed(panel: Server) -> None:
    path = panel.root / "videos/box/lines.md"
    version = film(panel)["lines"]["version"]
    path.write_bytes(path.read_bytes().replace(b"Get in.", b"Get out."))
    now = path.read_bytes()
    edit = {"slug": "box", "version": version, "lines": [{"n": 0, "en": "Mine."}]}
    status, answer = post(panel, "/api/lines", edit)
    assert status == 409 and answer["changed"]
    assert post(panel, "/api/approve", {**edit, "approved": True})[0] == 409
    assert path.read_bytes() == now


@pytest.mark.parametrize(
    "lines",
    [
        [],
        "x",
        [{"n": 3, "en": "x"}],
        [{"n": -1, "en": "x"}],
        [{"n": True, "en": "x"}],
        [{"n": 0, "en": "  "}],
        [{"n": 0, "en": 5}],
        [{"n": 0, "en": "x" * 501}],
        [{"n": 0, "en": "a\u0000b"}],
        [{"n": 0, "en": "\ud800"}],
        [{"n": 1, "en": "fine"}, {"n": 0, "en": ""}],
    ],
)
def test_bad_edits_write_nothing(panel: Server, lines: object) -> None:
    path = panel.root / "videos/box/lines.md"
    before, version = path.read_bytes(), film(panel)["lines"]["version"]
    body = {"slug": "box", "version": version, "lines": lines}
    assert post(panel, "/api/lines", body)[0] == 400
    assert path.read_bytes() == before


def test_approval_is_the_status_line_and_new_english_withdraws_it(panel: Server) -> None:
    path = panel.root / "videos/box/lines.md"

    def send(route: str, **body: object) -> dict[str, Any]:
        version = film(panel)["lines"]["version"]
        status, page = post(panel, route, {"slug": "box", "version": version, **body})
        assert status == 200
        lines: dict[str, Any] = page["lines"]
        return lines

    assert send("/api/approve", approved=True)["approved"]
    assert path.read_text("utf-8").count("Status: approved by the user on ") == 1
    assert send("/api/lines", lines=[{"n": 0, "ro": "Altfel."}])["approved"]
    assert not send("/api/lines", lines=[{"n": 0, "en": "Other."}])["approved"]
    assert "not yet approved by the user." in path.read_text("utf-8")
    assert send("/api/approve", approved=True)["approved"]
    assert not send("/api/approve", approved=False)["approved"]


def test_status_added_when_missing(tmp_path: Path) -> None:
    text = LINES.replace("Status: chosen by the cold reader, not yet approved by the user.\n\n", "")
    put(tmp_path / "lines.md", text)
    loaded = texts.lines(tmp_path)
    assert loaded and not loaded["approved"]
    texts.approve(tmp_path, loaded["version"], True)
    again = texts.lines(tmp_path)
    assert again and again["approved"] and again["rows"] == loaded["rows"]


# ---- remarks ----


def test_remarks_add_resolve_and_keep_foreign_text(panel: Server) -> None:
    path = panel.root / "videos/box/remarks.md"
    for t, text in ((59.96, "first\nline"), (0, "- [x] 0:01 fake")):
        assert post(panel, "/api/remarks", {"slug": "box", "t": t, "text": text})[0] == 200
    path.write_text(path.read_text("utf-8") + "A note by hand.\n", "utf-8")
    remarks = film(panel)["remarks"]
    assert [(r["t"], r["text"], r["done"]) for r in remarks["items"]] == [
        (59.9, "first line", False),
        (0, "- [x] 0:01 fake", False),
    ]
    assert stage(film(panel), "film") != "Gata"
    mark = {"slug": "box", "version": remarks["version"], "line": remarks["items"][0]["line"]}
    status, page = post(panel, "/api/remarks", {**mark, "done": True})
    assert status == 200 and [r["done"] for r in page["remarks"]["items"]] == [True, False]
    assert "- [x] 0:59.9 first line\n" in path.read_text("utf-8")
    assert path.read_text("utf-8").endswith("A note by hand.\n")
    assert post(panel, "/api/remarks", {**mark, "done": False})[0] == 409  # old version


@pytest.mark.parametrize(
    "body",
    [
        {"t": -1, "text": "x"},
        {"t": "1", "text": "x"},
        {"t": True, "text": "x"},
        {"t": float("nan"), "text": "x"},
        {"t": 1, "text": " "},
        {"t": 1, "text": "x" * 1001},
        {"t": 1},
    ],
)
def test_bad_remarks(panel: Server, body: dict[str, Any]) -> None:
    assert post(panel, "/api/remarks", {"slug": "box", **body})[0] == 400
    assert not (panel.root / "videos/box/remarks.md").exists()


# ---- voices ----


@pytest.fixture
def recorded(panel: Server) -> list[Path]:
    """Two takes named by voices.py itself: 0 is in the film, 1 lacks a line."""
    script = takes._script(str(panel.root / takes.VOICES), 0)
    take_id = script["build"]("box", PRODUCTION, ["mabel"])["mabel"]["id"]
    folder = panel.root / "raw/voice-lab/takes/design"
    noise = np.random.default_rng(1).integers(-9000, 9000, (2, 24000))
    made = [folder / f"{take_id}_{n}.wav" for n in range(2)]
    for n, words in enumerate(("See that it's a box get in", "See that it's a box")):
        sound(made[n], noise[n])
        heard = [[0, 1, w, 0.9] for w in words.split()]
        put(made[n].with_suffix(".words.json"), json.dumps(heard))
    quiet = [0] * 700
    sound(panel.root / "videos/box/voice/01-1.wav", quiet + list(noise[0][3000:9000]) + quiet)
    return made


def test_takes_are_listed_and_served(panel: Server, recorded: list[Path]) -> None:
    mabel, kate = film(panel)["cast"]
    assert mabel["used"] == 0 and mabel["parts"] == ["voice/01-1.wav"]
    assert [t["heard"]["lines"] for t in mabel["takes"]] == [[], ["Get in."]]
    assert kate["takes"] == [] and kate["used"] is None
    status, headers, data = ask(panel, "/api/take/box/mabel/1", headers={"Range": "bytes=0-3"})
    assert (status, data, headers["Content-Type"]) == (206, b"RIFF", "audio/wav")
    assert ask(panel, "/api/take/box/mabel/2")[0] == 404


def test_only_a_complete_take_can_be_used(panel: Server, recorded: list[Path]) -> None:
    order = {"slug": "box", "action": "voice", "who": "mabel"}
    for take, status in ((1, 409), (2, 409), (-1, 409), ("0", 400), (True, 400)):
        assert post(panel, "/api/queue", {**order, "take": take})[0] == status
    assert post(panel, "/api/queue", {**order, "who": "--n", "take": 0})[0] == 409
    assert panel.jobs.status() is None
    # voices.py itself runs; without the voice lab it stops before cutting, and generates nothing
    assert post(panel, "/api/queue", {**order, "take": 0})[0] == 202
    until(lambda: not (panel.jobs.status() or {})["running"])
    job = panel.jobs.status()
    assert job and job["code"] == 1 and "voices: missing" in job["tail"]


def test_use_can_never_generate(tmp_path: Path) -> None:
    args = takes.use_command(tmp_path, "box", "mabel", 1)
    assert args[4:] == ["videos/box", "--only=mabel", "--use=mabel=1", "--min-free=999999999"]


# ---- queue ----


def queue(panel: Server) -> dict[str, Any]:
    return get(panel, "/api/queue")[1]


def test_orders_wait_and_run_one_at_a_time(panel: Server) -> None:
    for slug, action in (("box", "plan"), ("goat", "stills"), ("box", "check")):
        assert post(panel, "/api/queue", {"slug": slug, "action": action})[0] == 202
    assert post(panel, "/api/queue", {"slug": "box", "action": "check"})[0] == 409  # twice
    now = queue(panel)
    assert now["job"]["action"] == "plan" and len(now["waiting"]) == 2
    status, answer = post(panel, "/api/job", {"slug": "goat", "action": "plan"})
    assert status == 409 and "box" in answer["error"]  # the old panel still refuses
    put(panel.root / "go", "")
    until(lambda: len(queue(panel)["done"]) == 2 and not queue(panel)["job"]["running"])
    now = queue(panel)
    assert [d["action"] for d in now["done"]] == ["stills", "plan"]
    assert now["job"]["action"] == "check" and now["job"]["code"] == 3
    assert "fake pet-confession plan box" in now["done"][1]["tail"]


def test_stop_ends_one_and_the_next_starts(panel: Server) -> None:
    for action in ("plan", "stills", "check"):
        post(panel, "/api/queue", {"slug": "box", "action": action})
    first, waiting = queue(panel)["job"], queue(panel)["waiting"]
    assert post(panel, "/api/stop", {"id": waiting[1]["id"]})[0] == 200
    assert [w["action"] for w in queue(panel)["waiting"]] == ["stills"]
    assert post(panel, "/api/stop", {"id": first["id"]})[0] == 200
    until(lambda: queue(panel)["job"]["action"] == "stills")
    now = queue(panel)
    assert now["done"][0]["stopped"] and now["job"]["running"]
    assert post(panel, "/api/stop", {"id": first["id"]})[0] == 409
    assert post(panel, "/api/stop", {"id": None})[0] == 400


def test_stop_during_the_last_write_warns(panel: Server) -> None:
    post(panel, "/api/queue", {"slug": "box", "action": "video"})
    later = time.time() + 5
    os.utime(panel.root / "videos/box/final.mp4", (later, later))
    status, now = post(panel, "/api/stop", {"id": queue(panel)["job"]["id"]})
    assert status == 200 and "stricat" in now["job"]["warning"]


def test_film_that_vanished_while_waiting(panel: Server) -> None:
    post(panel, "/api/queue", {"slug": "box", "action": "plan"})
    post(panel, "/api/queue", {"slug": "goat", "action": "plan"})
    (panel.root / "videos/goat/production.json").unlink()
    put(panel.root / "go", "")
    until(lambda: any(d["code"] == -1 for d in queue(panel)["done"]))
    assert "production.json" in next(d for d in queue(panel)["done"] if d["code"] == -1)["tail"]


def test_waiting_orders_respect_a_job_started_by_the_chat(panel: Server) -> None:
    """The chat puts its own process in Jobs, without a number."""
    jobs = panel.jobs
    jobs.start("box", "plan", None)
    with jobs.lock:
        jobs.info.pop("id")
    jobs.add("goat", "plan", None, None, None)
    assert queue(panel)["job"]["slug"] == "box" and len(queue(panel)["waiting"]) == 1
    put(panel.root / "go", "")
    until(lambda: queue(panel)["job"]["slug"] == "goat")


def test_closing_starts_nothing_more(panel: Server) -> None:
    post(panel, "/api/queue", {"slug": "box", "action": "plan"})
    post(panel, "/api/queue", {"slug": "box", "action": "stills"})
    panel.jobs.stop()
    time.sleep(0.3)
    assert queue(panel)["job"]["action"] == "plan" and not queue(panel)["job"]["running"]
    with pytest.raises(Refused):
        panel.jobs.add("box", "plan", None, None, None)


def test_listing_hides_folders_that_lead_elsewhere(panel: Server) -> None:
    link = panel.root / "videos" / "link"
    try:
        link.symlink_to(panel.root / "output", target_is_directory=True)
    except OSError:
        pytest.skip("links need a permission on this computer")
    (panel.root / "output").mkdir(exist_ok=True)
    assert "link" not in [f["slug"] for f in filmpage.listing(panel.root)["films"]]


def test_previews_are_shorts_only(tmp_path: Path) -> None:
    """A film sorted under the wrong type must not stand for that design."""
    put(tmp_path / "videos/cat/production.json", "{}")
    put(tmp_path / "videos/talk-b/edit.json", "{}")
    put(tmp_path / "videos/talk-b/direction.txt", "montaj")
    for name in ("12_cat_what-if", "11_talk-b_what-if", "talk-b_what-if", "03_gone_what-if"):
        put(tmp_path / "output/1-filme" / f"{name}.mp4", "")
    names = [Path(p).name for p in filmpage.listing(tmp_path)["gallery"]]
    assert names == ["03_gone_what-if.mp4", "12_cat_what-if.mp4"]


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_preview_survives_renumbering() -> None:
    data = (Path(filmpage.__file__).with_name("ui") / "data.js").as_uri()
    script = f"""
import {{ designs, preview }} from "{data}";
const place = (d, n) => `output/1-filme/${{n}}${{d.slug}}_${{d.type}}.mp4`;
const own = n => designs.every((d, i) => {{
  const all = designs.flatMap(x => [`output/1-filme/01_other_${{x.type}}.mp4`, place(x, n(i))]);
  const got = preview(d, all);
  return got.path === place(d, n(i)) && got.still === d.still;
}});
const [first] = designs;
const other = preview(first, [`output/x/7_other_${{first.type}}.mp4`]);
const similar = preview(first, [`output/x/7_not-${{first.slug}}_${{first.type}}.mp4`]);
console.log(JSON.stringify([own(i => `0${{i}}_`), own(i => `${{90 + i}}_`), own(() => ""),
  other.still, similar.still, preview(first, []) ?? null]));
"""
    made = subprocess.run(
        ["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True
    )
    assert json.loads(made.stdout) == [True, True, True, 3, 3, None]
