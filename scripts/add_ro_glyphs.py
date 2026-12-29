"""Adds the Romanian letters a font lacks (ă ș ț and capitals), built from its own outlines.

uv run --no-project --with fonttools --with brotli python scripts/add_ro_glyphs.py <font> ...

The comma below is the font's own comma, made smaller; the breve is drawn to the size of the
circumflex. In the name table a Reserved Font Name (Lilita, Titan) is replaced,
as the OFL asks of a changed copy.
"""

import sys
from typing import Any

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

# new letter: (base letter, the same letter with a circumflex, for the accent's place and size)
BREVE = {"ă": ("a", "â"), "Ă": ("A", "Â")}
COMMA = {"ș": "s", "Ș": "S", "ț": "t", "Ț": "T"}


def box(font: Any, char: str) -> tuple[int, int, int, int]:
    glyph = font["glyf"][font.getBestCmap()[ord(char)]]
    glyph.recalcBounds(font["glyf"])
    return glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax


def copy(font: Any, char: str, pen: Any, transform: tuple[float, ...] = (1, 0, 0, 1, 0, 0)) -> None:
    glyphs = font.getGlyphSet()
    recording = DecomposingRecordingPen(glyphs)
    glyphs[font.getBestCmap()[ord(char)]].draw(recording)
    recording.replay(TransformPen(pen, transform))


def breve(pen: Any, x: float, bottom: float, width: float, height: float) -> None:
    """A cup: thick bottom, two arms; clockwise, as TrueType outlines are."""
    half, arm, thick = width / 2, width * 0.24, height * 0.46
    top = bottom + height
    pen.moveTo((x - half, top))
    pen.lineTo((x - half + arm, top))
    pen.qCurveTo((x - half + arm, bottom + thick), (x, bottom + thick))
    pen.qCurveTo((x + half - arm, bottom + thick), (x + half - arm, top))
    pen.lineTo((x + half, top))
    pen.qCurveTo((x + half, bottom), (x, bottom))
    pen.qCurveTo((x - half, bottom), (x - half, top))
    pen.closePath()


def add(font: Any, char: str, pen: Any, advance: int) -> None:
    name = f"uni{ord(char):04X}"
    glyph = pen.glyph()
    order = font.getGlyphOrder()
    if name not in order:
        font.setGlyphOrder([*order, name])
        font["glyf"].glyphOrder = font.getGlyphOrder()
    font["glyf"][name] = glyph
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][name] = (advance, getattr(glyph, "xMin", 0))
    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap[ord(char)] = name


def patch(path: str) -> str:
    font = TTFont(path)
    have = font.getBestCmap()
    units = font["head"].unitsPerEm
    made = ""
    for char, (base, hat) in BREVE.items():
        if ord(char) in have:
            continue
        x0, _, x1, y1 = box(font, base)
        top = box(font, hat)[3]
        gap = round((top - y1) * 0.2)
        pen = TTGlyphPen(None)
        copy(font, base, pen)
        wide = (x1 - x0) * (0.7 if base == "a" else 0.5)
        breve(pen, (x0 + x1) / 2, y1 + gap, wide, top - y1 - gap)
        add(font, char, pen, font["hmtx"][have[ord(base)]][0])
        made += char
    for char, base in COMMA.items():
        if ord(char) in have:
            continue
        cx0, cy0, cx1, cy1 = box(font, ",")
        x0, y0, x1, _ = box(font, base)
        scale = min(0.85, units * 0.2 / (cy1 - cy0))
        dx = (x0 + x1) / 2 - (cx0 + cx1) / 2 * scale
        dy = min(y0, 0) - units * 0.045 - cy1 * scale
        pen = TTGlyphPen(None)
        copy(font, base, pen)
        copy(font, ",", pen, (scale, 0, 0, scale, dx, dy))
        add(font, char, pen, font["hmtx"][have[ord(base)]][0])
        made += char
    if not made:
        return ""
    for record in font["name"].names:
        if record.nameID in (1, 3, 4, 6, 16):
            text = record.toUnicode()
            for reserved in ("Lilita", "Titan"):
                text = text.replace(reserved, "RO")
            record.string = text
    font.save(path)
    return made


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    for given in sys.argv[1:]:
        print(given, patch(given) or "nimic de adăugat")
