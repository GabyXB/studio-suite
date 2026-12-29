"""Cartoon sounds and a sneaky pizzicato bed, made with numpy only. Everything is mono float32 at SR."""
import numpy as np

SR = 48000


def _t(d): return np.arange(int(d * SR)) / SR
def _noise(d, seed=1): return np.random.default_rng(seed).standard_normal(int(d * SR))
def _norm(x, peak=1.0): return (x / (np.abs(x).max() + 1e-9) * peak).astype(np.float32)


def band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(np.fft.rfft(x) * (1 / (1 + (lo / np.maximum(f, 1)) ** 4)) * (1 / (1 + (f / hi) ** 4)), len(x))


def sweep(f0, f1, d, tau): t = _t(d); return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / tau)) / SR)
def _swell(d, at=.5): t = _t(d) / d; return np.where(t < at, t / at, (1 - t) / (1 - at)) ** 2


SFX = {
    'pop': lambda: _norm(sweep(900, 420, .09, .02) * np.exp(-_t(.09) * 45)),
    'whoosh': lambda: _norm(band(_noise(.34, 2), 500, 3200) * _swell(.34, .6)),
    'swish': lambda: _norm(band(_noise(.18, 3), 1200, 6000) * _swell(.18, .5)),
    'thud': lambda: _norm(sweep(150, 48, .34, .04) * np.exp(-_t(.34) * 11) + .35 * band(_noise(.34, 4), 80, 900) * np.exp(-_t(.34) * 40)),
    'step': lambda: _norm(sweep(240, 120, .08, .02) * np.exp(-_t(.08) * 50) + .3 * band(_noise(.08, 5), 300, 2500) * np.exp(-_t(.08) * 90)),
    'boing': lambda: _norm(np.sin(2 * np.pi * np.cumsum(230 + 90 * np.sin(2 * np.pi * 13 * _t(.5)) * np.exp(-_t(.5) * 5)) / SR) * np.exp(-_t(.5) * 6)),
    'ding': lambda: _norm(sum(a * np.sin(2 * np.pi * f * _t(.9)) * np.exp(-_t(.9) * k) for f, a, k in [(1568, 1, 5), (3136, .5, 8), (4704, .2, 13)])),
    'gasp': lambda: _norm(band(_noise(.36, 6), 700, 2600) * _swell(.36, .8)),
    'crunch': lambda: _norm(sum(np.roll(band(_noise(.4, 20 + i), 900, 6500) * np.exp(-_t(.4) * 60), int(i * .055 * SR)) * (1 - i * .12) for i in range(5))),
    'chew': lambda: _norm(sum(np.roll(band(_noise(1.1, 40 + i), 350, 2400) * np.exp(-_t(1.1) * 30), int(i * .23 * SR)) for i in range(4))),
    'squeak': lambda: _norm(sweep(1300, 2300, .16, .06) * _swell(.16, .4)),
    'scratch': lambda: _norm(band(_noise(.32, 7), 700, 4500) * np.abs(np.sin(2 * np.pi * 7 * _t(.32))) * np.exp(-_t(.32) * 3)),
    'slam': lambda: _norm(sweep(120, 40, .5, .03) * np.exp(-_t(.5) * 8) + .7 * band(_noise(.5, 8), 120, 2600) * np.exp(-_t(.5) * 26)),
    'riser': lambda: _norm(band(_noise(.9, 9), 300, 3000) * (_t(.9) / .9) ** 3 + .4 * np.sin(2 * np.pi * np.cumsum(180 + 420 * (_t(.9) / .9) ** 2) / SR) * (_t(.9) / .9) ** 2),
    'tick': lambda: _norm(np.sin(2 * np.pi * 2300 * _t(.05)) * np.exp(-_t(.05) * 130)),
    'shimmer': lambda: _norm(sum(np.roll(np.sin(2 * np.pi * f * _t(.8)) * np.exp(-_t(.8) * 9), int(i * .055 * SR)) for i, f in enumerate([1047, 1319, 1568, 2093]))),
    'womp': lambda: _norm(np.sign(np.sin(2 * np.pi * np.cumsum(196 - 60 * (_t(.6) / .6) + 5 * np.sin(2 * np.pi * 6 * _t(.6))) / SR)) * np.exp(-_t(.6) * 3) * .5 + sweep(196, 130, .6, .3) * np.exp(-_t(.6) * 3)),
}


def rain(d): return _norm(band(_noise(d, 11), 900, 7000), .5)


def _pluck(midi, d=.42):
    t, f = _t(d), 440 * 2 ** ((midi - 69) / 12)
    return sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (6 + 4 * k)) / k ** 1.3 for k in range(1, 6)) * np.minimum(1, t / .003)


def music(seconds, bpm=112):
    """Tiptoe bass on the beat with off-beat plucks; four bars, minor, loops."""
    out, beat = np.zeros(int((seconds + 1) * SR)), 60 / bpm
    bass = [45, 52, 45, 52, 43, 50, 43, 50, 41, 48, 41, 48, 40, 47, 44, 47]
    top = [[60, 64], [60, 64], [59, 62], [59, 62], [57, 60], [57, 60], [56, 59], [56, 62]]
    for i in range(int(seconds / beat)):
        notes = [(i * beat, bass[i % 16], .9)] + [((i + .5) * beat, m, .3) for m in top[(i // 2) % 8]]
        if i % 8 == 7: notes.append(((i + .75) * beat, 71, .22))
        for at, m, g in notes:
            x = _pluck(m); a = int(at * SR); out[a:a + len(x)] += x[: len(out) - a] * g
    return _norm(out[: int(seconds * SR)], .8)
