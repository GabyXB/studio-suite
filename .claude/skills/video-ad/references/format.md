# production.json for adverts

Film: `title`, `product` (word that must be spoken early), `profile` (`ad15`, `ad20`, `ad30`), `cast`, `palette` (`night panel hot ink soft ok`), `shots`.

**Shot:** `id`, `hook` (only in that opening; leave out for the body), `lines`, `lead`, `hold`, `dur` (minimum), `els`, `cam`, `moves`, `sfx` [{name,t,gain}], `bed`, `music` (level, about 1-1.7), `drop` {t} (the beat lands here; once per film).

**Times** are seconds from the shot start or marks: `w:moment`, `w:moment-0.3`, `line1.end`, `end`. Marks work in `t`, `from`, `press`, `hit`.

**World:** elements stand in one big plane; `cam` [{t,dur,ease,x,y,zoom,rot}] moves over it and keeps its place between shots. `"pin": true` puts an element on the screen (0-1080, 0-1920) instead. `z` orders. An element lives until its shot ends, or to the end of shot `stay` (`"end"` = the film).
**Movement:** `to` on the element, or `moves` [{id,t,dur,ease, any number}] from a later shot. Eases: `linear out in inout soft back`.

| kind | fields |
|---|---|
| `text` | `text` (`\n`, `*accent*`), `size`, `maxw`, `font` head/body/mono, `color`, `enter` {type rise/slam/cut, t: one time or a list with one per word}, `exit` {t,dur}, `note` |
| `clip` | window `w`,`h`,`r` on a picture; `src` (file in `assets/`) or `concert` {seed,hue,energy}; `w` animates as a crop; `frame` 0-1 phone edge, `glow`, `line`, `dim`, `bar`, `grade` hype/meme/cinematic, `caption`, `behind` (texts between stage and crowd), `iris` |
| `wall` | endless grid of dull pictures, cell 0,0 left empty for the hero; `images` or drawn; `light`, `near`+`nx`,`ny` spotlight |
| `reticle` | `size`, `lock` 0-1 |
| `wave` | `w`,`h`,`p` 0-1, `peak` |
| `count` / `timecode` | `a`,`b`,`over`,`from` |
| `button` | `text`,`w`,`h`,`press` |
| `pill`, `image` (`src`,`w`), `flood` (`color`,`over`) | |

**Beds:** `crowd` (sung melody and beat), `far` (muffled), `search` (ticking), `drop`, `end`, `off`. **Extra sounds:** `roar boom suck beep lock cut press count`, plus those in `video-common/scripts/sound.py`.

`concert` and the graded clips fit live events. For another product use `src`, `image`, `text`, `count`, `button`; a new kind of drawn scene is a new function in `assets/ad.html`, shared by all adverts.

**Not tested:** `src` and `image` with a client's file, `wall.images`, `ad15`, `ad30`, any product other than Snipers.
