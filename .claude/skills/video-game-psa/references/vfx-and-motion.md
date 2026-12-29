# VFX and motion: game-psa

| Effect | How | Values |
|---|---|---|
| panel pop | `hud.*.t` | scale 0 to 1, back ease, 7-9 f |
| toast | `toast` | slides from x -900 to 70 in 8 f (ease-out cubic); `for` s; y 535-645 |
| stamp | `stamp` | 2.2x to 1x in 4 f, -6 degrees |
| count-up | `speed.values` | linear over `over` |
| meter | `patience` | 10 cells; mint >6, amber 4-6, red and jitter 3 px at <=3 |
| countdown | `clock` | red blink in last 10 s |
| X | `cross` | two strokes 46 px, 0.25 s each pair |
| punch zoom | `cam.punch` | fov x k in 0.12 s; k .8-.88 |
| shake | `shake` | amp .07-.09 m, 0.35-0.5 s |
| flash | `flash` | 0.2 s from 90 % (untested) |
| caption | automatic | 86 % to 100 % in 5 f; active word changes with the voice |

Motion: walk cycle 5 rad/s, shuffle 3, run 11; pose cross-fade 0.15 s unless `over`; a jump is `pose: jump` plus two `at` cues. Blink 0.1 s every 3.1 s. Something on screen changes every 1-2 s; a shot with one still person needs a punch, toast or prompt.
