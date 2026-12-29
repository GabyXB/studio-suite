# Style bible: escalation story

## The look
Inked toy cartoon: three-step toon shading, a plum outline about 6 px wide on every solid, round bodies (lathe bean, capsules, mitten hands), big heads with a painted face on a curved patch and a separate 3D nose. Type is Titan One. Text sits on solid rounded slabs with a plum border and a hard drop, tilted 1-3 degrees. No blur, grain or bloom. It differs from the what-if and pet packages by the outline, flat toon steps, slab captions and growth meters.

## Palette
| Part | Hex |
|---|---|
| ink (outline, text) | `#3a1c40` |
| cream (narrator slab) | `#fff4dc` |
| coral (key word, awning) | `#ff5a45` |
| mustard (count meter) | `#ffc233` |
| pink (money meter) | `#ff8fb1` |
| mint (countdown after the turn) | `#8fe3c0` |
| teal, lilac, tomato | `#1fa39a`, `#b69cf0`, `#ff3b30` |
| yard sky | `#62cfe0` to `#fff0d2` |
| night sky | `#1d1b52` to `#5b4a9e` |

## Places (`"set"`)
| set | holds | good for |
|---|---|---|
| `yard` (default) | grass, picket fence, two houses, tree, flowers | the lie, neighbours, first crowd |
| `shop` | shelves, lamps, checker floor | secret buying, piles |
| `square` | five house fronts, clock tower, bunting, trees | public scale, stage, giants |
| `kitchen` | tiled wall, window with moon, counter | secrets; add `"night": true` |

`night` works in any set. These four belong to the example film. For another place copy the kit page (`assets/`) to `videos/<slug>/page.html` and add a set there (example: `pier` and `deck` in `videos/waving-back/page.html`). In a head shot the meter at y 360 can cover the hair: lower `f` or aim lower.

## Space
x right, y up, z to the camera, floor y 0. An adult is about 5 tall; head centre near 4.2. At fov 40 the frame width is 0.41 x distance, the height 0.73 x distance. Keep faces and objects between y 420 and 1300 of the canvas; captions sit at 1420, meters at 360.

## `production.json`
`{"cast": {...}, "shots": [...]}`

**Cast:** `"name": {"voice", "speed", "caption": "#hex slab", "look": {...}}`. The example has three Kokoro voices; a new film gives every speaker `persona` and `arc` (`video-common/workflow.md`) and uses Kokoro only as a draft.

| look | values |
|---|---|
| `age` | `child` (0.66 size, bigger head), `adult`, `old` (stoop, white hair) |
| `body` | `slim`, `round`, `tall`, `average` |
| `hair` | `short bob bun curly spiky long quiff bald` + `hairColor` |
| `wear` | `shirt dress apron overalls suit` + `top bottom accent sleeves:"short" sash shoes` |
| `hat` | `none cap straw sun chef top` + `hatColor` |
| other | `skin nose glasses mustache beard sticker` (text of a paper tag on the hat) |

**Shot:** `id, set, night, cam, actors, crowd, props, lines, fx, sfx, music, dur, hold, still, nocap`.

**Camera:** `{"on": actor, "d", "d2", "f", "az", "el", "punch": [{"t","k"}], "shake": [{"t","k","end"}]}` aims at the head; `"part": "sticker"` aims at the hat tag. `"look": [x,y,z]` replaces `on`. `f` is the screen height of the target (0 top, 1 bottom). Or `pos, look, pos2, look2`.

**Actor cues:** list of `{t, over, ease, at, yaw, roll, size, pose, face, look [x,y], nod, turn, hop, wag, hatOff, sticker}`. An actor without cues is hidden. Cues do not carry to the next shot.

**Poses (18):** `stand wave cheer point shrug hold offer hide cross facepalm think panic walk run eat mic show sit`.
**Faces (14):** `neutral happy grin proud worried shock sick angry sly cry sweat deadpan wow` and the automatic talking mouth.

**Crowd:** `{n, at, cols, gap, yaw, pose|poses, face|faces, hop, t, each, chant}` or a list of these. People are generated from seeds (age, body, hair, clothes, hat, glasses).

**Props:** `{kind, at, rot, size, color|colors, t0, t1, pop, count, arrange: row|grid|ring|scatter|heap, gap, each, drop, grow {from,to,t,over,ease}, to, move [t0,t1], arc, tumble, spin, shake, on: actor, part: handR|handL|hands|hat}`.
Kinds: `tomato apple pumpkin egg jar cake box crate balloon coin sticker sign(text,w,h) bin table stall(text) truck(text) barrow stage mic spoon trophy`.

Times take voice marks: `line1`, `line1.end`, `w:giant`, `+0.1`.
