'use strict';
// Looks with volume, drawn in 2D: depth by stacked copies and light by gradients. Ideas from
// deenukhan/animation-styles (3d/*, MIT) and Vincentwei1021/mg-styles-15 (style 04, MIT).
const solidType = (color) => ({ title: { font: 'Anton', weight: 400, size: 92, color }, caption: { font: 'Anton', weight: 400, size: 52, color } });
function studio(g, top, bottom) {
  const wall = g.createLinearGradient(0, 0, 0, H); wall.addColorStop(0, top); wall.addColorStop(1, bottom); g.fillStyle = wall; g.fillRect(0, 0, W, H);
}
// A thick slab: darker copies behind, the face on top.
function slab(g, it, color, depth = 30) {
  for (let d = depth; d > 0; d -= 3) paint(g, it, { fill: color, line: color, width: (it.w ?? 9) + 8, at: [d * .5, d], shadow: d === depth ? ['rgba(0,0,0,.35)', 40, 0, 30] : null });
  paint(g, it, { fill: 'rgba(0,0,0,.28)', line: 'rgba(0,0,0,.28)', width: (it.w ?? 9) + 8, at: [2, 4] });
  paint(g, it, { fill: color, line: color, width: (it.w ?? 9) + 8 });
}

LOOKS.bricks = {  // toy building bricks: studs on every surface
  boil: 0, ...solidType('#1d1d1d'),
  bg(g) { ground(g, '#7fc6f2'); g.fillStyle = '#3f9b4a'; g.fillRect(0, 1500, W, H - 1500); g.fillStyle = '#58b263'; for (let x = 45; x < W; x += 90) { g.beginPath(); g.ellipse(x, 1500, 30, 14, 0, 0, 7); g.fill(); } },
  item(g, it, p) {
    const color = it.fill || '#e3352b';
    g.save(); g.translate(0, (1 - out(p)) * -500); g.globalAlpha = clamp(p * 3);
    slab(g, it, color);
    if (solid(it)) { g.save(); g.clip(it.path); for (let y = it.box.y + 30; y < it.box.y + it.box.h; y += 56) for (let x = it.box.x + 30; x < it.box.x + it.box.w; x += 56) {
      g.fillStyle = 'rgba(0,0,0,.25)'; g.beginPath(); g.arc(x + 4, y + 7, 18, 0, 7); g.fill(); g.fillStyle = color; g.beginPath(); g.arc(x, y, 18, 0, 7); g.fill(); g.strokeStyle = 'rgba(255,255,255,.55)'; g.lineWidth = 3; g.beginPath(); g.arc(x, y, 15, 3.4, 5.4); g.stroke();
    } g.restore(); }
    g.restore();
  },
};

LOOKS.glass = {  // a product shot: clear shapes, rim light, a glint that travels, a reflection below
  boil: 0, ...solidType('#eef4ff'),
  bg(g) { studio(g, '#05070d', '#1c2740'); },
  item(g, it, p, t) {
    const color = it.fill || '#8fb8ff', foot = it.box.y + it.box.h;
    g.save(); g.globalAlpha = clamp(p * 1.4) * .14; g.translate(0, 2 * foot + 20); g.scale(1, -1); paint(g, it, { fill: color, line: color, width: it.w ?? 9 }); g.restore();
    g.save(); g.globalAlpha = clamp(p * 1.4);
    if (solid(it)) {
      const body = g.createLinearGradient(it.box.x, 0, it.box.x + it.box.w, 0);
      [[0, 'ee'], [.18, '55'], [.5, '22'], [.82, '55'], [1, 'ee']].forEach(([at, a]) => body.addColorStop(at, color + a));
      g.fillStyle = body; g.fill(it.path);
      g.save(); g.clip(it.path); g.fillStyle = 'rgba(255,255,255,.35)'; const x = it.box.x + ((t * .35) % 1.6 - .3) * it.box.w; g.transform(1, 0, -.3, 1, .3 * foot, 0); g.fillRect(x, it.box.y, 34, it.box.h); g.restore();
    }
    paint(g, it, { line: '#ffffff', width: (it.w ?? 9) * .5, shadow: [color, 26, 0, 0] });
    g.restore();
  },
};

