<p align="center">
  <img src="docs/media/banner.jpg" alt="Studio Suite: a local video studio for shorts, footage editing and ads" width="100%">
</p>

<p align="center">
  <a href="#quick-start"><b>Quick start</b></a> ·
  <a href="#three-directions"><b>Three directions</b></a> ·
  <a href="#44-drawing-looks"><b>Looks</b></a> ·
  <a href="#the-panel"><b>Panel</b></a> ·
  <a href="#licence"><b>Licence</b></a> ·
  <a href="#pe-scurt-în-română"><b>Română</b></a>
</p>

Studio Suite turns a one-line idea, a real recording or a product brief into a vertical film on your own PC.
Claude writes the story and the code draws it. You approve the result and you publish it yourself.

<p align="center">
  <img src="docs/media/films.webp" alt="Five films made with Studio Suite playing side by side" width="100%">
</p>
<p align="center"><sub>Frames from films made in the studio, without sound.</sub></p>

## Three directions

| | Starts from | Command in Claude Code |
| --- | --- | --- |
| **Generated shorts** | an idea in one line, or nothing at all | `/video-<type>` |
| **Footage editing** | your own talking video | `/video-edit` |
| **Ads** | a product and a short brief | `/video-ad` |

The three stay separate: each has its own steps, styles and page in the panel.

## How it works

```mermaid
flowchart LR
    A["Idea, footage<br>or product brief"] --> B["Claude writes<br>the lines and the plan"]
    B --> C{"You approve<br>the lines"}
    C --> D["Voice and<br>still frames"]
    D --> E["Local render<br>with ffmpeg"]
    E --> F{"You watch"}
    F --> G["You publish"]
```

- **Code draws the pictures.** Claude writes story data; the engine animates it. Animation depends on time only, so a render can be repeated.
- **Stills before the render.** Frames are checked before a film is rendered.
- **Resumable.** Each step saves its result.
- **Another writer if you like.** Gemini (through Antigravity) or Codex can write the lines of a short; Claude still makes the film.

## 44 drawing looks

`/video-looks` draws one scene in any of these. The panel holds more on top of them: film types, editing styles and ad styles.

<p align="center">
  <img src="docs/media/looks.jpg" alt="The same cup of tea drawn in 44 styles, from anime80 to woodcut" width="100%">
</p>

> [!NOTE]
> These are still frames. These looks have no finished film yet and no voice, and many other styles in the panel are also marked "implemented, not tested". Expect to check the first result closely.

## The panel

A web page on your own computer, usable from a phone-sized window too. Its interface is in **Romanian**.

<table>
  <tr>
    <td width="72%" valign="top"><img src="docs/media/panel-desktop.jpg" alt="The New film page on a computer: style cards on the left, idea and language on the right"></td>
    <td width="28%" valign="top"><img src="docs/media/panel-phone.jpg" alt="The same page on a phone screen"></td>
  </tr>
</table>

## Quick start

Windows, in PowerShell:

```powershell
winget install --id Git.Git -e
git clone https://github.com/GabyXB/studio-suite.git
cd studio-suite
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 -Tot
```

Then run `claude` once to sign in, start `Porneste-studio.bat` and open <http://127.0.0.1:8765/ui/>.

`-Tot` installs everything. Without it you get the base (shorts, ads, panel); add `-Montaj` for footage editing and `-Voce` for local voice.

The script installs Git, uv, ffmpeg, Node, Claude Code, Python, the
[claude-animation-skills](https://github.com/artemnovitckii/claude-animation-skills) kit (pinned version), the Python packages and the models.

## Requirements

| What | Needed |
| --- | --- |
| System | Windows with `winget` |
| Claude | an account with a subscription; the studio's work uses it |
| Graphics card | NVIDIA, for footage editing and local voice |
| Optional | ElevenLabs key for voices (**paid service**), entered in the panel |

**Languages:** the films made so far are in English. The local voices do not speak Romanian; Romanian needs ElevenLabs and has not been tried with a real take.

## Checks

```bash
bash .claude/verify.sh   # tests, lint, types (Git Bash)
```

## Licence

[PolyForm Noncommercial 1.0.0](LICENSE.md): free for noncommercial use. This is **source-available, not open source**.
**Commercial use requires a separate paid licence**: open an issue.

Models and packages downloaded at install keep their own licences (RobustVideoMatting, for example, is GPL-3.0). Read them before use.

## Credits

Parts and ideas from other people, with their licences in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md):
[claude-animation-skills](https://github.com/artemnovitckii/claude-animation-skills) ·
[animation-styles](https://github.com/deenukhan/animation-styles) ·
[mg-styles-15](https://github.com/Vincentwei1021/mg-styles-15) ·
[animate](https://github.com/cth9191/animate) ·
[humor](https://github.com/tahasar/humor) ·
fonts under the SIL Open Font License.

## Pe scurt, în română

Studio video local cu trei direcții separate: shorts dintr-o idee (`/video-<tip>`), montaj pentru filmări reale
(`/video-edit`) și reclame (`/video-ad`). Tu aprobi și publici manual. Instalarea e cea din [Quick start](#quick-start),
pornirea cu `Porneste-studio.bat`. Liber pentru folosire necomercială; cea comercială cere licență plătită.
