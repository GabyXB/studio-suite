---
name: video-mood-film
description: Makes a 25-45 s vertical film in one unbroken camera move through a painted wet night, with almost no words - one person, one vehicle, one lit window, and a small true turn told in a few text messages. Use for /video-mood-film <idea>, or for "one take", "atmospheric", "night drive", "quiet film without narration" shorts. Not for jokes with dialogue (escalation-story) or narrated ideas (visual-essay).
---

# /video-mood-film <idea>

Input: a small moment between two people who are apart. Output: `videos/<slug>/final.mp4`, 1080x1920, 30 fps.

**The type in one sentence:** the camera never cuts, the world is rain and light, and one light tells you what somebody will not say.

Protect these four:
1. **No cuts.** A "shot" is a stretch of the same take. The camera line goes through every key.
2. **A story you can retell.** Atmosphere alone is not enough: somebody hides something kind, and we see it before they admit it.
3. **At most 15 words on screen**, all as messages between the two people. No narrator, no captions, no moral.
4. **The last frame is the first frame** (same camera offset, same darkness).

`S` is this skill's folder. Run from the project root. The builder reuses `video-common/scripts/film_builder.py`.

**Order of work:** `.claude/skills/video-common/workflow.md`. There are no voices here, so skip its voice steps; the lines to approve are the messages. The cold reader gets the messages plus one sentence per beat.

## Steps
| # | Who | Reads | Leaves |
|---|---|---|---|
| 1 | you | `S/references/story-and-hooks.md`, `variety.py deal` and `check` | the hidden kindness, the light that shows it, the messages |
| 2 | `video-director` | `story-and-hooks.md`, `shot-library.md`, `sound.md` | `videos/<slug>/script.md`: beats with seconds |
| 3 | `video-scene-creator` | `style-bible.md`, `S/examples/not-waiting-up/production.json` | `production.json`, stills looked at |
| 4 | `video-vfx-writer` | `vfx-and-motion.md`, `sound.md` | light changes, sounds, music gaps |
| 5 | you | `quality-check.md` | `final.mp4`, `type.txt` containing `mood-film` |

If agents cannot be started, do the steps yourself in this order.

## Commands
```bash
uv run python S/scripts/mood.py plan   videos/<slug>
uv run python S/scripts/mood.py stills videos/<slug> [--shot 03,05 --at 0.2,1.2,2.4]
uv run python S/scripts/mood.py video  videos/<slug>
uv run python S/scripts/mood.py check  videos/<slug>
```
With one take, look at a still **every second** of the whole film: `--at 0,1,2,3,4` for all parts. That is how the camera going through the bus was found in the example.

## What the kit can draw
Street with four rows of buildings, lamps, wet road; a `bus` or a `car` with a lit inside; one person who sits, walks, holds a phone, sleeps, smiles; a house with one window, a figure behind it, curtains; rain; message bubbles. Colours come from `palette`. A new place is new geometry in `assets/mood.html` (see `style-bible.md`).

## Limits
- 25-45 s, 7-10 parts of 1.8-6 s. One person in the picture, one person hidden.
- Text 66 px or more, inside y 220-1540.
- New situation, new light, new last message each time. The bus, the mother and "No." belong to the example.

## Status
One example film, `videos/not-waiting-up`. The car, other palettes and a film without a house are in the kit but were never rendered in a finished film.
