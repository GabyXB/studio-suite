# edit.json: scenes and items

Times are seconds of the SOURCE clip; the engine moves them to the edit. After the last word: `"end"`, `"end+0.4"`. Canvas 1080x1920. Read-safe box: x 54-1026, y 200-1650; keep real information above 1600 (the apps cover the rest).

```json
{"source": "...", "credit": "...", "language": "en", "segments": [[7.36, 10.66]], "end": 2.4, "unshown": ["the"],
 "look": {"paper": "#efe5d2", "ink": "#1d1a17", "accent": "#c8202f", "cream": "#fffdf6"},
 "tune": {"seed": 52, "bpm": 84, "key": 40, "lead": "pluck"}, "scenes": [ ... ]}
```
`unshown`: said words left off the screen on purpose. `music` (.042), `voice_filter`, `jacket` (.82, how dark the clothes get) are optional.

## A scene
| field | values |
|---|---|
| `from` | second it starts; the first one equals the first segment's start |
| `world` | `paper`, `ink` (dark), `red` (accent colour, the person is a flat shape), `footage` (printed dots, no person) |
| `enter` | `cut` (punch), `whip` (sideways), `rise` (the colour floods in; for `red`), `fall` (it drains; the scene after `red`) |
| `man` | `[scale, head x]`; 1.3-1.5 normal, 1.08 with a picture beside, 1.75 close. Leave out = no person |
| `water` | `[[second, height y], ...]` a partial flood; words on it use `"layer": "water"` |
| `footage` | `{"from": s, "crop": x, "speed": 1, "tone": "ink"/"red", "source": other clip}`; crop = left edge of a 9:16 window in source pixels |
| `water_sfx` | `false` = no whoosh when the water rises over speech |
| `mood` | `tense`, `sad`, `light`, `joy` (music) |
| `cam` | only to replace the automatic camera: `[[seconds from scene start, x, y, zoom], ...]` |

The camera is automatic: a punch when a `big`, `count` or `band` lands, a slow drift between. `"punch": false` switches one off.

## Items
`say` = words he says, in order; each arrives on its spoken time. `covers` = said words that this item shows in another form. `at` / `until` = seconds, when there is no `say`.

| kind | what | fields |
|---|---|---|
| `line` | words arrive one by one and stay | `y size font(s/i) x layer fill strip` |
| `big` | huge word behind the head | `y h x w`; `may_hide` when it is meant to be half covered |
| `count` | number that runs up | `value secs prefix suffix sep` |
| `band` | tilted strip thrown across | `y h rot small italic` |
| `tag` | name and role | `name role y` |
| `tally` | hand-drawn strokes, up to 30 | `count y` |
| `houses` | grid that stands for a number | `cols rows y secs` |
| `crowd` | flat people, the last one in colour | `count scale step` |
| `ghosts` | copies step out from behind | - |
| `stairs` | steps that grow | `count h` |
| `bubble` | dashed speech bubble | `y` |
| `cloud` | small words around the head | `list: [[text, x, y, size, opacity]]` |
| `text` | words that are not said: address, credit | `text y size` |
| `svg` | any drawing; `$accent $ink $cream $paper` | `svg how(slam/rise)` |

Layers: `behind` (default), `front` (on the jacket, y 1280-1600), `water`. Sounds follow the kind; `"sfx": null` removes one, `"sfx": "ding"` replaces it.

## From meaning to picture
| he says | show |
|---|---|
| a length of time | tally strokes, ghosts |
| a big number | count + houses |
| danger, too much | water rising over the thing at risk |
| silence, not knowing | `red`, only his shape, empty bubble |
| "but", a turn | one huge word, `ink`, close |
| growth | stairs, man small and to one side |
| join, hire, community | crowd, one in colour |
| call to act | `band`, then the address on `red` |

A look-alike rule: no two neighbouring scenes with the same world, the same man scale and the same text position.
