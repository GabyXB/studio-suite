"""The parts of /video-edit that decide what is kept and when a word appears. No video, no model."""

import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest

SCRIPT = Path(__file__).parents[1] / ".claude/skills/video-edit/scripts/edit.py"


@pytest.fixture
def edit(monkeypatch: pytest.MonkeyPatch) -> Any:
    spec = importlib.util.spec_from_file_location("video_edit", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "snap", lambda words, source: (words, None))
    return module


def film(edit: Any, folder: Path, text: str, step: float = 0.3) -> Any:
    words = [[1 + i * step, 1 + i * step + 0.2, w, 1.0] for i, w in enumerate(text.split())]
    (folder / "words.json").write_text(json.dumps(words), encoding="utf-8")
    return edit.Film(folder)


def test_cuts_drop_fillers_and_the_first_of_two_starts(edit: Any, tmp_path: Path) -> None:
    f = film(edit, tmp_path, "we need to um we need to do more")
    edit.write(f.file, {"language": "en"})
    edit.cuts(f, ["clip.mp4"])
    assert f.edit["language"] == "en"
    segments = f.edit["segments"]
    assert len(segments) == 1
    assert segments[0][0] == pytest.approx(1 + 4 * 0.3 - 0.06)  # starts at the second "we"


def test_clock_moves_a_cut_moment_to_the_next_kept_one(edit: Any) -> None:
    clock = edit.Clock({"segments": [[1, 2], [5, 6]], "end": 1})
    assert [clock.at(t) for t in (1, 1.5, 3, 5, 9)] == [0, 15, 30, 30, 60]
    assert clock.total == 90


def test_plan_times_words_and_refuses_words_nobody_said(edit: Any, tmp_path: Path) -> None:
    f = film(edit, tmp_path, "you can start today")
    item = {"kind": "line", "say": "start today"}
    data = {"source": "x", "segments": [[1, 2.2]], "scenes": [{"from": 1, "items": [item]}]}
    edit.write(f.file, data)
    plan = edit.plan(f)
    assert [w[1] for w in plan["scenes"][0]["items"][0]["words"]] == ["start", "today"]
    assert plan["unshown"] == ["you", "can"]
    item["say"] = "start tomorrow"
    edit.write(f.file, data)
    with pytest.raises(SystemExit, match="tomorrow"):
        edit.plan(f)


def test_draft_gives_a_plan_that_shows_every_word(edit: Any, tmp_path: Path) -> None:
    f = film(edit, tmp_path, "we are looking for new people who are enthusiastic and want to learn")
    edit.cuts(f, ["clip.mp4"])
    edit.draft(f, [])
    assert edit.plan(f)["unshown"] == []


# ------------------------------------------------ the other styles ("style" in edit.json)
def styled(edit: Any, folder: Path, style: str, **more: Any) -> Any:
    f = film(edit, folder, "you can start today and we will show you how")
    edit.write(
        f.file, {"source": "x", "segments": [[1, 4.1]], "style": style, "scenes": [], **more}
    )
    return f


def test_a_film_without_a_style_stays_the_poster(edit: Any, tmp_path: Path) -> None:
    f = film(edit, tmp_path, "you can start today")
    data = {"source": "x", "segments": [[1, 2.2]], "scenes": [{"from": 1, "items": []}]}
    edit.write(f.file, data)
    assert "layout" not in edit.plan(f)
    assert edit.looks.chosen({"style": "afis"}) == edit.looks.chosen({"style": "v36"}) == ""


@pytest.mark.parametrize(
    "style", ["M2", "M3", "M5", "v01", "v09", "v13", "v14", "v15", "v16", "v17"]
)
def test_every_style_has_a_layout_and_a_first_draft(edit: Any, tmp_path: Path, style: str) -> None:
    f = styled(edit, tmp_path, style)
    edit.draft(f, [])
    data = edit.plan(f)
    assert data["style"] == style and data["layout"] == edit.looks.STYLES[style][0]
    page = (SCRIPT.parents[1] / "assets/styles.html").read_text(encoding="utf-8")
    assert f"  {data['layout']}(s, f) {{" in page


