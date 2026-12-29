# Shot library: scene-build

13 shots: 3 openings, 8 middle, 2 endings. Shared: fov 38, 30 fps, voice starts 0.1-0.35 s into the shot, music on. Numbers in brackets are shots of `examples/whale-light`. `proposed` = our own, not seen in the references.

### SHOT-01 · Split hook (opening) · 2.7 s [00]
- **Role:** shows the promise before a word is read.
- **Frame:** wide view; line at x 540; flat left, night right. **Camera:** still.
- **Action:** line swings 540 → 800 → 300 → 540 over 0.35-2.7 s. **Expression:** none yet (creature asleep).
- **Depth:** far rocks, sea, island, dock, creature "rocks" in front. **Light, palette:** both palettes at once.
- **Text:** title card "Looks like a / bath toy", chips. **VFX:** wipe line, rain on the right.
- **Sound:** `boom` 0.35, two `wipe` 0.25. **Out:** into SHOT-02 on the same camera.
- **Avoid:** the reveal marks on the night side. **Source:** v27 @ 0:00-0:02.4.

### SHOT-02 · Strip it (opening) · 2.0 s [01]
- **Role:** takes everything away so it can be earned. **Frame, Camera:** same as SHOT-01.
- **Action:** line leaves to the right in 0.6 s. **Expression:** none. **Depth:** same.
- **Light, palette:** day, flat. **Text:** "Ten words / will fix it". **VFX:** wipe. **Sound:** `wipe` 0.4.
- **Out:** fly into the first close view. **Avoid:** more than 2.2 s of flat picture. **Source:** v27 @ 0:05.3-0:06.3.

### SHOT-03 · Dark start (opening, `proposed`, untested) · 2.0 s
- **Role:** only windows and eyes of light on black, then day snaps in.
- **Frame:** wide. **Camera:** still. **Action:** `from_step` 10, `wipe` 0.8 to `step` 0. **Expression:** none.
- **Depth:** silhouettes. **Light, palette:** night then day. **Text:** "You will miss this". **VFX:** wipe. **Sound:** bell, then silence.
- **Out:** into SHOT-04. **Avoid:** a fully black frame 0. **Source:** v08 @ 0:00-0:01.

### SHOT-04 · Surface step · 2.4-3.1 s [02, 03]
- **Role:** texture and relief, seen near. **Frame:** wall or ground fills the middle; distance 13-16.
- **Camera:** push of about 1 unit. **Action:** card slides from the right 0.02-0.24 s · wipe at 0.7 for 0.42 s · note from 1.0 · ring closes by 1.65.
- **Expression:** creature still. **Depth:** subject, scene behind, creature rock blurred by framing.
- **Light, palette:** day. **Text:** card, note, captions. **VFX:** wipe. **Sound:** `wipe` 0.35, `noteN` 0.55.
- **Out:** on the word. **Avoid:** ring behind the card. **Source:** v27 @ 0:06.3-0:11.1.

### SHOT-05 · Contact step (occlusion) · 2.4 s [04]
- **Role:** shows corners. **Frame:** small objects touching the ground. **Camera:** 3/4, distance 12.
- **Action:** as SHOT-04. **Expression:** still. **Depth:** fence, barrels, wall. **Light, palette:** day.
- **Text:** "dark where things touch". **VFX:** wipe. **Sound:** as SHOT-04. **Out:** on the word.
- **Avoid:** a view with nothing touching. **Source:** v27 @ 0:14.1-0:16.7.

### SHOT-06 · Shadow step · 2.4 s [05]
- **Role:** objects stop floating. **Frame:** wide from the side away from the sun. **Camera:** `pos [-8,11,24]`.
- **Action:** as SHOT-04. **Expression:** still. **Depth:** whole island. **Light, palette:** day, side key.
- **Text:** "now it stands". **VFX:** wipe. **Sound:** as SHOT-04. **Out:** to the wide view.
- **Avoid:** shadows hidden behind objects. **Source:** v27 @ 0:16.7-0:19.5.

### SHOT-07 · Night falls · 2.8 s [06]
- **Role:** the mid-film turn of mood. **Frame:** wide. **Camera:** slow push.
- **Action:** wipe 0.7; lightning at 1.5 and 1.95. **Expression:** still. **Depth:** sky gains clouds and moon.
- **Light, palette:** night. **Text:** card "ACES / Tone Mapping". **VFX:** flash. **Sound:** `thunder` 0.6, bell.
- **Out:** on "storm". **Avoid:** lightning during the wipe. **Source:** v27 @ 0:17.2.

