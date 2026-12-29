"""Looks "L": the same drawn scene in any of many styles. No voice is made here.

    uv run python .claude/skills/video-looks/scripts/looks.py plan|stills|video|check <folder>
    uv run python .claude/skills/video-looks/scripts/looks.py sheet <folder> <out.jpg> [look ...]

`sheet` draws one frame of the film in each look, on one picture; with a folder instead of
out.jpg it writes the panel posters (src/studio/web/ui).
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
ASSETS = HERE.parents[1] / "assets"
sys.path.insert(0, str(HERE.parents[2] / "video-styles-common" / "scripts"))
import style_kit  # noqa: E402

# handwriting, pencil, poster, serif and mono faces that other packages already carry
FACES = {
    "Hand": "video-paper-collage/assets/Hand.ttf",
    "Pencil": "video-plan-to-final/assets/Pencil.ttf",
    "Anton": "video-paper-collage/assets/Anton.ttf",
    "Serif": "video-motion-reel/assets/Serif.ttf",
    "Mono": "video-scene-build/assets/Mono.ttf",
}


def scripts() -> list[Path]:
    return sorted(p for p in ASSETS.glob("*.js") if p.name != "kit.js")


def looks() -> list[str]:
    return [
        n for p in scripts() for n in re.findall(r"^LOOKS\.(\w+) =", p.read_text("utf-8"), re.M)
    ]


def rules(film: dict) -> list[str]:
    wrong = [] if film.get("look") in looks() else [f'"look" must be one of: {", ".join(looks())}']
    for s in film["shots"]:
        if not s.get("dur"):
            wrong.append(f'shot {s.get("id")}: needs "dur" in seconds')
        for it in s.get("items", []):
            if not str(it.get("d", "")).startswith("M"):
                wrong.append(f'shot {s.get("id")}: every item needs "d", an SVG path from "M"')
    return wrong


class Looks(style_kit.Style):
    def _plan(self, folder: Path):
        p = super()._plan(folder)
        for script in ASSETS.glob("*.js"):
            shutil.copy(script, p.work)
        for name, font in FACES.items():
            shutil.copy(style_kit.SKILLS / font, p.work / "fonts" / f"{name}.ttf")
        page = p.work / "index.html"
        tags = "".join(f'<script src="{s.name}"></script>' for s in scripts())
        page.write_text(page.read_text("utf-8").replace("<!--LOOKS-->", tags), encoding="utf-8")
        return p


STYLE = Looks(
    "L",
    HERE.parents[1],
    "looks.html",
    {"shot": (1.5, 5.0), "pace": (0, 3.1), "longest": 8.0, "length": (5, 90)},
    rules,
    __doc__,
    lambda film: any(s.get("items") for s in film["shots"]),
)


def sheet(folder: Path, out: Path, names: list[str]) -> None:
    """One frame (the last shot, near its end) in every look; `out` as a folder: one
    poster `look-<name>.jpg` for each."""
    film = json.loads((folder / "production.json").read_text("utf-8"))
    names = names or looks()
    with tempfile.TemporaryDirectory() as tmp, STYLE.configured() as builder:
        frames = Path(tmp) / "frames"
        frames.mkdir()
        for i, name in enumerate(names):
            work = Path(tmp) / name
            work.mkdir()
            (work / "production.json").write_text(json.dumps(film | {"look": name}), "utf-8")
            p = builder.plan(work)
            at = round((p.shots[-1]["start"] + p.shots[-1]["dur"] * 0.92) * builder.FPS)
            builder.node(p.work, "stills", f"{at}:{name}", work / "out")
            shutil.copy(work / "out" / "000.jpg", frames / f"{i:03d}.jpg")
        if out.suffix:
            out.parent.mkdir(parents=True, exist_ok=True)
            builder.sheet(frames, len(names), out, cols=4, width=360)
        else:
            for i, name in enumerate(names):
                poster(frames / f"{i:03d}.jpg", out / f"look-{name}.jpg")


def poster(frame: Path, out: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(frame), "-vf", "scale=360:-2", str(out)],
        check=True,
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["sheet"]:
        sheet(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4:])
    else:
        STYLE.main()
