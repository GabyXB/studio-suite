"""The ElevenLabs adapter, against a made-up service on this computer. No real key, no real call."""

import base64
import json
import os
import threading
import wave
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import numpy as np
import pytest

from studio import elevenlabs

KEY = "made_up_key_for_tests_0123456789"
ANA, BOB, COPY = "AnaVoice000001", "BobVoice000002", "CopyOfAPerson3"
TONE = (np.sin(np.arange(24000) / 10) * 9000).astype("<i2")
SOUND = np.concatenate([np.zeros(12000, "<i2"), TONE, np.zeros(12000, "<i2")]).tobytes()


class Service(ThreadingHTTPServer):
    daemon_threads = True
    said: list[dict[str, Any]]
    problem: tuple[int, dict[str, Any], dict[str, str]] | None


class Answers(BaseHTTPRequestHandler):
    server: Service

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def answer(self, status: int, body: bytes, headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        for name, value in {"Content-Length": str(len(body)), **(headers or {})}.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length) or b"null")
        url = urlsplit(self.path)
        query = parse_qs(url.query)
        self.server.said.append({"path": url.path, "query": query, "body": body})
        if self.headers.get("xi-api-key") != KEY:
            return self.answer(401, b'{"detail": {"code": "invalid_api_key"}}')
        if self.server.problem:
            status, data, headers = self.server.problem
            return self.answer(status, json.dumps(data).encode(), headers)
        if url.path == "/v2/voices":
            rows = [(ANA, "Ana", "premade"), (BOB, "bob", "generated")]
            rows += [(COPY, "Copy", "cloned"), ("RealPerson0004", "Pro", "professional")]
            made = [
                {"voice_id": i, "name": n, "category": c, "labels": {"age": "young"}}
                for i, n, c in rows
                if i in query.get("voice_ids", [i])
            ]
            at = int(query.get("next_page_token", ["0"])[0])  # two on a page
            more = at + 2 < len(made)
            page = {"voices": made[at : at + 2], "has_more": more, "next_page_token": str(at + 2)}
            return self.answer(200, json.dumps(page).encode())
        if url.path == "/v1/user/subscription":
            plan = {"tier": "free", "character_count": 40, "character_limit": 10000}
            return self.answer(200, json.dumps(plan).encode())
        if url.path.endswith("/with-timestamps"):  # 0.1 s for each character, tags too
            text = body["text"]
            times = {
                "characters": list(text),
                "character_start_times_seconds": [i / 10 for i in range(len(text))],
                "character_end_times_seconds": [(i + 1) / 10 for i in range(len(text))],
            }
            tone = np.resize(TONE, 2400 * len(text)).tobytes()
            sound = base64.b64encode(tone).decode()
            answer = json.dumps({"audio_base64": sound, "alignment": times}).encode()
            return self.answer(200, answer, {"character-cost": str(len(text))})
        self.answer(200, SOUND, {"character-cost": str(len(body["text"]))})

    do_POST = do_GET


@pytest.fixture
def service(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Service]:
    s = Service(("127.0.0.1", 0), Answers)
    s.said, s.problem = [], None
    threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setattr(elevenlabs, "API", f"http://127.0.0.1:{s.server_port}")
    monkeypatch.setattr(elevenlabs, "KEY_FILE", tmp_path / "profile" / "elevenlabs.key")
    elevenlabs.save_key(KEY)
    yield s
    s.shutdown()
    s.server_close()


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    made = tmp_path / "videos" / "goat"
    made.mkdir(parents=True)
    lines = [
        {"who": "ana", "text": "Hello *there*."},
        {"who": "bob", "text": "No.", "say": "Nooo.", "eleven": "[angry] No!"},
    ]
    shots = [{"id": "01", "lines": lines}, {"id": "02", "lines": [{"who": "ana", "text": "Bye."}]}]
    text = json.dumps({"title": "Goat", "shots": shots}, indent=1) + "\n"
    (made / "production.json").write_text(text, encoding="utf-8")
    return made


def pick(folder: Path) -> None:
    elevenlabs.choose(folder, "elevenlabs", {"ana": ANA, "bob": BOB}, ["ana", "bob"])


def calls(service: Service) -> list[dict[str, Any]]:
    return [s for s in service.said if s["path"].startswith("/v1/text-to-speech/")]


# ---- the key ----


def test_key_is_kept_outside_and_unreadable(service: Service) -> None:
    kept = elevenlabs.KEY_FILE.read_bytes()
    if os.name == "nt":
        assert KEY.encode() not in kept
    assert elevenlabs._key() == KEY and elevenlabs.has_key()
    elevenlabs.forget_key()
    elevenlabs.forget_key()
    assert not elevenlabs.has_key()
    with pytest.raises(elevenlabs.ElevenError, match="Nu există cheia"):
        elevenlabs.account()


