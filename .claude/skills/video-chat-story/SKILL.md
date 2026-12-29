---
name: video-chat-story
description: Style S5, a 15-30 s vertical short with reaction faces or a recorded voice, told as a dark message thread whose last message is the joke. Use for /video-chat-story <idea> or "text message story".
---

# /video-chat-story <idea>  (style S5)

Start from `examples/tupperware/production.json`. Write `S5` to `videos/<slug>/style.txt`.

```bash
uv run python .claude/skills/video-chat-story/scripts/chat-story.py plan|stills|video|check videos/<slug>
```

`chat.name` (and optional `chat.status`); 5-12 shots, one message each: `side` `them` or `me`, `say`
(14 words at most), `typing` seconds of dots, `dur`, `sfx` (`ping`, `sent`). `plan` refuses a message that
is too fast to read and a last message that is not held. The chat look is our own, no real app's.

Pictures or voice are required (`plan` refuses bubbles alone; the user found static text lame): at least
3 shots with `react` (`flat`, `shock`, `panic`, `angry`, `laugh`), or optional `lines` with a recorded `wav`
(`{"who", "text", "wav"}` plus `cast`). The face stays until the next one.

State: implemented, not proven on film.
