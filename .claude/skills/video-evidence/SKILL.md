---
name: video-evidence
description: Style S4, a 2.5-3.5 min vertical "did X cause this?" short - a question, then evidence with one diagram for each sentence and named sources. Voice scripted in the data, none generated. Use for /video-evidence <question> or "did X cause Y".
---

# /video-evidence <question>  (style S4)

Start from `examples/tambora/production.json`. Write `S4` to `videos/<slug>/style.txt`.

```bash
uv run python .claude/skills/video-evidence/scripts/evidence.py plan|stills|video|check videos/<slug>
```

`title`, `sources` `{key: {short, url, read}}`, shots with one `lines` sentence, `diagram` and `source`.
Diagrams: `question {text}`, `number {value, label}`, `bars {title, bars:[{label, value, shown, hot}]}`,
`timeline {events:[{when, what, hot}]}`, `chain {nodes}`, `list {title, items}`, `globe {label, sun,
veil}`, `verdict {word, note}`. First shot is the question, a verdict is among the last three, a shot that
states a number names its source. Read the sources; say what stays uncertain.

State: implemented, not proven on film. Diagrams are simple; no maps or photographs.