def test_real_place_of_the_key() -> None:
    root = Path(__file__).resolve().parents[1]
    assert not elevenlabs.KEY_FILE.resolve().is_relative_to(root)


@pytest.mark.parametrize("bad", ["", "short", "a" * 30 + "\nX: 1", "ș" * 30, None, 5, "a b" * 10])
def test_bad_key_is_refused_without_repeating_it(service: Service, bad: object) -> None:
    with pytest.raises(ValueError) as error:
        elevenlabs.save_key(bad)
    assert not isinstance(bad, str) or len(bad) < 5 or bad not in str(error.value)
    assert elevenlabs._key() == KEY  # the old one stays


# ---- the service ----


def test_copies_of_people_are_not_listed(service: Service) -> None:
    listed = elevenlabs.voices()
    assert [v["name"] for v in listed] == ["Ana", "bob"] and listed[0]["about"] == "young"
    assert elevenlabs.voices([COPY]) == []
    assert elevenlabs.account() == {"tier": "free", "used": 40, "limit": 10000}


@pytest.mark.parametrize(
    ("status", "detail", "message"),
    [
        (401, {"code": "invalid_api_key"}, "nu recunoaște cheia"),
        (403, {"code": "insufficient_permissions"}, "drepturile necesare"),
        (402, {"code": "insufficient_credits"}, "destule credite"),
        (401, {"status": "quota_exceeded"}, "destule credite"),  # the older shape
        (429, {"code": "new_code"}, "peste un minut"),
        (500, "text", "eroarea 500"),
        (422, [{"msg": KEY}], "eroarea 422"),
    ],
)
def test_errors_are_ours(service: Service, status: int, detail: object, message: str) -> None:
    if isinstance(detail, dict):
        detail = {**detail, "message": f"your key {KEY}"}
    service.problem = status, {"detail": detail}, {}
    with pytest.raises(elevenlabs.ElevenError, match=message) as error:
        elevenlabs.speak("Hi.", ANA)
    assert KEY not in str(error.value)


def test_redirect_does_not_carry_the_key(service: Service) -> None:
    service.problem = 302, {}, {"Location": f"{elevenlabs.API}/elsewhere"}
    with pytest.raises(elevenlabs.ElevenError):
        elevenlabs.account()
    assert [s["path"] for s in service.said] == ["/v1/user/subscription"]


