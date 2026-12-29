---
name: video-visual-essay
description: Makes a 30-45 s vertical narrated visual essay - one idea about something ordinary, a few photographed-looking 3D objects used as metaphors, very few words, one accent colour, one full second of silence before the answer. Use for /video-visual-essay <idea>, or for "why does <an ordinary thing> feel like that", watch-advert style or monochrome object essays.
---

# /video-visual-essay <idea>

Input: a thing or a feeling ("a queue", "a door handle", "silence"). Output: `videos/<slug>/final.mp4`, 1080x1920, 30 fps.

**The type in one sentence:** an ordinary object is filmed like a product, shown to hold something you never noticed, and comes back changed at the end.

Protect these five:
1. **One idea, one hero object.** It transforms through the film and returns changed.
2. **The last image answers without the words.** Mute it: the change must still read.
3. **One accent colour** (amber `#ffab57` / `#c85a0a`), and it means one thing all film long.
4. **One full second of digital silence** right before the answer (`check` measures it).
5. **Few words:** 55-75 spoken, never more than 7 on screen.

`S` is this skill's folder. Run from the project root. The builder reuses `video-common/scripts/film_builder.py`; keep that folder.

**Dialogue and expression, required:** read `.claude/skills/video-common/delivery.md` before writing lines. The script contains its delivery sheet, every spoken line gets its own direction, and faces, shots and sound act the same emotion. Show the user the lines before making voices, unless they asked for no stops.

**Order of work:** follow `.claude/skills/video-common/workflow.md` (writer, cold reader, user, director, scenes, voices, effects). Where a step below differs, that file wins.

## Steps
| # | Reads | Leaves |
|---|---|---|
| 1 | `S/references/story-and-hooks.md` | hook, turn, last image; two sources for every factual sentence |
| 2 | `shot-library.md`, `style-bible.md`, `S/examples/empty-chair/production.json` | `videos/<slug>/production.json` |
| 3 | `vfx-and-motion.md`, `sound.md` | transitions, sounds, the silent shot |
| 4 | `plan`, then `stills` (open the sheet), 3-4 rounds | a sheet with nothing cut, hidden or tiny |
| 5 | `quality-check.md` | `final.mp4` and `videos/<slug>/type.txt` containing `visual-essay` |

With agents: `video-director` does 1 and reviews at the end, `video-scene-creator` does 2 and 4, `video-vfx-writer` does 3. Without them, do it yourself in this order.

## Commands
```bash
uv run python S/scripts/essay.py plan   videos/<slug>
uv run python S/scripts/essay.py stills videos/<slug> [--shot 07 --at 0,0.5,1]
uv run python S/scripts/essay.py video  videos/<slug> [--shots 01-06]
uv run python S/scripts/essay.py check  videos/<slug>
```
Object catalogue in both looks: copy `S/examples/kit/production.json` to `videos/_kit/` and run `stills`.

## Limits for every film
- 30-45 s, 10-14 shots, average 2.0-4.2 s, none over 5.2 s, 1.1-2.4 words/s.
- Hook question complete by 3.5 s; answer in the last 6 s; then at least 2.5 s of hold (the answer and its hold may be two shots, so that none passes 5.2 s).
- Never the same transition more than twice.
- A claim about people or the world needs two sources; an interpretation is written as one ("a chair is...", not "studies show").
- A new idea each time. No empty chair unless asked: it is the example.

## Object kit
`chair figure measure orb dial door stairs blocks frame cup cairn key lamp wall` - fields in `style-bible.md`. Two looks: `dark`, `light`. A new object is one function in `KIT`, built from `sweep`, `lathe`, `slab`, `blob`: copy `S/assets/essay.html` to `videos/<slug>/page.html` and add it there (example: `videos/lift-button/page.html`, a call button and a pointing hand).

## Files
`style-bible.md` look and `production.json` format · `story-and-hooks.md` · `shot-library.md` 14 shots · `vfx-and-motion.md` · `sound.md` · `quality-check.md` · `sources.md` · `examples/empty-chair/` a full film.
