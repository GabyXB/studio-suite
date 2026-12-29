# VFX and motion: plan-to-final

| Effect | Values | Use | Tested |
|---|---|---|---|
| wipe | line 12 px graphite + 3 px cream, slant 90, 0.8-1.4 s, smoothstep | opening, ending | render |
| split | same line, sways 14 px at 2.2 rad/s; from_x→to_x in 1.5 s | narrated step | render |
| grow | rect to full screen in 0.9 s, 9 px border; `t` shows the window 0.45 s earlier | one feeling | render |
| edge | ragged circle radius 0→1900 px in 0.7 s, `ease: in`; pencil lines fade out by 45 % | biggest contradiction, once per film | render |
| duo | two panels, zoom x0.66-0.68 | disagreement, twice at most | render |
| boil | graphite redrawn every 6 frames, jitter 3 px | always on paper | render |
| note write-on | 0.35 s; arrow draws after 60 %; `t` 0 = already written | red notes | render |
| pose blend | `over` 0.3-0.6 s smooth; `back` for overshoot | every change | render (`back` untested) |
| ride | crank angle from x, wheels spin x/80 rad | travel | render |
| leaf burst | 46 leaves, rise 300, spread 260, 1.2 s linear | soft landing | render |
| mouth | follows voice loudness, picture only | talking | render |
| blink | 4 frames every 97 | life | render |

Rules: change plan↔picture on a spoken word. Never run two transitions in one shot. Camera moves are one smoothstep per shot, at most +12 % zoom. Depth is far-layer blur and slower scroll (0.45-0.8 of camera x).
