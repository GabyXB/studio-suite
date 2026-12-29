"""Compares spoken delivery on separated voice stems. measure.py <words.json> <stems dir> <out.json> <name> ...
Sentences come from Whisper punctuation, pauses from the energy of the voice stem. It counts; it does not judge beauty."""
import json
import sys
from pathlib import Path

import librosa
import numpy as np

SR, HOP = 24000, 240  # 10 ms


def load(p): return librosa.load(p, sr=SR, mono=True)[0]
def db(x): return 20 * np.log10(np.maximum(x, 1e-7))
def frames(x): return db(librosa.feature.rms(y=x, frame_length=960, hop_length=HOP)[0])


def runs(on):
    e = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0]))
    return list(zip(e[::2], e[1::2]))


def film(name, stems, words):
    x = load(stems / f'{name}.voice.wav')
    x = x / (np.percentile(np.abs(x), 99.5) + 1e-9) * .5
    bed = stems / f'{name}.bed.wav'
    raw_v, raw_b = load(stems / f'{name}.voice.wav'), load(bed)
    L = frames(x)
    speech = L > np.percentile(L, 95) - 30
    for a, b in runs(~speech):
        if b - a < 15: speech[a:b] = True   # under 150 ms: stop consonant, not a pause
    for a, b in runs(speech):
        if b - a < 8: speech[a:b] = False
    f0, _, vp = librosa.pyin(x, fmin=70, fmax=800, sr=SR, frame_length=1536, hop_length=HOP, resolution=.2)
    n = min(len(L), len(f0))
    L, speech, f0 = L[:n], speech[:n], f0[:n]
    st = 12 * np.log2(f0 / 100)
    st[~speech | (L < np.percentile(L, 95) - 25)] = np.nan
    S = librosa.stft(x, n_fft=1024, hop_length=HOP)[:, :n]
    P, fr = np.abs(S) ** 2, librosa.fft_frequencies(sr=SR, n_fft=1024)
    def ratio(sl, lo, hi): return 10 * np.log10(P[(fr >= lo) & (fr < hi)][:, sl].sum() / (P[(fr >= 100) & (fr < 1000)][:, sl].sum() + 1e-12) + 1e-9)
    ph = runs(speech)
    gaps = [(b, c) for (_, b), (c, _) in zip(ph, ph[1:])]
    gap = np.array([(c - b) / 100 for b, c in gaps])
    # sentences
    sents, cur = [], []
    for w in words[name]:
        if cur and any(v >= .5 and (cur[-1][0] + cur[-1][1]) / 2 < (b + c) / 200 < (w[0] + w[1]) / 2 for (b, c), v in zip(gaps, gap)): sents.append(cur); cur = []
        cur.append(w)
        if w[2][-1:] in '.!?' and not w[2][:-1].replace(',', '').isdigit(): sents.append(cur); cur = []
    if cur: sents.append(cur)
    ends = [s[-1][1] for s in sents[:-1]]
    between = [g for (b, c), g in zip(gaps, gap) if any(b / 100 - .35 <= e <= c / 100 + .35 for e in ends)]
    inside = [g for (b, c), g in zip(gaps, gap) if not any(b / 100 - .35 <= e <= c / 100 + .35 for e in ends)]
    rows = []
    for s in sents:
        a, b = int(s[0][0] * 100), min(n, int(s[-1][1] * 100) + 5)
        on = speech[a:b]
        t = on.sum() / 100
        if t < .25: continue
        q, l = st[a:b], np.where(on, L[a:b], np.nan)
        ok = np.isfinite(q).sum() > 12
        idx = a + np.flatnonzero(on)
        first = idx[:25]
        wp = []
        for w in s:
            i, j = int(w[0] * 100), max(int(w[1] * 100), int(w[0] * 100) + 5)
            wp.append((np.nanpercentile(st[i:j], 90) if np.isfinite(st[i:j]).sum() > 3 else np.nan, L[i:j].max() if j <= n and i < j else np.nan, w[2]))
        pk = np.array([p[0] for p in wp]); ld = np.array([p[1] for p in wp])
        rows.append(dict(text=' '.join(w[2] for w in s), start=a / 100, dur=t, words=len(s), wps=len(s) / t,
                         st=float(np.nanmedian(q)) if ok else None, rng=float(np.nanpercentile(q, 95) - np.nanpercentile(q, 5)) if ok else None,
                         loud=float(np.nanmedian(l)), loudsd=float(np.nanstd(l)), onset=float(L[first].max() - np.nanpercentile(l, 90)),
                         emph_st=float(np.nanmax(pk) - np.nanmedian(pk)) if np.isfinite(pk).sum() > 2 else None,
                         emph_db=float(np.nanmax(ld) - np.nanmedian(ld)) if len(s) > 2 else None,
                         bright=float(ratio(idx, 2000, 5000)), air=float(ratio(idx, 5000, 10000))))
    g = lambda k: np.array([r[k] for r in rows if r[k] is not None], float)
    sp = np.flatnonzero(speech)
    tot = len(x) / SR
    s400 = 10 * np.log10(np.convolve(10 ** (L / 10), np.ones(30) / 30, 'same'))[sp]
    V, B = frames(raw_v)[:n], frames(raw_b)[:n]
    mean = lambda z: 10 * np.log10(np.mean(10 ** (z / 10)))
    long_gap = np.zeros(n, bool)
    for (b, c), v in zip(gaps, gap):
        if v >= .3: long_gap[b + 5:c - 5] = True
    fall = []
    for _, b in ph:                       # how fast the voice dies at phrase ends
        k = L[max(0, b - 15):b + 30]; top = k[:15].max(); under = np.flatnonzero(k[int(k[:15].argmax()):] < top - 20)
        if len(under): fall.append(under[0] * 10)
    pr = lambda z, p: float(np.percentile(z, p)) if len(z) else None
    d = dict(dur=tot, n_sent=len(rows), wps_film=len(words[name]) / tot, wps_in=len(words[name]) / (len(sp) / 100), wps_p10=pr(g('wps'), 10), wps_p90=pr(g('wps'), 90),
             speech_pct=100 * len(sp) / n, phrase_med=float(np.median([(b - a) / 100 for a, b in ph])), words_line=float(np.median(g('words'))), line_s=float(np.median(g('dur'))),
             gap_between_med=pr(between, 50), gap_between_p10=pr(between, 10), gap_between_p90=pr(between, 90), gap_between_max=float(max(between, default=0)),
             gap_in_med=pr(inside, 50), gap_in_n=len(inside), dead_pct=100 * sum(v for v in gap if v >= .3) / tot,
             hz=float(100 * 2 ** (np.nanmedian(st) / 12)), rng_line=pr(g('rng'), 50), rng_film=float(np.nanpercentile(st, 95) - np.nanpercentile(st, 5)), between_st=float(g('st').std()),
             jump_st=float(np.median(np.abs(np.diff(g('st'))))), loud_line_sd=float(np.median(g('loudsd'))), loud_between_sd=float(g('loud').std()), jump_db=float(np.median(np.abs(np.diff(g('loud'))))),
             emph_st=pr(g('emph_st'), 50), emph_db=pr(g('emph_db'), 50), onset=pr(g('onset'), 50), bright=pr(g('bright'), 50), air=pr(g('air'), 50),
             lra=float(np.percentile(s400, 95) - np.percentile(s400, 10)), crest=float(db(np.percentile(np.abs(x), 99.9)) - mean(L[sp])), fall_ms=pr(fall, 50),
             voice_over_bed=float(mean(V[sp]) - mean(B[sp])), bed_in_gap=float(mean(B[long_gap]) - mean(V[sp])) if long_gap.sum() > 10 else None)
    return dict(summary=d, sentences=rows, gaps=[[b / 100, c / 100] for b, c in gaps])


if __name__ == '__main__':
    words = json.load(open(sys.argv[1], encoding='utf-8'))
    stems, out, names = Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4:]
    res = {k: film(k, stems, words) for k in names}
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    keys = list(next(iter(res.values()))['summary'])
    print(f'{"":15}' + ''.join(f'{k[:9]:>9}' for k in names))
    for k in keys: print(f'{k:15}' + ''.join(f'{(res[f]["summary"][k] if res[f]["summary"][k] is not None else float("nan")):9.2f}' for f in names))
