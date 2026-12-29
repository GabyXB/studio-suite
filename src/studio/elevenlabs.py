"""ElevenLabs voices, for the films where the user chose them. The local voices stay the default.

  python -X utf8 -m studio.elevenlabs film videos/<slug> [--only who[,who]] [--dry-run]
  python -X utf8 -m studio.elevenlabs test <voice id> <one short line>

`film` makes every spoken line of production.json with the voices named in voice-engine.json
(written by the panel, only when the user asks) and sets "wav" on the lines, as voices.py does.
A line that was already made is not paid for twice. A line may have "eleven": the same words with
v3 audio tags, for example "[excited] It works!". With "eleven_mode": "scene" in production.json
all lines of one speaker go in one request and are cut apart by the service's character times;
"eleven_takes" (1-3) asks for more takes, "eleven_use": {speaker: take} says which one the film
uses. How to write the text: .claude/skills/video-common/elevenlabs.md.
The key is read here, from the user's profile: it is never an argument, an environment variable
or part of a message.
"""

import argparse
import base64
import ctypes
import hashlib
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request
import wave
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import numpy as np
from numpy.typing import NDArray

API = "https://api.elevenlabs.io"
MODEL = "eleven_v3"
KEY_FILE = Path.home() / ".studio-video" / "elevenlabs.key"  # outside the project and the notes
CHOICE = "voice-engine.json"
RATE = 24000  # what film_builder.py reads; 44.1 kHz needs a dearer plan
LINE_LIMIT, FILM_LIMIT, TEST_LIMIT = 5000, 5000, 150  # characters; the first is the model's own
SAMPLE = Path(".studio_cache/voice-test.wav")
KEY = re.compile(r"[A-Za-z0-9_-]{20,200}")
VOICE = re.compile(r"[A-Za-z0-9]{10,40}")
SPEAKER = re.compile(r"\w[\w -]{0,59}")
# "cloned" and "professional" are copies of real people; anything not known to be safe is left out
ALLOWED = ("premade", "generated")
MESSAGES = {
    "invalid_api_key": "ElevenLabs nu recunoaște cheia. Verific-o sau lipește alta.",
    "missing_api_key": "ElevenLabs nu recunoaște cheia. Verific-o sau lipește alta.",
    "insufficient_permissions": "Cheia nu are toate drepturile necesare: voce, voci, cont.",
    "missing_permissions": "Cheia nu are toate drepturile necesare: voce, voci, cont.",
    "insufficient_credits": "Contul ElevenLabs nu mai are destule credite.",
    "quota_exceeded": "Contul sau cheia nu mai are destule credite.",
    "rate_limit_exceeded": "Prea multe cereri la ElevenLabs. Încearcă peste un minut.",
    "concurrent_limit_exceeded": "Prea multe cereri la ElevenLabs. Încearcă peste un minut.",
    "voice_not_found": "Vocea nu mai există în contul ElevenLabs.",
    "voice_access_denied": "Planul contului nu permite vocea aceasta.",
    "subscription_required": "Planul contului nu permite asta.",
    "text_too_long": "Replica e prea lungă pentru ElevenLabs.",
}
BY_STATUS = {401: "invalid_api_key", 402: "insufficient_credits", 429: "rate_limit_exceeded"}


class ElevenError(Exception):
    """The message is Romanian, may be shown, and never holds the key."""


# ---- the key ----


class _Blob(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("data", ctypes.POINTER(ctypes.c_char))]


def _windows(name: str, data: bytes) -> bytes:
    """CryptProtectData or CryptUnprotectData: only this Windows user can read the result."""
    given = _Blob(
        len(data), ctypes.cast(ctypes.create_string_buffer(data), ctypes.POINTER(ctypes.c_char))
    )
    made = _Blob()
    windll = ctypes.windll  # type: ignore[attr-defined,unused-ignore]
    no_window = 1
    args = (ctypes.byref(given), None, None, None, None, no_window, ctypes.byref(made))
    if not getattr(windll.crypt32, name)(*args):
        raise OSError("Windows nu a putut cripta sau citi cheia.")
    try:
        return ctypes.string_at(made.data, made.size)
    finally:
        windll.kernel32.LocalFree(ctypes.cast(made.data, ctypes.c_void_p))


