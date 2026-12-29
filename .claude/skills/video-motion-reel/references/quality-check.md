# Quality check
1. `motion-reel.py check` prints only `OK` (size floor, safe y, reading time, 8 transition kinds, loop difference under 2.5/255, plus pet checks).
2. Contact sheet, then look (13x6 fits 31 s; use `tile=13x9` for 45 s):
`ffmpeg -v error -y -i videos/<slug>/final.mp4 -vf "fps=2.5,scale=180:-1,tile=13x6" -frames:v 1 videos/<slug>/build/contact.jpg`
   - [ ] frame 0 tells the tension without sound
   - [ ] the turn is visible without reading ahead
   - [ ] no text over another once landed; no empty frame longer than 0.3 s
   - [ ] no two shots in a row on the same background
   - [ ] the hero object is recognisable in most shots
3. Mute test, then listen once.

| Fault | Fix |
|---|---|
| `page did not start` | read the error; do not name a font family `serif` |
| letters pile up while landing | `rise` instead of `slam`, or shorter word |
| stepped ghosts in motion | raise `SUB` in `reel.html` or lengthen the transition |
| under 30 s | raise `hold`, do not slow the voice |
| hook feels still | earlier voice mark, `push` 0.06, or a second small motion |
