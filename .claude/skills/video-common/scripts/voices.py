"""Real voices for a film, method D: all lines of one character in ONE Qwen VoiceDesign generation, then cut at the pauses.
python -X utf8 .claude/skills/video-common/scripts/voices.py videos/<slug> [--only who[,who]] [--n 4] [--use who=2] [--dry-run]

Reads production.json: cast[who].persona, and per line text, optional say, and how. Takes are stored as
raw/voice-lab/takes/design/<slug>-<who>-<hash>_<n>.wav; the hash covers text and directions, so unchanged takes are reused.
--n is the total number of takes wanted per character. --use picks a take by hand."""
import argparse
import hashlib
import json
import os
import re
import runpy
import subprocess
import sys
import tempfile
import time
from pathlib import Path

R = Path(__file__).resolve().parents[4]
LAB = R / 'raw/voice-lab'
TAKES = LAB / 'takes/design'
PY = LAB / 'qwen/.venv/Scripts/python.exe'  # has torch, qwen_tts (takes.py) and librosa, onnxruntime, torchaudio (cut_lines.py)
NEED_MIB = 5000
SAME = 'The same person speaks throughout, unhurried, with a clear pause of silence between the lines. '
# With "arc": the livelier takes (measured 2026-12-27) had an acting style and one emotional story, not a calm person and a numbered list.
LIVELY = ('Animated comedy film acting, never neutral, never reading aloud. The same person speaks throughout, with a clear pause of silence between the lines, '
          'and the emotion changes strongly as the story goes on. ')
# the user heard these directions as moaning (delivery.md)
BANNED = re.compile(r'\b(breath(?:y|s|e|es|ed|ing|less\w*|ily)?|sigh(?:s|ed|ing)?|moan(?:s|ed|ing)?|gasp(?:s|ed|ing)?|whisper(?:s|ed|ing|y)?)\b', re.I)


def fail(msg):
    sys.exit(f'voices: {msg}')


def env():
    """The settings of raw/voice-lab/env.sh, for the child processes."""
    return {**os.environ, 'PYTHONUTF8': '1', 'UV_CACHE_DIR': str(LAB / 'uv-cache'), 'HF_HOME': str(LAB / 'hf'),
            'HF_HUB_DISABLE_TELEMETRY': '1', 'HF_HUB_DISABLE_SYMLINKS_WARNING': '1'}


