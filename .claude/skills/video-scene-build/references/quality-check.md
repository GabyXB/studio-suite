# Quality check: scene-build

1. `scenebuild.py check` prints only `OK`.
2. Contact sheet, then open it:
   `ffmpeg -v error -y -i videos/<slug>/final.mp4 -vf "fps=2,scale=180:-1,tile=11x9" -frames:v 1 videos/<slug>/build/contact.jpg`
   - [ ] frame 0: flat left, night right, title readable
   - [ ] every step: change visible inside the frame, not only behind the card
   - [ ] ten cards, lamps count 1 to 10, code readable
   - [ ] rings sit on the thing named and are not under the card or caption
   - [ ] the creature reads as scenery until the doubt shot
   - [ ] both eyes fully in frame when they open
   - [ ] the last frame has the camera, line and title of frame 0
   - [ ] nothing floats, nothing passes through the sea where it should not
3. Put the last frame beside private reference notes: count warm lights, materials, depth layers.
4. Mute test: toy, ten fixes, storm, wait, it is alive, back to toy.

| Fault | Fix |
|---|---|
| night is one dark blue block | raise `uSkyCol`/`uSunCol`, move a warm light into view |
| closed eyes look like goggles | lids must stay hidden when `eye` < 0.03; only the crease shows |
| creature guessed too early | push its thin parts under water (`tail.position.y`) |
| ring half drawn in the still | it finishes 0.65 s after `from`; look at a later time |
| orange blotches on the water | reflection ripple: the `vec2(.011, .02)` in the water shader |
| lamp hidden by card | look point higher, so the lamp moves down |
| over 45 s | shorter step lines first, then `speed` |
