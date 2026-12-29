---
name: video-plan-to-final
description: Makes a 30-45 s vertical 2D story film that shows its own plan (hand-drawn pencil storyboard) next to or before the finished shot, both drawn from the same scene data, until the two stop agreeing. Use for /video-plan-to-final <idea>, or for "sketch vs final", "storyboard comes to life", "my plan vs what happened" shorts.
---

# /video-plan-to-final <idea>

Input: any small plan someone could draw. Output: `videos/<slug>/final.mp4`, 1080x1920, 30 fps.

**The type in one sentence:** the viewer sees an idea drawn, watches it become real, then enjoys the exact point where reality refuses the drawing.

Protect these three:
1. The sketch **matters to the story**: at least three shots where plan and picture differ, and one ending that uses the sketch itself.
2. Frame 0 is the sketch, readable, with the thing the ending pays off already in it.
3. Plan and picture share the same scene data. Differences are written only in `shot.plan`.

`S` is this skill's folder. Run from the project root. The builder reuses `video-common/scripts/film_builder.py`; keep that folder.

**Dialogue and expression, required:** read `.claude/skills/video-common/delivery.md` before writing lines. The script contains its delivery sheet, every spoken line gets its own direction, and faces, shots and sound act the same emotion. Show the user the lines before making voices, unless they asked for no stops.

**Order of work:** follow `.claude/skills/video-common/workflow.md` (writer, cold reader, user, director, scenes, voices, effects). Where a step below differs, that file wins.

## Steps
| # | Who | Reads | Leaves |
|---|---|---|---|
| 1 | you | `S/references/story-and-hooks.md` | premise: the plan, the first disagreement, the turn, the payoff |
| 2 | `video-director` | `story-and-hooks.md`, `shot-library.md`, `sound.md` | `videos/<slug>/script.md` |
| 3 | `video-scene-creator` | `style-bible.md`, `S/examples/let-go/production.json` | `production.json`, stills looked at |
| 4 | `video-vfx-writer` | `vfx-and-motion.md`, `sound.md` | transitions, notes, sounds, silences |
| 5 | you | `quality-check.md` | `final.mp4`, `videos/<slug>/type.txt` containing `plan-to-final` |
| 6 | `video-director` | contact sheet | at most 5 fixes, two rounds |

Without agents, do the steps yourself in this order.

## Commands
```bash
uv run python S/scripts/plan.py plan   videos/<slug>
uv run python S/scripts/plan.py stills videos/<slug> [--shot 07 --at 0,0.5,1]
uv run python S/scripts/plan.py video  videos/<slug> [--shots 01-06]
uv run python S/scripts/plan.py check  videos/<slug>
```
No JavaScript needed: cast, sets, props, poses, transitions and notes are all JSON fields (`style-bible.md`).

## Limits for every film
- 30-45 s, 12-16 shots, average 1.6-3.4 s, none over 4.5 s, 55-90 spoken words.
- At least 4 transition kinds (`split`, `wipe`, `grow`, `edge`, `duo`), at least 3 full-picture shots in a row somewhere.
- One narrator owns the plan; other voices may break it, at most 4 lines together.
- Red pencil notes: at most 3 per shot, 5 words each.
- Nobody is hurt: a fall lands sitting, in something soft.
- New premise each time: not the bicycle lesson of the example.

## Files
`references/`: `style-bible.md` look and format · `story-and-hooks.md` structures, hooks, ideas · `shot-library.md` 12 shots · `vfx-and-motion.md` · `sound.md` · `quality-check.md` · `sources.md`. `assets/plan.html` engine. `examples/let-go/` 35.9 s film.

## State
- Rendered and seen: park set, golden and evening, split, wipe, grow, edge, duo, plan, final.
- Seen in one still only: street and room sets, day light, poses walk and wave, stamp, most extra props.
- Never tried: pose combinations on `hold` with a flipped actor, `strike` on a note (no visible check), hair styles `bun` and `long`, `glasses`.
- Sound was not listened to; only loudness and peak were measured.