### SHOT-08 · Water step (wet, reflection) · 2.6-3.0 s [07, 08]
- **Role:** the richest change for the least modelling. **Frame:** low, half sea. **Camera:** drift sideways.
- **Action:** as SHOT-04. **Expression:** still. **Depth:** reflection, island, sky. **Light, palette:** night.
- **Text:** card and note on the water. **VFX:** rain, wipe. **Sound:** rain bed, bell.
- **Out:** fly up. **Avoid:** camera above 25 degrees: the mirror disappears. **Source:** v27 @ 0:22.5-0:25.3.

### SHOT-09 · Lamp on · 2.6 s [10]
- **Role:** the payoff before the turn. **Frame:** lamp at y 800 or lower. **Camera:** push.
- **Action:** wipe 0.7, `lamp [0,1,0.85,1.5]`. **Expression:** still. **Depth:** beam crosses the frame.
- **Light, palette:** warm against cold. **Text:** "light that leaks". **VFX:** bloom, beam. **Sound:** `boom` 0.4, bell.
- **Out:** toward the creature. **Avoid:** lamp under the card. **Source:** v27 @ 0:33.1-0:36.5.

### SHOT-10 · Doubt (`proposed`) · 2.8 s [12]
- **Role:** the voice stops listing and hesitates. **Frame:** creature rock large. **Camera:** push in.
- **Action:** `wake [0,0.75,0.9,2.8]`, flash at 0.25. **Expression:** marks spread, eyes shut.
- **Depth:** house behind the rock. **Light, palette:** night plus cyan. **Text:** captions only. **VFX:** freckles.
- **Sound:** `thunder`, quiet `whale`, long gap after "Wait." **Out:** cut to the face.
- **Avoid:** a card. **Source:** proposed (answers the v27 weakness: nothing new after 0:17).

### SHOT-11 · It looks back (`proposed`) · 2.9 s [13]
- **Role:** the reveal. **Frame:** both eyes between y 1000 and 1300, full head. **Camera:** slow push.
- **Action:** `eye [0,1,0.55,1.0]`, then `gaze` to -1 at 1.5-2.0. **Expression:** surprised, looks aside.
- **Depth:** reflection doubles the eyes. **Light, palette:** amber eyes on blue. **Text:** "That was never a rock."
- **VFX:** glow. **Sound:** `boom` 0.8 at the opening, `shimmer`. **Out:** on "rock", to wide.
- **Avoid:** eyes cut by the frame edge. **Source:** proposed.

### SHOT-12 · Scale + recap (ending, `proposed`) · 3.6 + 3.0 s [14, 15]
- **Role:** shows the whole truth, then makes it saveable. **Frame:** wide. **Camera:** pull back and up.
- **Action:** `lift` 0 → 1 in 2.1 s, `spout` from 1.0, shake; then recap list 0.15 s into the next shot with ten fast bells.
- **Expression:** awake. **Depth:** tail, spout, island, beam. **Light, palette:** night, lightning.
- **Text:** the sentence that explains everything; then the list. **VFX:** spout particles, shake.
- **Sound:** `whale` 0.7, `splash`, `thunder`. **Out:** into SHOT-13. **Avoid:** recap before the reveal is understood.
- **Source:** recap v27 @ 0:39.6-0:42.6; rise proposed.

### SHOT-13 · Back to toy (ending, `proposed`) · 3.0 s [16]
- **Role:** real ending and loop. **Frame:** flies to the exact wide view of frame 0. **Camera:** `pos2` = view of shot 00.
- **Action:** eyes close 0.5-1.6, creature sinks, wipe from x 0 to 540 at 2.1-2.7, title returns at 2.65.
- **Expression:** asleep. **Depth:** same as frame 0. **Light, palette:** both. **Text:** "Shh. If he asks," then title.
- **VFX:** wipe. **Sound:** soft `whale` 0.2, `wipe`. **Out:** loops. **Avoid:** any difference from frame 0 in camera or line position.
- **Source:** loop idea v08 @ 0:22-0:30; wipe back proposed.
