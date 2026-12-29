# Style: painted-documentary

**Look:** coloured people from old prints stand in front of paler paintings; warm brown, green-blue bands, white serif italic, dust, fine raster lines, dark corners, one diagonal ray of light. Everything moves on twos (15 new pictures a second).
People are sharp and full colour, places are blurred by 3 and darker (`tone`): that is what separates them, not a white scissor edge.

## Space
Units are pixels at depth 0. The camera stands 1600 in front. `z` > 0 is nearer. `y` grows downwards; feet of people y 1540-1680; stones `floor.y` 1560.
| Thing | z | h |
|---|---|---|
| place (`back: true`, x/y are its middle) | -900 | 2700-3500 |
| people behind | -420..-200 | 900-1000 |
| hero | 60..140 | 1200-1330 |
| somebody passing in front | 200..260 | 1200+ |
A place behind a floor: put its ground near the floor line (`y` 200-350 at h 2700-3000), otherwise the floor cuts people at the waist.

## production.json, one shot
```json
{"id": "08", "lines": [{"who": "narrator", "text": "He *opens* it| in the middle of the street.", "how": "...", "speed": 1.03}],
 "layers": [{"img": "street", "back": true, "x": 540, "y": 220, "h": 3000, "z": -900, "blur": 3, "shadow": false},
            {"img": "hanway", "x": 540, "y": 1620, "h": 1300, "z": 60, "act": "sway", "enter": "up"}],
 "floor": {"y": 1560}, "rain": 0.8,
 "cam": [{"t": 0, "x": 540, "y": 1500, "z": 500}, {"t": "w:opens+0.5", "x": 540, "y": 760, "z": 120, "ease": "out"}],
 "words": {"y": 340, "size": 92, "one": true}, "sfx": [{"t": "w:opens", "name": "umbrella", "gain": 1}]}
```
- Film level: `art` {name: {file, parts?}}, `grade` (CSS filter over everything), `tune`, `cast`.
- Layer: `x y rot alpha` are numbers or `[{t, v}, ...]`; `from`/`to`; `enter` up, left, right, pop; `flip`; `tone`, `blur`.
- `act`: `walk` (with `pace`, and `parts` for legs), `laugh`, `shout`, `sway`, `ride`. Give neighbours a different `phase`.
- `words`: `style` band, card or plain; `one` shows one caption at a time; `world: true` lets the camera leave them behind (then `audit` often finds them outside the frame).
- `card: true` on a shot gives the pale empty page: for a joke or a year.
- `*word*` makes its line 1.55 times bigger. Never the whole film: one per shot at most.

## Do not
Words on a face · empty band waiting for its word · the same place four shots running · two people of the same height side by side · a picture enlarged more than about 3 times unless it is blurred behind people.
