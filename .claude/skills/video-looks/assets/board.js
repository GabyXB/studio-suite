'use strict';
// Board looks. Colours and ideas from deenukhan/animation-styles, src/styles/drawn/boards.tsx
// (MIT, (c) 2026 Deenu Khan), redone for canvas.

LOOKS.whiteboard = {
  boil: 0,
  title: { font: 'Hand', color: '#1d2b50', weight: 400, size: 104 },
  caption: { font: 'Hand', color: '#1d2b50', weight: 400, size: 70 },
  bg(g) {
    ground(g, '#eef0f2');
    g.fillStyle = '#fbfcfc'; g.fillRect(34, 34, W - 68, H - 150);
    g.lineWidth = 18; g.strokeStyle = '#aeb4bb'; g.strokeRect(34, 34, W - 68, H - 150);
    roundRect(g, 90, H - 116, W - 180, 34, 10, '#8d949c');
    ['#2448c9', '#d8333a', '#1f8a4c'].forEach((c, i) => roundRect(g, 250 + i * 210, H - 140, 150, 28, 12, c));
  },
  item(g, it, p, t, seed) {
    if (it.fill) hatch(g, it, clamp(p * 2 - 1), { gap: 22, width: 12, color: it.fill, seed, alpha: .55 });
    trace(g, it, clamp(p * 1.5), { width: it.w ?? 9, color: it.ink || '#1d2b50', amp: 1.6, seed });
  },
};

LOOKS.chalkboard = {
  boil: 4,
  title: { font: 'Hand', color: '#f6f2e6', weight: 400, size: 104 },
  caption: { font: 'Hand', color: '#f6f2e6', weight: 400, size: 70 },
  bg(g) {
    ground(g, '#1b2925');
    grain(g, '#dfe8e0', .05, 3, 21, .18);
    g.save(); g.filter = 'blur(26px)'; g.globalAlpha = .09; g.strokeStyle = '#dfe8e0'; g.lineWidth = 120; g.lineCap = 'round';
    for (const d of ['M90,340 C300,220 620,250 960,360', 'M60,760 C340,670 700,710 1020,840', 'M80,1500 C380,1400 720,1510 1010,1430']) g.stroke(new Path2D(d));
    g.restore();
  },
  item(g, it, p, t, seed) {
    if (it.fill) hatch(g, it, clamp(p * 2 - 1), { gap: 17, width: 9, angle: 62, color: it.fill, seed, alpha: .8 });
    trace(g, it, p, { width: (it.w ?? 10) + 6, color: it.ink || '#f6f2e6', amp: 3, seed: seed + 5, alpha: .25 });
    trace(g, it, p, { width: it.w ?? 10, color: it.ink || '#f6f2e6', amp: 2.4, seed, alpha: .92 });
  },
  post(g) {
    grain(g, '#1b2925', .16, 3, 9, .75);  // the slate shows through the chalk
    vignette(g, .5);
    g.lineWidth = 46; g.strokeStyle = '#6b4324'; g.strokeRect(23, 23, W - 46, H - 46);
  },
};

LOOKS.notepad = {
  boil: 3,
  title: { font: 'Hand', color: '#2243b8', weight: 400, size: 104 },
  caption: { font: 'Hand', color: '#2243b8', weight: 400, size: 70 },
  bg(g) {
    ground(g, '#fbf9f0');
    g.strokeStyle = '#9fc0e6'; g.lineWidth = 2.6;
    for (let y = 200; y < H; y += 56) { g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); }
    g.strokeStyle = '#e77b82'; g.beginPath(); g.moveTo(126, 0); g.lineTo(126, H); g.stroke();
    g.fillStyle = '#d7d3c5'; g.fillRect(0, 0, W, 94);
    for (let i = 0; i < 11; i++) {
      g.beginPath(); g.ellipse(70 + i * 94, 118, 16, 13, 0, 0, 7); g.fillStyle = '#3a3a3f'; g.fill();
      roundRect(g, 62 + i * 94, 18, 16, 100, 8, '#9a9ea8');
    }
    grain(g, '#666659', .08, 2, 4, .2);
  },
  item(g, it, p, t, seed) {
    if (it.fill) hatch(g, it, clamp(p * 2 - 1), { gap: 13, width: 3, angle: 58, color: it.ink || '#2243b8', seed, amp: 5, alpha: .7 });
    trace(g, it, p, { width: it.w ? it.w / 2 : 4, color: it.ink || '#2243b8', amp: 3.4, seed, passes: 3, alpha: .7 });
  },
};

LOOKS.blueprint = {
  boil: 0,
  title: { font: 'Mono', color: '#eef6ff', size: 66, weight: 400 },
  caption: { font: 'Mono', color: '#eef6ff', size: 42, weight: 400 },
  bg(g) {
    ground(g, '#123f7f');
    for (const [step, width, alpha] of [[30, 1, .22], [150, 2, .34]]) {
      g.strokeStyle = `rgba(214,231,255,${alpha})`; g.lineWidth = width; g.beginPath();
      for (let x = 0; x <= W; x += step) { g.moveTo(x, 0); g.lineTo(x, H); }
      for (let y = 0; y <= H; y += step) { g.moveTo(0, y); g.lineTo(W, y); }
      g.stroke();
    }
    g.lineWidth = 3; g.strokeStyle = '#eef6ff'; g.strokeRect(40, 40, W - 80, H - 80);
    grain(g, '#04163c', .1, 4, 6, .5);
  },
  item(g, it, p) {
    if (it.fill) hatch(g, it, clamp(p * 2 - 1), { gap: 14, width: 2, angle: 45, color: '#eef6ff', amp: 0, alpha: .6 });
    trace(g, it, p, { width: 5, color: '#eef6ff' });
    if (p < 1) return;
    const { x, y, w, h } = it.box;  // dimension lines, computed from the shape
    if (w < 180 || h < 180) return;
    g.strokeStyle = g.fillStyle = '#cfe2ff'; g.lineWidth = 2; g.beginPath();
    g.moveTo(x, y + h + 34); g.lineTo(x + w, y + h + 34); g.moveTo(x, y + h + 18); g.lineTo(x, y + h + 50); g.moveTo(x + w, y + h + 18); g.lineTo(x + w, y + h + 50); g.stroke();
    g.font = '26px Mono'; g.textAlign = 'center'; g.fillText(String(Math.round(w)), x + w / 2, y + h + 66);
  },
};
