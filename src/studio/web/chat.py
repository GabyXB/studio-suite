"""The conversations of the panel. Each one talks to its own Claude Code process (chat_setup.py).

A process starts with the first message, stays open between messages and is closed after a quiet
time or when another conversation needs its place; the next message continues the same session with
--resume. What the page shows is kept in <data>/<id>/: meta.json and events.jsonl. Only sessions
started here are known: nothing lists or reads the user's other Claude Code sessions.
"""

import base64
import binascii
import json
import os
import re
import shutil
import subprocess
import threading
import time
import uuid
from collections import deque
from collections.abc import Callable, Generator
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import chat_guard, chat_setup, films
from .chat_events import Translator
from .chat_studio import TOOL, Runner, described, kill_tree

if TYPE_CHECKING:
    from .server import Jobs

Command = Callable[[Path, Path, str, str | None], list[str]]
ID = re.compile(r"[0-9a-f]{32}")
MAX_OPEN = 2
MAX_LISTED = 200
MAX_WAITING = 10  # messages sent while Claude works
MAX_TEXT = 20_000
MAX_IMAGES = 6
MAX_IMAGE = 5 * 1024 * 1024  # bytes, each
MAX_LINE = 32 * 1024 * 1024  # one line of the CLI
MAX_FILE = 4 * 1024 * 1024  # events of one conversation, on disk and in memory
QUIET = 15 * 60.0  # seconds until an unused process is closed
STOP_WAIT = 10.0  # seconds until an unanswered Stop ends the process
SIGNATURES = {
    "image/png": b"\x89PNG\r\n\x1a\n",
    "image/jpeg": b"\xff\xd8\xff",
    "image/gif": b"GIF8",
    "image/webp": b"RIFF",
}


class ChatError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


def _write(path: Path, text: str) -> None:
    new = path.with_name(path.name + ".new")
    new.write_text(text, encoding="utf-8")
    for left in range(20, -1, -1):
        try:
            return os.replace(new, path)
        except PermissionError:  # Windows, while another program looks at the old file
            if not left:
                raise
            time.sleep(0.05)


def _images(given: object) -> tuple[list[dict[str, Any]], list[str]]:
    """[{"name", "type", "data": base64}] -> (blocks for Claude, names for the page)."""
    if not isinstance(given, list) or len(given) > MAX_IMAGES:
        raise ChatError(400, f"Cel mult {MAX_IMAGES} imagini la un mesaj.")
    blocks, names = [], []
    for image in given:
        kind, data = (image.get("type"), image.get("data")) if isinstance(image, dict) else ("", "")
        if kind not in SIGNATURES or not isinstance(data, str):
            raise ChatError(400, "Imaginile pot fi PNG, JPEG, WebP sau GIF.")
        if len(data) > MAX_IMAGE * 4 // 3 + 4:
            raise ChatError(413, f"O imagine are peste {MAX_IMAGE >> 20} MB.")
        try:
            raw = base64.b64decode(data, validate=True)
        except (binascii.Error, ValueError) as error:
            raise ChatError(400, "O imagine nu a ajuns întreagă.") from error
        if not raw.startswith(SIGNATURES[kind]) or (kind == "image/webp" and raw[8:12] != b"WEBP"):
            raise ChatError(400, "Un fișier nu este imaginea care spune că este.")
        source = {"type": "base64", "media_type": kind, "data": data}
        blocks.append({"type": "image", "source": source})
        names.append(str(image.get("name") or "imagine")[:80])
    return blocks, names


