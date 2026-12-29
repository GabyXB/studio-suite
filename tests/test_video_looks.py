"""Looks "L": the example plans in every look, bad data is refused, no voice is made."""

import importlib.util
import json
from pathlib import Path
from types import ModuleType

from studio.web import styles

SKILL = Path(__file__).resolve().parents[1] / ".claude" / "skills" / "video-looks"
UI = Path(__file__).resolve().parents[1] / "src" / "studio" / "web" / "ui"


def load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("looks", SKILL / "scripts" / "looks.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def example() -> dict:
    return json.loads((SKILL / "examples" / "ceai" / "production.json").read_text("utf-8"))


def test_example_plans(tmp_path: Path) -> None:
    module = load()
    (tmp_path / "production.json").write_text(json.dumps(example()), "utf-8")
    plan = module.STYLE.plan(tmp_path)
    assert 5 <= plan.seconds <= 90
    page = (plan.work / "index.html").read_text("utf-8")
    assert all(f'<script src="{s.name}">' in page for s in module.scripts())
    assert len(module.looks()) == len(set(module.looks()))


def test_bad_data_is_refused() -> None:
    module = load()
    assert module.STYLE.problems(example()) == []
    for look in module.looks():
        assert module.STYLE.problems(example() | {"look": look}) == []
    assert module.STYLE.problems(example() | {"look": "nope"})
    bad = example()
    bad["shots"][0]["items"][0]["d"] = "l 1 1"
    assert module.STYLE.problems(bad)


def test_every_look_is_in_the_panel() -> None:
    rows = [s for s in styles.STYLES.values() if s.get("type") == "looks"]
    assert sorted(s["id"] for s in rows) == sorted(load().looks())
    for row in rows:
        assert (UI / f"look-{row['id']}.jpg").is_file(), row["id"]
