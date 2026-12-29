# Quality check: plan-to-final

1. `plan.py check` prints only `OK` (loudness within 1.2 of -14).
2. Contact sheet: `ffmpeg -v error -y -i videos/<slug>/final.mp4 -vf "fps=1.4,scale=150:-1,tile=10x6" -frames:v 1 videos/<slug>/build/contact.jpg`, then look:
   - [ ] frame 0 is a full sketch with header and notes
   - [ ] every transition is seen half way; no sliver of the other look at its start or end
   - [ ] plan and picture line up across a split line
   - [ ] each duo shows one difference, visible at phone size
   - [ ] no note over a face or outside the panel
   - [ ] nothing flipped or lying flat that should be upright
   - [ ] captions clear of feet and faces (y 1420-1540)
   - [ ] the last picture repeats the first composition with one change
3. Mute test: plan, first failure, loneliness, help, new plan.

| Fault | Fix |
|---|---|
| drawing too busy where lines cross | make that prop `front` or move it 100 units |
| edge shot looks muddy | shorten `t1 - t0` to 0.6 s |
| duo differences invisible | raise duo `z` to 0.75 or exaggerate the drawn pose |
| actor cut at the side | visible half width = 540 / (zoom x 1.17) |
| hand does not reach the seat | move the holder within 290 units of the bike origin |
| `page did not start` | read the printed JS error; usually a wrong `pose` name |
