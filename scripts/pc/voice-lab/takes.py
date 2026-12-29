"""Many takes of the lines in acting.json: takes.py <custom|design|maya> [--n 6] [--batch 3] [--only 01,09] [--temp T] -> takes/<engine>/<line>_<take>.wav"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

torch.zeros(1).cuda()  # take the GPU before the slow imports
HERE = Path(__file__).parent
a = argparse.ArgumentParser()
a.add_argument('engine', choices=['custom', 'design', 'maya'])
a.add_argument('--n', type=int, default=6)
a.add_argument('--batch', type=int, default=3)
a.add_argument('--only', default='')
a.add_argument('--temp', type=float)
a.add_argument('--set', default='acting')
q = a.parse_args()
cfg = json.loads((HERE / f'{q.set}.json').read_text(encoding='utf-8'))
out = HERE / 'takes' / q.engine
out.mkdir(parents=True, exist_ok=True)


def snap(repo):
    return str(next((HERE / 'hf/hub' / ('models--' + repo.replace('/', '--')) / 'snapshots').iterdir()))


if q.engine == 'maya':
    from snac import SNAC
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    path = snap('maya-research/maya1')
    tok = AutoTokenizer.from_pretrained(path)
    model = AutoModelForCausalLM.from_pretrained(path, device_map={'': 0}, dtype=torch.bfloat16, quantization_config=BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=torch.bfloat16))
    codec = SNAC.from_pretrained(snap('hubertsiuzdak/snac_24khz')).eval().cuda()

    def speak(r, n):
        # prompt ids: start-of-human, BOS, text, end-of-text, end-of-human, start-of-AI, start-of-speech (model card)
        body = tok(f'<description="{r.get("voice", cfg["maya"])}"> {r["maya"]}', add_special_tokens=False).input_ids
        ids = torch.tensor([[128259, 128000, *body, 128009, 128260, 128261, 128257]]).cuda()
        with torch.inference_mode():
            g = model.generate(ids, attention_mask=torch.ones_like(ids), num_return_sequences=n, do_sample=True, temperature=q.temp or .5, top_p=.9,
                               repetition_penalty=1.1, max_new_tokens=900, min_new_tokens=28, eos_token_id=128258, pad_token_id=128258)
            for row in g[:, ids.shape[1]:].tolist():
                c = [t - 128266 for t in (row[:row.index(128258)] if 128258 in row else row) if 128266 <= t <= 156937]
                f = np.array(c[:len(c) // 7 * 7]).reshape(-1, 7) % 4096
                codes = [torch.tensor(f[:, s].reshape(1, -1)).cuda() for s in ([0], [1, 4], [2, 3, 5, 6])]
                yield codec.decode(codes)[0, 0].float().cpu().numpy()[2048:], 24000
else:
    from qwen_tts import Qwen3TTSModel
    name = 'CustomVoice' if q.engine == 'custom' else 'VoiceDesign'
    model = Qwen3TTSModel.from_pretrained(snap(f'Qwen/Qwen3-TTS-12Hz-1.7B-{name}'), device_map='cuda:0', dtype=torch.bfloat16, attn_implementation='sdpa')

    def speak(r, n):
        kw = dict(text=[r['text']] * n, language=['English'] * n, max_new_tokens=r.get('max', 130), temperature=q.temp or 1.0)
        if q.engine == 'custom':
            w, sr = model.generate_custom_voice(speaker=[r.get('speaker', 'Aiden')] * n, instruct=[r['how']] * n, **kw)
        else:
            w, sr = model.generate_voice_design(instruct=[r.get('persona', cfg['persona']) + ' ' + r['how']] * n, **kw)
        for x in w:
            yield x, sr

for r in cfg['lines']:
    if q.only and r['id'] not in q.only.split(','):
        continue
    for first in range(0, q.n, q.batch):
        t = time.time()
        torch.manual_seed(100 + first)
        for i, (x, sr) in enumerate(speak(r, min(q.batch, q.n - first)), first):
            sf.write(out / f"{r['id']}_{i}.wav", np.asarray(x, np.float32), sr)
            print(r['id'], i, round(len(x) / sr, 2), 's', flush=True)
        print('  took', round(time.time() - t, 1), 's; peak GB', round(torch.cuda.max_memory_allocated() / 1e9, 2), flush=True)
