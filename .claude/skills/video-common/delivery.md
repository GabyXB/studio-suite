# Dialogue and delivery (all video types)

The user rejected several films and samples as flat, lame and senseless. Text comes first: a better voice does not save a weak line. Pictures, face, camera and sound must act the same emotion as the voice.

## 1. The text
Written by `video-writer`, tested by `video-cold-reader` (`workflow.md`); comedy also follows `humor.md`.
- **Eyes-closed test:** someone who only hears the lines can say who wants what, what goes wrong and how it ends. The picture adds to a line; it does not repeat it and it is not needed to decode it.
- **First-viewing test:** someone who sees the film once, on a phone, half attentive, understands what is happening at every moment. One situation, few characters, one change at a time. In the first 3 s: who, where, what they want. No step may be skipped because "the picture shows it" or because the joke is clever. Test it: retell the story in two plain sentences; if that is hard, simplify the story, not the wording.
- **Fewer events, more time.** Finished films were judged rushed, even those with a good text. Cut events until each one has time to be seen, understood and reacted to. Never speed up speech or cuts to fit a story; drop a beat instead.
- **Measured targets for stories** (from the references, private reference notes; targets, not proof of quality): 2-3 new facts per 10 s (Nap Trap had 4.6); 5-9 words per sentence, linked with "so", "then", "because", plus 1-2 word shouts; usual pause 0.2-0.5 s and only 2-3 long ones (0.8-1.5 s) after a key moment; the main idea is repeated 2-3 times; the picture shows the spoken word at the same instant. What-if and essay targets are in the same table.
- **One speaker leads,** with one steady attitude; other characters say little. The same character must sound like the same person in every line.
- Each direction names the one stressed word and where the pitch starts and ends.
- Every line does a job: wants something, reacts, reveals or turns. Delete the rest. Give characters opposite wants.
- Write how people talk: short, concrete, contractions, one thought per line. Read it aloud.
- The emotion must change at least three times in the film, and each change has a cause the viewer notices.
- Put the emotion in words and situation ("She's not screaming. She's leaving."), not in noises.
- Never write breathing or moaning: no "hahh", "ohh", "mmh", no "shaky breath" or "breathy whisper" directions. The user heard them as moaning. Laughs and shouts only where the story causes them.

## 2. The delivery sheet, in `script.md`
One row for every spoken line:

| Line | Who | Wants / feels, and why now | Tone, strength 1-5 | Pitch, pace | Stressed word | Pause before / after |
|---|---|---|---|---|---|---|
| 05 | Dad | loses control: she rides away | shocked, 5 | high, fast | leaving | 0.3 / 0.8 |

- No two neighbouring lines share tone, strength and pace. Use both ends of the scale: at least one 1-2 and one 5.
- The strongest line is prepared by a quieter one. After the joke or the turn: a pause, not another line.
- The row describes this moment only. "Expressive" or "dynamic" for the whole film is not a direction.

## 3. From the sheet to the voice
- Send every line with its **own** direction. One general description for all lines gives flat speech.
- Copy the row into the line's `how` as one plain sentence: who, tone and strength, pitch, pace. Example: `Male voice in his 30s, high pitch, fast pacing, shocked and panicked tone at high intensity.`
- `how` is used only by `voices.py`; `plan` warns when a line has `how` but no recorded voice. With Kokoro, `how` is not heard: use `speed` (0.15 or more between calm and excited), `wait`, `gain`, `say`, and leave more of the emotion to face, pose and sound.
- Interjections ("wheee", "aww") need several takes and their real melody: "aww" at something cute is long, soft, high and falling, with a smile. The "Aww" in Nap Trap was rejected as not cute. Never plain Kokoro.
- **One generation per character** (accepted method, sample D): all lines of one character in one text, separated by " ... ", with one instruction that says how the emotion changes line by line (`cast.<who>.arc`, see `workflow.md`); cut at the pauses and place the other characters between. Line-by-line VoiceDesign turned the dad into a different man every time. Shouts and "aww" may be made separately.
- Make several takes of the important lines. Reject wrong words, cut endings and a voice that turns into another person.
- One line better in another take: choose the whole take with `--use who=N`, then point that single line's `wav` in `production.json` to a copy of the other take's line. Do it last: running `voices.py` again writes every `wav` anew.

- **Cast new voices for every film.** The shared part is the engine and the method, never the voice. Choose age, pitch, accent, rhythm and temperament from the character, and check the cast of the other films so that voices do not repeat. Inside one film a character keeps one voice. Only a series with returning characters reuses voices.

## 4. The picture acts too
- Face, pose and eye line match the row and change on the stressed word or just before it, never at the cut only.
- Strength 5 gets the closest or most dynamic shot; strength 1-2 gets stillness.
- Music is new for every film (key, tempo, melody) and follows the story: opening, tension, silence, ending. The user noticed the same short loop repeating inside films and across them.
- Effects and music leave room: nothing covers a stressed word; the pause after the joke stays empty.

## 5. Checks
- Before voices: show the user the lines and wait for approval, unless they asked for the film without stops.
- Before the render: does every line's wav sound different from its neighbours in length, pitch and energy? Is every word heard correctly (`analysis/auz.py`)?
- These checks find errors only. Measurements and `check` never prove that a voice is expressive. Report it as "not judged by ear"; the user decides.
