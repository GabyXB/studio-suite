'use strict';
// Screen, science and abstract looks. Ideas from deenukhan/animation-styles (screens/*,
// print-and-abstract/abstract.tsx, MIT) and Vincentwei1021/mg-styles-15 (styles 07, 20, 22, MIT).
const screenType = (color, font = 'Mono', size = 68) => ({ title: { font, weight: 400, size, color }, caption: { font, weight: 400, size: 42, color } });
// The item painted on a small canvas and blown up again: hard square pixels.
const small = document.createElement('canvas');

LOOKS.pixel_rpg = {  // a village game screen with a dialogue box for the words
  boil: 0, title: { font: 'Mono', weight: 400, size: 68, color: '#ffe66d' }, caption: { font: 'Mono', weight: 400, size: 40, color: '#ffffff' },
  bg(g) {
    ground(g, '#5ec6f2');
    const r = rng(5), cell = 60;
    for (let y = 1200; y < H; y += cell) for (let x = 0; x < W; x += cell) { g.fillStyle = y === 1200 ? '#4caf50' : ['#8d5a3b', '#7a4c31', '#9a6644'][Math.floor(r() * 3)]; g.fillRect(x, y, cell, cell); }
    g.fillStyle = '#fff'; for (const [x, y] of [[120, 520], [780, 640]]) { g.fillRect(x, y, 180, 60); g.fillRect(x + 30, y - 30, 90, 30); }
    g.fillStyle = '#fff'; g.fillRect(70, 1320, W - 140, 200); g.fillStyle = '#1a1c3a'; g.fillRect(82, 1332, W - 164, 176);
  },
  item(g, it, p) {
    const k = 12, m = g.getTransform(), q = small.getContext('2d');
    small.width = W / k; small.height = H / k;
    q.setTransform(m.a / k, m.b / k, m.c / k, m.d / k, m.e / k, m.f / k);
    pop(q, it, p, () => paint(q, it, { fill: it.fill || '#ffd23f', line: '#1a1c3a', width: (it.w ?? 9) + 10 }));
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.imageSmoothingEnabled = false; g.drawImage(small, 0, 0, small.width * k, small.height * k); g.restore();
  },
};

LOOKS.microscope = {  // everything lives under the lens: round field, soft membranes, drifting specks
  boil: 4, ...screenType('#e8f5e0'),
  bg(g, t) {
    ground(g, '#050805');
    const field = g.createRadialGradient(W / 2, 900, 50, W / 2, 900, 620); field.addColorStop(0, '#cfe3b8'); field.addColorStop(1, '#7c9a6a');
    g.fillStyle = field; g.beginPath(); g.arc(W / 2, 880, 460, 0, 7); g.fill();
    const r = rng(77); g.fillStyle = 'rgba(60,90,50,.3)';
    for (let i = 0; i < 46; i++) { const a = r() * 6.283 + t * .06, d = Math.sqrt(r()) * 500; g.beginPath(); g.arc(W / 2 + Math.cos(a) * d, 900 + Math.sin(a) * d + Math.sin(t + i) * 8, 4 + r() * 16, 0, 7); g.fill(); }
  },
  item(g, it, p, t, seed) {
    const color = it.fill || '#3f7d4e', shape = new Path2D();
    it.lines.forEach((l, i) => wobble(l, seed + i, 4).forEach(([x, y], j) => shape[j ? 'lineTo' : 'moveTo'](x, y)));
    g.save(); g.globalAlpha = clamp(p * 1.3); g.lineCap = g.lineJoin = 'round';
    if (solid(it)) { g.fillStyle = color + '66'; g.fill(shape); }
    g.strokeStyle = color; g.lineWidth = (it.w ?? 9) + 12; g.globalAlpha *= .4; g.filter = 'blur(5px)'; g.stroke(shape);
    g.filter = 'none'; g.globalAlpha = clamp(p * 1.3); g.lineWidth = 5; g.strokeStyle = '#24462e'; g.stroke(shape);
    g.restore();
  },
  post(g) { grain(g, '#000', .08, 2, 19, .35); },
};

LOOKS.hud = {  // hologram: thin cyan lines, turning rings, scan lines
  boil: 0, ...screenType('#9ff6ff'),
  bg(g, t) {
    ground(g, '#03121c'); g.strokeStyle = 'rgba(90,220,255,.35)';
    [[520, 2, [6, 18]], [470, 8, [120, 260]], [430, 2, []]].forEach(([r, w, dash], i) => { g.lineWidth = w; g.setLineDash(dash); g.lineDashOffset = t * (i % 2 ? -90 : 60); g.beginPath(); g.arc(W / 2, 900, r, 0, 7); g.stroke(); });
    g.setLineDash([]); g.lineWidth = 5; g.strokeStyle = '#5ae0ff';
    for (const [x, y, dx, dy] of [[50, 200, 1, 1], [1030, 200, -1, 1], [50, 1600, 1, -1], [1030, 1600, -1, -1]]) { g.beginPath(); g.moveTo(x + dx * 90, y); g.lineTo(x, y); g.lineTo(x, y + dy * 90); g.stroke(); }
  },
  item(g, it, p, t) {
    g.save(); g.globalAlpha = .85 + .15 * Math.sin(t * 23);
    if (solid(it)) hatch(g, it, p, { gap: 14, width: 2, angle: 0, color: it.fill || '#5ae0ff', alpha: .5, amp: 0 });
    g.shadowColor = '#5ae0ff'; g.shadowBlur = 22;
    trace(g, it, p, { width: 4, color: '#9ff6ff' });
    g.restore();
    if (p > 0) { g.strokeStyle = 'rgba(159,246,255,.5)'; g.lineWidth = 2; g.strokeRect(it.box.x - 16, it.box.y - 16, it.box.w + 32, it.box.h + 32); }
  },
  post(g, t) { g.fillStyle = 'rgba(0,0,0,.18)'; for (let y = (t * 40) % 8; y < H; y += 8) g.fillRect(0, y, W, 3); },
};

