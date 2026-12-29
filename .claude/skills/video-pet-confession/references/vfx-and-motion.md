# Effects and motion: pet confession

Every effect answers a question the viewer has: what hit, who panics, how fast. If the shot works without it, leave it out. The references use few: speed blur, impact stars, coloured sound rings, tears (v21, v28).

## Motion rules
- The kit is a pure function of the frame number. No clock, no unseeded random.
- **Poses snap, bodies slide.** A pose changes in 0.13 s (4 frames). `blend` 0.05 for an eye dart, 0.10-0.16 for a leg swap.
- Travel: `ease: "linear"` for walking and limping, so feet do not skate; the default smooth curve for props.
- Faces change on a word, usually 0.05-0.1 s **before** it. The face tells the joke, the word confirms it.
- One idea per shot moves. If the pet acts, the camera holds or creeps.
- After an impact: 0.3 s of nothing.

## Camera
| Move | JSON | Use |
|---|---|---|
| hold | nothing | most shots |
| creep | `"push": 0.1` | statements; 0.2-0.3 with `"over"` for suspicion and the last stare |
| punch-in | `"punch": [{"t": "w:other", "k": 0.86}]` | the word that turns the scene; 3 frames; 0.9 mild, 0.78 hard |
| shake | `"shake": [{"t": 0.34, "k": 0.3}]` | impact only; 0.12 gasp, 0.2 weight, 0.3 body fall; dies in about 0.4 s |
| dolly | `"pos2"`, `"look2"` | ending, leaving a two-shot |
| orbit | `"orbit": 30` | alarm, once per film at most |

Never roll the camera and shake it together. Never punch twice in one shot.

## Effects
| Effect | JSON | Values |
|---|---|---|
| dust | `{"kind": "puff", "t": 0.32, "at": [0, 0.05, 1.2], "size": 0.75}` | cream `#fff6e4`, 9 puffs, 0.7 s; size 0.3 for food, 0.75 for a body, 1.1 for a sprint start. Above 1 it hides the actor. Put it in front of or behind the body, not on it. |
| sweat | `{"kind": "sweat", "t": 0.1, "over": 0.8, "on": "greg"}` | two drops beside the head; only while someone is lying badly |
| speed lines | `{"kind": "speed", "t": 0.3, "over": 0.8}` | cream, edges only, redrawn every 2 frames |
| sound rings | `{"kind": "rings", "t": 0, "over": 0.8, "at": [..], "to": [..]}` | yellow `#ffd84a`, from a mouth or device to an ear |
| flash | `{"kind": "flash", "t": 0}` | cream, 0.12 s; camera click or alarm, once |

## Props
- Appear: `"pop": true` with `t0` on a word; overshoots and settles in 0.16 s. Three in a row, 0.12 s apart, reads as "a lot".
- Fall: `"fall": {"t": 0.02, "from": [1.5, 5, 1.2], "over": 0.3}`; one small bounce is built in.
- Slide: `"to": [0.8, 0.42, 1.4], "move": [0.12, 0.5]`.

## Transitions
Hard cuts only. Cut on the last word, on a landing, or in the middle of a step so the next shot continues it. For a time jump change the light and mirror the direction of travel (see SHOT-08). No fades, wipes or zoom blurs.

## Captions
Drawn by the kit: Poppins Bold 80 px (shout 104), centre y 1400, two lines at most, outline 24 % of the size, pops from 86 % to 100 % in 3 frames. 1-4 words each, at most 7. Split with `|` where the voice breathes, and keep the joke word out of the caption before it.
