"""The shared kit of claude-animation-skills: voice models, word timings, HyperFrames renderer."""

import importlib.util
import os
from pathlib import Path
from typing import Any

KIT = Path(os.environ.get("STUDIO_KIT", Path.home() / "claude-animation-skills" / "kit"))


def module(name: str) -> Any:
    path = KIT / f"{name}.py"
    if not path.exists():
        raise SystemExit(f"{path} not found: set STUDIO_KIT to the kit folder")
    spec = importlib.util.spec_from_file_location(f"kit_{name}", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
