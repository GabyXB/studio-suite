"""The advert styles of /video-ad: what each template stages and refuses. No browser, no voice."""

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import pytest

SCRIPTS = Path(__file__).parents[1] / ".claude/skills/video-ad/scripts"


@pytest.fixture(scope="module")
def style() -> Any:
    sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location("video_ad_style", SCRIPTS / "style.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ad_spec(style: Any, kind: str, **more: Any) -> dict[str, Any]:
    beats = {name: {"say": "A calm line here.", "text": "WORDS"} for name in style.BEATS[kind]}
    base = {"style": kind, "title": "T", "product": "Acme", "action": "Try", "beats": beats}
    return {**base, "example": "example", "mistake": "SEND ALL", **more}


def timed(film: dict[str, Any], seconds: float = 3.0) -> list[dict[str, Any]]:
    return [{"id": s["id"], "start": i * seconds} for i, s in enumerate(film["shots"])]


@pytest.mark.parametrize("kind", ["R4", "R5", "R6", "v37"])
def test_every_style_makes_one_shot_per_beat_and_marks_the_example(style: Any, kind: str) -> None:
    film = style.expand(ad_spec(style, kind))
    assert len(film["shots"]) == len(style.BEATS[kind])
    assert film["voice"] == "none"
    for shot in film["shots"]:
        assert any(e.get("text") == "example" and e.get("note") for e in shot["els"])


@pytest.mark.parametrize(
    ("kind", "change", "said"),
    [
        ("R9", {}, "unknown style"),
        ("R4", {"beats": {}}, "has no beats"),
        ("R4", {"beats": {"problem": {"say": "x", "text": "x"}}}, "worse"),
        ("R5", {"example": ""}, "invented"),
        ("R5", {"pictures": {"before": "a.jpg"}}, "both pictures"),
        ("v37", {"example": ""}, "invented story"),
        ("v37", {"mistake": ""}, "mistake"),
    ],
)
def test_refuses(style: Any, kind: str, change: dict[str, Any], said: str) -> None:
    spec = ad_spec(style, kind if kind in style.BEATS else "R4")
    with pytest.raises(ValueError, match=said):
        style.expand({**spec, "style": kind, **change})


def test_tradesman_pictures_need_no_example_label(style: Any) -> None:
    pictures = {"before": "b.jpg", "after": "a.jpg"}
    film = style.expand(ad_spec(style, "R5", pictures=pictures, example=""))
    wipe = film["shots"][0]["els"][0]
    assert (wipe["before"], wipe["after"]) == ("b.jpg", "a.jpg")


def test_problem_first_keeps_the_product_out_of_the_first_half(style: Any) -> None:
    spec = ad_spec(style, "R4")
    spec["beats"]["turn"]["say"] = "Acme finds it."
    film = style.expand(spec)
    rows = {n: ok for n, ok, _ in style.rules(film, timed(film), 18, "")}
    assert rows["product stays out of the first half"]
    film["shots"][0]["lines"][0]["text"] = "Acme again."
    rows = {n: ok for n, ok, _ in style.rules(film, timed(film), 18, "")}
    assert not rows["product stays out of the first half"]


def test_numbers_need_a_claim(style: Any) -> None:
    spec = ad_spec(style, "v37", rule={"reading": "0:08"})
    film = style.expand(spec)
    name = "every number has a row in claims.md"
    assert not {n: ok for n, ok, _ in style.rules(film, timed(film), 20, "nothing")}[name]
    assert {n: ok for n, ok, _ in style.rules(film, timed(film), 20, "| 0:08 |")}[name]


def test_plan_and_stills_never_make_a_voice(style: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    def speak(*_: Any) -> None:
        raise AssertionError("a voice was made")

    monkeypatch.setattr(style, "spoken", speak)
    samples, words = style.say({"text": "You just *did* | it", "who": "guide"}, {}, Path("."))
    assert not samples.any()
    assert [w["w"] for w in words] == ["You", "just", "did", "it"]
    assert words[-1]["e"] == pytest.approx(len(samples) / style.sound.SR, abs=0.01)


def test_a_hand_made_production_is_not_replaced(style: Any, tmp_path: Path) -> None:
    (tmp_path / "ad-style.json").write_text(json.dumps(ad_spec(style, "R6")), encoding="utf-8")
    (tmp_path / "production.json").write_text('{"shots": []}', encoding="utf-8")
    with pytest.raises(SystemExit):
        style.write(tmp_path)
    assert (tmp_path / "production.json").read_text(encoding="utf-8") == '{"shots": []}'
    (tmp_path / "production.json").unlink()
    style.write(tmp_path)
    assert style.write(tmp_path)["style"] == "R6"


# From snipers-ad-2, the better advert (2026-12-29): sound under the voice, the voice sets the pace.
@pytest.mark.parametrize("kind", ["R4", "R5", "R6", "v37"])
def test_a_quiet_bed_plays_under_every_style_without_a_choir(style: Any, kind: str) -> None:
    film = style.expand(ad_spec(style, kind))
    assert (film["music_level"], film["duck"]) == (0.085, 0.65)
    beds = [s["bed"] for s in film["shots"]]
    assert "off" not in beds and not {"crowd", "end"} & set(beds)
    assert beds[-1] == "drop"


def test_the_concert_sound_is_asked_for_and_opens_on_the_full_picture(style: Any) -> None:
    film = style.expand(ad_spec(style, "R4", sound="concert"))
    first, last = film["shots"][0], film["shots"][-1]
    assert (first["bed"], last["bed"]) == ("crowd", "end")
    for shot in (first, last):
        assert any(e["kind"] == "clip" and (e["w"], e["h"]) == (1080, 1920) for e in shot["els"])


def test_the_voice_sets_the_pace_and_a_silent_film_keeps_its_lengths(style: Any) -> None:
    silent = style.expand(ad_spec(style, "R4"))
    assert all("dur" in s for s in silent["shots"])
    spoken = style.expand(ad_spec(style, "R4", voice="kokoro"))
    assert not any("dur" in s for s in spoken["shots"])
    assert spoken["shots"][-1]["hold"] == 1.2
    assert max(s["lead"] + s["hold"] for s in spoken["shots"][:-1]) <= 0.35


def test_elevenlabs_voices_are_one_take_and_survive_a_rebuild(style: Any, tmp_path: Path) -> None:
    source = tmp_path / "ad-style.json"
    spec = ad_spec(style, "R4", voice="kokoro")
    source.write_text(json.dumps(spec), encoding="utf-8")
    film = style.write(tmp_path)
    assert film["eleven_mode"] == "scene"
    film.update(eleven_takes=2, eleven_use={"guide": 2})
    for shot in film["shots"]:
        shot["lines"][0]["wav"] = f"voice/eleven-{shot['id']}.wav"
    (tmp_path / "production.json").write_text(json.dumps(film), encoding="utf-8")
    spec["beats"]["worse"]["say"] = "Another line."
    source.write_text(json.dumps(spec), encoding="utf-8")
    again = style.write(tmp_path)
    assert (again["eleven_takes"], again["eleven_use"]) == (2, {"guide": 2})
    lines = [s["lines"][0] for s in again["shots"]]
    assert lines[0]["wav"] == "voice/eleven-01.wav" and "wav" not in lines[1]
    assert again["shots"][0]["lead"] == 0
