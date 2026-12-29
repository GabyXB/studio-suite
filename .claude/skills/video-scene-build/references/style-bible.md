# Style bible: scene-build

All values are the ones rendered in `examples/whale-light` unless marked "untested".

## The look
- Stylized diorama from primitives. No outlines, no image textures: all detail is shader noise.
- **Before:** day, flat colours, one broad highlight, sky `#cbdcee` to `#8fb4d8`, sea `#3f93a3` range.
- **After:** storm night, sky `#0f1933` with cloud band `#29335a`, moon at direction (0.30, 0.235, -0.92), warm windows `#ffb45a` against cold moonlight `#8aa4e8`, cyan creature marks `rgb(0.2,0.9,1.0)`, amber eyes `#e8b64a`.
- Warm against cold is what makes the last frame rich. Give every scene at least 3 warm lights.

## Layout on 1080x1920
| Thing | Place |
|---|---|
| Hook title card | x 90-990, y 250-580, radius 36 |
| Step card | x 60-760, y 240-612; number 44 px mono, ten lamps, name 70 px Poppins, italic 92 px Instrument Serif `#f2c86b`, code 44 px Space Mono (shrinks to fit) |
| Hand note | 70 px Caveat, white with dark outline; keep its y at 1340 or less |
| Red ring | `#ff5d5d`, 8 px, radius 62 (78 on lamps) |
| Captions | centre x 520, y 1470, 62 px Poppins, outline 14 px, key word gold |
| before/after chips | y 1282-1354, 46 px |
| Wipe line | 6 px white, round handle at y 960 |
| Recap | x 70-1010, y 236-656, two columns of five |

Nothing needed sits in the top 220 px or bottom 380 px.

## Camera
Perspective, vertical fov 38. Wide view: `pos [1, 11.6, 32]`, `look [0.1, 4.5, 0.5]`; this puts an island of width 11 and a tower of height 9 inside the frame below the title card. Close views: distance 13-21. Each shot eases from `pos`/`look` to `pos2`/`look2` with smoothstep, and flies from the previous shot in its first 0.55 s (`"fly": 0` cuts the fly).

## The ten flags, in step order
| # | Flag | What the page really does | Where to show it |
|---|---|---|---|
|1|`noise`|value-noise fbm multiplies the colour by surface kind; foam breaks up|lawn, cliff|
|2|`bump`|normal bent by the screen derivatives of a height function|brick wall|
|3|`ao`|24-sample screen-space occlusion, radius 0.85 units|barrels, fence, cottage foot|
|4|`shadow`|2048 px depth map, 25-tap filter|wide, from the side|
|5|`night`|night sky, moon key, ACES fit, exposure 1.55, vignette, lightning allowed|wide|
|6|`wet`|darker base, puddle mask with gloss 260 against 28, rain lines, bigger waves|dock, rocks|
|7|`reflect`|half-size mirrored camera into a texture, rippled, mixed by Fresnel|low, lots of sea|
|8|`fog`|distance beyond 30 units plus low mist, moving wisps|wide with far rocks|
|9|`bloom`|emissive surfaces, point lights, beam, 5-level blur|near the lamp|
|10|`rim`|`(1-N·V)^3` cold edge, strongest on the creature|the creature|

Keep this order: small to large, and `rim` last because it starts the turn.

## production.json
```json
{"title": "Bath toy", "scene": "lighthouse",
 "cast": {"narrator": {"voice": "bm_george", "speed": 1.15}},
 "recap": ["Noise", "Bump", "..."],
 "shots": [{
   "id": "07", "step": 6, "light": "rain",
   "cam": {"pos": [-3.6,6.4,15.5], "look": [-0.7,1.4,2.6], "pos2": [-2.6,5.8,14.6], "look2": [-0.7,1.4,2.6]},
   "lines": [{"who": "narrator", "text": "Roughness.|Everything wet|*shines.*"}],
   "lead": 0.12, "dur": 2.4, "hold": 0.12,
   "wipe": 0.7, "wipe_len": 0.42,
   "card": {"title": "Wet", "italic": "Roughness", "code": "gloss = mix(\n  28, 260, wet)"},
   "note": {"text": "wet here,\ndry there", "at": "jetty", "x": 660, "y": 1270, "from": 1.0, "r": 62},
   "sfx": [{"name": "wipe", "t": 0.7, "gain": 0.35}, {"name": "note6", "t": 0.9, "gain": 0.55}]
 }]}
```
| Field | Meaning |
|---|---|
| `step` | flags on after this shot (0-10) |
| `from_step` | flags on before the wipe; default `step-1` with a card, else `step` |
| `wipe`, `wipe_len` | second the line starts and how long it takes; left of the line is new |
| `split` | held before/after: `{"left":0,"right":10,"chips":true,"keys":[[t,x],...]}`, x 0-1080 |
| `card`, `note`, `title` (+`title_at [from,to]`), `recap [from,to]` | 2D layer; `title_at` from -1 means already there |
| `note.at` | anchor name of the scene or a world point `[x,y,z]` |
| `wake`, `eye`, `gaze`, `lift`, `spout`, `lamp` | creature and lamp: a number, or `[from, to, t0, t1]` |
| `flash`, `shake` | list of seconds: lightning, camera shake |
| `beam`, `bolt` | untested: beam angle in radians; azimuth of the lightning bolt |
| `light: "rain"` | rain sound under this shot |
| `lead`, `dur`, `hold`, `music`, `sfx` | as in the pet builder |

Lighthouse anchors: `grass brick corner foot sky jetty water far lampA outline eye`. Cabin has the same names.

## A new scene
Write `name(root) { ... },` in `videos/<slug>/scene.js` (with the comma at the end; model: `videos/night-feeding/garden.js`, or `cabin` in the page). Build with `add`, `egg`, `rock`, `gable`, `tufts`, `eyeball`, `spout` and `mat(colour, kind, {glow, glowCol, axis, double})`. Kinds: 0 paint, 1 grass, 2 rock, 3 brick (`axis` = tower centre), 4 planks, 5 creature skin, 6 roof tiles, 7 foliage, 8 glass or lamp. Return:
```js
{ lamp, noBeam, anchors: {...}, shore: [[x, z, rx, rz] /* up to 6, for foam */],
  lights: (t) => [[Vector3, '#colour', strength] /* up to 6 */],
  update(s) { /* s.t s.lift s.eye s.look s.spout s.night */ } }
```
The sea is always drawn at y = 0: raise the ground above it, or cut a hole in the ground to get a pond. Keep the point lights at strength 0 until the Bloom step, or the earlier steps already look like night windows. A head that must read as a tortoise needs a beak and a long neck; two big eyes on a ball read as a frog.
Motion must use `Math.sin(t * w(speed))` so the last frame meets frame 0.

## Do not
- No wipe over an area where nothing changes (check the still at `wipe + 0.2`).
- No new idea of colour per step: one day palette, one night palette.
- No thin parts of the hidden creature above water before the reveal.
