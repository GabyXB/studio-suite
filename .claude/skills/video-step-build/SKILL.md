---
name: video-step-build
description: Style S2, a 65-100 s vertical short where one simple 3D model is built step by step and every fix brings the next problem. Voice scripted in the data, none generated. Use for /video-step-build <question> or "build it step by step".
---

# /video-step-build <question>  (style S2)

Start from `examples/river/production.json`. Write `S2` to `videos/<slug>/style.txt`.

```bash
uv run python .claude/skills/video-step-build/scripts/step-build.py plan|stills|video|check videos/<slug>
```

`title`, `parts` (`id`, `shape` box, beam, cyl, nose, arch, cable, boat, `size`, `at`, `color`, `rot`,
`path` for a cable, `drift`), and shots with one `lines` sentence each, `cam` `[azimuth, elevation,
distance, look height]`, `add`, `remove`, `badge` `Problem`/`Fix`, `sag` `{beam: depth}`, `wobble`,
`arrows` `[{at, dir}]`, `sfx`. The banks and the river are always there: the model is a river crossing or
something that stands over water; another place needs a change in `assets/build.html`.

Voice: nothing is spoken; `pace` words per second sets the timing and the sentence is the caption. A line
with a recorded `wav` is used instead.

State: implemented, not proven on film. The picture is plain flat 3D.
