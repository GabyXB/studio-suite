"""Turns the CLI's stream-json events into the small, stable events of the chat page.

Every event has "type", "seq" and "time" (seconds). Kinds:
  user      id, text, images (names), film
  message   id, text, agent?            one finished paragraph block of Claude
  tool      id, name, label, detail, agent?
  tool_done id, ok, output
  file      id, path, change ("create"|"update"), added, removed, diff [[sign, text]], cut
  agent     id, state ("started"|"finished"), name, label, ok?, output?
  job       id, state ("queued"|"running")   a studio command waits or runs
  denied    id, tool, message
  limit     status, window, used (0..1), resetsAt
  notice    text
  error     message
  turn      state ("started"|"finished"), ok, stopped, error; "finished" closes every open step
The exception is "text" (a piece of an unfinished message): id, at, delta, agent? and no seq. It
means text[id] = text[id][:at] + delta, and the "message" with the same id replaces it.
"agent" is the id of the agent step that a message or a tool belongs to.
"""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from .chat_guard import STUDIO_TOOL

Emit = Callable[[dict[str, Any]], None]
OUTPUT = 4000
DIFF = 300
STUDIO = {
    "plan": "Planifică filmul",
    "stills": "Face cadre",
    "video": "Randează",
    "check": "Verifică filmul",
    "voices": "Face vocile",
    "words": "Transcrie filmarea",
    "cuts": "Propune tăieturi",
    "draft": "Schițează scenele",
    "prep": "Decupează persoana",
    "sound": "Reface sunetul",
    "variety_deal": "Trage idei",
    "variety_check": "Verifică repetările",
    "variety_used": "Notează ideea folosită",
    "variety_rejected": "Notează ideea respinsă",
}
LABELS = {
    "Read": "Citește",
    "Write": "Scrie",
    "Edit": "Modifică",
    "Glob": "Caută fișiere",
    "Grep": "Caută în fișiere",
    "Skill": "Folosește",
}
AGENTS = ("Agent", "Task")


def short(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit] + "\n[...]"


def _blocks(message: object) -> list[dict[str, Any]]:
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def _output(content: object) -> str:
    if isinstance(content, str):
        return content
    parts = _blocks({"content": content})
    return "\n".join(str(b["text"]) if b.get("type") == "text" else "[imagine]" for b in parts)


