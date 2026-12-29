"""Voice identity between lines, not pitch: cosine of WeSpeaker ResNet34 embeddings (CC-BY 4.0). 1 = same voice; short or shouted lines score lower even for one person.
identity.py <name=wav,wav,...> ... prints each file against the average of the others, and the median of all pairs."""
import subprocess
import sys
from pathlib import Path

import numpy as np
import onnxruntime
import torch
import torchaudio.compliance.kaldi as kaldi

net = onnxruntime.InferenceSession(str(Path(__file__).parent / 'models/spk/resnet34.onnx'), providers=['CPUExecutionProvider'])


def read(f, a=0, b=None):
    cut = ['-ss', str(a)] + (['-t', str(b - a)] if b else [])
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', *cut, '-i', str(f), '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)


def emb(x):
    k = kaldi.fbank(torch.from_numpy(x.copy())[None] * 32768, num_mel_bins=80, frame_length=25, frame_shift=10, sample_frequency=16000, window_type='hamming', dither=0)
    e = net.run(None, {net.get_inputs()[0].name: (k - k.mean(0))[None].numpy()})[0][0]
    return e / np.linalg.norm(e)


def table(E):
    E = np.array(E); C = E @ E.T
    rest = [float(e @ (m := E.sum(0) - e) / np.linalg.norm(m)) for e in E]
    return C, rest


if __name__ == '__main__':
    for g in sys.argv[1:]:
        name, files = g.split('='); files = files.split(',')
        C, rest = table([emb(read(f)) for f in files])
        print(f'{name}: median pair {np.median(C[np.triu_indices(len(C), 1)]):.2f}')
        for f, r in zip(files, rest): print(f'   {Path(f).stem:8} vs rest {r:.2f}')
