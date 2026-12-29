# Quality check

1. `essay.py check` prints no `FAIL` (it includes the 1 s silence; the line about words, panels and objects is a reminder to look yourself).
2. **Truth:** every factual sentence has two links written next to the script.
3. Contact sheet: `ffmpeg -v error -y -i videos/<slug>/final.mp4 -vf "fps=2,scale=200:-1,tile=12x8" -frames:v 1 videos/<slug>/build/contact.jpg`, then look:
   - [ ] frame 0 already shows something moving
   - [ ] no words over the object or a head; nothing needed in the top 220 px or bottom 380 px
   - [ ] no horizon line, no flat grey frame, object readable even in the silent shot
   - [ ] the accent appears only where it means the idea
   - [ ] the last image gives the answer with the words covered
4. Motion: `stills --shot X --at 0,0.2,0.4,0.6` for every move.
5. Hook against v19: put your frame 36 beside `references/...` v19 second 1 and compare contrast and detail.

| Fault | Fix |
|---|---|
| words on the object | raise `look` y or move the camera back 10 % |
| object lost in black | `rim` 1.5, `env` up |
| white patch on a flat part | lower `key` or move `sunPos` |
| dark words on black object | `textY` lower number |
| `no black frames` fails | silent shot: `key` .14, `rim` 1.6, `bg` .5 |
| copies instead of blur | shorter move or lower `blur` |
| `unknown object` | the error lists the types |
