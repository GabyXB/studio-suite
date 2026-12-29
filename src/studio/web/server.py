"""HTTP server on 127.0.0.1: the pages, the lists, the files and one job at a time."""

import json
import os
import re
import subprocess
import tempfile
import threading
import time
import webbrowser
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlsplit

from .. import elevenlabs
from . import (
    auto,
    chat_guard,
    chat_http,
    custom,
    directions,
    filmpage,
    films,
    ideas,
    projects,
    styles,
    takes,
    texts,
    verdict,
    writers,
)
from .chat import ChatError, Chats
from .series import Series

Command = Callable[[Path, str, str, str], list[str]]
PAGE = Path(__file__).with_name("page.html")
MEDIA = {".mp4": "video/mp4", ".jpg": "image/jpeg", ".wav": "audio/wav"}
UI = Path(__file__).with_name("ui")  # the new interface, under /ui/
UI_FILES = {
    ".html": "text/html; charset=utf-8",
    ".jpg": "image/jpeg",  # posters of the looks
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
}
VOICE = "voice"  # voices.py --use: puts another existing take in the film
# paid voices (elevenlabs.py): one short sample, and all the lines of a film
SAMPLE, ELEVEN = "eleven-test", "eleven"
MAX_WAITING, MAX_DONE = 20, 10
TAIL = 8000
# longest POST body per route; anything longer is read (up to DRAIN) and refused
LIMITS = {
    "/api/job": 1000,
    "/api/ideas": 64 * 1024,
    "/api/queue": 1000,
    "/api/stop": 1000,
    "/api/lines": 256 * 1024,
    "/api/approve": 1000,
    "/api/remarks": 16 * 1024,
    "/api/verdict": 1000,
    "/api/projects": 64 * 1024,
    "/api/styles/new": 16 * 1024,
    "/api/make": 8 * 1024,
    "/api/write": 8 * 1024,
    "/api/continue": 1000,
    "/api/series/add": 8 * 1024,
    "/api/series/fill": 1000,
    "/api/series/remove": 1000,
    "/api/series/run": 1000,
    "/api/series/daily": 1000,
    "/api/voice/key": 1000,
    "/api/voice/test": 1000,
    "/api/voice/film": 8 * 1024,
    "/api/voice/take": 1000,
}
DRAIN = 1 << 20
UPLOAD = "/api/styles/upload"
# the rest of a longer body is thrown away as it comes, up to this many bytes and seconds
DISCARD, DISCARD_SECONDS = 64 << 20, 10.0


