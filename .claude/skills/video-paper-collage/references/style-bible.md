# Style bible

Canvas 2D, 1080x1920, `assets/collage.html`. Everything is drawn in code: no photos, no downloaded images.

## Paper
- Every piece: ragged outline (random walk, step 9 px, amplitude `torn` 2-14 px), white fibre rim about 1.15 x `torn`, grain and fibre tile 700 px, warm light from the upper left, dark lower right.
- Two shadows: soft (blur 34, offset 12/24, alpha .34) times `lift`, contact (blur 4, alpha .45).
- Sheets of note paper: blue rules, red margin, two creases. Masking tape at window corners. Twisted string, wooden pegs.

## Print
- Halftone: dot pitch 8 px on faces (keep .38), 7 on hands, 6 on lemons; angle 0.62 rad.
- Cut-outs keep an uneven white scissor margin (7-13 px).
- Face features are flat cut paper on top of the printed head: brows, lids, pupils, mouth, moustache.

## Colour
`#f3ead7` cream, `#231d1a` ink, `#f6c913` yellow (only loud colour: lemons, key words), `#7f9bb0` Arthur's wall, `#cf8a6c` Bea's wall, `#34475f` navy, `#b4573f` brick, `#3f7775` teal, `#8d9b73` sage.

## Type
- Captions: Anton 76 px on a torn strip 850 px wide, bottom at y 1505, name tag 64 px.
- Notes: Caveat bold, 104-158 px; the first line starts below the pegs (60 px), the last ends 35 px above the torn edge. Words appear one every 0.26 s.

## Motion
Stop-motion steps: falling and arriving pieces on 12 steps a second, heads jitter 6 times a second, slow 2.2 % push-in per shot.

## Fonts and sources
| File | Licence | From |
|---|---|---|
| `assets/Anton.ttf` | OFL, `OFL-anton.txt` | copied from `video-kinetic-speaker/assets` |
| `assets/Hand.ttf` (Caveat) | OFL, `OFL-caveat.txt` | same |

The installed `vox` skill (`~/.claude/skills/vox`) was the starting point. It has no licence file, so no file or block of it was copied; the page is new code. Ideas taken: halftone dot screen (a similar formula), 12-step stop motion, seeded jitter, two-part shadows.
