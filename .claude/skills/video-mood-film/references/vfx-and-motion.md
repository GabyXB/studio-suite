# Effects and motion: mood-film

| Effect | Values | Where |
|---|---|---|
| trembling lines | noise shift up to 3.5 px, new drawing 8 times a second | `paint` shader |
| people | position and pose 12 times a second | `set()` |
| camera | every frame, plus a hand-held drift of 2 cm | `shotCam()` |
| light steps | 3 for moon and inside, 5 for lamps and phone | `FRAG` |
| bloom | everything over .62, blurred at a quarter of the size, added at .75 | `blur`, `paint` |
| wet road | the scene mirrored in y at half size, broken by noise | `ground.visible` pass |
| haze | 1 - exp(-distance x .0125) | `FRAG` |
| rain | three layers of streaks, brighter over lit parts | `world.rain` |
| bubble | grows .82 to 1 in .2 s from its corner, fades in the last .2 s | `bubble()` |

- One light change at a time. In the second the window goes dark nothing else moves.
- Smile after the message, never with it: .4-.6 s later.
- Walking: 1.0-1.3 m/s; the step length follows the distance, so feet do not slide on a straight path. Turns while walking were not examined closely.
- Blink: every 3.1 s for .12 s.
