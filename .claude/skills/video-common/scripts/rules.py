"""Sound rules for every film made after 29 Dec 2026 (values from the approved sample 5, docs/SUNET.md).

Effects 20 dB and music 18 dB under the voice, at most one effect for every 5 s, voice at most
4.4 syllables/s in speech, a real pause between sentences, one take for a sentence, and a music
style that none of the last 3 films had. Films named in old-films.txt keep their old mix."""

import hashlib
import json
import re
from pathlib import Path

import numpy as np

FX_DB, MUSIC_DB, RAIN_DB = -20, -18, -28
FX_EVERY, FX_APART = 5.0, 1.5  # one effect for every FX_EVERY seconds, never closer than FX_APART
RATE, AIM = 4.4, 4.2  # syllables per second in speech: highest allowed, and what a fast take is remade at
ASKED, SAID = 1.0, 0.7  # silence after a question, after any other sentence
ENDS = ".!?…"
CALM = ("lofi", "bossa", "waltz")
COMIC = ("tiptoe", "swing", "calypso", "march", "spy", "bossa", "waltz")
CALM_TYPES = ("evidence", "visual-essay", "painted-documentary", "mood-film", "step-build")
OLD = frozenset(
    x for x in (Path(__file__).with_name("old-films.txt")).read_text(encoding="utf-8").split("\n")
    if x and not x.startswith("#")
)


def root(folder):
    """videos/<film>, also when `folder` is a build folder inside it."""
    folder = Path(folder).resolve()
    return next((p for p in (folder, *folder.parents) if p.parent.name == "videos"), folder)


def old(folder):
    return root(folder).name in OLD


def level(x, sr):
    """RMS of the loud parts only: 50 ms blocks within 30 dB of the loudest one."""
    k = sr // 20
    x = np.pad(np.asarray(x, "float64"), (0, -len(x) % k))
    if not x.any():
        return 0.0
    e = np.mean(x.reshape(-1, k) ** 2, axis=1)
    return float(np.sqrt(e[e >= e.max() * 1e-3].mean()))


def at(x, voice, db, sr):
    """`x` with its loud parts `db` under (negative) the voice level."""
    now = level(x, sr)
    return x * (voice * 10 ** (db / 20) / now) if now else x


def under(x, voice, sr):
    """How many dB `x` is from the voice level; -99 when silent."""
    now = level(x, sr)
    return round(float(20 * np.log10(now / voice)), 1) if now and voice else -99.0


def cap(seconds):
    return max(1, round(seconds / FX_EVERY))


def keep(events, seconds):
    """events: (time, weight) of every effect. The indexes that stay: the strongest first, spread out."""
    chosen = []
    for i in sorted(range(len(events)), key=lambda i: (-events[i][1], events[i][0])):
        if len(chosen) < cap(seconds) and all(abs(events[i][0] - events[j][0]) >= FX_APART for j in chosen):
            chosen.append(i)
    return set(chosen)


def syllables(word, lang="en"):
    word = word.lower().strip(" .,!?…\"'*|")
    if lang == "en" and len(word) > 2:
        word = re.sub(r"e$", "", word)
    return max(1, len(re.findall(r"[aeiouyăâî]+", word)))


def rate(words, lang="en"):
    """Syllables per second while somebody speaks: silences of 0.25 s or more do not count."""
    if not words:
        return 0.0
    talk, start, end = 0.0, words[0]["s"], words[0]["e"]
    for w in words[1:]:
        if w["s"] - end >= 0.25:
            talk, start = talk + end - start, w["s"]
        end = w["e"]
    talk += end - start
    return sum(syllables(w["w"], lang) for w in words) / max(0.2, talk)


def ends_sentence(text):
    return text.rstrip(" *|\"'”’)").endswith(tuple(ENDS))


def pause_after(text):
    """Silence owed after `text`; none in the middle of a sentence."""
    if not ends_sentence(text):
        return 0.0
    return ASKED if text.rstrip(" *|\"'”’)").endswith("?") else SAID


def sentences(lines):
    """Lines in film order -> groups that are one sentence by one speaker, for a single take."""
    out = []
    for line in lines:
        before = out[-1][-1] if out else None
        if (before and not line.get("wav") and not before.get("wav") and before["who"] == line["who"]
                and not ends_sentence(before.get("say", before["text"]))):
            out[-1].append(line)
        else:
            out.append([line])
    return out


def _style(folder):
    for path, key in ((folder / "build" / "tune.json", "got"), (folder / "production.json", "tune")):
        try:
            if style := json.loads(path.read_text(encoding="utf-8"))[key].get("style"):
                return style
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return None


def tune(folder, asked, styles):
    """The film's track: what production.json asks for, unless one of the last 3 films had that style.
    `styles` is tunes.STYLES. The choice is saved, so a rebuild sounds the same."""
    film = root(folder)
    saved = film / "build" / "tune.json"
    if saved.exists():
        before = json.loads(saved.read_text(encoding="utf-8"))
        if before["asked"] == asked:
            return before["got"]
    others = sorted((p for p in film.parent.glob("*/production.json") if p.parent != film),
                    key=lambda p: p.stat().st_mtime, reverse=True)
    recent = [s for s in (_style(p.parent) for p in others) if s][:3]
    got = asked
    if not asked or "style" not in asked or asked["style"] in recent:
        kind = (film / "type.txt")
        kind = kind.read_text(encoding="utf-8").strip().removeprefix("video-") if kind.exists() else ""
        fit = CALM if kind in CALM_TYPES else COMIC
        h = hashlib.sha256(film.name.encode("utf-8")).digest()
        free = [s for s in fit if s not in recent]
        style = free[h[0] % len(free)]
        lo, hi = styles[style]["bpm"]
        got = {"seed": int.from_bytes(h[1:4], "big"), "bpm": lo + h[4] % (hi - lo + 1),
               "key": 40 + h[5] % 8, "lead": styles[style]["lead"], "style": style}
    saved.parent.mkdir(parents=True, exist_ok=True)
    saved.write_text(json.dumps({"asked": asked, "got": got}), encoding="utf-8")
    return got
