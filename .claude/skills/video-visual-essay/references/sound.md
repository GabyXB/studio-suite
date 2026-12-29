# Sound

All made in code (`scripts/essay.py`). Levels were checked by meter only (-14.2 LUFS, peak -1.4 dBFS); **nobody has listened to the mix yet**.

- **Voice:** Kokoro `bm_george`, speed .98; the answer line `speed` .82. Short sentences, gaps between them (`wait` .3).
- **Bed:** `pad` - slow minor chords, 4.8 s each, one felt note now and then; ducked under the voice.
- **Silence:** shot with `music: false` and `silence: {"from":0,"end":"end"}`, 1.1-1.2 s. The last 50 ms before it fade out. No sfx inside it.

| name | what it is | where | gain |
|---|---|---|---|
| `boom` | low soft impact, long tail | film start, chapter changes | .5-.8 |
| `knock` | wood on wood | parts meet | .8 |
| `air` | slow breath of noise | whips, forming, leaving | .35-.8 |
| `line` | thin rising hiss | a line draws | .45 |
| `glass` | clear bell | a line arrives, the term | .22-.3 |
| `note` | one soft tone | the key feeling | .2 |
| `lamp` | warm chord | the answer only | .85 |

The pet package's sounds (`tick`, `swish`, `thud`...) also work. At most one sound per event, never on a comma.
