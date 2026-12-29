---
name: video-game-psa
description: Makes a 30-45 s vertical deadpan public-service or tutorial film staged as an old-console 3D game, with a mission HUD, an over-serious narrator, a planted payoff and a result card. Use for /video-game-psa <idea>, or for "how to survive <trivial thing> as a game", "safety briefing as a video game", "mission: buy bread" shorts.
---

# /video-game-psa <idea>

Input: one trivial everyday nuisance. Output: `videos/<slug>/final.mp4`, 1080x1920, 30 fps.

**The type in one sentence:** something tiny is briefed with total seriousness as a game mission, gets worse, is beaten, and is then lost through the player's own broken rule.

Protect these three:
1. **Deadpan.** The narrator never jokes; the picture does.
2. **Plant the payoff** in the first 6 s (the last bun) and the rule before the middle (never stop at a window).
3. **HUD is the score.** Objective, countdown and meter change with the story, never decoration.

`S` is this skill's folder. Run from the project root. The builder reuses `video-common/scripts/film_builder.py` and `sound.py`; keep that folder.

**Dialogue and expression, required:** read `.claude/skills/video-common/delivery.md` before writing lines. The script contains its delivery sheet, every spoken line gets its own direction, and faces, shots and sound act the same emotion. Show the user the lines before making voices, unless they asked for no stops.

**Order of work:** follow `.claude/skills/video-common/workflow.md` (writer, cold reader, user, director, scenes, voices, effects). Where a step below differs, that file wins.

## Steps
1. Read `S/references/story-and-hooks.md`; write hook, rule, escalation, turn, ending to `videos/<slug>/script.md`. Any number spoken as fact needs two sources.
2. Copy `S/examples/last-bun/production.json`; change it using `style-bible.md` and `shot-library.md`.
   The kit has a street, a shop and a map, and no seated or typing pose. For another place or pose copy `S/assets/psa.html` to `videos/<slug>/page.html` and change that copy (example: `videos/typing-hard/page.html`, an office).
3. `plan`, then `stills`; open the sheet and fix; look at shot ends too (`--at 99`). Then motion: `--shot 09 --at 0,0.5,1,1.5`.
4. `video`, `check`, contact sheet (`quality-check.md`), look. At most two redo rounds.
5. Write `videos/<slug>/type.txt` containing `game-psa`.

## Commands
```bash
uv run python S/scripts/gamepsa.py plan   videos/<slug>
uv run python S/scripts/gamepsa.py stills videos/<slug> [--shot 07,09 --at 0,0.5,1]
uv run python S/scripts/gamepsa.py video  videos/<slug> [--shots 01-06]
uv run python S/scripts/gamepsa.py check  videos/<slug>
```

## Limits for every film
- 30-45 s (aim 36-40), 14-19 shots, average 1.3-3.0 s, none over 3.8 s, 80-105 words, 1.6-3.0 words/s.
- One narrator; at most one second voice, for the person who causes the payoff.
- Own title, HUD, characters and shop names. No real game names, console button symbols, brands.
- No weapons aimed at people, no injuries. Nobody is mocked for age or body: the slow one wins.

## Files
`assets/psa.html` engine · `scripts/gamepsa.py` · `references/`: `style-bible.md` (look, `production.json` format) · `story-and-hooks.md` · `shot-library.md` · `vfx-and-motion.md` · `sound.md` · `quality-check.md` · `sources.md` · `examples/last-bun/` finished film (40 s, 16 shots).
