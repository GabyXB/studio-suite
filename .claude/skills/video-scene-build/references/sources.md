# Sources: scene-build

Mechanics only. No scene, lettering, line, code card, note or sound of the references is reused. Analyses: private reference notes and `techniques.md`, private reference notes.

| ID | What | Length | Score in analysis |
|---|---|---|---|
| v27 | 12 named techniques on one diorama | 42.6 s | 86 |
| v08 | a room lights up to music, code visible | 30.1 s | 73 |

| Rule | Seen at |
|---|---|
| frame 0 is before/after with a moving line | v27 0:00-0:02.4 |
| strip to flat, then rebuild | v27 0:05.3-0:06.3 |
| counter on a fixed card with a line of code | v27 0:06.3-0:39.6 |
| card, camera, note, then 0.3 s wipe at about +0.5 s | v27 0:08.3-0:09.1 |
| small steps first, atmosphere last | v27 0:06.3-0:39.6 |
| night arrives half way | v27 0:17.2 |
| recap in two columns | v27 0:39.6-0:42.6 |
| lights and notes come from one list; counter fills | v08 0:00.8-0:10.4 |
| loop on the same picture | v08 0:00 and 0:27-0:30 |

Ours: hidden creature from frame 0, a doubt beat and reveal after step ten, a spoken ending that runs into the first line.

## Facts behind the card names
| Claim | Sources |
|---|---|
| Fresnel: reflectance rises at grazing angles; used for rim light | https://docs.unity3d.com/Manual/StandardShaderFresnel.html, https://docs.blender.org/manual/en/dev/render/shader_nodes/input/fresnel.html |
| bump mapping bends normals, geometry and outline unchanged | https://en.wikipedia.org/wiki/Bump_mapping, https://wikiwand.com/en/Bump_map |
| ambient occlusion darkens creases; screen-space versions read depth | https://en.wikipedia.org/wiki/Ambient_occlusion, https://developer.nvidia.com/gpugems/gpugems/part-iii-materials/chapter-17-ambient-occlusion |
| ACES filmic tone mapping brings HDR values into display range | https://threejs.org/docs/pages/module-ACESFilmicToneMappingShader.html, https://discourse.threejs.org/t/tone-mapping-overview/75204 |

Read as search summaries on 23 December 2026, not as full pages.

## Licences
| Item | Licence | File |
|---|---|---|
| Poppins Bold | SIL OFL 1.1 | `assets/OFL-poppins.txt` |
| Instrument Serif Italic | SIL OFL 1.1 | `assets/OFL-instrumentserif.txt` |
| Caveat | SIL OFL 1.1 | `assets/OFL-caveat.txt` |
| Space Mono | SIL OFL 1.1 | `assets/OFL-spacemono.txt` |
| three.js | MIT | project kit |
| Kokoro voice | Apache 2.0 | project kit |

The ACES curve in the page is the widely used short fit by Stephen Hill, also used in three.js (MIT).
