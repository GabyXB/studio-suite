# Motion
| curve | cubic-bezier | use |
|---|---|---|
| out | .16,1,.3,1 | letters rising, counters |
| in | .6,0,.9,.4 | slam, dive |
| inout | .76,0,.24,1 | shape morph, wipes |
| back | .34,1.56,.64,1 | pop (about 10 % over) |
| antic | .68,-.45,.3,1.35 | moves: pull back, overshoot |

- rise: 0.36 s from a mask, stretch 1.25, stagger 0.03 s per letter.
- slam: 1.8x to 1 in 0.13 s, then spring 22 %, 4.2 Hz, decay 9; shake 16 px.
- drop: 0.26 s from 1100 px up, stretch 1.35, squash 30 %.
- Fast moves stretch along their path up to 45 %. `trail`: echoes 0.055 s apart.
- Motion blur: 8 sub-frames over a half-frame shutter.
- Transition length 0.45-0.6 s (`shatter` 0.8). Start the new shot's text at `t` of about 0.75 x that.
- After something lands, hold at least 0.4 s; `hold` 0.5-0.8 is normal, 1.2 at the end.
- One `burst` for the turn or the payoff, not on every shot.
- Do not slam a line over 10 letters: letters overlap while landing.
