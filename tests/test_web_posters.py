from pathlib import Path

from studio.web import films, styles


def test_every_style_that_can_be_made_has_a_picture() -> None:
    """All but the styles that need a filmed person show a frame of their own."""
    listing = styles.listing(Path(__file__).parents[1])
    ui = Path(styles.__file__).with_name("ui")
    missing = [
        s["id"]
        for s in listing["styles"]
        if not s.get("needs") and not s.get("state") and s.get("type") != "looks" and not s["still"]
    ]
    designs = set(films.TYPES) - {s["type"] for s in styles.STYLES.values() if "type" in s}
    missing += [t for t in designs - {"ad", "video-edit", "edit-test"} if not styles.has_still(t)]
    assert missing == []
    looks = [s["id"] for s in listing["styles"] if s.get("type") == "looks"]
    assert all((ui / f"look-{i}.jpg").is_file() for i in looks)
