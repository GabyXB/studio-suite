# Shot library: pet confession

14 shots: 3 openings, 9 for the middle, 2 endings. The source line says where the mechanic was seen; `proposed` means it is ours. Frames at 30 fps. Coordinates and fields: `style-bible.md`.

Shared by all, so not repeated: lens 42 degrees vertical; hard cut in and out; captions white `#ffffff`, key word `#ffd43b`, outline `#1a1016`, centre y 1400, pop 86-100 % in 3 frames; pose change 0.13 s; room background with window, red curtain and teal cupboards; music on unless stated.

---
### SHOT-01 · The straight-faced lie (opening) · 1.6 s / 48 f
- **Role:** the fraud is on screen in the first frame; the viewer sees the "bad" leg and the smirk.
- **Frame:** close, camera 14 degrees to the side, eye level. Head 75 % of width, eyes at 35 % of height, raised paw bottom centre.
- **Camera:** creep 10 % over the shot, smooth.
- **Action:** 0-10 paw already up, still · 10-30 eyes drop to the paw on the key word · 30-48 eyes back to the lens, half smile.
- **Expression:** deadpan, then smug.
- **Depth:** paw in front, head in the middle, houses in the window behind.
- **Light, palette:** morning; `#d9883d`, `#f8ecd4`, `#2456c8` on the pale green wall.
- **Text:** the lie, 6-8 words in three captions.
- **VFX:** none. **Sound:** `pop` at f0, voice at f2.
- **Out:** on the last word.
- **Build:** `"cam": {"on": "biscuit", "view": "close", "side": 14, "push": 0.1}`; cues `pawUp`/deadpan, `w:nothing` smug look [0.3, -0.5], `w:leg-0.1` look [0, 0].
- **Avoid:** explaining the plan; a title card; starting before the paw is visible.
- **Source:** v29 @ 0:00-0:03 (pet states an absurd claim at once), v28 @ 0:02.3 (confession in close-up). Picture ours.

### SHOT-02 · Human in alarm (opening) · 0.9 s / 27 f
- **Role:** start on the loudest reaction, explain after.
- **Frame:** human close, head 85 % of width, eyes at 30 %.
- **Camera:** creep 14 %, shake 0.12 at f0.
- **Action:** 0-9 hop up 0.3, hands fly to the cheeks · 9-27 tremble that dies out.
- **Expression:** panic. **Depth:** hands, face, window.
- **Light, palette:** morning; one saturated top `#8a5fd0`.
- **Text:** 2-3 shouted words, whole line yellow, 104 px.
- **VFX:** shake only. **Sound:** `gasp` f0, 0.5; music off.
- **Out:** on the last syllable, into a calm pet.
- **Build:** `"view": "close", "side": -10, "push": 0.14, "shake": [{"t": 0, "k": 0.12}]`, pose `gasp`, face `panic`, line `"shout": true`.
- **Avoid:** longer than 1 s; the pet reacting in the same shot.
- **Source:** v28 @ 0:00-0:00.9.

### SHOT-03 · Evidence first (opening) · 1.5 s / 45 f · proposed
- **Role:** a sign, bowl or scale shows a fact the narration then denies.
- **Frame:** the object fills 60 % of width at 40 % height, pet's eyes enter from below.
- **Camera:** hold, then punch 0.86 at f24.
- **Action:** 0-20 object alone · 20-26 pet rises into frame · 26-45 looks at the object, then the lens.
- **Expression:** neutral, then deadpan. **Depth:** object in front, pet behind it.
- **Light, palette:** morning; sign `#fff8e6` with `#2a1c20` letters.
- **Text:** the sign carries at most 3 words; the caption contradicts it.
- **VFX:** none. **Sound:** `tick` f0, `pop` f20.
- **Out:** on the contradiction.
- **Build:** prop `sign` with `text`; pet cue with `at` y -2 then `to` y 0, `over` 0.2; explicit `pos`/`look`.
- **Avoid:** text on the sign longer than 3 words; sign inside the caption band.
- **Source:** proposed, from the board "FED TODAY?" idea in v21 @ 0:42-0:47 and the bowl in v21 @ 0:02.

---
### SHOT-04 · The performance · 1.5 s / 45 f
- **Role:** the trick seen from outside, with the victim in frame.
- **Frame:** wide two-shot. Pet 35 % of width low left, human 25 % on the right, both heads visible.
- **Camera:** hold: `pos` [0.4, 3.8, 13.5], `look` [0.1, 2.75, 0].
- **Action:** pet limps in from x -2.6 to -0.7, linear · human on the phone until f22, then lowers it and stares down.
- **Expression:** pet sad; human neutral, then freeze.
- **Depth:** pet at z 1.2, human z -1, window behind.
- **Light, palette:** as the scene. **Text:** none.
- **VFX:** none. **Sound:** `step` f3, `squeak` f13, `step` f21, `squeak` f30, `step` f39.
- **Out:** on a step.
- **Build:** pose `limp`, `leg` 1, `yaw` 62, `over` 1.5, `ease` linear; prop phone `hold` greg.right until 0.75.
- **Avoid:** cropping the human's head; the pet looking at the lens here.
- **Source:** v28 @ 0:07.9 and 0:15.3 (pet and human in one frame, acting on different information); staging ours.