def test_unknown_style_and_grade_are_refused(edit: Any) -> None:
    with pytest.raises(SystemExit, match="M9"):
        edit.looks.chosen({"style": "M9"})
    with pytest.raises(SystemExit, match="grade"):
        edit.looks.extra({"style": "M2", "grade": "neon"})


def test_the_styled_page_is_used_only_for_a_style(
    edit: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pages: list[str] = []

    def fake(cmd: list[str], **_: Any) -> Any:
        pages.append(Path(cmd[2]).name)
        return type("R", (), {"returncode": 0, "stdout": "", "stderr": ""})()

    monkeypatch.setattr(edit.subprocess, "run", fake)
    edit.shoot(styled(edit, tmp_path, "M2"))
    edit.shoot(styled(edit, tmp_path, "afis"))
    assert pages == ["styles.html", "poster.html"]


def test_footage_frames_follow_the_cuts(edit: Any) -> None:
    segments = [[1, 2], [5, 6]]
    assert edit.looks.source_second(segments, 60, 29) == pytest.approx(1 + 29 / 30)
    assert edit.looks.source_second(segments, 60, 30) == 5
    assert edit.looks.source_second(segments, 60, 75) == pytest.approx(6.5)  # the footage runs on
    assert edit.looks.runs([5, 3, 4, 9, 4]) == [(3, 3), (9, 1)]


def test_a_clip_never_leaves_its_shot(edit: Any) -> None:
    clip = edit.looks.clip_frame
    assert [clip(n, 90, 10, 12) for n in (0, 30, 89)] == [0, 20, 59]  # slowed to fit
    assert clip(89, 90, 10, 11) == 29  # half speed at most, then the last frame
    assert clip(89, 90, 10, None) == 89


def test_each_style_holds_its_own_promise(edit: Any) -> None:
    rules = edit.looks.rules

    def data(layout: str, *scenes: Any, **more: Any) -> Any:
        return {"layout": layout, "total": scenes[-1]["to"], "scenes": list(scenes), **more}

    def scene(a: float, b: float, **more: Any) -> Any:
        return {"f": round(a * 30), "to": round(b * 30), "items": [], **more}

    assert rules(data("quiet", scene(0, 4), scene(4, 9))) == []
    assert "calm" in rules(data("quiet", scene(0, 1)))[0]
    good = data("side", scene(0, 5, media="a.jpg"), scene(5, 10, media="b.jpg"))
    assert rules(good) == []
    slow = rules(
        data("side", scene(0, 9, media="a.jpg"), scene(9, 14, media="a.jpg"), scene(14, 19))
    )
    assert (
        any("9.0 s" in p for p in slow)
        and any("same picture" in p for p in slow)
        and any("no picture" in p for p in slow)
    )
    assert rules(data("tour", scene(0, 4, label="door", point=[0.5, 0.5]))) == []
    assert any("no point" in p for p in rules(data("tour", scene(0, 4, label="door"))))
    assert any("no scene" in p for p in rules(data("tour", scene(0, 4))))
    assert rules(data("demo", scene(0, 4, row=1), variant="list", list=["a", "b"])) == []
    assert any(
        "not in the list" in p
        for p in rules(data("demo", scene(0, 4, row=2), variant="list", list=["a", "b"]))
    )


def test_footage_with_nothing_said_can_still_be_planned(edit: Any, tmp_path: Path) -> None:
    f = styled(
        edit,
        tmp_path,
        "M5",
        scenes=[{"from": 1, "label": "door", "point": [0.5, 0.5], "items": []}],
    )
    (tmp_path / "words.json").write_text("[]", encoding="utf-8")
    assert edit.plan(f)["unshown"] == []
