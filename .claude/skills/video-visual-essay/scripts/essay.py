"""Visual-essay builder. Same commands and timing marks as the pet package, whose builder it reuses:

    uv run python .claude/skills/video-visual-essay/scripts/essay.py plan|stills|video|check <folder> [--shot 07 --at 0,0.5] [--shots 01-06]

Differences: captions are small words plus big *key* words (*^word* takes the accent colour, "linger" holds a
line's last caption longer), its own quiet sounds and pad, and a shot's "silence": {"from", "end"} is cut to
digital zero in the mix and verified by `check`.
"""
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'video-common' / 'scripts'))
import film_builder  # noqa: E402
import sound  # noqa: E402

SR = sound.SR


def chunks(line, words, start):
    """'Why is an empty chair|never quite *empty?*' -> captions whose words appear as they are spoken."""
    if not line['text'].strip(): return []
    parts, out, i = [p.split() for p in line['text'].split('|')], [], 0
    total = sum(map(len, parts))
    at = lambda j: words[min(len(words) - 1, round(j * len(words) / total))]  # noqa: E731
    for n, p in enumerate(parts):
        first, key, ws = at(i)['s'] - .03, False, []
        for j, w in enumerate(p):
            key = key or w.startswith('*')
            ws.append({'w': w.replace('*', '').replace('^', ''), 'key': key, 'accent': '^' in w, 'd': max(0, at(i + j)['s'] - .03 - first)})
            if re.search(r'\*\W*$', w): key = False
        end = words[max(0, min(len(words), round((i + len(p)) * len(words) / total)) - 1)]['e']
        out.append({'t0': start + first, 'end': start + end + (line.get('linger', 0) if n == len(parts) - 1 else 0), 'words': ws})
        i += len(p)
    return out


def say(line, who, folder, _say=film_builder.say):
    return _say({**line, 'say': line.get('say', line['text']).replace('^', '')}, who, folder)


def _t(d): return np.arange(int(d * SR)) / SR


def _bell(freqs, d, decay):
    t = _t(d)
    return sound._norm(sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * decay * k) for k, (f, a) in enumerate(freqs, 1)) * np.minimum(1, t / .004))


SFX = {
    # a low soft impact with a long tail, like the first beat of an advert
    'boom': lambda: sound._norm(sound.sweep(90, 38, 1.6, .09) * np.exp(-_t(1.6) * 2.6) * np.minimum(1, _t(1.6) / .006) + .12 * sound.band(sound._noise(1.6, 3), 60, 500) * np.exp(-_t(1.6) * 9)),
    # wood meeting wood
    'knock': lambda: sound._norm(sum(a * np.sin(2 * np.pi * f * _t(.22)) * np.exp(-_t(.22) * k) for f, a, k in [(196, 1, 26), (523, .5, 45), (1310, .2, 80)]) + .25 * sound.band(sound._noise(.22, 5), 800, 3500) * np.exp(-_t(.22) * 160)),
    'glass': lambda: _bell([(1318.5, 1), (1975.5, .45), (2637, .2)], 1.6, 2.6),
    'line': lambda: sound._norm(sound.band(sound._noise(.5, 9), 2500, 8000) * sound._swell(.5, .7) * .6 + .2 * sound.sweep(500, 1500, .5, .25) * sound._swell(.5, .7)),
    'air': lambda: sound._norm(sound.band(sound._noise(1.1, 12), 200, 1400) * sound._swell(1.1, .62)),
    'note': lambda: _bell([(440, 1), (880, .25), (1320, .08)], 2.8, 1.4),
    'lamp': lambda: sound._norm(sum(a * np.sin(2 * np.pi * f * _t(3.4)) for f, a in [(110, 1), (220, .6), (329.6, .35), (440, .18), (554.4, .12)]) * np.minimum(1, _t(3.4) / .012) * np.exp(-_t(3.4) * 1.15)),
}


def pad(seconds):
    """A slow warm pad with a single felt note now and then: A minor add9, F major 7, D minor 9, E sus."""
    out, bar = np.zeros(int((seconds + 5) * SR)), 4.8
    chords = [(45, 52, 59, 60), (41, 48, 57, 64), (38, 45, 53, 64), (40, 47, 57, 59)]
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731
    for i in range(int(seconds / bar) + 1):
        d = bar + 1.2
        t = _t(d)
        env = np.minimum(1, t / 1.6) * np.minimum(1, (d - t) / 1.6)
        x = sum(np.sin(2 * np.pi * hz(m) * t) + .45 * np.sin(2 * np.pi * hz(m) * 1.003 * t) + .12 * np.sin(4 * np.pi * hz(m) * t) for m in chords[i % 4])
        a = int(i * bar * SR)
        out[a:a + len(x)] += x[: len(out) - a] * env * .16
        for at, m in ((1.2, chords[i % 4][3] + 12), (3.6, chords[i % 4][2] + 12)):
            n = _bell([(hz(m), 1), (hz(m) * 2, .2)], 2.2, 1.8)
            a = int((i * bar + at) * SR)
            out[a:a + len(n)] += n[: len(out) - a] * .22
    return sound._norm(out[: int(seconds * SR)], .8)


def silences(p):
    return [(s['start'] + s['silence']['from'], s['start'] + s['silence']['end']) for s in p.shots if s.get('silence')]


def mix(p, out, _mix=film_builder.mix):
    _mix(p, out)
    x, sr = sf.read(out)
    for a, b in silences(p):
        a, b, ramp = int(a * sr), int(b * sr), int(.05 * sr)
        x[a - ramp:a] *= np.linspace(1, 0, ramp)
        x[a:b] = 0
    sf.write(out, x, sr)


def check(p, folder, _check=film_builder.check):
    wanted = silences(p)
    log = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(folder / 'final.mp4'), '-af', 'silencedetect=n=-55dB:d=0.9', '-f', 'null', '-'], capture_output=True, text=True, errors='replace').stderr
    found = [float(x) for x in re.findall(r'silence_duration: ([\d.]+)', log)]
    ok = bool(wanted) and any(d >= .98 for d in found)
    print('OK  ' if ok else 'FAIL', 'one full second of silence before the answer', f'{max(found, default=0):.2f} s')
    _check(p, folder)
    if not ok: sys.exit(1)


sound.SFX.update(SFX)
sound.music = pad
film_builder.chunks, film_builder.say, film_builder.mix, film_builder.check = chunks, say, mix, check
film_builder.ASSETS, film_builder.PAGE, film_builder.__doc__ = HERE.parents[1] / 'assets', 'essay.html', __doc__
film_builder.LIMITS = {'shot': (2.0, 4.2), 'pace': (1.1, 2.4), 'longest': 5.2}

if __name__ == '__main__': film_builder.main()
