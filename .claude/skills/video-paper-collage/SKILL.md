---
name: video-paper-collage
description: Makes a 30-65 s vertical story film in cut paper (torn edges, halftone cut-out people, tape, string, stop-motion). Use for /video-paper-collage <idea>.
---

# /video-paper-collage <idea>

**Status: one example film, `videos/lemon-line-v2`.** No `sound.md`, shot library, hook patterns, or quality check yet.

A short story that happens through paper objects: notes, a washing line, windows, a fence. Not a feature list.

`S` is this skill's folder. Run from the project root. Uses `video-common/scripts/film_builder.py`.

**Before any line:** read `.claude/skills/video-common/delivery.md` (first-viewing test, delivery sheet). Show the user the lines and wait, unless they asked for no stops.

**Order of work:** follow `.claude/skills/video-common/workflow.md` (writer, cold reader, user, director, scenes, voices, effects). Where a step below differs, that file wins.

## Steps
1. One situation, two characters, one change at a time. Retell it in two plain sentences.
2. `videos/<slug>/script.md`: cast (new voices), delivery sheet, shot list with size and side.
3. `videos/<slug>/production.json`, then:
```bash
uv run python S/scripts/collage.py plan   videos/<slug>
uv run python S/scripts/collage.py stills videos/<slug> [--shot 07 --at 0,0.5,1]
python -X utf8 .claude/skills/video-common/scripts/voices.py videos/<slug>   # real voices, then plan and stills again
uv run python S/scripts/collage.py video  videos/<slug>
uv run python S/scripts/collage.py check  videos/<slug>
```
4. Open `build/stills.jpg`. Fix the changed shots with `stills --shot`, at most 4 rounds. `stills` and `check` print a `FAULT` line for a note that hangs empty over 0.4 s; if it is meant, put `"empty": "why"` on the shot (hospital notes have a printed header and are skipped). Cut-off paper and overlaps are not checked here: look for them yourself; render the film once, after the voices. Write `paper-collage` in `videos/<slug>/type.txt`.

## production.json
`tune` (see `workflow.md`), `cast` (each speaker: `persona`, draft `voice`, `speed`) and `shots`: `id`, `set`, optional `lines` (`who`, `text`, `how`; `*word*` = yellow, `|` = next caption), `hold`, `dur`, `still` (second shown on the sheet). Without a recorded voice a line is silent and its length is a guess (words/3 + 0.6 s).

| set | picture | extra fields | tried |
|---|---|---|---|
| `wide_note` | two neighbours, fence, branch, note on the line (opening) | | yes |
| `window` | one person at a window | `who`, `mood`, `size` medium/close, `side` L/R/C, `night`, `prop` lemons/note/peg/basket | yes (night without stars) |
| `path` | dark house, lemons and milk on the path | | yes |
| `note` | hospital note on the line | | yes |
| `lawn` | Arthur with a stick on a clean lawn | `mood` | yes |
| `drop` | hand lets a lemon fall, THUD | `dur` | yes |
| `finale` | the opening garden with the last note | | yes |

Moods: neutral, delighted, indignant, outraged, proud, mock, scared, peevish, warm, small, shock, joy (`neutral` and `peevish` not rendered).

## Limits
- Kit holds two people and one story world. A new story needs new heads in `headSprite` and new sets. Copy `S/assets/collage.html` to `videos/<slug>/page.html` and change that copy (example: `videos/three-screws/page.html`, a bedroom and a wardrobe); keep `window.audit`, or `stills` and `check` lose their `FAULT` lines. `plan` does not warn about the average shot length: divide it yourself.
- 30-65 s, average shot 2.2-4.4 s, no neighbouring shots with the same size and side.
- Text in the picture at least 64 px; nothing needed in the top 220 px, bottom 380 px, or right 120 px between y 1000 and 1600.

Look and values: `references/style-bible.md`.
