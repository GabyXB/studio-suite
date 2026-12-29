# Sound: plan-to-final

Values below are the settings used; the result was measured (-15.2 LUFS, -1.3 dBFS), **not listened to**.

- Voices (Kokoro): narrator `am_michael` 1.05; child `af_heart`, pitch 1.22.
- Music: `tune` with a `style` in `production.json`, different for every film (`video-common/scripts/tunes.py`), ducked under speech. `"music": false` for the lowest moment (one shot, about 2.5 s).
- Sound names: `pop whoosh swish thud step boing ding gasp crunch chew squeak scratch slam riser tick shimmer womp`.

| Moment | Sound, gain |
|---|---|
| sketch appears / pencil writes | `scratch` 0.45 |
| wipe, split | `swish` 0.5, `tick` 0.5 |
| grow | `gasp` 0.4 then `shimmer` 0.4 |
| drawn problem | `squeak` 0.3 |
| travel | `whoosh` 0.3-0.5, `ding` as bicycle bell 0.3 |
| run | four `step` 0.6 every 0.27 s + `riser` 0.35 |
| landing | `thud` 0.55 + `crunch` 0.35 |
| plan breaks | `womp` 0.2 |
| last word | `boing` 0.3, 0.3 s after |

Paper sounds belong to the plan, world sounds to the picture. One effect per change.
