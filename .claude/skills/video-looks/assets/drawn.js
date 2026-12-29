'use strict';
// Drawn and painted looks. Colours and ideas from deenukhan/animation-styles (drawn/*.tsx, MIT,
// (c) 2026 Deenu Khan); crosshatch after artemnovitckii-style density shading in cth9191/animate (MIT).
const paper = (g, color, seed = 8) => { ground(g, color); grain(g, '#7a6a52', .12, 2, seed, .28); };
const hand = (color) => ({ font: 'Hand', weight: 400, size: 104, color });
const handSmall = (color) => ({ ...hand(color), size: 70 });

LOOKS.pencil = {
  boil: 2, title: hand('#3b3833'), caption: handSmall('#3b3833'),
  bg(g) { paper(g, '#fbf8f0'); },
  item(g, it, p, t, seed) {
    if (it.fill) hatch(g, it, clamp(p * 2 - 1), { gap: 9, width: 3.5, angle: -52, color: it.fill, seed, amp: 2, alpha: .75 });
    trace(g, it, p, { width: it.w ?? 3.5, color: it.ink || '#3b3833', amp: 2.2, seed, passes: 2, alpha: .8 });
  },
  post(g) { grain(g, '#fbf8f0', .22, 2, 3, .55); },
};

LOOKS.urban_sketch = {
  boil: 0, title: hand('#23211f'), caption: handSmall('#23211f'),
  bg(g) { paper(g, '#efe7d6'); g.strokeStyle = 'rgba(80,60,40,.25)'; g.lineWidth = 4; g.beginPath(); g.moveTo(W / 2, 0); g.lineTo(W / 2, H); g.stroke(); },
  item(g, it, p, t, seed) {
    if (it.fill) paint(g, { ...it, d: 'Z' }, { fill: it.fill + '66', at: [18 * clamp(p * 2 - 1), 12] });  // the wash misses the line
    trace(g, it, p, { width: it.w ?? 3, color: '#23211f', amp: 1.8, seed });
    trace(g, it, clamp(p * 1.3 - .3), { width: 1.6, color: '#23211f', amp: 3.5, seed: seed + 3, alpha: .7 });
  },
};

LOOKS.crayon = {
  boil: 4, title: hand('#d8342b'), caption: handSmall('#2342e2'),
  bg(g) { paper(g, '#fffdf6', 12); },
  item(g, it, p, t, seed) {
    if (solid(it)) for (const [k, angle] of [[0, -35], [1, 28]]) hatch(g, it, clamp(p * 2 - .6 - k * .3), { gap: 15, width: 13, angle, color: it.fill || '#ffb400', seed: seed + k, amp: 7, alpha: .6 });
    trace(g, it, p, { width: (it.w ?? 9) + 3, color: it.ink || '#1a1a1a', amp: .8, seed: 5 });
  },
  post(g) { grain(g, '#fffdf6', .28, 3, 17, .7); },
};

LOOKS.watercolour = {
  boil: 0, title: hand('#4a3f55'), caption: handSmall('#4a3f55'),
  bg(g) { paper(g, '#fbf8f0', 31); },
  item(g, it, p, t, seed) {
    const color = it.fill || it.ink || '#4f86a8';
    g.save(); g.globalCompositeOperation = 'multiply';
    if (solid(it)) for (let k = 0; k < 4; k++) {  // thin uneven washes; the edge of each keeps pigment
      const shape = new Path2D();
      it.lines.forEach((l, i) => wobble(l, 40 + k * 7 + i, 9, 7).forEach(([x, y], j) => shape[j ? 'lineTo' : 'moveTo'](x, y)));
      g.globalAlpha = .2 * p; g.fillStyle = color; g.fill(shape);
      g.globalAlpha = .16 * p; g.strokeStyle = color; g.lineWidth = 3; g.stroke(shape);
    }
    else { g.filter = 'blur(2px)'; trace(g, it, p, { width: 26, color, amp: 4, seed: 9, alpha: .45 }); }
    g.restore();
  },
};

LOOKS.one_line = {
  boil: 0, title: { font: 'Serif', weight: 400, size: 80, color: '#1a1a1a' }, caption: { font: 'Serif', weight: 400, size: 52, color: '#1a1a1a' },
  bg(g) { ground(g, '#f6f5f0'); this.end = null; },
  item(g, it, p) {
    if (p <= 0) return;
    const from = it.lines[0][0], to = it.lines.at(-1).at(-1), m = g.getTransform();
    if (this.end) {  // the pen never leaves the page: join from where it stopped
      const a = m.inverse().transformPoint(this.end);
      g.beginPath(); g.moveTo(a.x, a.y); g.quadraticCurveTo((a.x + from[0]) / 2, Math.max(a.y, from[1]) + 60, from[0], from[1]);
      g.lineWidth = 5; g.strokeStyle = '#1a1a1a'; g.stroke();
    }
    trace(g, it, p, { width: 5, color: '#1a1a1a' });
    this.end = m.transformPoint({ x: to[0], y: to[1] });
  },
};

LOOKS.line_boil = {
  boil: 2, title: hand('#fffdf6'), caption: handSmall('#fffdf6'),
  bg(g) {
    ground(g, '#6fa49b'); grain(g, '#3f6f68', .25, 8, 2, .35); grain(g, '#bfdfdd', .2, 6, 4, .3);
    g.fillStyle = '#c8574a'; g.fillRect(0, 1300, W, H - 1300);
  },
  item(g, it, p, t, seed) {
    const shape = { ...it, path: new Path2D() };
    it.lines.forEach((l, i) => wobble(l, seed + i, 2.5).forEach(([x, y], j) => shape.path[j ? 'lineTo' : 'moveTo'](x, y)));
    pop(g, it, p, () => {
      paint(g, shape, { fill: it.fill || '#fff4dd' });
      if (solid(it)) { g.save(); g.clip(shape.path); g.translate(it.box.w * .22, it.box.h * .12); g.fillStyle = 'rgba(60,20,40,.22)'; g.fill(shape.path); g.restore(); }
      paint(g, shape, { line: it.ink || '#2b1a1a', width: it.w ?? 9 });
    });
  },
};

LOOKS.crosshatch = {
  boil: 0, title: hand('#2a2118'), caption: handSmall('#2a2118'),
  bg(g) { paper(g, '#efe6d3', 23); },
  item(g, it, p, t, seed) {
    if (solid(it)) {  // tone by density, never a flat fill; the right side gets a second and third direction
      const q = clamp(p * 2 - .7), side = (from) => ({ ...it, path: (() => { const s = new Path2D(); s.rect(it.box.x + it.box.w * from, it.box.y, it.box.w, it.box.h); return s; })() });
      g.save(); g.clip(it.path);
      hatch(g, it, q, { gap: 15, width: 2, angle: 45, color: '#2a2118', seed, amp: 2 });
      for (const [from, angle] of [[.45, -45], [.7, 8]]) { g.save(); g.clip(side(from).path); hatch(g, it, q, { gap: 11, width: 2, angle, color: '#2a2118', seed: seed + angle, amp: 2 }); g.restore(); }
      g.restore();
    }
    trace(g, it, p, { width: it.w ?? 4, color: '#2a2118', amp: 1.5, seed, passes: 2 });
  },
};
