'use strict';
// Flat graphic looks. Ideas from deenukhan/animation-styles (info, print-and-abstract) and
// Vincentwei1021/mg-styles-15 (styles 03, 08, 09, 10, 12, 18, 19), both MIT.
const type = (color, font = 'Anton', size = 92) => ({ title: { font, weight: 400, size, color }, caption: { font, weight: 400, size: 52, color } });
const shade = (g, it, stops, p) => {  // fill a closed shape with a top-to-bottom gradient
  if (!solid(it)) return;
  const fill = g.createLinearGradient(it.box.x, it.box.y, it.box.x + it.box.w, it.box.y + it.box.h);
  stops.forEach((c, i) => fill.addColorStop(i / (stops.length - 1), c));
  g.save(); g.globalAlpha *= clamp(p * 1.4); g.fillStyle = fill; g.fill(it.path); g.restore();
};

LOOKS.memphis = {  // eighties confetti: squiggles, dots, hard offset shadows
  boil: 0, ...type('#1b1b1b'),
  bg(g, t) {
    ground(g, '#ffe3ee');
    const r = rng(17), inks = ['#ff5d8f', '#2ec4b6', '#ffbf00', '#5b5bd6'];
    for (let i = 0; i < 70; i++) {
      const x = r() * W, y = r() * H, c = inks[i % 4], a = r() * 6 + t * .4;
      if (Math.abs(y - 340) < 110 || Math.abs(y - 1420) < 90) continue;  // keep the words clean
      g.save(); g.translate(x, y); g.rotate(a); g.strokeStyle = g.fillStyle = c; g.lineWidth = 9; g.beginPath();
      if (i % 3 === 0) { for (let k = 0; k <= 30; k++) g[k ? 'lineTo' : 'moveTo'](k * 3 - 45, Math.sin(k / 30 * Math.PI * 4) * 14); g.stroke(); }
      else if (i % 3 === 1) { g.arc(0, 0, 11, 0, 7); g.fill(); }
      else { g.moveTo(0, -22); g.lineTo(20, 14); g.lineTo(-20, 14); g.closePath(); g.stroke(); }
      g.restore();
    }
  },
  item(g, it, p) {
    pop(g, it, p, () => {
      paint(g, it, { fill: '#1b1b1b', line: '#1b1b1b', width: it.w ?? 9, at: [18, 18] });
      paint(g, it, { fill: it.fill || '#ffbf00', line: '#1b1b1b', width: it.w ?? 9 });
    });
  },
};

LOOKS.sticker = {  // die-cut stickers slapped on, one by one
  boil: 0, ...type('#14213d'),
  bg(g) { ground(g, '#bde0fe'); g.fillStyle = 'rgba(255,255,255,.5)'; for (let y = 30; y < H; y += 60) for (let x = 30; x < W; x += 60) { g.beginPath(); g.arc(x, y, 6, 0, 7); g.fill(); } },
  item(g, it, p, t, seed) {
    const [cx, cy] = centre(it);
    g.save(); g.translate(cx, cy); g.rotate(Math.sin(seed) * .05 + (1 - ease(p)) * .25); g.scale(2 - back(p), 2 - back(p)); g.translate(-cx, -cy); g.globalAlpha = clamp(p * 3);
    paint(g, it, { fill: '#fff', line: '#fff', width: (it.w ?? 9) + 30, shadow: ['rgba(20,33,61,.3)', 18, 6, 14] });
    paint(g, it, { fill: it.fill || '#ff7b54', line: it.ink || '#14213d', width: it.w ?? 9 });
    g.restore();
  },
};

