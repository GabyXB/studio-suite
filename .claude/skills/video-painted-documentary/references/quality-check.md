# Check: painted-documentary

1. `check`: all lines OK. `audit` measures that the words stay inside the frame; it cannot see faces.
2. Stills sheet, then `--shot NN --at` with six times for every shot with a walk, a blow or an `enter`.
3. Contact sheet of the finished film: `ffmpeg -i final.mp4 -vf "fps=2,scale=180:-1,tile=11x10" -frames:v 1 plansa.jpg`.
4. Look for: words on faces, floor cutting people at the waist, black gap beside a place, a figure without feet, the same place too long, magenta or paper-coloured rims round cut-outs.
5. Every spoken claim against the table in `script.md`. Every file in `art/` against `licences.json`.
6. Not checkable here: how the voice sounds, whether anybody smiles. Say so in the report.
