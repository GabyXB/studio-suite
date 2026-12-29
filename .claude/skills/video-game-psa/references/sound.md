# Sound: game-psa

- Final voices: a new `persona` per film, made with `voices.py` (`video-common/workflow.md`). Kokoro `bm_george` 1.17 (payoff line 1.0) and `bf_emma` 1.18 only as drafts for timing.
- Music: give the film its own `tune` (`video-common/workflow.md`); it replaces the built-in march. `march`: 126 bpm, pulse-wave bass in D minor, off-beat stabs, snare on 2 and 4; ducked under voice. `music: false` for the flat fact, SOLD OUT, the card and the ending.
- Mix: -14 LUFS, peak under -1 dB (from `film_builder.py`).

| Sound | On | gain |
|---|---|---|
| select, blip | card, prompt, popup | 0.3-0.5 |
| alert | threat, rule broken | 0.35-0.45 |
| count | meter rising | 0.3 |
| fanfare | level cleared | 0.55 |
| fail | result card | 0.6 |
| slam, womp | boss, X, stamp | 0.45-0.55 |
| whoosh | jump, sprint | 0.6-0.9 |
| ding, shimmer, pop, chew, squeak, scratch, boing, swish, step, riser | shared set from `video-pet-confession/scripts/sound.py` | 0.25-0.6 |

`select blip alert fanfare fail count` are made in `gamepsa.py`. Nobody has listened to the mix: levels are measured, timbre untested by ear.
