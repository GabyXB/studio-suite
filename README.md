# Studio Suite

Studio video local cu trei direcții separate: shorts generate dintr-o idee (`/video-<tip>`), montaj pentru
filmări reale (`/video-edit`) și reclame (`/video-ad`). Tu aprobi și publici manual.

Local video studio: shorts from a one-line idea, editing of real footage, and adverts.

## Instalare (Windows)

Ai nevoie de `winget` și de un cont Claude cu abonament. Pentru montaj și voce locală: placă NVIDIA.

```powershell
winget install --id Git.Git -e
git clone https://github.com/GabyXB/studio-suite.git
cd studio-suite
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 -Tot
```

Fără `-Tot` se instalează doar baza (shorts, reclame, panou). `-Montaj` sau `-Voce` adaugă câte o parte.

Scriptul instalează Git, uv, ffmpeg, Node, Claude Code, Python, kitul
[claude-animation-skills](https://github.com/artemnovitckii/claude-animation-skills) (versiune fixată),
pachetele Python și modelele. Apoi: `claude` și autentificare. Cheia ElevenLabs (opțională, serviciu plătit)
se pune în panou.

## Pornire

`Porneste-studio.bat`, apoi http://127.0.0.1:8765/ui/

## Verificare

`bash .claude/verify.sh` (Git Bash).

## Licență

[PolyForm Noncommercial 1.0.0](LICENSE.md): liber pentru folosire necomercială. Pentru folosire
comercială e nevoie de o licență separată, plătită: deschide un issue.
Commercial use requires a separate paid licence.

Modelele și pachetele descărcate la instalare au licențele lor (de exemplu RobustVideoMatting este
GPL-3.0); verifică-le înainte de folosire. Părțile altora: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