LOOKS.math = {  // a dark plane with a grid; curves are drawn, areas fill faintly after
  boil: 0, ...type('#f4f4f4', 'Serif', 84),
  bg(g) {
    ground(g, '#0e0f13'); g.lineWidth = 2;
    for (let x = 0; x <= W; x += 90) { g.strokeStyle = x === W / 2 ? '#8a9bb0' : '#23374a'; g.beginPath(); g.moveTo(x, 0); g.lineTo(x, H); g.stroke(); }
    for (let y = 60; y <= H; y += 90) { g.strokeStyle = y === 960 ? '#8a9bb0' : '#23374a'; g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); }
  },
  item(g, it, p) {
    const color = it.fill || it.ink || '#58c4dd';
    if (it.fill) { g.save(); g.globalAlpha = .3 * clamp(p * 2 - 1); g.fillStyle = color; g.fill(it.path); g.restore(); }
    trace(g, it, p, { width: it.w ?? 6, color });
    if (p > 0 && p < 1) { const all = it.lines.flat(), [x, y] = all[Math.floor(p * (all.length - 1))]; g.fillStyle = '#ffd866'; g.beginPath(); g.arc(x, y, 13, 0, 7); g.fill(); }
  },
};

LOOKS.isometric = {  // every shape gets depth down to the right and a floor grid
  boil: 0, ...type('#1f2a44'),
  bg(g) {
    ground(g, '#e8ecf5'); g.strokeStyle = '#c9d1e3'; g.lineWidth = 2;
    for (let k = -20; k < 30; k++) for (const s of [.577, -.577]) { g.beginPath(); g.moveTo(0, k * 110); g.lineTo(W, k * 110 + W * s); g.stroke(); }
  },
  item(g, it, p) {
    g.save(); g.translate(0, (1 - back(p)) * -260); g.globalAlpha = clamp(p * 3);
    for (let d = 44; d > 0; d -= 4) paint(g, it, { fill: it.fill || '#5b7cfa', line: it.fill || '#5b7cfa', width: it.w ?? 9, at: [d, d * .577] });
    for (let d = 44; d > 0; d -= 4) paint(g, it, { fill: 'rgba(0,0,30,.06)', line: 'rgba(0,0,30,.06)', width: it.w ?? 9, at: [d, d * .577] });
    paint(g, it, { fill: it.fill || '#8ea4ff', line: '#1f2a44', width: it.w ?? 6 });
    g.restore();
  },
};

LOOKS.bauhaus = {  // primary blocks on off-white
  boil: 0, ...type('#161616'),
  bg(g, t) {
    ground(g, '#efe8da'); const k = back(clamp(t / .7));
    g.fillStyle = '#d93a2b'; g.beginPath(); g.arc(150, 560, 190 * k, 0, 7); g.fill();
    g.fillStyle = '#1d4e9e'; g.fillRect(W - 250 * k, 1010, 250, 330);
    g.fillStyle = '#f2b705'; g.beginPath(); g.moveTo(60, 1340); g.lineTo(330, 1340); g.lineTo(60, 1340 - 270 * k); g.fill();
    g.fillStyle = '#161616'; g.fillRect(0, 1500, W * ease(clamp(t / .9)), 26); grain(g, '#8a7a5a', .1, 2, 14, .35);
  },
  item(g, it, p) {
    pop(g, it, p, () => paint(g, it, { fill: it.fill || '#f2b705', line: '#161616', width: (it.w ?? 9) + 3 }));
  },
};

LOOKS.aurora = {  // drifting light behind frosted glass
  boil: 0, ...type('#ffffff'),
  bg(g, t) {
    ground(g, '#0b1026'); g.save(); g.globalCompositeOperation = 'lighter';
    [['#7c3aed', 0], ['#06b6d4', 2], ['#22c55e', 4], ['#ec4899', 5.2]].forEach(([c, k]) => {
      const x = W / 2 + Math.cos(t * .5 + k) * 420, y = 800 + Math.sin(t * .7 + k * 1.7) * 600, glow = g.createRadialGradient(x, y, 0, x, y, 620);
      glow.addColorStop(0, c + 'aa'); glow.addColorStop(1, c + '00'); g.fillStyle = glow; g.fillRect(0, 0, W, H);
    });
    g.restore();
    g.fillStyle = 'rgba(255,255,255,.1)'; g.strokeStyle = 'rgba(255,255,255,.35)'; g.lineWidth = 3; g.beginPath(); g.roundRect(90, 500, W - 180, 820, 48); g.fill(); g.stroke();
  },
  item(g, it, p) {
    g.save(); g.globalAlpha = clamp(p * 1.4);
    paint(g, it, { fill: 'rgba(255,255,255,.28)', line: '#ffffff', width: it.w ?? 6, shadow: [it.fill || '#a5b4fc', 40, 0, 0] });
    g.restore();
  },
};

