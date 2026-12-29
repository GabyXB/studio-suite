"""Shared film builder used by every video-<type> package: production.json -> voices, timeline, stills, film. Run from the project root:

    uv run python .claude/skills/video-<type>/scripts/<script>.py <command> <folder> [options]

    plan    voices and timeline only; prints every shot with its seconds   (first run about 1 min)
    stills  one sheet with a frame from every shot; --shot 07 --at 0,0.5,1 for one shot in detail
    video   renders and mixes final.mp4; --shots 01-06 renders only that part to part.mp4
    check   technical checks on final.mp4
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
import rules  # noqa: E402
import sound  # noqa: E402
import tunes  # noqa: E402
from studio import kit  # noqa: E402
from studio import voice as studio_voice  # noqa: E402

if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')  # Romanian text on a Windows console

if os.name == 'nt': import msvcrt

FPS, ASSETS, PAGE = 30, None, None
LIMITS = {'shot': (.9, 1.7), 'pace': (1.9, 3.1), 'longest': 2.4, 'length': (30, 45)}  # every type's script sets ASSETS, PAGE and its own LIMITS
KEEP, LOUDEST = .65, -14.5  # recorded voices: share of the natural level differences that stays, level in dB of each speaker's loudest line
TARGET, CEILING = -14.5, -1.3  # finished film: LUFS (-14 within 1; the last half dB would only squash the shouts), highest true peak in dBFS
OWN_MUSIC = sound.music  # a type that replaces sound.music keeps its own
TIME_KEYS = {'t', 't0', 't1', 'from', 'move', 'end'}
fail = sys.exit
NEW_RULES = False  # set by plan(): this film follows rules.py


def recorded(wav, text):
    """A line made outside Kokoro (24 kHz mono wav); word times are cached next to it and made again when the wav is newer."""
    x, sr = studio_voice.sf.read(wav, dtype='float32')
    if sr != studio_voice.SR or x.ndim > 1: fail(f'{wav} must be {studio_voice.SR} Hz mono')
    times = wav.with_suffix('.json')
    if not times.exists() or times.stat().st_mtime < wav.stat().st_mtime:
        n, secs = len(text.split()), len(x) / sr
        try: words = studio_voice.kit.module('words').timings(str(wav), text)
        except Exception: words = []  # a cheer or a scream: nothing to recognise
        if len(words) != n or n == 1: words = [{'w': w, 's': secs * i / n, 'e': secs * (i + 1) / n} for i, w in enumerate(text.split())]
        times.write_text(json.dumps(words), encoding='utf-8')
    return studio_voice.Spoken(x, json.loads(times.read_text(encoding='utf-8')))


def say(line, who, folder):
    """One spoken line with word times; pitch > 1 gives a smaller, higher voice."""
    pitch, speed = who.get('pitch', 1.0), line.get('speed', who.get('speed', 1.0))
    text = re.sub(r'\s+', ' ', re.sub(r'[*|]', ' ', line.get('say', line['text']))).strip()
    if line.get('wav'): s, pitch = recorded(folder.parents[1] / line['wav'], text), 1  # any engine; the file already has its final pitch and speed
    else:
        s = studio_voice.speak(text, SimpleNamespace(voice=who['voice'], speed=round(speed / pitch, 3)), folder)
        if NEW_RULES and len(s.words) > 3 and (fast := rules.rate(s.words) * pitch) > rules.RATE:  # remade slower, not stretched
            s = studio_voice.speak(text, SimpleNamespace(voice=who['voice'], speed=round(speed / pitch * rules.AIM / fast, 3)), folder)
    n = round(len(s.samples) * sound.SR / studio_voice.SR / pitch)
    x = np.interp(np.linspace(0, len(s.samples) - 1, n), np.arange(len(s.samples)), s.samples)
    return x / (np.abs(x).max() + 1e-9) * .85, [{**w, 's': w['s'] / pitch, 'e': w['e'] / pitch} for w in s.words]


def active_db(x, sr):
    """Level of the spoken part only: 20 ms blocks within 30 dB of the loudest block."""
    k = sr // 50
    e = np.mean(x[: len(x) // k * k].reshape(-1, k) ** 2, axis=1) if len(x) >= k else np.mean(x ** 2, keepdims=True)
    return 10 * np.log10(e[e >= e.max() * 1e-3].mean() + 1e-12)


def natural_levels(film, folder):
    """say() makes every line equally loud; this gives each recorded line the factor that brings back who whispered and who shouted.
    One reference per speaker, their loudest line; KEEP of the distance in dB below it stays, so quiet lines still reach a phone."""
    db, peak = {}, {}
    for line in (x for s in film['shots'] for x in s.get('lines', []) if x.get('wav')):
        x, sr = sf.read(folder / line['wav'], dtype='float32')
        key = line['who'], line['wav']
        db[key], peak[key] = active_db(x, sr), float(np.abs(x).max()) + 1e-9
    top = {who: max(v for (w, _), v in db.items() if w == who) for who, _ in db}
    return {k: 10 ** ((LOUDEST - KEEP * (top[k[0]] - v) - v) / 20) * peak[k] / .85 for k, v in db.items()}


def chunks(line, words, start):
    """'It was|the *wrong* leg' -> two captions, *word* in yellow, each timed on its first spoken word."""
    parts = [p.split() for p in line['text'].split('|')]
    total = sum(map(len, parts))
    out, i = [], 0
    for p in parts:
        at = lambda j: words[min(len(words) - 1, round(j * len(words) / total))]  # noqa: E731
        key, ws = False, []
        for w in p:
            key = key or w.startswith('*')
            ws.append({'w': w.replace('*', ''), 'key': key})
            if re.search(r'\*\W*$', w): key = False
        out.append({'t0': start + at(i)['s'] - .03, 'end': start + words[max(0, min(len(words), round((i + len(p)) * len(words) / total)) - 1)]['e'], 'words': ws, 'shout': bool(line.get('shout'))})
        i += len(p)
    return out


def resolve(value, marks):
    """Times may be numbers or marks: line2, line2.end, w:leg, w:leg#2, end, each with +0.2 or -0.1."""
    if not isinstance(value, str): return value
    m = re.fullmatch(r'(line\d+(?:\.end)?|w:[^+]+?|end)([+-][\d.]+)?', value)
    if not m or m[1] not in marks: fail(f'unknown time mark "{value}"; here you can use: {", ".join(marks)}')
    return round(max(0, marks[m[1]] + float(m[2] or 0)), 3)


