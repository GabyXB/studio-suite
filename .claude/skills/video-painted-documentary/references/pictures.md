# Pictures: find, download, cut

## Where
Wikimedia Commons, through `find.py` and `get.py`. `get.py` refuses anything but `Public domain` and `CC0` and writes title, page, author, date to `pictures/licences.json`. The site slows down repeated requests: `get.py` waits as long as it is told, so start all downloads early, one process at a time, in the background. A batch of nine took about 12 minutes.

## What to look for
| Need | Search |
|---|---|
| People with a clear outline | hand-coloured satirical prints 1770-1830: `Gillray`, `Rowlandson`, `Cruikshank`, `BM 18` |
| Places | `Canaletto London`, `Hogarth`, `view of ... engraving`, Rijksmuseum scans (up to 12000 px, often CC0) |
| Crowds | `Comic scraps`, `mob caricature`, `election Hogarth` |
| The hero's real face | `portrait of ... oil` |
At least 1500 px on the short side; people at least 1000 px tall. Look at every picture before you use it: old prints also mock people for race, religion or body. Those stay out, also as a detail in the background.

## Cut
1. `grid.py videos/<slug> meeting 1150 120 2200 2560` writes `grid.jpg` with coordinates of the full picture. Open it.
2. Write about 50 points round the person in `cuts.json`:
```json
{"hanway": {"src": "meeting", "line": [[1200,350],[1195,310]], "holes": [[[1475,850],[1530,900],[1570,940]]], "band": 12}}
```
The line may miss the edge by up to `band` pixels (12 = good); inside the band the picture decides. `holes` are gaps between arm and body.
3. `cut.py` writes `art/<name>.png` and `cuts.jpg` on magenta. Look: ragged umbrella edges are fine (paper), missing hands are not.
Automatic people-cutters were not used: they are trained on photographs.

## Legs that walk
In `production.json`, `art.<name>.parts`: boxes in the cut-out's own pixels, `pivot` at the knee, `swing` in radians, same sign for both legs of a stride with opposite signs. Legs first, body last, 25-30 px overlap above the knee.
