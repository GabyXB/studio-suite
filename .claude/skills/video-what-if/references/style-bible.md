# Style bible: what-if

## The look
Smooth, rounded 3D like a family film: spheres and soft boxes, big white eyes with one glint, fresh saturated colours, real grass blades. No outlines on objects. Text is thick, rounded, with a heavy dark outline. The world is cheerful and tidy so that the explosion has something to spoil.

Two places only, and they mean something:
- **Garden** = the question and the chaos. Green grass, sunflowers, greenhouse, orange shed, vegetable beds, the sign.
- **Studio** = the truth. Round white pedestal with a coral ring, violet-to-peach background, dotted floor.

Cut to the studio exactly when the real answer starts; cut back exactly when the nonsense returns.

## Palette
| Part | Hex |
|---|---|
| sky | `#4aa8ea` to `#cdeefa` |
| grass, tips | `#6db344`, `#a5d862` |
| studio top, low, floor, ring | `#7d63dd`, `#ffb48e`, `#e8836b`, `#ff5a4a` |
| rainbow set | `#ef4b4b #f7913d #f9d23c #56b85a #3f8fe0 #8a5fd0` |
| text, outline | `#ffffff`, `#141026` |
| big title gradient | `#ffe14d` to `#ff5a36` |
| keeper: dungarees, shirt, boots | `#3f6fae`, `#f2ead8`, `#ef6f4b` |

`"palette"` in the film overrides `sky, grass, grassTip, studioTop, studioLow, studioFloor, ring`. The animal must not be green in the garden or peach in the studio.

## Space and framing
x right, y up, z to the camera, grass at y 0. Lens 46 degrees vertical: the frame is **0.48 x distance** wide. Animals are 2.5-4 tall and about 5-6 long; the keeper is 6 tall. Yaw 90 is a profile facing right, 0 faces the camera. An animal's `at` is its middle: in profile it reaches 2.4 to the front and 2.7 to the back.

| Frame | `pos`, `look` |
|---|---|
| animal and food | [0.6, 2.9, 13.6], [0.5, 2.1, 0] |
| food close-up, soft background | [2.6, 1.8, 7.8], [1.9, 1.35, 0.4], `"blur": 9` |
| animal, keeper, sign | [0, 3.5, 16], [0, 2.8, 0] |
| four legs, food and sign | [0, 3.0, 16], [0, 2.3, 0], ending at [0.3, 2.8, 14.8], [0.3, 2.2, 0]; sign behind, to the right of the head |
| studio, whole animal | [0.1, 2.7, 14], [0, 1.8, 0] |
| studio, face | [1.7, 2.4, 8.6], [0.35, 1.35, 1.2] |
| hero, low | [3.4, 0.8, 11.6], [-0.1, 2.5, 0] |

Captions sit at y 1420 with 92 px letters, titles at y 1450-1480, counters and labels at y 330-420. Keep mouth, food and jokes between y 420 and 1320.

## `production.json`
`cast`: a narrator `{"voice", "speed"}` without a type; animals `{"type": "snail" | "bird" | "quad", "look": {...}}`; a keeper `{"type": "keeper", "look": {...}}`.

| Animal | Look fields |
|---|---|
| all | `color belly accent iris wipe` (`"rainbow"` or a hex), `rim` (wheels), `wing` (spoiler) |
| snail | `shell` |
| bird | `beak`, `neck` (0.2 owl, 1.2 duck, 3 flamingo-long) |
| quad | `ears` round, pointy, floppy, long, side; `tail` thin, puff, none; `horns` true (small cones) or `"curved"` with `hornColor`, `beard`, `spots`, `nose` |
| keeper | `hair beard braids skin shirt overalls boots` |

Tested in a film: snail and keeper. Bird (neck 0.2 and 1.6) and quad were checked in stills: profile, eating, x-ray, vehicle. An owl reads as a duck unless its beak is hidden by a front view; a goat needs `"horns": "curved", "beard": true, "ears": "side"`, otherwise it is a dog.

Shot: `id`, `set` garden (default) or studio, `cam` {pos, look, pos2, look2, over, fov, punch, shake {t, k, end}, blur, follow, roll}, `lines` {who, text, key (hex of the `*word*`), say, speed, wait}, `actors`, `props`, `fx`, `sfx`, `music`, `dur`, `hold`, `still`.

**Actor cues** `{t, over, ease, ...values}`: at `t` the values start moving to the new ones and arrive after `over` seconds (0 = jump). Ease: smooth, linear, in, out, back.
- Animal: `at yaw pitch roll size head` (0 up, 1 eating) `turn look [x, y] lid lidL mouth sq` (squash) `fat wipe` (0-1 colour from nose to tail) `xray flow` (0-1.2 food through the body) `shiver walk flap wheels parts spin thrust stare` (no blinking).
- Keeper: `at yaw pitch roll lean armL armR [forward, sideways, elbow] headTilt brow mouth hat legs`.

**Props** (every prop stands on `at`, only `sheet` is centred on it; `color` works on all but `sign` boards, `seed` on random piles) `{kind, at, rot, size, t0, t1, pop, fall {t, over}, to, move, spin}`; kinds: paper, sheet, swirl, rocket, can (`text`), tyre, berry, egg, tile, teeth, sign (`text`, `big`, `color`). A pile that gets eaten: `"stack": 10, "cols": 4, "gap": [0.72, 0.8], "colors": [...], "feed": {"t": 0.45, "each": 0.13, "to": "snail", "fly": 0.24, "grow": 0.034}`; the animal swallows, bulges and grows by itself.

Times take voice marks: `line1.end`, `w:rainbow`, `+0.1`.
