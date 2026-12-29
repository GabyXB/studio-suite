import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / ".claude/skills/video-common/scripts/variety.py"
spec = importlib.util.spec_from_file_location("variety", SCRIPT)
variety = importlib.util.module_from_spec(spec)
spec.loader.exec_module(variety)


@pytest.fixture(autouse=True)
def temp_memory(tmp_path, monkeypatch):
    ideas = tmp_path / "used-ideas.md"
    ideas.write_text(
        "# Ideas\n\n| Film | Habit / situation | Ending |\n|---|---|---|\n"
        "| Old | teaching a child to ride a bike | rides away |\n\n"
        "Rejected by the user (x): dog who misses the postman. Reason: no.\n"
        "References, never to be copied: cat and mirror.\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(variety, "IDEAS", ideas)
    monkeypatch.setattr(variety, "HISTORY", tmp_path / "history.json")
    return tmp_path


def ids(cards):
    return [card[kind]["id"] for card in cards for kind in variety.KINDS]


def test_seed_repeats_and_nothing_repeats_in_a_deal():
    first = variety.deal("pet-confession", 5, 7)
    assert ids(first) == ids(variety.deal("video-pet-confession", 5, 7))
    assert ids(first) != ids(variety.deal("pet-confession", 5, 8))
    assert len(set(ids(first))) == 5 * len(variety.KINDS)


def test_tags_are_valid():
    decks = variety.load_decks()
    folders = {p.name.removeprefix("video-") for p in (ROOT / ".claude/skills").glob("video-*")}
    folders.discard("common")
    folders.discard("shotcraft")
    folders.discard("ad")  # adverts start from a brief, not from dealt cards
    folders.discard("edit")  # edits start from a filmed clip, not from dealt cards
    # styles S1-S5 start from their own data file, not from dealt cards
    folders -= {"map-fill", "step-build", "quote-answer", "evidence", "chat-story", "styles-common"}
    folders.discard("looks")  # draws any scene data, no dealt cards
    assert set(variety.types_of(decks)) == folders
    every = [c["id"] for g in decks.values() for k in variety.KINDS for c in g[k]]
    assert len(every) == len(set(every))
    spots = {w for p in decks["comedy"]["place"] for w in p["where"]}
    assert all(set(h["where"]) <= spots and h["where"] for h in decks["comedy"]["habit"])
    for film_type in sorted(folders):
        for seed in range(20):
            cards = variety.deal(film_type, 5, seed)
            for card in cards:
                if "where" in card["habit"]:
                    assert set(card["habit"]["where"]) & set(card["place"]["where"])


def test_used_and_rejected_are_not_dealt_again(temp_memory):
    card = variety.deal("pet-confession", 1, 1)[0]
    flags = [x for k in variety.KINDS for x in (f"--{k}", card[k]["id"])]
    assert variety.main(["used", "film-a", *flags]) == 0
    assert variety.main(["used", "film-a", *flags]) == 0
    assert variety.main(["rejected", "no sense", "--habit", "dog-pill"]) == 0
    for seed in range(60):
        dealt = ids(variety.deal("pet-confession", 5, seed))
        assert not set(dealt) & set(ids([card]))
        assert "dog-pill" not in dealt
    text = variety.IDEAS.read_text(encoding="utf-8")
    assert text.count("| film-a |") == 1
    assert "no sense" in text
    assert text.index("| film-a |") < text.index("Rejected by")
    history = json.loads(variety.HISTORY.read_text(encoding="utf-8"))
    assert [f["slug"] for f in history["films"]] == ["Old", "film-a"]
    assert history["rejected"][0]["note"] == "dog who misses the postman"


def test_character_returns_after_ten_films_habit_never():
    history = {"films": [{"slug": "a", "habit": "dog-pill", "character": "x"}], "rejected": []}
    history["films"] += [{"slug": str(i)} for i in range(10)]
    assert "x" not in variety.blocked_ids(history, "character")
    assert "dog-pill" in variety.blocked_ids(history, "habit")


def test_exhausted_deck_and_bad_input_give_messages(capsys):
    assert variety.main(["deal", "what-if", "--n", "99"]) == 1
    assert variety.main(["deal", "nope"]) == 1
    assert variety.main(["used", "s", "--habit", "nope"]) == 1
    assert variety.main(["used", "s"]) == 1
    err = capsys.readouterr().err
    assert "Deck 'habit'" in err and "Unknown type" in err and "Unknown habit id" in err
    assert not variety.HISTORY.exists()


def test_failed_write_keeps_history(monkeypatch, temp_memory):
    variety.save_history({"films": [], "rejected": []})
    before = variety.HISTORY.read_bytes()

    def boom(*_):
        raise OSError("disk")

    monkeypatch.setattr(variety.os, "replace", boom)
    with pytest.raises(OSError):
        variety.save_history({"films": [1], "rejected": []})
    assert variety.HISTORY.read_bytes() == before
    assert not list(temp_memory.glob("*.tmp"))


def test_check_warns_on_repeats(temp_memory, monkeypatch, capsys):
    monkeypatch.setattr(variety, "SKILLS", temp_memory / "no-skills")

    def film(slug, persona, voice, tune, text):
        folder = temp_memory / "videos" / slug
        folder.mkdir(parents=True)
        data = {
            "cast": {"a": {"persona": persona, "voice": voice}},
            "tune": tune,
            "shots": [{"lines": [{"who": "a", "text": text}]}],
        }
        (folder / "production.json").write_text(json.dumps(data), encoding="utf-8")
        return str(folder)

    tune = {"style": "waltz", "key": 41, "bpm": 90}
    film("old", "male, 60, British, dry", "bm_george", tune, "I *killed* my neighbor's|fern.")
    same = film(
        "same", "male, 60, British, dry", "bm_george", tune, "I killed my neighbour's fern!"
    )
    assert variety.main(["check", same]) == 0
    out = capsys.readouterr().out
    for word in ("persona", "Kokoro", "style", "key", "tempo", "is close to old"):
        assert word in out
    other = film(
        "new",
        "girl, 8, loud",
        "af_heart",
        {"style": "jazz", "key": 45, "bpm": 120},
        "Nobody touches the yellow chair.",
    )
    assert variety.check(Path(other)) == []


def test_check_warns_on_same_situation_and_same_ending(temp_memory, monkeypatch, capsys):
    monkeypatch.setattr(variety, "SKILLS", temp_memory / "no-skills")

    def film(slug, **story):
        folder = temp_memory / "videos" / slug
        folder.mkdir(parents=True)
        data = {"cast": {}, "shots": [], **({"story": story} if story else {})}
        (folder / "production.json").write_text(json.dumps(data), encoding="utf-8")
        return folder

    note, end = "secretly replacing a dead plant", "she knew all along"
    assert variety.main(["used", "fern", "--note", note, "--end", end]) == 0
    # a second version of the same film is not a repeat
    assert variety.check(film("fern-v2", note=note, end=end)) == []
    same = "a man secretly replaces the dead plant"
    both = film("both", note=same, end="his wife knew all along")
    warnings = variety.check(both)
    assert any("same situation and same ending as fern" in w for w in warnings)
    one = film("one", note=note, end="the plant grows back")
    assert variety.check(one) == []
    other = film("other", note="waving at the wrong person", end="she knew all along")
    assert variety.check(other) == []
    # card ids count too, and a film that was never recorded with `used`
    film("card-a", habit="dog-pill", ending="en-they-demand-to-be")
    card = film("card-b", habit="dog-pill", ending="en-they-demand-to-be")
    assert any("as card-a" in w for w in variety.check(card))
    capsys.readouterr()  # a film without a story says so
    assert variety.main(["check", str(film("silent"))]) == 0
    assert "not compared" in capsys.readouterr().out


def test_decks_avoid_told_and_refused_ideas():
    decks = json.dumps(variety.load_decks()).lower()
    for bad in ("postman", "pastry shop", "ride a bike", "fern", "lemon", "limp", "full stop"):
        assert not re.search(rf"\b{bad}\b", decks), bad
