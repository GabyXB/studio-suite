# Sunet, muzică, voci: ce s-a găsit în repo-urile trimise (29 dec. 2026)

Citit, nimic rulat, nimic instalat. Starea de azi: muzica și efectele vin din
`.claude/skills/video-common/scripts/sound.py` și `tunes.py` (sintetizate), vocea din Kokoro.

## De luat (neintegrat încă)
`mgaudio` din [Vincentwei1021/mg-styles-15](https://github.com/Vincentwei1021/mg-styles-15), `lib/audio`
(cod MIT, (c) 2026 Vincentwei1021; mostre VCSL CC0):
- muzică pe rețete legate de stil (synthwave, lofi, chiptune, ambient, pop etc.);
- efecte puse pe momentul din imagine, muzica coboară sub ele;
- ieșire la -14 LUFS, rezultat identic la fiecare rulare (seed).

Cere `numba`, `scipy`, `pedalboard` (pedalboard are licență GPL-3.0) de pe PyPI și mostrele (56 MB,
de ținut în afara git). Până nu sunt instalate, nu se poate proba.

## Idei din [cth9191/animate](https://github.com/cth9191/animate) (MIT)
- vocea dă ceasul filmului, momentul-cheie cade într-o pauză;
- din piesa proprie se extrag bătăile (`beats.mjs`) și tăieturile cad pe ele;
- verificare automată de tărie a sunetului și de text tăiat (`review.mjs`).

## Voci
Nimic mai bun decât avem. claude-animation-skills folosește Kokoro (îl avem) și Parakeet pentru timpul
cuvintelor; animate folosește ElevenLabs (îl pornește doar utilizatorul).

## Biblioteci din awesome-claude-video-skills (neverificate)
soundza/soundkit (250 sunete CC0), kmilo93sd/agent-video-editor (128 sunete CC0),
wish-motion/skills (40+ instrumente CC0).

## Reguli de sunet pentru toate filmele (aplicate la filmele noi, 29 dec.)

Se pun implicit doar după ce autorul spune că mostra sună bine. Valorile sunt cele din mostra 4, măsurate pe părțile tari (blocuri de 50 ms).

- **Efecte:** cu 20 dB sub voce, puse în pauze, nu peste cuvinte. Dacă o coadă de efect atinge un cuvânt, coboară efectul.
- **Număr de efecte:** cel mult un efect la 5 secunde, adică 6 într-un film de 30 s. Numai la momentele care contează: întrebarea, răspunsul, poanta. Fără efecte de decor.
- **Muzică:** cu 17–18 dB sub voce, coborâtă încă puțin cât se vorbește.
- **Rotație:** un film nu primește stilul de muzică al niciunuia dintre ultimele 3 filme. Stilul se alege dintre cele potrivite cu tipul filmului, iar tonalitatea și tempoul se schimbă de fiecare dată.
- **Licențe:** numai muzică generată de codul nostru sau de kitul mgaudio (cod MIT, mostre CC0), ori piese cu licență notată lângă film.
- **Nivel final:** un singur câștig constant plus limitator. Normalizarea într-o singură trecere schimbă nivelul din mers și poate afunda vocea.

Aplicate în `video-common/scripts/rules.py` (folosit de `film_builder.py` și `video-edit`). Filmele din `old-films.txt` păstrează sunetul vechi. Valorile de mai jos despre voce sunt istoricul măsurătorilor; regula este: cel mult 4,4 silabe/s în vorbire, 1,0 s după o întrebare, 0,7 s după o propoziție, o singură luare pentru o propoziție.

### Voce: de ce iese grăbită

1. Viteza Kokoro `am_michael` la 1.0 dă circa 3,3–3,9 cuvinte pe secundă, iar filmele pun în distribuție viteze de 1.0–1.2.
2. Fiecare bucată de subtitrare e un plan și o luare separată, cu liniștea tăiată la capete (`voice.trim`) și pauze de 0–0,45 s (`hold`). O frază ruptă în trei planuri nu mai are pauze firești.
3. Limitele de ritm cer planuri scurte (la what-if: 1,8–3,4 cuvinte/s, plan de cel mult 2,6 s), deci pauzele lungi primesc avertisment.

Reguli propuse (din mostra 4):

- Viteza din sinteză se potrivește până la ritmul din tabel (la `am_michael`, circa 1,0–1,3), diferită de la o frază la alta. Fără încetinire prin întinderea sunetului.
- O luare pentru o frază întreagă, chiar dacă se întinde pe mai multe planuri (cere o modificare în `film_builder`).
- Pauze cu mediana de 0,7 s: 0,9–1,2 s între idei, 0,5–0,8 s în interiorul unei idei.
- Durata filmului iese din voce plus pauze. Dacă depășește ținta, se taie text, nu pauze.
- Limitele de ritm și de durată a planului din scripturile `video-*` se coboară odată cu aplicarea regulilor.

### Ținta, măsurată pe filmele bune

Măsurat cu faster-whisper (timpii cuvintelor). „În vorbire” nu numără pauzele de cel puțin 0,25 s. „Ton” este intervalul dintre percentilele 10 și 90, în semitonuri.

| | snipers-ad-2 | Pliculețul (doar ritm) | mostra 5 | țintă |
|---|---|---|---|---|
| silabe/s în vorbire | 4,36 | 3,84 | 3,77 | 3,8–4,4 |
| silabe/s pe frază | 4,1–4,9 | 2,6–6,5 | 3,5–4,2 | variază cu cel puțin 1 |
| pauze: mediană / maxim (s) | 0,92 / 1,54 | 0,46 / 1,10 | 0,72 / 1,10 | 0,5–0,9 / 1,5 |
| pauze din durată | 25% | 21% | 23% | 20–25% |
| ton (semitonuri) | 13,3 | 17,8 | 8,8 | 13 sau mai mult |

Kokoro `am_michael` nu ajunge la ținta de ton doar din viteză și pauze.
