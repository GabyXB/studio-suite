# Style bible: visual essay

Product photography of ordinary things. Everything below was rendered in `examples/empty-chair` or the kit sheet unless marked **untested**.

## Picture
| | dark | light |
|---|---|---|
| background (top, middle, bottom) | `#040405` `#131316` `#060607` | `#b9b9bc` `#e9e8e6` `#cfcfd0` |
| floor | `#17171a`, rough .9, mirror 24 % | `#d9d8d5`, rough .55, mirror 12 % |
| key / rim / sky fill | 1.5 / 3.2 / 0.5 | 1.45 / 1.1 / 0.95 |
| exposure / vignette | 1.05 / 0.34 | 1.02 / 0.12 |
| words | `#f4f2ee`, soft dark halo | `#101012`, soft light halo |
| use for | hook, mystery, answer | explanation, measurement |

- **No horizon.** The floor fades out between 0.9 and 3.4 m from the object, so there is never a line behind it.
- **Accent:** amber only. Lines and emissive `#ff8a1e`, ghost `#c85a0a` to `#ffb45a`, lamp `#ffab57`, word `#ffa03c` (dark) / `#d9650a` (light).
- **Materials:** `lacquer` (black, clearcoat), `ash` (**untested**), `steel`, `porcelain`, `matte`, `black`, `glass`, `amber`, `wall`.
- **Camera realism** (automatic, 40 samples per frame, 24 in stills): depth of field from `ap`, motion blur from `blur` (shutter = blur/60 s), soft shadows, contact shading, glossy mirror, glow on highlights above 1.5, ACES tone curve, grain 0.012, dither.

## Type
Manrope (OFL). Small line 60 px weight 500, `*key*` words 116 px weight 800, tracking -3 px. Rows 82 / 132 px high, centred, max 900 px wide, start at `textY` (default 260). Each word rises 12 px out of 14 px of blur in 5 frames; leaves in 3. No bounce. Words sit at the top, the object in the lower two thirds.

## Framing (lens `fov` 28, vertical)
At distance `d` the frame is `0.50 d` m tall and `0.28 d` m wide. A chair (0.97 m): `d` 3.4-4.5 with `look` y 0.65-0.85. Put `look` above the object's middle to push it under the words. Macro: `d` 1.0-1.5, `ap` 0.028.

## production.json
```json
{"title":"...","cast":{"narrator":{"voice":"bm_george","speed":0.98}},"shots":[SHOT, ...]}
```
| SHOT field | meaning |
|---|---|
| `id`, `look` | "01"; `dark` or `light` |
| `objects` | list, below |
| `cam` | keys `{t,pos,look,fov,ap,focus,roll,ease}`; `ap` lens radius in m; `focus` m (default: distance to `look`, **untested** override) |
| `light` | keys `{t,key,rim,sky,env,bg,exposure,lamp,lampPos,lampAt,sunPos,black,white}`; first six are multipliers of the look (`lamp` is absolute, 0 = off, 5.2 = the answer); `black`/`white` fade the frame 0-1 (**untested**) |
| `lines` | `{who,text,say,wait,speed,gain,linger}`; `\|` splits captions, `*word*` big, `*^word*` big and amber; `linger` keeps the last caption longer |
| `lead`, `hold`, `dur` | seconds before the voice, after it; minimum length |
| `textY`, `blur` | top of the words in px; shutter multiplier (1.4-1.6 for a whip) |
| `silence` | `{"from":0,"end":"end"}`: digital zero there; also set `"music": false` |
| `sfx` | `{t,name,gain}` |

Times are seconds in the shot or marks: `line2`, `line2.end`, `w:back`, `w:back#2`, `end`, each with `+0.2` / `-0.1`. `ease` on a key says how it is reached: `smooth` (default), `linear`, `in`, `out`, `inout`.

## Objects
Common fields: `type`, `at` [x,y,z], `rot` [deg], `scale`, `mirror` (false = no reflection), `state` {numbers}, `keys` [{t, any of at/rot/scale/state}].

| type | parameters | animated state |
|---|---|---|
| `chair` | `material` | `explode` 1 apart, 0 built |
| `figure` | `pose` sitting/standing (standing **untested**); `style` omit = ghost of light, `solid`, `shadow` (invisible, seen only as the lamp's shadow) | ghost: `show` 0-1 forms upward, `gone` 0-1 leaves head first, `opacity`; shadow: `lean` deg |
| `measure` | `which` back/height/arms (drawn on the chair) | `draw` 0-1 |
| `orb` | `r`, `material` | |
| `dial` | `r`, `accent`, `material` | `turn` deg, `draw` |
| `door` | `material` | `open` deg |
| `stairs` | `steps`, `material` | `draw` steps drop in |
| `blocks` | `count`, `accent` index | `draw`, `twist` |
| `frame` | `w`, `h`, `material` | |
| `cup` | `material` | |
| `cairn` | `count`, `seed`, `accent` | `draw` |
| `key` | `material` | |
| `lamp` | `material` | `on` 0/1 |
| `wall` | `material` | (behind the object, to catch shadows; z -0.85) |
