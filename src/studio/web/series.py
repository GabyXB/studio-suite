"""Films made one after another: the user's list, and a few shorts a day when that is turned on.

One conversation works at a time, so there is one render at a time and the subscription is not
spent on ten films at once. A film that needs the user (lines, voices, the finished film) does not
hold the list: it is left where it stopped and the next one starts. A turn that fails pauses the
list, because the reason would probably fail the others too. The subscription's limit is different:
the film goes back to waiting and the list starts again by itself after the reset, as long as the
panel stays open.
Nothing starts by itself after the panel was closed, except the daily films, if they are on.
"""

import json
import os
import re
import threading
import time
from pathlib import Path
from typing import Any

from . import auto, directions, films, language, styles, texts
from .chat import ChatError, Chats

MAX_ITEMS, MAX_DAILY, MAX_KEPT = 30, 5, 60
WAITING, WORKING, STOPPED, FAILED, DONE = "waiting", "working", "stopped", "failed", "done"
DRAFT = "draft"  # an edit or an ad that is only planned: it waits for the user's form
MADE = re.compile(r"videos/([A-Za-z0-9_][A-Za-z0-9_.-]{0,79})/")
KEEP = ("type", "look", "language", "direction", "character", "length", "showLines")
LIMIT = re.compile(r"(usage|session|weekly|hit your)\b.{0,20}\blimit", re.IGNORECASE)
NO_RESET, MARGIN = 1800, 60  # seconds: wait with no reset time told, and after the told one
CLOSED = "Panoul s-a închis cât lucra Claude. Continuă-l din pagina filmului."