class Translator:
    def __init__(self, root: Path, emit: Emit) -> None:
        self.root, self.emit = root.resolve(), emit
        self.live: dict[str, dict[str, Any]] = {}  # id -> {"text", "agent"?}, in order of start
        self._message: dict[str, str] = {}  # agent ("" = main) -> id of the message being written
        self._names: dict[str, str] = {}  # step id -> tool
        self._denied: set[str] = set()
        self._limit: dict[str, Any] = {}

    def path(self, raw: object) -> str:
        text = str(raw or "")
        try:
            return (self.root / text).resolve().relative_to(self.root).as_posix()
        except (ValueError, OSError):
            return text

    def denied(self, step: object, tool: object, message: str) -> None:
        if step in self._denied:
            return
        if len(self._denied) > 1000:
            self._denied.clear()
        self._denied.add(str(step))
        self.emit({"type": "denied", "id": step, "tool": tool, "message": message})

    def end(self) -> None:
        """Closes texts that were cut by a stop or a crash."""
        for key, part in list(self.live.items()):
            if part["text"]:
                self.emit({"type": "message", "id": key, **part})
        for store in (self.live, self._message, self._names):
            store.clear()

    def feed(self, event: dict[str, Any]) -> None:
        kind, parent = event.get("type"), event.get("parent_tool_use_id") or ""
        if kind == "stream_event":
            self._stream(event.get("event") or {}, str(parent))
        elif kind == "assistant":
            self._assistant(event, str(parent))
        elif kind == "user":
            self._results(event)
        elif kind == "rate_limit_event":
            self._usage(event.get("rate_limit_info") or {})
        elif kind == "system" and event.get("subtype") == "permission_denied":
            text = str(event.get("message") or "")
            text = (
                "Claude Code a refuzat pasul: nu e permis din chat."
                if "Permission" in text
                else text
            )
            self.denied(event.get("tool_use_id"), event.get("tool_name"), text)
        elif kind == "system" and event.get("subtype") == "compact_boundary":
            self.emit({"type": "notice", "text": "Conversația a fost rezumată, ca să încapă."})

    def _stream(self, event: dict[str, Any], parent: str) -> None:
        owner = {"agent": parent} if parent else {}
        if event.get("type") == "message_start":
            self._message[parent] = str(event["message"]["id"])
        elif parent in self._message:
            key = f"{self._message[parent]}:{event.get('index')}"
            block, delta = event.get("content_block") or {}, event.get("delta") or {}
            if event.get("type") == "content_block_start" and block.get("type") == "text":
                self.live[key] = {"text": str(block.get("text") or ""), **owner}
            elif delta.get("type") == "text_delta" and key in self.live:
                self.live[key]["text"] += str(delta.get("text") or "")

    def _assistant(self, event: dict[str, Any], parent: str) -> None:
        message = event.get("message") or {}
        owner = {"agent": parent} if parent else {}
        for n, block in enumerate(_blocks(message)):
            if block.get("type") == "text":
                prefix = f"{message.get('id')}:"
                key = next((k for k in self.live if k.startswith(prefix)), None)
                if key:
                    del self.live[key]
                if text := str(block.get("text") or ""):
                    key = key or f"{event.get('uuid') or message.get('id')}:{n}"
                    self.emit({"type": "message", "id": key, "text": text, **owner})
            elif block.get("type") == "tool_use":
                self._step(block, owner)

    def _step(self, block: dict[str, Any], owner: dict[str, str]) -> None:
        step, name = str(block.get("id")), str(block.get("name"))
        given = block.get("input") if isinstance(block.get("input"), dict) else {}
        assert isinstance(given, dict)
        self._names[step] = name
        if name in AGENTS:
            who, label = given.get("subagent_type") or "agent", str(given.get("description") or "")
            self.emit(
                {"type": "agent", "id": step, "state": "started", "name": who, "label": label}
            )
            return
        label, detail = LABELS.get(name, name), ""
        if name == STUDIO_TOOL:
            label = STUDIO.get(str(given.get("action")), "Comandă a studioului")
            label += f": {given['film']}" if given.get("film") else ""
            options = given.get("options")
            detail = (
                ", ".join(f"{k}={v}" for k, v in options.items())
                if isinstance(options, dict)
                else ""
            )
        elif name in ("Read", "Write", "Edit"):
            label += f" {self.path(given.get('file_path'))}"
        elif name in ("Glob", "Grep"):
            detail = f"{given.get('pattern') or ''}  în {self.path(given.get('path') or '.')}"
        elif name == "Skill":
            label += f" {given.get('skill')}"
            detail = str(given.get("args") or "")
        self.emit(
            {
                "type": "tool",
                "id": step,
                "name": name,
                "label": short(label, 300),
                "detail": short(detail, OUTPUT),
                **owner,
            }
        )

    def _results(self, event: dict[str, Any]) -> None:
        for block in _blocks(event.get("message")):
            if block.get("type") != "tool_result":
                continue
            step, ok = str(block.get("tool_use_id")), not block.get("is_error")
            name = self._names.pop(step, "")
            output = _output(block.get("content"))
            if not ok and "denied by your permission settings" in output:  # refused before the hook
                self.denied(step, name, "Setările chatului nu permit accesul la acest fișier.")
            done: dict[str, Any] = {"id": step, "ok": ok}
            if name in AGENTS:
                done = {"type": "agent", "state": "finished", **done}
            else:
                self._file(step, event.get("tool_use_result") if ok else None)
                done = {"type": "tool_done", **done}
            self.emit({**done, "output": short(output, OUTPUT)})

    def _file(self, step: str, result: object) -> None:
        if not isinstance(result, dict) or not isinstance(result.get("structuredPatch"), list):
            return
        lines = [
            str(line)
            for hunk in result["structuredPatch"]
            if isinstance(hunk, dict)
            for line in hunk.get("lines") or []
        ]
        create = result.get("type") == "create"
        if create:
            lines = ["+" + line for line in str(result.get("content") or "").splitlines()]
        diff = [[line[:1], short(line[1:], 400)] for line in lines if line[:1] in ("+", "-", " ")]
        self.emit(
            {
                "type": "file",
                "id": step,
                "path": self.path(result.get("filePath")),
                "change": "create" if create else "update",
                "added": sum(sign == "+" for sign, _ in diff),
                "removed": sum(sign == "-" for sign, _ in diff),
                "diff": diff[:DIFF],
                "cut": len(diff) > DIFF,
            }
        )

    def _usage(self, info: dict[str, Any]) -> None:
        """Tells the page only when it matters: refused, or 80% used, and then once per change."""
        windows = info.get("unifiedWindows") or {}
        worst = max(
            windows.items(), key=lambda w: float(w[1].get("utilization") or 0), default=None
        )
        name, window = worst or (info.get("rateLimitType"), info)
        used = float(window.get("utilization") or 0)
        status = str(info.get("status"))
        if status == "allowed" and used < 0.8:
            return
        news = {"status": status, "window": name, "resetsAt": window.get("resetsAt")}
        if news != self._limit:
            self._limit = news
            self.emit({"type": "limit", **news, "used": used})
