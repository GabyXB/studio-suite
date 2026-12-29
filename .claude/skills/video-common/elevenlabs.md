# Voice direction for ElevenLabs (new films)
Use this when a new film will have ElevenLabs voices. Local voices: `delivery.md` and `workflow.md` as before; nothing here applies to them. Do not change the text or `eleven_mode` of a finished film unless the user asks.

The user heard the one-take version of the Snipers advert as "mai ok" (2026-12-28): better, not perfect.

## In production.json
- Top level: `"eleven_mode": "scene"`. All lines of one speaker go in one request and are cut apart afterwards.
- `"eleven_takes": 2` (1-3) while the film is being chosen. Each take costs the whole text again and the panel's confirmation counts one take only, so tell the user the real total before they press the button.
- `"eleven_use": {"<speaker>": 2}` picks a take. Changing it costs nothing: run the voices again. Whole takes to listen to: `voice/dubla-<speaker>-<take>.wav`.
- `eleven` on a line: the words of the line, marked as below. `stability`: leave it out (0.5); 0 only when the user asks for more acting.

## Writing the text
- Read the speaker's lines joined together: they must be one natural speech, each line ending in punctuation.
- **Character:** the persona does not reach ElevenLabs. It decides the voice (language, sex, age, temperament; write it in `script.md` for the user, who picks in the panel) and the wording. For Romanian, a voice that speaks Romanian natively.
- **One steady attitude** told by the words. Tags only where the story turns: at most one in three lines, never two together, mild ones (`[sighs]`, `[chuckles]`, `[whispers]`). At most one shout in a film.
- **Pauses in the text:** comma = breath, `...` = hesitation or wait, `[pause]` = a long beat, only before a turn. Line breaks are lost.
- At most one word in CAPITALS per speaker, and few exclamation marks.

## In the film
- The take's pauses stay inside the cut lines. Keep `lead`, `hold` and `wait` small and unequal; do not add one equal pause to every shot.
- Never cut pauses out of a take or speed it up.
- Measure before recommending a take: pitch jumps between sentences and pause lengths (`analysis/voice-gap/measure.py`). Figures find faults; the user chooses by ear.