class Series:
    def __init__(self, root: Path, chats: Chats, data: Path | None = None) -> None:
        self.root, self.chats = root, chats
        self.path = data or root / ".studio_cache" / "series.json"
        self.lock = threading.RLock()
        self.closed = threading.Event()
        self.thread: threading.Thread | None = None
        self.running, self.note = False, ""
        self.items: list[dict[str, Any]] = []
        self.daily: dict[str, Any] = {"on": False, "limit": 1, "language": "en"}
        self.day, self.made, self.count = "", 0, 0  # of the daily films
        self.hold = 0.0  # nothing starts before this time: the subscription's limit
        self._load()
        if self.daily["on"]:
            self._wake()

    # ---- the file ----
    def _load(self) -> None:
        try:
            saved = json.loads(self.path.read_text(encoding="utf-8"))
            items = [i for i in saved["items"] if isinstance(i, dict) and i["id"] and i["state"]]
            daily = self._daily(saved["daily"])
            day, made, count = str(saved["day"]), int(saved["made"]), int(saved["count"])
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            return
        self.items, self.daily, self.day, self.made, self.count = items, daily, day, made, count
        for item in self.items:
            if item["state"] == WORKING:
                item.update(state=STOPPED, note=CLOSED)

    def _save(self) -> None:
        keys = ("items", "daily", "day", "made", "count")
        text = json.dumps({k: getattr(self, k) for k in keys}, ensure_ascii=False, indent=1)
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fresh = self.path.with_suffix(".new")
            fresh.write_text(text, encoding="utf-8")
            os.replace(fresh, self.path)
        except OSError:
            pass  # a full disk must not stop the list

    # ---- what the page asks for ----
    def state(self) -> dict[str, Any]:
        with self.lock:
            self._finished()
            today = self.made if self.day == time.strftime("%Y-%m-%d") else 0
            return {
                "items": [dict(i) for i in self.items],
                "running": self.running,
                "note": self.note,
                "daily": {**self.daily, "today": today, "max": MAX_DAILY},
            }

    def _finished(self) -> None:
        """A row that failed or was stopped, whose film was then finished elsewhere, is done.
        A done row that names a dropped folder moves to the one that holds the film."""
        for item in self.items:
            if item["state"] == DONE and item["slug"] and not self._rendered(item["slug"]):
                self._move(item)
            if item["state"] not in (STOPPED, FAILED) or not item["slug"]:
                continue
            final = self.root / "videos" / item["slug"] / "final.mp4"
            if final.is_file() and final.stat().st_mtime > item.get("started", float("inf")):
                item.update(state=DONE, note="")
                self._save()

    def _move(self, item: dict[str, Any]) -> None:
        try:
            talk = self.chats.get(item["chat"])
        except ChatError:
            return
        with talk.changed:
            events = list(talk.load())
        slug = self._found(events, item.get("started", float("inf")))
        if slug and slug != item["slug"] and self._rendered(slug):
            title = films.film(self.root, self.root / "videos" / slug)["title"]
            item.update(slug=slug, title=title)
            self._save()

    def add(self, body: dict[str, Any]) -> None:
        """A new short, as for "Fă filmul", a saved film, or a style of an edit or ad to fill in."""
        if slug := body.get("slug"):
            folder = texts.folder(self.root, slug)
            if folder is None:
                raise ValueError("Nu există filmul.")
            title = films.film(self.root, folder)["title"]
            row = {"direction": directions.of(folder), "slug": folder.name, "title": title}
        elif (direction := body.get("kind")) in (directions.EDITS, directions.ADS):
            style = styles.pick(direction, body.get("look"), root=self.root)
            if style is None:
                raise ValueError("Alege un stil din listă.")
            row = {"direction": direction, "slug": None, "title": style["name"], "state": DRAFT}
            row["look"] = style["id"]
        else:
            order = {k: body[k] for k in KEEP if k in body}
            auto.compose(self.root, order)  # refuses what "Fă filmul" would refuse
            title = " ".join(str(order.get("direction") or "").split())[:100]
            row = {"direction": directions.SHORTS, "slug": None, "title": title, "order": order}
        with self.lock:
            open_items = [i for i in self.items if i["state"] in (DRAFT, WAITING, WORKING)]
            if len(open_items) >= MAX_ITEMS:
                raise ValueError(f"Cel mult {MAX_ITEMS} de filme în serie.")
            if row["slug"] and any(i["slug"] == row["slug"] for i in open_items):
                raise ValueError("Filmul este deja în serie.")
            self._append(row)
            self._save()

    def _append(self, row: dict[str, Any]) -> dict[str, Any]:
        number = max((i["id"] for i in self.items), default=0) + 1
        item = {"id": number, "state": WAITING, "chat": None, "note": "", "daily": False, **row}
        old = [i for i in self.items if i["state"] not in (DRAFT, WAITING, WORKING)]
        gone = {i["id"] for i in old[: max(0, len(self.items) + 1 - MAX_KEPT)]}
        self.items = [*(i for i in self.items if i["id"] not in gone), item]
        return item

    def fill(self, number: object, slug: object) -> None:
        """The user saved the form of a planned edit or ad: now it can be made."""
        folder = texts.folder(self.root, slug) if isinstance(slug, str) else None
        with self.lock:
            item = next((i for i in self.items if i["id"] == number), None)
            if item is None or isinstance(number, bool) or item["state"] != DRAFT:
                raise ValueError("Rândul nu mai așteaptă un dosar.")
            if folder is None or directions.of(folder) != item["direction"]:
                raise ValueError("Nu există filmul.")
            if any(i["slug"] == folder.name for i in self.items):
                raise ValueError("Filmul este deja în serie.")
            title = films.film(self.root, folder)["title"]
            item.update(slug=folder.name, title=title, state=WAITING)
            self._save()

    def remove(self, number: object) -> None:
        """Takes a row off the list. The film and its conversation stay."""
        with self.lock:
            item = next((i for i in self.items if i["id"] == number), None)
            if item is None or isinstance(number, bool):
                raise ValueError("Rândul nu mai există.")
            if item["state"] == WORKING:
                raise ValueError("Claude lucrează la film. Oprește-l întâi din conversația lui.")
            self.items.remove(item)
            self._save()

    def run(self, on: object) -> None:
        """False lets the film in work finish and starts no other."""
        if not isinstance(on, bool):
            raise ValueError("Cerere greșită.")
        with self.lock:
            if on and not any(i["state"] in (WAITING, WORKING) for i in self.items):
                raise ValueError("Adaugă întâi un film în serie.")
            self.running, self.note = on, ""
            if on:
                self.hold = 0.0  # the user says: try now
                self._wake()

    @staticmethod
    def _daily(given: object) -> dict[str, Any]:
        if not isinstance(given, dict):
            raise ValueError("Cerere greșită.")
        on, limit = given.get("on"), given.get("limit")
        if not isinstance(on, bool) or not isinstance(limit, int) or isinstance(limit, bool):
            raise ValueError("Cerere greșită.")
        if not 1 <= limit <= MAX_DAILY:
            raise ValueError(f"Între 1 și {MAX_DAILY} filme pe zi.")
        return {"on": on, "limit": limit, "language": language.pick(given.get("language"))}

    def set_daily(self, given: object) -> None:
        daily = self._daily(given)
        with self.lock:
            self.daily, self.note = daily, ""
            self._save()
            if daily["on"]:
                self._wake()

    def close(self) -> None:
        self.closed.set()

    # ---- the work ----
    def _wake(self) -> None:
        if not self.thread or not self.thread.is_alive():
            self.thread = threading.Thread(target=self._work, daemon=True)
            self.thread.start()

    def _work(self) -> None:
        while not self.closed.wait(self.pause):
            with self.lock:
                try:
                    if not self._step():
                        self.thread = None
                        return
                except Exception as error:  # the list must say why it stands still
                    self.running, self.daily = False, {**self.daily, "on": False}
                    self._save()
                    self.note = f"Seria s-a oprit: {type(error).__name__}: {error}"[:300]

    pause = 2.0  # seconds between looks

    def _step(self) -> bool:
        """One look at the list; False when there is nothing left to watch."""
        working = next((i for i in self.items if i["state"] == WORKING), None)
        if working:
            self._watch(working)
            return True
        waiting = [i for i in self.items if i["state"] == WAITING]
        if not self.running:  # a daily film cut by the limit goes on with the daily ones
            waiting = [i for i in waiting if i.get("retry") and self.daily["on"]]
        if waiting:
            if time.time() < self.hold:
                return True
            self.note = ""
            self._start(waiting[0])
            return True
        self.running = False
        if not self.daily["on"]:
            return False
        today = time.strftime("%Y-%m-%d")
        if self.day != today:
            self.day, self.made = today, 0
        if self.made < self.daily["limit"] and time.time() >= self.hold:
            self._start(self._next_daily())
        return True

    def _next_daily(self) -> dict[str, Any]:
        """A type that has made a film before, each in its turn; Claude finds the idea."""
        # "looks" has no idea cards, so the daily series skips it
        skip = styles.hidden_types() | {"looks"}
        kinds = sorted(styles.made(self.root) & set(films.TYPES) - skip)
        if not kinds:
            raise ValueError("niciun design nu a făcut încă un film")
        order = {"type": kinds[self.count % len(kinds)], "language": self.daily["language"]}
        self.made, self.count = self.made + 1, self.count + 1  # a failed one counts too
        row = {"direction": directions.SHORTS, "slug": None, "title": "", "order": order}
        return self._append({**row, "daily": True})

    def _start(self, item: dict[str, Any]) -> None:
        try:
            if item["slug"]:
                folder = texts.folder(self.root, item["slug"])
                if folder is None:
                    raise ValueError("Nu mai există filmul.")
                chat = auto.go_on(self.chats, self.root, folder)["chat"]
            else:
                chat = auto.make(self.chats, item["order"])["chat"]
            item.update(state=WORKING, chat=chat, started=time.time(), note="")
        except ChatError as error:  # Claude cannot be started at all: the others would fail too
            item.update(state=FAILED, note=str(error))
            self._halt()
        except (ValueError, OSError) as error:
            item.update(state=FAILED, note=str(error))
        self._save()

    def _halt(self) -> None:
        self.running = False
        self.note = "Seria s-a oprit după o eroare. Vezi motivul la film, apoi pornește din nou."
        if self.daily["on"]:
            self.daily = {**self.daily, "on": False}

    def _watch(self, item: dict[str, Any]) -> None:
        try:
            talk = self.chats.get(item["chat"])
        except ChatError:
            item.update(state=STOPPED, note="Conversația a fost ștearsă.")
            return self._save()
        with talk.changed:
            events = list(talk.load())
        # a conversation can drop a first folder: the one that holds the film is the right one
        slug = self._found(events, item["started"])
        if slug and slug != item["slug"] and not (item["slug"] and self._rendered(item["slug"])):
            item["slug"] = slug
            item["title"] = films.film(self.root, self.root / "videos" / slug)["title"]
            self._save()
        if talk.busy:
            return
        last: dict[str, Any] = next((e for e in reversed(events) if e["type"] == "turn"), {})
        if last.get("stopped") or talk.stopped:
            item.update(state=STOPPED, note="Oprit de tine.")
        elif last.get("ok") is False and (reset := self._limited(events, last)):
            self._later(item, reset)
        elif last.get("ok") is False:
            item.update(state=FAILED, note=str(last.get("error") or "Claude s-a oprit.")[:300])
            self._halt()
        else:
            item.update(state=DONE, note="")
            if item["slug"]:
                item["title"] = films.film(self.root, self.root / "videos" / item["slug"])["title"]
        self._save()

    def _limited(self, events: list[dict[str, Any]], last: dict[str, Any]) -> float:
        """When to try again, if the last turn failed because of the limit, else 0."""
        for event in reversed(events):
            if event["type"] == "user":
                break
            if event["type"] == "limit" and event.get("status") == "rejected":
                reset = event.get("resetsAt")
                if isinstance(reset, (int, float)):
                    return max(float(reset), time.time()) + MARGIN
                return time.time() + NO_RESET
        said = str(last.get("error") or "")
        return time.time() + NO_RESET if LIMIT.search(said) else 0.0

    def _later(self, item: dict[str, Any], reset: float) -> None:
        slug = item["slug"]
        final = self.root / "videos" / str(slug) / "final.mp4"
        if slug and final.is_file() and final.stat().st_mtime > item["started"]:
            item.update(state=DONE, note="")  # the film was made before the limit struck
            return
        self.hold = reset
        then = time.localtime(reset)
        today = time.strftime("%j", then) == time.strftime("%j")
        clock = time.strftime("%H:%M" if today else "%d.%m, %H:%M", then)
        self.note = f"Limita abonamentului Claude. Reiau singură la {clock}; lasă panoul deschis."
        item.update(state=WAITING, note=self.note, retry=True)

    def _found(self, events: list[dict[str, Any]], started: float) -> str | None:
        """The new folder that this conversation wrote in: with a film if any, else the first."""
        new: list[str] = []
        for event in events:
            if event["type"] != "tool" or event.get("name") != "Write":
                continue
            if named := MADE.search(str(event.get("label"))):
                folder = texts.folder(self.root, named[1])
                try:
                    if folder and folder.stat().st_ctime >= started - 5:
                        new.append(folder.name)
                except OSError:
                    continue
        return next((n for n in new if self._rendered(n)), new[0] if new else None)

    def _rendered(self, slug: str) -> bool:
        return (self.root / "videos" / slug / "final.mp4").is_file()
