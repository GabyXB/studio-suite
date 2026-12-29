# Quality check: mood-film

1. `stills` with `--at 0,1,2,3,4` for all parts. Every second must show: a subject, no wall filling the frame, nothing cut through by the camera.
2. Messages: readable, not on eyes or mouth, last one held at least 1.5 s after it lands.
3. Without sound and without the messages: is it still clear that somebody waits and then hides?
4. First and last frame next to each other: same place, same darkness.
5. `check` passes. It cannot see the story, the camera path or the bubbles; it says so.
6. Contact sheet of the finished film:
```bash
ffmpeg -v error -y -i videos/<slug>/final.mp4 -vf "fps=1,scale=216:-1,tile=9x4" -frames:v 1 videos/<slug>/build/contact.jpg
```
7. Compare with v31 (`references/_pe-tipuri/11-mood-film/`): colour, camera that never rests for long, detail in close views.