LOOKS.circuit = {  // copper traces on a board, a pulse of current along every outline
  boil: 0, ...screenType('#e9ffd8'),
  bg(g) {
    ground(g, '#0c3b2a'); const r = rng(61); g.strokeStyle = '#1c6b47'; g.fillStyle = '#c9a23f'; g.lineWidth = 6;
    for (let i = 0; i < 60; i++) { const x = Math.round(r() * 18) * 60, y = Math.round(r() * 32) * 60, a = (r() < .5 ? -1 : 1) * (1 + Math.floor(r() * 4)) * 60; g.beginPath(); g.moveTo(x, y); g.lineTo(x + a, y); g.lineTo(x + a + 60, y + 60); g.lineTo(x + a + 60, y + 180); g.stroke(); g.beginPath(); g.arc(x, y, 9, 0, 7); g.fill(); }
    g.fillStyle = 'rgba(5,30,20,.8)'; g.fillRect(90, 260, W - 180, 170); g.fillRect(90, 1360, W - 180, 130);
  },
  item(g, it, p, t) {
    if (solid(it)) { g.save(); g.globalAlpha = clamp(p * 2 - 1); g.fillStyle = '#111c18'; g.fill(it.path); g.restore(); }
    trace(g, it, p, { width: (it.w ?? 9) + 3, color: it.fill || '#e0b64a' });
    if (p >= 1) { g.save(); g.shadowColor = '#fff6b0'; g.shadowBlur = 20; trace(g, it, 1, { width: 6, color: '#fff6b0', dash: [24, 190], alpha: .9 }); g.restore(); }
    for (const l of it.lines) for (const [x, y] of [l[0], l.at(-1)]) if (p > 0) { g.fillStyle = '#e0b64a'; g.beginPath(); g.arc(x, y, 12, 0, 7); g.fill(); }
  },
};

LOOKS.liquid = {  // blobs that breathe and merge
  boil: 0, ...screenType('#ffffff', 'Anton', 92),
  bg(g, t) {
    ground(g, '#1a0b3b');
    g.save(); g.filter = 'blur(40px)';
    ['#ff3d81', '#ff9f1c', '#3a86ff', '#8338ec', '#06d6a0'].forEach((c, i) => { g.fillStyle = c; g.globalAlpha = .65; g.beginPath(); g.arc(W / 2 + Math.cos(t * .6 + i * 1.9) * 380, 900 + Math.sin(t * .8 + i * 2.3) * 620, 200 + 40 * Math.sin(t + i), 0, 7); g.fill(); });
    g.restore();
  },
  item(g, it, p, t, seed) {
    const shape = { ...it, path: new Path2D() };
    it.lines.forEach((l, i) => l.forEach(([x, y], j) => shape.path[j ? 'lineTo' : 'moveTo'](x + Math.sin(t * 3 + y / 46 + seed) * 7, y + Math.cos(t * 2.4 + x / 46) * 7)));
    pop(g, it, p, () => paint(g, shape, { fill: it.fill || '#ffffff', line: it.fill || '#ffffff', width: (it.w ?? 9) + 16, shadow: ['rgba(255,255,255,.55)', 30, 0, 0] }));
  },
};

LOOKS.generative = {  // every outline grows out of hundreds of seeded strands
  boil: 0, ...screenType('#f5f0e8', 'Serif', 84),
  bg(g) { ground(g, '#101014'); },
  item(g, it, p, t, seed) {
    const r = rng(seed), all = it.lines.flat(), inks = [it.fill || '#f2a65a', '#58c4dd', '#f25f5c', '#f5f0e8'];
    g.save(); g.globalCompositeOperation = 'lighter'; g.lineWidth = 1.6;
    for (let i = 0; i < 520 * clamp(p); i++) {
      let [x, y] = all[Math.floor(r() * all.length)], a = r() * 6.283;
      g.strokeStyle = inks[i % 4]; g.globalAlpha = .5; g.beginPath(); g.moveTo(x, y);
      for (let k = 0; k < 6; k++) { a += r() - .5 + Math.sin(t * .5 + i) * .1; x += Math.cos(a) * 9; y += Math.sin(a) * 9; g.lineTo(x, y); }
      g.stroke();
    }
    g.restore();
    trace(g, it, p, { width: 3, color: '#f5f0e8', alpha: .8 });
  },
};
