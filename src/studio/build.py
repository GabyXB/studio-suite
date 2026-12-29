"""story.json -> voice -> one clip per shot -> final.mp4"""

import hashlib
import json
import shutil
import subprocess
from importlib.resources import files
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from . import kit
from .story import Story, load
from .timeline import TimedShot, time_shot
from .voice import SR, Spoken, speak


def template() -> str:
    engine = files("studio") / "engine"
    page = engine.joinpath("roblox_kit.html").read_text(encoding="utf-8")
    scene = engine.joinpath("roblox_scene.js").read_text(encoding="utf-8")
    return f"{page}\n{scene}\n</script>\n</div>\n</body></html>\n"


def shot_spec(story: Story, timed: TimedShot) -> dict[str, Any]:
    spec = timed.shot.model_dump(exclude={"lines", "hold"})
    for member in spec["cast"]:
        member["look"] = story.characters[member["who"]].look
    return {**spec, "words": timed.words}


def render_shot(spec: dict[str, Any], seconds: float, folder: Path) -> Path:
    """Renders one clip, unless the same shot was rendered before."""
    page = template()
    key = hashlib.sha256(json.dumps([page, spec, seconds]).encode()).hexdigest()
    out, stamp = folder / f"{spec['id']}.mp4", folder / f"{spec['id']}.key"
    if out.exists() and stamp.exists() and stamp.read_text() == key:
        print(f"{out.name}: unchanged")
        return out
    folder.mkdir(parents=True, exist_ok=True)
    stamp.unlink(missing_ok=True)
    source = folder / "page.html"
    source.write_text(page, encoding="utf-8")
    anim, work = kit.module("anim"), folder / ".work" / spec["id"]
    anim.prepare(source, spec, seconds, work, three=True)
    anim.render(work, out)
    shutil.rmtree(work)
    stamp.write_text(key)
    return out


def mix(timed: list[TimedShot], voices: list[list[Spoken]], out: Path) -> None:
    track = np.zeros(round(sum(s.seconds for s in timed) * SR), dtype=np.float32)
    shot_start = 0.0
    for shot, spoken in zip(timed, voices, strict=True):
        for start, voice in zip(shot.starts, spoken, strict=True):
            a = round((shot_start + start) * SR)
            track[a : a + len(voice.samples)] += voice.samples
        shot_start += shot.seconds
    sf.write(out, track, SR)


def join(clips: list[Path], audio: Path, out: Path) -> None:
    listing = audio.with_name("clips.txt")
    listing.write_text("".join(f"file '{c.resolve().as_posix()}'\n" for c in clips), "utf-8")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing)]
    cmd += ["-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:v", "copy"]
    cmd += ["-af", "loudnorm=I=-14:TP=-1.5", "-ar", "48000", "-c:a", "aac", "-b:a", "192k"]
    subprocess.run([*cmd, "-movflags", "+faststart", str(out)], check=True)


def build(folder: Path) -> tuple[Path, float]:
    """Returns the video and the length it should have, in seconds."""
    story, work = load(folder), folder / "build"
    voices = [
        [speak(x.text, story.characters[x.who], work / "voice") for x in shot.lines]
        for shot in story.shots
    ]
    timed = [time_shot(s, v) for s, v in zip(story.shots, voices, strict=True)]
    clips = [render_shot(shot_spec(story, t), t.seconds, work / "shots") for t in timed]
    mix(timed, voices, work / "voice.wav")
    out = folder / "final.mp4"
    join(clips, work / "voice.wav", out)
    return out, sum(t.seconds for t in timed)


def problems(video: Path, seconds: float) -> list[str]:
    """What is wrong with a finished video; empty when it is fine."""
    cmd = ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(video)]
    probe = subprocess.run(cmd, check=True, capture_output=True, text=True)
    streams = {s["codec_type"]: s for s in json.loads(probe.stdout)["streams"]}
    found = []
    v, a = streams.get("video"), streams.get("audio")
    if not v or (v["width"], v["height"]) != (1080, 1920):
        found.append("the picture is not 1080x1920")
    if not a:
        found.append("there is no sound")
    for name, s in streams.items():
        if abs(float(s["duration"]) - seconds) > 0.15:
            found.append(f"{name} lasts {s['duration']} s, expected {seconds:.2f} s")
    return found