def walk(x, marks):
    if isinstance(x, list): return [walk(v, marks) for v in x]
    if not isinstance(x, dict): return x
    return {k: ([resolve(q, marks) for q in v] if isinstance(v, list) else resolve(v, marks)) if k in TIME_KEYS else walk(v, marks) for k, v in x.items()}


def whole_sentences(film, folder):
    """A sentence split over several captions or shots is recorded once and cut between the words.
    -> {id(line): (samples, words)} and the ids of the lines that continue the one before."""
    takes, on = {}, set()
    for group in rules.sentences([x for s in film['shots'] for x in s.get('lines', [])]):
        if len(group) < 2: continue
        said = [x.get('say', x['text']).replace('*', '').replace('|', ' ').split() for x in group]
        x, words = say({**group[0], 'text': ' '.join(w for part in said for w in part), 'say': ' '.join(w for part in said for w in part)}, film['cast'][group[0]['who']], folder / 'build' / 'voice')
        if len(words) != sum(map(len, said)) or not np.any(x): continue
        i, a = 0, 0
        for line, part in zip(group, said):
            j = i + len(part)
            b = len(x) if j == len(words) else round((words[j - 1]['e'] + words[j]['s']) / 2 * sound.SR)
            takes[id(line)] = x[a:b], [{**w, 's': max(0, w['s'] - a / sound.SR), 'e': w['e'] - a / sound.SR} for w in words[i:j]]
            i, a = j, b
        on.update(id(line) for line in group[1:])
    return takes, on


