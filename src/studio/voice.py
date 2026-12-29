"""One wav and one list of word timings per spoken line. Both are cached by content."""

import hashlib
import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
import soundfile as sf

from . import kit
from .story import Character

SR = 24000
Samples = npt.NDArray[np.float32]


@dataclass
class Spoken:
    samples: Samples
    words: list[dict[str, Any]]  # {"w", "s", "e"}, seconds from the start of the line

    @property
    def seconds(self) -> float:
        return len(self.samples) / SR


@cache
def _kokoro() -> Any:
    from kokoro_onnx import Kokoro

    models = kit.KIT / "models"
    return Kokoro(str(models / "kokoro-v1.0.onnx"), str(models / "voices-v1.0.bin"))


def trim(samples: Samples, threshold: float = 0.01) -> Samples:
    loud = np.flatnonzero(np.abs(samples) > threshold)
    if not len(loud):
        raise ValueError("the voice came out silent")
    return samples[max(0, loud[0] - int(0.02 * SR)) : loud[-1] + int(0.05 * SR)]


def speak(text: str, who: Character, folder: Path) -> Spoken:
    key = hashlib.sha256(f"{who.voice}|{who.speed}|{text}".encode()).hexdigest()[:16]
    wav, timing = folder / f"{key}.wav", folder / f"{key}.json"
    if not timing.exists():
        folder.mkdir(parents=True, exist_ok=True)
        raw, sr = _kokoro().create(text, voice=who.voice, speed=who.speed, lang="en-us")
        if sr != SR:
            raise ValueError(f"unexpected sample rate {sr}")
        sf.write(wav, trim(np.asarray(raw, dtype=np.float32)), SR)
        words = kit.module("words").timings(str(wav), text)
        timing.write_text(json.dumps(words), encoding="utf-8")
    samples, _ = sf.read(wav, dtype="float32")
    return Spoken(samples, json.loads(timing.read_text(encoding="utf-8")))
