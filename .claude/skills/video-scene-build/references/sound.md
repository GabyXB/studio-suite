# Sound: scene-build

Everything is synthesized (`scripts/scenebuild.py` + `video-pet-confession/scripts/sound.py`). Mix: -14 LUFS, peak under -1 dB, music ducked under the voice.

## Music
The kit's own music, used by the whale film: 84 bpm waltz of music-box bells in A minor (Am, F, G, E), one bass note per bar, over a quiet drone at 55/82.5/110 Hz. Runs the whole film; set `"music": 0.4` on a shot to thin it (untested).

## Lights follow notes
`note1` ... `note10` are rising bells (A3 up to A5, an octave higher than written in `SCALE`). Play `noteN` 0.2 s after wipe N starts, gain 0.55. In the recap play all ten, 0.11 s apart, gain 0.28.

| Name | Use | Gain |
|---|---|---|
| `wipe` | every wipe | 0.25-0.4 |
| `noteN` | step N | 0.55 |
| `boom` | first frame, lamp, eyes opening | 0.35-0.8 |
| `thunder` | 0.05 s after a `flash` | 0.3-0.6 |
| `whale` | creature voice (use for any large creature) | 0.2-0.7 |
| `splash` | rise | 0.65 |
| `shimmer` | eyes | 0.4 |

Rain: `"light": "rain"` on every shot from the `wet` step, and on the hook if its night half shows rain.

## Voice
New narrator for every film, made with `voices.py` (see `video-common/delivery.md`); `bm_george` at speed 1.15 was the first film's draft voice, do not reuse it. 1.7-3.1 words/s over the film. Short sentences; leave 0.3 s after "Wait."

Not checked by ear: the balance was set by gain values and loudness measurement only.