def plan(folder):
    global NEW_RULES
    NEW_RULES = not rules.old(folder)
    film = json.loads((folder / 'production.json').read_text(encoding='utf-8'))
    if NEW_RULES and sound.music is OWN_MUSIC:
        film['tune'] = rules.tune(folder, film.get('tune'), tunes.STYLES)
    elif 'tune' not in film and sound.music is OWN_MUSIC:
        film['tune'] = tunes.from_name(folder.resolve().name)
        print(f'WARN production.json has no "tune"; made one from the folder name: {json.dumps(film["tune"])}')
    levels = natural_levels(film, folder)
    shots, captions, track, start, spoken = [], [], [], 0.0, 0
    takes, on = whole_sentences(film, folder) if NEW_RULES else ({}, set())
    heard, heard_end, last, every = [], None, '', [x for s in film['shots'] for x in s.get('lines', [])]
    cut_after = {id(a) for a, b in zip(every, every[1:]) if id(b) in on}
    for s in film['shots']:
        lines = s.get('lines', [])
        t, marks, caps = s.get('lead', 0 if lines and id(lines[0]) in on else .08), {}, []
        for i, line in enumerate(s.get('lines', []), 1):
            t += line.get('wait', .1 if i > 1 and id(line) not in on else 0)
            x, words = takes.get(id(line)) or say(line, film['cast'][line['who']], folder / 'build' / 'voice')
            if NEW_RULES and words and np.any(x):  # a film without a voice keeps its own timing
                if heard_end is not None and id(line) not in on:
                    t += max(0, rules.pause_after(last) - (start + t + words[0]['s'] - heard_end))
                heard_end, last = start + t + words[-1]['e'], line.get('say', line['text'])
                heard += [{'w': w['w'], 's': start + t + w['s'], 'e': start + t + w['e']} for w in words]
            track.append({'who': None if line.get('vo') else line['who'], 'at': start + t, 'x': x * line.get('gain', 1), 'level': levels.get((line['who'], line.get('wav')), 1)})
            marks[f'line{i}'], marks[f'line{i}.end'] = t, t + len(x) / sound.SR
            for w in words:
                name, k = 'w:' + re.sub(r"[^\w']", '', w['w']).lower(), 2
                while name in marks: name, k = f'{name.split("#")[0]}#{k}', k + 1
                marks[name] = t + w['s']
            tint = film['cast'][line['who']].get('caption')
            caps += [{**c, 'tint': tint} for c in chunks(line, words, t)]
            t, spoken = t + len(x) / sound.SR, spoken + len(words)
        frames = max(1, math.ceil(max(t + s.get('hold', 0 if lines and id(lines[-1]) in cut_after else .06), s.get('dur', 0)) * FPS))
        dur = frames / FPS
        marks['end'] = dur
        for c, nxt in zip(caps, [*caps[1:], None]):
            c['t1'] = min(nxt['t0'] if nxt else dur, c['end'] + .45)
            captions.append({**c, 't0': start + max(0, c['t0']), 't1': start + c['t1']})
        shots.append({**walk({k: v for k, v in s.items() if k != 'lines'}, marks), 'frames': frames, 'dur': dur, 'start': start, 'text': ' / '.join(x['text'] for x in s.get('lines', []))})
        start += dur
    n, talk = round(start * FPS), {}
    for v in track:
        env = talk.setdefault(v['who'], np.zeros(n + 1))
        a = v['at'] * FPS
        for f in range(int(a), min(n, int(a + len(v['x']) / sound.SR * FPS) + 1)):
            q = v['x'][max(0, int((f - a) / FPS * sound.SR)): int((f + 1 - a) / FPS * sound.SR)]
            if len(q): env[f] = min(1, float(np.sqrt(np.mean(q ** 2))) / .2)
    data = {**{k: film[k] for k in ('cast', 'palette') if k in film}, 'shots': shots, 'captions': captions, 'talk': {k: [round(float(x), 2) if x > .12 else 0 for x in v] for k, v in talk.items()}}
    if (lang := folder / 'language.txt').exists(): data['lang'] = lang.read_text(encoding='utf-8').strip()  # fixed words on screen follow it
    work = folder / 'build' / 'page'
    work.mkdir(parents=True, exist_ok=True)
    (work / 'production.js').write_text('window.FILM = ' + json.dumps(data, ensure_ascii=False), encoding='utf-8')
    shutil.copy(own if (own := folder / 'page.html').exists() else ASSETS / PAGE, work / 'index.html')  # a film may bring its own copy of the kit page, with extra objects
    (work / 'fonts').mkdir(exist_ok=True)
    for f in ASSETS.glob('*.ttf'): shutil.copy(f, work / 'fonts')
    for f in (kit.KIT / 'node_modules' / 'three' / 'build').glob('three.*module.js'): shutil.copy(f, work)
    if not (work / 'three.core.js').exists() and (core := kit.KIT / 'node_modules' / 'three' / 'build' / 'three.core.js').exists(): shutil.copy(core, work)
    return SimpleNamespace(new=NEW_RULES, heard=heard, rate=rules.rate(heard, data.get('lang', 'en')[:2]), folder=folder, film=film, shots=shots, seconds=start, frames=n, track=track, work=work, spoken=spoken, captions=captions)


