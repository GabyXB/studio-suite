---
name: video-scene-build
description: Makes a 30-45 s vertical video where one 3D diorama turns from flat plastic into a cinematic night, one named rendering technique at a time, with a wipe line, step cards, and a creature that was hidden in the scene from frame 0. Use for /video-scene-build <idea>, or for "before/after build-up", "watch this scene light up step by step" and "name these graphics techniques" shorts.
---

# /video-scene-build <idea>

Input: a place, and optionally what is hidden in it. Output: `videos/<slug>/final.mp4`, 1080x1920, 30 fps.

**The type in one sentence:** the same scene gets richer ten times in front of the viewer, each change named on a card, and the last change shows that something in it was never what it looked like.

Protect these three:
1. Every step is **visible**: the camera goes where the change can be seen before the wipe crosses it.
2. The hidden thing is in frame 0 and reads as scenery (a rock, a hill). No glow, tail or open eye before the reveal.
3. The ending moves back to the exact picture of frame 0.

`S` is this skill's folder. Run from the project root. The builder reuses `video-common/scripts/film_builder.py`; keep that folder.

**Dialogue and expression, required:** read `.claude/skills/video-common/delivery.md` before writing lines. The script contains its delivery sheet, every spoken line gets its own direction, and faces, shots and sound act the same emotion. Show the user the lines before making voices, unless they asked for no stops.

**Order of work:** follow `.claude/skills/video-common/workflow.md` (writer, cold reader, user, director, scenes, voices, effects). Where a step below differs, that file wins.

## Steps
| # | Who | Reads | Leaves |
|---|---|---|---|
| 1 | you | `S/references/story-and-hooks.md` | hidden thing, turn, last line; check any new technical claim in two sources |
| 2 | `video-director` | `story-and-hooks.md`, `shot-library.md`, `sound.md` | `videos/<slug>/script.md` |
| 3 | `video-scene-creator` | `script.md`, `style-bible.md`, `S/examples/whale-light/gen.py` | `videos/<slug>/scene.js` (only if the place is new), `production.json`, stills looked at |
| 4 | `video-vfx-writer` | `production.json`, `vfx-and-motion.md`, `sound.md` | wipes, flashes, sounds, silences |
| 5 | you | `quality-check.md` | `final.mp4` and `videos/<slug>/type.txt` containing `scene-build` |
| 6 | `video-director` | contact sheet | at most 5 fixes, two rounds |

If agents cannot be started, do the steps yourself in this order.

## Commands
```bash
uv run python .claude/skills/video-common/scripts/voices.py videos/<slug>   # acted voice from cast.persona and every line's how; then plan again
uv run python S/scripts/scenebuild.py plan   videos/<slug>
uv run python S/scripts/scenebuild.py stills videos/<slug> [--shot 07 --at 0,0.9,1.9]
uv run python S/scripts/scenebuild.py video  videos/<slug> [--shots 01-06]
uv run python S/scripts/scenebuild.py check  videos/<slug>
```

## Ready scenes
`lighthouse` (island on a sleeping whale) and `cabin` (lake cabin, the hill is a dragon). Same ten flags, same cards, same creature controls. A new place is one function in `videos/<slug>/scene.js`; the script puts it into this film's page (see `style-bible.md`, "A new scene"). Never edit the package page for one film.

## Limits for every film
- 30-45 s, 14-18 shots, 60-80 spoken words (91 words gave 44 s). 8-10 steps of 2.4-3.1 s.
- One narrator. A step line is: technique name, then what you now see ("Fog. Far things fade away.").
- Card code is short, readable and true to what the page really does.
- The creature is friendly and asleep; nobody is hurt.
- New place, new creature, new lines each time. No food stand, no holiday room, no lettering or layout copied from the references.

## Files
`style-bible.md` look, `production.json` format, new scenes · `story-and-hooks.md` structures, hooks, ideas · `shot-library.md` 13 shots · `vfx-and-motion.md` · `sound.md` · `quality-check.md` · `sources.md` · `examples/whale-light/` finished film · `examples/cabin-dragon/` second scene (stills only).
