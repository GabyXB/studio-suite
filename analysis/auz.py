"""What a line sounds like, in text: length, pitch curve, what a local listener understands. For interjections and delivery.

Usage: uv run --no-project --python 3.12 --with librosa --with faster-whisper --with "av<17" python analysis/auz.py <folder | wav> ...
Curve: ten steps from start to end, in semitones against the line's own median (0). "." = no voice there.
A real "wheee" is about 0.8-1.6 s long, climbs several semitones and falls again; a flat short one reads as "ee".
"""
import sys
from pathlib import Path

import librosa
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from asculta import HOP, SR, load  # noqa: E402


def curve(x):
    f0, voiced, _ = librosa.pyin(x, fmin=65, fmax=1400, sr=SR, frame_length=1024, hop_length=HOP, resolution=.2)
    f0[~voiced] = np.nan
    if np.isfinite(f0).sum() < 4: return None, []
    st = 12 * np.log2(f0 / np.nanmedian(f0))
    return np.nanmedian(f0), [np.nanmedian(p) if np.isfinite(p).any() else np.nan for p in np.array_split(st, 10)]


def main():
    from faster_whisper import WhisperModel
    ear = WhisperModel('small.en', device='cpu', compute_type='int8')
    for arg in map(Path, sys.argv[1:]):
        for f in sorted(arg.glob('*.wav')) if arg.is_dir() else [arg]:
            x, _ = librosa.effects.trim(load(f), top_db=35)
            hz, c = curve(x)
            heard = ' '.join(s.text.strip() for s in ear.transcribe(x, language='en', beam_size=1)[0])
            line = ' '.join('  .' if np.isnan(v) else f'{v:+3.0f}' for v in c)
            print(f'{str(f)[-34:]:34} {len(x) / SR:4.2f}s {hz or 0:4.0f}Hz [{line}] "{heard}"', flush=True)


if __name__ == '__main__':
    main()