class Refused(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


class Jobs:
    """Runs the existing scripts, never two at once. Other orders wait in a list.

    The chat starts its own commands by setting `process` and `info` under `lock`, so nothing here
    assumes that the running process came from this class. `process` is a property for that reason:
    whoever replaces a finished job of the panel, the finished one is kept in `done`.
    """

    def __init__(self, root: Path, command: Command, logs: Path) -> None:
        self.root, self.command, self.logs = root, command, logs
        self.lock = threading.Lock()
        self.current: subprocess.Popen[bytes] | None = None
        self.info: dict[str, Any] = {}
        self.waiting: list[dict[str, Any]] = []
        self.done: list[dict[str, Any]] = []  # finished orders, newest first
        self.count = 0
        self.closed = False
        self.dispatcher: threading.Thread | None = None

    @property
    def process(self) -> subprocess.Popen[bytes] | None:
        return self.current

    @process.setter
    def process(self, new: subprocess.Popen[bytes] | None) -> None:
        if self.current and not self._busy() and "id" in self.info:
            ended = {"code": self.current.returncode, "tail": self._tail()}
            self._remember({**self.info, **ended})
        self.current, self.info = new, {}

    def _check(
        self, slug: object, action: object, chosen: object, who: object = None, take: object = None
    ) -> dict[str, Any]:
        """The order, ready to run; Refused carries the reason."""
        if action == SAMPLE:
            return self._check_sample(who, take)
        folder = next((f for f in films.folders(self.root) if f.name == slug), None)
        writing = action == films.SCRIPT
        kind, source = films.film_type(self.root, folder) if folder else (None, "")
        there = folder and (
            (folder / "idea.json").is_file() if writing else films.ready(folder, kind)
        )
        if folder is None or not there:
            needed = "idea.json" if writing else "production.json"
            raise Refused(400, f"Film necunoscut sau fără {needed}.")
        known = (*films.ACTIONS, films.SCRIPT, VOICE, ELEVEN)
        if not isinstance(action, str) or action not in known:
            raise Refused(400, "Acțiune necunoscută.")
        if action == ELEVEN:
            if not elevenlabs.has_key():
                raise Refused(409, "Lipește întâi cheia ElevenLabs, la „Voce ElevenLabs”.")
            if elevenlabs.choice(folder)["engine"] != "elevenlabs":
                raise Refused(409, "Filmul are voci locale. Alege întâi vocile ElevenLabs.")
            return {"slug": folder.name, "action": action, "type": kind or ""}
        if action == VOICE:
            self._check_take(folder, who, take)
            order = {"slug": folder.name, "action": action, "type": kind or ""}
            return {**order, "who": who, "take": take}
        if kind and chosen not in (None, "", kind):
            raise Refused(400, f"Filmul este de tipul {kind} (din {source}).")
        if not kind:
            if not isinstance(chosen, str) or chosen not in films.TYPES:
                raise Refused(400, "Alege tipul filmului.")
            kind = chosen
        if action in films.ACTIONS and action not in films.actions(self.root, kind):
            raise Refused(400, "Direcția filmului nu are comanda aceasta.")
        # check also runs "plan", which would make voices for a film that was never rendered
        if action == "check" and not (folder / "final.mp4").is_file():
            raise Refused(409, "Nu există final.mp4 de verificat.")
        if action in films.ACTIONS:  # the chat may have written these files
            try:
                chat_guard.check_film(self.root, folder, kind in directions.KINDS.values())
            except chat_guard.Denied as denied:
                raise Refused(409, str(denied)) from denied
        return {"slug": folder.name, "action": action, "type": kind}

    @staticmethod
    def _check_sample(voice: object, text: object) -> dict[str, Any]:
        """The test belongs to no film: "who" is the voice and "take" the line to say."""
        if not elevenlabs.has_key():
            raise Refused(409, "Lipește întâi cheia ElevenLabs.")
        if not isinstance(voice, str) or not elevenlabs.VOICE.fullmatch(voice):
            raise Refused(400, "Alege o voce din listă.")
        try:
            line = elevenlabs.short_line(text)
        except ValueError as error:
            raise Refused(400, str(error)) from error
        return {"slug": "", "action": SAMPLE, "type": "", "who": voice, "take": line}

    def pending(self, slug: str, action: str | None = None) -> bool:
        """Does something run or wait for this film? Call it with the lock held."""
        orders = [*self.waiting, *([self.info] if self._busy() else [])]
        return any(o.get("slug") == slug and action in (None, o.get("action")) for o in orders)

    def _check_take(self, folder: Path, who: object, take: object) -> None:
        if not isinstance(who, str) or not isinstance(take, int) or isinstance(take, bool):
            raise Refused(400, "Cerere greșită.")
        try:
            data = json.loads((folder / "production.json").read_text(encoding="utf-8"))
            people = takes.cast(self.root, folder, data)
        except (OSError, ValueError, AttributeError, RecursionError) as error:
            raise Refused(409, "production.json nu se poate citi.") from error
        person = next((p for p in people if p["who"] == who), None)
        if person is None or not 0 <= take < len(person["takes"]):
            raise Refused(409, "Varianta nu mai există pentru textul de acum. Reîncarcă pagina.")
        heard = person["takes"][take]["heard"]
        if heard is None:
            raise Refused(409, "Varianta nu a fost verificată de voices.py.")
        if heard["lines"]:
            raise Refused(409, "Variantei îi lipsește o replică, deci nu se poate folosi.")

    def _busy(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def _launch(self, order: dict[str, Any]) -> None:
        """Starts an order that passed _check. Call it with the lock held and nothing running."""
        slug, action = order["slug"], order["action"]
        if action == VOICE:
            args = takes.use_command(self.root, slug, order["who"], order["take"])
        elif action == ELEVEN:
            args = elevenlabs.command("film", f"videos/{slug}")
        elif action == SAMPLE:
            args = elevenlabs.command("test", order["who"], "--", order["take"])
        else:
            args = self.command(self.root, order["type"], action, slug)
        self.logs.mkdir(parents=True, exist_ok=True)
        # the number keeps two orders started in the same second in two files
        stamp = f"{time.strftime('%Y%m%d-%H%M%S')}-{order['id']}"
        log = self.logs / f"{stamp}-{slug}-{action}.log"
        env = {**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}
        if action == films.SCRIPT:  # the page promises the subscription, not a paid API key
            env.pop("ANTHROPIC_API_KEY", None)
        with log.open("wb") as out:
            self.process = subprocess.Popen(
                args,
                cwd=self.root,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=subprocess.STDOUT,
            )
        self.info = {**order, "log": str(log), "started": time.time()}

    def _remember(self, order: dict[str, Any]) -> None:
        self.done = [order, *self.done][:MAX_DONE]

    def _tail(self) -> str:
        try:
            with open(self.info["log"], "rb") as log:
                log.seek(max(0, log.seek(0, os.SEEK_END) - TAIL))
                return log.read().decode("utf-8", "replace")
        except OSError:
            return ""

    def _number(self, order: dict[str, Any]) -> dict[str, Any]:
        self.count += 1
        return {**order, "id": self.count}

    def start(self, slug: object, action: object, chosen: object) -> None:
        """The old panel's way: runs now or refuses."""
        order = self._check(slug, action, chosen)
        with self.lock:
            if self._busy() or self.waiting:
                now = self.info if self._busy() else self.waiting[0]
                busy = f"{now['action']} pentru {now['slug']}"
                raise Refused(409, f"Rulează deja {busy}. Așteaptă să se termine.")
            self._launch(self._number(order))

    def add(self, slug: object, action: object, chosen: object, who: object, take: object) -> None:
        """Runs the order when its turn comes."""
        order = self._check(slug, action, chosen, who, take)
        with self.lock:
            if self.closed:
                raise Refused(409, "Panoul se închide.")
            if order["action"] in (ELEVEN, SAMPLE) and self.pending(order["slug"], order["action"]):
                raise Refused(409, "Rulează deja. O a doua pornire ar consuma credite degeaba.")
            if any({**w, "id": 0} == {**order, "id": 0} for w in self.waiting):
                raise Refused(409, "Este deja în așteptare.")
            if len(self.waiting) >= MAX_WAITING:
                raise Refused(409, f"Cel mult {MAX_WAITING} de comenzi în așteptare.")
            if not self._busy() and not self.waiting:
                self._launch(self._number(order))
                return
            self.waiting.append(self._number(order))
            if not self.dispatcher:
                self.dispatcher = threading.Thread(target=self._dispatch, daemon=True)
                self.dispatcher.start()

    def _dispatch(self) -> None:
        """Lives only while something waits."""
        while True:
            with self.lock:
                if self.closed or not self.waiting:
                    self.dispatcher = None
                    return
                if not self._busy():
                    order = self.waiting.pop(0)
                    try:  # checked again: the film may have changed while the order waited
                        extra = (order.get("who"), order.get("take"))
                        self._check(order["slug"], order["action"], order["type"], *extra)
                        self._launch(order)
                    except (Refused, OSError) as error:
                        self._remember({**order, "code": -1, "tail": str(error)})
                    continue
            time.sleep(0.1)

    def cancel(self, number: object) -> None:
        """Takes an order off the list, or ends it with its children if it is running."""
        if not isinstance(number, int) or isinstance(number, bool):
            raise Refused(400, "Cerere greșită.")
        with self.lock:
            left = [w for w in self.waiting if w["id"] != number]
            if len(left) < len(self.waiting):
                self.waiting = left
                return
            if not self.process or not self._busy() or self.info.get("id") != number:
                raise Refused(409, "Comanda s-a terminat deja.")
            self.info["stopped"] = True
            final = self.root / "videos" / self.info["slug"] / "final.mp4"
            self._kill(self.process)
            try:
                torn = final.stat().st_mtime > self.info["started"]
            except OSError:
                torn = False
            if self.info["action"] == "video" and torn:
                self.info["warning"] = "final.mp4 tocmai se scria: poate fi stricat. Randează iar."

    def queue(self) -> dict[str, Any]:
        with self.lock:
            now = None
            if self.process:
                code = self.process.poll()
                now = {**self.info, "running": code is None, "code": code, "tail": self._tail()}
            return {"job": now, "waiting": list(self.waiting), "done": list(self.done)}

    def status(self) -> dict[str, Any] | None:
        job: dict[str, Any] | None = self.queue()["job"]
        return job

    @staticmethod
    def _kill(process: subprocess.Popen[bytes]) -> None:
        if os.name == "nt":
            kill = ["taskkill", "/T", "/F", "/PID", str(process.pid)]
            subprocess.run(kill, capture_output=True, check=False)
        else:
            process.kill()
        process.wait(timeout=10)

    def stop(self) -> None:
        """Ends our own job, with its children (node, ffmpeg), when the panel closes."""
        with self.lock:
            self.closed = True
            self.waiting = []
            if self.process and self.process.poll() is None:
                self._kill(self.process)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False  # on Windows, reuse would let two panels share a port
    request_queue_size = 64  # the default 5 refuses some of the ten previews loaded at once

    def __init__(self, root: Path, port: int, command: Command, logs: Path) -> None:
        super().__init__(("127.0.0.1", port), Handler)
        self.root = root.resolve()
        self.jobs = Jobs(self.root, command, logs)
        self.chats = Chats(self.root, self.jobs)  # shares the queue of the panel
        self.series = Series(self.root, self.chats)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server: Server

    def log_message(self, format: str, *args: Any) -> None:
        pass  # polling would flood the console

    def _head(self, status: int, kind: str, length: int | None, extra: dict[str, str]) -> None:
        """`length` None: an answer that goes on until the connection closes."""
        self.send_response(status)
        headers = {
            "Content-Type": kind,
            **({"Connection": "close"} if length is None else {"Content-Length": str(length)}),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'",
            **extra,
        }
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()

    def _send(self, status: int, kind: str, body: bytes) -> None:
        self._head(status, kind, len(body), {})
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status: int, data: object) -> None:
        self._send(status, "application/json", json.dumps(data).encode())

    def _local(self) -> bool:
        """Another name in Host means a website pointed its domain at this computer."""
        port = self.server.server_port
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def do_GET(self) -> None:
        if not self._local():
            return self._json(403, {"error": "Host respins."})
        path = unquote(urlsplit(self.path).path)
        root = self.server.root
        if path == "/":
            self._send(200, "text/html; charset=utf-8", PAGE.read_bytes())
        elif path == "/api/films":
            self._json(
                200,
                {
                    "films": [films.film(root, f) for f in films.folders(root)],
                    "gallery": films.gallery(root),
                    "types": list(films.TYPES),
                },
            )
        elif path == "/api/job":
            self._json(200, {"job": self.server.jobs.status()})
        elif path.startswith("/api/ideas/"):
            idea = ideas.read(root, path.removeprefix("/api/ideas/"))
            self._json(200 if idea else 404, idea or {"error": "Nu există ideea."})
        elif path.startswith("/files/"):
            self._file(path.removeprefix("/files/"))
        elif path == "/ui":
            self._head(302, "text/plain", 0, {"Location": "/ui/"})
        elif path.startswith("/ui/"):
            self._interface(path.removeprefix("/ui/") or "index.html")
        elif path == "/api/queue":
            self._json(200, self.server.jobs.queue())
        elif path == "/api/studio":
            self._json(200, filmpage.listing(root))
        elif path == "/api/series":
            self._json(200, self.server.series.state())
        elif path == "/api/writers":
            self._json(200, {"writers": writers.available()})
        elif path == "/api/styles":
            self._json(200, styles.listing(root))
        elif path.startswith("/api/styles/poster/"):
            picture = custom.poster(root, path.removeprefix("/api/styles/poster/"))
            if picture is None:
                return self._json(404, {"error": "Nu există imaginea."})
            self._stream(picture)
        elif path.startswith("/api/reference/"):
            video = styles.video(root, path.removeprefix("/api/reference/"))
            if video is None:
                return self._json(404, {"error": "Nu există referința."})
            self._stream(video)
        elif path.startswith("/api/voice"):
            self._voice(path)
        elif path == "/api/footage":
            self._json(200, {"footage": projects.footage(root)})
        elif path == chat_http.PREFIX:
            self._json(*chat_http.answer(self.server.chats, "GET", path))
        elif events := re.fullmatch(chat_http.PREFIX + r"/([0-9a-f]{32})/events", path):
            self._events(events[1])
        elif path.startswith("/api/film/"):
            self._film(path.removeprefix("/api/film/"))
        elif path.startswith("/api/take/"):
            self._take(path.removeprefix("/api/take/"))
        else:
            self._json(404, {"error": "Nu există."})

    do_HEAD = do_GET

    def _interface(self, name: str) -> None:
        file = next((f for f in UI.iterdir() if f.name == name), None)  # a name, never a path
        if file is None or file.suffix not in UI_FILES or not file.is_file():
            return self._json(404, {"error": "Nu există."})
        self._send(200, UI_FILES[file.suffix], file.read_bytes())

    def _events(self, talk: str) -> None:
        """Server-sent events of one conversation, until the page or the panel closes."""
        if self.command != "GET":
            return self._json(404, {"error": "Nu există."})
        try:
            self.server.chats.get(talk)
        except ChatError as error:
            return self._json(error.status, {"error": str(error)})
        asked = parse_qs(urlsplit(self.path).query).get("after", ["0"])[0]
        after = self.headers.get("Last-Event-ID") or asked
        self._head(200, "text/event-stream", None, {})
        after = after if re.fullmatch(r"[0-9]{1,12}", after) else "0"
        chat_http.stream(self.server.chats, talk, after, self.wfile.write)

    def _film(self, slug: str) -> None:
        try:
            page = filmpage.page(self.server.root, slug)
        except OSError as error:  # a running job may replace files while they are read
            return self._json(500, {"error": f"Nu am putut citi filmul: {error}"})
        self._json(200 if page else 404, page or {"error": "Nu există filmul."})

    def _voice(self, path: str) -> None:
        """The ElevenLabs page. The key itself is in no answer: only whether there is one."""
        sample = self.server.root / elevenlabs.SAMPLE
        if path == "/api/voice":
            made = sample.stat().st_mtime if sample.is_file() else None
            limit = elevenlabs.TEST_LIMIT
            return self._json(200, {"key": elevenlabs.has_key(), "limit": limit, "sample": made})
        if path == "/api/voice/sample" and sample.is_file():
            return self._stream(sample)
        if path != "/api/voice/list":
            return self._json(404, {"error": "Nu există."})
        try:
            voices = elevenlabs.voices()
        except elevenlabs.ElevenError as error:
            return self._json(502, {"error": str(error)})
        try:  # a key without the right to read the account still speaks
            account = elevenlabs.account()
        except elevenlabs.ElevenError:
            account = None
        self._json(200, {"voices": voices, "account": account})

    def _choose_voices(self, folder: Path, engine: object, voices: object, takes: object) -> None:
        jobs = self.server.jobs
        try:
            data = json.loads((folder / "production.json").read_text(encoding="utf-8-sig"))
            speakers = list(dict.fromkeys(who for who, _ in elevenlabs.spoken(data)))
        except (OSError, ValueError, RecursionError, elevenlabs.ElevenError) as error:
            raise Refused(409, "Filmul nu are încă replici în production.json.") from error
        with jobs.lock:  # a running command may be writing the same production.json
            if jobs.pending(folder.name):
                raise Refused(409, "O comandă rulează sau așteaptă pentru film. Încearcă apoi.")
            elevenlabs.choose(folder, engine, voices, speakers)
            if engine == "elevenlabs":
                elevenlabs.direct(folder, takes)

    def _use_take(self, folder: Path, who: object, take: object) -> None:
        with self.server.jobs.lock:
            if self.server.jobs.pending(folder.name):
                raise Refused(409, "O comandă rulează sau așteaptă pentru film. Încearcă apoi.")
            elevenlabs.use_take(folder, who, take)

    def _take(self, asked: str) -> None:
        """/api/take/<film>/<speaker>/<number>: a voice take that voices.py knows for this film."""
        root, found = self.server.root, re.fullmatch(r"([^/]+)/([^/]+)/([0-9]{1,3})", asked)
        folder = texts.folder(root, found[1]) if found else None
        if not found or folder is None or not takes.SPEAKER.fullmatch(found[2]):
            return self._json(404, {"error": "Nu există."})
        try:
            data = json.loads((folder / "production.json").read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError):
            data = {}
        made = takes.files(root, folder.name, data, found[2])
        if int(found[3]) >= len(made):
            return self._json(404, {"error": "Nu există varianta."})
        self._stream(made[int(found[3])])

    def _file(self, relative: str) -> None:
        root = self.server.root
        # "\\\\server\\share": only looking at it would send this user's login to that server
        if "\\" in relative or ":" in relative or relative.startswith("/"):
            return self._json(404, {"error": "Nu există."})
        try:
            path = (root / relative).resolve()
            allowed = (
                path.suffix.lower() in MEDIA
                and any(path.is_relative_to(root / d) for d in ("output", "videos"))
                and path.is_file()
            )
        except (OSError, ValueError):
            allowed = False
        if not allowed:
            return self._json(404, {"error": "Nu există."})
        self._stream(path)

    def _stream(self, path: Path) -> None:
        size = path.stat().st_size
        start, end, status, extra = 0, size - 1, 200, {"Accept-Ranges": "bytes"}
        asked = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        if asked and any(asked.groups()):
            first, last = asked.groups()
            if first:
                start, end = int(first), min(int(last), end) if last else end
            else:
                start = max(0, size - int(last))
            if start > end:
                self._head(416, "text/plain", 0, {"Content-Range": f"bytes */{size}"})
                return
            status, extra["Content-Range"] = 206, f"bytes {start}-{end}/{size}"
        left = end - start + 1
        self._head(status, MEDIA[path.suffix.lower()], left, extra)
        if self.command == "HEAD":
            return
        try:
            with path.open("rb") as source:
                source.seek(start)
                while left > 0 and (block := source.read(min(left, 1 << 16))):
                    self.wfile.write(block)
                    left -= len(block)
        except ConnectionError:  # the player drops the connection when it seeks
            pass
        if left > 0:  # fewer bytes than promised: the connection cannot be reused
            self.close_connection = True

    def _discard(self, left: int) -> None:
        """Reads and forgets the rest of a body that will be refused, without keeping it."""
        left, end = min(left, DISCARD), time.monotonic() + DISCARD_SECONDS
        try:
            while left > 0 and (wait := end - time.monotonic()) > 0:
                self.connection.settimeout(wait)
                block = self.rfile.read1(min(left, 1 << 16))
                if not block:
                    break
                left -= len(block)
        except OSError:  # too slow, or gone: answer anyway
            pass
        finally:
            self.connection.settimeout(None)

    def do_POST(self) -> None:
        self.close_connection = True
        # read the body even when refusing: closing on unread bytes makes Windows drop the answer
        declared = self.headers.get("Content-Length", "")
        length = int(declared) if declared.isdecimal() else 0
        route = urlsplit(self.path).path
        origin = self.headers.get("Origin")
        asked = self._local() and self.headers.get("X-Studio") == "1"
        same = not origin or origin == f"http://{self.headers.get('Host')}"
        chat = route == chat_http.PREFIX or route.startswith(chat_http.PREFIX + "/")
        # only a message with images may be long, and only from our own page
        images = chat and route.endswith("/send") and asked and same
        longest = chat_http.BODY if images else DRAIN
        if route == UPLOAD and asked and same and 0 < length <= custom.LARGEST:
            return self._upload(length)  # a video: to disk, not into memory
        sent = self.rfile.read(min(length, longest)) if length else b""
        self._discard(length - len(sent))
        if not asked:
            return self._json(403, {"error": "Cerere respinsă."})
        if not same:
            return self._json(403, {"error": "Origine respinsă."})
        if route not in LIMITS and not chat:
            return self._json(404, {"error": "Nu există."})
        if length > (longest if images else LIMITS.get(route, 1000)):
            return self._json(413, {"error": "Text prea lung. Scurtează-l."})
        if chat:
            return self._json(*chat_http.answer(self.server.chats, "POST", route, sent))
        if route == "/api/ideas":
            return self._save_idea(sent)
        if route != "/api/job":
            return self._change(route, sent)
        try:
            body = json.loads(sent)
            self.server.jobs.start(body.get("slug"), body.get("action"), body.get("type"))
        except (ValueError, AttributeError):
            return self._json(400, {"error": "Cerere greșită."})
        except Refused as refused:
            return self._json(refused.status, {"error": str(refused)})
        except OSError as error:
            return self._json(500, {"error": f"Nu am putut porni: {error}"})
        self._json(202, {"job": self.server.jobs.status()})

    def _upload(self, length: int) -> None:
        try:
            self._json(200, {"upload": custom.upload(self.server.root, self.rfile, length)})
        except ValueError as error:
            self._json(400, {"error": str(error)})
        except OSError as error:
            self._json(500, {"error": f"Nu am putut salva: {error}"})

    def _change(self, route: str, sent: bytes) -> None:
        """The film page's own requests. Answers with what the page has to draw again."""
        root, jobs = self.server.root, self.server.jobs
        try:
            body = json.loads(sent)
        except (ValueError, RecursionError):
            body = None
        if not isinstance(body, dict):
            return self._json(400, {"error": "Cerere greșită."})
        get = body.get
        try:
            if route == "/api/queue":
                jobs.add(get("slug"), get("action"), get("type"), get("who"), get("take"))
                return self._json(202, jobs.queue())
            if route == "/api/stop":
                jobs.cancel(get("id"))
                return self._json(200, jobs.queue())
            if route == "/api/voice/key":
                if get("key") is None:
                    elevenlabs.forget_key()
                else:
                    elevenlabs.save_key(get("key"))
                return self._json(200, {"key": elevenlabs.has_key()})
            if route == "/api/voice/test":
                jobs.add("", SAMPLE, None, get("voice"), get("text"))
                return self._json(202, jobs.queue())
            if route == "/api/projects":
                return self._json(201, {"slug": projects.save(root, body)})
            if route == "/api/styles/new":
                return self._json(202, auto.new_style(self.server.chats, body))
            if route == "/api/make":
                return self._json(202, auto.make(self.server.chats, body))
            if route == "/api/write":
                return self._json(201, {"slug": writers.write(root, body)})
            if route.startswith("/api/series/"):
                series = self.server.series
                if route.endswith("/add"):
                    series.add(body)
                elif route.endswith("/fill"):
                    series.fill(get("id"), get("slug"))
                elif route.endswith("/remove"):
                    series.remove(get("id"))
                elif route.endswith("/run"):
                    series.run(get("on"))
                else:
                    series.set_daily(body)
                return self._json(200, series.state())
            folder = texts.folder(root, get("slug"))
            if folder is None:
                return self._json(404, {"error": "Nu există filmul."})
            if route == "/api/lines":
                texts.save_lines(folder, get("version"), get("lines"))
            elif route == "/api/continue":
                return self._json(202, auto.go_on(self.server.chats, root, folder))
            elif route == "/api/voice/film":
                self._choose_voices(folder, get("engine"), get("voices"), get("takes"))
            elif route == "/api/voice/take":
                self._use_take(folder, get("who"), get("take"))
            elif route == "/api/verdict":
                verdict.save(folder, get("version"), get("approved"))
            elif route == "/api/approve":
                texts.approve(folder, get("version"), get("approved"))
            elif "line" in body:
                texts.mark_remark(folder, get("version"), get("line"), get("done"))
            else:
                title = films.film(root, folder)["title"]
                texts.add_remark(folder, title, get("t"), get("text"))
            if route == "/api/remarks":
                verdict.withdraw(folder)
        except (Refused, ChatError) as refused:
            return self._json(refused.status, {"error": str(refused)})
        except texts.Changed as changed:
            return self._json(409, {"error": str(changed), "changed": True})
        except ValueError as error:
            return self._json(400, {"error": str(error)})
        except OSError as error:
            return self._json(500, {"error": f"Nu am reușit: {error}"})
        self._film(folder.name)

    def _save_idea(self, sent: bytes) -> None:
        try:
            body = json.loads(sent)
        except (ValueError, RecursionError):
            return self._json(400, {"error": "Cerere greșită."})
        try:
            slug = ideas.save(self.server.root, body)
        except ValueError as error:
            return self._json(400, {"error": str(error)})
        except OSError as error:
            return self._json(500, {"error": f"Nu am putut salva: {error}"})
        self._json(201, {"slug": slug})


def make_server(
    root: Path, port: int, command: Command = films.command, logs: Path | None = None
) -> Server:
    return Server(root, port, command, logs or Path(tempfile.gettempdir()) / "studio-web")


def serve(root: Path, port: int, show: bool = False) -> None:
    try:
        server = make_server(root, port)
    except OSError as error:
        raise SystemExit(f"Portul {port} nu e liber ({error}). Alege altul cu --port.") from error
    # no characters outside cp1252: a redirected Windows console cannot print them
    print(f"Studio Suite: http://127.0.0.1:{server.server_port}/ui/  (Ctrl+C: stop)", flush=True)
    if show:
        webbrowser.open(f"http://127.0.0.1:{server.server_port}/ui/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.series.close()
        server.chats.close()
        server.jobs.stop()
        server.server_close()
