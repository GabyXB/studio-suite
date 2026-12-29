import json, pathlib
A = {"pos": [1.0, 11.6, 32.0], "look": [0.1, 4.5, 0.5]}
def cam(p, l, p2=None, l2=None):
    d = {"pos": p, "look": l}
    if p2: d.update(pos2=p2, look2=l2)
    return d
def line(t, **k): return {"who": "narrator", "text": t, **k}
def sfx(n, t, g=.5): return {"name": n, "t": t, "gain": g}
shots = [
 {"id": "00", "step": 10, "cam": A, "lead": .1, "hold": .1, "lines": [line("This island looks like|a *bath toy.*")],
  "title": ["Looks like a", "bath toy"], "title_at": [-1, 9], "light": "rain",
  "split": {"left": 0, "right": 10, "chips": True, "keys": [[0, 540], [.35, 540], [1.1, 800], [2.0, 300], [2.7, 540]]},
  "sfx": [sfx("boom", 0, .35), sfx("wipe", .4, .25), sfx("wipe", 1.2, .25)]},
 {"id": "01", "step": 10, "cam": A, "lead": .15, "hold": .25, "lines": [line("Ten words|will *fix* it.")],
  "title": ["Ten words", "will fix it"], "title_at": [-1, 9],
  "split": {"left": 0, "right": 10, "keys": [[0, 540], [.15, 540], [.75, 1080]]}, "sfx": [sfx("wipe", .15, .4)]},
]
steps = [
 ("02", "Procedural", "Noise", "col *= .8 + .4\n* fbm(pos)", "Noise.|Nothing is|*one* colour.", cam([4.5, 6.0, 15.5], [.5, 1.9, .8], [3.6, 5.6, 14.6], [.5, 1.9, .8]), {"text": "no image files", "at": "grass", "x": 470, "y": 1290}),
 ("03", "Bump", "Mapping", "n = perturb(n,\n  height(pos))", "Bump.|Bricks|*catch* light.", cam([3.2, 5.2, 13.5], [-.45, 3.5, 0], [2.4, 5.6, 12.6], [-.55, 3.6, 0]), {"text": "not one extra\ntriangle", "at": "brick", "x": 300, "y": 1240}),
 ("04", "Ambient", "Occlusion", "ao = occlude(\n  depth, uv)", "Occlusion.|Corners get|*darker.*", cam([6.4, 6.2, 12.5], [1.0, 2.0, .8], [5.6, 6.0, 11.8], [1.0, 2.0, .8]), {"text": "dark where\nthings touch", "at": "corner", "x": 440, "y": 1270}),
 ("05", "Soft", "Shadows", "lit = pcf(\n  lightMap, p)", "Shadows.|Nothing|*floats* now.", cam([-8, 11, 24], [.2, 2.8, .8], [-6.4, 10.6, 24.5], [.2, 2.8, .8]), {"text": "now it stands", "at": "foot", "x": 560, "y": 1320}),
 ("06", "ACES", "Tone Mapping", "col = aces(\n  col * 1.55)", "Tone mapping.|Now call the|*storm.*", cam([1.0, 11.0, 32.0], [.1, 3.5, .5], [-.5, 10.4, 30.5], [.1, 3.5, .5]), None),
 ("07", "Wet", "Roughness", "gloss = mix(\n  28, 260, wet)", "Roughness.|Everything wet|*shines.*", cam([-3.6, 6.4, 15.5], [-.7, 1.4, 2.6], [-2.6, 5.8, 14.6], [-.7, 1.4, 2.6]), {"text": "wet here,\ndry there", "at": "jetty", "x": 660, "y": 1270}),
 ("08", "Planar", "Reflection", "mirror camera\n  -> texture", "Reflection.|The sea copies|*all* of it.", cam([-3.5, 3.6, 25], [.2, 2.0, 2], [-1.5, 3.4, 24], [.2, 2.0, 2]), {"text": "the light, twice", "at": "water", "x": 520, "y": 1340}),
 ("09", "Distance", "Fog", "mix(col, fog,\n  1-exp(-d*k))", "Fog.|Far things|*fade* away.", cam([-2.0, 10.0, 34], [2.0, 4.0, -6], [0, 9.6, 33], [2.2, 4.0, -6]), {"text": "far goes pale", "at": "far", "x": 650, "y": 900}),
 ("10", "Emissive", "Bloom", "col += blur(\n  bright(col))", "Bloom.|Light the|*lamp.*", cam([3.4, 9.4, 21], [-.3, 5.9, 0], [1.8, 9.0, 20], [-.4, 6.1, 0]), {"text": "light that\nleaks", "at": "lampA", "x": 790, "y": 900, "r": 78}),
 ("11", "Fresnel", "Rim Light", "pow(1-dot(N,V),\n  3.0)", "Rim light.|It traces|*every* edge.", cam([8.5, 5.2, 21], [1.0, 1.8, 2], [7.6, 4.6, 19], [1.4, 1.5, 2.6]), {"text": "every edge", "at": "outline", "x": 640, "y": 1340}),
]
for k, (i, title, italic, code, voice, c, note) in enumerate(steps, 1):
    w = .7
    s = {"id": i, "step": k, "cam": c, "lead": .12, "dur": 2.4, "hold": .12, "wipe": w, "wipe_len": .42, "light": "rain" if k >= 6 else None,
         "card": {"title": title, "italic": italic, "code": code}, "lines": [line(voice)], "sfx": [sfx("wipe", w, .35), sfx(f"note{k}", w + .2, .55)]}
    if not s["light"]: del s["light"]
    if note: s["note"] = {**note, "from": w + .3}
    if k == 5: s["flash"] = [1.5, 1.95]; s["sfx"].append(sfx("thunder", 1.55, .6))
    if k == 7: s["flash"] = [2.0]; s["sfx"].append(sfx("thunder", 2.05, .3))
    if k == 9: s["lamp"] = [0, 1, .85, 1.5]; s["sfx"].append(sfx("boom", w, .4))
    shots.append(s)