def build(slug, prod, only):
    """One takes.py entry per speaking character: id, max, text, persona, how."""
    said = {}
    for s in prod['shots']:
        for k, line in enumerate(s.get('lines', []), 1):
            said.setdefault(line['who'], []).append((f"shot {s['id']} line {k}", line))
    if unknown := set(only) - set(said):
        fail(f"no lines for {', '.join(sorted(unknown))}; speaking characters: {', '.join(said)}")
    rows, errors = {}, []

    def checked(value, where):
        value = value.strip() if isinstance(value, str) else ''
        if not value:
            errors.append(f'{where} is missing')
        elif found := BANNED.search(value):
            errors.append(f'{where} has "{found[0]}": no breathing or moaning directions (delivery.md)')
        return value

    for who, lines in said.items():
        if only and who not in only:
            continue
        persona = checked(prod.get('cast', {}).get(who, {}).get('persona'), f'cast.{who}.persona').rstrip('. ')
        arc = prod.get('cast', {}).get(who, {}).get('arc')
        arc = checked(arc, f'cast.{who}.arc') if arc else None
        texts, how = [], []
        for i, (where, line) in enumerate(lines, 1):
            text = ' '.join(re.sub(r'[*|]', ' ', line.get('say', line['text'])).split())
            direction = checked(line.get('how') or (arc and 'as in the arc'), f'{where} ({who}) "how"').rstrip(' ')
            texts.append(text)
            how.append(f"{i}. '{' '.join(text.split()[:4])}': {direction}{'' if direction.endswith(('.', '!', '?')) else '.'}")
        text = ' ... '.join(texts)
        # 12 tokens = 1 s of voice; about twice the lengths in takes-films.log, so nothing is cut off (films.json used 620-850)
        cap = max(260, 9 * len(re.findall(r"[\w']+", text)) + 20 * len(lines))
        row = {'max': cap, 'text': text, 'persona': f'{persona}. {LIVELY if arc else SAME}', 'how': arc or 'Direction for each line, in order. ' + ' '.join(how)}
        digest = hashlib.sha1(json.dumps(row, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()[:8]
        rows[who] = {'id': f'{slug}-{who}-{digest}', **row}
    if errors:
        fail('production.json is not ready:\n  ' + '\n  '.join(errors))
    if not rows:
        fail('the film has no spoken lines')
    return rows


def have(take_id):
    """How many takes 0, 1, 2... exist without a gap."""
    n = 0
    while (TAKES / f'{take_id}_{n}.wav').exists():
        n += 1
    return n


def one_at_a_time():
    """The lock of film_builder.py: voices and renders on this computer take turns; it dies with the process."""
    if os.name != 'nt':
        return None
    import msvcrt
    f = open(Path(tempfile.gettempdir()) / 'video-packages-render.lock', 'a+')
    told = False
    while True:
        try:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            return f
        except OSError:
            if not told:
                print('waiting: a film is rendering or other voices are being made', flush=True)
            told = True
            time.sleep(2)


def gpu_free():
    try:
        out = subprocess.run(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits'], capture_output=True, text=True, check=True).stdout
        return int(out.split()[0])
    except (OSError, subprocess.CalledProcessError, ValueError, IndexError) as e:
        fail(f'cannot read free video memory with nvidia-smi: {e}')


def write_set(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'persona': '', 'maya': '', 'lines': rows}, ensure_ascii=False, indent=1), encoding='utf-8')


def generate(slug, start, rows, n):
    """takes.py always numbers from 0, so it writes to <id>.new_<j>; finished takes are then renamed to <id>_<start+j>."""
    run_set, log = LAB / f'sets/{slug}.run.json', LAB / f'sets/{slug}.log'
    write_set(run_set, [{**r, 'id': r['id'] + '.new'} for r in rows])
    print(f'generating {n - start} take(s) for {len(rows)} character(s), about 2-4 min each; log: {log}', flush=True)
    child = [str(PY), '-X', 'utf8', __file__, '--child', str(start), str(LAB / 'takes.py'), 'design', '--n', str(n - start), '--batch', '1', '--set', f'sets/{slug}.run']
    out = subprocess.run([str(PY), str(LAB / 'guard_run.py'), str(log), *child], env=env(), capture_output=True, text=True, encoding='utf-8', errors='replace')
    done = log.read_text(encoding='utf-8', errors='replace') if log.exists() else ''
    for r in rows:  # takes.py prints "<id> <j> <seconds> s" after the file is written
        for j in re.findall(rf"^{re.escape(r['id'])}\.new (\d+) [\d.]+ s", done, re.M):
            os.replace(TAKES / f"{r['id']}.new_{j}.wav", TAKES / f"{r['id']}_{start + int(j)}.wav")
    print(out.stdout.strip())
    if 'STOPPED: low memory' in out.stdout:
        fail('the computer ran out of free RAM (under 1 GB) while loading the voice model; finished takes are kept. Close programs or wait for other renders, then run the same command again.')
    if out.returncode or not re.search(r'^exit 0 ', out.stdout, re.M):
        fail('generation failed; finished takes are kept. Last lines of the log:\n' + '\n'.join(done.strip().splitlines()[-12:]) + out.stderr)


def child(argv):
    """Runs takes.py with its seeds shifted by the number of takes already made, so a new take is not a copy of an old one."""
    import torch
    start, seed = int(argv[0]), torch.manual_seed
    torch.manual_seed = lambda s: seed(s + start)
    sys.argv = argv[1:]
    runpy.run_path(sys.argv[0], run_name='__main__')


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('film', type=Path)
    a.add_argument('--only', default='')
    a.add_argument('--n', type=int, default=4)
    a.add_argument('--use', action='append', default=[], metavar='who=N')
    a.add_argument('--dry-run', action='store_true')
    a.add_argument('--min-free', type=int, default=NEED_MIB, help='MiB of free video memory asked for; under 5000 part of the model may spill into slower system memory')
    q = a.parse_args()
    film = q.film.resolve()
    if not (film / 'production.json').exists():
        fail(f'no production.json in {film}')
    prod = json.loads((film / 'production.json').read_text(encoding='utf-8'))
    rows = build(film.name, prod, [w for w in q.only.split(',') if w])
    use = {}
    for u in q.use:
        who, _, num = u.partition('=')
        if who not in rows or not num.isdigit():
            fail(f"--use {u}: write who=N with who one of {', '.join(rows)}")
        use[who] = int(num)
    todo = {}  # takes already made -> characters that still need more
    for who, r in rows.items():
        made = have(r['id'])
        if who in use:
            if use[who] >= max(made, q.n):
                fail(f'--use {who}={use[who]}: takes are numbered 0 to {max(made, q.n) - 1}')
            if use[who] < made:
                continue  # that take exists: cut it, generate nothing
        if made < q.n:
            todo.setdefault(made, []).append(r)
        print(f"{who}: {r['id']} | {made} take(s) ready, {max(0, q.n - made)} to make | max {r['max']} tokens")
    if q.dry_run:
        print(json.dumps({'persona': '', 'maya': '', 'lines': list(rows.values())}, ensure_ascii=False, indent=1))
        print('dry run: nothing written, nothing generated')
        return
    if not PY.exists():
        fail(f'missing {PY}')
    lock = one_at_a_time() if todo else None
    if todo and (free := gpu_free()) < q.min_free:
        fail(f'only {free} MiB of video memory is free, {q.min_free} MiB is needed. Close the browser and other programs using the GPU, then run again.')
    write_set(LAB / f'sets/{film.name}.json', list(rows.values()))
    for start, group in sorted(todo.items()):
        generate(film.name, start, group, q.n)
    if lock:
        lock.close()
    cut = [str(PY), '-X', 'utf8', str(LAB / 'cut_lines.py'), str(film), *[f"{who}={r['id']}" for who, r in rows.items()]]
    if use:
        cut += ['--use', *[f'{who}={num}' for who, num in use.items()]]
    code = subprocess.run(cut, env=env()).returncode
    print('\nall takes (listen, then choose another with --use who=N):')
    for who, r in rows.items():
        for i in range(have(r['id'])):
            print(f"  {who}={i}  {TAKES / f'{r['id']}_{i}.wav'}")
    if code:
        fail('cutting the takes failed, see above (a higher --n makes more takes)')
    print(f'next: run `plan` again for {film.name}, every length has changed')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--child']:
        child(sys.argv[2:])
    else:
        main()
