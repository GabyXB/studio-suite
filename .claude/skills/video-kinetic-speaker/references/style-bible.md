# Style bible

Values below were used in the `nineteenth-fern` stills unless marked "untested".

## Speaker (`assets/speaker.js`)
(June, the example.) Signed distance field character, raymarched in WebGL2 at 1.5x and scaled down. Big eyes with lids and catch lights, brows, lips, teeth and tongue, round glasses, auburn bob, knit turtleneck, hands with five fingers.
Skin `LOOK.Skin` linear [.79,.50,.37]; hair [.20,.065,.030]; knit [.66,.36,.035]; iris [.10,.20,.13].
Loop bounds use the uniform `uZ`: without it the shader compile on d3d11 ran for many minutes.

- Faces: flat, guilty, worried, shock, smug, aside, sad, imitate, warm, deadpan (deadpan and smug-with-hands barely tested). A list `[{"t":0,"is":"flat"},{"t":"w:fern","is":"sad"}]` changes face on a word (untested).
- Poses: rest, chest, shrug, one, open, hold, hush ("one" untested). Hands sit low in mid shots with a table.
- Mouth: visemes from spelling (a, e, i, o, u, w, m/b/p, f/v).

## Shot sizes (`cam`: head centre x, y and pixels per unit)
| Size | s | y | x for L, C, R |
|---|---|---|---|
| close | 235 | 1010 | 390, 540, 690 |
| mid | 170 | 900 | 350, 540, 730 |
| wide | 130 | 930 | 310, 540, 770 |

Mid and wide shots need the table (`{"kind":"table","y":1600}`). Camera push 2.5% over the shot (`push`).

## Sets (`assets/stage.js`, each with its own light)
lounge (home base), sunday, crisp, paper (flat cream, for the loud beat), garden, door, shelves (19 pots, 18 dead), night, rain, morning. sunday and crisp are not in the example film's final stills.
Vignette, 9% film grain, soft contact shadow behind the speaker.

## Word treatments (`fx` list; `assets/text.js`)
| k | Look | Use for |
|---|---|---|
| slab | Anton, huge | the hit word |
| gold | Anton, gold gradient | a number or a gain |
| serif | Playfair italic | the feeling |
| sans | Poppins bold | connecting words |
| soft | Instrument italic, thin | silence |
| quote | Playfair italic with orange quote marks | someone else's voice |
| arc | letters around the head (`r`) | something happening around them |
| echo, crunch | repeated outline; cracked letters | untested in the final stills |
| note, tag, card | paper note, plant label, phone alert | a thing that carries words (tag and card untested in the final stills) |

Fields: `z` back or front; `x`, `y` centre; `size` px; `w` max width; `rot`, `color`, `outline`, `under`; `open`, `close` for quote marks; `t` to force a time; `from` (`"w:she#2"`) when an earlier word is spelled the same. `|` breaks a line. Words match spoken words by spelling.
Panels: `lines`, `times` (one mark per line), `t` (give a note the mark of its first word, or it hangs empty until then).

Props: whole plant inside the frame. A fern of `size` s reaches at most 0.95 s to each side of `x`.
Text: 64 px at least. Safe area y 220-1540, x 36-1044, x ≤ 960 below y 1000.

## Fonts (all OFL, licence beside each in `assets/`)
Anton, Playfair Display Italic (from github.com/google/fonts), Poppins Bold, Caveat, Instrument Serif (copied from other packages).

## `production.json`
```json
{"title": "...", "tune": {"seed": 88, "bpm": 88, "key": 41, "style": "lofi"},
 "cast": {"june": {"voice": "af_heart", "persona": "Female voice, about 30, medium-low pitch, soft American accent, dry and self-mocking"}},
 "shots": [{"id": "01", "set": "lounge", "size": "close", "side": "C", "cam": {"x": 540, "y": 1010, "s": 235},
   "lines": [{"who": "june", "text": "I killed my neighbor's fern.", "how": "Flat, guilty, low and slow; the stress falls on killed, the pitch drops at the end"}],
   "face": "guilty", "pose": "rest", "props": [{"kind": "fern", "x": 250, "y": 1600, "size": 250, "dry": true, "seed": 4}],
   "fx": [{"k": "slab", "z": "back", "text": "I KILLED", "x": 540, "y": 520, "size": 340, "w": 920}],
   "still": "w:fern+0.22", "lead": 0.2, "hold": 0.6}]}
```
The builder owns the key `text` on a shot: the word list is called `fx`.
