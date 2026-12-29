import base64
import json
import os
import sys
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

from studio.web import chat, chat_guard, chat_http, chat_setup, chat_studio, films
from studio.web.chat import ChatError, Chats
from studio.web.chat_events import Translator
from studio.web.server import Jobs

# stands in for the claude command: answers each message by its last word, like the real stream
FAKE = r"""
import json, os, sys, threading, time
model, session = sys.argv[1], sys.argv[2] or "s-1"
wait, stopped, replies = threading.Event(), threading.Event(), {}
def out(**e): print(json.dumps(e), flush=True)
def state(s): out(type="system", subtype="session_state_changed", state=s)
def ask(rid, request):
    out(type="control_request", request_id=rid, request=request)
    replies[rid] = threading.Event()
    replies[rid].wait(20)
    return replies[rid].answer
def stream(**e): out(type="stream_event", event=e, parent_tool_use_id=None)
def text(t, mid="m1", cut=False):
    stream(type="message_start", message={"id": mid})
    stream(type="content_block_start", index=0, content_block={"type": "text", "text": ""})
    for w in t.split(" "):
        stream(type="content_block_delta", index=0, delta={"type": "text_delta", "text": w + " "})
    blocks = {"type": "text", "text": t}
    if not cut: out(type="assistant", message={"id": mid, "content": [blocks]}, uuid="u")
def tool(step, name, given, parent=None):
    block = {"type": "tool_use", "id": step, "name": name, "input": given}
    out(type="assistant", message={"id": "t", "content": [block]}, parent_tool_use_id=parent)
def done(step, content, error=False, **more):
    block = {"type": "tool_result", "tool_use_id": step, "content": content, "is_error": error}
    out(type="user", message={"content": [block]}, **more)
def turn(words):
    state("running")
    out(type="system", subtype="init", session_id=session, model=model)
    if "broken" in words:
        print("not json\n[1]\n\n" + '{"type": "stream_event", "event": 5}', flush=True)
        out(type="never-seen", x=1)
    if "usagecap" in words and not os.path.exists("cap-hit"):
        open("cap-hit", "w").close()
        info = {"status": "rejected", "rateLimitType": "five_hour", "resetsAt": time.time()}
        out(type="rate_limit_event", rate_limit_info=info)
        out(type="result", subtype="success", is_error=True, result="Claude usage limit reached")
        return state("idle")
    if "crash" in words:
        text("half a", cut=True)
        print("fatal: boom", flush=True)
        sys.stdout.flush()
        os._exit(3)
    if "wait" in words:
        text("started and", cut=True)
        stopped.clear()
        stopped.wait(20)
        text("x", "m2", cut=True)
    elif "hang" in words:
        text("deaf", cut=True)
        time.sleep(60)
    elif "write" in words:
        given = {"file_path": words[-1], "content": "x"}
        tool("w1", "Write", given)
        hook = {"tool_name": "Write", "tool_input": given, "tool_use_id": "w1"}
        said = ask("h1", {"subtype": "hook_callback", "callback_id": "guard", "input": hook})
        refused = bool(said["response"]["response"])
        done("w1", json.dumps(said["response"]["response"]), refused)
    elif "studio" in words:
        given = {"action": "plan", "film": "goat"}
        tool("j1", "mcp__studio__studio", given)
        call = {"name": "studio", "arguments": given, "_meta": {"claudecode/toolUseId": "j1"}}
        message = {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": call}
        said = ask("c1", {"subtype": "mcp_message", "server_name": "studio", "message": message})
        result = said["response"]["response"]["mcp_response"]["result"]
        done("j1", result["content"], result["isError"])
    else:
        text(f"{model} {session} {words[-1]}")
    out(type="result", subtype="success", is_error=False, result="")
    state("idle")
queue = []
def work():
    while True:
        while not queue: time.sleep(0.005)
        turn(queue.pop(0).split())
threading.Thread(target=work, daemon=True).start()
for line in sys.stdin:
    e = json.loads(line)
    if e["type"] == "user":
        queue.append(e["message"]["content"][-1].get("text", "image"))
    elif e["type"] == "control_response":
        rid = e["response"]["request_id"]
        replies[rid].answer = e
        replies[rid].set()
    elif e["request"]["subtype"] == "interrupt":
        queue.clear()
        stopped.set()
    elif e["request"]["subtype"] == "set_model":
        model = e["request"]["model"]
"""
JOB = "import sys, time; print('job', sys.argv[1], flush=True); time.sleep(float(sys.argv[2]))"