shots += [
 {"id": "12", "step": 10, "cam": cam([7.0, 4.2, 18], [1.8, 1.3, 3.4], [5.2, 3.2, 14], [2.2, 1.0, 4.6]), "lead": .35, "dur": 2.8, "hold": .15, "light": "rain",
  "lines": [line("Wait."), line("Trace that rock|*again.*", wait=.3)], "wake": [0, .75, .9, 2.8], "flash": [.25], "sfx": [sfx("thunder", .3, .4), sfx("whale", 1.3, .25)]},
 {"id": "13", "step": 10, "cam": cam([.6, 3.2, 21], [2.1, 1.3, 5.6], [1.1, 2.6, 18.2], [2.2, 1.2, 6]), "lead": 1.0, "dur": 2.9, "hold": .25, "light": "rain",
  "lines": [line("That was never|a *rock.*")], "wake": [.75, 1, 0, 1], "eye": [0, 1, .55, 1.0], "gaze": [0, -1, 1.5, 2.0], "sfx": [sfx("boom", .55, .8), sfx("shimmer", .7, .4)]},
 {"id": "14", "step": 10, "cam": cam([3.0, 6.0, 30], [.4, 3.8, 1], [-1.0, 8.5, 36], [0, 4.2, .5]), "lead": .45, "dur": 3.6, "hold": .3, "light": "rain",
  "lines": [line("Someone built a lighthouse|on a *whale.*")], "wake": 1, "eye": 1, "gaze": [-1, .4, 0, 1], "lift": [0, 1, .1, 2.2], "spout": [0, 1, 1.0, 1.4], "shake": [.15], "flash": [1.6],
  "sfx": [sfx("whale", .05, .7), sfx("splash", 1.05, .65), sfx("thunder", 1.65, .5)]},
 {"id": "15", "step": 10, "cam": cam([-1.0, 8.5, 36], [0, 4.2, .5], [0, 10, 34], [.1, 3.8, .5]), "lead": .2, "dur": 3.0, "hold": .15, "light": "rain", "fly": 0,
  "lines": [line("Save the ten|before he|*rolls over.*")], "wake": 1, "eye": 1, "gaze": .4, "lift": [1, .6], "spout": [1, 0, 0, 1.4], "recap": [.15, 9],
  "sfx": [sfx(f"note{i}", .2 + .11 * i, .28) for i in range(1, 11)]},
 {"id": "16", "step": 10, "cam": cam([0, 10, 34], [.1, 3.8, .5], A["pos"], A["look"]), "lead": .25, "dur": 3.0, "hold": .1, "light": "rain", "fly": 0,
  "lines": [line("Shh.|If he asks,"), ], "wake": [1, 0, .3, 2.0], "eye": [1, 0, .5, 1.6], "gaze": .4, "lift": [.6, 0, 0, 2.2],
  "title": ["Looks like a", "bath toy"], "title_at": [2.65, 99], "split": {"left": 0, "right": 10, "chips": True, "keys": [[0, 0], [2.1, 0], [2.7, 540]]}, "sfx": [sfx("whale", .2, .2), sfx("wipe", 2.1, .4)]},
]
film = {"title": "Bath toy", "scene": "lighthouse", "cast": {"narrator": {"voice": "bm_george", "speed": 1.15}},
        "recap": ["Noise", "Bump", "Occlusion", "Shadows", "Tone mapping", "Roughness", "Reflection", "Fog", "Bloom", "Rim light"], "shots": shots}
pathlib.Path(__file__).with_name("production.json").write_text(json.dumps(film, indent=1), encoding="utf-8")
