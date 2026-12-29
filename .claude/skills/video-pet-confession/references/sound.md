# Sound: pet confession

Values measured in the references are marked with their source. The references were measured, not listened to: levels, onsets and pauses are facts, timbre is our own choice.

## Voices
Local Kokoro, free. `voice`, `speed`, `pitch` in the cast; `pitch` above 1 makes a smaller animal without changing the pace.

| Role | Voice | speed | pitch |
|---|---|---|---|
| confident dog | `am_fenrir` | 1.08 | 1.06 |
| owner (tested) | `am_puck` | 1.05 | 1.0 |
| dry, superior cat | `bm_fable` | 1.2 | 1.08 |
| female owner | `af_heart` | 1.2 | 1.0 |
| anyone else | any other English Kokoro voice, untested | 1.0-1.2 | 1.0-1.12 |

- Pace over the whole film 2.3-2.8 words/s. The references run at 2.0 (v21), 2.6 (v28) and 3.1 (v29).
- Two voices must differ at once: another voice and another caption colour.
- Slow the last two pet lines to 0.90-0.92. Speed up a panic line to 1.15.
- `shout: true` changes the caption, not the voice. Write shouts of 2-3 words with an exclamation mark.
- Two-word lines take 1.2-1.9 s with their pauses, so a film of only short lines ends near 2.0 words/s. That is fine for a slow, dry pet (`check` accepts 1.9); raise `speed` to 1.2 before adding words.
- Kokoro reads plain text. Spell trouble words in `say`.

## Pauses
- 0.08 s before the first word. The hook must start talking at once.
- 0.10-0.15 s after a normal line, 0.20-0.30 s after a joke, 0.8-1.1 s for the freeze (one full silent shot).
- 0.5 s of silence before the last word (`"wait": 0.55`), 0.7 s after it.

## Music
Set `tune` with a `style` in `production.json`, different for every film (`video-common/scripts/tunes.py`). It sits far below the voice and ducks a further 45 % under it.
**Cut it (`"music": false`) whenever the lie is in danger:** the human's question, the freeze, the crate, the last stare. Its return means the pet believes it is safe. 8-11 of 25 shots without music is normal.

## Effects
| Sound | Use | gain |
|---|---|---|
| step + squeak | limp: step on the sound leg, squeak 0.32 s later | 0.5, 0.25 |
| pop | an object appears | 0.4-0.5 |
| swish | time jump, something slides in | 0.35-0.5 |
| whoosh, slam | fall: whoosh at 0, slam on contact | 0.4, 0.75 |
| thud | food or a crate lands | 0.6 |
| ding | the word that names the reward | 0.22-0.28 |
| gasp | the human believes the lie | 0.5 |
| scratch | the human notices | 0.4 |
| tick | an eye dart in the freeze | 0.5 |
| riser | last stare before the payoff | 0.22 |
| womp | the pet's own body betrays it | 0.28 |
| shimmer | last word | 0.25 |
| boing, crunch, chew | jump, stepping on something, eating | 0.4-0.5 |

`{"name": "thud", "t": 0.32, "gain": 0.6}`; `t` takes voice marks.

- Sound lands on the contact frame, never before. Contact = the cue time plus the fall time.
- At most 3 effects in a shot with speech, and none on the same word as the joke except `ding`.
- Every cut does not need a sound. Leave at least one cut in three silent.
- Final loudness target is -14 LUFS, peak -1.5 dB; `video` does it.
