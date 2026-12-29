# Style bible and production format

Flat 2D, no outlines, no gradients, no texture. One headline plus at most one object per shot; the rest is empty colour.

## Colour
`ink #1a1624` · `paper #f2ecdd` · `hot #f4481f` · `cool #2436d9`. Override in `palette` (same four names). Backgrounds invert from shot to shot; never the same one twice in a row. Readable pairs: ink/paper, paper/hot, paper/cool, ink/hot, hot/paper. Not cool on ink. `hot` is the hero's colour.

## Type
`display` = Archivo Black (headlines, 90-450 px). `serif` = Instrument Serif Italic (the narrator's aside, 110-185 px). Text is centred on `x`,`y`; longer lines shrink to `maxw` (860). `*word*` takes `accent` (hot). `\n` breaks lines. Hero words 260-450 px; setup lines 84-125 px.

## Layout (1080x1920)
Headline y 440-760, object y 1000-1350, x 540 (510-520 if wide). Text stays within y 250-1520.

## production.json
```json
{"title": "Name", "voice": true, "cast": {"me": {"voice": "af_heart", "speed": 1.0}},
 "palette": {"ink": "#1a1624", "paper": "#f2ecdd", "hot": "#f4481f", "cool": "#2436d9"},
 "shots": [{"id": "01", "bg": "paper", "lead": 0.05, "hold": 0.4, "push": 0.04,
   "lines": [{"who": "me", "text": "What the voice says."}],
   "els": [{"kind": "text", "text": "OK", "x": 465, "y": 1010, "size": 450, "color": "ink", "id": "ok"},
           {"kind": "shape", "id": "dot", "shape": "circle", "x": 868, "y": 1100, "size": 62, "color": "hot"}]}]}
```
Shot: `id`, `bg`, `els` (drawn in order), `lines` (`text`, `say` spoken instead, `speed`, `wait`, `pace`), `lead`, `hold`, `dur` (minimum), `push` (slow zoom, 0.04), `in` (transition), `out` (last shot only), `sfx` [{`name`,`t`,`gain`}], `auto_sfx` false, `music` false or 0-1, `still`. Film: `min_transitions` (8).

Times (`t`) are seconds from the shot start, or marks: `line2`, `line1.end`, `w:comma`, `w:comma-0.1`, `end`.

Elements:
- `text`: `text`, `size` (px), `font`, `color`, `accent`, `maxw`, `leading`, `enter`, `exit`, `to`, `loop`.
- `shape`: `shape`, `size` (half width, px), `sx`, `sy`, `rot` (degrees), `color`, `trail` [colour names], `stretch` false, `src`. A `path:` shape that turns into another pairs their outlines by size, biggest first: a part that changes its size rank (a battery's fill growing) twists on the way. Draw such a part as its own `shape`.
- `count`: `a`, `b`, `t`, `dur`, `prefix`, `suffix` + text fields.
- `line`: `pts` [[x,y],...], `width`, `ticks` (px spacing), `enter` {`t`,`dur`}. A drawn line ends in a round dot; that is the style.
- `burst`: `x`, `y`, `t`, `r`, `n`, `color`.

`enter` {`type`,`t`,`stagger`}: `rise slam pop drop slide type flip draw`. `exit` {`type`,`t`}: `pop fall sink fly`. `to`: [{`t`,`dur`,`ease`, any of `x y size sx sy rot color shape`}]. `loop` {`type`: `pulse spin wobble hop float`, `period`, `amp`, `phase`}.

Shapes: `circle ring square bar triangle drop burst star comma heart clock bed pan stairs drum bubble house arrow check cup bottle phone bag bolt`, `glyph:X` (outline of a letter), `path:<SVG path in -100..100, closed subpaths, holes by even-odd>` for a product.

Transitions (`in`, placed on the shot that begins):
| type | what happens | fields |
|---|---|---|
| `morph` | same `id` or `src` travels and reshapes; new background grows from it | `dur`, `exit` |
| `take` | one letter (`"src": "q.15"` on the new shape; letters counted without spaces) becomes an object, the rest falls | `dur` |
| `flood` | an element grows into the next background | `src` |
| `through` | camera dives into a letter or shape; next scene is inside | `src` ("ok.0"), `hole`, `zoom` |
| `squash` | screen pressed to a line, line opens into next background | `y`, `thick` |
| `shrink` | screen folds into an element of the new shot | `to` |
| `roll` | a ball rolls across and paints the next scene | `color`, `r`, `y` |
| `flip` | screen turns over like a card | |
| `shatter` | picture breaks into dots that build the next one | `x`, `y` |

## Advert (untested)
Hero = the product as a `path:` shape. Question "STILL COLD COFFEE?" (size 200) over `cup`; `through` the cup's handle; `morph` cup to the product `path:`; `count` 6 + suffix " HOURS" (only a measured, sourced figure); `shrink` into the product; last shot name + one call to action; `out` `shatter` back to the question.
