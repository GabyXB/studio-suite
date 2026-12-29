"""Sound rules for new films (video-common/scripts/rules.py), on synthetic sound only."""

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).parents[1] / ".claude/skills/video-common/scripts"
spec = importlib.util.spec_from_file_location("sound_rules", SCRIPTS / "rules.py")
assert spec and spec.loader
rules = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rules)

SR = 48000
STYLES = {s: {"bpm": (90, 100), "lead": "pluck"} for s in rules.COMIC}


def tone(amp: float, secs: float = 1.0) -> np.ndarray:
    return amp * np.sin(2 * np.pi * 440 * np.arange(int(secs * SR)) / SR)


def test_effects_and_music_sit_under_the_voice() -> None:
    voice = rules.level(tone(0.5), SR)
    for db in (rules.FX_DB, rules.MUSIC_DB):
        assert rules.under(rules.at(tone(0.9, 0.3), voice, db, SR), voice, SR) == db
    assert rules.under(np.zeros(SR), voice, SR) == -99.0


def test_few_effects_strongest_first_and_spread_out() -> None:
    events = [(0.0, 0.2), (0.3, 0.9), (4.0, 0.5), (9.0, 0.4), (14.0, 0.3)]
    assert rules.cap(18.4) == 4 and rules.cap(30) == 6
    assert rules.keep(events, 10) == {1, 2}
    assert 0 not in rules.keep(events, 30)


def test_rate_ignores_pauses() -> None:
    words = [{"w": "banana", "s": 0.0, "e": 0.5}, {"w": "banana", "s": 2.0, "e": 2.5}]
    assert rules.rate(words) == 6.0
    assert rules.rate(words) > rules.RATE


def test_pauses_and_whole_sentences() -> None:
    assert rules.pause_after("Why?") == rules.ASKED
    assert rules.pause_after("Nope.") == rules.SAID
    assert rules.pause_after("but it might eat") == 0
    lines = [
        {"who": "a", "text": "It never"},
        {"who": "a", "text": "eats the can."},
        {"who": "a", "text": "Nope."},
        {"who": "b", "text": "So"},
        {"who": "a", "text": "yes."},
    ]
    assert [len(g) for g in rules.sentences(lines)] == [2, 1, 1, 1]


def test_music_is_not_one_of_the_last_three_styles(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    for i, style in enumerate(("swing", "march", "spy")):
        (videos / f"f{i}").mkdir(parents=True)
        (videos / f"f{i}" / "production.json").write_text(json.dumps({"tune": {"style": style}}))
    film = videos / "new-film"
    (film / "build").mkdir(parents=True)
    got = rules.tune(film, {"style": "swing", "bpm": 100}, STYLES)
    assert got["style"] not in ("swing", "march", "spy")
    assert rules.tune(film, {"style": "swing", "bpm": 100}, STYLES) == got
    assert rules.tune(film / "build" / "hook-a", {"style": "bossa"}, STYLES)["style"] == "bossa"


def test_films_already_made_keep_their_mix() -> None:
    assert rules.OLD
    name = sorted(rules.OLD)[0]
    assert rules.old(SCRIPTS.parents[3] / "videos" / name / "build" / "hook-a")
    assert not rules.old(SCRIPTS.parents[3] / "videos" / "not-made-yet")


def test_new_ads_get_their_own_bed_and_old_ones_keep_it(tmp_path: Path) -> None:
    ad_dir = SCRIPTS.parents[1] / "video-ad/scripts"
    spec = importlib.util.spec_from_file_location("sound_ad", ad_dir / "ad.py")
    assert spec and spec.loader
    ad = importlib.util.module_from_spec(spec)
    keep = dict(sys.modules)
    try:
        spec.loader.exec_module(ad)
        videos = SCRIPTS.parents[3] / "videos"
        assert ad.variant(videos / "snipers-ad-2") == ad.ORIGINAL
        made = [ad.variant(tmp_path / "videos" / f"ad{i}" / "build" / "hook-a") for i in range(4)]
        assert len(set(made)) == 4 and ad.ORIGINAL not in made
        assert ad.variant(tmp_path / "videos" / "ad0" / "build" / "hook-b") == made[0]
        ad.SHOTS[:] = [{"id": "01", "start": 0.0, "bed": "drop"}]
        ad.VARIANT = ad.ORIGINAL
        first = ad.music(6.0)
        ad.VARIANT = made[0]
        assert not np.array_equal(first, ad.music(6.0))
    finally:
        for name in set(sys.modules) - set(keep):
            del sys.modules[name]