### SHOT-05 · Reward drop · 1.5 s / 45 f
- **Role:** shows why the lie pays.
- **Frame:** medium, pet left of centre, 50 % of width; the food lands right of it above the caption (`dy` -0.45).
- **Camera:** hold, 14 degrees.
- **Action:** 0-10 food falls from y 5 · f10 lands, one bounce · 10-20 face jumps from sad to happy · on the key word it turns to the lens.
- **Expression:** sad, happy, smug. **Depth:** food in front at z 1.5.
- **Light, palette:** morning; chicken `#c8702c`.
- **Text:** 2-4 words, the reward is not yellow if "that" already is.
- **VFX:** `puff` size 0.32 at landing. **Sound:** `thud` f10 0.6, `ding` on the reward word 0.28.
- **Out:** after 0.12 s.
- **Build:** `"fall": {"t": 0.02, "from": [1.5, 5, 1.2], "over": 0.3}`.
- **Avoid:** a puff bigger than the food; food behind the caption.
- **Source:** proposed; the masked happy look follows v21 @ 0:20.6-0:22.9 (crumbs on the snout while it says "no").

### SHOT-06 · How it began · 1.8 s / 54 f
- **Role:** one honest second: the original small accident.
- **Frame:** frontal, pet 45 % of width, room for the jump above.
- **Camera:** dolly from z 10.2 to 9.2.
- **Action:** walks · on the noun: jump, h 1.0, 0.4 s, ears up · on the last word lands flat.
- **Expression:** neutral, shout, deadpan. **Depth:** object in front, pet, kitchen.
- **Light, palette:** morning; red brick `#e4473c`.
- **Text:** two captions, the last word yellow and dry.
- **VFX:** none. **Sound:** `crunch` 0.05 s before the noun, `boing` on it.
- **Out:** 0.1 s after the dry word.
- **Build:** cue `{"t": "w:toy-0.05", "pose": "jump", "h": 1.0, "time": 0.4, "face": "shout"}`.
- **Avoid:** real pain, blood, whimpering.
- **Source:** v29 @ 0:19.5-0:21.7 (paw hurt played as outrage).

### SHOT-07 · The human serves · 2.0 s / 60 f
- **Role:** the victim's kindness makes the fraud worse, so funnier.
- **Frame:** two-shot; human bends from the right, pet sits front left facing the lens.
- **Camera:** small dolly, 12.6 to 11.8.
- **Action:** human bent and sad throughout · pet looks up at them · second line: turns to the lens · rewards pop in, 0.12 s apart.
- **Expression:** human sad; pet neutral, then smug.
- **Depth:** rewards z 1.4-1.7, pet 0.7, human -1.3.
- **Light, palette:** as the scene. **Text:** two short lines, the amount yellow.
- **VFX:** prop pops. **Sound:** three `pop`.
- **Out:** 0.08 s after the line.
- **Build:** see shot 07 in `examples/wrong-leg/production.json`.
- **Avoid:** the human noticing anything.
- **Source:** v21 @ 0:14.2-0:15.7 and 0:22.9-0:24.9 (both parents feed it).

### SHOT-08 · Same trick, other time (use it 2-3 times in a row) · 1.2 s / 36 f
- **Role:** montage; the third one breaks the pattern.
- **Frame:** profile, pet 60 % of width, travels towards a reward at the frame edge.
- **Camera:** hold, 0.9 to one side; mirrored in the next one.
- **Action:** the identical walk, linear, left to right; then right to left; the third at night with the human watching.
- **Expression:** sad, unchanged. **Depth:** reward in front at the edge, pet, room.
- **Light, palette:** morning, noon, night.
- **Text:** same sentence shape, only the time word is yellow.
- **VFX:** the pet gets fatter each time: `fat` 1.0, 1.18, 1.3. **Sound:** `swish` f0 at 0.35.
- **Out:** no hold; cut on the word.
- **Build:** `pos` [-0.9, 2.8, 10], then [1.2, 2.8, 10]; `yaw` 48, then -48.
- **Avoid:** a fourth repetition; changing the framing size between them.
- **Source:** v21 @ 0:26.7-0:29.6 (four jump cuts, same angle, two alternating feeders).

### SHOT-09 · The body tells the truth · 1.5 s / 45 f
- **Role:** visible price of the fraud, midpoint laugh.
- **Frame:** medium, frontal, symmetric.
- **Camera:** hold, shake 0.2 at f5.
- **Action:** sits, does not move; one blink. **Expression:** deadpan, head down 6 degrees.
- **Depth:** scale in front, pet on it.
- **Light, palette:** morning; scale `#f4f1e8`.
- **Text:** a number, yellow.
- **VFX:** `fat` 1.62. **Sound:** `slam` f4 0.55, `womp` after the line 0.28.
- **Out:** 0.3 s hold.
- **Build:** pose `sit`, `at` y 0.2, prop `scale`.
- **Avoid:** the human in frame; a joke about real people's weight.
- **Source:** v21 @ 0:29.6-0:33.0 (huge after two weeks, stuck in the door).

