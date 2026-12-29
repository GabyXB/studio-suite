import numpy as np
import pytest

from studio.build import shot_spec, template
from studio.story import Story
from studio.timeline import FPS, GAP, LEAD, time_shot
from studio.voice import SR, Spoken, trim


def story(**shot: object) -> Story:
    base = {"id": "a", "set": "street", "cast": [{"who": "x"}], "on": "x"}
    who = {"voice": "v", "look": {"shirt": "#ffffff"}}
    return Story.model_validate({"title": "t", "characters": {"x": who}, "shots": [base | shot]})


def spoken(seconds: float) -> Spoken:
    return Spoken(np.ones(int(seconds * SR), np.float32), [{"w": "hi", "s": 0.0, "e": seconds}])


def test_lines_follow_each_other_and_the_shot_outlasts_them() -> None:
    s = story(lines=[{"who": "x", "text": "a"}, {"who": "x", "text": "b"}], hold=0.5)
    timed = time_shot(s.shots[0], [spoken(1.0), spoken(2.0)])
    assert timed.starts == pytest.approx([LEAD, LEAD + 1.0 + GAP])
    assert timed.words[1]["s"] == pytest.approx(timed.starts[1])
    end = timed.starts[1] + 2.0 + 0.5
    assert end <= timed.seconds < end + 1 / FPS + 1e-6


def test_the_engine_gets_looks_and_words() -> None:
    s = story(lines=[{"who": "x", "text": "a"}])
    spec = shot_spec(s, time_shot(s.shots[0], [spoken(1.0)]))
    assert spec["cast"][0]["look"] == {"shirt": "#ffffff"}
    assert spec["words"][0]["who"] == "x"


@pytest.mark.parametrize("shot", [{"on": "y"}, {"cast": [{"who": "x"}, {"who": "y"}]}])
def test_unknown_people_are_refused(shot: dict[str, object]) -> None:
    with pytest.raises(ValueError, match="y"):
        story(**shot)


def test_trim_removes_silence_and_refuses_an_empty_take() -> None:
    quiet = np.zeros(SR, np.float32)
    take = np.concatenate([quiet, np.ones(SR, np.float32), quiet])
    assert len(trim(take)) == pytest.approx(SR * 1.07, abs=5)
    with pytest.raises(ValueError, match="silent"):
        trim(quiet)


def test_the_renderer_is_told_not_to_wait_for_a_timeline() -> None:
    # without this HyperFrames waits 45 s for every shot
    assert "data-no-timeline" in template()
