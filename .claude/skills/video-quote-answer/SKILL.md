---
name: video-quote-answer
description: Style S3, a 7-11 s vertical short with no voice - a line in quotation marks, one cut on the music, then what really happened. Use for /video-quote-answer <idea> or "quote then the answer".
---

# /video-quote-answer <idea>  (style S3)

Start from `examples/rest-my-eyes/production.json`. Write `S3` to `videos/<slug>/style.txt`.

```bash
uv run python .claude/skills/video-quote-answer/scripts/quote-answer.py plan|stills|video|check videos/<slug>
```

Two shots: `part` `quote` (`say`, optional `who`) and `part` `answer` (`say`, `art`: `couch`, `clock` or
`none`). `dur` of the first shot is a whole number of beats at `tune.bpm`, so the cut lands on one.
Own words, from a real habit; never somebody's post or a film line. Only three pictures for the answer:
a new one means editing `assets/quote.html`.

State: implemented, not proven on film. The reference was only partly seen.