@dataclass
class Conversation:
    folder: Path
    title: str = ""
    model: str = chat_setup.DEFAULT_MODEL
    session: str | None = None
    created: float = 0.0
    updated: float = 0.0
    child: "Child | None" = None
    busy: bool = False
    waiting: int = 0
    stopped: bool = False
    seq: int = 0
    size: int = 0
    watchers: int = 0
    events: list[dict[str, Any]] | None = None
    live: dict[str, dict[str, Any]] = field(default_factory=dict)
    changed: threading.Condition = field(default_factory=threading.Condition)

    @property
    def id(self) -> str:
        return self.folder.name

    @classmethod
    def read(cls, folder: Path) -> "Conversation | None":
        try:
            saved = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
            model = (
                saved["model"] if saved["model"] in chat_setup.MODELS else chat_setup.DEFAULT_MODEL
            )
            return cls(
                folder,
                str(saved["title"]),
                model,
                saved["session"] and str(saved["session"]),
                float(saved["created"]),
                float(saved["updated"]),
            )
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def save(self) -> None:
        keys = ("title", "model", "session", "created", "updated")
        try:
            _write(self.folder / "meta.json", json.dumps({k: getattr(self, k) for k in keys}))
        except OSError:
            pass  # a full disk must not stop the conversation; the next save tries again

    def info(self) -> dict[str, Any]:
        keys = ("id", "title", "model", "created", "updated", "busy")
        return {**{k: getattr(self, k) for k in keys}, "open": self.child is not None}

    def load(self) -> list[dict[str, Any]]:
        """The kept events; call it with `changed` held."""
        if self.events is not None:
            return self.events
        self.events = []
        try:
            lines = (self.folder / "events.jsonl").read_bytes().splitlines()
        except OSError:
            lines = []
        for line in lines:
            try:
                event = json.loads(line)
                self.seq = max(self.seq, int(event["seq"]))
            except (ValueError, KeyError, TypeError):
                continue  # a line cut by a power loss
            self.events.append(event)
            self.size += len(line) + 1
        last = next((e for e in reversed(self.events) if e["type"] in ("turn", "user")), None)
        if last and last.get("state") != "finished" and not self.busy:
            lost = "Panoul s-a închis înainte de sfârșitul răspunsului."
            self.add(
                {"type": "turn", "state": "finished", "ok": False, "stopped": False, "error": lost}
            )
        return self.events

    def add(self, event: dict[str, Any]) -> None:
        with self.changed:
            events = self.load()
            self.seq += 1
            event = {"seq": self.seq, "time": round(time.time(), 2), **event}
            events.append(event)
            line = json.dumps(event, ensure_ascii=False, default=str).encode() + b"\n"
            self.size += len(line)
            path = self.folder / "events.jsonl"
            try:
                if self.size > MAX_FILE:  # keep the newest half
                    self._shorten(events)
                    text = "".join(
                        json.dumps(e, ensure_ascii=False, default=str) + "\n" for e in events
                    )
                    self.size = len(text.encode())
                    _write(path, text)
                else:
                    with path.open("ab") as file:
                        file.write(line)
            except OSError:
                pass  # a full disk must not stop the conversation
            self.changed.notify_all()

    @staticmethod
    def _shorten(events: list[dict[str, Any]]) -> None:
        left, keep = MAX_FILE // 2, 0
        for event in reversed(events):
            left -= len(json.dumps(event, ensure_ascii=False, default=str).encode()) + 1
            if left < 0 and keep:
                break
            keep += 1
        del events[:-keep]


