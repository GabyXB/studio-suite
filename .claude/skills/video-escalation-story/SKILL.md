---
name: video-escalation-story
description: Makes a 30-45 s vertical 3D cartoon comedy in which one small everyday lie, gift or mistake grows step by step until it is absurd, turns on who is trapped, and pays off a detail planted in the first 2 seconds. Use for /video-escalation-story <idea>, or for "it started with one little lie", "this got out of hand" and snowball-story shorts.
---

# /video-escalation-story <idea>

Input: one small lie, gift or mistake. Output: `videos/<slug>/final.mp4`, 1080x1920, 30 fps.

**The type in one sentence:** something tiny grows in scale, number, cost and people, until the person trapped by it changes places with the one who trapped them.

Protect these three:
1. **Every step is visibly bigger** than the last, and a meter on screen says how much.
2. **The turn reverses the trap.** Not only "it gets worse": somebody else is now stuck.
3. **The payoff object is on screen in the first 2 s** and stays visible on somebody until the end.

`S` is this skill's folder. Run from the project root. The builder reuses `video-common/scripts/film_builder.py`; keep that folder. No code is written per video: only `production.json`.

**Dialogue and expression, required:** read `.claude/skills/video-common/delivery.md` before writing lines. The script contains its delivery sheet, every spoken line gets its own direction, and faces, shots and sound act the same emotion. Show the user the lines before making voices, unless they asked for no stops.

**Order of work:** follow `.claude/skills/video-common/workflow.md` (writer, cold reader, user, director, scenes, voices, effects). Where a step below differs, that file wins.

## Steps
| # | Who | Reads | Leaves |
|---|---|---|---|
| 1 | you | `S/references/story-and-hooks.md` | `videos/<slug>/script.md`: lie, 6+ steps with their numbers, turn, payoff |
| 2 | `video-scene-creator` | `script.md`, `style-bible.md`, `shot-library.md`, `S/examples/homegrown/production.json` | `production.json`, stills looked at |
| 3 | `video-vfx-writer` | `vfx-and-motion.md`, `sound.md` | meters, effects, sounds, silences |
| 4 | you | `quality-check.md` | `final.mp4`, `videos/<slug>/type.txt` containing `escalation-story` |

If agents cannot be started, do the steps yourself.

## Commands
```bash
uv run python S/scripts/escalation.py plan   videos/<slug>
uv run python S/scripts/escalation.py stills videos/<slug> [--shot 07 --at 0,0.6,1.3]
uv run python S/scripts/escalation.py video  videos/<slug>
uv run python S/scripts/escalation.py check  videos/<slug>
```
Look at the stills sheet before rendering.

## Limits for every film
- 35-45 s, 18-25 shots, 80-110 words. `check` wants an average shot of 1.4-2.6 s, none over 3.8 s, 1.5-3.0 words/s.
- At least 6 steps. No number on the meter may stay the same or shrink until after the turn.
- Narrator is the person who started it, first person, past tense. Other people say 1-4 words.
- Original premise and characters; no real brands or people; nobody gets hurt.
- The example (a tomato "I grew") is taken: do not remake it.

## Files
`references/`: style-bible (look and the `production.json` format) · story-and-hooks · shot-library (15 shots) · vfx-and-motion · sound · quality-check · sources. `examples/homegrown/`: finished film; `make.py` writes its `production.json`.
