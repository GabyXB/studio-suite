"""A different, developing track for every film. No ".wav" files, numpy only; the same settings always give the same samples.

production.json: "tune": {"seed", "bpm", "key" (midi of the low root, about 38-48), "lead": pluck|bell|reed|whistle|marimba|keys|twang, "style"}.
A shot may set "tune": light | tense | sad | joy | off; it holds until the next change. Every style plays every mood.

"style" (the seed also picks chords, bass line, accompaniment, percussion and melody inside the style):
    tiptoe   sneaking about: plucked bass with holes, answers off the beat, woodblock     92-116 bpm
    swing    cheeky, jazzy: walking bass, long-short eighths, brushes, short key stabs   112-144
    waltz    in three, polite or old-fashioned: bass, then two soft chords; music box    126-162
    calypso  sunny, scheming: 3-3-2 bass, marimba, shaker                                 96-120
    march    pompous: tuba and chord take turns, soft snare, whistle                     100-122
    lofi     everyday, tired, late: slow electric piano, soft kick and rim                70-86
    spy      secret plan: minor, creeping bass line, low guitar                          100-126
    bossa    relaxed, smug: syncopated bass and keys, rim pattern                        112-136
Without "style" the track is the first version of this file, kept for the films already made with it.
"lead" may be left out when there is a style. A film without "tune" gets from_name(<its folder's name>).
"""
import hashlib
from functools import lru_cache

import numpy as np
from sound import SR, band, sweep

MAJOR, MINOR = [0, 2, 4, 5, 7, 9, 11], [0, 2, 3, 5, 7, 8, 10]
MOODS = {  # scale, chords per bar (degrees), bass level, pluck level, pad level, share of melody notes played
    'light': (MAJOR, [0, 5, 3, 4, 0, 2, 3, 4], .85, .30, .05, .75),
    'tense': (MINOR, [0, 0, 5, 4, 0, 3, 1, 4], .75, .16, .14, .30),
    'sad': (MAJOR, [5, 3, 0, 4, 3, 0, 1, 4], .0, .0, .26, .45),
    'joy': (MAJOR, [0, 3, 4, 0, 5, 3, 1, 4], .95, .38, .06, 1.0),
}
hz = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731


def tone(midi, d, kind):
    t, f = np.arange(int(d * SR)) / SR, hz(midi)
    if kind == 'pad':
        env = np.minimum(1, t / .5) * np.minimum(1, (d - t) / .6)
        return sum(np.sin(2 * np.pi * f * k * (1 + c) * t) / k ** 2 for k in (1, 2, 3) for c in (-.0016, .0016)) * env * .5
    if kind == 'bell': return (np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t * 6)) * np.exp(-t * 3.2) * np.minimum(1, t / .004)
    if kind == 'reed':
        env = np.minimum(1, t / .04) * np.minimum(1, (d - t) / .12)
        return sum(np.sin(2 * np.pi * f * k * t + .05 * k * np.sin(2 * np.pi * 5 * t)) / k ** 1.6 for k in (1, 3, 5)) * env * .7
    return sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (6 + 4 * k)) / k ** 1.3 for k in range(1, 6)) * np.minimum(1, t / .003)


