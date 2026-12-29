'use strict';
// Printed looks. Ideas from deenukhan/animation-styles (print-and-abstract/print.tsx, craft.tsx, MIT, (c) 2026 Deenu Khan).
const press = (color, font = 'Serif', size = 88) => ({ title: { font, weight: 400, size, color }, caption: { font, weight: 400, size: 52, color } });
const inside = (g, it, draw) => { g.save(); g.clip(it.path); draw(); g.restore(); };
function frame(g, color, inset, width) { g.strokeStyle = color; g.lineWidth = width; g.strokeRect(inset, inset, W - 2 * inset, H - 2 * inset); }

LOOKS.woodcut = {  // black ink, white gouges following the form
  boil: 0, ...press('#17120d', 'Anton'),
  bg(g) { ground(g, '#e9ddc0'); grain(g, '#17120d', .06, 3, 2, .5); frame(g, '#17120d', 36, 18); },
  item(g, it, p, t, seed) {
    g.save(); g.globalAlpha = clamp(p * 1.4);
    paint(g, it, { fill: '#17120d', line: '#17120d', width: (it.w ?? 9) + 5 });
    if (solid(it)) inside(g, it, () => hatch(g, it, p, { gap: 22, width: 7, angle: -20, color: '#e9ddc0', seed, amp: 9, alpha: .9 }));
    g.restore();
  },
  post(g) { grain(g, '#e9ddc0', .1, 3, 29, .8); },
};

LOOKS.engraving = {  // fine parallel lines, like a banknote
  boil: 0, ...press('#1f2b22'),
  bg(g) { ground(g, '#e7e4d3'); grain(g, '#1f2b22', .05, 1, 4, .4); frame(g, '#1f2b22', 40, 3); frame(g, '#1f2b22', 54, 1.5); },
  item(g, it, p, t, seed) {
    if (solid(it)) inside(g, it, () => {
      hatch(g, it, clamp(p * 1.6 - .4), { gap: 9, width: 2, angle: 0, color: '#1f2b22', seed, amp: 2.5 });
      g.translate(it.box.w * .3, it.box.h * .25); g.beginPath(); g.rect(it.box.x, it.box.y, it.box.w, it.box.h); g.clip();
      hatch(g, it, clamp(p * 1.6 - .6), { gap: 9, width: 1.6, angle: 60, color: '#1f2b22', seed: seed + 1, amp: 2 });
    });
    trace(g, it, p, { width: it.w ?? 3, color: '#1f2b22' });
  },
};

LOOKS.riso = {  // two spot inks that miss each other and multiply where they meet
  boil: 0, ...press('#1d3fbb', 'Anton'),
  bg(g) { ground(g, '#f3eee2'); grain(g, '#8a8270', .12, 2, 6, .4); },
  item(g, it, p) {
    g.save(); g.globalCompositeOperation = 'multiply';
    pop(g, it, p, () => {
      paint(g, it, { fill: '#ff4f7b', line: solid(it) ? null : '#ff4f7b', width: (it.w ?? 9) + 4, at: [-9, 6] });
      paint(g, it, { line: '#1d3fbb', width: it.w ?? 9, at: [7, -5] });
      if (solid(it)) inside(g, it, () => { g.fillStyle = '#1d3fbb'; for (let y = it.box.y; y < it.box.y + it.box.h; y += 16) for (let x = it.box.x + (y % 32 ? 8 : 0); x < it.box.x + it.box.w; x += 16) { g.beginPath(); g.arc(x, y, 1 + 4 * (x - it.box.x) / it.box.w, 0, 7); g.fill(); } });
    });
    g.restore();
  },
  post(g) { grain(g, '#f3eee2', .25, 2, 21, .7); },
};