def test_no_service(service: Service, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(elevenlabs, "API", "http://127.0.0.1:9")
    with pytest.raises(elevenlabs.ElevenError, match="nu răspunde"):
        elevenlabs.account()


def test_silence_around_the_words_is_cut(service: Service) -> None:
    samples, cost = elevenlabs.speak("Hello.", ANA)
    assert 24000 <= len(samples) <= 26100 and cost == 6
    said = calls(service)[0]
    assert said["body"] == {"text": "Hello.", "model_id": "eleven_v3"}
    assert said["query"] == {"output_format": ["pcm_24000"]}


# ---- a film ----


def test_local_unless_chosen(service: Service, folder: Path) -> None:
    before = (folder / "production.json").read_bytes()
    for text in (None, "{", "[]", '{"engine": "elevenlabs"}', '{"engine": "x", "voices": {}}'):
        if text is not None:
            (folder / elevenlabs.CHOICE).write_text(text)
        assert elevenlabs.choice(folder)["engine"] == "local"
        with pytest.raises(elevenlabs.ElevenError, match="voci locale"):
            elevenlabs.film(folder, [])
    assert (folder / "production.json").read_bytes() == before and not service.said


def test_film(service: Service, folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    pick(folder)
    elevenlabs.main(["film", str(folder), "--dry-run"])
    assert "3 replici, 3 de făcut" in capsys.readouterr().out and not service.said
    elevenlabs.main(["film", str(folder)])
    out = capsys.readouterr().out
    assert "27 credite consumate" in out and KEY not in out
    assert [c["body"]["text"] for c in calls(service)] == ["Hello there.", "[angry] No!", "Bye."]
    data = json.loads((folder / "production.json").read_text(encoding="utf-8"))
    names = [line["wav"] for shot in data["shots"] for line in shot["lines"]]
    assert len(set(names)) == 3 and data["title"] == "Goat"
    with wave.open(str(folder / names[0])) as sound:
        assert (sound.getframerate(), sound.getnchannels(), sound.getsampwidth()) == (24000, 1, 2)
    # again: nothing is paid twice; a changed line is made alone
    elevenlabs.film(folder, [])
    assert len(calls(service)) == 3
    data["shots"][1]["lines"][0]["text"] = "Goodbye."
    (folder / "production.json").write_text(json.dumps(data), encoding="utf-8")
    elevenlabs.film(folder, ["ana"])
    assert [c["body"]["text"] for c in calls(service)][3:] == ["Goodbye."]


def test_film_refused(service: Service, folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    before = (folder / "production.json").read_bytes()
    speakers = ["ana", "bob"]
    for voices in ({"ana": ANA}, {"ana": ANA, "bob": "../x"}, {"ana": ANA, "bob": BOB, "c": BOB}):
        with pytest.raises(ValueError):
            elevenlabs.choose(folder, "elevenlabs", voices, speakers)
    elevenlabs.choose(folder, "elevenlabs", {"ana": ANA, "bob": COPY}, speakers)
    with pytest.raises(elevenlabs.ElevenError, match="persoane reale"):
        elevenlabs.film(folder, [])
    pick(folder)
    with pytest.raises(elevenlabs.ElevenError, match="Nu are replici"):
        elevenlabs.film(folder, ["zed"])
    monkeypatch.setattr(elevenlabs, "FILM_LIMIT", 5)
    with pytest.raises(elevenlabs.ElevenError, match="Prea mult text"):
        elevenlabs.film(folder, [])
    assert not calls(service) and (folder / "production.json").read_bytes() == before


def test_failure_keeps_what_was_paid(service: Service, folder: Path) -> None:
    pick(folder)
    before = (folder / "production.json").read_bytes()
    real, count = elevenlabs.speak, 0

    def breaks(text: str, voice: str) -> Any:
        nonlocal count
        count += 1
        if count == 2:
            raise elevenlabs.ElevenError("gata")
        return real(text, voice)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(elevenlabs, "speak", breaks)
        with pytest.raises(SystemExit, match="gata"):
            elevenlabs.main(["film", str(folder)])
    assert (folder / "production.json").read_bytes() == before
    elevenlabs.film(folder, [])
    assert len(calls(service)) == 3


def test_sample(service: Service, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    elevenlabs.main(["test", ANA, "Hello."])
    assert (tmp_path / elevenlabs.SAMPLE).is_file()
    for voice, text in ((COPY, "Hello."), (ANA, "x" * 151), (ANA, " "), ("a/../b", "Hello.")):
        with pytest.raises(SystemExit):
            elevenlabs.main(["test", voice, text])
    assert len(calls(service)) == 1


def test_back_to_the_local_voices(service: Service, folder: Path) -> None:
    path = folder / "production.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["shots"][0]["lines"][0]["wav"] = "voice/01-1.wav"
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    pick(folder)
    elevenlabs.film(folder, [])
    elevenlabs.film(folder, [])  # twice: the first local voice is still known
    elevenlabs.choose(folder, "local", {"ana": ANA}, ["ana", "bob"])
    assert json.loads(path.read_text(encoding="utf-8")) == data


def test_accent_and_languages_of_a_voice(monkeypatch: pytest.MonkeyPatch) -> None:
    labels = {"accent": "american", "age": "young", "language": "en"}
    checked = [{"language": "ro", "accent": "standard"}, {"language": None}, "x"]
    rows = [
        {"voice_id": ANA, "category": "premade", "labels": labels, "verified_languages": checked},
        {"voice_id": BOB, "category": "premade", "labels": None, "verified_languages": None},
    ]
    monkeypatch.setattr(elevenlabs, "_json", lambda path: {"voices": rows})
    first, second = elevenlabs.voices()
    assert (first["accent"], first["languages"], first["about"]) == (
        "american",
        ["en", "ro"],
        "young",
    )
    assert (second["accent"], second["languages"]) == ("", [])


def test_scene_is_one_request_per_speaker_cut_into_lines(service: Service, folder: Path) -> None:
    path = folder / "production.json"
    made = json.loads(path.read_text(encoding="utf-8"))
    made["eleven_mode"], made["eleven_takes"], made["eleven_use"] = "scene", 2, {"ana": 2}
    lines = [
        {"who": "ana", "text": "Where is it?"},
        {"who": "bob", "text": "Gone."},
        {"who": "ana", "text": "Gone?", "eleven": "[sighs] Gone?"},
    ]
    made["shots"] = [{"id": "01", "lines": lines}]
    path.write_text(json.dumps(made), encoding="utf-8")
    elevenlabs.choose(folder, "elevenlabs", {"ana": ANA, "bob": BOB}, ["ana", "bob"])
    elevenlabs.film(folder, [])
    sent = [c["body"]["text"] for c in service.said if c["path"].endswith("/with-timestamps")]
    assert sent == ["Where is it? [sighs] Gone?"] * 2 + ["Gone."] * 2
    now = json.loads(path.read_text(encoding="utf-8"))["shots"][0]["lines"]
    seconds = []
    for line in now:
        with wave.open(str(folder / line["wav"])) as audio:
            seconds.append(audio.getnframes() / audio.getframerate())
    # "Where is it?" ends at 1.2 s; the cut is 0.15 s later, before the sigh
    assert seconds == pytest.approx([1.35, 0.5, 2.6 - 1.35], abs=0.06)
    assert (folder / "voice" / "dubla-ana-1.wav").is_file()
    for line, seconds_of_line in zip(now, seconds, strict=True):
        timed = json.loads((folder / line["wav"]).with_suffix(".json").read_text(encoding="utf-8"))
        assert [x["w"] for x in timed] == line["text"].split()  # the [sighs] is not a word
        assert all(0 <= x["s"] <= x["e"] <= seconds_of_line + 0.001 for x in timed)
    before = len(service.said)
    elevenlabs.film(folder, [])
    assert len(service.said) == before  # nothing is paid for twice


def test_scene_refuses_text_that_came_back_different() -> None:
    sound = np.resize(TONE, 24000)
    with pytest.raises(elevenlabs.ElevenError):
        elevenlabs.cut(sound, ["Where?"], list("There?"), [0.0] * 6, [1.0] * 6)


def scene(folder: Path, **more: Any) -> Path:
    path = folder / "production.json"
    lines = [{"who": "ana", "text": "Where is it?"}, {"who": "ana", "text": "Gone?"}]
    made = {"shots": [{"id": "01", "lines": lines}], "eleven_mode": "scene", **more}
    path.write_text(json.dumps(made), encoding="utf-8")
    elevenlabs.choose(folder, "elevenlabs", {"ana": ANA}, ["ana"])
    return path


def test_bill_counts_every_take(folder: Path) -> None:
    said = json.loads(scene(folder, eleven_takes=3).read_text(encoding="utf-8"))
    assert elevenlabs.bill(said) == {"scene": True, "takes": 3, "characters": 18}


def test_another_take_costs_nothing(service: Service, folder: Path) -> None:
    path = scene(folder, eleven_takes=2)
    elevenlabs.film(folder, [])
    said = json.loads(path.read_text(encoding="utf-8"))
    assert elevenlabs.whole_takes(folder, said) == {"ana": {"used": 1, "takes": [1, 2]}}
    before, asked = said["shots"][0]["lines"][0]["wav"], len(service.said)
    elevenlabs.use_take(folder, "ana", 2)
    now = json.loads(path.read_text(encoding="utf-8"))
    after = now["shots"][0]["lines"][0]["wav"]
    assert now["eleven_use"] == {"ana": 2} and after != before and (folder / after).is_file()
    assert len(service.said) == asked
    for who, take in (("ana", 3), ("bob", 1), ("ana", True), (["ana"], 1)):
        with pytest.raises(ValueError):
            elevenlabs.use_take(folder, who, take)
    now["shots"][0]["lines"][0]["text"] = "Where is that?"
    path.write_text(json.dumps(now), encoding="utf-8")
    with pytest.raises(ValueError, match="alt text"):
        elevenlabs.use_take(folder, "ana", 1)


def test_take_that_cannot_be_cut_is_paid_once(
    service: Service, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scene(folder)
    real = elevenlabs.cut

    def fails(*_: object) -> None:
        raise elevenlabs.ElevenError("Nu pot tăia.")

    monkeypatch.setattr(elevenlabs, "cut", fails)
    with pytest.raises(elevenlabs.ElevenError, match="ana, dubla 1: Nu pot"):
        elevenlabs.film(folder, [])
    timed = [c for c in service.said if c["path"].endswith("/with-timestamps")]
    monkeypatch.setattr(elevenlabs, "cut", real)
    elevenlabs.film(folder, [])
    assert [c for c in service.said if c["path"].endswith("/with-timestamps")] == timed


def test_new_film_gets_one_take_per_speaker(service: Service, folder: Path) -> None:
    def mode() -> tuple[object, object]:
        now = json.loads((folder / "production.json").read_text(encoding="utf-8"))
        return now.get("eleven_mode"), now.get("eleven_takes")

    pick(folder)
    (folder / "final.mp4").write_bytes(b"x")
    elevenlabs.direct(folder, 2)
    assert mode() == (None, None)  # a finished film keeps the way it was made
    (folder / "final.mp4").unlink()
    elevenlabs.direct(folder, 2)
    assert mode() == ("scene", 2)
    for bad in (0, 4, True, "2"):
        with pytest.raises(ValueError):
            elevenlabs.direct(folder, bad)


def test_name_that_is_a_path_makes_no_file(service: Service, folder: Path) -> None:
    lines = [{"who": "x/../../y", "text": "Hi."}]
    made = {"shots": [{"id": "01", "lines": lines}], "eleven_mode": "scene"}
    (folder / "production.json").write_text(json.dumps(made), encoding="utf-8")
    elevenlabs.choose(folder, "elevenlabs", {"x/../../y": ANA}, ["x/../../y"])
    with pytest.raises(elevenlabs.ElevenError, match="semne"):
        elevenlabs.film(folder, [])
