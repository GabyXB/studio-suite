'use strict';
// Cut paper looks. Ideas from deenukhan/animation-styles (toon-and-paper/paper.tsx, MIT, (c) 2026 Deenu Khan).
const paperTitle = (color, font = 'Serif') => ({ title: { font, weight: 400, size: 88, color }, caption: { font, weight: 400, size: 52, color } });
// A row of small holes along the left and right edge, and scallops across top and bottom.
function lace(g, color) {
  g.fillStyle = color;
  for (let y = 40; y < H; y += 44) for (const x of [38, W - 38]) { g.beginPath(); g.moveTo(x, y - 16); g.lineTo(x + 11, y); g.lineTo(x, y + 16); g.lineTo(x - 11, y); g.fill(); }
  for (let x = 108; x < W - 80; x += 72) for (const y of [120, 1640]) { g.beginPath(); for (let k = -2; k <= 2; k++) g.ellipse(x + Math.sin(k * .5) * 26, y - Math.cos(k * .5) * 26, 6, 26, k * .5, 0, Math.PI * 2); g.fill(); }
}

LOOKS.papercut = {  // one red sheet, everything cut from it, candlelight behind
  boil: 0, ...paperTitle('#ffd9a0'),
  bg(g, t) {
    ground(g, '#8c0f14'); grain(g, '#5a0508', .3, 3, 41, .5);
    const glow = g.createRadialGradient(W / 2, 880, 80, W / 2, 880, 620 + 18 * Math.sin(t * 7));
    glow.addColorStop(0, 'rgba(255,190,90,.55)'); glow.addColorStop(1, 'rgba(255,190,90,0)');
    g.fillStyle = glow; g.fillRect(0, 0, W, H); lace(g, '#f6c275');
  },
  item(g, it, p) {
    pop(g, it, p, () => paint(g, it, { fill: '#ffcf85', line: '#ffcf85', width: it.w ?? 10, shadow: ['rgba(40,0,0,.7)', 6, 8, 10] }));
    if (solid(it)) { const [cx, cy] = centre(it); g.save(); g.translate(cx, cy); g.scale(.55 * p, .55 * p); g.translate(-cx, -cy); g.strokeStyle = '#8c0f14'; g.lineWidth = 12; g.stroke(it.path); g.restore(); }
  },
};

LOOKS.popup = {  // a pop-up book: each piece stands up from its foot and casts on the page
  boil: 0, ...paperTitle('#3a2c22'),
  bg(g) {
    ground(g, '#efe4cc'); grain(g, '#8a7250', .14, 2, 9, .35);
    const fold = g.createLinearGradient(W / 2 - 90, 0, W / 2 + 90, 0);
    fold.addColorStop(0, 'rgba(90,60,30,0)'); fold.addColorStop(.5, 'rgba(90,60,30,.3)'); fold.addColorStop(1, 'rgba(90,60,30,0)');
    g.fillStyle = fold; g.fillRect(W / 2 - 90, 0, 180, H);
  },
  item(g, it, p) {
    if (p <= 0) return;
    const foot = it.box.y + it.box.h, up = back(p);
    g.save(); g.translate(0, foot); g.transform(1, 0, -.55, .35 * up, 0, 0); g.translate(0, -foot);
    paint(g, it, { fill: 'rgba(70,45,20,.22)', line: 'rgba(70,45,20,.22)', width: it.w ?? 9 }); g.restore();
    g.save(); g.translate(0, foot); g.scale(1, up); g.translate(0, -foot);
    paint(g, it, { line: '#fffaf0', width: (it.w ?? 9) + 20 });
    paint(g, it, { fill: it.fill || '#d98a4b', line: it.ink || '#3a2c22', width: it.w ?? 9 });
    g.restore();
  },
};

LOOKS.shadow_puppet = {  // dark leather shapes on rods behind a lit cloth
  boil: 0, ...paperTitle('#2a1206'),
  bg(g, t) {
    ground(g, '#2b1408');
    const lamp = g.createRadialGradient(W / 2, 860, 60, W / 2, 860, 1100 + 24 * Math.sin(t * 5));
    lamp.addColorStop(0, '#ffe0a0'); lamp.addColorStop(.55, '#d98a2c'); lamp.addColorStop(1, '#4a1f08');
    g.fillStyle = lamp; g.fillRect(40, 160, W - 80, 1400); grain(g, '#6a3a10', .3, 2, 13, .35);
  },
  item(g, it, p, t, seed) {
    const [cx] = centre(it), sway = Math.sin(t * 1.6 + seed) * .012;
    g.save(); g.translate(cx, 1700); g.rotate(sway); g.translate(-cx, -1700 + (1 - ease(p)) * 500);
    g.strokeStyle = '#1c0b03'; g.lineWidth = 6; g.beginPath(); g.moveTo(cx, it.box.y + it.box.h); g.lineTo(cx, 1330); g.stroke();
    paint(g, it, { fill: '#1c0b03', line: '#1c0b03', width: (it.w ?? 9) + 6, shadow: ['rgba(60,20,0,.8)', 18, 0, 0] });
    if (solid(it)) { g.save(); g.clip(it.path); hatch(g, it, p, { gap: 46, width: 6, color: it.fill || '#c2541c', seed, amp: 1, alpha: .55 }); g.restore(); }
    g.restore();
  },
};