LOOKS.clay = {  // plasticine: soft rounded bodies, thumb dents, stop-motion steps
  boil: 6, ...solidType('#4a2c2a'),
  bg(g) { studio(g, '#ffd9a8', '#f4a261'); },
  item(g, it, p, t, seed) {
    const color = it.fill || '#e76f51', shape = { ...it, w: (it.w ?? 9) + 14, path: new Path2D() };
    it.lines.forEach((l, i) => wobble(l, seed + i, 3).forEach(([x, y], j) => shape.path[j ? 'lineTo' : 'moveTo'](x, y)));
    pop(g, it, p, () => {
      slab(g, shape, color, 24);
      g.save(); g.translate(-7, -9); g.filter = 'blur(9px)'; g.lineCap = g.lineJoin = 'round'; g.lineWidth = 9; g.strokeStyle = 'rgba(255,255,255,.55)'; g.stroke(shape.path); g.restore();
      if (solid(it)) { const r = rng(seed); g.save(); g.clip(shape.path); for (let i = 0; i < 5; i++) { g.fillStyle = 'rgba(0,0,0,.1)'; g.beginPath(); g.ellipse(it.box.x + r() * it.box.w, it.box.y + r() * it.box.h, 20, 12, r() * 3, 0, 7); g.fill(); } g.restore(); }
    });
  },
};

LOOKS.lidar = {  // a laser scan: only the points it hit, under a sweeping beam
  boil: 0, ...solidType('#c8fff4'),
  bg(g, t) {
    ground(g, '#02060a'); g.strokeStyle = 'rgba(60,200,190,.18)'; g.lineWidth = 2;
    for (let i = 1; i < 9; i++) { g.beginPath(); g.ellipse(W / 2, 1420, i * 110, i * 34, 0, 0, 7); g.stroke(); }
    g.fillStyle = 'rgba(80,255,220,.12)'; g.fillRect(0, (t * 620) % H, W, 90);
  },
  item(g, it, p, t, seed) {
    const r = rng(seed), dot = (x, y, a) => { g.fillStyle = `hsla(${150 + y / 12},100%,65%,${a})`; g.fillRect(x - 3, y - 3, 6, 6); };
    const all = it.lines.flat();
    all.slice(0, Math.ceil(all.length * p)).forEach(([x, y]) => dot(x + r() * 8 - 4, y + r() * 8 - 4, 1));
    if (solid(it)) { g.save(); g.clip(it.path); for (let y = it.box.y; y < it.box.y + it.box.h * clamp(p); y += 18) for (let x = it.box.x; x < it.box.x + it.box.w; x += 18) dot(x + r() * 7, y + r() * 7, .35 + .4 * r()); g.restore(); }
  },
};

LOOKS.glossy = {  // shiny toy render: round, saturated, one hard highlight
  boil: 0, ...solidType('#2b1055'),
  bg(g) { studio(g, '#d8c7ff', '#ff9ecb'); },
  item(g, it, p, t, seed) {
    const color = it.fill || '#7c4dff', bob = Math.sin(t * 2 + seed) * 7;
    g.save(); g.translate(0, bob);
    pop(g, it, p, () => {
      slab(g, it, color, 36);
      const light = g.createRadialGradient(it.box.x + it.box.w * .3, it.box.y + it.box.h * .2, 0, it.box.x + it.box.w * .5, it.box.y + it.box.h * .5, Math.max(it.box.w, it.box.h) * .8);
      light.addColorStop(0, 'rgba(255,255,255,.9)'); light.addColorStop(.25, 'rgba(255,255,255,.25)'); light.addColorStop(1, 'rgba(40,0,80,.45)');
      g.save(); g.lineCap = g.lineJoin = 'round';
      if (solid(it)) { g.fillStyle = light; g.fill(it.path); } else { g.translate(-4, -5); g.strokeStyle = 'rgba(255,255,255,.8)'; g.lineWidth = 6; g.stroke(it.path); }
      g.restore();
    });
    g.restore();
  },
};
