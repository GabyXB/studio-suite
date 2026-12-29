---
name: video-what-if
description: Makes a 28-40 s vertical 3D cartoon explainer that starts from a silly question about an animal and its food, answers it with a real verified fact, then pushes the logic until the animal turns into a machine. Use for /video-what-if <idea>, or for "if a <animal> ate nothing but <thing>" and other absurd what-if shorts.
---

# /video-what-if <idea>

Input: an animal and a food, or only an animal. Output: `videos/<slug>/final.mp4`, 1080x1920, 30 fps.

**The type in one sentence:** a child's question is shown coming true, corrected by a real fact that is stranger than the question, then abused until something explodes.

Protect these three:
1. The answer is **true and checked**. Without it this is only noise.
2. The first 5 seconds show the transformation the question asks about, not a talking animal.
3. The final machine is a pun on the animal's name, planted from second 0 by the sign in the garden.

`S` is this skill's folder. Run from the project root. The builder reuses `video-common/scripts/film_builder.py`; keep that folder.

**Dialogue and expression, required:** read `.claude/skills/video-common/delivery.md` before writing lines. The script contains its delivery sheet, every spoken line gets its own direction, and faces, shots and sound act the same emotion. Show the user the lines before making voices, unless they asked for no stops.

**Order of work:** follow `.claude/skills/video-common/workflow.md` (writer, cold reader, user, director, scenes, voices, effects). Where a step below differs, that file wins.

## Steps
| # | Who | Reads | Leaves |
|---|---|---|---|
| 1 | you | `S/references/story-and-hooks.md`, section Facts | two sources for the fact; if they disagree, use the wording both support |
| 2 | `video-director` | `story-and-hooks.md`, `shot-library.md`, `sound.md` | `videos/<slug>/script.md` |
| 3 | `video-scene-creator` | `script.md`, `style-bible.md`, `S/examples/snail-rocket/production.json` | `production.json`, stills looked at |
| 4 | `video-vfx-writer` | `production.json`, `vfx-and-motion.md`, `sound.md` | effects, sounds, silences |
| 5 | you | `quality-check.md` | `final.mp4` and `videos/<slug>/type.txt` containing `what-if` |
| 6 | `video-director` | contact sheet | at most 5 fixes, two rounds |

If agents cannot be started, do the steps yourself in this order; the files in the table are all you need, the role descriptions in `.claude/agents/` are optional.

## Commands
```bash
uv run python S/scripts/whatif.py plan   videos/<slug>
uv run python S/scripts/whatif.py stills videos/<slug> [--shot 07 --at 0,0.5,1]
uv run python S/scripts/whatif.py video  videos/<slug> [--shots 01-06]
uv run python S/scripts/whatif.py check  videos/<slug>
```
Always in this order; look at the stills sheet before rendering and at frames of the film after it.

## Limits for every film
- 30-40 s, 15-20 shots, 55-80 spoken words. `check` wants 30-45 s, an average shot of 1.2-2.6 s, none over 3.6 s, and 1.8-3.4 words/s. The narrator talks fast, but the last 8-10 s have almost no speech.
- Question 0-4.5 s, answer 4.5-19 s, absurd turn 19-24 s, machine and chaos to the end.
- One narrator. Animals do not talk.
- One coloured word per phrase, in the colour of the thing it names.
- The food must have a visible colour or shape, the machine must be drawable with wheels, jets and a spoiler.
- The human is safe at the end: legs in the air is funny, an injury is not.
- No real brands: the pun may hint at a type of vehicle, never at a maker's name or badge.
- New animal, new food, new pun each time: the ten ideas in `story-and-hooks.md` are seeds, so find your own ending even when you use one. The references' own animals, puns and safari keeper are off limits.

## Files
`style-bible.md` look and the `production.json` format · `story-and-hooks.md` structures, hooks, ideas, facts · `shot-library.md` 14 shots · `vfx-and-motion.md` · `sound.md` · `quality-check.md` · `sources.md` · `examples/snail-rocket/` a full production.
