"""The other styles of /video-edit: "style" in edit.json picks one; without it the edit is the poster look.

This module says which page layout an id means, gets the pictures that the page needs, and holds the
rules of each style. The page is assets/styles.html. Used by edit.py; nothing here is run by itself."""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np

# id -> (layout of styles.html, variant)
STYLES = {
    "M2": ("quiet", ""),
    "M3": ("side", ""),
    "M5": ("tour", ""),
    "v01": ("depth", "calm"),
    "v15": ("depth", "mixed"),
    "v17": ("depth", "chat"),
    "v09": ("compare", "raw"),
    "v16": ("compare", "raw"),
    "v13": ("demo", "pip"),
    "v14": ("demo", "list"),
}
POSTER = ("", "afis", "v11", "v20", "v22", "v36")      # these are the poster look itself
GRADES = ("warm", "cool", "mono", "none")
IMAGES = (".jpg", ".jpeg", ".png", ".webp")
FPS = 30


def chosen(edit):
    """The id of a style that styles.html draws, or "" for the poster look."""
    name = edit.get("style") or ""
    if name in POSTER:
        return ""
    if name not in STYLES:
        raise SystemExit(f'unknown style "{name}". Known: {", ".join([*STYLES, *POSTER[1:]])}')
    return name


def extra(edit):
    """What film.json carries for these styles, beside the scenes."""
    name = chosen(edit)
    layout, variant = STYLES[name]
    grade = edit.get("grade", "warm" if layout == "quiet" else "none")
    if grade not in GRADES:
        raise SystemExit(f'unknown grade "{grade}". Known: {", ".join(GRADES)}')
    return {"style": name, "layout": layout, "variant": variant, "grade": grade,
            **{k: edit[k] for k in ("title", "list", "panel_title", "chat", "cta", "place", "credit") if k in edit}}


def media_of(scene):
    """The other picture of a scene: ("image", path, 0), ("clip", path, start second) or None."""
    m = scene.get("media")
    if not m:
        return None
    path, start = (m, 0) if isinstance(m, str) else (m["file"], m.get("from", 0))
    return ("image" if Path(path).suffix.lower() in IMAGES else "clip"), path, start


def cut_out_needed(data, scene):
    return data["layout"] == "depth" or bool(scene.get("backdrop"))


def source_second(segments, speech, n):
    """output frame -> second of the source clip; after the last word the footage runs on."""
    at = 0
    for a, b, *_ in segments:
        k = round((b - a) * FPS)
        if n < at + k:
            return a + (n - at) / FPS
        at += k
    return segments[-1][1] + (n - speech) / FPS


def runs(frames):
    """[3, 4, 5, 9] -> [(3, 3), (9, 1)]: ffmpeg seeks once for each run."""
    out = []
    for n in sorted(set(frames)):
        if out and n == out[-1][0] + out[-1][1]:
            out[-1] = (out[-1][0], out[-1][1] + 1)
        else:
            out.append((n, 1))
    return out


def size_of(source):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:stream_side_data=rotation",
                          "-of", "json", str(source)], check=True, capture_output=True, text=True).stdout
    st = json.loads(out)["streams"][0]
    w, h = st["width"], st["height"]
    if abs(int(next((d["rotation"] for d in st.get("side_data_list", []) if "rotation" in d), 0))) == 90:
        w, h = h, w
    k = min(1, 1920 / max(w, h))
    return int(w * k) // 2 * 2, int(h * k) // 2 * 2


def pictures(film, data, frames, reader, model):
    """build/f: the footage, one file per output frame; build/c: the person with alpha; build/m: other pictures."""
    import cv2
    edit, build = film.edit, film.build
    stamp = json.dumps([edit["source"], edit["segments"], edit.get("end"), data["layout"],
                        [[s["f"], s["to"], s.get("media"), s.get("backdrop")] for s in data["scenes"]]])
    old = build / "looks.txt"
    if not (old.exists() and old.read_text(encoding="utf-8") == stamp):
        for d in ("f", "c", "m"):
            shutil.rmtree(build / d, ignore_errors=True)
        old.write_text(stamp, encoding="utf-8")
    for d in ("f", "c", "m"):
        (build / d).mkdir(exist_ok=True)

    def save(path, rgb, alpha=None):
        img = rgb[..., ::-1]
        if alpha is not None:
            img = np.dstack([img, (np.clip(alpha * 2 - .5, 0, 1) * 255).astype(np.uint8)])
        cv2.imwrite(str(path), img, [cv2.IMWRITE_JPEG_QUALITY if path.suffix == ".jpg" else cv2.IMWRITE_WEBP_QUALITY, 90])

    source = edit["source"]
    w, h = size_of(source)
    scale = f",scale={w}:{h}"
    want = [n for n in frames if not (build / "f" / f"{n:05}.jpg").exists()]
    for first, count in runs(want):
        # a run never crosses a cut: the source second jumps there
        n = first
        while n < first + count:
            k = 1
            while n + k < first + count and abs(source_second(edit["segments"], data["speech"], n + k) - source_second(edit["segments"], data["speech"], n) - k / FPS) < .5 / FPS:
                k += 1
            for i, frame in enumerate(reader(source, source_second(edit["segments"], data["speech"], n), k, w, h, scale)):
                save(build / "f" / f"{n + i:05}.jpg", frame)
            n += k

    cut = [n for n in frames if any(s["f"] <= n < s["to"] and cut_out_needed(data, s) for s in data["scenes"])
           and not (build / "c" / f"{n:05}.webp").exists()]
    if cut:
        import onnxruntime as ort
        net = ort.InferenceSession(str(model), providers=[p for p in ("CUDAExecutionProvider", "CPUExecutionProvider") if p in ort.get_available_providers()])
        ratio = np.array([min(1, 672 / max(w, h))], np.float32)
        for first, count in runs(cut):
            rec = [np.zeros((1, 1, 1, 1), np.float32)] * 4
            lead = min(12, first)                                             # the model needs a few frames to settle
            for i in range(lead + count):
                n = first - lead + i
                frame = next(iter(reader(source, source_second(edit["segments"], data["speech"], n), 1, w, h, scale)))
                feed = {"src": frame.transpose(2, 0, 1)[None].astype(np.float32) / 255, "downsample_ratio": ratio,
                        **{f"r{k + 1}i": r for k, r in enumerate(rec)}}
                _, alpha, *rec = net.run(None, feed)
                if i >= lead:
                    save(build / "c" / f"{n:05}.webp", frame, alpha[0, 0])
            print(f"cut-out: {first + count}/{data['total']}", flush=True)

    for i, s in enumerate(data["scenes"]):
        m = media_of(s)
        if not m:
            continue
        kind, path, start = m
        if not Path(path).exists():
            raise SystemExit(f"scene {i + 1}: {path} is missing")
        if kind == "image":
            shutil.copyfile(path, build / "m" / f"{i}{Path(path).suffix.lower()}")
            continue
        want = [n for n in frames if s["f"] <= n < s["to"] and not (build / "m" / f"{i}_{n:05}.jpg").exists()]
        if not want:
            continue
        end = s["media"].get("to") if isinstance(s["media"], dict) else None
        at = {n: clip_frame(n - s["f"], s["to"] - s["f"], start, end) for n in want}
        mw, mh = size_of(path)
        need = max(at.values())
        for k, frame in enumerate(reader(path, start, need + 1, mw, mh, f",scale={mw}:{mh}")):
            for n in [n for n, j in at.items() if j == k]:
                save(build / "m" / f"{i}_{n:05}.jpg", frame)


