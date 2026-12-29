# Story and hooks: scene-build

## How to write one
Work backwards:
1. **Hidden thing:** something huge that can pass for scenery in flat day light (whale as rocks, dragon as hill).
2. **Reveal tool:** which of the last steps exposes it (ours: rim light traces its outline).
3. **Place** on top of it, small and cosy, with 3 warm lights and water or snow in front.
4. **Insult** for the flat version, mild and about the picture ("bath toy").
5. **Last line** that runs into the first.

## Voice
Calm narrator with a voice of its own (persona in `cast`, never the previous film's). Step lines are name plus result, 3-7 words. After step 10 the sentences get quieter and slower.

## Three structures (seconds)
**A. Bath toy** (used, 43.8 s): 0-4.7 split hook and promise · 4.7-29 nine steps at about 2.4-3 s · 29-32 step ten · 32-39 doubt and eye · 39-43 the whole creature rises · 43-46 recap · 46-49 it sleeps, wipe back. Rendered length is what `plan` prints.
**B. Early doubt** (38 s, untested): 0-3 split · 3-13 four surface steps; at 9 one rock "breathes" once, unmentioned · 13-27 six light steps · 27-33 reveal · 33-38 wipe back.
**C. Two reveals** (42 s, untested): 0-3 split · 3-25 nine steps · 25-30 first creature (small, friendly) · 30-38 step ten shows the small one is a part of a huge one · 38-42 recap and loop.

## Ten hook patterns
These show how a hook works. Never reuse one word for word.

| # | Mechanism | Two examples | Fails when |
|---|---|---|---|
|1|insult the flat version|"This island looks like a bath toy." / "This village looks like leftover erasers."|the flat half is not clearly worse|
|2|moving split line|"Same model. Guess which took longer." / "One of these sides has no weather."|the line sweeps over empty sky|
|3|promise a count|"Ten words will fix it." / "Eight switches and you will want to live there."|count and cards disagree|
|4|forbidden object|"Do not zoom in on the middle rock." / "Ignore the hill. It is only a hill."|the object already looks alive|
|5|price of one word|"One word turns this mud into glass." / "This pond is one setting from a mirror."|the first step is subtle|
|6|night is coming|"Build this before the storm does." / "You have forty seconds of daylight."|no weather change follows|
|7|wrong claim|"Nothing lives here." / "This is the emptiest island ever made."|the reveal is weak|
|8|result first|finished night for 1 s, then stripped bare: "Now watch it lose everything." / "This took ten layers."|the strip is not instant|
|9|challenge|"Find what is wrong with this cabin." / "Something here is breathing. Which?"|nothing can be found on rewatch|
|10|owner speaks|"My lighthouse keeper says it is too boring." / "Someone lives here and deserves better."|the owner never matters again|

## Ten ideas
These show the kind of mechanism. Never reuse one word for word; take new ingredients from `video-common/scripts/variety.py`.

| Place | Hidden thing | Insult | Turn step |
|---|---|---|---|
|windmill on a mound|turtle, the mound is its shell|"a biscuit tin lid"|shadows show a neck|
|desert well|buried giant robot, the well is an ear|"a sandbox"|bloom lights its antennae|
|treehouse|the tree is the antlers of an elk|"broccoli"|rim light|
|snow village|yeti, the ridge is its back|"cake icing"|fog leaves only the eyes|
|floating market boat|octopus under the hull|"a rubber duck pond"|reflection shows arms that the real water hides|
|observatory on a hill|cat curled round the hill|"a doorstop"|roughness gives fur a sheen|
|mushroom grove|one huge toad|"salad"|bloom lights its spots|
|rooftop garden|the water tank is a sleeping owl|"a shoebox"|moonlight opens it|
|volcano tea house|the volcano is a sleeping bear, the smoke its breath|"a birthday cake"|emissive|
|ice fishing hut|whale under clear ice|"an empty freezer"|reflection replaced by see-through (needs a new flag)|

The first two are only rock-and-egg shapes away; the rest need a new scene function.

## Mechanism of the example
A flat scene is insulted, then improved one named technique per card, about 2.5 s each. The last technique exposes a huge creature that was scenery from frame 0; the voice turns quiet, recaps the steps, and the final line runs into the first.
