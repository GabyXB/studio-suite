# Studio video
Vezi README.md. Sunet: docs/SUNET.md. Stiluri în panou: docs/STILURI.md.

## Stack
Python 3.12 (uv), three.js + HyperFrames (kit din ~/claude-animation-skills), ffmpeg, Kokoro.

## Comenzi
- Rulare: `uv run studio build <folder>`
- Teste: `uv run pytest -q`
- Lint: `uv run ruff check .`
- Tipuri: `uv run mypy src`
- Tot: `bash .claude/verify.sh`

## Convenții
- Claude scrie `story.json`; codul face restul. Fără cod de animație generat per video.
- Animația depinde doar de timp: fără ceas, fără random fără seed.
- Cadre statice înainte de randare. O singură randare odată.
- Verifică cadrele pe o singură planșă (`build/stills.jpg`, `detail.jpg` sau un `tile` ffmpeg), nu imagine cu imagine. Un cadru la mărime întreagă doar dacă planșa lasă un dubiu.
- Fiecare pas salvează rezultatul și poate fi reluat.

## Niciodată
- Nu modifica ~/claude-animation-skills; copiază în proiect ce trebuie schimbat.
- Nu folosi servicii plătite și nu publica nimic automat.
- Nu copia personaje, povești sau logo-uri ale altora.
- Nu pune în git: output/, raw/, videos/, modele de voce.
