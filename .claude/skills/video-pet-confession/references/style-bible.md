# Style bible: pet confession

## The look
Faceted low-poly 3D, matte, warm, one room. It should look like a cheap toy playset lit by a good photographer: big flat facets, dark warm shadows, no gloss, no outlines, no texture noise. The character is a big square head with two moving eyebrows; everything else is support.

Coordinates: x right, y up, z towards the camera; the floor is y 0. A pet is about 3 units tall and its head sits 1.4 in front of its `at` point. A human is about 6 units tall, eyes near y 5.1. The rug is centred on 0, the back wall is behind z -6. The lens is 42 degrees vertical, so the frame is **0.43 x distance** wide at the subject.

## Proportions
- Pet: head at least half the character, short legs, body small. Contrast with the wall: brown, black, grey or white on the green room; never a green pet.
- Eyes: white rectangles with black pupils and one white glint. Brows are two loose bars; they carry the expression. Mouth jumps from a line to a black hole with a pink tongue.
- Human: same facets, one strongly coloured top, less expressive than the pet.
- Give each character one thing that reads at thumbnail size: scarf, patch, glasses, moustache, bun.

## Palette
| Part | Hex |
|---|---|
| example dog fur / belly / ear | `#d9883d` / `#f8ecd4` / `#7d4426` |
| scarf | `#2456c8` |
| example human top / trousers / hair | `#8a5fd0` / `#34507a` / `#8a4322` |
| red accents (brick, curtain family) | `#e4473c` |
| teal props (bowl, crate) | `#2f9c95`, `#3aa39b` |
| chicken / bone | `#c8702c` / `#fbf3df` |
| caption white, key word, outline | `#ffffff`, `#ffd43b`, `#1a1016` |
| caption colour for the human | `#8fe3ff` |

Red belongs to things that matter to the story. Change fur, scarf and human clothes for each film, keep the room.

## Light (`"light"` on a shot; default `morning`)
| Name | Sun, strength | Fill | Use |
|---|---|---|---|
| morning | `#ffe0b0` 3.1 | 1.75 | default |
| noon | `#fff3dc` 3.4 | 1.95 | a second time of day in a montage |
| evening | `#ff9a5c` 3.0 | 1.1 | regret, romance, fake drama |
| night | `#8fb0ff` 1.6 | 1.2 | crimes; keep faces turned to the camera, it is dark |
| rain | `#cfdcf0` 1.5 | 1.5 | "next morning", consequences; rain shows in the window |

## Framing in 9:16
| View | Head or body | Pet view values: distance, camera y, look y |
|---|---|---|
| tight | head 90-110 % of width | 4.0, 2.4, 2.2 |
| close | head 70-90 % | 5.3, 2.5, 2.0 |
| medium | whole pet, 45-60 % | 8.6, 2.9, 1.5 |
| wide | pet 20-30 % with the room | 11, 3.8, 2.6 |
| pet and human together | both heads inside | `pos` [0.3, 3.8, 13.4], `look` [0.1, 2.75, 0], pet x -1.3 to -0.8, human x 1.4 to 1.7 |

- `tight` and `close` aim at the head. The other views aim at the body.
- Eyes between 25 % and 45 % of the height. Captions own the band y 1300-1500; keep mouths, paws and props that matter out of it. Lower `dy` by 0.4 to lift the subject.
- Keep the top 220 px and bottom 380 px free of anything needed: the app covers them. Same for the right 120 px between y 1000 and 1600.
- Camera at the pet's eye height or a little above. Look up at a pet only when it feels powerful, look down only when it is caught.
- Yaw: 0 faces the camera, positive turns to the right of the frame. A talking pet stays within 26 degrees; a walking one 48-62.

## `production.json`
```jsonc
{
 "title": "Wrong Leg",
 "cast": {
  "biscuit": {"type": "pet", "voice": "am_fenrir", "speed": 1.08, "pitch": 1.06,
    "look": {"fur": "#d9883d", "belly": "#f8ecd4", "ear": "#7d4426", "ears": "floppy", "tail": "curl", "scarf": "#2456c8", "patch": "#7d4426"}},
  "greg": {"type": "human", "voice": "am_puck", "caption": "#8fe3ff", "look": {"hair": "#8a4322", "shirt": "#8a5fd0", "pants": "#34507a", "moustache": true, "glasses": "#2a1c20"}}
 },
 "shots": [ /* see below */ ]
}
```
Pet look: `fur belly ear inner nose` colours, `ears` floppy | pointy | long | round, `tail` curl | long | puff | none, `stripes`, `patch`, `scarf`, `size`. Cat = pointy + long; bunny = long + puff.
Human look: `hair shirt pants` colours, `style` flat | bun | cap, `moustache`, `glasses`.

One shot:
| Field | Meaning |
|---|---|
| `id` | two digits, in order |
| `light`, `music` | light name; `false` silences the music in this shot |
| `lines` | `{who, text, say?, speed?, shout?, wait?, gain?, vo?}`; `vo: true` is a thought, the mouth stays shut; `|` splits captions, `*word*` is yellow, `say` is a different pronunciation, `wait` is silence before the line |
| `lead`, `hold` | seconds before the first line (0.08) and after the last (0.06) |
| `dur` | minimum length; required when nobody speaks |
| `cam` | `{on, view, side, dx, dy, lift, push, orbit, over}` or `{pos, look, pos2, look2, over}`; plus `punch: [{t, k}]`, `shake: [{t, k}]`, `fov`, `roll` |
| `actors` | per name a list of cues `{t, pose, face, at, to, over, ease, yaw, look, head, fat, leg, blend, noBlink}`; a cue inherits what it leaves out |
| `props` | `{kind, at, rot, size, t0, t1, pop, fall, to, move, hold}`; `hold` is `name.right`, `name.left`, `name.mouth` or `name.head` |
| `fx`, `sfx` | see `vfx-and-motion.md`, `sound.md` |
| `still` | second used by `stills` |

Times are seconds inside the shot or marks from the voice: `line1`, `line1.end`, `w:chicken`, `w:leg#2` (second time the word is said), `end`, each with `+0.1` or `-0.1`. Prefer marks: they survive a rewrite.

Pet poses: stand, sit, lie, pawUp, limp, walk, run, jump (`h`, `time`), flop, chew, eat, freeze, shake. `leg` 0 or 1 picks the front paw.
Human poses: stand, sit (on the floor), seat (on a sofa), gasp, hips, bend, offer, point, limp, hop, hold, phone.
Faces: deadpan, neutral, smug, sad, panic, freeze, shout, angry, squint, happy, sleep, dead. `sleep` closes the eyes and needs `noBlink`; `dead` also opens the mouth.
Props: drumstick, bowl, kibble, brick, leash, crate, phone, scale, sofa (`color`, `cushion`), cushion, clock (`hour`, `min`), phone with a lit `screen` colour, sign (`text`, `w`, `h`, `bg`, `fg`, `font`).
**On the sofa:** sofa `at` [0, 0, -1.5], human `seat` at [0.35, 0, -1.05], pet `lie` on the lap at [-0.1, 1.78, 0] with yaw -68, camera `pos` [0, 4, 11.8], `look` [0, 2.9, 0]. Pet alone on it: sofa z -0.6, pet [0, 1.4, 0.2], view `close` with `dy` 0.9 and `lift` 0.95. See `videos/nap-trap` if it exists.

There is one room, the kitchen. A new prop is one function in `PROPS` in `assets/pet.html`, built from `loft`, `box`, `cyl`, `gem`, standing on its origin.
