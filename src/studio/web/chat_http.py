"""The chat's addresses, without the HTTP server: server.py checks Host, Origin and X-Studio first.

GET  /api/chats                     {"chats", "models", "model", "commands"}
POST /api/chats          {model?}   a new conversation
POST /api/chats/<id>/send           {text, images: [{name, type, data: base64}], film}
POST /api/chats/<id>/stop | delete | title {title} | model {model}
GET  /api/chats/<id>/events?after=N server-sent events, see chat_events.py
"""

import json
from collections.abc import Callable
from typing import Any

from .chat import ChatError, Chats

PREFIX = "/api/chats"
BODY = 32 * 1024 * 1024  # longest POST body: a message with images


def answer(chats: Chats, method: str, path: str, sent: bytes = b"") -> tuple[int, dict[str, Any]]:
    """(HTTP status, JSON) for every address above except events."""
    try:
        if method == "GET" and path == PREFIX:
            return 200, {"chats": chats.list(), **chats.options()}
        if method != "POST":
            return 404, {"error": "Nu există."}
        try:
            body = json.loads(sent or b"{}")
        except (ValueError, RecursionError):
            body = None
        if not isinstance(body, dict):
            return 400, {"error": "Cerere greșită."}
        if path == PREFIX:
            return 201, chats.create(body.get("model"))
        talk, _, action = path.removeprefix(PREFIX + "/").partition("/")
        if action == "send":
            text, images, film = body.get("text"), body.get("images", []), body.get("film")
            return 202, chats.send(talk, text, images, film)
        if action == "stop":
            return 202, chats.stop(talk)
        if action == "delete":
            return 200, chats.delete(talk)
        if action == "title":
            return 200, chats.rename(talk, body.get("title"))
        if action == "model":
            return 200, chats.set_model(talk, body.get("model"))
        return 404, {"error": "Nu există."}
    except ChatError as error:
        return error.status, {"error": str(error)}
    except OSError as error:
        return 500, {"error": f"Nu am putut salva: {error}"}


def stream(chats: Chats, talk: str, after: str, write: Callable[[bytes], object]) -> None:
    """Writes server-sent events until the page leaves. Raises ChatError before the first byte.

    `after`: the Last-Event-ID header if there is one, else the "after" parameter.
    """
    chats.get(talk)
    events = chats.events(talk, int(after) if after.isdecimal() else 0)
    try:
        for event in events:
            if event is None:
                write(b": \n\n")  # also finds out that the page has left
                continue
            number = f"id: {event['seq']}\n" if "seq" in event else ""
            write(f"{number}data: {json.dumps(event, ensure_ascii=False)}\n\n".encode())
    except ConnectionError:
        pass
    finally:
        events.close()