def save_key(value: object) -> None:
    text = value.strip() if isinstance(value, str) else ""
    if not KEY.fullmatch(text):
        raise ValueError("Cheia nu are forma așteptată. Copiaz-o din nou, întreagă.")
    data = text.encode()
    if os.name == "nt":
        data = _windows("CryptProtectData", data)
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    fresh = KEY_FILE.with_suffix(".new")
    with open(os.open(fresh, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as file:
        file.write(data)
    os.replace(fresh, KEY_FILE)


def forget_key() -> None:
    KEY_FILE.unlink(missing_ok=True)


def has_key() -> bool:
    return KEY_FILE.is_file()


def _key() -> str:
    try:
        data = KEY_FILE.read_bytes()
        text = (_windows("CryptUnprotectData", data) if os.name == "nt" else data).decode()
    except FileNotFoundError:
        raise ElevenError("Nu există cheia ElevenLabs. Lipește-o în panou, la „Voce”.") from None
    except (OSError, UnicodeDecodeError):
        raise ElevenError("Cheia salvată nu se poate citi. Lipește-o din nou în panou.") from None
    if not KEY.fullmatch(text):
        raise ElevenError("Cheia salvată nu se poate citi. Lipește-o din nou în panou.")
    return text


# ---- the service ----


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect would carry the key to another address."""

    def redirect_request(self, *_: Any) -> None:
        return None


_open = urllib.request.build_opener(_NoRedirect).open


def _problem(status: int, body: bytes) -> str:
    """Only messages written here: the service's own text is never shown."""
    try:
        detail = json.loads(body)["detail"]
        codes = [detail.get("code"), detail.get("status")]
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        codes = []
    for code in (*codes, BY_STATUS.get(status)):
        if isinstance(code, str) and code in MESSAGES:
            return MESSAGES[code]
    return f"ElevenLabs a răspuns cu eroarea {status}."


def _ask(path: str, body: dict[str, Any] | None = None) -> tuple[bytes, Any]:
    data = None if body is None else json.dumps(body).encode()
    headers = {"xi-api-key": _key(), "Content-Type": "application/json"}
    request = urllib.request.Request(API + path, data, headers)
    try:
        with _open(request, timeout=120) as answer:
            return answer.read(), answer.headers
    except urllib.error.HTTPError as error:
        with error:
            raise ElevenError(_problem(error.code, error.read(10_000))) from None
    except (OSError, ValueError):
        raise ElevenError("ElevenLabs nu răspunde. Verifică internetul.") from None


def _json(path: str) -> dict[str, Any]:
    try:
        data = json.loads(_ask(path)[0])
    except (ValueError, RecursionError):
        data = None
    if not isinstance(data, dict):
        raise ElevenError("Răspuns neașteptat de la ElevenLabs.")
    return data


def voices(ids: list[str] | None = None) -> list[dict[str, Any]]:
    """The account's voices that are nobody's copy. `ids`: only these."""
    found: list[dict[str, Any]] = []
    query = {"page_size": "100", **({"voice_ids": ids} if ids else {})}
    for _ in range(10):
        page = _json("/v2/voices?" + urlencode(query, doseq=True))
        for voice in page.get("voices") or []:
            if not isinstance(voice, dict) or voice.get("category") not in ALLOWED:
                continue
            if VOICE.fullmatch(str(voice.get("voice_id"))):
                labels = voice.get("labels")
                labels = labels if isinstance(labels, dict) else {}
                apart = ("accent", "language")
                about = [str(v) for k, v in labels.items() if v and k not in apart]
                checked = voice.get("verified_languages")
                checked = (
                    [x for x in checked if isinstance(x, dict)] if isinstance(checked, list) else []
                )
                spoken_in = [labels.get("language"), *(x.get("language") for x in checked)]
                row = {"id": voice["voice_id"], "name": str(voice.get("name") or "Fără nume")}
                row["accent"] = str(labels.get("accent") or "")[:40]
                languages = sorted({str(x)[:12].lower() for x in spoken_in if x})
                found.append({**row, "about": ", ".join(about)[:120], "languages": languages})
        if not page.get("has_more") or not page.get("next_page_token"):
            break
        query["next_page_token"] = str(page["next_page_token"])
    return sorted(found, key=lambda v: v["name"].lower())


def account() -> dict[str, Any]:
    data = _json("/v1/user/subscription")
    names = {"tier": "tier", "used": "character_count", "limit": "character_limit"}
    return {name: data.get(field) for name, field in names.items()}


def speak(
    text: str, voice: str, stability: float | None = None
) -> tuple[NDArray[np.int16], int | None]:
    """24 kHz mono samples and the credits that the service says it took."""
    if not VOICE.fullmatch(voice):
        raise ElevenError("Vocea nu este una cunoscută.")
    if not text.strip() or len(text) > LINE_LIMIT:
        raise ElevenError(f"O replică are între 1 și {LINE_LIMIT} de caractere.")
    path = f"/v1/text-to-speech/{voice}?output_format=pcm_{RATE}"
    body: dict[str, Any] = {"text": text, "model_id": MODEL}
    if stability is not None:  # v3: 0 creative, 0.5 natural (the default), 1 robust
        body["voice_settings"] = {"stability": stability}
    data, headers = _ask(path, body)
    samples = np.frombuffer(data[: len(data) // 2 * 2], dtype="<i2").astype(np.int16)
    loud = np.flatnonzero(np.abs(samples.astype(np.int32)) > 300)
    if not len(loud):
        raise ElevenError("ElevenLabs a trimis un sunet gol.")
    edge = RATE // 25  # 40 ms of the silence before and after the words stay
    cost = str(headers.get("character-cost") or "")
    kept = samples[max(0, loud[0] - edge) : loud[-1] + edge]
    return kept, int(cost) if cost.isdecimal() else None


def speak_timed(
    text: str, voice: str, stability: float | None = None
) -> tuple[NDArray[np.int16], int | None, list[str], list[float], list[float]]:
    """Like speak, not trimmed, with the second where each character starts and ends."""
    if not VOICE.fullmatch(voice):
        raise ElevenError("Vocea nu este una cunoscută.")
    path = f"/v1/text-to-speech/{voice}/with-timestamps?output_format=pcm_{RATE}"
    body: dict[str, Any] = {"text": text, "model_id": MODEL}
    if stability is not None:
        body["voice_settings"] = {"stability": stability}
    data, headers = _ask(path, body)
    try:
        answer = json.loads(data)
        sound = base64.b64decode(answer["audio_base64"])
        times = answer["alignment"]
        chars = [str(c) for c in times["characters"]]
        starts = [float(x) for x in times["character_start_times_seconds"]]
        ends = [float(x) for x in times["character_end_times_seconds"]]
    except (ValueError, KeyError, TypeError, RecursionError):
        raise ElevenError(
            "ElevenLabs a răspuns, dar fără timpii cuvintelor, deci dubla nu se poate tăia. "
            "Cererea poate fi plătită: nu porni din nou înainte de a verifica."
        ) from None
    samples = np.frombuffer(sound[: len(sound) // 2 * 2], dtype="<i2").astype(np.int16)
    if not len(samples) or not len(chars) == len(starts) == len(ends):
        raise ElevenError("ElevenLabs a trimis un răspuns incomplet.")
    cost = str(headers.get("character-cost") or "")
    return samples, int(cost) if cost.isdecimal() else None, chars, starts, ends


def _letters(chars: str) -> tuple[str, list[int]]:
    """The text without [tags] and spaces, and where each kept character was."""
    kept, at, inside = [], [], 0
    for i, c in enumerate(chars):
        inside += c == "["
        if not inside and not c.isspace():
            kept.append(c.lower())
            at.append(i)
        inside -= c == "]" and inside > 0
    return "".join(kept), at


def cut(
    samples: NDArray[np.int16],
    texts: list[str],
    chars: list[str],
    starts: list[float],
    ends: list[float],
) -> list[NDArray[np.int16]]:
    """One take into its lines. The pauses of the take stay: half on each side of a cut,
    or all of it before a line that opens with a [tag], which is heard in that pause."""
    cuts, _ = _cuts(samples, texts, chars, starts, ends)
    return [samples[a:b] for a, b in zip(cuts, cuts[1:], strict=False)]


def _cuts(
    samples: NDArray[np.int16],
    texts: list[str],
    chars: list[str],
    starts: list[float],
    ends: list[float],
) -> tuple[list[int], list[tuple[int, int]]]:
    """Where to cut (in samples), and the first and last character of each line."""
    heard, at = _letters("".join(chars))
    spans, marks, found = [], [], 0
    for text in texts:
        wanted = _letters(text)[0]
        first = heard.find(wanted, found)
        if not wanted or first < 0 or len(chars) != len("".join(chars)):
            raise ElevenError("Nu pot tăia dubla pe replici: textul întors diferă.")
        found = first + len(wanted)
        spans.append((starts[at[first]], ends[at[found - 1]]))
        marks.append((at[first], at[found - 1]))
    cuts = [0]
    for text, (_, end), (start, _) in zip(texts[1:], spans, spans[1:], strict=False):
        middle = (end + start) / 2
        second = min(end + 0.15, middle) if text.startswith("[") else middle
        cuts.append(int(second * RATE))
    cuts.append(len(samples))
    loud = np.flatnonzero(np.abs(samples.astype(np.int32)) > 300)
    if not len(loud):
        raise ElevenError("ElevenLabs a trimis un sunet gol.")
    edge = RATE // 25
    cuts[0], cuts[-1] = max(0, loud[0] - edge), min(len(samples), loud[-1] + edge)
    if any(b - a < RATE // 10 for a, b in zip(cuts, cuts[1:], strict=False)):
        raise ElevenError("Nu pot tăia dubla pe replici: o replică a ieșit goală.")
    return cuts, marks


def _shown(line: dict[str, Any]) -> list[str]:
    """The words that the film times, as film_builder.say reads them."""
    return re.sub(r"[*|]", " ", str(line.get("say", line.get("text", "")))).split()


def _save_times(
    wav: Path,
    shown: list[str],
    chars: list[str],
    starts: list[float],
    ends: list[float],
    offset: float,
    seconds: float,
) -> None:
    """Word times next to the line's file, from the service: the local recognizer
    knows English only. [tags] are heard but are not words."""
    spans: list[tuple[float, float]] = []
    inside, new = 0, True
    for c, start, end in zip(chars, starts, ends, strict=True):
        inside += c == "["
        if inside or c.isspace():
            new = True
        elif new:
            spans.append((start, end))
            new = False
        else:
            spans[-1] = (spans[-1][0], end)
        inside -= c == "]" and inside > 0
    if not spans or not shown:
        return
    if len(spans) != len(shown):  # "say" differs from what was sent: spread by length
        first, total = spans[0][0], spans[-1][1] - spans[0][0]
        done, length = 0, sum(map(len, shown))
        spans = []
        for word in shown:
            end = done + len(word)
            spans.append((first + total * done / length, first + total * end / length))
            done += len(word)
    times = [
        {
            "w": word,
            "s": round(min(max(start - offset, 0), seconds), 3),
            "e": round(min(max(end - offset, 0), seconds), 3),
        }
        for word, (start, end) in zip(shown, spans, strict=True)
    ]
    wav.with_suffix(".json").write_text(json.dumps(times, ensure_ascii=False), encoding="utf-8")


def _save(path: Path, samples: NDArray[np.int16]) -> None:
    data = io.BytesIO()
    with wave.open(data, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(samples.astype("<i2").tobytes())
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_suffix(".new")
    fresh.write_bytes(data.getvalue())
    os.replace(fresh, path)


# ---- the choice of one film ----


def choice(folder: Path) -> dict[str, Any]:
    """{"engine": "local" | "elevenlabs", "voices": {speaker: voice id}}; local when in doubt."""
    try:
        data = json.loads((folder / CHOICE).read_text(encoding="utf-8-sig"))
        given = {str(who): str(voice) for who, voice in data["voices"].items()}
        engine = "elevenlabs" if data["engine"] == "elevenlabs" else "local"
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return {"engine": "local", "voices": {}}
    return {
        "engine": engine,
        "voices": {who: voice for who, voice in given.items() if VOICE.fullmatch(voice)},
    }


def choose(folder: Path, engine: object, chosen: object, speakers: list[str]) -> None:
    if engine not in ("local", "elevenlabs") or not isinstance(chosen, dict):
        raise ValueError("Cerere greșită.")
    for who, voice in chosen.items():
        if who not in speakers or not isinstance(voice, str) or not VOICE.fullmatch(voice):
            raise ValueError("Alege vocile din listă.")
    if engine == "elevenlabs" and (missing := [who for who in speakers if who not in chosen]):
        raise ValueError(f"Alege o voce pentru: {', '.join(missing)}.")
    text = json.dumps({"engine": engine, "voices": chosen}, ensure_ascii=False, indent=1) + "\n"
    (folder / CHOICE).write_text(text, encoding="utf-8")
    if engine == "local":
        _give_back(folder / "production.json")


def _made_here(line: dict[str, Any]) -> bool:
    return str(line.get("wav") or "").startswith("voice/eleven-")


def _give_back(path: Path) -> None:
    """Every line gets the voice that it had before; without one, the film builder's own draft."""
    raw = path.read_bytes()
    now = json.loads(raw.decode("utf-8-sig"))
    ours = [line for _, line in spoken(now) if _made_here(line)]
    for line in ours:
        del line["wav"]
        if before := line.pop("wav_local", None):
            line["wav"] = before
    if ours:
        _write(path, raw, now)


def command(*args: str) -> list[str]:
    """How the panel starts this file. The key is not among the arguments."""
    return [sys.executable, "-X", "utf8", "-m", "studio.elevenlabs", *args]


def spoken(production: Any) -> list[tuple[str, dict[str, Any]]]:
    """(speaker, line) in film order: the lines that voices.py speaks too."""
    try:
        lines = [line for shot in production["shots"] for line in shot.get("lines", [])]
        return [(str(line["who"]), line) for line in lines if line.get("text") or line.get("say")]
    except (KeyError, TypeError, AttributeError):
        raise ElevenError("production.json nu are forma cunoscută.") from None


def words(line: dict[str, Any]) -> str:
    """What is sent: "eleven", else "say", else the caption without its marks."""
    text = str(line.get("eleven") or line.get("say") or line.get("text") or "")
    return " ".join(text.replace("*", "").replace("|", " ").split())


def bill(production: Any) -> dict[str, Any]:
    """What the page says before the user pays: characters of one take, and how many takes."""
    lines, scene = spoken(production), production.get("eleven_mode") == "scene"
    if not scene:
        return {"scene": False, "takes": 1, "characters": sum(len(words(x)) for _, x in lines)}
    said: dict[str, list[str]] = {}
    for who, line in lines:
        said.setdefault(who, []).append(words(line))
    takes = production.get("eleven_takes", 1)
    return {
        "scene": True,
        "takes": takes if takes in (1, 2, 3) else 1,
        "characters": sum(len(" ".join(texts)) for texts in said.values()),
    }


def direct(folder: Path, takes: object) -> None:
    """Before the first paid voices of a film: one take per speaker, not line by line. A film that
    is rendered or already has such voices keeps the way it was made."""
    if takes not in (None, 1, 2, 3) or isinstance(takes, bool):
        raise ValueError("Alege una, două sau trei duble.")
    path = folder / "production.json"
    raw = path.read_bytes()
    now = json.loads(raw.decode("utf-8-sig"))
    before = json.dumps(now)
    fresh = not any(_made_here(line) for _, line in spoken(now))
    if fresh and "eleven_mode" not in now and not (folder / "final.mp4").exists():
        now["eleven_mode"] = "scene"
    if takes and now.get("eleven_mode") == "scene":
        now["eleven_takes"] = takes
        used = now.get("eleven_use")
        if isinstance(used, dict):  # a take that is no longer asked for cannot be the chosen one
            now["eleven_use"] = {who: n for who, n in used.items() if n in range(1, takes + 1)}
    if json.dumps(now) != before:
        _write(path, raw, now)


def whole_takes(folder: Path, production: Any) -> dict[str, dict[str, Any]]:
    """{speaker: {"used": 2, "takes": [1, 2]}}: the takes on disk that can be heard and used."""
    if production.get("eleven_mode") != "scene":
        return {}
    used = production.get("eleven_use")
    found = {}
    for who in dict.fromkeys(who for who, _ in spoken(production)):
        made = [n for n in (1, 2, 3) if SPEAKER.fullmatch(who) and _whole(folder, who, n).is_file()]
        if made:
            found[who] = {"used": used.get(who, 1) if isinstance(used, dict) else 1, "takes": made}
    return found


def use_take(folder: Path, who: object, take: object) -> None:
    """Another take that is already made and paid for. Nothing is sent."""
    path = folder / "production.json"
    raw = path.read_bytes()
    now = json.loads(raw.decode("utf-8-sig"))
    lines, voices_of = spoken(now), choice(folder)["voices"]
    if now.get("eleven_mode") != "scene" or who not in [name for name, _ in lines]:
        raise ValueError("Filmul nu are duble pentru personajul acesta.")
    if isinstance(take, bool) or take not in (1, 2, 3) or who not in voices_of:
        raise ValueError("Alege o dublă din listă.")
    used = now.get("eleven_use")
    now["eleven_use"] = {**(used if isinstance(used, dict) else {}), str(who): take}
    try:
        names = _plan_scenes(folder, now, [x for x in lines if x[0] == who], voices_of)[0]
    except ElevenError as error:
        raise ValueError(str(error)) from error
    if not all((folder / name).is_file() for name in names):
        raise ValueError("Dubla e făcută pentru alt text sau altă voce. Fă vocile din nou.")
    for (_, line), name in zip([x for x in lines if x[0] == who], names, strict=True):
        if line.get("wav") and not _made_here(line):
            line["wav_local"] = line["wav"]
        line["wav"] = name
    _write(path, raw, now)


def _whole(folder: Path, who: str, take: int) -> Path:
    return folder / "voice" / f"dubla-{who}-{take}.wav"


def _kept(whole: Path, mark: str) -> tuple[NDArray[np.int16], Any] | None:
    """A take that was paid for but could not be cut: it is not asked for again."""
    try:
        saved = json.loads(whole.with_suffix(".json").read_text(encoding="utf-8"))
        if saved["mark"] != mark:
            return None
        with wave.open(str(whole)) as audio:
            samples = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2")
        return samples.astype(np.int16), (saved["chars"], saved["starts"], saved["ends"])
    except (OSError, ValueError, KeyError, TypeError, wave.Error, EOFError):
        return None


def _plan_scenes(
    folder: Path,
    production: dict[str, Any],
    lines: list[tuple[str, dict[str, Any]]],
    voices_of: dict[str, str],
) -> tuple[list[str], list[Any]]:
    """The file of each line, from the take that the film uses; and the takes still to be made."""
    takes, used = production.get("eleven_takes", 1), production.get("eleven_use") or {}
    if takes not in (1, 2, 3) or not isinstance(used, dict):
        raise ElevenError("eleven_takes poate fi 1, 2 sau 3; eleven_use e {personaj: dublă}.")
    names = [""] * len(lines)
    jobs = []  # (speaker, take, voice, texts, stability, files)
    for who in dict.fromkeys(who for who, _ in lines):
        if not SPEAKER.fullmatch(who):  # it becomes part of a file name
            raise ElevenError("Numele unui personaj are semne nepermise.")
        rows = [i for i, (speaker, _) in enumerate(lines) if speaker == who]
        texts = [words(lines[i][1]) for i in rows]
        stability = next((s for i in rows if (s := lines[i][1].get("stability")) is not None), None)
        if stability not in (None, 0, 0.5, 1):
            raise ElevenError("stability poate fi 0, 0.5 sau 1.")
        chosen = used.get(who, 1)
        if chosen not in range(1, takes + 1):
            raise ElevenError(f"eleven_use pentru {who}: dubla {chosen} nu există.")
        if len(" ".join(texts)) > LINE_LIMIT:
            raise ElevenError(f"Replicile lui {who} trec de {LINE_LIMIT} de caractere.")
        for take in range(1, takes + 1):
            said = f"{MODEL}\n{voices_of[who]}\n{texts}\n{stability}\n{take}"
            files = [
                "voice/eleven-" + hashlib.sha256(f"{said}\n{n}".encode()).hexdigest()[:12] + ".wav"
                for n in range(len(rows))
            ]
            if take == chosen:
                for i, name in zip(rows, files, strict=True):
                    names[i] = name
            if not all((folder / name).is_file() for name in files):
                jobs.append((who, take, voices_of[who], texts, stability, files))
    return names, jobs


def _scenes(
    folder: Path,
    production: dict[str, Any],
    lines: list[tuple[str, dict[str, Any]]],
    voices_of: dict[str, str],
    dry: bool,
) -> list[str]:
    """ "eleven_mode": "scene": one request per speaker and take, cut into lines."""
    names, jobs = _plan_scenes(folder, production, lines, voices_of)
    todo = sum(not (folder / name).is_file() for name in names)
    total = sum(len(" ".join(texts)) for _, _, _, texts, _, _ in jobs)
    print(f"{len(lines)} replici, {todo} de făcut, {total} caractere", flush=True)
    if total > FILM_LIMIT:
        raise ElevenError(f"Prea mult text: {total} de caractere, limita este {FILM_LIMIT}.")
    if dry:
        return names
    if jobs:
        asked = sorted({job[2] for job in jobs})
        if set(asked) - {v["id"] for v in voices(asked)}:
            raise ElevenError("O voce aleasă lipsește din cont sau e copia unei persoane reale.")
    costs: list[int | None] = []
    for who, take, voice, texts, stability, files in jobs:
        whole = _whole(folder, who, take)
        mark = hashlib.sha256("\n".join(files).encode()).hexdigest()
        try:
            if kept := _kept(whole, mark):
                samples, (chars, starts, ends) = kept
            else:
                text = " ".join(texts)
                samples, cost, chars, starts, ends = speak_timed(text, voice, stability)
                costs.append(cost)
                _save(whole, samples)  # before the cut: it is paid for, and can be heard whole
                times = {"mark": mark, "chars": chars, "starts": starts, "ends": ends}
                whole.with_suffix(".json").write_text(json.dumps(times), encoding="utf-8")
            pieces = cut(samples, texts, chars, starts, ends)
            cuts, marks = _cuts(samples, texts, chars, starts, ends)
        except ElevenError as error:
            raise ElevenError(f"{who}, dubla {take}: {error}") from None
        shown = [_shown(line) for speaker, line in lines if speaker == who]
        for name, piece, start, (a, b), said_words in zip(
            files, pieces, cuts, marks, shown, strict=False
        ):
            _save(folder / name, piece)
            _save_times(
                folder / name,
                said_words,
                chars[a : b + 1],
                starts[a : b + 1],
                ends[a : b + 1],
                start / RATE,
                len(piece) / RATE,
            )
            said = f"{name}: {len(piece) / RATE:.1f} s, dubla {take}"
            print(said if name in names else f"rezervă {said}", flush=True)
    print(f"{_credits(costs)}.", flush=True)
    return names


def film(folder: Path, only: list[str], dry: bool = False) -> None:
    path, chosen = folder / "production.json", choice(folder)
    if chosen["engine"] != "elevenlabs":
        raise ElevenError("Filmul are voci locale. ElevenLabs se alege din pagina filmului.")
    try:
        production = json.loads(path.read_text(encoding="utf-8-sig"))
        lines = spoken(production)
    except (OSError, ValueError, RecursionError):
        raise ElevenError("Filmul nu are un production.json corect.") from None
    speakers = list(dict.fromkeys(who for who, _ in lines))
    if unknown := [who for who in only if who not in speakers]:
        raise ElevenError(f"Nu are replici: {', '.join(unknown)}.")
    lines = [(who, line) for who, line in lines if not only or who in only]
    if missing := {who for who, _ in lines} - set(chosen["voices"]):
        raise ElevenError(f"Alege o voce pentru: {', '.join(sorted(missing))}.")
    if production.get("eleven_mode") == "scene":
        names = _scenes(folder, production, lines, chosen["voices"], dry)
        if dry:
            return print("probă: nu s-a trimis nimic")
        _point(path, lines, names, only)
        return print("Gata. Rulează Plan din nou: lungimile s-au schimbat.")
    plan: dict[str, tuple[str, str]] = {}  # file of the line: (voice, text)
    names = []
    steady: dict[str, float] = {}  # file of the line: its "stability", when it has one
    shown: dict[str, list[str]] = {}
    language = folder / "language.txt"
    timed = language.is_file() and language.read_text(encoding="utf-8").strip() == "ro"
    for who, line in lines:
        voice, text = chosen["voices"][who], words(line)
        stability = line.get("stability")
        if stability not in (None, 0, 0.5, 1):
            raise ElevenError("stability poate fi 0, 0.5 sau 1.")
        said = f"{MODEL}\n{voice}\n{text}" + ("" if stability is None else f"\n{stability}")
        mark = hashlib.sha256(said.encode()).hexdigest()[:12]
        names.append(f"voice/eleven-{mark}.wav")
        if stability is not None:
            steady[names[-1]] = float(stability)
        plan[names[-1]] = voice, text
        shown[names[-1]] = _shown(line)
    todo = {name: made for name, made in plan.items() if not (folder / name).is_file()}
    total = sum(len(text) for _, text in todo.values())
    print(f"{len(lines)} replici, {len(todo)} de făcut, {total} caractere", flush=True)
    if total > FILM_LIMIT:
        raise ElevenError(f"Prea mult text: {total} de caractere, limita este {FILM_LIMIT}.")
    if dry:
        return print("probă: nu s-a trimis nimic")
    if todo:
        asked = sorted({voice for voice, _ in todo.values()})
        if set(asked) - {v["id"] for v in voices(asked)}:
            raise ElevenError("O voce aleasă lipsește din cont sau e copia unei persoane reale.")
    costs: list[int | None] = []
    for name, (voice, text) in todo.items():
        extra = {"stability": steady[name]} if name in steady else {}
        if timed:  # same price; the word times come with the sound
            samples, cost, chars, starts, ends = speak_timed(text, voice, **extra)
            _save(folder / name, samples)
            _save_times(folder / name, shown[name], chars, starts, ends, 0, len(samples) / RATE)
        else:
            samples, cost = speak(text, voice, **extra)
            _save(folder / name, samples)
        costs.append(cost)
        print(f"{name}: {len(samples) / RATE:.1f} s, {_credits([cost])}", flush=True)
    _point(path, lines, names, only)
    print(f"Gata: {_credits(costs)}. Rulează Plan din nou: lungimile s-au schimbat.")


def _credits(costs: list[int | None]) -> str:
    known = sum(c for c in costs if c is not None)
    return f"{known} credite consumate" + (
        " (ElevenLabs nu a raportat tot)" if None in costs else ""
    )


def _point(
    path: Path, lines: list[tuple[str, dict[str, Any]]], names: list[str], only: list[str]
) -> None:
    """Reads production.json again and sets only "wav"; refuses when the lines changed meanwhile."""
    raw = path.read_bytes()
    now = json.loads(raw.decode("utf-8-sig"))
    fresh = [(who, line) for who, line in spoken(now) if not only or who in only]
    if [(who, words(line)) for who, line in fresh] != [(who, words(line)) for who, line in lines]:
        raise ElevenError("Replicile s-au schimbat între timp. Pornește din nou.")
    for (_, line), name in zip(fresh, names, strict=True):
        if line.get("wav") and not _made_here(line):
            line["wav_local"] = line["wav"]
        line["wav"] = name
    _write(path, raw, now)


def _write(path: Path, raw: bytes, now: Any) -> None:
    """Replaces the file in one step, with the line ends that it had."""
    text = json.dumps(now, ensure_ascii=False, indent=1) + ("\n" if raw.endswith(b"\n") else "")
    new = path.with_name("production.json.tmp")
    new.write_text(text, encoding="utf-8", newline="\r\n" if b"\r\n" in raw else "\n")
    os.replace(new, path)


def short_line(text: object) -> str:
    """The text of the test button, checked."""
    line = " ".join(text.split()) if isinstance(text, str) else ""
    if not line or len(line) > TEST_LIMIT or not line.isprintable():
        raise ValueError(f"Scrie o replică de cel mult {TEST_LIMIT} de caractere.")
    return line


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(prog="python -m studio.elevenlabs")
    jobs = parser.add_subparsers(dest="job", required=True)
    one = jobs.add_parser("film")
    one.add_argument("folder", type=Path)
    one.add_argument("--only", default="")
    one.add_argument("--dry-run", action="store_true")
    test = jobs.add_parser("test")
    test.add_argument("voice")
    test.add_argument("text")
    asked = parser.parse_args(argv)
    try:
        if asked.job == "film":
            film(asked.folder, [w for w in asked.only.split(",") if w], asked.dry_run)
            return
        if not voices([asked.voice]):
            raise ElevenError("Vocea lipsește din cont sau e copia unei persoane reale.")
        samples, cost = speak(short_line(asked.text), asked.voice)
        _save(SAMPLE, samples)
        print(f"Gata: {_credits([cost])}.")
    except (ElevenError, ValueError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main(sys.argv[1:])
