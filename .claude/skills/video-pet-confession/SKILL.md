---
name: video-pet-confession
description: Makes a 30-55 s vertical comedy short in low-poly 3D where a pet tells, in first person, how it fools its human, then gets caught. Use for /video-pet-confession <idea>, or when the user asks for a talking pet, dog, cat, bunny or animal confession short.
---

# /video-pet-confession <idea>

Input: one line, e.g. `a cat pretends to be two cats to get two dinners`. No idea given: take one from `references/story-and-hooks.md` that has no folder in `videos/` yet.
Output: `videos/<slug>/final.mp4`, 1080x1920, 30 fps, 30-55 s, with voices, captions, sounds and music.

**The type in one sentence:** a pet with total confidence explains a small household fraud, the picture proves it is lying, the human catches the one mistake, and the pet still wins.

Three things make or break it. Protect them in every decision:
1. The viewer knows something one character does not.
2. Voice and picture disagree inside the same shot ("I am in agony" + a wagging tail).
3. The ending has two steps: caught, then one short line that is better than being caught.

`S` below is this skill's folder. Run everything from the project root. In Git Bash, `uv` may be missing from PATH; `.claude/verify.sh` shows the line that adds it.

**Dialogue and expression, required:** read `.claude/skills/video-common/delivery.md` before writing lines. The script contains its delivery sheet, every spoken line gets its own direction, and faces, shots and sound act the same emotion. Show the user the lines before making voices, unless they asked for no stops.

**Order of work:** follow `.claude/skills/video-common/workflow.md` (writer, cold reader, user, director, scenes, voices, effects). Where a step below differs, that file wins.

## Steps

Start the agents one after the other, each with exact paths. Do not paste file contents into prompts. If agents cannot be started, do the steps yourself in the same order with the same files.

| # | Who | Reads | Leaves |
|---|---|---|---|
| 1 | `video-director` | `S/references/story-and-hooks.md`, `shot-library.md`, `sound.md` | `videos/<slug>/script.md`: 3 angles, the choice and why, voice text, full shot list |
| 2 | `video-scene-creator` | `script.md`, `S/references/style-bible.md`, `shot-library.md`, `S/examples/wrong-leg/production.json` | `videos/<slug>/production.json` that passes `plan`, and a `stills` sheet it has looked at |
| 3 | `video-vfx-writer` | `production.json`, `S/references/vfx-and-motion.md`, `sound.md` | the same file with punches, shakes, fx, sfx and music gaps; framing untouched |
| 4 | you | `S/references/quality-check.md` | `final.mp4`, checked |
| 5 | `video-director` | `script.md`, a contact sheet of `final.mp4` | at most 5 fixes, each with shot and second; two rounds at most |

`video-helper` is called only when a prop, set or sound is missing from the kit.

## Commands

```bash
uv run python S/scripts/confession.py plan   videos/<slug>                      # voices + timeline, prints every shot
uv run python S/scripts/confession.py stills videos/<slug>                      # build/stills.jpg, one frame per shot
uv run python S/scripts/confession.py stills videos/<slug> --shot 07 --at 0,0.5,1   # build/detail.jpg
uv run python S/scripts/confession.py video  videos/<slug> --shots 01-06        # part.mp4
uv run python S/scripts/confession.py video  videos/<slug>                      # final.mp4
uv run python S/scripts/confession.py check  videos/<slug>                      # technical checks, exit 1 on failure
```

Order is fixed: `plan`, then `stills` and look at the sheet, then `video`, then `check`, then look at frames of the film. Never render before the stills are right. One render at a time.

## Limits that hold for every film

- 30-50 s is the target, 55 s the limit. 18-28 shots, 1.2-2.6 s on average, none over 3.2 s (`plan` warns). The user found faster films rushed.
- 70-95 spoken words, 1.5-3.0 words/s including the pauses. Sentences of 5-9 words, plus shouts of 1-3.
- One pet, one human, one room, at most 3 props that matter. A second pet only if the idea needs it.
- First shot: the pet, close, already lying. No title, no greeting, no "so today".
- One yellow word per caption at most; a whole yellow line only for a shout. At most 3 shouts.
- At least two shots without words. The strongest is the freeze after being caught.
- New names, new look, new story every time. Never reuse lines, names or characters from the references.
- No dialect spelling, no accent jokes, no swearing, no real brands, no animal actually hurt.

## Files

| File | Read it when |
|---|---|
| `references/style-bible.md` | building or judging a picture; also the full `production.json` format |
| `references/story-and-hooks.md` | writing: 3 structures, 10 hooks, 10 ideas |
| `references/shot-library.md` | choosing shots: 14 shots with values and JSON |
| `references/vfx-and-motion.md` | effects, curves, transitions |
| `references/sound.md` | voices, music, effects, sync |
| `references/quality-check.md` | before saying it is done |
| `references/sources.md` | where each rule was seen |
| `examples/wrong-leg/` | one complete production |
| `assets/pet.html`, `scripts/` | the 3D kit and the builder; add a prop, pose or face here when the story needs one, then check it in a still |
