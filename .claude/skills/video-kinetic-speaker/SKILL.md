---
name: video-kinetic-speaker
description: Makes a 30-65 s vertical video in which one 3D character made in code tells a small story to the viewer while huge words appear around and behind their head. Use for /video-kinetic-speaker <idea>.
---

# /video-kinetic-speaker <idea>

**Status: one example film, `videos/nineteenth-fern-v2`.**

Input: an idea. Output: `videos/<slug>/` with `script.md`, `production.json`, `voice/`, `final.mp4`, `type.txt` (one line: `kinetic-speaker`).

**The type in one sentence:** one character confesses something to you; every idea gets its own setting and its own way of writing the words, and the key word hides partly behind their head.

Run from the project root; `S` is this skill's folder. It reuses `video-common/scripts/film_builder.py`.

```bash
uv run python S/scripts/kinetic.py plan   videos/<slug>
uv run python S/scripts/kinetic.py stills videos/<slug> [--shot 07 --at 0,0.5,1]
python -X utf8 .claude/skills/video-common/scripts/voices.py videos/<slug>   # real voices, then plan and stills again
uv run python S/scripts/kinetic.py video  videos/<slug>
uv run python S/scripts/kinetic.py check  videos/<slug>
```

**Order of work:** follow `.claude/skills/video-common/workflow.md` (writer, cold reader, user, director, scenes, voices, effects). Where a step below differs, that file wins.

## Steps
1. Read `.claude/skills/video-common/delivery.md`. Write the retelling in two plain sentences first; if that is hard, simplify the story.
2. `script.md`: voice cast in words, delivery sheet, shot list. One situation, one change per shot, average shot 2.2-4.6 s, 30-65 s.
3. `production.json` (format in `references/style-bible.md`): `persona` and `arc` for the speaker, `how` for every line, `tune` for the film. Put `|` in a line of more than 7 words, so that no part has more than 7; it changes neither the voice nor the words on screen. Start from `videos/nineteenth-fern-v2/production.json`; do not run `videos/nineteenth-fern/make_production.py`, it is out of date.
4. `stills`, then open `build/stills.jpg`. Red text on a still is a failed check: word under 85% visible, text on the face, text outside the safe area, text under 64 px. Fix until no red and no `FAULT` line: `stills` and `check` also look at every item's landing moment and at the end of every shot, and list words covered by the character, paper empty over 0.4 s and props cut by the frame. If one is meant, give the reason on that item in `production.json`: `"behind"`, `"empty"` or `"cut"`, each with a short text. Open a still in full size only if the sheet leaves a doubt.
5. Show the user the lines and wait, unless they asked for no stops. Then voices, `plan`, `stills` once more (every word time has changed), `video`, `check`, and look at frames of the finished film.

## Rules
- Speaker is drawn in code. Never a filmed or photographed person.
- Every spoken word appears on screen once, on its spoken time.
- No two neighbouring shots with the same size and side.
- Behind the head: short key words. Below the chin: the connecting words.
- No lines, faces, logos or music from the references.

## Limits of this version
- One character (June): hair, glasses and sweater are fixed; colours change in `LOOK` (`assets/kinetic.html`). Another person needs new shapes: copy `assets/kinetic.html` to `videos/<slug>/page.html` with `speaker.js` and the other scripts written into it, and change that copy, never the kit (example: `videos/text-me-home/page.html`, a man with short hair, a phone, an ear pose and message bubbles).
- Word times are estimates from spelling until `voices.py` has made the voices. Mouth shapes come from the spelling of each word, not from audio.
- Motion was checked only on frames of the finished film, not watched in playback.