class Child:
    """One running CLI process. The reader thread answers its questions and feeds the translator."""

    def __init__(self, chats: "Chats", talk: Conversation, args: list[str]) -> None:
        self.chats, self.talk = chats, talk
        self.used = time.monotonic()
        self.closing = False
        self.states = False  # the CLI sends session_state_changed
        self.failure = ""  # why the last answer failed
        self.noise: deque[str] = deque(maxlen=8)
        self.calls: dict[str, threading.Event] = {}  # control request or MCP id -> cancel
        self.stopper: threading.Timer | None = None
        self._out: deque[bytes] = deque()
        self._ready = threading.Condition()
        self.translate = Translator(chats.root, talk.add)
        talk.live = self.translate.live
        self.process = subprocess.Popen(
            args,
            cwd=chats.root,
            env=chat_setup.environment(),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        hook = {"matcher": None, "hookCallbackIds": ["guard"], "timeout": 60}
        self.ask({"subtype": "initialize", "hooks": {"PreToolUse": [hook]}})
        threading.Thread(target=self._writer, daemon=True).start()
        threading.Thread(target=self._reader, daemon=True).start()

    # ---- to the CLI ----
    def send(self, data: dict[str, Any]) -> None:
        """Never blocks: a CLI that stopped reading must not hold the page's request."""
        with self._ready:
            self._out.append(json.dumps(data, ensure_ascii=False).encode() + b"\n")
            self._ready.notify()

    def ask(self, request: dict[str, Any]) -> None:
        self.send({"type": "control_request", "request_id": uuid.uuid4().hex, "request": request})

    def _writer(self) -> None:
        assert self.process.stdin
        try:
            while True:
                with self._ready:
                    self._ready.wait_for(lambda: self._out or self.closing, timeout=60)
                    line = self._out.popleft() if self._out else None
                if line:
                    self.process.stdin.write(line)
                    self.process.stdin.flush()
                elif self.closing or self.process.poll() is not None:
                    break
            self.process.stdin.close()
        except (OSError, ValueError):
            pass  # the process ended; the reader tells the page

    def close(self) -> None:
        """Lets the CLI finish by itself; ends it if it does not."""
        with self._ready:
            self.closing = True
            self._ready.notify()
        self.cancel_calls()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            kill_tree(self.process)

    def cancel_calls(self) -> None:
        for cancel in list(self.calls.values()):
            cancel.set()

    # ---- from the CLI ----
    def _reader(self) -> None:
        assert self.process.stdout
        while line := self.process.stdout.readline(MAX_LINE):
            if len(line) >= MAX_LINE and not line.endswith(b"\n"):
                while (rest := self.process.stdout.readline(MAX_LINE)) and not rest.endswith(b"\n"):
                    pass
                continue
            try:
                event = json.loads(line)
            except (ValueError, RecursionError):
                event = None
            if not isinstance(event, dict):
                if text := line.decode("utf-8", "replace").strip():
                    self.noise.append(text[:500])
                continue
            try:
                self._event(event)
            except Exception as error:  # an unknown shape is skipped, the stream goes on
                self.noise.append(f"{type(error).__name__}: {error}"[:500])
        self.process.wait()
        self.cancel_calls()
        self.chats.gone(self)

    def _event(self, event: dict[str, Any]) -> None:
        kind, sub = event.get("type"), event.get("subtype")
        self.used = time.monotonic()
        if kind == "control_request":
            self._question(str(event.get("request_id")), event.get("request") or {})
        elif kind == "control_cancel_request":
            if cancel := self.calls.get(str(event.get("request_id"))):
                cancel.set()
        elif kind == "system" and sub == "init":
            self.chats.session(self.talk, str(event["session_id"]))
        elif kind == "system" and sub == "session_state_changed":
            self.states = True
            if event.get("state") == "running":
                self.chats.started(self)
            elif event.get("state") == "idle":
                self.chats.finished(self)
        elif kind == "result":
            self.failure = "" if event.get("subtype") == "success" else str(event.get("subtype"))
            if event.get("is_error"):
                self.failure = str(event.get("result") or self.failure or "Eroare necunoscută.")
            if not self.states:
                self.chats.finished(self)
        else:
            with self.talk.changed:
                self.translate.feed(event)
                self.talk.changed.notify_all()

    def _question(self, request_id: str, request: dict[str, Any]) -> None:
        kind = request.get("subtype")
        if kind == "hook_callback":
            self._answer(request_id, self._guard(request.get("input") or {}))
        elif kind == "mcp_message":
            self._mcp(request_id, request.get("message") or {})
        elif kind == "can_use_tool":
            self._answer(request_id, {"behavior": "deny", "message": "Nu e permis din chat."})
        else:
            error = {"subtype": "error", "request_id": request_id, "error": "not supported"}
            self.send({"type": "control_response", "response": error})

    def _answer(self, request_id: str, response: dict[str, Any]) -> None:
        body = {"subtype": "success", "request_id": request_id, "response": response}
        self.send({"type": "control_response", "response": body})

    def _guard(self, given: dict[str, Any]) -> dict[str, Any]:
        tool, step = str(given.get("tool_name")), given.get("tool_use_id")
        try:
            transcript = given.get("transcript_path")
            results = Path(transcript).with_suffix("") / "tool-results" if transcript else None
            asked = given.get("tool_input")
            chat_guard.check(
                self.chats.root, tool, asked if isinstance(asked, dict) else {}, results
            )
            return {}  # not "allow": the CLI's own rules still have their say
        except chat_guard.Denied as denied:
            reason = str(denied)
        except Exception as error:
            reason = f"Pasul nu a putut fi verificat ({type(error).__name__})."
        with self.talk.changed:
            self.translate.denied(step, tool, reason)
        decision = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
        return {"hookSpecificOutput": decision}

    def _mcp(self, request_id: str, message: dict[str, Any]) -> None:
        method, params = message.get("method"), message.get("params") or {}
        result: dict[str, Any] = {}
        if method == "initialize":
            result = {
                "protocolVersion": params.get("protocolVersion"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "studio", "version": "1"},
            }
        elif method == "tools/list":
            result = {"tools": [described(self.chats.root)]}
        elif method == "tools/call":
            cancel = threading.Event()
            self.calls[request_id] = self.calls[f"mcp:{message.get('id')}"] = cancel
            work = threading.Thread(
                target=self._studio, args=(request_id, message, cancel), daemon=True
            )
            work.start()
            return
        elif method == "notifications/cancelled":
            if call := self.calls.get(f"mcp:{params.get('requestId')}"):
                call.set()
        self._mcp_answer(request_id, message, result)

    def _mcp_answer(self, request_id: str, message: dict[str, Any], result: dict[str, Any]) -> None:
        reply = {"jsonrpc": "2.0", "id": message.get("id"), "result": result}
        self._answer(request_id, {"mcp_response": reply})

    def _studio(self, request_id: str, message: dict[str, Any], cancel: threading.Event) -> None:
        params = message.get("params") or {}
        step = (params.get("_meta") or {}).get("claudecode/toolUseId")

        def tell(state: str) -> None:
            self.talk.add({"type": "job", "id": step, "state": state})

        try:
            if params.get("name") != TOOL["name"]:
                text, ok = "Unknown tool.", False
            else:
                text, ok = self.chats.runner.run(params.get("arguments"), cancel, tell)
        except Exception as error:
            text, ok = f"Comanda nu a mers: {type(error).__name__}: {error}", False
        self.used = time.monotonic()
        self.calls.pop(request_id, None)
        self.calls.pop(f"mcp:{message.get('id')}", None)
        result = {"content": [{"type": "text", "text": text}], "isError": not ok}
        self._mcp_answer(request_id, message, result)


class Chats:
    def __init__(
        self,
        root: Path,
        jobs: "Jobs",
        data: Path | None = None,
        command: Command = chat_setup.command,
    ) -> None:
        self.root = root.resolve()
        # ".*_cache/" is in .gitignore, and the chat writes only in videos/
        self.data = data or self.root / ".studio_cache" / "chat"
        self.command, self.runner = command, Runner(self.root, jobs)
        self.lock = threading.RLock()
        self.talks: dict[str, Conversation] = {}
        self.closed = threading.Event()
        folders = self.data.iterdir() if self.data.is_dir() else iter(())
        for folder in folders:
            if ID.fullmatch(folder.name) and (talk := Conversation.read(folder)):
                self.talks[talk.id] = talk
        threading.Thread(target=self._tidy, daemon=True).start()

    # ---- what the page asks for ----
    def options(self) -> dict[str, Any]:
        """Fixed lists for the page: models and what works after "/"."""
        models = [{"id": k, "name": v} for k, v in chat_setup.MODELS.items()]
        commands = [*chat_guard.skills(self.root), *chat_setup.COMMANDS]
        return {"models": models, "model": chat_setup.DEFAULT_MODEL, "commands": commands}

    def list(self) -> list[dict[str, Any]]:
        with self.lock:
            talks = sorted(self.talks.values(), key=lambda t: t.updated, reverse=True)
            return [t.info() for t in talks[:MAX_LISTED]]

    def get(self, talk_id: object) -> Conversation:
        with self.lock:
            talk = self.talks.get(talk_id) if isinstance(talk_id, str) else None
        if not talk:
            raise ChatError(404, "Nu există conversația.")
        return talk

    def create(self, model: object = None) -> dict[str, Any]:
        now = time.time()
        talk = Conversation(
            self.data / uuid.uuid4().hex, "Conversație nouă", created=now, updated=now
        )
        talk.model = self._model(model or chat_setup.DEFAULT_MODEL)
        talk.folder.mkdir(parents=True)
        talk.save()
        with self.lock:
            self.talks[talk.id] = talk
        return talk.info()

    def discard(self, talk_id: str) -> None:
        """Forgets a conversation in which nothing was said."""
        with self.lock:
            talk = self.talks.get(talk_id)
            if talk is None or talk.child or (talk.folder / "events.jsonl").exists():
                return
            del self.talks[talk_id]
        shutil.rmtree(talk.folder, ignore_errors=True)

    def delete(self, talk_id: object) -> dict[str, Any]:
        """Removes a conversation from the panel, with its history here. Films stay as they are."""
        talk = self.get(talk_id)
        with self.lock:
            if talk.busy:
                raise ChatError(409, "Claude lucrează în conversația aceasta. Oprește-l întâi.")
            if talk.child:
                self._drop(talk.child)
            self.talks.pop(talk.id, None)
        with talk.changed:
            talk.changed.notify_all()
        shutil.rmtree(talk.folder, ignore_errors=True)
        return {"deleted": talk.id}

    def rename(self, talk_id: object, title: object) -> dict[str, Any]:
        talk = self.get(talk_id)
        text = " ".join(title.split()) if isinstance(title, str) else ""
        if not text or len(text) > 100:
            raise ChatError(400, "Numele are între 1 și 100 de caractere.")
        with self.lock:
            talk.title = text
            talk.save()
        return talk.info()

    @staticmethod
    def _model(model: object) -> str:
        if not isinstance(model, str) or model not in chat_setup.MODELS:
            raise ChatError(400, f"Modele: {', '.join(chat_setup.MODELS)}.")
        return model

    def set_model(self, talk_id: object, model: object) -> dict[str, Any]:
        talk, name = self.get(talk_id), self._model(model)
        with self.lock:
            talk.model = name
            talk.save()
            if talk.child:
                talk.child.ask({"subtype": "set_model", "model": name})
        return talk.info()

    def send(
        self, talk_id: object, text: object, images: object = (), film: object = None
    ) -> dict[str, Any]:
        talk = self.get(talk_id)
        words = text.strip() if isinstance(text, str) else ""
        pictures, names = _images(list(images) if isinstance(images, (list, tuple)) else images)
        if not words and not pictures:
            raise ChatError(400, "Scrie un mesaj.")
        if len(words) > MAX_TEXT:
            raise ChatError(413, f"Mesajul are peste {MAX_TEXT} de caractere.")
        self._slash(words)
        open_film = self._film(film)
        about = f"videos/{open_film}/" if open_film else "none"
        blocks = [{"type": "text", "text": f"[Panel: open film: {about}]"}, *pictures]
        if words:
            # The CLI attaches any file named with "@", from the whole computer and without asking
            # the guard. An invisible character after "@" stops that; Claude can still use Read.
            blocks.append({"type": "text", "text": words.replace("@", "@\u2060")})
        with talk.changed:
            talk.load()
        with self.lock:
            if self.closed.is_set():
                raise ChatError(503, "Panoul se închide.")
            if talk.waiting >= MAX_WAITING:
                raise ChatError(429, "Sunt deja prea multe mesaje în așteptare.")
            child = talk.child or self._open(talk)
            child.used = time.monotonic()
            if not talk.busy:
                talk.stopped = False
            talk.busy, talk.updated = True, time.time()
            talk.waiting += 1
            if talk.title == "Conversație nouă" and words:
                talk.title = " ".join(words.split())[:60]
            talk.save()
            message_id = str(uuid.uuid4())
            talk.add(
                {
                    "type": "user",
                    "id": message_id,
                    "text": words,
                    "images": names,
                    "film": open_film,
                }
            )
            child.send(
                {
                    "type": "user",
                    "uuid": message_id,
                    "message": {"role": "user", "content": blocks},
                    "parent_tool_use_id": None,
                    "session_id": "",
                }
            )
        return talk.info()

    def _slash(self, words: str) -> None:
        """The CLI obeys "/name" itself, without the guard, so only known names may pass."""
        name = words.split(None, 1)[0][1:] if words.startswith("/") else None
        if name is not None and name not in self.options()["commands"]:
            raise ChatError(400, f"/{name[:60]} nu merge în chatul din panou.")

    def _film(self, film: object) -> str | None:
        if film in (None, ""):
            return None
        names = [f.name for f in films.folders(self.root) if chat_guard.NAME.fullmatch(f.name)]
        if film not in names:
            raise ChatError(400, "Film necunoscut.")
        return str(film)

    def stop(self, talk_id: object) -> dict[str, Any]:
        """Ends the turn, with its studio job and the waiting messages; the session stays."""
        talk = self.get(talk_id)
        with self.lock:
            child = talk.child
            if child and talk.busy and not talk.stopped:
                talk.stopped = True
                child.ask({"subtype": "interrupt", "cancel_queued": True})
                child.cancel_calls()
                child.stopper = threading.Timer(STOP_WAIT, self._force, (child,))
                child.stopper.daemon = True
                child.stopper.start()
        return talk.info()

    def _force(self, child: Child) -> None:
        if child.talk.child is child and child.talk.busy and child.talk.stopped:
            kill_tree(child.process)  # the reader then ends the turn; the next message resumes

    def events(
        self, talk_id: object, after: int = 0, wait: float = 15.0
    ) -> Generator[dict[str, Any] | None]:
        """Events after number `after`, for ever; None after `wait` quiet seconds (a heartbeat)."""
        talk = self.get(talk_id)
        sent: dict[str, int] = {}
        with talk.changed:
            talk.load()
            if after > talk.seq:  # a page that remembers another history
                after = 0
            talk.watchers += 1
        try:
            while not self.closed.is_set():
                with talk.changed:
                    new = [e for e in talk.load() if e["seq"] > after]
                    after = talk.seq
                    for key in [k for k in sent if k not in talk.live]:
                        del sent[key]
                    for key, part in talk.live.items():
                        at = sent.get(key, 0)
                        if len(part["text"]) > at or key not in sent:
                            piece = {
                                "type": "text",
                                "id": key,
                                "at": at,
                                "delta": part["text"][at:],
                            }
                            new.append(
                                {**piece, **({"agent": part["agent"]} if "agent" in part else {})}
                            )
                            sent[key] = len(part["text"])
                    if not new and not talk.changed.wait(wait):
                        new = [{}]
                for event in new:
                    yield event or None
        finally:
            with talk.changed:
                talk.watchers -= 1

    def close(self) -> None:
        with self.lock:
            self.closed.set()
            children = [t.child for t in self.talks.values() if t.child]
            for talk in self.talks.values():
                with talk.changed:
                    talk.changed.notify_all()
        closers = [threading.Thread(target=child.close) for child in children]
        for thread in closers:
            thread.start()
        for thread in closers:
            thread.join(timeout=15)

    # ---- processes ----
    def _open(self, talk: Conversation) -> Child:
        with self.lock:
            others = [t.child for t in self.talks.values() if t.child]
            if len(others) >= MAX_OPEN:
                free = [c for c in others if not c.talk.busy]
                if not free:
                    raise ChatError(
                        409, f"Claude lucrează deja în {MAX_OPEN} conversații. Așteaptă."
                    )
                self._drop(min(free, key=lambda c: c.used))
            try:
                child = Child(
                    self, talk, self.command(self.root, self.data, talk.model, talk.session)
                )
            except OSError as error:
                raise ChatError(500, f"Nu am putut porni Claude: {error}") from error
            talk.child = child
            return child

    def _drop(self, child: Child) -> None:
        child.talk.child = None
        threading.Thread(target=child.close, daemon=True).start()

    def _tidy(self) -> None:
        while not self.closed.wait(min(30.0, QUIET / 2)):
            with self.lock:
                for talk in self.talks.values():
                    child = talk.child
                    if child and not talk.busy and time.monotonic() - child.used > QUIET:
                        self._drop(child)
                    with talk.changed:
                        if not talk.child and not talk.watchers:  # the file has them
                            talk.events, talk.size = None, 0

    # ---- called by the reader threads ----
    def session(self, talk: Conversation, session: str) -> None:
        with self.lock:
            if session != talk.session:
                talk.session = session
                talk.save()

    def started(self, child: Child) -> None:
        with self.lock:
            if child.talk.child is child:
                child.talk.busy = True
                child.failure = ""
                child.talk.add({"type": "turn", "state": "started"})

    def finished(self, child: Child, error: str = "") -> None:
        talk = child.talk
        with self.lock:
            if talk.child is not child or not talk.busy:
                return
            if child.stopper:
                child.stopper.cancel()
            error = "" if talk.stopped else error or child.failure
            with talk.changed:
                child.translate.end()
                talk.add(
                    {
                        "type": "turn",
                        "state": "finished",
                        "ok": not error and not talk.stopped,
                        "stopped": talk.stopped,
                        "error": error,
                    }
                )
            talk.busy = talk.stopped = False
            talk.waiting, talk.updated = 0, time.time()
            talk.save()

    def gone(self, child: Child) -> None:
        """The process ended, by itself or by us."""
        talk = child.talk
        with self.lock:
            if talk.child is not child:
                return
            tail = "\n".join(child.noise)
            if "No conversation found" in tail:  # its history was cleaned up; the next starts new
                talk.session = None
                tail = "Claude nu mai are istoricul acestei conversații; continuă cu una nouă."
            if talk.busy and not talk.stopped and not child.closing:
                talk.add({"type": "error", "message": "Claude s-a oprit neașteptat. " + tail})
            self.finished(child, "Claude s-a oprit neașteptat.")
            talk.child = None
            talk.save()
