# Sound: painted-documentary

Added by `docu.py`: `umbrella` (cloth snapping open), `whack`, `stamp`, `crowd` (murmur without words), `hooves`, `boom`. All others: `video-common/scripts/sound.py`.

| Moment | Sound | Gain |
|---|---|---|
| first picture | `crowd` | .5 |
| big word | `stamp` or `boom` | .5-.7 |
| object | its own sound, every time it appears | .7-1 |
| walking | `step` every .45 s | .35 |
| blow | `whack` on the word, `thud` .35 s later | 1, .6 |
| after the last word | one `ding` | .5 |

- Music: `tune` per film from `tunes.py` (key, tempo, lead); check it with `variety.py`. Quiet, under the voice all the time.
- Narrator: a new persona for every film, through `voices.py`. Describe an ordinary storyteller; never a real person or "documentary voice".
- 0.25-0.4 s of `wait` before the second half of a joke.
