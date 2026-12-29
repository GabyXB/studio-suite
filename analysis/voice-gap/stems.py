"""Splits speech from music and effects with Demucs htdemucs_ft (MIT). stems.py <out dir> <name=media> ... -> <name>.voice.wav, <name>.bed.wav (44.1 kHz stereo)"""
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

HERE = Path(__file__).parent
import os
os.environ['HF_HOME'] = str(HERE / 'models/hf')
dev = 'cuda' if torch.cuda.is_available() and torch.cuda.mem_get_info()[0] > 3.5e9 else 'cpu'
sys.path.insert(0, str(HERE / 'models/lib'))
from demucs.apply import apply_model  # noqa: E402
from demucs.pretrained import get_model  # noqa: E402

model = get_model('htdemucs_ft').eval()
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
for item in sys.argv[2:]:
    name, src = item.split('=', 1)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-ac', '2', '-ar', '44100', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = torch.from_numpy(np.frombuffer(raw, np.float32).reshape(-1, 2).T.copy())
    m, s = x.mean(), x.std()
    with torch.no_grad():
        y = apply_model(model, ((x - m) / s)[None], device=dev, segment=7, overlap=.25)[0] * s + m
    v = y[model.sources.index('vocals')]
    sf.write(out / f'{name}.voice.wav', v.T.numpy(), 44100)
    sf.write(out / f'{name}.bed.wav', (x - v).T.numpy(), 44100)
    print(name, dev, round(x.shape[1] / 44100, 1), 's', flush=True)
