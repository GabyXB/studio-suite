"""Styles S1-S5: the examples plan inside their limits, bad data is refused, no voice is made."""

import copy
import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

from studio import voice

SKILLS = Path(__file__).resolve().parents[1] / ".claude" / "skills"
STYLES = {
    "S1": ("video-map-fill", "map-fill", "romania-uk"),
    "S2": ("video-step-build", "step-build", "river"),
    "S3": ("video-quote-answer", "quote-answer", "rest-my-eyes"),
    "S4": ("video-evidence", "evidence", "tambora"),
    "S5": ("video-chat-story", "chat-story", "tupperware"),
}


def load(code: str) -> ModuleType:
    skill, script, _ = STYLES[code]
    spec = importlib.util.spec_from_file_location(
        f"style_{code}", SKILLS / skill / "scripts" / f"{script}.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def example(code: str) -> dict:
    skill, _, name = STYLES[code]
    path = SKILLS / skill / "examples" / name / "production.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def no_voice(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*a: object, **k: object) -> None:
        raise AssertionError("a voice was about to be generated")

    monkeypatch.setattr(voice, "speak", refuse)


@pytest.mark.parametrize("code", STYLES)
def test_example_plans_inside_limits(code: str, tmp_path: Path) -> None:
    style = load(code).STYLE
    (tmp_path / "production.json").write_text(json.dumps(example(code)), encoding="utf-8")
    plan = style.plan(tmp_path)
    low, high = style.limits["length"]
    assert low <= plan.seconds <= high
    assert max(s["dur"] for s in plan.shots) <= style.limits["longest"]
    pace = plan.spoken / plan.seconds
    assert style.limits["pace"][0] <= pace <= style.limits["pace"][1]
    with style.configured() as builder:
        for shot in plan.shots:
            assert all(e["name"] in builder.sound.SFX for e in shot.get("sfx", []))
        assert plan.film["tune"]["style"] in builder.tunes.STYLES
    assert (plan.work / "base.js").is_file()
    assert (plan.work / "fonts" / "Manrope.ttf").is_file()


def test_engine_is_left_as_it_was(tmp_path: Path) -> None:
    style = load("S1").STYLE
    with style.configured() as builder:
        assert builder.PAGE == "map.html"
    assert builder.PAGE != "map.html"


def broken(code: str, change) -> list[str]:  # noqa: ANN001
    film = copy.deepcopy(example(code))
    change(film)
    return load(code).STYLE.problems(film)


@pytest.mark.parametrize(
    ("code", "change", "word"),
    [
        ("S1", lambda f: f["map"]["a"].update(area_km2=90000), "stated area"),
        ("S1", lambda f: f["shots"].pop(), "phases"),
        ("S2", lambda f: f["shots"][0].update(add=["nothing"]), "unknown part"),
        ("S3", lambda f: f["shots"][0].update(dur=4.1), "beats"),
        ("S4", lambda f: f["shots"][3].pop("source"), "source"),
        ("S5", lambda f: f["shots"][2].update(dur=1.0), "too fast"),
        ("S5", lambda f: f["shots"][-1].update(dur=3.0), "joke"),
    ],
)
def test_bad_data_is_refused(code: str, change, word: str) -> None:  # noqa: ANN001
    assert any(word in problem for problem in broken(code, change))


@pytest.mark.parametrize("code", STYLES)
def test_example_has_no_problems(code: str) -> None:
    assert load(code).STYLE.problems(example(code)) == []


def test_percentage_comes_from_the_areas() -> None:
    assert load("S1").percent(example("S1")) == pytest.approx(97.55, abs=0.01)


def bare_chat(film: dict) -> None:
    for shot in film["shots"]:
        shot.pop("react", None)


def test_a_chat_of_bubbles_alone_is_refused_before_the_render() -> None:
    assert any("static" in problem for problem in broken("S5", bare_chat))


def test_a_voice_instead_of_reaction_pictures_is_enough(tmp_path: Path) -> None:
    film = copy.deepcopy(example("S5"))
    bare_chat(film)
    film["cast"] = {"mum": {"voice": "bf_emma"}}
    line = {"who": "mum", "text": "Call me when you get a minute.", "wav": "voice/01.wav"}
    film["shots"][0]["lines"] = [line]
    assert load("S5").STYLE.problems(film) == []
    line.pop("wav")  # words that only set the timing are not heard
    assert any("static" in problem for problem in load("S5").STYLE.problems(film))


def test_an_optional_line_without_a_recording_still_plans(tmp_path: Path) -> None:
    film = copy.deepcopy(example("S5"))
    film["cast"] = {"mum": {"voice": "bf_emma"}}
    film["shots"][0]["lines"] = [{"who": "mum", "text": "Call me."}]
    (tmp_path / "production.json").write_text(json.dumps(film), encoding="utf-8")
    assert load("S5").STYLE.plan(tmp_path).seconds <= 30


def test_an_unknown_reaction_is_refused() -> None:
    wrong = broken("S5", lambda f: f["shots"][0].update(react="nope"))
    assert any("react" in problem for problem in wrong)


def test_quote_cards_without_art_are_refused() -> None:
    wrong = broken("S3", lambda f: [s.update(art="none") for s in f["shots"]])
    assert any("static" in problem for problem in wrong)


def test_the_map_is_cut_shorter() -> None:
    limits = load("S1").STYLE.limits
    assert limits["longest"] <= 3.6 and limits["shot"][1] <= 3.0