### SHOT-10 · The question · 1.6 s / 48 f
- **Role:** the human finds the one mistake.
- **Frame:** human close, then `tight` with an 8 degree head tilt if there is a second question.
- **Camera:** creep 20 %.
- **Action:** hands on hips, eyes narrow, almost still. **Expression:** squint; angry on the last word.
- **Depth:** face, wall. **Light, palette:** as the scene.
- **Text:** human colour `#8fe3ff`, the detail that is wrong in yellow.
- **VFX:** none. **Sound:** `scratch` f0; music off from here on.
- **Out:** 0.15 s after the question.
- **Build:** `"view": "close", "side": -6, "push": 0.2`, pose `hips`, face `squint`.
- **Avoid:** an explanation; more than 6 words.
- **Source:** v28 @ 0:03.0-0:03.7 (human stares and blinks), staging ours.

### SHOT-11 · The freeze · 1.1 s / 33 f
- **Role:** the biggest silence of the film. The viewer finishes the joke alone.
- **Frame:** tight, frontal, symmetric, head 100 % of width.
- **Camera:** creep 12 %.
- **Action:** 0-12 nothing · f12 eyes dart left in 2 frames · f22 dart right · nothing.
- **Expression:** freeze: small pupils, brows up. `noBlink`.
- **Depth:** head only. **Light, palette:** as the scene. **Text:** none.
- **VFX:** `sweat` from f8. **Sound:** `tick` on each dart; no music.
- **Out:** straight into the worst possible repair of the lie (SHOT-12).
- **Build:** face cues with `look` [-0.9, 0.3], then [0.9, 0.3], `blend` 0.05.
- **Avoid:** a line, a sound under the silence, a blink.
- **Source:** v29 @ 0:24.7-0:25.9 (blank frontal stare with two dry words, near silence 24.0-25.5), v21 @ 0:20.6-0:22.9 (side glance before the lie).

### SHOT-12 · Total commitment · 1.4 s / 42 f · proposed
- **Role:** caught, so it lies harder.
- **Frame:** whole pet, 70 % of width, floor visible.
- **Camera:** hold, shake 0.3 at f10.
- **Action:** 0-10 falls on its back, legs up · 10-19 still · voice, dry.
- **Expression:** dead. **Depth:** dust, pet, kitchen.
- **Light, palette:** as the scene. **Text:** 2 words, after the fall.
- **VFX:** `puff` 0.75 at f10. **Sound:** `whoosh` f0, `slam` f10 0.75.
- **Out:** 0.3 s hold.
- **Build:** pose `flop`, `yaw` -64, line `"wait": 0.5`.
- **Avoid:** the voice during the fall.
- **Source:** proposed.

---
### SHOT-13 · Beaten at its own game (ending) · 2.0 s / 60 f
- **Role:** last turn: the human uses the same trick; the pet approves, or gets the last word.
- **Frame:** the same two-shot as SHOT-04, so the viewer compares them.
- **Camera:** dolly 13.4 to 12.2.
- **Action:** 0-15 human keeps faking, pet looks · 4-19 the reward slides across the floor to the human · on the last word both relax, pet raises a paw.
- **Expression:** pet deadpan, then smug; human sad, then happy.
- **Depth:** reward z 2, pet 1, human -1.
- **Light, palette:** rain; the room goes grey-blue, the scarf stays blue.
- **Text:** one word.
- **VFX:** none. **Sound:** `swish` on the slide, 0.5 s silence, word, `shimmer` 0.25.
- **Out:** 0.7 s hold, then end; no logo, no "follow".
- **Build:** shot 25 in `examples/wrong-leg/production.json`.
- **Avoid:** a moral; explaining the parallel.
- **Source:** proposed; the two-step payoff is v28 @ 0:19.3-0:24.8.

### SHOT-14 · Caught, and does not care (ending) · 2.5 s / 75 f
- **Role:** the pet admits everything in one line and goes on eating.
- **Frame:** medium, frontal, pet 55 % of width.
- **Camera:** slow creep 10 %.
- **Action:** 0-20 looks at the lens · line one · pause 8 frames · line two · chews to the end.
- **Expression:** deadpan, then smug. **Depth:** food in the mouth, pet, human's back walking away.
- **Light, palette:** as the opening, so the loop is clean.
- **Text:** two captions of 3-4 words, last word yellow.
- **VFX:** none. **Sound:** music returns on the last word, `chew` to the end.
- **Out:** cut in mid-chew; the first shot can follow it.
- **Build:** prop with `"hold": "<pet>.mouth"`, poses `stand` then `chew`.
- **Avoid:** an apology; more than two captions.
- **Source:** v28 @ 0:22.2-0:24.8.
