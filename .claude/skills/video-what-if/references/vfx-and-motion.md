# Effects and motion: what-if

## Rhythm
Truth is slow, nonsense is fast. Studio shots last 1.2-2.8 s with one change inside; after the count nothing lasts over 1.7 s except the final still.

## Motion
- Everything is a function of the frame number; seeds are fixed.
- Turning a head 0.1-0.15 s; bowing to food 0.5 s; colour wipe 0.5 s linear; `mouth` 0.12 s with `back`.
- Contact has squash: `sq` 0.86-0.88 for 0.1 s, back in 0.12 s. Falling props do it alone.
- Heavy things fall in 0.17-0.20 s, never slower.
- Travel at speed is faked: the machine moves 2-3 units, the wheels spin 9 turns, `speed` lines and smoke do the rest. Crossing the frame takes 0.45 s.

## Effects (`fx`)
| Kind | Fields | Tested values |
|---|---|---|
| chips | `at n size` | 14 per bite, 30 for losing a colour |
| smoke | `at on dir size n life over color` | engine cough `#c9c4c4` 0.5; trail 0.75, dir [-4, 0.7, 0], life 0.6 |
| burst | `at on size spread n` | transformation 0.62, spread 3.6, n 34; collision 0.72, spread 4, n 46 |
| zoomblur | `over k` | 0.2-0.25 s with a punch |
| speed | `over` | whole shot, white, upper 80 % |
| flash | `t` | x-ray and transformation only |
| counter | `t each n x y` | [800, 420], 0.13 s |
| label | `text x y size color rot over` | y 420, 92-100 px, 2 words |
| title | `steps each y size colors` | y 1450-1480, up to 960 px wide |

At most 70 smoke balls exist at once; two big effects in one shot share them. Smoke of size over 0.8 reads as cotton balls.

## Camera
Creep in every studio shot, 0.8-1.2 units. Punch 0.72 once, on the question. Constant shake 0.05-0.09 only while an engine runs. Blur only in the bite.

## Transitions
Hard cuts. Garden to studio on the end of the question; studio to garden on "So if". The transformation happens **on** a cut: frame before full, frame after in pieces.
