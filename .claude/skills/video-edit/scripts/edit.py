"""edit.py <step> videos/<slug> [...] : turns a filmed talking clip into a poster-style vertical edit.

  words   writes words.json (what is said, with times)          needs faster-whisper
  cuts    proposes segments: no pauses, no repeated starts       writes cuts.md, and edit.json if there is none
  draft   writes first scenes in edit.json from the kept words   only when it has no scenes
  plan    resolves edit.json into build/film.json                stops on a word that is not said
  prep    cuts the person out, prints the extra footage          needs the matte model; slow, run once per cut list
  stills  [seconds,...]  build/stills.jpg, one per scene and per big word by default
  video   build/picture.mp4, then sound                          the only long render
  sound   mix only: voice, music, one sound per hit -> final.mp4
  check   measures final.mp4 against the targets                 exit code 1 when one fails

"style" in edit.json picks another look (looks.py, assets/styles.html); without it, the poster look.
For those styles prep is not needed: stills and video take the pictures they use.

Run from the project root. All times in edit.json are seconds of the SOURCE clip."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import looks  # noqa: E402

STYLE_PAGE = HERE.parent / "assets" / "styles.html"
PAGE = HERE.parent / "assets" / "poster.html"
COMMON = HERE.parents[1] / "video-common" / "scripts"
MODEL = Path("analysis/editing/models/rvm_resnet50_fp32.onnx")
WHISPER = Path("analysis/editing/models/turbo-int8")
FPS, SR = 30, 48000
HEAD = 295                      # head width in pixels at man scale 1; every speaker is brought to it
FILLER = {"um", "uh", "erm", "er", "hmm", "ăă", "îî", "ăăă", "îîî", "mmm"}
SAFE = (54, 200, 1026, 1650)    # nothing that must be read outside this box: TikTok, Reels and Shorts cover the bottom 300-320 px

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def write(p, data):
    """One list item per line where it is short: easy to read and to edit by hand."""
    text = json.dumps(data, ensure_ascii=False, indent=1)
    text = re.sub(r"\[\s*([^\[\]{}]{1,160}?)\s*\]", lambda m: "[" + re.sub(r"\s*\n\s*", " ", m[1]) + "]", text)
    Path(p).write_text(text + "\n", encoding="utf-8")


def run(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def pcm(source, rate, flt="anull"):
    cmd = ["ffmpeg", "-v", "error", "-i", source, "-af", flt, "-ac", "1", "-ar", rate, "-f", "f32le", "-"]
    return np.frombuffer(run(cmd, capture_output=True).stdout, np.float32)


def key(word):
    return re.sub(r"[^\w%]", "", word.lower().replace("’", "'"))


class Film:
    def __init__(self, folder):
        self.dir = Path(folder)
        self.build = self.dir / "build"
        self.build.mkdir(parents=True, exist_ok=True)
        self.file = self.dir / "edit.json"

    @property
    def edit(self):
        if not self.file.exists():
            sys.exit(f"{self.file} is missing. Start with: cuts {self.dir} <clip>")
        return read(self.file)

    @property
    def words(self):
        p = self.dir / "words.json"
        return read(p) if p.exists() else sys.exit(f"{p} is missing. Start with: words {self.dir} <clip>")


# ---------------------------------------------------------------- what is said
def snap(words, source):
    """Whisper stretches words over pauses. A word starts at the first loud moment inside it and ends at the last."""
    joined = []
    for w in words:                                                                    # "400" + ",000" is one word
        if joined and re.match(r"[,.%]\d|%", w[2]):
            joined[-1] = [joined[-1][0], w[1], joined[-1][2] + w[2], *w[3:]]
        else:
            joined.append(list(w))
    words = joined
    a = pcm(source, 16000)
    n = 320                                                                           # 20 ms
    db = 20 * np.log10(np.sqrt((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-6)
    floor = np.percentile(db, 10)
    loud = db > floor + (np.percentile(db, 90) - floor) * .38
    out = []
    for s, e, text, *p in words:
        i, j = int(s * 50), max(int(s * 50) + 1, int(np.ceil(e * 50)))
        on = np.flatnonzero(loud[i:j])
        if len(on):
            holes = np.flatnonzero(np.diff(on) > 15)                                  # over .3 s of silence inside one word:
            if len(holes) and len(on) - holes[-1] > 5:                                # the word is what comes after it
                on = on[holes[-1] + 1:]
            s, e = max(s, (i + on[0]) / 50), min(e, (i + on[-1] + 1) / 50)
        out.append([round(s, 2), round(e, 2), text, *p])
    return out, loud


def words(film, args):
    source = args[0] if args else film.edit["source"]
    from faster_whisper import WhisperModel
    e = read(film.file) if film.file.exists() else {}
    model = WhisperModel(str(WHISPER) if WHISPER.exists() else "small", device="cpu", compute_type="int8")
    segs, info = model.transcribe(pcm(source, 16000), word_timestamps=True, vad_filter=True,
                                  condition_on_previous_text=False, language=args[1] if len(args) > 1 else e.get("language"))
    found = [[round(float(w.start), 2), round(float(w.end), 2), w.word.strip(), round(float(w.probability), 2)]
             for s in segs for w in s.words]
    found, _ = snap(found, source)
    (film.dir / "words.json").write_text("[\n" + ",\n".join(json.dumps(w, ensure_ascii=False) for w in found) + "\n]\n", encoding="utf-8")
    write(film.file, {**e, "source": str(source).replace("\\", "/"), "language": info.language})
    print(len(found), "words, language:", info.language, "(wrong? add it after the clip: en, ro)")


def cuts(film, args):
    """Keeps sentences, drops pauses over .3 s, fillers and starts that are said again right after."""
    source = args[0] if args else film.edit["source"]
    spoken, _ = snap(film.words, source)
    drop, why = set(), {}
    for i, w in enumerate(spoken):
        if key(w[2]) in FILLER:
            drop.add(i)
            why[i] = "umplutură"
    for size in range(6, 0, -1):                                 # "we need to, um, we need to do" keeps the second one
        said = [i for i in range(len(spoken)) if i not in drop]
        for n in range(len(said) - 2 * size + 1):
            one, two = said[n:n + size], said[n + size:n + 2 * size]
            same = [key(spoken[k][2]) for k in one] == [key(spoken[k][2]) for k in two]
            if same and not drop & {*one, *two} and (size > 1 or spoken[two[0]][0] - spoken[one[0]][1] > .15):
                drop.update(one)
                why.update({k: "repetat" for k in one})
    keep, group = [], []
    for i, w in enumerate(spoken):
        gap = group and (i - 1 in drop or w[0] - spoken[group[-1]][1] > .3)
        if i in drop or gap:
            if group:
                keep.append(group)
            group = []
        if i not in drop:
            group.append(i)
    if group:
        keep.append(group)
    segs = [[round(max(0, spoken[g[0]][0] - .06), 2), round(spoken[g[-1]][1] + .1, 2)] for g in keep]
    for a, b in zip(segs, segs[1:], strict=False):               # breathing room never reaches into the next words
        a[1] = min(a[1], b[0])
    total, full = sum(b - a for a, b in segs), spoken[-1][1] - spoken[0][0]
    md = ["# Tăieturi propuse", "", f"{full:.1f} s vorbite, rămân {total:.1f} s în {len(segs)} bucăți. Șterge din `edit.json` bucățile de care nu ai nevoie.", "",
          "| # | sursă (s) | durată | text |", "|---|---|---|---|"]
    md += [f"| {n} | {a:.2f}-{b:.2f} | {b - a:.1f} | {' '.join(spoken[i][2] for i in g)} |" for n, ((a, b), g) in enumerate(zip(segs, keep, strict=True), 1)]
    if why:
        md += ["", "## Scoase", ""] + [f"- {spoken[i][0]:.2f}: „{spoken[i][2]}” ({r})" for i, r in sorted(why.items())]
    (film.dir / "cuts.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    old = read(film.file) if film.file.exists() else {}
    if not old.get("segments"):                                  # never over a list somebody has already chosen from
        write(film.file, {"source": str(source).replace("\\", "/"), "credit": "", "end": 2.0,
                          "tune": {"seed": 7, "bpm": 92, "key": 43, "lead": "pluck"}, "scenes": [], **old, "segments": segs})
    print(f"{len(segs)} segments, {total:.1f} of {full:.1f} s -> {film.dir / 'cuts.md'}")


# ---------------------------------------------------------------- edit.json -> frames
class Clock:
    def __init__(self, edit):
        self.segs, n = [], 0
        for a, b, *_ in edit["segments"]:
            k = round((b - a) * FPS)
            self.segs.append((a, b, n, k))
            n += k
        self.speech, self.total = n, n + round(edit.get("end", 0) * FPS)

    def at(self, t):
        """source second -> output frame; a moment that was cut out moves to the next kept one"""
        for a, b, f, k in self.segs:
            if t < a - 1e-6:
                return f
            if t < b - 1e-6:
                return f + min(k - 1, round((t - a) * FPS))
        return self.speech


STOP = set("a an the and or but of to in on at for with from is are was were be been i you he she it we they my your our their his her this that these those as so if do did had has have will would can could not just some who "
           "și sau dar de la în pe cu din pentru e este sunt era eu tu el ea noi voi ei o un una al ai ale să se nu că ce cum mai am are au fi asta acest această îl îi le lui".split())


def kept_words(film, edit):
    clock = Clock(edit)
    if not film.words:                                               # footage with nothing said: a silent tour
        return [], clock
    spoken, _ = snap(film.words, edit["source"])
    kept = []
    for w in spoken:
        on = [(min(w[1], b) - max(w[0], a), a) for a, b, *_ in edit["segments"] if min(w[1], b) - max(w[0], a) > min(.08, .5 * (w[1] - w[0]))]
        if len(on) > 1:
            on = on[1:]                                                       # Whisper lets a word begin in the pause before it
        if on and (max(on)[0] >= .5 * (w[1] - w[0]) or w[0] < max(on)[1]):
            kept.append([max(w[0], max(on)[1]), *w[1:]])
    return kept, clock


def draft(film, args):
    """Phrases of 3-6 words; the longest content word of each becomes the big one. A start, not a finished design."""
    edit = film.edit
    if edit.get("scenes"):
        sys.exit("edit.json already has scenes")
    spoken, _ = kept_words(film, edit)
    if looks.chosen(edit):
        edit["scenes"] = looks.draft_scenes(edit, spoken)
        write(film.file, edit)
        print(len(edit["scenes"]), "scenes")
        return
    phrases, now = [], []
    for i, w in enumerate(spoken):
        now.append(w)
        last = i == len(spoken) - 1
        gap = 9 if last else spoken[i + 1][0] - w[1]
        if last or len(now) >= 6 or (len(now) >= 3 and (gap > .22 or w[2][-1] in ".,?!")):
            phrases.append(now)
            now = []
    if len(phrases) > 1 and len(phrases[-1]) < 3:
        tail = phrases.pop()
        phrases[-1] += tail
    worlds, scenes = ["paper", "red", "paper", "ink"], []
    for n, p in enumerate(phrases):
        big = max(range(len(p)), key=lambda i: (key(p[i][2]) not in STOP, len(key(p[i][2]))))
        clean = [w[2].strip(".,!?;:") for w in p]
        before, after = clean[:big], clean[big + 1:]
        world = worlds[n % 4]
        items = []
        if before:
            items.append({"kind": "line", "say": " ".join(before), "x": 540, "y": 300, "size": 84 if len(" ".join(before)) < 22 else 62, "center": True})
        items.append({"kind": "big", "say": clean[big], "y": 350, "h": 280 if len(clean[big]) > 5 else 360})
        if after:
            items.append({"kind": "line", "say": " ".join(after), "x": 540, "y": 1500, "size": 130 if len(" ".join(after)) < 16 else 84, "font": "i", "center": True, "layer": "water" if world == "red" else "front"})
        scenes.append({"from": p[0][0] if n else edit["segments"][0][0], "world": world, "enter": ["cut", "whip", "rise", "cut"][n % 4], "man": [[1.4, 1.3, 1.45, 1.34][n % 4], 540],
                       "mood": ["light", "tense", "light", "joy"][n % 4], "items": items})
    if edit.get("end"):
        scenes.append({"from": "end", "world": "red", "enter": "rise", "man": [1.4, 540], "mood": "joy", "items": [
            {"kind": "text", "text": edit.get("title", "Aici vine îndemnul."), "at": "end+0.3", "y": 420, "size": 120, "font": "i"},
            {"kind": "text", "text": edit.get("credit", ""), "at": "end+0.6", "y": 1600, "size": 27}]})
    edit["scenes"] = scenes
    write(film.file, edit)
    print(len(scenes), "scenes")


def plan(film, args=()):
    """Every phrase in "say" is matched, in order, against the words he really says; items get frames, not guesses."""
    edit = film.edit
    spoken, clock = kept_words(film, edit)
    if not edit.get("scenes"):
        sys.exit("no scenes yet: write them, or run draft")

    def when(v):
        if isinstance(v, str) and v.startswith("end"):
            return clock.speech + round(float(v[3:] or 0) * FPS)
        return clock.at(v)

    starts = [when(s["from"]) for s in edit["scenes"]] + [clock.total]
    if starts != sorted(starts) or len(set(starts)) != len(starts):
        sys.exit(f"scenes are out of order or empty: {starts}")
    if starts[0] != 0:
        sys.exit("the first scene must start at the first kept second")
    used, scenes, errors = set(), [], []
    for n, s in enumerate(edit["scenes"]):
        f0, f1 = starts[n], starts[n + 1]
        inside = [i for i, w in enumerate(spoken) if f0 - 6 <= clock.at(w[0] + .001) < f1]
        items = []
        for it in s.get("items", []):
            it = dict(it)
            if "say" in it:
                want, frames = it["say"].split(), []
                free = [i for i in inside if i not in used]
                for w in want:
                    hit = next((i for i in free if key(spoken[i][2]) == key(w) or key(w) in it.get("as", "").split()), None)
                    if hit is None:
                        errors.append(f"scene {n + 1}: „{w}” is not said here (left: {' '.join(spoken[i][2] for i in free)})")
                        break
                    free = [i for i in free if i > hit]
                    used.add(hit)
                    frames.append(clock.at(spoken[hit][0] + .001))
                if not frames:
                    continue
                it["words"] = [[max(f0, f - 1), w] for f, w in zip(frames, want, strict=False)]
                it.setdefault("text", it["say"])
            if "covers" in it:                                       # words shown by a picture or a number instead
                for w in it["covers"].split():
                    hit = next((i for i in inside if i not in used and key(spoken[i][2]) == key(w)), None)
                    if hit is None:
                        errors.append(f"scene {n + 1}: covers „{w}”, which is not said here")
                    else:
                        used.add(hit)
                        it.setdefault("f", clock.at(spoken[hit][0] + .001))
            it["f"] = when(it["at"]) if "at" in it else it.get("f", it["words"][0][0] if "words" in it else f0)
            it["to"] = when(it["until"]) if "until" in it else f1
            items.append(it)
        one = {**s, "f": f0, "to": f1, "items": items}
        if s.get("water"):
            one["water"] = [[when(t), y] for t, y in s["water"]]
        if s.get("man_moves"):
            one["man_moves"] = [[when(t), a, x] for t, a, x in s["man_moves"]]
        scenes.append(one)
    left = [w[2] for i, w in enumerate(spoken) if i not in used]
    for w in edit.get("unshown", []):                                # heard but left off the screen on purpose
        left = [x for x in left if key(x) != key(w)]
    if errors:
        sys.exit("\n".join(errors))
    look = {"paper": "#efe5d2", "ink": "#1d1a17", "accent": "#c8202f", "cream": "#fffdf6", **edit.get("look", {})}
    box = film.build / "box.json"
    data = {"scenes": scenes, "total": clock.total, "speech": clock.speech, "look": look, "safe": SAFE,
            "person": read(box) if box.exists() else None, "unshown": left, "lang": edit.get("language")}
    if looks.chosen(edit):
        data.update(looks.extra(edit))
    (film.build / "film.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    (film.build / "film.js").write_text("window.FILM = " + json.dumps(data, ensure_ascii=False) + ";", encoding="utf-8")
    print(f"{len(scenes)} scenes, {clock.total / FPS:.1f} s ({clock.total} frames), words not on screen: {' '.join(left) or 'none'}")
    return data


# ---------------------------------------------------------------- the person, and the extra footage
def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)


def reader(source, start, count, w, h, flt=""):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(0, start):.3f}", "-i", str(source), "-frames:v", str(count),
           "-vf", f"fps={FPS}{flt}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    pipe = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    last = None
    for _ in range(count):
        raw = pipe.stdout.read(w * h * 3)
        if len(raw) == w * h * 3:
            last = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
        if last is None:
            sys.exit(f"no picture at {start:.2f} s in {source}")
        yield last
    pipe.stdout.close()
    pipe.wait()


def prep(film, args):
    if looks.chosen(film.edit):                                     # these styles need no separate step: all frames at once
        data = plan(film)
        looks.pictures(film, data, range(data["total"]), reader, MODEL)
        return
    import cv2
    import onnxruntime as ort
    edit, data = film.edit, plan(film)
    clock, source = Clock(edit), edit["source"]
    probe = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:stream_side_data=rotation",
                 "-of", "json", source], capture_output=True, text=True).stdout
    st = json.loads(probe)["streams"][0]
    W, H = st["width"], st["height"]
    if abs(int(next((d["rotation"] for d in st.get("side_data_list", []) if "rotation" in d), 0))) == 90:
        W, H = H, W
    have = ort.get_available_providers()
    if "CUDAExecutionProvider" in have and os.name == "nt":                            # the CUDA DLLs live in the venv
        for d in (Path(sys.prefix) / "Lib" / "site-packages" / "nvidia").glob("*/bin"):
            os.add_dll_directory(str(d))
            os.environ["PATH"] = str(d) + os.pathsep + os.environ["PATH"]
    net = ort.InferenceSession(str(MODEL), providers=[p for p in ("CUDAExecutionProvider", "CPUExecutionProvider") if p in have])
    ratio = np.array([min(1, 672 / max(W, H))], np.float32)

    def mattes(start, count, lead=12):
        lead = min(lead, int(start * FPS))
        rec = [np.zeros((1, 1, 1, 1), np.float32)] * 4
        for i, frame in enumerate(reader(source, start - lead / FPS, count + lead, W, H)):
            feed = {"src": frame.transpose(2, 0, 1)[None].astype(np.float32) / 255, "downsample_ratio": ratio,
                    **{f"r{k + 1}i": r for k, r in enumerate(rec)}}
            _, alpha, *rec = net.run(None, feed)
            if i >= lead:
                yield frame, alpha[0, 0]

    shown = [any(s["f"] <= f < s["to"] and s.get("man") for s in data["scenes"]) for f in range(clock.total)]
    parts = [(a, f, k) for a, _, f, k in clock.segs] + ([(edit["segments"][-1][1], clock.speech, clock.total - clock.speech)] if clock.total > clock.speech else [])
    stamp = json.dumps([str(source), edit["segments"], edit.get("end"), shown, edit.get("person")])
    old = film.build / "prep.txt"
    todo = [p for p in parts if any(shown[p[1]:p[1] + p[2]])]
    if not todo:
        sys.exit("no scene shows the person")
    if not (old.exists() and old.read_text(encoding="utf-8") == stamp):
        for d in ("p", "s"):
            (film.build / d).mkdir(exist_ok=True)
        person = edit.get("person")
        if not person:                                                                 # where he stands: five looks at each part
            masks = []
            for a, _, k in todo:
                masks += [al > .5 for i, (_, al) in enumerate(mattes(a, min(k, 13))) if i % 6 == 0]
            seen = np.mean(masks, 0) > .15
            ys, xs = np.flatnonzero(seen.sum(1) > W * .01), np.flatnonzero(seen.sum(0) > H * .01)
            pad = int(H * .03)
            box = [int(max(0, xs[0] - pad)), int(max(0, ys[0] - 2 * pad)), int(min(W, xs[-1] + pad)), int(min(H, ys[-1] + pad))]
            wide = seen.sum(1)[ys[0]:]
            neck = max(1, int(np.argmax(wide > np.median(wide[len(wide) // 2:]) * .75)))     # the shoulders start here
            head = seen[ys[0]:ys[0] + max(8, int(neck * .8))]
            hx = np.flatnonzero(head.any(0))
            person = {"box": box, "head": int((hx[0] + hx[-1]) / 2), "head_w": int(np.percentile(head.sum(1), 90)), "top": int(ys[0]), "neck": int(ys[0] + neck)}
        x0, y0, x1, y1 = person["box"]
        person["unit"] = round(HEAD / person["head_w"], 4)
        edge = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(13 / person["unit"])) | 1,) * 2)
        ink = [int(v) for v in rgb(data["look"]["ink"])][::-1]
        body0, body1 = person["neck"], person["neck"] + (y1 - person["neck"]) * .4
        shade = np.clip((np.arange(y0, y1) - body0) / max(1, body1 - body0), 0, 1)[:, None] * edit.get("jacket", .82)

        def save(n, frame, alpha):
            a = np.clip(alpha[y0:y1, x0:x1] * 2.6 - .9, 0, 1)
            solid = (a > .5).astype(np.uint8)
            _, lab = cv2.connectedComponents(1 - solid)                                # gaps between arm and body show the place
            outside = np.isin(lab, np.unique(np.r_[lab[0][solid[0] == 0], lab[:, 0][solid[:, 0] == 0], lab[:, -1][solid[:, -1] == 0]]))
            hole = (solid == 0) & ~outside
            a = np.where(hole, 1, a).astype(np.float32)
            a = np.maximum(a, cv2.erode((a > .5).astype(np.float32), edge))            # no pinholes inside the body
            grey = cv2.cvtColor(frame[y0:y1, x0:x1], cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
            grey = np.where(hole, .03, np.clip((grey - .5) * 1.34 + .55, 0, 1) * (1 - shade))
            paper = cv2.GaussianBlur(cv2.dilate((a > .5).astype(np.float32), edge), (0, 0), 1.1)
            body = np.where(paper > 0, grey * a + .985 * (1 - a), .985)
            cut = (np.dstack([body * .965, body * .99, body, paper]) * 255).astype(np.uint8)
            cv2.imwrite(str(film.build / "p" / f"{n:05}.webp"), cut, [cv2.IMWRITE_WEBP_QUALITY, 88])
            flat = np.dstack([np.full((*a.shape, 3), ink, np.uint8), (a * 255).astype(np.uint8)])
            cv2.imwrite(str(film.build / "s" / f"{n:05}.webp"), flat, [cv2.IMWRITE_WEBP_QUALITY, 80])

        with ThreadPoolExecutor(4) as pool:
            jobs = []
            for a, f, k in todo:
                for i, (frame, alpha) in enumerate(mattes(a, k)):
                    if shown[f + i]:
                        jobs.append(pool.submit(save, f + i, frame, alpha))
                        if len(jobs) > 8:
                            jobs.pop(0).result()
                print(f"person: {f + k}/{clock.total}", flush=True)
            for j in jobs:
                j.result()
        (film.build / "box.json").write_text(json.dumps(person), encoding="utf-8")
        old.write_text(stamp, encoding="utf-8")
    yy, xx = np.mgrid[0:1920, 0:1080].astype(np.float32)                               # printed dots: they hide a small, soft clip
    u, v = (xx + yy) * .5 ** .5, (xx - yy) * .5 ** .5
    screen = (np.cos(u * 2 * np.pi / 11) + np.cos(v * 2 * np.pi / 11)) / 4 + .5
    (film.build / "b").mkdir(exist_ok=True)
    for s in data["scenes"]:
        r = s.get("footage")
        if not r:
            continue
        k, speed = s["to"] - s["f"], r.get("speed", 1)
        src = r.get("source", source)
        w = int(H * 9 / 16) // 2 * 2
        flt = f",crop={w}:{H}:{r['crop']}:0,scale=1080:1920:flags=lanczos"
        dark, light = rgb(data["look"]["ink"]), rgb(data["look"][{"red": "accent"}.get(r.get("tone"), "paper")])

        gain, lift = r.get("gain", 1.25), r.get("lift", .56)

        def dots(n, frame, dark=dark, light=light, gain=gain, lift=lift):
            g = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
            g = np.clip((cv2.GaussianBlur(g, (0, 0), 1.6) - .5) * gain + lift, 0, 1)
            q = np.clip((g - screen * .86 - .07) * 5 + .5, 0, 1) * .8 + g * .2
            cv2.imwrite(str(film.build / "b" / f"{n:05}.jpg"), (dark + (light - dark) * q[..., None])[..., ::-1].astype(np.uint8), [1, 90])

        with ThreadPoolExecutor(4) as pool:
            need = int(np.ceil(k * speed))
            stack = list(reader(src, r["from"], need, 1080, 1920, flt)) if speed != 1 else None
            frames = (stack[min(need - 1, int(i * speed))] for i in range(k)) if stack else reader(src, r["from"], k, 1080, 1920, flt)
            jobs = []
            for i, fr in enumerate(frames):
                jobs.append(pool.submit(dots, s["f"] + i, fr))
                if len(jobs) > 8:
                    jobs.pop(0).result()
            for j in jobs:
                j.result()
    plan(film)


# ---------------------------------------------------------------- pictures
def one_at_a_time():
    """The same lock file as film_builder.py, which needs another Python: one film renders at a time on this computer."""
    f = open(Path(tempfile.gettempdir()) / "video-packages-render.lock", "a+")
    if os.name == "nt":
        import msvcrt
        while True:
            try:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                time.sleep(2)
    return f


def shoot(film, *args, page=None):
    kit = Path(os.environ.get("STUDIO_KIT", Path.home() / "claude-animation-skills" / "kit"))
    env = {"NODE_PATH": str(kit / "node_modules"), **os.environ}
    r = subprocess.run(["node", str(HERE / "shoot.cjs"), str(page or (STYLE_PAGE if looks.chosen(film.edit) else PAGE)), str(film.build), *map(str, args)], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(r.stderr[-3000:] or "the page failed")
    return r.stdout


def settled(data):
    """One frame per scene end and one just after each big word has landed."""
    picks = set()
    for s, after in zip(data["scenes"], [*data["scenes"][1:], {}], strict=True):
        calm = max(s["f"] + 1, s["to"] - {"whip": 7, "rise": 16}.get(after.get("enter"), 3))
        picks.add(calm)
        picks |= {min(calm, i["f"] + 9) for i in s["items"] if i["kind"] in ("big", "count", "band")}
    return sorted(picks)


def stills(film, args):
    from PIL import Image, ImageDraw
    data = plan(film)
    frames = [round(float(t) * FPS) for t in args[0].split(",")] if args else settled(data)
    styled = looks.chosen(film.edit)
    if styled:
        frames = frames if args else looks.picks(data, frames)
        frames = [min(data["total"] - 1, max(0, f)) for f in frames]
        looks.pictures(film, data, frames, reader, MODEL)
    out = film.build / "stills"
    shutil.rmtree(out, ignore_errors=True)
    report = json.loads(shoot(film, "stills", ",".join(map(str, frames)), out))
    cols = min(8, len(frames))
    sheet = Image.new("RGB", (cols * 270, -(-len(frames) // cols) * 516), "white")
    for i, f in enumerate(frames):
        im = Image.open(out / f"{i:03}.jpg").resize((270, 480))
        x, y = i % cols * 270, i // cols * 516
        sheet.paste(im, (x, y + 36))
        ImageDraw.Draw(sheet).text((x + 6, y + 4), f"{f / FPS:.2f} s", fill="black", font_size=24)
    sheet.save(film.build / "stills.jpg", quality=88)
    seen = {}
    for r in report:
        for p in r["problems"]:
            seen.setdefault(p, r["frame"] / FPS)
    for p in looks.rules(data) if styled else []:
        seen.setdefault(p, 0)
    (film.build / "stills.json").write_text(json.dumps([f"{t:.2f} s: {p}" for p, t in seen.items()], ensure_ascii=False), encoding="utf-8")
    print(film.build / "stills.jpg", f"({len(frames)} stills)")
    for p, t in seen.items():
        print(f"PROBLEM {t:.2f} s: {p}")


def video(film, args):
    data = plan(film)
    lock = one_at_a_time()
    if looks.chosen(film.edit):
        looks.pictures(film, data, range(data["total"]), reader, MODEL)
    shoot(film, "video", data["total"], film.build / "picture.mp4")
    lock.close()
    sound(film, args)


# ---------------------------------------------------------------- sound
def hits(data):
    """(frame, name, level): each sound belongs to something seen on that frame."""
    out = []
    for n, s in enumerate(data["scenes"]):
        if n and s.get("enter") in ("whip", "rise", "fall"):
            out.append((max(0, s["f"] - 3), "whoosh", .09))
        for t, _ in s.get("water", [])[1:2] if s.get("water_sfx", True) else []:
            out.append((max(0, t - 12), "whoosh", .07))
        for it in s["items"]:
            f, k = it["f"], it["kind"]
            if "sfx" in it:
                if it["sfx"]:
                    out.append((f, it["sfx"], it.get("level", .08)))
            elif k == "big":
                out.append((f, "slam" if it.get("h", 300) >= 220 else "thud", .095))
            elif k == "count":
                out += [(f, "riser", .05), (f + round(it.get("secs", .8) * FPS), "thud", .09)]
            elif k == "band":
                out += [(max(0, f - 2), "swish", .09), (f, "thud", .07)]
            elif k == "bubble":
                out.append((f, "pop", .07))
            elif k == "cloud":
                out.append((f, "shimmer", .07))
            elif k == "tally":
                out += [(f + round(i * .72), "tick", .018) for i in range(0, it["count"], 2)]
            elif k == "crowd":
                out += [(f + i * it.get("step", 3), "pop", .05) for i in range(it.get("count", 5))]
            elif k == "stairs":
                out += [(f + i * 4, "step", .06) for i in range(it.get("count", 5))]
    return sorted(out)


def sound(film, args):
    sys.path.insert(0, str(COMMON))
    import rules
    import sound as S
    import tunes
    edit, data = film.edit, plan(film)
    clock = Clock(edit)
    clean = edit.get("voice_filter", "highpass=f=85,afftdn=nr=10:nf=-42,acompressor=threshold=-30dB:ratio=2.5:attack=8:release=160")
    N = clock.total * SR // FPS
    heard = run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", edit["source"]], capture_output=True, text=True).stdout.strip()
    speech = pcm(edit["source"], SR, clean) if heard else np.zeros(int(edit["segments"][-1][1] * SR) + SR, np.float32)
    voice, fx, fade = np.zeros(N), np.zeros(N), np.linspace(0, 1, int(.018 * SR))
    for a, _, f, k in clock.segs:
        x = speech[int(a * SR):int(a * SR) + k * SR // FPS].astype(float).copy()
        x[:len(fade)] *= fade
        x[-len(fade):] *= fade[::-1]
        voice[f * SR // FPS:][:len(x)] += x
    if np.abs(voice).max() > 0:
        voice *= .13 / np.sqrt((voice[np.abs(voice) > .1 * np.abs(voice).max()] ** 2).mean())

    def to48(x):
        return np.interp(np.arange(int(len(x) * SR / S.SR)) / SR, np.arange(len(x)) / S.SR, x)

    ruled = not rules.old(film.dir) and np.abs(voice).max() > 0  # docs/SUNET.md
    said, found = rules.level(voice, SR) if ruled else 0, hits(data)
    if ruled:
        kept = rules.keep([(f / FPS, level) for f, _, level in found], N / SR)
        found = [x for k, x in enumerate(found) if k in kept]
    for f, name, level in found:
        i = f * SR // FPS
        if i < N:
            x = to48(S.SFX[name]())
            x = rules.at(x, said, rules.FX_DB, SR) if ruled else x * level
            fx[i:i + len(x)] += x[:N - i]
    fx *= 1 - .5 * np.clip(np.convolve(np.abs(voice), np.ones(4800) / 4800, "same") / .05, 0, 1)      # words stay clear under the hits
    shots = [{"id": i, "start": s["f"] / FPS, "tune": s.get("mood", "light"), "dur": (s["to"] - s["f"]) / FPS} for i, s in enumerate(data["scenes"])]
    music = to48(np.asarray(tunes.compose({"tune": edit["tune"]}, shots, clock.total / FPS), float))
    music = np.pad(music, (0, max(0, N - len(music))))[:N]
    duck = 1 - .5 * np.clip(np.convolve(np.abs(voice), np.ones(9600) / 9600, "same") / .05, 0, 1)
    if ruled:
        music = rules.at(music, said, rules.MUSIC_DB, SR) * (.6 + .4 * duck)
    else:
        music *= edit.get("music", .025 if looks.chosen(edit) else .042) / np.sqrt((music ** 2).mean()) * duck
    music[-SR:] *= np.linspace(1, 0, SR) ** 1.5
    mix = film.build / "mix.wav"
    with wave.open(str(mix), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.tanh(voice + music + fx) * 32000).astype("<i2").tobytes())
    norm = "loudnorm=I=-14:TP=-1.5:LRA=11"
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(mix), "-af", norm + ":print_format=json", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    q = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
    norm += f":measured_I={q['input_i']}:measured_TP={q['input_tp']}:measured_LRA={q['input_lra']}:measured_thresh={q['input_thresh']}:offset={q['target_offset']}"
    final = film.dir / "final.mp4"
    if final.exists():
        final.unlink()                                                                  # may be hard-linked from output/
    run(["ffmpeg", "-v", "error", "-y", "-i", film.build / "picture.mp4", "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-af", norm + ",aresample=48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final])
    (film.dir / "type.txt").write_text("video-edit", encoding="utf-8")
    print(final, f"{clock.total / FPS:.1f} s")


# ---------------------------------------------------------------- check
def check(film, args):
    import cv2
    data, final = plan(film), film.dir / "final.mp4"
    raw = run(["ffmpeg", "-v", "error", "-i", final, "-vf", "fps=15,scale=180:320", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, 320, 180, 3)
    g = np.stack([cv2.cvtColor(x, cv2.COLOR_RGB2GRAY) for x in f]).astype(np.int16)
    moved = (np.abs(np.diff(g, axis=0)) > 25).mean((1, 2))
    ev = np.array([(i + 1) / 15 for i in range(len(moved)) if moved[i] > .1 and moved[i] == moved[max(0, i - 3):i + 4].max()])
    dur = len(f) / 15
    still = moved < .004
    longest = now = 0
    for m in still:
        now = now + 1 if m else 0
        longest = max(longest, now)
    white = g.mean((1, 2))
    flashes = max(int((np.abs(np.diff(white[i:i + 16])) > 60).sum()) for i in range(0, max(1, len(white) - 15), 5))
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(final), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    log = log[log.rindex("Summary:"):]
    lufs, peak = float(re.search(r"I:\s+(-?[\d.]+)", log)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", log)[1])
    gap = float(np.max(np.diff(np.r_[0, ev, dur])))
    styled, probe = looks.chosen(film.edit), settled(data)
    if styled:
        probe = looks.picks(data, probe)
        looks.pictures(film, data, probe, reader, MODEL)
    page = json.loads(shoot(film, "probe", ",".join(map(str, probe))))
    bad = sorted({p for r in page for p in r["problems"]})
    rows = [("lungime", f"{dur:.1f} s", abs(dur - data["total"] / FPS) < .2), ("cel mai lung interval fără schimbare mare", f"{gap:.1f} s (sub 3)", gap <= 3),
            ("schimbări mari în primele 3 s", f"{int((ev <= 3).sum())} (minimum 4)", (ev <= 3).sum() >= 4), ("cadre aproape nemișcate", f"{still.mean():.0%} (sub 5%)", still.mean() < .05),
            ("cea mai lungă nemișcare", f"{longest / 15:.1f} s (sub 1)", longest / 15 < 1), ("sclipiri într-o secundă", f"{flashes} (cel mult 3)", flashes <= 3),
            ("volum", f"{lufs:.1f} LUFS (-14 ± 1)", abs(lufs + 14) <= 1), ("vârf", f"{peak:.1f} dB (sub -0.9)", peak <= -.9),
            ("cuvinte spuse, dar nescrise", " ".join(data["unshown"]) or "niciunul", len(data["unshown"]) == 0), ("text acoperit, pe față sau în afara zonei", "; ".join(bad) or "nu", not bad)]
    if styled:                                              # calm styles: the pace and every-word targets of the poster do not apply
        rows = [r for r in rows if r[0] in ("lungime", "sclipiri într-o secundă", "volum", "vârf", "text acoperit, pe față sau în afara zonei")]
        rules = looks.rules(data)
        rows.append(("regulile stilului " + styled, "; ".join(rules) or "respectate", not rules))
    if WHISPER.exists() and film.words:
        from faster_whisper import WhisperModel
        segs, _ = WhisperModel(str(WHISPER), device="cpu", compute_type="int8").transcribe(pcm(final, 16000), language=film.edit.get("language"))
        heard = " ".join(s.text for s in segs)
        spoken, _ = kept_words(film, film.edit)
        have = [key(w) for w in heard.split()]
        lost = [w[2] for w in spoken if key(w[2]) not in have]
        rows.append(("cuvinte pierdute în sunetul final", " ".join(lost) or "niciunul", len(lost) <= len(spoken) * .05))
    else:
        print("sunetul final nu a fost transcris: lipsește modelul Whisper")
    for name, value, ok in rows:
        print("OK  " if ok else "PICĂ", name + ":", value)
    print("schimbări la:", " ".join(f"{t:.1f}" for t in ev))
    sys.exit(0 if all(ok for *_, ok in rows) else 1)


if __name__ == "__main__":
    steps = {f.__name__: f for f in (words, cuts, draft, plan, prep, stills, video, sound, check)}
    if len(sys.argv) < 3 or sys.argv[1] not in steps:
        sys.exit(__doc__)
    steps[sys.argv[1]](Film(sys.argv[2]), sys.argv[3:])
