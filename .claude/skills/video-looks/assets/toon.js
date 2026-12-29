'use strict';
// Cartoon and old-cinema looks. Ideas from deenukhan/animation-styles (toon-and-paper/toon.tsx,
// graphic-and-cinema) and Vincentwei1021/mg-styles-15 (style 01), both MIT.
const toonType = (color, font = 'Anton', size = 92) => ({ title: { font, weight: 400, size, color }, caption: { font, weight: 400, size: 52, color } });
// The lit and the dark side of a closed shape, clipped to it.
function cel(g, it, light, dark) {
  if (!solid(it)) return;
  g.save(); g.clip(it.path);
  g.fillStyle = dark; g.fillRect(it.box.x + it.box.w * .62, it.box.y, it.box.w * .38, it.box.h);
  g.fillStyle = light; g.beginPath(); g.ellipse(it.box.x + it.box.w * .25, it.box.y + it.box.h * .22, it.box.w * .09, it.box.h * .14, .5, 0, 7); g.fill();
  g.restore();
}

LOOKS.flat_vector = {  // clean shapes, soft long shadow, no outlines
  boil: 0, ...toonType('#22223b'),
  bg(g) { ground(g, '#f2e9e4'); g.fillStyle = '#c9ada7'; g.beginPath(); g.arc(W / 2, 1900, 760, Math.PI, 0); g.fill(); },
  item(g, it, p) {
    pop(g, it, p, () => {
      paint(g, it, { fill: 'rgba(34,34,59,.14)', line: 'rgba(34,34,59,.14)', width: it.w ?? 9, at: [30, 30] });
      paint(g, it, { fill: it.fill || '#4a4e69', line: solid(it) ? null : '#4a4e69', width: (it.w ?? 9) + 5 });
      cel(g, it, 'rgba(255,255,255,.45)', 'rgba(0,0,0,.12)');
    });
  },
};

LOOKS.anime80 = {  // hand-painted cels: hard two-tone shading, sparkle, speed lines
  boil: 0, ...toonType('#fff4d6'),
  bg(g, t) {
    const sky = g.createLinearGradient(0, 0, 0, H); sky.addColorStop(0, '#1b1f5e'); sky.addColorStop(.55, '#a83e7c'); sky.addColorStop(1, '#ffb26b'); g.fillStyle = sky; g.fillRect(0, 0, W, H);
    const r = rng(Math.floor(t * 8) + 3); g.strokeStyle = 'rgba(255,244,214,.4)'; g.lineWidth = 4;
    for (let i = 0; i < 40; i++) { const a = r() * 6.283, d = 620 + r() * 260; g.beginPath(); g.moveTo(W / 2 + Math.cos(a) * d, 920 + Math.sin(a) * d); g.lineTo(W / 2 + Math.cos(a) * 1400, 920 + Math.sin(a) * 1400); g.stroke(); }
  },
  item(g, it, p, t, seed) {
    pop(g, it, p, () => {
      paint(g, it, { fill: it.fill || '#ffe3a3', line: solid(it) ? '#24123a' : it.fill || '#fff4d6', width: (it.w ?? 9) + 2 });
      cel(g, it, '#ffffff', 'rgba(72,24,110,.4)');
    });
    const k = Math.max(0, Math.sin(t * 3 + seed));
    g.save(); g.translate(it.box.x + it.box.w, it.box.y); g.fillStyle = '#fff'; g.beginPath();
    for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, r = i % 2 ? 6 : 34 * k * p; g.lineTo(Math.cos(a) * r, Math.sin(a) * r); }
    g.fill(); g.restore();
  },
  post(g) { grain(g, '#fff4d6', .05, 2, 33, .5); },
};

// Flicker, scratches and dust, redrawn a few times a second.
function oldFilm(g, t) {
  const r = rng(Math.floor(t * 12) + 7);
  g.fillStyle = `rgba(255,240,200,${r() * .07})`; g.fillRect(0, 0, W, H);
  g.strokeStyle = 'rgba(245,240,225,.45)'; g.lineWidth = 2;
  for (let i = 0; i < 3; i++) { const x = r() * W; g.beginPath(); g.moveTo(x, 0); g.lineTo(x + r() * 20 - 10, H); g.stroke(); }
  g.fillStyle = 'rgba(10,8,6,.7)'; for (let i = 0; i < 24; i++) { g.beginPath(); g.arc(r() * W, r() * H, r() * 6, 0, 7); g.fill(); }
  grain(g, '#000', .12, 3, 1 + Math.floor(t * 12) % 4, .45); vignette(g, .75);
}

LOOKS.silent_film = {  // white on black, an ornate frame for the words
  boil: 0, ...toonType('#e9e4d4', 'Serif', 84),
  bg(g) {
    ground(g, '#12110f');
    g.strokeStyle = '#e9e4d4';
    for (const [inset, w] of [[60, 5], [80, 2]]) { g.lineWidth = w; g.strokeRect(inset, 1300 + inset - 60, W - 2 * inset, 250 - 2 * (inset - 60)); }
  },
  item(g, it, p) {
    if (solid(it)) { g.save(); g.globalAlpha = clamp(p * 2 - 1); g.fillStyle = '#8d887b'; g.fill(it.path); g.restore(); }
    trace(g, it, p, { width: it.w ?? 7, color: '#e9e4d4' });
  },
  post(g, t) { oldFilm(g, t); },
};

LOOKS.newsreel = {  // grey newsprint pictures under a black headline bar
  boil: 0, title: { font: 'Anton', weight: 400, size: 92, color: '#f4f1e8' }, caption: { font: 'Serif', weight: 400, size: 52, color: '#171614' },
  bg(g, t) {
    ground(g, '#b9b5aa');
    g.save(); g.translate(W / 2, 880); g.rotate(t * .1); g.fillStyle = 'rgba(255,255,255,.14)';
    for (let i = 0; i < 12; i++) { g.rotate(Math.PI / 6); g.beginPath(); g.moveTo(0, 0); g.lineTo(1500, -150); g.lineTo(1500, 150); g.fill(); }
    g.restore(); g.fillStyle = '#171614'; g.fillRect(0, 250, W, 190);
  },
  item(g, it, p) {
    pop(g, it, p, () => paint(g, it, { fill: '#6d6a62', line: '#171614', width: it.w ?? 9 }));
    if (solid(it)) hatch(g, it, p, { gap: 14, width: 3, angle: 0, color: '#2b2a26', alpha: .5, amp: 1 });
  },
  post(g, t) { oldFilm(g, t); },
};
