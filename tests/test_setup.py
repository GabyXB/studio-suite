"""The copies in scripts/pc/voice-lab must match the lab scripts in raw/, which git ignores."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LAB = {
    "takes.py": "raw/voice-lab/takes.py",
    "cut_lines.py": "raw/voice-lab/cut_lines.py",
    "guard_run.py": "raw/voice-lab/guard_run.py",
    "transcribe.py": "raw/edit-test/transcribe.py",
}


@pytest.mark.parametrize("name", LAB)
def test_setup_copy_matches_lab_script(name: str) -> None:
    live = ROOT / LAB[name]
    if not live.exists():
        pytest.skip("no voice lab on this PC")
    assert (ROOT / "scripts/pc/voice-lab" / name).read_bytes() == live.read_bytes()
