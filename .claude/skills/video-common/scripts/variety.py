"""Random ingredients for new films, and a memory of what was already used.

  variety.py deal <type> [--n 5] [--seed N]
  variety.py used <slug> [--habit ID] [--character ID] ... [--note TEXT] [--end TEXT]
  variety.py rejected TEXT [--habit ID] ...
  variety.py check videos/<slug>

Standard library only. A language model returns to the same few ideas, so the draw is made here."""

import argparse
import json
import os
import random
import re
import secrets
import sys
import tempfile
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
DECKS = HERE.parent / "variety.json"
IDEAS = HERE.parent / "used-ideas.md"
HISTORY = HERE / "variety-history.json"
SKILLS = HERE.parent.parent

KINDS = ("habit", "character", "place", "growth", "ending", "form")
# these start from their own data file: there are no cards for them
OWN_DATA = ("map-fill", "step-build", "quote-answer", "evidence", "chat-story")
RECENT_FILMS = 10  # habits never return; the other ingredients return after this many films
RECENT_SOUND = 3
LABELS = {
    "habit": "Real habit",
    "character": "Who",
    "place": "Where",
    "growth": "How it grows",
    "ending": "Ending",
    "form": "Told as",
}
NOTE = """A card is a start, not a cage. Bend it, or swap one ingredient, if the result would not be
lived or believable. First name the true everyday moment. No moment: throw the card away and
deal again. Record what the film used: variety.py used <slug> --habit ID --character ID ..."""
STOP = set(
    "a an and are as at be by for from he her his i in is it its me my no not of on one or she so"
    " that the their them they to was we with you your".split()
)


class VarietyError(Exception):
    pass


def words(text):
    return re.findall(r"[a-z0-9']+", text.lower().replace("’", "'"))


def key_words(text):
    return {w for w in words(text) if w not in STOP and len(w) > 2}


def write_atomic(path, text):
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def seed_history():
    """The history before the first `used`: whatever used-ideas.md already says."""
    history = {"films": [], "rejected": []}
    if not IDEAS.exists():
        return history
    text = IDEAS.read_text(encoding="utf-8")
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        row = line.startswith("|") and len(cells) >= 3
        if row and cells[0] != "Film" and set(cells[0]) - {"-"}:
            history["films"].append({"slug": cells[0], "note": cells[1], "end": cells[2]})
    found = re.search(r"Rejected by the user[^:]*:(.*?)Reason:", text, re.S)
    if found:
        history["rejected"] = [
            {"note": part.strip(" .\n")} for part in found.group(1).split(";") if part.strip(" .\n")
        ]
    return history


def load_history():
    if not HISTORY.exists():
        return seed_history()
    try:
        return json.loads(HISTORY.read_text(encoding="utf-8"))
    except ValueError as err:
        raise VarietyError(f"{HISTORY} is not valid JSON ({err}). Fix or move it.") from err


def save_history(history):
    write_atomic(HISTORY, json.dumps(history, indent=1) + "\n")


def load_decks():
    return json.loads(DECKS.read_text(encoding="utf-8"))


def types_of(decks):
    return sorted({t for group in decks.values() for h in group["habit"] for t in h["types"]})


def blocked_ids(history, kind):
    films = history["films"] if kind == "habit" else history["films"][-RECENT_FILMS:]
    return {entry[kind] for entry in films + history["rejected"] if entry.get(kind)}


def told_before(habit, history):
    """True when a free-text record (an old film or a refused idea) is about the same habit."""
    mine = key_words(habit["text"])
    for entry in history["films"] + history["rejected"]:
        theirs = key_words(entry.get("note", ""))
        if theirs and len(mine & theirs) >= max(3, 0.6 * len(theirs)):
            return True
    return False


def deal(film_type, n, seed, history=None, decks=None):
    decks = decks or load_decks()
    history = history or load_history()
    film_type = film_type.removeprefix("video-")
    if film_type not in types_of(decks):
        raise VarietyError(f"Unknown type '{film_type}'. Types: {', '.join(types_of(decks))}")
    group = decks[film_type] if film_type in decks else decks["comedy"]
    rng = random.Random(seed)
    pool = {}
    for kind in KINDS:
        blocked = blocked_ids(history, kind)
        pool[kind] = [c for c in group[kind] if c["id"] not in blocked]
        if kind == "habit":
            pool[kind] = [
                h for h in pool[kind] if film_type in h["types"] and not told_before(h, history)
            ]
        rng.shuffle(pool[kind])
        if len(pool[kind]) < n:
            raise VarietyError(
                f"Deck '{kind}' for {film_type} has {len(pool[kind])} unused entries, {n} needed."
                f" Add entries to {DECKS.name} or ask for fewer cards (--n)."
            )
    cards = []
    for habit in pool["habit"]:
        if len(cards) == n:
            break
        card = {"habit": habit}
        if "where" in habit:  # keep the place believable for the habit
            place = next((p for p in pool["place"] if set(p["where"]) & set(habit["where"])), None)
            if place is None:
                continue
            pool["place"].remove(place)
        else:
            place = pool["place"].pop()
        card["place"] = place
        for kind in ("character", "growth", "ending", "form"):
            card[kind] = pool[kind].pop()
        cards.append(card)
    if len(cards) < n:
        raise VarietyError(
            f"Deck 'place' for {film_type}: only {len(cards)} of {n} cards have a free place that"
            f" fits. Add places to {DECKS.name} or ask for fewer cards (--n)."
        )
    return cards