def put(path: Path, data: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")


@pytest.fixture
def root(tmp_path: Path) -> Path:
    root = tmp_path / "root"
    put(root / "videos" / "goat" / "production.json", '{"title": "Goat", "cast": {}, "shots": []}')
    put(root / "videos" / "goat" / "type.txt", "what-if\n")
    put(root / ".claude" / "skills" / "video-what-if" / "SKILL.md", "x")
    put(root / "raw" / "x.txt", "x")
    return root


@pytest.fixture
def make(root: Path, tmp_path: Path) -> Iterator[Callable[..., Chats]]:
    made: list[Chats] = []
    script = tmp_path / "fake.py"
    put(script, FAKE)

    def one(seconds: str = "0") -> Chats:
        def job(_: Path, kind: str, action: str, slug: str) -> list[str]:
            return [sys.executable, "-c", JOB, slug, seconds]

        def command(_: Path, data: Path, model: str, session: str | None) -> list[str]:
            return [sys.executable, str(script), model, session or ""]

        jobs = Jobs(root, job, tmp_path / "logs")
        made.append(Chats(root, jobs, tmp_path / "data", command))
        return made[-1]

    yield one
    for chats in made:
        chats.close()
        chats.runner.jobs.stop()


def until(chats: Chats, talk: str, kind: str, after: int = 0, **match: Any) -> list[dict[str, Any]]:
    """Events after `after`, up to the first of this kind."""
    seen, end = [], time.monotonic() + 20
    for event in chats.events(talk, after, 0.1):
        if event:
            seen.append(event)
            if event["type"] == kind and all(event.get(k) == v for k, v in match.items()):
                return seen
        assert time.monotonic() < end, seen
    raise AssertionError(seen)


def finish(chats: Chats, talk: str, after: int = 0) -> list[dict[str, Any]]:
    return until(chats, talk, "turn", after, state="finished")


def of(events: list[dict[str, Any]], kind: str) -> list[dict[str, Any]]:
    return [e for e in events if e["type"] == kind]


# ---- conversations ----
def test_message_stream_and_text_pieces(make: Callable[..., Chats]) -> None:
    chats = make()
    talk = chats.create("haiku")["id"]
    info = chats.send(talk, " Salut, ce  faci ", film="goat")
    assert info["busy"] and info["title"] == "Salut, ce faci"
    seen = finish(chats, talk)
    assert of(seen, "user")[0]["film"] == "goat"
    message = of(seen, "message")[0]
    assert message["text"] == "haiku s-1 faci"
    assert seen[-1]["ok"] and not seen[-1]["stopped"] and not chats.list()[0]["busy"]
    numbers = [e["seq"] for e in seen if "seq" in e]
    assert numbers == list(range(1, len(numbers) + 1))
    for piece in of(seen, "text"):
        assert piece["id"] == message["id"] and "seq" not in piece


def test_reload_in_the_middle_of_an_answer_misses_nothing(make: Callable[..., Chats]) -> None:
    chats = make()
    talk = chats.create()["id"]
    chats.send(talk, "wait")
    first = until(chats, talk, "text")
    while chats.get(talk).live and "and" not in str(chats.get(talk).live):
        time.sleep(0.01)
    after = max(e["seq"] for e in first if "seq" in e)
    piece = until(chats, talk, "text", after)[-1]
    assert (piece["at"], piece["delta"]) == (0, "started and ")
    chats.stop(talk)
    # the unfinished text may come first, as a piece without a number
    assert [e["seq"] for e in finish(chats, talk, after) if "seq" in e][0] == after + 1


def test_messages_while_working_then_stop_keeps_the_session(make: Callable[..., Chats]) -> None:
    chats = make()
    talk = chats.create()["id"]
    chats.send(talk, "wait")
    until(chats, talk, "text")
    chats.send(talk, "a second message")
    child = chats.get(talk).child
    chats.stop(talk)
    seen = finish(chats, talk)
    assert seen[-1]["stopped"] and not seen[-1]["error"] and not of(seen, "error")
    assert of(seen, "message")[0]["text"] == "started and "  # what was written stays
    chats.send(talk, "again")
    assert of(finish(chats, talk, seen[-1]["seq"]), "message")[0]["text"].endswith("again")
    assert chats.get(talk).child is child


def test_deaf_process_is_ended_by_stop(
    make: Callable[..., Chats], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(chat, "STOP_WAIT", 0.3)
    chats = make()
    talk = chats.create()["id"]
    chats.send(talk, "hang")
    until(chats, talk, "text")
    chats.stop(talk)
    seen = finish(chats, talk)
    assert seen[-1]["stopped"] and not of(seen, "error")
    chats.send(talk, "after")
    assert of(finish(chats, talk, seen[-1]["seq"]), "message")[0]["text"] == "opus s-1 after"


def test_broken_and_unknown_lines_are_skipped(make: Callable[..., Chats]) -> None:
    chats = make()
    talk = chats.create()["id"]
    chats.send(talk, "broken fine")
    seen = finish(chats, talk)
    assert seen[-1]["ok"] and of(seen, "message")[0]["text"].endswith("fine")


def test_crash_is_told_and_the_next_message_resumes(make: Callable[..., Chats]) -> None:
    chats = make()
    talk = chats.create()["id"]
    chats.send(talk, "crash")
    seen = finish(chats, talk)
    assert "fatal: boom" in of(seen, "error")[0]["message"]
    assert not seen[-1]["ok"] and of(seen, "message")[0]["text"] == "half a "
    chats.send(talk, "back")
    assert finish(chats, talk, seen[-1]["seq"])[-1]["ok"]


def test_restart_of_the_panel(make: Callable[..., Chats], tmp_path: Path) -> None:
    chats = make()
    talk = chats.create("sonnet")["id"]
    chats.send(talk, "one")
    last = finish(chats, talk)[-1]["seq"]
    chats.rename(talk, "  Capra   mea ")
    chats.close()
    put(tmp_path / "data" / ("f" * 32) / "meta.json", "{broken")
    put(tmp_path / "data" / "not-ours" / "meta.json", "{}")
    with (tmp_path / "data" / talk / "events.jsonl").open("a") as file:
        file.write(json.dumps({"seq": last + 1, "type": "user", "text": "x"}) + '\n{"seq": 9')
    again = make()
    assert [(t["id"], t["title"], t["model"]) for t in again.list()] == [
        (talk, "Capra mea", "sonnet")
    ]
    lost = finish(again, talk, last)
    assert not lost[-1]["ok"] and lost[-1]["error"]  # the answer that never came
    again.send(talk, "two")
    seen = finish(again, talk, lost[-1]["seq"])
    assert of(seen, "message")[0]["text"] == "sonnet s-1 two"


def test_open_processes_are_limited(
    make: Callable[..., Chats], monkeypatch: pytest.MonkeyPatch
) -> None:
    chats = make()
    a, b, c = (chats.create()["id"] for _ in range(3))
    chats.send(a, "one")
    finish(chats, a)
    chats.send(b, "wait")
    chats.send(c, "wait")  # takes the place of a, which is quiet
    assert chats.get(a).child is None
    with pytest.raises(ChatError) as full:
        chats.send(a, "x")
    assert full.value.status == 409
    monkeypatch.setattr(chat, "MAX_WAITING", 1)
    with pytest.raises(ChatError):
        chats.send(b, "x")


def test_quiet_process_is_closed(
    make: Callable[..., Chats], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(chat, "QUIET", 0.2)
    chats = make()
    talk = chats.create()["id"]
    chats.send(talk, "one")
    last = finish(chats, talk)[-1]["seq"]
    end = time.monotonic() + 10
    while chats.get(talk).child and time.monotonic() < end:
        time.sleep(0.05)
    assert chats.get(talk).child is None
    assert finish(chats, talk)[-1]["seq"] == last  # the history comes from the file


def test_history_is_shortened(make: Callable[..., Chats], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(chat, "MAX_FILE", 2000)
    chats = make()
    talk = chats.get(chats.create()["id"])
    for n in range(100):
        talk.add({"type": "notice", "text": str(n)})
    kept = talk.load()
    assert kept[-1]["seq"] == 100 and len(kept) < 40
    assert (talk.folder / "events.jsonl").stat().st_size <= 2000


def test_model_change(make: Callable[..., Chats]) -> None:
    chats = make()
    talk = chats.create()["id"]
    chats.send(talk, "one")
    last = finish(chats, talk)[-1]["seq"]
    assert chats.set_model(talk, "haiku")["model"] == "haiku"
    chats.send(talk, "two")
    assert of(finish(chats, talk, last), "message")[0]["text"].startswith("haiku ")
    with pytest.raises(ChatError):
        chats.set_model(talk, "gpt; rm")


PNG = base64.b64encode(b"\x89PNG\r\n\x1a\nrest").decode()


@pytest.mark.parametrize(
    ("text", "images", "film"),
    [
        ("", [], None),
        ("x" * 20_001, [], None),
        ("/config theme=dark", [], None),
        ("/ x", [], None),
        ("x", [], "../raw"),
        ("x", [], ["goat"]),
        ("x", "no", None),
        ("x", [{"type": "image/svg+xml", "data": PNG}], None),
        ("x", [{"type": "image/jpeg", "data": PNG}], None),
        ("x", [{"type": "image/png", "data": "***"}], None),
        ("x", [{"type": "image/png", "data": "A" * 7_100_000}], None),
        ("x", [{"type": "image/png", "data": PNG}] * 7, None),
    ],
)
def test_refused_messages(make: Callable[..., Chats], text: str, images: Any, film: Any) -> None:
    chats = make()
    talk = chats.create()["id"]
    with pytest.raises(ChatError):
        chats.send(talk, text, images, film)
    assert chats.get(talk).child is None


def test_what_reaches_claude(make: Callable[..., Chats], monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[dict[str, Any]] = []
    real = chat.Child.send

    def spy(self: chat.Child, data: dict[str, Any]) -> None:
        sent.append(data)
        real(self, data)

    monkeypatch.setattr(chat.Child, "send", spy)
    chats = make()
    talk = chats.create()["id"]
    image = {"name": "a.png", "type": "image/png", "data": PNG}
    chats.send(talk, "/video-what-if see @C:/secret.txt", [image], "goat")
    context, picture, words = sent[-1]["message"]["content"]
    assert context["text"] == "[Panel: open film: videos/goat/]"
    assert picture["source"]["media_type"] == "image/png"
    assert "@C:" not in words["text"] and words["text"].startswith("/video-what-if ")
    assert of(finish(chats, talk), "user")[0]["images"] == ["a.png"]


# ---- permissions ----
def test_guard_answers_the_hook(make: Callable[..., Chats]) -> None:
    chats = make()
    talk = chats.create()["id"]
    chats.send(talk, "write raw/x.md")
    seen = finish(chats, talk)
    assert of(seen, "denied")[0]["id"] == "w1" and not of(seen, "tool_done")[0]["ok"]
    assert '"permissionDecision": "deny"' in of(seen, "tool_done")[0]["output"]
    chats.send(talk, "write videos/goat/x.md")
    seen = finish(chats, talk, seen[-1]["seq"])
    assert not of(seen, "denied") and of(seen, "tool_done")[0]["output"] == "{}"


@pytest.mark.parametrize(
    "path",
    [
        "raw/x.md",
        "src/a.md",
        "videos/../raw/x.md",
        "videos/goat/../../CLAUDE.md",
        "videos\\..\\raw\\x.md",
        "C:/x.md",
        "C:x.md",
        "//server/share/x.md",
        "\\\\server\\share\\x.md",
        "\\\\?\\C:\\x.md",
        "~/x.md",
        "videos/x.md",
        "videos/goat/gen.py",
        "videos/goat/page.html",
        "videos/goat/a.md.js",
        "videos/goat/CLAUDE.md",
        "videos/goat/build/page/x.json",
        "videos/goat/BUILD/x.json",
        "videos/goat/.claude/settings.json",
        "videos/goat/.env",
        "videos/goat/.env.md",
        "videos/goat/x.md:stream.md",
        "videos/goat/x.py.",
        "videos/goat/build./x.md",
        "videos/goat/x\0.md",
        ".claude/agents/video-writer.md",
        ".studio_cache/chat/settings.json",
        "",
        None,
    ],
)
def test_refused_writes(root: Path, path: object) -> None:
    for tool in ("Write", "Edit"):
        with pytest.raises(chat_guard.Denied):
            chat_guard.check(root, tool, {"file_path": path, "content": "x"})


def test_allowed_writes(root: Path) -> None:
    for path in (
        "videos/goat/lines.md",
        "videos/new/scripts/a.md",
        str(root / "videos/goat/a.txt"),
    ):
        chat_guard.check(root, "Write", {"file_path": path, "content": "x"})


def test_links_do_not_lead_out(root: Path) -> None:
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(root / "raw"), str(root / "videos" / "goat" / "out"))
    else:
        (root / "videos" / "goat" / "out").symlink_to(root / "raw")
    os.link(root / "raw" / "x.txt", root / "videos" / "goat" / "hard.txt")
    for path in ("videos/goat/out/x.txt", "videos/goat/hard.txt"):
        with pytest.raises(chat_guard.Denied):
            chat_guard.check(root, "Write", {"file_path": path, "content": "x"})


@pytest.mark.parametrize(
    ("tool", "given"),
    [
        ("Read", {"file_path": "videos/goat/.env"}),
        ("Read", {"file_path": ".ENV.local"}),
        ("Read", {"file_path": "../x.txt"}),
        ("Read", {"file_path": ".git/config"}),
        ("Grep", {"pattern": "x", "path": ".."}),
        ("Grep", {"pattern": "x", "glob": "**/.env"}),
        ("Glob", {"pattern": "../*"}),
        ("Glob", {"pattern": "C:/*"}),
        ("Skill", {"skill": "update-config"}),
        ("Skill", {"skill": "video-what-if", "args": "@C:/x"}),
        ("Agent", {"prompt": "hi", "isolation": "worktree"}),
        ("Agent", {"prompt": "read @../x"}),
        ("Bash", {"command": "echo"}),
        ("PowerShell", {}),
        ("WebFetch", {}),
        ("mcp__other__studio", {}),
        ("NewTool", {}),
    ],
)
def test_refused_tools(root: Path, tool: str, given: dict[str, Any]) -> None:
    with pytest.raises(chat_guard.Denied):
        chat_guard.check(root, tool, given)


def test_allowed_tools(root: Path, tmp_path: Path) -> None:
    results = tmp_path / "session" / "tool-results"
    put(results / "a.txt", "x")
    chat_guard.check(root, "Read", {"file_path": str(results / "a.txt")}, results)
    chat_guard.check(root, "Read", {"file_path": "raw/x.txt"})
    chat_guard.check(root, "Glob", {"pattern": "videos/**/*.md"})
    chat_guard.check(root, "Grep", {"pattern": "a:b|/x"})
    chat_guard.check(root, "Skill", {"skill": "video-what-if", "args": "a@b.ro"})
    chat_guard.check(root, "Agent", {"prompt": "write"})


@pytest.mark.parametrize(
    "film",
    [
        [],
        {"cast": {"../../x": {}}},
        {"shots": [{"id": "../x"}]},
        {"shots": [{"lines": [{"who": "a/b"}]}]},
        {"shots": [{"lines": [{"who": "a", "wav": "../../raw/x.wav"}]}]},
        {"shots": [{"lines": [{"who": "a", "wav": "C:/x.wav"}]}]},
    ],
)
def test_production_cannot_name_outside_files(root: Path, film: object) -> None:
    given = {"file_path": "videos/goat/production.json", "content": json.dumps(film)}
    with pytest.raises(chat_guard.Denied):
        chat_guard.check(root, "Write", given)
    put(root / "videos" / "goat" / "production.json", json.dumps(film))  # made by someone else
    with pytest.raises(chat_guard.Denied):
        chat_studio.parse(root, films.command, {"action": "plan", "film": "goat"})


def test_edit_of_production_is_checked_as_a_whole(root: Path) -> None:
    given = {"file_path": "videos/goat/production.json", "old_string": '"cast": {}'}
    chat_guard.check(root, "Edit", {**given, "new_string": '"cast": {"ana": {}}'})
    for bad in ({"new_string": '"cast": {"../a": {}}'}, {"old_string": "nope", "new_string": "x"}):
        with pytest.raises(chat_guard.Denied):
            chat_guard.check(root, "Edit", {**given, **bad})


def test_command_line(root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put(
        root / ".claude" / "agents" / "video-director.md",
        "---\nname: video-director\ndescription: Directs\nmodel: opus\n"
        "tools: Read, Bash, WebFetch\n---\nYou direct.\n---\nMore.\n",
    )
    monkeypatch.setattr(chat_setup.shutil, "which", lambda _: "claude")
    args = chat_setup.command(root, tmp_path / "d", "haiku", "s-1")

    def value(flag: str) -> str:
        return args[args.index(flag) + 1]

    assert value("--setting-sources") == "project" and value("--permission-mode") == "dontAsk"
    assert value("--model") == "haiku" and value("--resume") == "s-1"
    assert not {"Bash", "WebFetch"} & set(value("--tools").split(","))
    assert value("--allowedTools").split(",") == [
        "Agent",
        "Edit(videos/**)",
        "mcp__studio__studio",
        "Skill(video-what-if)",
    ]
    assert "--strict-mcp-config" in args and not any("dangerously" in a for a in args)
    director = json.loads(Path(value("--agents")).read_text())["video-director"]
    assert director["tools"] == ["Read", "mcp__studio__studio"] and director["model"] == "opus"
    assert director["prompt"].startswith("You direct.\n---\nMore.")
    assert "Read(**/.env)" in Path(value("--settings")).read_text()
    assert "--resume" not in chat_setup.command(root, tmp_path / "d", "opus", None)


def test_environment_without_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "CLAUDE_CODE_USE_BEDROCK"):
        monkeypatch.setenv(name, "x")
    env = chat_setup.environment()
    assert not [k for k in env if k.startswith("ANTHROPIC_") or "BEDROCK" in k]


# ---- studio commands ----
def test_studio_job_and_stop(make: Callable[..., Chats]) -> None:
    chats = make("0")
    talk = chats.create()["id"]
    chats.send(talk, "studio")
    seen = finish(chats, talk)
    assert of(seen, "job") == [{**of(seen, "job")[0], "id": "j1", "state": "running"}]
    assert "job goat" in of(seen, "tool_done")[0]["output"]
    assert of(seen, "tool")[0]["label"] == "Planifică filmul: goat"

    slow = make("60")
    talk = slow.create()["id"]
    slow.send(talk, "studio")
    until(slow, talk, "job", state="running")
    slow.stop(talk)
    assert finish(slow, talk)[-1]["stopped"]
    process = slow.runner.jobs.process
    assert process and process.wait(timeout=10) is not None


def test_studio_shares_the_panel_queue(make: Callable[..., Chats]) -> None:
    chats = make("1.5")
    chats.runner.jobs.start("goat", "stills", None)
    told: list[str] = []
    given = {"action": "plan", "film": "goat"}
    text, ok = chats.runner.run(given, threading.Event(), told.append)
    assert ok and told == ["queued", "running"] and "[exit 0]" in text


@pytest.mark.parametrize(
    "given",
    [
        None,
        {"action": "rm"},
        {"action": "script", "film": "goat"},
        {"action": "plan", "film": "../raw"},
        {"action": "plan", "film": "goat", "cwd": "x"},
        {"action": "plan", "film": "goat", "options": {"shot": "1"}},
        {"action": "stills", "film": "goat", "options": {"shot": "1 --x"}},
        {"action": "stills", "film": "goat", "options": {"at": "0;1"}},
        {"action": "check", "film": "goat"},
        {"action": "voices", "film": "goat", "options": {"only": "a/b"}},
        {"action": "voices", "film": "goat", "options": {"n": True}},
        {"action": "voices", "film": "goat", "options": {"use": {"a": "1"}}},
        {"action": "variety_deal", "options": {"type": "x"}},
        {"action": "variety_used", "film": "goat", "options": {"note": "a\nb"}},
    ],
)
def test_refused_studio_calls(root: Path, given: object) -> None:
    with pytest.raises(chat_guard.Denied):
        chat_studio.parse(root, films.command, given)


def test_studio_command_lines(root: Path) -> None:
    def args(action: str, **options: Any) -> list[str]:
        given = {"action": action, "film": "goat", "options": options}
        return chat_studio.parse(root, films.command, given).args

    assert args("stills", shot="07,09", at="0,0.5")[-4:] == [
        "stills",
        "videos/goat",
        "--shot=07,09",
        "--at=0,0.5",
    ]
    assert args("voices", only="ana,bo", n=4, use={"ana": 2})[-4:] == [
        "videos/goat",
        "--only=ana,bo",
        "--n=4",
        "--use=ana=2",
    ]
    assert args("variety_rejected", text="--help")[-2:] == ["--", "--help"]
    assert args("variety_used", habit="h-1", note="x")[-4:] == [
        "--note=x",
        "--habit=h-1",
        "--",
        "goat",
    ]


# ---- events and addresses ----
def test_translator_files_agents_and_limits(root: Path) -> None:
    seen: list[dict[str, Any]] = []
    translate = Translator(root, seen.append)

    def step(name: str, given: dict[str, Any], result: dict[str, Any], **more: Any) -> None:
        use = {"type": "tool_use", "id": name, "name": name, "input": given}
        translate.feed({"type": "assistant", "message": {"content": [use]}, **more})
        back = {"type": "tool_result", "tool_use_id": name, "content": "ok"}
        translate.feed({"type": "user", "message": {"content": [back]}, "tool_use_result": result})

    path = str(root / "videos" / "goat" / "a.md")
    patch = [{"lines": [" one", "-two", "+three"]}]
    step("Edit", {"file_path": path}, {"filePath": path, "structuredPatch": patch})
    change = of(seen, "file")[0]
    assert change["path"] == "videos/goat/a.md" and (change["added"], change["removed"]) == (1, 1)
    assert change["diff"] == [[" ", "one"], ["-", "two"], ["+", "three"]]
    made = {"type": "create", "filePath": path, "structuredPatch": [], "content": "x\n" * 400}
    step("Write", {"file_path": path}, made, parent_tool_use_id="a1")
    assert of(seen, "file")[1]["cut"] and of(seen, "tool")[1]["agent"] == "a1"
    step("Agent", {"subagent_type": "video-writer", "description": "Scrie"}, {})
    assert [a["state"] for a in of(seen, "agent")] == ["started", "finished"]
    thinking = {"content": [{"type": "thinking", "thinking": "secret"}]}
    count = len(seen)
    translate.feed({"type": "assistant", "message": thinking})
    translate.feed({"type": "system", "subtype": "hook_response", "output": "x"})
    for used in (0.3, 0.9, 0.91):
        windows = {"five_hour": {"utilization": used, "resetsAt": 5}}
        info = {"status": "allowed", "unifiedWindows": windows}
        translate.feed({"type": "rate_limit_event", "rate_limit_info": info})
    assert [e["type"] for e in seen[count:]] == ["limit"]


def test_addresses(make: Callable[..., Chats]) -> None:
    chats = make()

    def post(path: str, **body: Any) -> tuple[int, dict[str, Any]]:
        return chat_http.answer(chats, "POST", "/api/chats" + path, json.dumps(body).encode())

    status, talk = post("", model="haiku")
    assert status == 201
    assert post(f"/{talk['id']}/send", text="salut")[0] == 202
    finish(chats, talk["id"])
    assert post(f"/{talk['id']}/title", title="Nou")[1]["title"] == "Nou"
    assert post(f"/{talk['id']}/model", model="opus")[1]["model"] == "opus"
    assert post(f"/{talk['id']}/stop")[0] == 202
    assert post("/../../x/send", text="x")[0] == 404 and post("/x/y")[0] == 404
    assert chat_http.answer(chats, "POST", "/api/chats", b"[")[0] == 400
    status, listed = chat_http.answer(chats, "GET", "/api/chats")
    assert status == 200 and listed["chats"][0]["title"] == "Nou"
    assert listed["commands"] == ["video-what-if", "compact", "context", "usage"]

    wrote: list[bytes] = []

    def write(data: bytes) -> None:
        wrote.append(data)
        if b'"finished"' in data:
            raise ConnectionResetError  # the page left

    chat_http.stream(chats, talk["id"], "1", write)
    assert wrote[0].startswith(b"id: 2\ndata: {") and wrote[0].endswith(b"\n\n")
    assert chats.get(talk["id"]).watchers == 0
    with pytest.raises(ChatError):
        chat_http.stream(chats, "x", "", write)