def one_at_a_time():
    """Waits until no other film is rendering on this computer; the lock dies with the process."""
    f = open(Path(tempfile.gettempdir()) / 'video-packages-render.lock', 'a+')
    while True:
        try:
            f.seek(0)
            if os.name == 'nt': msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            return f
        except OSError: time.sleep(2)


def node(*args):
    env = {**os.environ, 'NODE_PATH': str(kit.KIT / 'node_modules')}
    r = subprocess.run(['node', str(Path(__file__).parent / 'frames.cjs'), *map(str, args)], env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode: fail(r.stderr[-2500:] or r.stdout[-2500:])
    return r.stdout


def audit(p):
    """Faults the page itself can find over the whole film (covered words, empty panels, cut objects): what it looked for, then the faults; (None, []) when the kit has no window.audit."""
    first, *faults = node(p.work, 'audit').strip().splitlines()
    return (first[8:], faults) if first.startswith('audited ') else (None, [])


def sheet(folder, count, out, cols=6, width=270):
    grid = f'scale={width}:-1,tile={min(cols, count)}x{math.ceil(count / cols)}'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(folder / '%03d.jpg'), '-vf', grid, '-frames:v', '1', '-q:v', '3', str(out)], check=True)
    print(out)


def measure(path):
    """(integrated LUFS, true peak in dBFS) of a sound file."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(path), '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True, errors='replace', check=True).stderr
    return tuple(float(re.findall(rf'{k}:\s+(-?[\d.]+|-?inf|nan) {u}', r)[-1]) for k, u in (('I', 'LUFS'), ('Peak', 'dBFS')))


def limit(x, ceiling):
    """Turns down only the moments whose true peak passes the ceiling (dBFS): 3 ms ahead, about 30 ms to recover, no other change."""
    k, top = sound.SR // 1000, 10 ** (ceiling / 20)
    pad = np.pad(x, (0, -len(x) % k))
    peak, taps = np.abs(pad), np.arange(-12, 13)
    for shift in (.25, .5, .75): peak = np.maximum(peak, np.abs(np.convolve(pad, np.sinc(taps - shift) * np.hanning(27)[1:-1], 'same')))  # between the samples
    need = np.minimum(0, 20 * np.log10(top / (peak.reshape(-1, k).max(1) + 1e-9)))
    if not need.any(): return x
    need = np.lib.stride_tricks.sliding_window_view(np.pad(need, 3), 7).min(1)
    held, now = np.empty(len(need)), 0.0
    for i, v in enumerate(need): now = held[i] = min(v, now * .967)
    soft = np.convolve(np.pad(held, 2, 'edge'), np.hanning(7)[1:-1] / np.hanning(7).sum(), 'valid')
    return x * 10 ** (np.interp(np.arange(len(x)), (np.arange(len(soft)) + .5) * k, soft) / 20)


def encode_aac(args, out, wait=180):
    """ffmpeg's own AAC encoder loops forever on a few sounds: stop it and use its other coder."""
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-y', *args, '-c:a', 'aac', '-b:a', '192k']
    try:
        subprocess.run([*cmd, str(out)], check=True, timeout=wait)
    except subprocess.TimeoutExpired:
        subprocess.run([*cmd, '-aac_coder', 'fast', str(out)], check=True, timeout=wait)