def show(cards, film_type, seed):
    out = [f"Deal for {film_type}, seed {seed} (repeat: --seed {seed}, same history)", ""]
    for i, card in enumerate(cards, 1):
        out.append(f"Card {i}")
        out += [f"  {LABELS[k]:<13} {card[k]['text']}  [{card[k]['id']}]" for k in KINDS]
        out.append("")
    out.append(NOTE)
    return "\n".join(out)


def picked_ids(args, decks):
    picked = {}
    for kind in KINDS:
        value = getattr(args, kind)
        if value:
            entry = next((c for g in decks.values() for c in g[kind] if c["id"] == value), None)
            if entry is None:
                raise VarietyError(f"Unknown {kind} id '{value}'. Copy the id in [brackets].")
            picked[kind] = value
    return picked


def text_of(decks, kind, entry_id):
    return next((c["text"] for g in decks.values() for c in g[kind] if c["id"] == entry_id), "")


def cell(text):
    return " ".join(text.replace("|", "/").split())


def record_used(args):
    decks = load_decks()
    picked = picked_ids(args, decks)
    note = args.note or text_of(decks, "habit", picked.get("habit"))
    end = args.end or text_of(decks, "ending", picked.get("ending"))
    if not note:
        raise VarietyError("Say which habit the film used: --habit ID or --note TEXT.")
    history = load_history()
    old = next((f for f in history["films"] if f["slug"] == args.slug), {})
    history["films"] = [f for f in history["films"] if f["slug"] != args.slug]
    history["films"].append({**old, **picked, "slug": args.slug, "note": note, "end": end})
    save_history(history)

    lines = IDEAS.read_text(encoding="utf-8").splitlines() if IDEAS.exists() else []
    row = f"| {cell(args.slug)} | {cell(note)} | {cell(end)} |"
    same = [i for i, x in enumerate(lines) if x.startswith(f"| {cell(args.slug)} |")]
    table = [i for i, x in enumerate(lines) if x.startswith("|")]
    if same:
        lines[same[0]] = row
    elif table:
        lines.insert(table[-1] + 1, row)
    else:
        lines += ["| Film | Habit / situation | Ending |", "|---|---|---|", row]
    write_atomic(IDEAS, "\n".join(lines) + "\n")


def record_rejected(args):
    picked = picked_ids(args, load_decks())
    history = load_history()
    history["rejected"].append({**picked, "note": args.text, "date": date.today().isoformat()})
    save_history(history)

    lines = IDEAS.read_text(encoding="utf-8").splitlines() if IDEAS.exists() else []
    at = next((i for i, x in enumerate(lines) if x.startswith("References, never")), len(lines))
    lines.insert(at, f"Rejected {date.today().isoformat()}: {cell(args.text)}")
    write_atomic(IDEAS, "\n".join(lines) + "\n")


