# Style bible: plan-to-final

## Two looks
| | Plan (pencil) | Picture (finished) |
|---|---|---|
| Ground | paper `#f2ebd9`, grain, blue rules every 72 px at 16 % | sky gradient, parallax hills, blurred far layer (3 px) |
| Line | graphite `#3b3a40`, 3.6 px double wobble, redrawn every 6 frames | 2.5 px dark edge at 50 %, warm rim light 13 px top-right |
| Tone | diagonal hatching on colours darker than 0.55 luminance (step 18 px, 11 px under 0.38) | top-light to bottom-dark gradient per shape, +13 % / -20 % |
| Accent | red pencil `#b4432f` (notes, arrows, frame number, untied lace) | caption key word `#ffc857` |
| Frame | panel x 56-1024, y 330-1415, two wobbly borders | full bleed, vignette 45 % |

Sky: day `#7fc0d8`→`#f4e2c4` · golden `#e8a07a`→`#fbe0ae` (multiply `#ffe3c2`) · evening `#4d4f7e`→`#f0a37c` (multiply `#d6c4ea`).
Cast colours in the example: dad `#2f7276`, child `#e4573d` with helmet `#3f9488`, bike `#e2a32f`. One warm saturated colour per character.

## Type
Patrick Hand (`Pencil.ttf`): notes 58 px, header 62 px. Young Serif (`Title.ttf`): captions 66 px on a `rgba(34,24,40,.86)` rounded plate, max width 880 px, two lines possible. Caption centre y 1480 (full shots), y 872 (duo). Both OFL, licences in `assets/`.

## Framing
World units: ground y = 0, up negative; grown-up about 640 tall, child about 420. `cam [x, y, zoom]`: world point x,y lands at screen (540, 925); zoom is multiplied by 1.17. Story shots: y -270 to -375, zoom 1.05-1.5. Visible half width = 540 / (zoom x 1.17).

## production.json
```json
{"title": "...",
 "cast": {"dad": {"voice": "am_michael", "speed": 1.05, "look": {"body": "adult", "...": "..."}},
          "kid": {"voice": "af_heart", "pitch": 1.22, "look": {"body": "child"}}},
 "shots": [{"id": "01", "set": "park", "time": "golden", "title": "DAD'S PLAN", "frame": "1 of 6",
   "cam": [-30,-285,1.14], "cam2": [-25,-285,1.19],
   "mode": {"kind": "wipe", "t0": 0.75, "t1": 2.1},
   "lines": [{"who": "dad", "text": "Saturday. I made|a *plan.*"}], "lead": 0.08, "hold": 0.3,
   "props": [{"id": "b", "kind": "bike", "at": [60,0]}],
   "actors": {"dad": [{"t": 0, "x": -230, "pose": "hold", "hold": "b", "face": "proud"}],
              "kid": [{"t": 0, "on": "b"}]},
   "plan": {"actors": {}, "cues": {}, "props": [], "hide": []},
   "notes": [{"text": "1. I hold on.", "x": -150, "y": -640, "ax": -20, "ay": -245, "t": 0}],
   "sfx": [{"name": "scratch", "t": 0, "gain": 0.45}]}]}
```
`|` splits captions, `*word*` colours it. Times are seconds in the shot or marks: `line2`, `line2.end`, `w:word`, `w:word#2`, `end`, with `+0.2`/`-0.1`. Keys resolved as times: `t t0 t1 from move end`.

| Field | Values |
|---|---|
| `set` | `park` `street` `room` |
| `time` | `day` `golden` `evening` |
| look | `body` adult/child · `skin hair top topDark legs legsDark shoes` · `hairStyle` short/pony/bun/long · `beard glasses helmet stripe lace` |
| actor cue | `t over ease` · `x y s rot flip` · `pose` · `face` · `turn` -1..1 · `nod` rad · `on` bike id ("" gets off) · `hold` bike id · `wob` degrees · `lean` rad · `lace` 0 |
| pose | `stand walk run hold reach wave cheer catch sit trip` (walk and run step with `x`) |
| face | `calm happy joy worried surprised yell proud soft sad` |
| prop `kind` | `bike tree pine bench fence house lamp mailbox bush flowers leaves kite ball balloon helmet puddle table cake sofa frame` |
| prop fields | `id at s flip rot color lit front air cues` (`cues`: `x y s rot burst`) |
| mode | `final` · `plan` · `split`(from_x,to_x,slant,t0,t1) · `wipe`(slant,t0,t1) · `grow`(rect,t,t0,t1) · `edge`(origin,t0,t1) · `duo`(z,dy,label); all take `ease` |
| other | `notes`(text,x,y,ax,ay,t,size,ink,strike) · `stamp`(text,t,y,size) · `capY` · `music` false/0-1 · `still` |

The kit has no beach, no separate set for the plan, no carried objects, and `plan.props` adds to the picture's props. For any of these copy `assets/plan.html` to `videos/<slug>/page.html` (example: `videos/beach-day/page.html`).

In `split` and `wipe` the picture is left of the line, the plan right. `plan.actors.<name>` and `plan.cues.<prop id>` **replace** that list in the drawing only.
