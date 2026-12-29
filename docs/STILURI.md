# How a style is registered in the panel

Two ways. Both end as a picture card on "Film nou", "Montaj nou" or "Reclamă nouă".

## Built in (in the repository)

1. An entry in `src/studio/web/styles.json`, list `styles`:
   `{"id", "direction": "shorts"|"montaj"|"reclame", "name", "look", ...}`
   - shorts: `type` (film type), `length`, `url`;
   - montaj / reclame: `refs` (ids from `references`), optional `works`, `needs`, `note`;
   - `"poster": false` when the reference video looks nothing like the result;
   - `"hidden": true` keeps it out of the page.
2. Its `id` (montaj, reclame) in one group of `groups` in the same file; for shorts put the `id`
   of the style in a group (a film type that has a design in `ui/data.js` goes there by type name).
   A test fails when a style is in no group.

## Added by the user (not in git)

Folder `videos/_style-<8 hex>/`, id `x-<8 hex>`. Code: `src/studio/web/custom.py`.

| File | Written by | Holds |
| --- | --- | --- |
| `source.json` | panel | direction, name, description, link, chat. Without it the folder is ignored |
| `ref.mp4`, `sheet-N.jpg`, `poster.jpg`, `measures.md` | panel (ffmpeg) | only for a video |
| `analysis.md` | Claude | how it is made, what cannot be reproduced |
| `style.json` | Claude | `name`, `look`, `fit` (good, partial, poor), `not_matched`, `type` (shorts) |

The style can be chosen once `analysis.md` and a valid `style.json` exist. It is guidance on the
closest package, not new animation code. To remove one, delete its folder.