def read_film(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    film = {"name": path.parent.name, "path": path, "personas": set(), "voices": set()}
    cast = data.get("cast") or data.get("characters") or {}
    for who in cast.values() if isinstance(cast, dict) else cast:
        if not isinstance(who, dict):
            continue
        persona = who.get("persona")
        if persona:
            if not isinstance(persona, str):
                persona = json.dumps(persona, sort_keys=True)
            film["personas"].add(" ".join(words(persona)))
        if who.get("voice") not in (None, "", "none-yet"):
            film["voices"].add(who["voice"])
    tune = data.get("tune")
    film["tune"] = tune if isinstance(tune, dict) else {}
    film["lines"] = [
        line["text"].replace("*", "").replace("|", " ")
        for shot in data.get("shots", [])
        for line in shot.get("lines", [])
        if isinstance(line, dict) and line.get("text")
    ]
    return film


def too_alike(a, b):
    x, y = words(a), words(b)
    if min(len(x), len(y)) < 3:
        return False
    if SequenceMatcher(None, " ".join(x), " ".join(y)).ratio() >= 0.75:
        return True
    p, q = key_words(a), key_words(b)
    return len(p & q) >= 3 and len(p & q) / len(p | q) >= 0.6


def base(slug):
    """'lemon-line-v2' and 'lemon-line' are one film."""
    return re.sub(r"-v\d+$", "", slug)


def stems(text):
    return {re.sub(r"(?:'s|ing|ed|es|s)$", "", w) for w in key_words(text)}


def same_idea(a, b):
    """Two short descriptions of a situation or an ending. Finds shared words, not paraphrases."""
    p, q = stems(a), stems(b)
    small = min(len(p), len(q))
    return bool(small) and len(p & q) >= max(min(2, small), 0.6 * small)


def story_of(folder, history):
    """What the film is about: "story" in production.json, else what `used` recorded for it."""
    try:
        data = json.loads((folder / "production.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    story = data.get("story") if isinstance(data, dict) else None
    if isinstance(story, dict) and (story.get("habit") or story.get("note")):
        return story
    slug = folder.resolve().name
    return next((f for f in history["films"] if f["slug"] == slug), {})


def story_repeats(folder):
    """(warnings, notes): same situation AND same ending as an earlier film of any type."""
    history, decks = load_history(), load_decks()
    story, slug = story_of(folder, history), folder.resolve().name

    def says(entry, kind, words_key):
        return entry.get(words_key) or text_of(decks, kind, entry.get(kind))

    def match(old, kind, words_key):
        if story.get(kind) and story.get(kind) == old.get(kind):
            return True
        return same_idea(says(story, kind, words_key), says(old, kind, words_key))

    if not says(story, "habit", "note") or not says(story, "ending", "end"):
        return [], ['situation and ending not compared: add "story": {"note": "...", "end": "..."}'
                    " (or the card ids habit, ending) to production.json"]
    warnings, notes = [], []
    films = {f["slug"]: f for f in history["films"]}
    # films made but not yet recorded with `used`
    for path in folder.resolve().parent.glob("*/production.json"):
        if path.parent.name not in films:
            films[path.parent.name] = {**story_of(path.parent, history), "slug": path.parent.name}
    for name, old in films.items():
        if base(name) == base(slug):
            continue
        habit, ending = match(old, "habit", "note"), match(old, "ending", "end")
        if habit and ending:
            warnings.append(
                f"same situation and same ending as {name}: change one of them before the voices"
                f" ({says(old, 'habit', 'note')} / {says(old, 'ending', 'end')})"
            )
        elif habit:
            notes.append(f"same situation as {name}, different ending")
    return warnings, notes


def check(folder):
    path = folder / "production.json"
    new = read_film(path)
    if new is None:
        raise VarietyError(f"Cannot read {path}")
    others = [p for p in folder.resolve().parent.glob("*/production.json")
              if base(p.parent.name) != base(folder.resolve().name)]
    # ponytail: "last films" means newest file time; record an order in history if edits confuse it
    others.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    films = [f for f in map(read_film, others) if f]
    warnings = []
    for old in films[:RECENT_SOUND]:
        name = old["name"]
        for persona in new["personas"]:
            if any(SequenceMatcher(None, persona, p).ratio() >= 0.85 for p in old["personas"]):
                warnings.append(f"voice persona as in {name}: {persona}")
        for voice in sorted(new["voices"] & old["voices"]):
            warnings.append(f"Kokoro voice {voice} as in {name}")
        a, b = new["tune"], old["tune"]
        if a.get("style") and a.get("style") == b.get("style"):
            warnings.append(f"music style '{a['style']}' as in {name}")
        if "key" in a and "key" in b and a["key"] % 12 == b["key"] % 12:
            warnings.append(f"music key {a['key']} as in {name} ({b['key']})")
        if "bpm" in a and "bpm" in b and abs(a["bpm"] - b["bpm"]) <= 2:
            warnings.append(f"music tempo {a['bpm']} bpm, {name} has {b['bpm']}")
    examples = [f for f in map(read_film, SKILLS.glob("*/examples/*/production.json")) if f]
    for line in new["lines"]:
        for old in films + examples:
            hit = next((x for x in old["lines"] if too_alike(line, x)), None)
            if hit:
                warnings.append(f"line \"{line}\" is close to {old['name']}: \"{hit}\"")
                break
    return story_repeats(folder)[0] + warnings


def main(argv=None):
    parser = argparse.ArgumentParser(prog="variety.py", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("deal")
    p.add_argument("type")
    p.add_argument("--n", type=int, default=5)
    p.add_argument("--seed", type=int)
    used = sub.add_parser("used")
    used.add_argument("slug")
    used.add_argument("--note", help="the habit in words, if it did not come from a card")
    used.add_argument("--end", help="the ending in words, if it did not come from a card")
    rejected = sub.add_parser("rejected")
    rejected.add_argument("text")
    for p in (used, rejected):
        for kind in KINDS:
            p.add_argument(f"--{kind}", metavar="ID")
    sub.add_parser("check").add_argument("folder", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "deal":
            if args.n < 1:
                raise VarietyError("--n must be at least 1")
            seed = args.seed if args.seed is not None else secrets.randbits(32)
            film_type = args.type.removeprefix("video-")
            if film_type in OWN_DATA:
                print(f"No cards for {film_type}: it starts from its own data, see its SKILL.md.")
                return 0
            print(show(deal(film_type, args.n, seed), film_type, seed))
        elif args.command == "used":
            record_used(args)
            print(f"recorded {args.slug}")
        elif args.command == "rejected":
            record_rejected(args)
            print("recorded as rejected")
        else:
            warnings = check(args.folder)
            for warning in warnings:
                print("WARN", warning)
            for note in story_repeats(args.folder)[1]:
                print("NOTE", note)
            if not warnings:
                print("OK: nothing repeats from earlier films (text and settings only)")
    except VarietyError as err:
        print(f"variety: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
