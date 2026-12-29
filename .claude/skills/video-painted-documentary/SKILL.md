---
name: video-painted-documentary
description: Makes a 35-70 s vertical true story from history, told by one narrator over old free paintings and prints that are cut into layers and filmed with a moving camera, with words written on teal bands as they are said. Use for /video-painted-documentary <idea or person>, or for "true story", "history short", "documentary with old paintings". Not for invented stories (paper-collage) or ideas about today (visual-essay).
---

# /video-painted-documentary <true story>

Input: a true story, a person or an object with a past. Output: `videos/<slug>/final.mp4`, 1080x1920, 30 fps.

**The type in one sentence:** somebody long ago did one stubborn thing, and we still live with it.

Protect these four:
1. **It is true.** Every claim that is said stands in two sources, or it is cut. What sources only repeat ("it is said") is not spoken as fact.
2. **Only free pictures.** Public domain or CC0, each with its page and licence in `pictures/licences.json`. No stills from films, no generated faces of real people.
3. **Somebody wants something and somebody is against it** within the first 6 s. A list of dates is not a story.
4. **The last line is about the viewer's own life**, not about the importance of the man.

`S` is this skill's folder. Run from the project root. The builder reuses `video-common/scripts/film_builder.py`.

**Order of work:** `.claude/skills/video-common/workflow.md` (writer, cold reader, user, director, scenes, voices, effects). **Dialogue:** `.claude/skills/video-common/delivery.md`, always.

## Steps
| # | Who | Reads | Leaves |
|---|---|---|---|
| 1 | you | `S/references/story-and-hooks.md`, `variety.py deal` and `check` | facts with two sources each, the lines, cold read passed |
| 2 | you or `video-helper` | `S/references/pictures.md` | `pictures/` with `licences.json`, `cuts.json`, `art/` |
| 3 | `video-director` | `story-and-hooks.md`, `shot-library.md`, `sound.md` | `script.md` with delivery and shot list |
| 4 | `video-scene-creator` | `style-bible.md`, `S/examples/umbrella-man/production.json` | `production.json`, stills looked at |
| 5 | `video-vfx-writer` | `vfx-and-motion.md`, `sound.md` | flashes, sounds, gaps |
| 6 | you | `quality-check.md` | `final.mp4`, `type.txt` containing `painted-documentary` |

If agents cannot be started, do the steps yourself in this order. Find the pictures **before** the shot list: the story is told with what exists.

## Commands
```bash
python -X utf8 S/scripts/find.py "filetype:bitmap Canaletto London" "umbrella caricature"   # list pictures, sizes, licences
python -X utf8 S/scripts/get.py videos/<slug> "street=File title.jpg"                       # download, refuses what is not free
CV=analysis/editing/venv/Scripts/python.exe                                                 # has OpenCV
$CV S/scripts/grid.py videos/<slug> <picture> x0 y0 x1 y1 && $CV S/scripts/cut.py videos/<slug> [name]
uv run python .claude/skills/video-common/scripts/voices.py videos/<slug>
uv run python S/scripts/docu.py plan|stills|video|check videos/<slug> [--shot 07 --at 0,0.5,1]
```

## Limits
- 35-70 s, 14-22 shots of 1.6-4.2 s, 110-160 spoken words, one narrator.
- 5 or more different pictures as places; no picture as the main place for more than three shots in a row.
- Words 84 px or more, y 220-1540, never on a face.
- New person, new object, new narrator, new last line each time. Hanway, umbrellas and the bus belong to the example.

## Status
One example film, `videos/umbrella-man`. The kit has `hooves`, `parts` for more than one person and `words.world` that no finished film has used.
