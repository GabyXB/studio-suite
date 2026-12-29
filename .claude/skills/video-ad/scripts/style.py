"""Advert styles: videos/<slug>/ad-style.json (words and pictures only) -> production.json -> the advert builder. Run from the project root:

    uv run python .claude/skills/video-ad/scripts/style.py plan|stills|video|check <folder> [--shot 02 --at 0,1]

Styles: R4 problem first, R5 doubt then the work, R6 giant billboard in a drawn city, v37 absurd escalation ("you ...").
plan and stills never make a voice: a line without a recorded "wav" gets estimated word times. video and check use Kokoro
when "voice" is "kokoro", and stay silent when it is "none" (the default).
"""
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import ad  # noqa: E402

film_builder, sound = ad.film_builder, ad.sound
SOURCE, MARK = 'ad-style.json', 'generated_from'
WORDS_PER_SECOND = 2.3
# the beats of each style, in order; each beat needs "say" (spoken) and "text" (on screen)
BEATS = {
    'R4': ('problem', 'worse', 'stuck', 'turn', 'result', 'end'),
    'R5': ('doubt', 'start', 'work', 'detail', 'end'),
    'R6': ('street', 'giant', 'promise', 'end'),
    'v37': ('hook', 'rule', 'rung1', 'rung2', 'rung3', 'punch', 'turn', 'end'),
}
VOICE = {'voice': 'bm_george', 'speed': 0.95}


def text(words: str, y: int, size: int = 120, t: Any = 0, **more: Any) -> dict[str, Any]:
    return {'kind': 'text', 'pin': True, 'x': 540, 'y': y, 'size': size, 'maxw': 860, 'z': 8,
            'text': words, 'enter': {'t': t}, **more}


def label(words: str) -> dict[str, Any]:
    """The small honest label: an invented scene, demo data."""
    return text(words, 252, 40, -1, font='mono', color='soft', note=True, z=9)


def kind(name: str, x: int = 540, y: int = 960, **more: Any) -> dict[str, Any]:
    return {'kind': name, 'pin': True, 'x': x, 'y': y, **more}


def phone(spec: dict[str, Any], w: int, h: int, y: int, **more: Any) -> dict[str, Any]:
    """The product's screen: the client's own capture ("src" in assets/) or the drawn concert."""
    seen = {'src': spec['src']} if spec.get('src') else {'concert': {'seed': 3, 'hue': 'pink', 'energy': 1}}
    return kind('clip', 540, y, w=w, h=h, r=48, frame=1, **seen, **more)


def concert_screen(**more: Any) -> dict[str, Any]:
    """The drawn concert on the whole frame: the picture that opens the film and comes back at the end."""
    return kind('clip', w=1080, h=1920, z=0, concert={'seed': 3, 'hue': 'pink', 'energy': 1}, **more)


def end_card(spec: dict[str, Any], beat: dict[str, Any]) -> list[dict[str, Any]]:
    back = [concert_screen(dim=0.7)] if spec.get('sound') == 'concert' else []
    return [*back, text(spec['product'], 560, 190, -1), text(beat['text'], 800, 80, 'line1', color='soft'),
            kind('button', 540, 1060, text=spec['action'], w=860, h=170, size=72)]


