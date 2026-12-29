"""Gives every dad line of sample 8 the same voice and keeps its acting (Chatterbox VC, MIT; the target is our own synthetic take, not a person)."""
from pathlib import Path

import soundfile as sf
import torch

torch.zeros(1).cuda()
from chatterbox.vc import ChatterboxVC  # noqa: E402

H = Path(__file__).parent
D = H.parents[1] / 'raw/voice-lab/takes/design'
m = ChatterboxVC.from_pretrained('cuda')
m.set_target_voice(str(D / 'c02_2.wav'))
for n in 'c01_0 c02_2 c03_2 c05_1 c06_2 c07_1 c08_1 c10_0'.split():
    torch.manual_seed(7)
    sf.write(H / 'onevoice' / f'{n}.wav', m.generate(str(D / f'{n}.wav')).squeeze().cpu().numpy(), m.sr)
