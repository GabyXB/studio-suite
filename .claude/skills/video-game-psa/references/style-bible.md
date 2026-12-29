# Style bible: game-psa

## Look
- 3D rendered at **360x640**, shown 3x with hard pixels; vertex snap to a 150x266 half-grid; 4x4 ordered dither to 31 levels per channel; every second line 5 % darker; vignette 0.55; flat-shaded Lambert, linear fog, blob shadows. HUD and captions are drawn after, at full 1080x1920.
- Textures: canvas-painted 64-512 px, nearest magnification.

| Light (`light`) | fog hex | near-far m | use |
|---|---|---|---|
| day | #a9c0dc | 12-46 | normal street |
| dusk | #c98d86 | 9-38 | not used in the example |
| alarm | #8a3f52 | 6-30 | boss, last chance |
| grey | #8b8e98 | 7-32 | failure; not used in the example |
| shop | #2a2030 | 20-60 | default inside `shop` |

HUD: ink #141a33 (panel 90 % opaque), cream #fff3d1, amber #ffc43d, red #ff5247, mint #6ff0b4, blue #7fc4ff. Panels have two cut corners and a 6 px edge. Fonts: Chakra Petch Bold (HUD, 44 px minimum), Lilita One (captions 84 px, titles 100-122 px). Captions centre x 510, y 1420, width 860; spoken word amber (speaker's `caption` colour if set), `*key*` words blue, stroke 18 px #0b0e1c.

## World (metres)
Player walks toward -z. Pavement x -1.4..1.4; shop wall x<-1.4; road x>1.4. `yaw` 0 faces +z, 180 walks away from the start camera. Bakery front z -18..-27, window bun at [-1.17, .96, -21.4]. Lamps every 9 m from z 9.5, x 1.62. Shop interior: counter z -0.7, customer side +z, bun [-.45, 1, -.6].

## production.json
`{title, cast, shots}`. Cast: `narrator: {voice, speed}`; a character `{voice, speed?, caption?, look}`. `look`: `build` "tall" (about 1.75 m) or "round" (about 1.45 m), `coat legs shoe skin hair hat ("beanie"|"brim") hatColor backpack glasses bun trolley (colour) bunHand`.

Shot: `id, set ("street"|"shop"|"map"), lines, actors, cam, props, hud, map, light, sat, lead, hold, dur, still, shake, flash, sfx, music (false = silent), nobun, gone`.
- `lines`: `{who, text, say?, speed?, wait?}`; `|` splits captions, `*word*` marks key words; `text: ""` with `say` = voice without caption.
- `cam`: `pos look pos2 look2 fov ease over punch[{t,k}]` (k<1 zooms in).
- `actors.<name>`: cues `{t, over, ease, at[x,y,z], yaw, hy, look, mood, pose, phase, scale, bun, roll, sq}`. Unlisted actors are hidden; an unknown field stops the run.
- Poses: idle walk shuffle run sneak brake peek gaze slump cheer point sorry jump eat wave. Moods: flat happy dreamy shock angry sad smug.
- `props`: `{kind: "van"|"bench", at, yaw}`. `gone`: time the shop bun disappears. `nobun`: window bun hidden.
- `hud`: `off, objective, fail, clock [from,to], clockLabel, patience [{t,v,over}] (the meter), meterLabel, from, tags[{who,text,t,color}], toast{t,text,for,color}, speed{t,label,note,values[{t,v,over}], unit, decimals}, rule{t,n,text,code}, cross{t,at,r}, prompt{t,text,press}, title{t,kicker,name,press}, stamp{t,text,color,y}, card{t,title,rows,verdict,win}`.
- `map`: `{them, you: [{t,x,over}], sides: [left, right]}`, x -1.2..1.2; the other dot follows 0.28 s late.
- Times take voice marks: `line1.end`, `w:kerb`, `w:go#2`, `end`, each with `+0.3` or `-0.1`.

The default labels (SHUTS IN, PATIENCE, PEDESTRIAN CODE, M/S, SHOPS) belong to the street film: in any other story set your own in every shot.

Untested in a render: `bench`, `dusk`, `grey`, `sat`, `flash`, `point`, `card.win`.
