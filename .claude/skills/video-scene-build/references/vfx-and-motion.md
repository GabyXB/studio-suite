# VFX and motion: scene-build

| Effect | Values | Field |
|---|---|---|
| Wipe | starts 0.7 s into the shot, 0.42 s, smoothstep, left is new; line shown only while moving | `wipe`, `wipe_len` |
| Card | slides 900 px from the right, 0.02-0.24 s | `card` |
| Camera fly between shots | first 0.55 s, smoothstep | `fly` |
| Note | fades 0.25 s; arrow draws 0.1-0.4 s after; ring 0.3-0.65 s after `from` | `note` |
| Lamps on the card | one more per step, newest glows | `step` |
| Lightning | 0.07 s full, 0.06 s dip, decays at e^-9t; bolt drawn in the sky above 0.25 | `flash` |
| Shake | 0.16 x 0.12 units, e^-4t | `shake` |
| Creature marks | cells switch on one by one as `wake` goes 0 → 1 | `wake` |
| Eyes | two lids open in 0.45 s; pupil moves 0.28 radius | `eye`, `gaze` |
| Rise | island and creature +0.55 units, head +0.75 more, tail comes out of the water | `lift` |
| Spout | 420 drops, 9.5-unit arc | `spout` |
| Rain | 1700 lines, on with `wet` | flag |
| Ambient | waves, flag, boat, buoy, clouds, beam: whole cycles per film | automatic |

## Rules
- One event at a time: card, camera, wipe, note. Not two on the same frame.
- The wipe is the only transition that changes rendering. No crossfades between states.
- After the reveal there is no card and no note.
- A wipe renders the world twice: expect those frames to take twice as long.
- Untested: `fly: 0` between very different views other than in shots 15-16.