def clip_frame(n, length, start, end):
    """Which frame of a clip shows at frame n of a scene. With "to", the clip never leaves its shot:
    it is slowed to fit (not under half speed), then its last frame is held."""
    if end is None:
        return n
    have = max(1, int((end - start) * FPS))
    return min(have - 1, int(n * max(.5, min(1, have / length))))


def picks(data, settled):
    """Stills: the end of every scene, its middle and its start."""
    out = set(settled)
    for s in data["scenes"]:
        out |= {(s["f"] + s["to"]) // 2, min(s["to"] - 1, s["f"] + 20)}
    return sorted(out)


def rules(data):
    """What each style promises, checked from the plan alone."""
    bad, layout, scenes = [], data["layout"], data["scenes"]
    if layout == "quiet":
        on = 0
        for s in scenes:
            words = [w[0] for i in s["items"] for w in i.get("words", [])] + [i["f"] for i in s["items"] if "words" not in i]
            on += s["to"] - min(words) if words else 0
            if s["to"] - s["f"] < 2.5 * FPS:
                bad.append(f"at {s['f'] / FPS:.1f} s: a shot under 2.5 s is not calm")
        if on > .5 * data["total"]:
            bad.append(f"text on screen {on / data['total']:.0%} of the time (at most 50%)")
    if layout == "side":
        seen = None
        for n, s in enumerate(scenes):
            secs, now = (s["to"] - s["f"]) / FPS, json.dumps([s.get("media"), s.get("card")])
            if not (s.get("media") or s.get("card")):
                bad.append(f"scene {n + 1}: no picture beside the presenter (media or card)")
            elif now == seen:
                bad.append(f"scene {n + 1}: the same picture as before")
            if secs > 6.05 or (secs < 3.95 and n < len(scenes) - 1):
                bad.append(f"scene {n + 1}: {secs:.1f} s; a new picture comes every 4-6 s")
            seen = now
    if layout == "tour":
        for n, s in enumerate(scenes):
            if not s.get("label"):
                continue                                                  # an opening or closing view
            if not s.get("point"):
                bad.append(f"scene {n + 1}: the detail has a label but no point")
            if s["to"] - s["f"] < 3 * FPS:
                bad.append(f"scene {n + 1}: under 3 s, too short to look at a detail")
        if not any(s.get("label") for s in scenes):
            bad.append("no scene names a detail (label, point)")
    if data.get("variant") == "list":
        rows = data.get("list") or []
        if not 2 <= len(rows) <= 9:
            bad.append("\"list\" needs 2 to 9 rows")
        for n, s in enumerate(scenes):
            if not 0 <= s.get("row", 0) < max(1, len(rows)):
                bad.append(f"scene {n + 1}: row {s.get('row')} is not in the list")
    return bad


def draft_scenes(edit, spoken):
    """A plain start: one scene per 4-6 s of speech, its words as captions. Pictures and labels are written after."""
    layout, variant = STYLES[chosen(edit)]
    groups, now = [], []
    for i, w in enumerate(spoken):
        now.append(w)
        long = w[1] - now[0][0]
        if i == len(spoken) - 1 or long >= 5.2 or (long >= 4 and w[2][-1] in ".,?!"):
            groups.append(now)
            now = []
    scenes = []
    for n, g in enumerate(groups):
        items = [{"kind": "line", "say": " ".join(w[2].strip(".,!?;:") for w in g)}]
        if layout == "quiet":
            items = items if n % 3 == 0 else []                            # little text
        s = {"from": g[0][0] if n else edit["segments"][0][0], "items": items}
        if layout == "tour":
            s.update(label="", explain="", point=[.5, .5])
        if layout == "side":
            s["card"] = {"big": "", "text": ""}
        if variant == "list":
            s["row"] = n
        scenes.append(s)
    return scenes