def r4(spec: dict[str, Any], b: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    wall = {'kind': 'wall', 'light': 0.55, 'hole': False, 'x': 0, 'y': 0, 'z': 0, 'stay': '03'}
    clock = kind('timecode', 540, 1000, a=0, b=spec.get('footage_seconds', 14400), over=1.6, size=120, z=8)
    head = text(b['problem']['text'], 560, 190, -1, maxw=890)
    reticle = kind('reticle', 540, 1010, size=170, lock=0, z=6)
    concert = spec.get('sound') == 'concert'
    hero = phone(spec, 600, 700, 1010, id='hero', iris=0.6, stay='05')
    return {
        # a concert product opens on the concert itself; the pile of footage comes one line later
        'problem': [concert_screen(), head] if concert else [wall, head, clock],
        'worse': [*([wall, clock] if concert else []), text(b['worse']['text'], 600, 170, maxw=890),
                  *([] if concert else [reticle])],
        'stuck': [text(b['stuck']['text'], 740, 170, maxw=890)],
        'turn': [hero, text(spec['product'], 420, 228),
                 text(b['turn']['text'], 580, 72, 'line1', color='soft'),
                 kind('reticle', 540, 1010, size=240, lock=0, z=6, to=[{'t': 0.5, 'dur': 0.7, 'lock': 1}])],
        'result': [text(b['result']['text'], 460, 120),
                   kind('button', 540, 1150, text=spec.get('approve', 'Yes'), w=420, h=130, press='line1.end', z=7)],
        'end': end_card(spec, b['end']),
    }


def r5(spec: dict[str, Any], b: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    pictures = {k: v for k, v in (spec.get('pictures') or {}).items() if k in ('before', 'after')}
    both = lambda p, **more: kind('beforeafter', 540, 800, w=940, h=860, p=p, **pictures, **more)  # noqa: E731
    tag = lambda words, t=0: text(words, 1150, 80, t, font='mono', color='ink')  # noqa: E731
    return {
        'doubt': [both(0), {'kind': 'bubble', 'pin': True, 'x': 540, 'y': 700, 'size': 88, 'maxw': 760, 'z': 8,
                            'text': b['doubt']['text'], 'enter': {'t': -1}}],
        'start': [both(0), tag(b['start']['text'])],
        'work': [both(0, to=[{'t': 0.4, 'dur': 2.4, 'ease': 'soft', 'p': 1}]), tag(b['work']['text'])],
        'detail': [both(1), tag(b['detail']['text'])],
        'end': end_card(spec, b['end']),
    }


def r6(spec: dict[str, Any], b: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    board = {'id': 'screen', 'kind': 'clip', 'x': 0, 'y': 0, 'w': 420, 'h': 746, 'r': 6, 'z': 3, 'stay': '03',
             **({'src': spec['src']} if spec.get('src') else {'concert': {'seed': 5, 'hue': 'pink'}})}
    return {
        'street': [{'kind': 'city', 'x': 0, 'y': 0, 'z': 0, 'stay': '03'}, board,
                   text(b['street']['text'], 370, 96, -1)],
        'giant': [text(b['giant']['text'], 340, 96)],
        'promise': [text(b['promise']['text'], 380, 96)],
        'end': end_card(spec, b['end']),
    }


def v37(spec: dict[str, Any], b: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    shape, rule = spec.get('shape', 'person'), spec.get('rule', {})
    reading = str(rule.get('reading', ''))

    def rung(name: str, seen: int, now: int) -> list[dict[str, Any]]:
        counter = b[name].get('counter')
        out = [text(b[name]['text'], 430, 100),
               kind('swarm', 540, 1030, shape=shape, n=seen, w=900, h=440, seed=4,
                    to=[{'t': 0.2, 'dur': 1.6, 'n': now}])]
        if counter is not None:
            out.append(kind('count', 540, 660, a=b[name].get('from', 0), b=counter, over=1.6, size=130, z=8))
        return out

    return {
        'hook': [text(b['hook']['text'], 560, 130, -1),
                 kind('button', 540, 980, text=spec['mistake'], w=760, h=190, press=0.55)],
        'rule': [kind('gauge', 540, 900, size=330, v=0, label=reading,
                      to=[{'t': 0.2, 'dur': 0.8, 'v': rule.get('needle', 0.2)}]),
                 text(b['rule']['text'], 400, 96)],
        'rung1': rung('rung1', 1, 7),
        'rung2': rung('rung2', 7, 22),
        'rung3': rung('rung3', 22, 56),
        'punch': [kind('gauge', 540, 900, size=330, v=rule.get('needle', 0.2), label=str(rule.get('after', reading)),
                       to=[{'t': 0.7, 'dur': 0.25, 'v': rule.get('needle_after', 0.26)}]),
                  text(b['punch']['text'], 400, 96)],
        'turn': [phone(spec, 540, 700, 980), text(spec['product'], 420, 160),
                 text(b['turn']['text'], 1215, 68, 'line1')],
        'end': end_card(spec, b['end']),
    }


BUILD = {'R4': r4, 'R5': r5, 'R6': r6, 'v37': v37}
# the billboard style has one camera over the city; the others are drawn on the screen itself
CAMERAS = {
    'R4': {'problem': [{'t': 0, 'dur': 0, 'x': 0, 'y': 0, 'zoom': 0.14}, {'t': 0, 'dur': 9, 'ease': 'linear', 'x': 500, 'y': 300, 'zoom': 0.11}]},
    'R6': {'street': [{'t': 0, 'dur': 0, 'x': 0, 'y': 320, 'zoom': 0.82}, {'t': 0.3, 'dur': 2.6, 'ease': 'inout', 'x': 0, 'y': 0, 'zoom': 1.0}],
           'giant': [{'t': 0, 'dur': 3, 'ease': 'soft', 'x': 0, 'y': -40, 'zoom': 1.12}],
           'promise': [{'t': 0, 'dur': 2.5, 'ease': 'soft', 'x': 0, 'y': 40, 'zoom': 1.0}]},
}
MOVES = {'R4': {'result': [{'id': 'hero', 't': 0, 'dur': 0.4, 'ease': 'inout', 'w': 480, 'h': 620, 'y': 940}]},
         'R6': {'giant': [{'id': 'screen', 't': 0.2, 'dur': 1.1, 'ease': 'back', 'w': 600, 'h': 1040, 'r': 56, 'frame': 1, 'y': 130, 'rot': -5}]}}
SOUNDS = {
    'R4': {'stuck': [{'name': 'suck', 't': 0, 'gain': 0.2}], 'turn': [{'name': 'boom', 't': 'line1.end', 'gain': 0.4}],
           'result': [{'name': 'press', 't': 'line1.end', 'gain': 0.4}], 'end': [{'name': 'boom', 't': 0, 'gain': 0.25}]},
    'R5': {'work': [{'name': 'swish', 't': 0.4, 'gain': 0.25}]},
    'R6': {'giant': [{'name': 'whoosh', 't': 0.2, 'gain': 0.4}]},
    'v37': {'hook': [{'name': 'press', 't': 0.55, 'gain': 0.5}], 'punch': [{'name': 'tick', 't': 0.7, 'gain': 0.5}]},
}
# the bed under the voice, by beat; a beat not named here plays 'drop'. 'concert' adds a singing crowd, for concerts only
BED = {'problem': 'far', 'doubt': 'far', 'street': 'far', 'hook': 'far', 'worse': 'far', 'start': 'search',
       'rule': 'search', 'rung1': 'search', 'stuck': 'search'}
DEFAULT_DUR = {'problem': 3.4, 'worse': 3.2, 'stuck': 3.0, 'end': 3.2, 'work': 3.6, 'giant': 3.2}


def expand(spec: dict[str, Any]) -> dict[str, Any]:
    """The production.json of one advert. Words and pictures come from spec, the staging from the style."""
    style = spec.get('style')
    if style not in BEATS:
        raise ValueError(f'unknown style "{style}"; use {", ".join(BEATS)}')
    need = ['title', 'product', 'action', 'beats', *(['mistake'] if style == 'v37' else [])]
    if missing := [k for k in need if not spec.get(k)]:
        raise ValueError(f'{SOURCE} has no {", ".join(missing)}')
    b = spec['beats']
    if bad := [n for n in BEATS[style] if not (b.get(n, {}).get('say') and b.get(n, {}).get('text'))]:
        raise ValueError(f'style {style} needs "say" and "text" for the beats: {", ".join(bad)}')
    pictures = spec.get('pictures') or {}
    if style == 'R5' and not (pictures.get('before') and pictures.get('after')):
        if pictures:
            raise ValueError('R5 needs both pictures, "before" and "after", or none')
        if not spec.get('example'):
            raise ValueError('the drawn room is invented: give two real pictures, or set "example"')
    if style == 'v37' and not spec.get('example'):
        raise ValueError('the escalation is an invented story: set "example"')
    seen = BUILD[style](spec, b)
    concert, names = spec.get('sound') == 'concert', BEATS[style]
    # a spoken film is as long as its lines; a silent one needs the length of each shot
    voiced = spec.get('voice') == 'kokoro' or any(b[n].get('wav') for n in names)
    shots = []
    for i, name in enumerate(BEATS[style], 1):
        els = seen[name]
        if spec.get('example'):
            els = [*els, label(spec['example'])]
        first, last = i == 1, i == len(names)
        bed = 'crowd' if concert and first else 'end' if concert and last else BED.get(name, 'drop')
        line = {'who': 'guide', 'text': b[name]['say'], **{k: b[name][k] for k in ('wav', 'eleven') if b[name].get(k)}}
        shot: dict[str, Any] = {'id': f'{i:02d}', 'bed': bed, 'music': 1.7 if first or last else 1.2,
                                'lines': [line], 'els': els}
        pace(shot, voiced, last)
        if not voiced:
            shot['dur'] = b[name].get('dur', DEFAULT_DUR.get(name, 2.6))
        if concert and first:
            shot['sfx'] = [{'name': 'roar', 't': 0, 'gain': 0.27}]
        if cam := CAMERAS.get(style, {}).get(name):
            shot['cam'] = cam
        if moves := MOVES.get(style, {}).get(name):
            shot['moves'] = moves
        if sfx := SOUNDS.get(style, {}).get(name):
            shot['sfx'] = [*shot.get('sfx', []), *sfx]
        shots.append(shot)
    return {MARK: SOURCE, 'style': style, 'title': spec['title'], 'product': spec['product'],
            'profile': spec.get('profile', 'ad30' if style == 'v37' else 'ad20'),
            'voice': spec.get('voice', 'none'), 'cast': {'guide': spec.get('cast', VOICE)},
            'music_level': 0.085, 'duck': 0.65, 'eleven_mode': 'scene',
            **({'palette': spec['palette']} if spec.get('palette') else {}), 'shots': shots}


def pace(shot: dict[str, Any], voiced: bool, last: bool) -> None:
    """Silence around a line. A recorded take already has its own pauses; a line made alone gets a short one."""
    recorded = bool(shot['lines'][0].get('wav'))
    lead, hold = (0, 0) if recorded else (0.1, 0.2) if voiced else (0.25, 0.45)
    shot.update(lead=lead, hold=1.2 if voiced and last else hold)


def keep_voices(film: dict[str, Any], old: dict[str, Any]) -> None:
    """The panel writes paid voices and the chosen take into production.json; a rebuild must not lose them."""
    film.update({k: old[k] for k in ('eleven_mode', 'eleven_takes', 'eleven_use') if k in old})
    said = {(s['id'], x['text']): x for s in old.get('shots', []) for x in s.get('lines', [])}
    for i, shot in enumerate(film['shots'], 1):
        line = shot['lines'][0]
        before = said.get((shot['id'], line['text']), {})
        if 'wav' not in line and str(before.get('wav', '')).startswith('voice/eleven-'):
            line['wav'] = before['wav']
            shot.pop('dur', None)
            pace(shot, True, i == len(film['shots']))


def write(folder: Path) -> dict[str, Any]:
    film = expand(json.loads((folder / SOURCE).read_text(encoding='utf-8')))
    target = folder / 'production.json'
    if target.exists():
        old = json.loads(target.read_text(encoding='utf-8-sig'))
        if old.get(MARK) != SOURCE:
            sys.exit(f'{target} was not made by style.py; it stays as it is. Use another folder.')
        keep_voices(film, old)
    target.write_text(json.dumps(film, ensure_ascii=False, indent=1), encoding='utf-8')
    return film


def silent(words: str) -> tuple[Any, list[dict[str, Any]]]:
    """A line nobody has said yet: silence of a calm reader's length, with even word times."""
    parts = words.replace('*', '').replace('|', ' ').split()
    secs = max(0.9, len(parts) / WORDS_PER_SECOND)
    times = [{'w': w, 's': secs * i / len(parts), 'e': secs * (i + 1) / len(parts)} for i, w in enumerate(parts)]
    return np.zeros(int(secs * sound.SR)), times


spoken = film_builder.say
SPEAK = False  # set for video and check of a film with "voice": "kokoro"


def say(line: dict[str, Any], who: dict[str, Any], folder: Path) -> Any:
    return spoken(line, who, folder) if line.get('wav') or SPEAK else silent(line['text'])


def rules(film: dict[str, Any], shots: list[dict[str, Any]], seconds: float, claims: str) -> list[tuple[str, bool, str]]:
    """What can be checked without the finished film: (name, passed, what was seen)."""
    said = ' '.join(x['text'] for s in film['shots'] for x in s.get('lines', []))
    els = [e for s in film['shots'] for e in s.get('els', [])]
    shown = ' '.join(str(e.get(k, '')) for e in els for k in ('text', 'label', 'b'))
    found = sorted({w for w in re.findall(r"\d[\d.,:]*\d|\d|[^\W\d_]+", f'{said} {shown}'.lower()) if w[0].isdigit() or w in ad.NUMBERS})
    missing = [w for w in found if not re.search(rf'(?<!\w){re.escape(w)}(?!\w)', claims.lower())]
    name = film['product'].lower()
    named = next((q['start'] for s, q in zip(film['shots'], shots, strict=True)
                  if name in ' '.join([*(x['text'] for x in s['lines']), *(str(e.get('text', '')) for e in s['els'])]).lower()), None)
    out = [('every number has a row in claims.md', bool(claims) and not missing, ', '.join(missing) or ', '.join(found))]
    where = 'never' if named is None else f'at {named:.1f} of {seconds:.1f} s'
    if film['style'] == 'R4':
        out.append(('product stays out of the first half', named is not None and named >= 0.45 * seconds, where))
    elif film['style'] != 'v37':  # v37: the product comes in after the story, as in the reference
        out.append(('product is named by 45% of the film', named is not None and named <= 0.45 * seconds, where))
    else:
        out.append(('product is named before the end card', named is not None and named < shots[-1]['start'], where))
    return out


def report(p: Any, folder: Path) -> bool:
    claims = folder / 'claims.md'
    ok = True
    for name, passed, seen in rules(p.film, p.shots, p.seconds, claims.read_text(encoding='utf-8') if claims.exists() else ''):
        print('OK  ' if passed else 'FAIL', name, seen)
        ok &= passed
    return ok


def check(p: Any, out: Path) -> None:
    ok = report(p, out.parents[1])
    ad.base_check(p, out)
    if not ok:
        sys.exit(1)


def plan(out: Path) -> Any:
    p = ad.plan(out)
    shutil.copy(ad.HERE.parents[1] / 'assets' / 'styles.js', p.work)
    page = (p.work / 'index.html').read_text(encoding='utf-8')
    (p.work / 'index.html').write_text(page.replace('</body>', '<script src="styles.js"></script></body>'), encoding='utf-8')
    return p


def main(args: list[str]) -> None:
    global SPEAK
    if len(args) < 2 or args[0] not in ('plan', 'stills', 'video', 'check'):
        sys.exit(__doc__)
    command, folder = args[0], Path(args[1])
    try:
        film = write(folder)
    except ValueError as e:
        sys.exit(str(e))
    SPEAK = command in ('video', 'check') and film['voice'] == 'kokoro'
    film_builder.say, film_builder.plan, film_builder.check = say, plan, check
    out = ad.version(folder, 'a')
    sys.argv[1:] = [command, str(out), *args[2:]]
    film_builder.main()
    if command == 'plan' and not report(plan(out), folder):
        sys.exit(1)
    if command == 'stills' and (sheet := out / 'build' / 'stills.jpg').exists():
        shutil.copy(sheet, folder / 'build' / 'stills.jpg')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    main(sys.argv[1:])