LOOKS.ukiyo_e = {  // flat pigments, graded sky, a keyline and a red seal
  boil: 0, ...press('#1c2a44'),
  bg(g) {
    ground(g, '#eadfc4');
    const sky = g.createLinearGradient(0, 0, 0, 700); sky.addColorStop(0, '#24497a'); sky.addColorStop(.35, 'rgba(36,73,122,.25)'); sky.addColorStop(1, 'rgba(36,73,122,0)');
    g.fillStyle = sky; g.fillRect(0, 0, W, 700);
    g.fillStyle = '#d8573a'; g.beginPath(); g.arc(830, 560, 110, 0, 7); g.fill();
    for (let row = 0; row < 5; row++) for (let x = -90 + (row % 2) * 90; x < W + 90; x += 180) for (let r = 90; r > 20; r -= 24) { g.beginPath(); g.arc(x, 1600 + row * 62, r, Math.PI, 0); g.fillStyle = '#eadfc4'; g.fill(); g.lineWidth = 7; g.strokeStyle = '#2f5d86'; g.stroke(); }
    g.fillStyle = '#b3261e'; g.fillRect(912, 1330, 74, 120); grain(g, '#8a7250', .12, 2, 11, .4);
  },
  item(g, it, p) {
    g.save(); g.globalAlpha = clamp(p * 1.5);
    paint(g, it, { fill: it.fill || '#e8c06a' });
    g.restore();
    trace(g, it, p, { width: it.w ?? 7, color: '#1c2a44' });
  },
};

LOOKS.art_deco = {  // gold linework over deep green, sunburst behind
  boil: 0, ...press('#e8c577'),
  bg(g, t) {
    ground(g, '#0f2a2a');
    g.strokeStyle = 'rgba(232,197,119,.22)'; g.lineWidth = 5;
    for (let a = -90; a <= 90; a += 9) { const r = (a - 90) * Math.PI / 180; g.beginPath(); g.moveTo(W / 2, 1300); g.lineTo(W / 2 + Math.cos(r) * 1500 * ease(clamp(t / 1.2)), 1300 + Math.sin(r) * 1500 * ease(clamp(t / 1.2))); g.stroke(); }
    frame(g, '#e8c577', 36, 6); frame(g, '#e8c577', 56, 2);
  },
  item(g, it, p) {
    if (solid(it)) { const gold = g.createLinearGradient(0, it.box.y, 0, it.box.y + it.box.h); gold.addColorStop(0, '#f6e2a6'); gold.addColorStop(.5, '#c89b45'); gold.addColorStop(1, '#8a662a'); g.save(); g.globalAlpha = clamp(p * 2 - 1); g.fillStyle = gold; g.fill(it.path); g.restore(); }
    trace(g, it, p, { width: (it.w ?? 9) + 7, color: '#e8c577' });
    trace(g, it, p, { width: 3, color: '#0f2a2a' });
  },
};

LOOKS.stained_glass = {  // coloured panes in black lead, light from behind
  boil: 0, ...press('#f4e7c6'),
  bg(g) {
    ground(g, '#15101c');
    const tones = ['#1d3a6e', '#27507f', '#1c5a66', '#43306a', '#243f74'], r = rng(91), cell = 180;
    const pts = Array.from({ length: 7 }, (_, i) => Array.from({ length: 12 }, (_, j) => [i * cell + (i % 6 ? r() * 90 - 45 : 0), j * cell + (r() * 90 - 45)]));
    for (let i = 0; i < 6; i++) for (let j = 0; j < 11; j++) { g.beginPath(); [pts[i][j], pts[i + 1][j], pts[i + 1][j + 1], pts[i][j + 1]].forEach(([x, y], k) => g[k ? 'lineTo' : 'moveTo'](x, y)); g.closePath(); g.fillStyle = tones[Math.floor(r() * 5)]; g.fill(); g.lineWidth = 10; g.strokeStyle = '#15101c'; g.stroke(); }
  },
  item(g, it, p, t, seed) {
    g.save(); g.globalAlpha = clamp(p * 1.4);
    paint(g, it, { fill: it.fill || '#e8a23a', shadow: [it.fill || '#e8a23a', 40, 0, 0] });
    if (solid(it)) inside(g, it, () => hatch(g, it, 1, { gap: 70, width: 7, angle: 35, color: '#15101c', seed, amp: 12 }));
    trace(g, it, p, { width: (it.w ?? 9) + 9, color: '#15101c' });
    if (!solid(it)) trace(g, it, p, { width: it.w ?? 9, color: it.ink || '#f4c95d' });
    g.restore();
  },
};
