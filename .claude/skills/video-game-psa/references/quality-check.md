# Quality check: game-psa

1. `gamepsa.py check` prints only `OK`.
2. Contact sheet: `ffmpeg -v error -y -i videos/<slug>/final.mp4 -vf "fps=1,scale=270:-1,tile=8x6" -frames:v 1 videos/<slug>/build/contact.jpg`, then look:
   - [ ] prize readable in the first 6 s; same prize lost at the end
   - [ ] rule shown, then visibly broken
   - [ ] no head cut, hidden behind a panel or under captions
   - [ ] nothing under 44 px; HUD text fits its panel
   - [ ] no lamp post or bollard in front of the subject
   - [ ] toast has arrived before the cut
   - [ ] meter and clock move in the direction of the story
3. Motion: `stills --shot NN --at 0,0.5,1,1.5` for jumps, runs and pushes.
4. Mute test: what is wanted, what blocks it, what rule, how it was lost.

| Fault | Fix |
|---|---|
| player hides the threat | camera y 2.4-2.8, x offset 1 |
| head under HUD | raise `look` y or move camera back |
| stamp on a face | `stamp.y` 620-650 |
| film too long | cut a failed tactic first; narrator up to 1.2 |
| camera walks into an actor | end `pos2` earlier |
