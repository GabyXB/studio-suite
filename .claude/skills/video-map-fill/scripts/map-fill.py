"""Style S1, "the map that fills": does country A fit inside country B? No voice.

    uv run python .claude/skills/video-map-fill/scripts/map-fill.py plan|stills|video|check <folder>
"""

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "video-styles-common" / "scripts"))
import style_kit  # noqa: E402

PHASES = ("question", "a", "b", "move", "fill", "answer")
KM_PER_DEG = 111.2
TOLERANCE = 0.12  # how far the drawn outline may be from the stated area


def ring_area(ring: list[list[float]], lat0: float) -> float:
    """Area in km2 of one outline [[lon, lat], ...] drawn flat around latitude lat0."""
    k = math.cos(math.radians(lat0))
    pts = [(lon * k * KM_PER_DEG, lat * KM_PER_DEG) for lon, lat in ring]
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1], strict=True))) / 2


def drawn_area(country: dict) -> float:
    lats = [p[1] for r in country["rings"] for p in r]
    return sum(ring_area(r, (min(lats) + max(lats)) / 2) for r in country["rings"])


def percent(film: dict) -> float:
    return 100 * film["map"]["a"]["area_km2"] / film["map"]["b"]["area_km2"]


def rules(film: dict) -> list[str]:
    wrong = []
    if [s.get("phase") for s in film["shots"]] != list(PHASES):
        wrong.append(f"shots must have the phases {', '.join(PHASES)}, in this order")
    if any(s.get("lines") for s in film["shots"]):
        wrong.append("this style has no voice: no lines")
    for key in ("a", "b"):
        c = film.get("map", {}).get(key)
        if not c or not all(c.get(k) for k in ("name", "area_km2", "rings", "source")):
            wrong.append(f"map.{key} needs name, area_km2, rings and source")
            continue
        off = drawn_area(c) / c["area_km2"] - 1
        if abs(off) > TOLERANCE:
            wrong.append(f"map.{key}: the outline is {off:+.0%} from the stated area")
    if not film.get("map", {}).get("a", {}).get("flag", {}).get("colors"):
        wrong.append("map.a needs a flag with colors")
    if not wrong and percent(film) > 100 and film.get("fits", True):
        wrong.append('A is larger than B: set "fits": false')
    return wrong


STYLE = style_kit.Style(
    "S1",
    HERE.parents[1],
    "map.html",
    {"shot": (2.0, 3.0), "pace": (0, 0.1), "longest": 3.6, "length": (16, 20)},
    rules,
    __doc__,
)

if __name__ == "__main__":
    STYLE.main()
