"""D: the dad from one single generation (one-pass take 1), sample 8's girl, same pauses, music and effects as B."""
from pathlib import Path
src = (Path(__file__).parent / 'build_samples.py').read_text(encoding='utf8')
src = src.replace("D / f'{f}.wav')", "(ONE / f'{f[:3]}.wav' if (ONE / f'{f[:3]}.wav').exists() else D / f'{f}.wav'))")
src = src.replace("PLAN = [", "ONE = R / 'raw/voice-lab/takes/onepass1'\nPLAN = [", 1).replace("save('A-doar-pauze.mp3', a)", '')
src = src[:src.index("save('C-pauze")].replace('B-pauze-plus-muzica-si-efecte.mp3', 'D-tata-dintr-o-bucata.mp3')
exec(compile(src, str(Path(__file__).parent / 'build_samples.py'), 'exec'))