def master(x, out):
    """One constant gain to TARGET, peaks limited, then measured as the AAC the film will carry and corrected at most twice."""
    trial = out.with_name('trial.m4a')
    sf.write(out, x, sound.SR, subtype='FLOAT')
    loud, _ = measure(out)
    gain, ceiling = TARGET - loud if loud > -60 else 0.0, CEILING
    for _ in range(3):
        sf.write(out, limit(x * 10 ** (gain / 20), ceiling), sound.SR, subtype='PCM_16')
        encode_aac(['-i', str(out)], trial)
        now, peak = measure(trial)
        if loud <= -60 or (abs(now - TARGET) <= .35 and peak <= -1.1): break
        gain, ceiling = gain + 1.6 * (TARGET - now), ceiling - max(0, peak + 1.2)
    trial.unlink()


def mix(p, out):
    n = round(p.seconds * sound.SR)
    voice, even, fx, bed = (np.zeros(n + sound.SR * 2) for _ in range(4))
    ruled = p.new and bool(p.heard)
    for v in p.track:
        a = round(v['at'] * sound.SR)
        voice[a:a + len(v['x'])] += v['x'] * v.get('level', 1)
        even[a:a + len(v['x'])] += v['x']  # the music makes the same room for a whisper as for a shout
    said = rules.level(voice[:n], sound.SR) if ruled else 0
    events = [(s['start'] + e['t'], e) for s in p.shots for e in s.get('sfx', [])]
    played = rules.keep([(when, e.get('gain', .5)) for when, e in events], p.seconds) if ruled else set(range(len(events)))
    for k, (when, e) in enumerate(events):
        if k not in played:
            print(f"WARN effect {e['name']} at {when:.1f} s left out: at most {rules.cap(p.seconds)} in {p.seconds:.0f} s, {rules.FX_APART} s apart")
            continue
        x, a = sound.SFX[e['name']](), round(when * sound.SR)
        x = rules.at(x, said, rules.FX_DB, sound.SR) if ruled else x * e.get('gain', .5)
        fx[a:a + len(x)] += x[: len(fx) - a]
    for s in p.shots:
        a, b = round(s['start'] * sound.SR), round((s['start'] + s['dur']) * sound.SR)
        if s.get('light') == 'rain': r = sound.rain((b - a) / sound.SR)[: b - a]; r = rules.at(r, said, rules.RAIN_DB, sound.SR) if ruled else r * .09; fx[a:a + len(r)] += r[: len(fx) - a]
        bed[a:b] = 0 if s.get('music') is False else s.get('music', 1)
    smooth = lambda x, d: np.convolve(x, np.ones(k := int(d * sound.SR)) / k, 'same')  # noqa: E731,F841
    duck = 1 - p.film.get('duck', .45) * np.clip(smooth(np.abs(even), .12) * 9, 0, 1)
    tune = np.zeros_like(bed)
    m = tunes.compose(p.film, p.shots, p.seconds) if 'tune' in p.film else sound.music(p.seconds)
    tune[: len(m)] = m
    if ruled:
        talking = np.clip(smooth(np.abs(even), .08) * 9, 0, 1)
        music = rules.at(tune * smooth(bed, .05), said, rules.MUSIC_DB, sound.SR)
        report = {'music': rules.under(music[:n], said, sound.SR), 'effects': rules.under(fx[:n], said, sound.SR), 'count': len(played)}
        (p.folder / 'build' / 'mix.json').write_text(json.dumps(report), encoding='utf-8')
        total = (voice + fx * (1 - .7 * talking) + music * (1 - .3 * talking))[:n]  # a tail that meets a word gives way
    else:
        total = (voice + fx + tune * smooth(bed, .05) * duck * p.film.get('music_level', .17))[:n]
    sf.write(out.with_name('mix.wav'), total, sound.SR, subtype='FLOAT')
    master(total, out)


