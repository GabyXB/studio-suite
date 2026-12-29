# VFX and motion

| Effect | How to ask for it | Tested values | Use |
|---|---|---|---|
| assemble | chair `explode` keys | .85 to 0 in about 3.4 s, `inout`; parts have their own delay | once, at the start |
| draw-on line | `measure` `draw` keys | 0 to 1 in .4-.8 s, from the key word | proofs |
| whip | `blur` 1.6, camera covers 40-50 degrees in .55 s `out`, `roll` -7 to 0 | the outgoing shot rushes for .27 s `in`, `blur` 1.4 | once |
| match cut | same camera key on both sides, change `look` | 06 to 07 | chapter change |
| form / leave | ghost `show`, `gone` | 2 s / 2.5 s `inout` | the accent arriving and going |
| lights sink | `light` keys `key`, `bg` | .55 to .14 over 3 s | before silence |
| lamp snap | `lamp` 0 to 5.2 at t .09 `out` | 3 frames | the answer |
| shadow life | shadow `lean` | 2.6 degrees over 1.4 s | last hold |

**Transition order in the example:** assemble · rush/whip · cut · cut · cut · match cut to black · cut · cut · push-back · light sink · lamp snap. No wipe or flash is used twice.

**Motion rules:** the camera never stops (except the silent shot, nearly). Moves are slow: under 30 degrees of orbit per shot outside the whip. Nothing bounces. Change one thing at a time.

**Trap:** very fast camera moves show as separate copies if the move is much longer than the shutter. Keep the whip under 1.5 m per 8 frames and `blur` under 2.
