# Quality check: pet confession

## 1. Machine
`confession.py check` must print only `OK`. It covers size, frame rate, length, black frames, loudness, shot length, speech rate and caption length. `plan` already warns about long shots (over 2.4 s) and captions that are too short or too long; a last shot may run to 2.8 s.

## 2. Look
```bash
ffmpeg -v error -y -i videos/<slug>/final.mp4 -vf "fps=2.5,scale=200:-1,tile=12x10" -frames:v 1 videos/<slug>/build/contact.jpg
```
Open it and go shot by shot:
- [ ] every head is whole, except in `tight`
- [ ] the thing the line names is visible and not behind the caption
- [ ] the pet's eyes are readable in night shots
- [ ] the trick is the same in every repetition; the mistake is visibly different
- [ ] the same limb, side or object is used until the story changes it
- [ ] nothing passes through the floor or a body; props are the right size next to the pet
- [ ] fur, clothes and accessories identical in all shots
- [ ] captions clear of the top 220 px, bottom 380 px

For anything doubtful: `stills --shot <id> --at 0,0.3,0.6,0.9`.

## 3. Story
- [ ] the first frame shows who is lying about what
- [ ] mute test: the plot is followable without sound
- [ ] the mistake is planted before the human names it
- [ ] there is one fully silent shot after the question
- [ ] the ending has two steps and at most 5 words in the last line
- [ ] no line repeats what the picture already says
- [ ] nothing copied: compare names and lines with `sources.md`

## 4. Sound
- [ ] each contact sound is within 2 frames of the contact
- [ ] music is off from the question until the pet is safe
- [ ] listen once if you can. If you cannot, write "sound measured, not heard" in the report.

## Typical faults and the fix
| Fault | Fix |
|---|---|
| camera inside the snout | use a `view`, not `pos`; or more than 4 units from `at` |
| human's head cut off | the two-shot values in `style-bible.md`; human x under 1.8 |
| pet looks past the lens | `look: [0, 0]`, yaw under 10 |
| dust hides the actor | size under 0.8, z in front of the body |
| prop behind the caption | `dy` -0.45, or move it to x 1.3 and z 1.5 |
| feet skate | `ease: "linear"`, 1.2-1.9 units per second for a limp |
| pet exits too early | shorten `to`, not `over` |
| over 2.4 s in one shot | split at the caption break and change the view |
| joke does not land | silence before it (`wait` 0.3-0.55), not a louder effect |
| `unknown time mark` | the message lists the marks of that shot; use one |

Below the references? Say so in the report, with the shot and the reason.