def video(p, folder, only):
    first, last = 0, len(p.shots)
    if only:
        ids = [s['id'] for s in p.shots]; a, _, b = only.partition('-')
        first, last = ids.index(a), ids.index(b or a) + 1
    f0, f1 = round(p.shots[first]['start'] * FPS), round((p.shots[last - 1]['start'] + p.shots[last - 1]['dur']) * FPS)
    silent, wav = folder / 'build' / 'silent.mp4', folder / 'build' / 'sound.wav'
    if p.new and p.rate > rules.RATE: fail(f'the voice is too fast: {p.rate:.1f} syllables/s in speech, at most {rules.RATE}; lower "speed" or record the take again')
    mix(p, wav)
    lock = one_at_a_time()
    node(p.work, 'video', f0, f1, silent)
    lock.close()
    out = folder / ('part.mp4' if only else 'final.mp4')
    encode_aac(['-i', str(silent), '-ss', f'{f0 / FPS:.4f}', '-t', f'{(f1 - f0) / FPS:.4f}', '-i', str(wav), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-movflags', '+faststart'], out)
    print(out)


def check(p, folder):
    path, bad = folder / 'final.mp4', []
    info = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(path)], capture_output=True, text=True, check=True).stdout)['streams']
    v, a = (next(s for s in info if s['codec_type'] == k) for k in ('video', 'audio'))
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(path), '-vf', 'blackdetect=d=0.03:pix_th=0.06', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True, errors='replace').stderr
    loud, peak = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r)[-1])
    cuts = [s['dur'] for s in p.shots]
    pace, shot, longest, sounds = LIMITS['pace'], LIMITS['shot'], LIMITS['longest'], []
    if p.new and p.heard:  # the pauses make a voiced film calmer than the limits each type was written with
        pace, shot, longest = (pace[0] * .7, pace[1]), (shot[0], shot[1] * 1.35), longest * 1.35
        fx = json.loads((folder / 'build' / 'mix.json').read_text(encoding='utf-8'))
        count = fx['count']
        sounds = [(f'voice at most {rules.RATE} syllables/s in speech', p.rate <= rules.RATE, f'{p.rate:.2f}'),
                  (f'effects: at most {rules.cap(p.seconds)}', count <= rules.cap(p.seconds), str(count)),
                  ('effects 18 dB and music 16 dB under the voice, at least', fx['effects'] <= -18 and fx['music'] <= -16, f"effects {fx['effects']} dB, music {fx['music']} dB")]
    tests = [
        ('1080x1920 at 30 fps', (v['width'], v['height'], v['r_frame_rate']) == (1080, 1920, '30/1'), f"{v['width']}x{v['height']} {v['r_frame_rate']}"),
        ('length {}-{} s'.format(*(size := LIMITS.get('length', (30, 45)))), size[0] <= p.seconds <= size[1], f'{p.seconds:.1f} s'),
        ('picture and sound equally long', abs(float(v['duration']) - float(a['duration'])) < .1, f"{v['duration']} / {a['duration']}"),
        ('no black frames', 'black_start' not in r, ''), ('loudness -14 LUFS, peak under -1', abs(loud + 14) < 1.2 and peak <= -.9, f'{loud} LUFS, {peak} dBFS'),
        ('average shot {:g}-{:g} s'.format(*shot), shot[0] <= np.mean(cuts) <= shot[1], f'{np.mean(cuts):.2f} s, {len(cuts)} shots, longest {max(cuts):.2f} (aim under {longest:g})'),
        ('voice {:.2g}-{:g} words/s'.format(*pace), pace[0] <= p.spoken / p.seconds <= pace[1], f'{p.spoken / p.seconds:.2f}'), *sounds,
        ('captions: 7 words at most, 0.25 s at least', all(len(c['words']) <= 7 and c['t1'] - c['t0'] >= .25 for c in p.captions), ''),
    ]
    looked, faults = audit(p)
    if looked is None: print('     words, panels and objects: this kit cannot check them; look at the frames')
    else: tests.append((looked, not faults, '; '.join(faults)))
    for name, ok, seen in tests: print('OK  ' if ok else 'FAIL', name, seen); bad += [] if ok else [name]
    if bad: fail(1)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('command', choices=['plan', 'stills', 'video', 'check']); a.add_argument('folder', type=Path)
    a.add_argument('--shot'); a.add_argument('--at'); a.add_argument('--shots')
    q = a.parse_args(); p = plan(q.folder)
    for s in p.shots:  # before the pictures are drawn, not after
        for e in s.get('sfx', []):
            if e['name'] not in sound.SFX: fail(f'{s["id"]}: unknown sound {e["name"]}; known: {", ".join(sound.SFX)}')
    if q.command == 'plan':
        for s in p.shots: print(f"{s['id']} {s['start']:6.2f} +{s['dur']:.2f}  {s['text']}")
        print(f'{p.seconds:.1f} s, {len(p.shots)} shots, {p.spoken} words, {p.spoken / p.seconds:.2f} words/s, {p.rate:.2f} syllables/s in speech')
        if p.new and p.rate > rules.RATE: print(f'WARN the voice is over {rules.RATE} syllables/s: "video" will refuse it')
        dry = [s['id'] for s in p.film['shots'] if any(x.get('how') and not x.get('wav') for x in s.get('lines', []))]
        if dry: print(f'WARN "how" has no effect without a recorded "wav" (see voices.py): shots {", ".join(dry)}')
        for s in p.shots:
            if s['dur'] > (top := LIMITS['longest'] * (1.35 if p.new and p.heard else 1)): print(f"WARN shot {s['id']} lasts {s['dur']:.2f} s, over {top:g}")
        for c in p.captions:
            if c['t1'] - c['t0'] < .25 or len(c['words']) > 7: print(f"WARN caption \"{' '.join(w['w'] for w in c['words'])}\": {c['t1'] - c['t0']:.2f} s, {len(c['words'])} words")
    if q.command == 'stills':
        picks = []
        for s in p.shots:
            if q.shot and s['id'] not in q.shot.split(','): continue
            for t in ([float(x) for x in q.at.split(',')] if q.at else [s.get('still', s['dur'] * .6)]): picks.append((round(s['start'] * FPS) + min(s['frames'] - 1, round(t * FPS)), f"{s['id']} {t:.2f}"))
        out = q.folder / 'build' / 'stills'
        if out.exists(): shutil.rmtree(out)
        node(p.work, 'stills', ','.join(f'{n}:{name}' for n, name in picks), out)
        sheet(out, len(picks), q.folder / 'build' / ('detail.jpg' if q.shot else 'stills.jpg'))
        for x in audit(p)[1]:
            if not q.shot or x.split()[0] in q.shot.split(','): print('FAULT', x)
    if q.command == 'video': video(p, q.folder, q.shots)
    if q.command == 'check': check(p, q.folder)


if __name__ == '__main__': main()