LOOKS.synthwave = {  // neon over a moving grid and a striped sun
  boil: 0, ...type('#ffe9fb'),
  bg(g, t) {
    const sky = g.createLinearGradient(0, 0, 0, 1180); sky.addColorStop(0, '#0d0221'); sky.addColorStop(1, '#5b1a6e'); g.fillStyle = sky; g.fillRect(0, 0, W, H);
    const sun = g.createLinearGradient(0, 760, 0, 1180); sun.addColorStop(0, '#ffd319'); sun.addColorStop(1, '#ff2975'); g.fillStyle = sun; g.beginPath(); g.arc(W / 2, 1180, 380, Math.PI, 0); g.fill();
    g.fillStyle = '#4a1560'; for (let i = 0; i < 6; i++) g.fillRect(0, 1000 + i * 32, W, 4 + i * 2.5);
    g.fillStyle = '#12032a'; g.fillRect(0, 1180, W, H - 1180); g.strokeStyle = '#ff2fd0'; g.lineWidth = 3;
    for (let i = 0; i < 12; i++) { const u = ((i + t * .8) % 12) / 12, y = 1180 + u * u * 740; g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); }
    for (let i = -9; i <= 9; i++) { g.beginPath(); g.moveTo(W / 2 + i * 40, 1180); g.lineTo(W / 2 + i * 420, H); g.stroke(); }
  },
  item(g, it, p) {
    if (solid(it)) { g.save(); g.globalAlpha = .75 * clamp(p * 2 - 1); g.fillStyle = '#1a0536'; g.fill(it.path); g.restore(); }
    g.save(); g.shadowColor = it.fill || '#22e3ff'; g.shadowBlur = 34;
    trace(g, it, p, { width: (it.w ?? 9) + 2, color: it.fill || '#22e3ff' }); g.restore();
    trace(g, it, p, { width: 3, color: '#ffffff' });
  },
};

LOOKS.variety = {  // loud show captions: rays, outlined words, everything bounces
  boil: 0,
  title: { font: 'Anton', weight: 400, size: 116, color: '#ffe600', shadow: '#111' },
  caption: { font: 'Anton', weight: 400, size: 60, color: '#ffffff', shadow: '#111' },
  bg(g, t) {
    ground(g, '#ff5a36'); g.save(); g.translate(W / 2, 900); g.rotate(t * .25); g.fillStyle = '#ff8a3d';
    for (let i = 0; i < 16; i++) { g.rotate(Math.PI / 8); g.beginPath(); g.moveTo(0, 0); g.lineTo(1500, -130); g.lineTo(1500, 130); g.fill(); }
    g.restore();
  },
  item(g, it, p, t) {
    const [cx, cy] = centre(it), beat = 1 + .03 * Math.sin(t * 9);
    pop(g, it, p, () => {
      g.translate(cx, cy); g.scale(beat, beat); g.translate(-cx, -cy);
      paint(g, it, { fill: '#111', line: '#111', width: (it.w ?? 9) + 28 });
      paint(g, it, { fill: it.fill || '#ffffff', line: '#ffffff', width: (it.w ?? 9) + 2 });
    });
  },
};

LOOKS.morph = {  // every shape flows out of a circle into itself
  boil: 0, ...type('#f7f3e9'),
  bg(g) { ground(g, '#2d1e5f'); },
  item(g, it, p) {
    if (p <= 0) return;
    const [cx, cy] = centre(it), m = ease(clamp(p)), r = Math.max(it.box.w, it.box.h) * .35, shape = new Path2D();
    it.lines.forEach((l) => l.forEach(([x, y], j) => {
      const a = j / (l.length - 1) * Math.PI * 2 - Math.PI / 2;
      shape[j ? 'lineTo' : 'moveTo'](lerp(cx + Math.cos(a) * r, x, m), lerp(cy + Math.sin(a) * r, y, m));
    }));
    paint(g, { ...it, path: shape }, { fill: it.fill || '#ff6f91', line: it.ink || '#f7f3e9', width: it.w ?? 9 });
  },
};
