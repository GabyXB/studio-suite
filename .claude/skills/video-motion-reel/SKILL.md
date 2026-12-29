---
name: video-motion-reel
description: Makes a 30-45 s vertical typographic motion-design film in flat colour where every word or shape turns into the next one, with a small story, sound on every hit and a loop back to frame 0; for intros, adverts and portfolio reels. Use for /video-motion-reel <idea>, or for "kinetic typography", "motion reel", "animated text ad" or "shape morphing video".
---

# /video-motion-reel <idea>

Input: a short story, a product or a name. Output: `videos/<slug>/final.mp4`, 1080x1920, 30 fps.

**The type in one sentence:** a question is set in huge type, one small object carries it through transformations, and the last one answers it and turns back into the first frame.

Protect these three:
1. **A story**: question or tension on screen at frame 0, a turn, an ending that changes the meaning of the first thing seen.
2. **Every change is a transformation** (no cuts to a new picture, no fades), at least 8 different kinds.
3. **Big type only** (64 px floor, headlines 170-450), one idea per shot, 4 colours.

`S` is this skill's folder. Run from the project root. The builder reuses `video-common/scripts/film_builder.py`; keep that folder. No JavaScript is written per video: only `production.json`.

**Dialogue and expression, required:** read `.claude/skills/video-common/delivery.md` before writing lines. The script contains its delivery sheet, every spoken line gets its own direction, and faces, shots and sound act the same emotion. Show the user the lines before making voices, unless they asked for no stops.

**Order of work:** follow `.claude/skills/video-common/workflow.md` (writer, cold reader, user, director, scenes, voices, effects). Where a step below differs, that file wins.

## Steps
| # | Who | Reads | Leaves |
|---|---|---|---|
| 1 | you | `S/references/story-and-hooks.md` | `videos/<slug>/script.md`: hook, turn, ending, the hero object; two sources for any fact or product claim |
| 2 | you | `shot-library.md`, `style-bible.md`, `S/examples/full-stop/production.json` | `production.json` |
| 3 | you | `vfx-and-motion.md`, `sound.md` | `plan`, then `stills`; open the sheet; 2-4 rounds. The sheet shows 60% of each shot: also look near the end (`--shot 03 --at 2.4`), where the last words land |
| 4 | you | `quality-check.md` | `final.mp4` and `videos/<slug>/type.txt` containing `motion-reel` |

`video-director`, `video-scene-creator`, `video-vfx-writer` may do steps 1-3; not required.

## Commands
```bash
uv run python S/scripts/motion-reel.py plan   videos/<slug>
uv run python S/scripts/motion-reel.py stills videos/<slug> [--shot 07 --at 0,0.2,0.4]
uv run python S/scripts/motion-reel.py video  videos/<slug> [--shots 01-06]
uv run python S/scripts/motion-reel.py check  videos/<slug>
```
`"voice": false` in `production.json` makes a text-only film (lines still set the timing).

## Limits for every film
- 30-45 s; 12-18 shots; average 1.2-2.8 s, longest 3.8 s; voice 1.2-3.0 words/s.
- Nothing needed in the top 220 px, bottom 380 px, or right 120 px between y 1000 and 1600.
- Frame 0 is readable with sound off. Last shot has `"out"` so the film loops.
- One hero element with one `id` survives most shots.
- Own words and drawings; an advert uses only the client's own product, name and claims. No other brands.

## Files
`references/`: `style-bible.md` (look and the exact `production.json` format) · `story-and-hooks.md` · `shot-library.md` · `vfx-and-motion.md` · `sound.md` · `quality-check.md` · `sources.md`. `examples/full-stop/` is a full production.

## State
Tested in one render: `examples/full-stop` (31.0 s, all checks OK).
**Not tested:** `"voice": false`; the advert snippet; `path:` and `glyph:` written by hand; enters `flip`, `type`, `draw`; exits `sink`, `fly`, and `pop`/`fall` set by hand; loops `spin`, `float`; a film other than the example. The voice was not listened to.
