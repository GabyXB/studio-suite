# Effects and motion

## Motion
All state is a function of the frame number; crowd variety uses fixed seeds.
| Move | Value | Curve |
|---|---|---|
| pose change | 0.15-0.3 s | `smooth`, or `back` for a flourish |
| prop or person pop-in | 0.2 s | back (overshoot 1.7) |
| drop | 9 units in 0.25 s | u^2, then squash 0.25 with exp(-9t) cos(26t) |
| walk / run | leg swing 26 / 46 degrees at 10 rad/s | sine |
| caption slab | 0.14 s from 0.85 | back; words appear when spoken, unspoken at 20 % |
| camera creep | `d2` = 0.93 x `d` by default | smooth over the shot |

## Effects (`fx`)
| kind | fields | tested |
|---|---|---|
| `tally` | `label from to t roll prefix suffix color x y` | y 360, roll 0.7-1.8 s; mustard count, pink money, mint countdown |
| `tag` | `text x y size color tilt` | "1 OF 900" |
| `rays` | `x y color t over` | behind a boast or the insert |
| `confetti` | `n t` | 90 pieces |
| `flash` | `t` | 0.16 s; not used in the example |
| `shout` | `text x y size color` | not used in the example |

## Rhythm
Steps 1.0-2.0 s and shorter as they climb; the turn is slower, without music; the last line has 0.55 s of silence before it. One meter at a time; change its label when the unit of growth changes (TOMATOES, PEOPLE, SPENT).
