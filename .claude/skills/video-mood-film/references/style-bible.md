# Style bible: mood-film

## Look
Three-step painted light, dark ink lines on lit things, violet strokes on dark things, dry-brush streaks, rain, bloom on lamps only. Drawing trembles 8 times a second, people move 12 times a second, the camera moves on every frame.

| Use | Key in `palette` | Value |
|---|---|---|
| sky at the top | `sky` | #0b0d22 |
| haze near the ground | `low` | #4a1f52 |
| shadow side | `shade` | #1c2150 |
| moon side | `moon` | #7f8fe0 |
| street lamps | `lamp` | #ffb35c |
| ink on lit things | `ink` | #07081a |
| stroke on dark things | `stroke` | #8e7be8 |

Fixed: bus #e2566e with cream #f0d9b8, warm window #ffc46a, coat #f0b53f, my bubble #5b6bf0, their bubble #fff1da. One warm coat against a cold street keeps the person findable at any distance. Only the default palette was rendered.

## Space
x right, y up, z along the road. The kerb with the house is +x. Road x -4 to 4, pavement 4 to 9, first row of buildings from x 8.5. The vehicle drives to +z. Its own x is 1.6; bus: 2.5 wide, 10 long, side at 1.25, windows y 1.4-2.4. Lamps stand at x 5.2, every 22 m, sides taking turns.

## production.json
`shots`: `id`, `dur`, `still`, `sfx`, `music`, `light: "rain"` (rain sound). No `lines`, `cast: {}`. Times below are seconds of the whole film, not of the part.

| Field | Meaning |
|---|---|
| `world.seed`, `length`, `lamps` | city layout; road from-to in z; metres between lamps |
| `world.sign` | text on the bus |
| `world.exposure` | `[[t, 0-1]]`; .22 is the dark of the loop (.1 and less fail the black-frame check) |
| `world.rain` | `[[t, 0-1]]` picture of the rain |
| `world.city_out` | `[t0, t1]`: city windows go dark one by one |
| `world.vehicle` | `type` bus or car, `x`, `z: [[t, z]]`, `head: [[t, 0-1]]`, `door: [open, close]`, `again: [t, z, speed]` puts it elsewhere from t on, for the loop |
| `world.rider` | `look` {coat, hair, scarf, skin}, `seat`, `face` (turn while seated), `leaves` (steps off), `path: [[t, x, z]]`, `turn: [[t, radians]]` (0 = +z, 1.57 = the house, -1.45 = the road), `phone: [[t0, t1]]`, `up` (looks up), `eyes`, `smile` |
| `world.home` | `window: [x, y, z]`, `sway`, `duck` (figure drops), `off` (light out, curtains shut), `peek` (curtain opens a crack) |
| `camera` | `[{t, on, p, look, fov, stop}]`; `on` is `world`, `vehicle` or `walker`: p and look are measured from it; `stop: 1` lets the camera come to rest at the key |
| `messages` | `[{t, end, from: "me" or other, name, text, y, size}]`; a bar in `text` starts a new line |

## Camera rules
- Vertical frame: fov 56-76. Under 50 the side view of a bus is a wall of paint.
- Every hold needs `stop: 1` on both keys around it, or the next move already pulls the subject out of the frame.
- Between two keys the camera goes nearly straight. If a bus, wall or person is on that line, add a key that goes round it.
- A face with a phone: 1.6-2.2 m away, fov 56-58, look at y of the mouth.

## A new place
Add geometry next to "street and city" with `mesh(geometry, mat(kind, colour), x, y, z)`. Kinds: 0 painted, 1 wet ground, 2 building with windows, 3 pure light, 4 lit inside, 5 flat silhouette. Put ground in `ground`, everything else in `root`, or it will not be mirrored in the road.
