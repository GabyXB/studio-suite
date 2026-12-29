"""ffmpeg's AAC encoder can loop forever on some sounds; the builder must not hang with it."""
import importlib.util
import subprocess
from pathlib import Path
from typing import Any

SCRIPTS = Path(__file__).parents[1] / '.claude' / 'skills' / 'video-common' / 'scripts'


def builder() -> Any:
    path = SCRIPTS / 'film_builder.py'
    spec = importlib.util.spec_from_file_location('film_builder_encode', path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_stuck_encoder_is_retried_with_the_fast_coder(monkeypatch: Any) -> None:
    module = builder()
    calls: list[list[str]] = []

    def run(cmd: list[str], **kwargs: Any) -> None:
        calls.append(cmd)
        assert kwargs['timeout'] > 0
        if '-aac_coder' not in cmd:
            raise subprocess.TimeoutExpired(cmd, kwargs['timeout'])

    monkeypatch.setattr(module.subprocess, 'run', run)
    module.encode_aac(['-i', 'in.wav'], Path('out.m4a'))
    assert len(calls) == 2
    assert calls[1][-3:] == ['-aac_coder', 'fast', 'out.m4a']


def test_healthy_encoder_runs_once(monkeypatch: Any) -> None:
    module = builder()
    calls: list[list[str]] = []
    monkeypatch.setattr(module.subprocess, 'run', lambda cmd, **kwargs: calls.append(cmd))
    module.encode_aac(['-i', 'in.wav'], Path('out.m4a'))
    assert len(calls) == 1 and '-aac_coder' not in calls[0]
