---
name: video-map-fill
description: Style S1, a 16-20 s vertical short with no voice that asks whether one country fits inside another, shows both at the same scale with the flag in the outline and counts the percentage. Use for /video-map-fill <two countries> or "does X fit inside Y".
---

# /video-map-fill <A> <B>  (style S1)

Input: `videos/<slug>/production.json`, output `final.mp4` 1080x1920, 30 fps. Code draws everything.
Start from `examples/romania-uk/production.json`. Write `S1` to `videos/<slug>/style.txt`.

```bash
uv run python .claude/skills/video-map-fill/scripts/map-fill.py plan|stills|video|check videos/<slug>
```

Data: `map.a`, `map.b` each with `name`, `area_km2`, `source`, `rings` (`[[lon, lat], ...]`); `map.a.flag`
(`type` `v` or `h` stripes, `colors`). Six shots with `phase` question, a, b, move, fill, answer; 2.0-3.6 s each, 3 s on average. The camera
pushes in on the maps all the time.
The percentage comes from the stated areas, never from the drawing; `plan` refuses an outline more than
12% away from its stated area. `"fits": false` when A is the larger one.

Limits: flags of plain stripes only; outlines are traced by hand (approximate); shapes compared by area,
not by shape, and the film says so. Both countries are drawn flat around their own middle latitude.

State: implemented, not proven on film (stills looked at; no video rendered).
