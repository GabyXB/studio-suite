# Quality check: what-if

1. `whatif.py check` prints only `OK`.
2. **Truth:** two links in `script.md`; every sentence before "So if" is supported by them, word for word in meaning.
3. Contact sheet: `ffmpeg -v error -y -i videos/<slug>/final.mp4 -vf "fps=2.5,scale=200:-1,tile=12x10" -frames:v 1 videos/<slug>/build/contact.jpg`, then look (12x10 fits 48 s; the last rows stay black):
   - [ ] the sign is readable within the first 4.5 s
   - [ ] the wipe is seen starting, half way and finished
   - [ ] heads, eyes and food inside the frame, not under the caption
   - [ ] x-ray contents visible against the shell
   - [ ] counter and items arrive together; last number = number spoken
   - [ ] wheels touch the grass, jets point backwards
   - [ ] the title does not hide the face
   - [ ] no bare green strip at the bottom of the garden, no edge of a prop used as a full-frame texture
   - [ ] the last object is the one from the first answer
4. Mute test: question, no, why, too many, machine.
5. The pun works for someone who hears it once.

| Fault | Fix |
|---|---|
| head cut in profile | camera 14.6-15.4 away, or move `at` 0.3 back |
| smoke hides the change | size 0.6, `at` behind the body |
| joke explained | delete the line, hold the picture 0.3 s longer |
| middle sags | cut the third studio fact; two are enough |
| animal reads as scared | lids 0.1-0.5, no panic: calm is funnier |
| `unknown field` | the error names it; fields are listed in `style-bible.md` |
