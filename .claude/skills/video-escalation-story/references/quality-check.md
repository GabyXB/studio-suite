# Quality check

1. `escalation.py plan`: no WARN.
2. `stills`, then `--shot X --at 0,0.6,1.3` for anything that moves. Look for:
   - face or meter hidden by another person; a crowd in front of a stage
   - actor half outside the frame (width = 0.41 x distance)
   - hand prop covering the mouth; hat tag under the caption
   - giant object that does not look giant (raise `size`, lower the camera)
   - meter covering a `sign` prop
3. `video`, `check`: every line `OK`.
4. Contact sheet, from the film folder: `ffmpeg -v error -y -i final.mp4 -vf "fps=2,scale=200:-1,tile=12x8" -frames:v 1 build/contact.jpg` and open it.
5. Ask: does each step look bigger than the one before with the sound off? Is the tag seen in the first 2 s and readable at the end? Who is trapped after the turn?
