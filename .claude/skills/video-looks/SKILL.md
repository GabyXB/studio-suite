---
name: video-looks
description: Draws one scene (shapes, titles, captions from production.json) in any of many animation styles - whiteboard, chalkboard, notepad, blueprint and more. Use for /video-looks <idea> or when the user asks for a film "in stil ..." one of these looks.
---

# /video-looks <idea>  (style L)

No voice: titles and captions carry the text. Show them to the user and wait for a yes before any
video. When `style.txt` names a look (first word), that is `look`.

Input: `videos/<slug>/production.json`, output `final.mp4` 1080x1920, 30 fps. Code draws everything.
Start from `examples/ceai/production.json`. 

```bash
uv run python .claude/skills/video-looks/scripts/looks.py plan|stills|video|check videos/<slug>
uv run python .claude/skills/video-looks/scripts/looks.py sheet videos/<slug> videos/<slug>/build/looks.jpg
```

Data: `look` (a name from the list below); `shots[]` with `dur`, optional `title`, `caption`, `items[]`.
An item is `d` (SVG path, each subpath starts with `M`) and optionally `fill`, `ink` (line colour), `w`
(line width), `at` and `draw` (seconds: when it appears, how long it draws itself; `draw` 0 = already
there), `x`, `y`, `rot`, and `move` `[dx, dy]` / `turn` (degrees) done in `moving` seconds.
Keep drawings between y 480 and 1300; title sits at y 340, caption at y 1420.

Looks: `LOOKS.<name>` in `assets/*.js`.

Techniques and colours partly from deenukhan/animation-styles (MIT, (c) 2026 Deenu Khan).
Some ideas from Vincentwei1021/mg-styles-15 (MIT, (c) 2026 Vincentwei1021). Sound notes: docs/SUNET.md.
State: implemented, not proven on film (stills looked at; no video rendered).