def compose(film, shots, seconds):
    if 'style' in film['tune']: return styled(film['tune'], shots, seconds)
    q = film['tune']; r = np.random.default_rng(q['seed']); beat, key, lead = 60 / q['bpm'], q['key'], q.get('lead', 'pluck')
    out = np.zeros(int((seconds + 4) * SR)); bar, n, last, step = 4 * beat, 0, None, 4
    at = lambda t: next((s for s in reversed(shots) if s['start'] <= t + 1e-6), shots[0])  # noqa: E731
    mood_of = {}; cur = 'light'
    for s in shots: cur = s.get('tune', cur); mood_of[s['id']] = cur

    def add(t, m, g, d, kind):
        x = tone(m, d, kind); a = int(t * SR)
        if a < len(out): out[a:a + len(x)] += x[: len(out) - a] * g
    rhythm = [sorted(r.choice(8, size=int(r.integers(3, 6)), replace=False)) for _ in range(3)]  # this film's own motifs, in half beats
    for b in range(int(np.ceil(seconds / bar))):
        t0 = b * bar; mood = mood_of[at(t0 + beat)['id']]
        if mood == 'off': last = None; continue
        n = 0 if mood != last else n + 1; last = mood
        scale, chords, bass, pluck, pad, busy = MOODS[mood]; root = chords[(n + (n // 8) * 3) % 8]
        note = lambda d, o=0: key + 12 * o + scale[d % 7] + 12 * (d // 7)  # noqa: E731
        if bass:
            for i, d in enumerate((root, root + 4, root, root + (2 if n % 2 else 4))): add(t0 + i * beat, note(d), bass, .5, 'pluck')
        if pluck:
            for i in range(4):
                for d in (root + 2, root + 4): add(t0 + (i + .5) * beat, note(d, 1), pluck, .4, 'pluck')
        for d in (root, root + 2, root + 4): add(t0, note(d, 1), pad, bar + .5, 'pad')
        for h in rhythm[(n // 2) % 3]:
            if r.random() > busy: continue
            step = int(np.clip(step + r.choice([-2, -1, -1, 1, 1, 2]), 0, 9))
            d = min((root, root + 2, root + 4, root + 7), key=lambda c: abs(c - step)) if h % 4 == 0 else step
            add(t0 + h * beat / 2, note(d, 2), .34, beat * (1.6 if mood == 'sad' else .9), lead)
    end = shots[-1]; close = end['start'] + end['dur'] - .9
    if last: [add(close, key + 12 + s, .3, 1.4, 'bell') for s in (0, 4, 7)]
    out = out[: int(seconds * SR)]
    return (.95 * np.tanh(out / (np.percentile(np.abs(out), 99.7) + 1e-9) * .75)).astype(np.float32)  # rounded peaks, no clicks


# ---- styles ----
# Positions are in beats. A bass note is (position, chord step, loudness, length in beats); an accompaniment hit is (position, chord steps, loudness, length).
# Steps count scale notes from the chord's root: 0 root, 2 third, 4 fifth, 6 seventh, 7 octave, -3 the fifth below.
HARMONIC = [0, 2, 3, 5, 7, 8, 11]
STYLES = {
    'tiptoe': dict(
        bpm=(92, 116), beats=4, swing=.5, bass='pluck', comp='pluck', lead='pluck', scale=MAJOR, pad=.03,
        chords=[[0, 0, 3, 4], [0, 5, 1, 4], [0, 3, 0, 4], [0, 2, 3, 4], [0, 1, 4, 0]],
        lines=[[(0, 0, 1, .5), (1.5, 0, .5, .4), (2, 4, .9, .5)], [(0, 0, 1, .5), (2, -3, .9, .5), (3, -2, .6, .4), (3.5, -1, .6, .4)], [(0, 0, 1, .5), (1, 2, .7, .4), (2, 4, .9, .5)]],
        comps=[[(1.5, (2, 4), 1, .4), (3.5, (2, 4), .8, .4)], [(2.5, (2, 4), 1, .4), (3, (4, 7), .8, .4)], [(1.5, (4, 7), .9, .4), (2.5, (2, 4), .9, .4)]],
        drums=[[(1, 'wood', .5), (3, 'wood', .7)], [(3.5, 'wood', .6)], [(0, 'wood', .3), (2.5, 'wood', .6), (3, 'wood', .4)]]),
    'swing': dict(
        bpm=(112, 144), beats=4, swing=.66, bass='upright', comp='keys', lead='reed', scale=MAJOR, pad=0,
        chords=[[0, 5, 1, 4], [2, 5, 1, 4], [0, 3, 2, 5], [1, 4, 0, 5], [0, 0, 3, 3]],
        lines=[[(0, 0, 1, .9), (1, 2, .8, .9), (2, 4, .9, .9), (3, 5, .8, .9)], [(0, 0, 1, .9), (1, 1, .8, .9), (2, 2, .9, .9), (3, 4, .8, .9)], [(0, 7, 1, .9), (1, 6, .8, .9), (2, 4, .9, .9), (3, 2, .8, .9)]],
        comps=[[(0, (2, 6), .9, .4), (1.5, (2, 6), 1, .3)], [(1.5, (2, 6), 1, .3), (3.5, (2, 6), .8, .3)], [(.5, (4, 6), .8, .3), (2.5, (2, 6), 1, .4)]],
        drums=[[(0, 'ride', .7), (1, 'ride', 1), (1.5, 'ride', .5), (2, 'ride', .7), (3, 'ride', 1), (3.5, 'ride', .5)], [(1, 'brush', 1), (3, 'brush', 1), (3.5, 'ride', .6)]]),
    'waltz': dict(
        bpm=(126, 162), beats=3, swing=.5, bass='upright', comp='squeeze', lead='bell', scale=MAJOR, pad=.02,
        chords=[[0, 0, 4, 4], [0, 5, 3, 4], [0, 3, 4, 0], [0, 4, 5, 2], [3, 0, 1, 4]],
        lines=[[(0, 0, 1, 1.2)], [(0, 0, 1, 1.0), (2, -3, .5, .7)], [(0, 0, 1, 1.8)]],
        comps=[[(1, (2, 4, 7), 1, .5), (2, (2, 4, 7), .8, .5)], [(1, (4, 7, 9), .9, .4), (2, (2, 4, 7), .9, .4)], [(1, (2, 4), 1, 1.6)]],
        drums=[[(1, 'brush', .5), (2, 'brush', .4)], [(0, 'kick', .5), (2, 'brush', .4)], []]),
    'calypso': dict(
        bpm=(96, 120), beats=4, swing=.5, bass='upright', comp='marimba', lead='marimba', scale=MAJOR, pad=0,
        chords=[[0, 3, 4, 0], [0, 0, 4, 4], [0, 3, 0, 4], [3, 4, 0, 5], [0, 4, 3, 4]],
        lines=[[(0, 0, 1, 1.2), (1.5, 4, .9, 1.2), (3, 7, .8, .8)], [(0, 0, 1, 1.2), (1.5, 0, .7, .4), (2, 4, .9, .9), (3, 2, .8, .8)], [(.5, 0, .8, .8), (1.5, 2, .8, .8), (3, 4, 1, .8)]],
        comps=[[(0, (4,), .7, .5), (.75, (7,), .8, .5), (1.5, (9,), 1, .5), (2.5, (7,), .8, .5), (3, (4,), .7, .5)], [(.5, (2, 7), 1, .4), (1.5, (2, 7), .8, .4), (2.5, (4, 9), 1, .4), (3.5, (4, 9), .7, .4)], [(0, (2, 4), .8, .4), (.75, (2, 4), .7, .4), (1.5, (4, 7), 1, .4), (3, (4, 7), .7, .4)]],
        drums=[[(i / 2, 'shaker', 1 if i % 2 else .5) for i in range(8)], [(i / 2, 'shaker', .9 if i in (0, 3, 6) else .4) for i in range(8)] + [(2, 'wood', .4)]]),
    'march': dict(
        bpm=(100, 122), beats=4, swing=.5, bass='tuba', comp='squeeze', lead='whistle', scale=MAJOR, pad=0,
        chords=[[0, 0, 4, 4], [0, 4, 0, 4], [0, 3, 4, 0], [0, 5, 1, 4], [0, 0, 3, 4]],
        lines=[[(0, 0, 1, .7), (2, -3, .9, .7)], [(0, 0, 1, .7), (2, 4, .9, .7), (3.5, 5, .5, .4)], [(0, 0, 1, .7), (2, -3, .9, .6), (3, -2, .7, .5)]],
        comps=[[(1, (2, 4, 7), 1, .3), (3, (2, 4, 7), 1, .3)], [(1, (2, 4), 1, .25), (3, (2, 4), .9, .25), (3.5, (2, 4), .7, .25)]],
        drums=[[(1, 'snare', .8), (3, 'snare', .8), (3.5, 'snare', .4), (3.75, 'snare', .4)], [(0, 'kick', .7), (1, 'snare', .7), (1.75, 'snare', .3), (2, 'kick', .7), (3, 'snare', .8)]]),
    'lofi': dict(
        bpm=(70, 86), beats=4, swing=.58, bass='sub', comp='keys', lead='keys', scale=MAJOR, pad=.04,
        chords=[[1, 4, 0, 5], [3, 2, 1, 0], [0, 2, 3, 3], [5, 3, 0, 4], [3, 4, 2, 5]],
        lines=[[(0, 0, 1, 1.6), (2.5, 0, .7, 1)], [(0, 0, 1, 2.2), (3, 4, .6, .8)], [(0, 0, 1, 1), (1.5, 0, .6, .6), (2.5, 4, .7, 1)]],
        comps=[[(0, (2, 4, 6), 1, 3.4)], [(0, (2, 4, 6), 1, 1.4), (2.5, (4, 6, 8), .7, 1.4)], [(.5, (2, 6), .8, 1.5), (2, (4, 8), .8, 1.8)]],
        drums=[[(0, 'kick', 1), (1, 'rim', .8), (2.5, 'kick', .8), (3, 'rim', .8)] + [(i / 2, 'shaker', .35) for i in range(8)], [(0, 'kick', 1), (1.5, 'kick', .5), (1, 'rim', .7), (3, 'rim', .8)]]),
    'spy': dict(
        bpm=(100, 126), beats=4, swing=.5, bass='upright', comp='twang', lead='twang', scale=HARMONIC, pad=.05,
        chords=[[0, 0, 0, 4], [0, 0, 3, 3], [0, 5, 0, 4], [0, 0, 5, 4]],
        lines=[[(0, 0, 1, .5), (.5, 0, .6, .4), (1.5, 2, .8, .5), (2, 4, .9, .5), (3, 5, .9, .5), (3.5, 4, .6, .4)], [(0, 0, 1, .8), (1, 4, .8, .5), (2, 5, .9, .8), (3, 4, .8, .5)], [(0, 0, 1, .4), (.5, 0, .7, .4), (1, 0, .6, .4), (2.5, 2, .8, .5), (3, 3, .9, .5), (3.5, 4, .7, .4)]],
        comps=[[(3.5, (0, 2, 4), 1, 1.2)], [(1.5, (4,), .8, .5), (3.5, (7,), .8, .5)], [(0, (0, 4), .8, 2.5)]],
        drums=[[(i / 2, 'ride', .7 if i % 2 else .35) for i in range(8)], [(1, 'rim', .5), (2.5, 'rim', .4), (3, 'ride', .6)]]),
    'bossa': dict(
        bpm=(112, 136), beats=4, swing=.5, bass='sub', comp='keys', lead='whistle', scale=MAJOR, pad=0,
        chords=[[0, 0, 1, 4], [0, 5, 1, 4], [1, 4, 0, 0], [3, 2, 1, 0], [0, 3, 2, 5]],
        lines=[[(0, 0, 1, 1.4), (1.5, 4, .7, .5), (2, 4, .9, 1.4), (3.5, 0, .7, .5)], [(0, 0, 1, 1.4), (1.5, 0, .7, .5), (2, -3, .9, 1.4), (3.5, -3, .6, .5)]],
        comps=[[(0, (2, 6), .9, .5), (1, (2, 6), .8, .4), (2.5, (2, 6), 1, .8)], [(.5, (2, 4, 6), 1, .5), (2, (2, 4, 6), .8, .4), (3.5, (2, 4, 6), .9, .6)], [(1, (4, 6), .9, .4), (1.5, (4, 6), .9, .8), (3, (2, 6), .9, .6)]],
        drums=[[(p, 'rim', .7) for p in (0, 1.5, 3)] + [(i / 2, 'shaker', .4) for i in range(8)], [(p, 'rim', .7) for p in (1, 2.5)] + [(0, 'kick', .5), (2, 'kick', .5)]]),
}
# bass, accompaniment, percussion, extra pad, share of the melody played; tense and sad also change scale, chords and density in styled()
FEEL = {'light': (.85, .30, .20, .0, .75), 'tense': (.75, .16, .10, .12, .30), 'sad': (.40, .16, .0, .17, .50), 'joy': (.95, .36, .28, .02, 1.0)}
CHORDS = {'tense': [[0, 0, 5, 4], [0, 3, 0, 4], [0, 5, 3, 4], [0, 0, 1, 4]], 'sad': [[5, 3, 0, 4], [3, 0, 1, 4], [5, 2, 3, 0], [3, 4, 5, 5]], 'joy': [[0, 3, 4, 0], [0, 4, 5, 3], [3, 4, 0, 0], [0, 2, 3, 4]]}
LOUD = .15  # how loud a finished styled track is, near the average of the first version


@lru_cache(4096)
def play(kind, midi, d):
    """One note of an instrument; starts and ends at zero, so nothing clicks."""
    n = int(d * SR); t, f = np.arange(n) / SR, hz(midi)
    wave = lambda k: np.sin(2 * np.pi * f * k * t)  # noqa: E731
    if kind in ('pluck', 'bell', 'reed'): x = tone(midi, d, kind)
    elif kind == 'upright': x = sum(wave(k) * np.exp(-t * (2.6 + 2.2 * k)) / k ** 1.5 for k in range(1, 6)) * np.minimum(1, t / .008)
    elif kind == 'sub': x = (wave(1) + .35 * wave(2) + .12 * wave(3)) * np.exp(-t * 1.1) * np.minimum(1, t / .015)
    elif kind == 'tuba': x = sum(wave(k) * a for k, a in ((1, .8), (2, .5), (3, .3), (4, .12))) * np.minimum(1, t / .03) * (.75 + .25 * np.exp(-t * 9))
    elif kind == 'marimba': x = (wave(1) + .3 * wave(3.93) * np.exp(-t * 18)) * np.exp(-t * 7) * np.minimum(1, t / .003)
    elif kind == 'keys': x = np.sin(2 * np.pi * f * t + 1.1 * np.exp(-t * 5) * wave(1) + .25 * np.exp(-t * 16) * wave(7)) * np.exp(-t * 1.7) * (1 + .12 * np.sin(2 * np.pi * 4.5 * t)) * np.minimum(1, t / .006) * .8
    elif kind == 'squeeze': x = sum(wave(k * c) / k ** 1.5 for k in (1, 2, 3, 4) for c in (1, 1.004)) * np.minimum(1, t / .025) * .45
    elif kind == 'whistle': x = np.sin(2 * np.pi * f * t + .9 * np.minimum(1, t / .3) * np.sin(2 * np.pi * 5.3 * t)) * np.minimum(1, t / .045) * .75
    elif kind == 'twang': x = sum(np.sin(2 * np.pi * f * k * t + .02 * k * np.sin(2 * np.pi * 5.6 * t)) * np.exp(-t * (1.6 + 1.1 * k)) * np.sin(k * .55) / k ** .9 for k in range(1, 9)) * np.minimum(1, t / .003) * 1.1
    elif kind == 'pad': x = tone(midi, d, 'pad')
    else: raise SystemExit(f'unknown instrument "{kind}"')
    end = min(n, int(min(.06, d / 3) * SR))
    x[n - end:] *= np.cos(np.linspace(0, np.pi / 2, end)) ** 2
    return x


@lru_cache(64)
def hit(kind):
    """Light percussion."""
    d = {'ride': .16, 'brush': .2, 'kick': .28, 'snare': .13}.get(kind, .08); t = np.arange(int(d * SR)) / SR
    noise = np.random.default_rng(sum(map(ord, kind))).standard_normal(len(t))
    if kind == 'kick': x = sweep(110, 52, d, .03) * np.exp(-t * 14) * 2.2
    elif kind == 'wood': x = (np.sin(2 * np.pi * 880 * t) + .4 * np.sin(2 * np.pi * 1390 * t)) * np.exp(-t * 60) * .55
    elif kind == 'rim': x = (np.sin(2 * np.pi * 1700 * t) + .6 * np.sin(2 * np.pi * 520 * t)) * np.exp(-t * 85)
    else:
        lo, hi, fall = {'ride': (6000, 12000, 28), 'brush': (2200, 9000, 20), 'shaker': (5000, 11000, 55), 'snare': (1300, 7000, 34)}[kind]
        x = band(noise, lo, hi) * np.exp(-t * fall) * .7
    return x * np.minimum(1, t / (.012 if kind in ('brush', 'shaker') else .002)) * np.minimum(1, (d - t) / .01)


def motif(r, beats):
    """A small tune of its own: (position, scale steps from the chord's root, length), then room for the voice."""
    spots = np.arange(0, beats, .5); w = np.where(spots % 1 == 0, 1.0, .7)
    at = np.sort(r.choice(spots, size=min(len(spots) - 2, int(r.integers(2, 5))), replace=False, p=w / w.sum()))
    step, out = int(r.choice([0, 2, 4, 7])), []
    for i, a in enumerate(at):
        gap = (at[i + 1] if i + 1 < len(at) else beats) - a
        out.append((float(a), step, float(min(gap, 1.5)) * .95))
        step = int(np.clip(step + r.choice([-3, -2, -1, -1, 1, 1, 2, 3]), -1, 9))
    return out


def styled(q, shots, seconds):
    if q['style'] not in STYLES: raise SystemExit(f'unknown tune style "{q["style"]}"; known: {", ".join(STYLES)}')
    st, r = STYLES[q['style']], np.random.default_rng(q['seed'])
    beat, key, beats, lead = 60 / q['bpm'], q['key'], st['beats'], q.get('lead') or st['lead']
    pick = lambda a: a[int(r.integers(len(a)))]  # noqa: E731
    two = lambda a: [a[i] for i in r.permutation(len(a))[:2]]  # noqa: E731
    chords = {m: sum(two(CHORDS[m] if m in CHORDS else st['chords']), []) for m in FEEL}
    lines, comps, drums, tunes_ = two(st['lines']), two(st['comps']), pick(st['drums']), [motif(r, beats) for _ in range(3)]
    form = pick([(0, 0, 1, None), (0, 1, 0, None), (0, None, 1, 2), (0, 1, None, 2)])  # which motif each bar of four plays
    out, bar = np.zeros(int((seconds + 6) * SR)), beats * beat
    spans, cur = [], 'light'  # (start, mood), one per change of mood
    for s in shots:
        cur = s.get('tune', cur)
        if cur != 'off' and cur not in FEEL: raise SystemExit(f'unknown tune mood "{cur}"; known: {", ".join(FEEL)}, off')
        if not spans or spans[-1][1] != cur: spans.append((s['start'], cur))
    edges = [a for a, _ in spans[1:]] + [seconds + 5]

    def swung(p): return (int(p) + (st['swing'] + (p % 1 - .5) * (1 - st['swing']) * 2 if p % 1 >= .5 else p % 1 * 2 * st['swing'])) * beat

    def put(t, x, g):
        a = int(max(0, t) * SR)
        if a < len(out): out[a:a + len(x)] += x[: len(out) - a] * g
    for (start, mood), stop in zip(spans, edges, strict=True):  # a new mood starts its own phrase exactly on its shot
        if mood == 'off': continue
        bass, comp, perc, pad, busy = FEEL[mood]
        scale = {'tense': HARMONIC, 'sad': MINOR if st['scale'] is HARMONIC else MAJOR}.get(mood, st['scale'])
        note = lambda d, o=0: key + 12 * o + scale[d % 7] + 12 * (d // 7)  # noqa: B023,E731

        def add(p, kind, m, g, beats_long, wide=0.0):
            t = t0 + swung(p); room = min(stop, seconds + 1) - t  # noqa: B023
            if room > .08: put(t + wide, play(kind, int(m), round(min(max(.12, beats_long * beat), room + .2), 3)), g * r.uniform(.88, 1.06))  # noqa: B023
        for n in range(int(np.ceil((min(stop, seconds) - start) / bar))):
            t0, root = start + n * bar, chords[mood][n % 8]
            line, hits = lines[n // 4 % 2], comps[n // 4 % 2]
            if mood == 'sad': line, hits = [(0, 0, 1, beats * .9)], hits[:1]
            if mood == 'tense': line, hits = line[:: 2] if len(line) > 2 else line, hits[-1:]
            for p, d, g, long in line: add(p, st['bass'], note(root + d), bass * g, long)
            for p, ds, g, long in hits:
                for i, d in enumerate(ds): add(p, st['comp'], note(root + d, 1), comp * g / len(ds) ** .4, long * (1.8 if mood == 'sad' else 1), i * .006)
            if pad + st['pad']:
                for d in (0, 2, 4): add(0, 'pad', note(root + d, 1), pad + st['pad'], beats + .4 / beat)
            for p, kind, g in drums:
                if perc and t0 + swung(p) < min(stop, seconds): put(t0 + swung(p), hit(kind), perc * g * r.uniform(.8, 1.1))
            which = form[n % 4]
            if which is None: continue
            for i, (p, d, long) in enumerate(tunes_[which]):
                if r.random() > busy and i: continue
                if mood == 'tense' and i > 1: break
                add(p, lead, note(root + d, 2 if key < 50 else 1), .30, long * (1.5 if mood == 'sad' else 1))
    if spans[-1][1] != 'off':
        close = shots[-1]['start'] + shots[-1]['dur'] - .9
        third = 3 if spans[-1][1] == 'tense' or st['scale'] is HARMONIC else 4
        for i, m in enumerate((0, third, 7)): put(close + i * .02, play('bell', key + 12 + m, 1.4), .28)
    return level(out[: int(seconds * SR)])


def level(x):
    """The same loudness for every style, counting mostly what a phone can play; rounded peaks, never over .95."""
    body = np.abs(x).max()
    if body < 1e-9: return x.astype(np.float32)
    k, g = SR // 10, .5 / body
    for _ in range(6):
        y = .95 * np.tanh(x * g)
        f = np.fft.rfftfreq(len(y), 1 / SR); heard = np.fft.irfft(np.fft.rfft(y) * f / np.hypot(f, 120), len(y))
        e = np.mean(heard[: len(y) // k * k].reshape(-1, k) ** 2, axis=1); g *= LOUD / np.sqrt(e[e > e.max() * 1e-3].mean())
    return (.95 * np.tanh(x * g)).astype(np.float32)


def from_name(name):
    """A tune for a film that has none: the same folder name always gives the same one."""
    h = hashlib.sha256(name.encode('utf-8')).digest(); style = list(STYLES)[h[0] % len(STYLES)]; lo, hi = STYLES[style]['bpm']
    return {'seed': int.from_bytes(h[1:4], 'big'), 'bpm': lo + h[4] % (hi - lo + 1), 'key': 40 + h[5] % 8, 'lead': STYLES[style]['lead'], 'style': style}
