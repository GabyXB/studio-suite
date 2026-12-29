'use strict';
// One scene model, many looks. The data says what is drawn and when; a look only says how.
// A look: { bg(g,t), item(g,it,p,t,seed), title:{font,color,size,weight}, caption:{...}, post(g,t), boil }
// boil: the hand-drawn jitter is redrawn every `boil` frames (0 = never).
const LOOKS = {};
const NS = 'http://www.w3.org/2000/svg';
const probe = document.createElementNS(NS, 'path');

// "M..M.." -> one polyline for each subpath (every subpath starts with a capital M), a point every ~8 px.
function polylines(d, step = 8) {
  return d.split(/(?=M)/).filter((s) => s.trim()).map((s) => {
    probe.setAttribute('d', s);
    const len = probe.getTotalLength(), n = Math.max(2, Math.ceil(len / step));
    return Array.from({ length: n + 1 }, (_, i) => { const q = probe.getPointAtLength(len * i / n); return [q.x, q.y]; });
  });
}
const prepared = new Map();
function prepare(d) {
  if (!prepared.has(d)) {
    const lines = polylines(d), xs = lines.flat().map((q) => q[0]), ys = lines.flat().map((q) => q[1]);
    const box = { x: Math.min(...xs), y: Math.min(...ys), w: Math.max(...xs) - Math.min(...xs), h: Math.max(...ys) - Math.min(...ys) };
    prepared.set(d, { path: new Path2D(d), lines, box });
  }
  return prepared.get(d);
}

// Smooth seeded wobble along a polyline: the same seed gives the same shaky hand.
function wobble(pts, seed, amp, wave = 9) {
  const r = rng(seed), knots = Array.from({ length: Math.ceil(pts.length / wave) + 2 }, () => [r() * 2 - 1, r() * 2 - 1]);
  return pts.map(([x, y], i) => {
    const k = Math.floor(i / wave), u = i / wave - k;
    return [x + lerp(knots[k][0], knots[k + 1][0], u) * amp, y + lerp(knots[k][1], knots[k + 1][1], u) * amp];
  });
}
// Strokes the first share p of an item's outline.
function trace(g, it, p, { width = 8, color = '#000', amp = 0, seed = 1, passes = 1, alpha = 1, dash = [] } = {}) {
  if (p <= 0) return;
  const total = it.lines.reduce((n, l) => n + l.length, 0);
  g.save();
  g.lineWidth = width; g.strokeStyle = color; g.lineCap = g.lineJoin = 'round'; g.globalAlpha *= alpha; g.setLineDash(dash);
  for (let k = 0; k < passes; k++) {
    let left = Math.ceil(total * p);
    it.lines.forEach((l, i) => {
      if (left <= 0) return;
      const pts = amp ? wobble(l, seed + i * 31 + k * 977, amp) : l;
      g.beginPath();
      pts.slice(0, left).forEach(([x, y], j) => g[j ? 'lineTo' : 'moveTo'](x, y));
      g.stroke();
      left -= l.length;
    });
  }
  g.restore();
}
// Parallel strokes inside the outline, drawn one after the other as p grows.
function hatch(g, it, p, { gap = 16, angle = -45, width = 4, color = '#000', seed = 1, amp = 3, alpha = 1 } = {}) {
  if (p <= 0) return;
  const { x, y, w, h } = it.box, r = Math.hypot(w, h) / 2, a = angle * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a);
  const n = Math.ceil(2 * r / gap), at = (u, v) => [x + w / 2 + u * ca - v * sa, y + h / 2 + u * sa + v * ca];
  g.save();
  g.clip(it.path);
  g.lineWidth = width; g.strokeStyle = color; g.lineCap = 'round'; g.globalAlpha *= alpha;
  for (let i = 0; i < Math.ceil(n * clamp(p)); i++) {
    const v = -r + i * gap, pts = wobble(Array.from({ length: 24 }, (_, j) => at(-r + 2 * r * j / 23, v)), seed + i, amp, 6);
    g.beginPath(); pts.forEach(([px, py], j) => g[j ? 'lineTo' : 'moveTo'](px, py)); g.stroke();
  }
  g.restore();
}
// A tile of seeded specks, made once: paper tooth, dust, film grain.
const tiles = new Map();
function grain(g, color, density, size = 2, seed = 5, alpha = 1) {
  const key = [color, density, size, seed].join();
  if (!tiles.has(key)) {
    const c = document.createElement('canvas'); c.width = c.height = 540;
    const q = c.getContext('2d'), r = rng(seed);
    q.fillStyle = color;
    for (let i = 0; i < 540 * 540 * density / (size * size); i++) { q.globalAlpha = .25 + .75 * r(); q.fillRect(r() * 540, r() * 540, size, size); }
    tiles.set(key, c);
  }
  g.save(); g.globalAlpha = alpha; g.fillStyle = g.createPattern(tiles.get(key), 'repeat'); g.fillRect(0, 0, W, H); g.restore();
}
function ground(g, color) { g.fillStyle = color; g.fillRect(0, 0, W, H); }
function vignette(g, strength = .5) {
  const v = g.createRadialGradient(W / 2, H * .46, H * .25, W / 2, H * .46, H * .66);
  v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, `rgba(0,0,0,${strength})`);
  g.fillStyle = v; g.fillRect(0, 0, W, H);
}

const FACES = { Hand: 'Hand', Pencil: 'Pencil', Anton: 'Anton', Serif: 'Serif', Mono: 'Mono' };
function run() {
  const look = LOOKS[F.look], step = look.boil ?? 4;
  const faces = document.createElement('style');
  faces.textContent = Object.values(FACES).map((n) => `@font-face{font-family:${n};src:url(fonts/${n}.ttf)}`).join('');
  document.head.appendChild(faces);
  boot((g, i, t, shot) => {
    const beat = step ? Math.floor(Math.round((shot.start + t) * FPS) / step) : 0;
    look.bg(g, t, shot);
    (shot.items || []).forEach((raw, k) => {
      const it = { ...raw, ...prepare(raw.d) };
      const p = raw.draw === 0 ? 1 : clamp((t - (raw.at ?? 0)) / (raw.draw ?? .9));
      if (t < (raw.at ?? 0)) return;
      const m = ease((t - (raw.at ?? 0)) / (raw.moving ?? shot.dur));
      g.save();
      g.translate((raw.x ?? 0) + (raw.move?.[0] ?? 0) * m, (raw.y ?? 0) + (raw.move?.[1] ?? 0) * m);
      g.rotate(((raw.rot ?? 0) + (raw.turn ?? 0) * m) * Math.PI / 180);
      look.item(g, it, p, t, 100 + k * 17 + (beat % 4) * 1009);
      g.restore();
    });
    look.post?.(g, t, shot);
    const say = (str, y, o) => {
      if (!str) return;
      g.save();
      if (o.shadow) { g.shadowColor = o.shadow; g.shadowOffsetX = g.shadowOffsetY = 9; }  // a hard drop behind the words
      text(g, str, W / 2, y, { maxw: 820, ...o, alpha: clamp(t / .25) });
      g.restore();
    };
    say(shot.title, 340, { size: 84, ...look.title });
    say(shot.caption, 1420, { size: 52, ...(look.caption || look.title) });
  }, Promise.all(Object.values(FACES).map((n) => document.fonts.load(`80px ${n}`, 'ăâîșț'))));
}

// A closed shape (or one with a fill) is a surface; an open path is a line.
const solid = (it) => Boolean(it.fill) || /z\s*$/i.test(it.d);
const centre = (it) => [it.box.x + it.box.w / 2, it.box.y + it.box.h / 2];
// Grows the item from its middle with a little overshoot, then runs draw().
function pop(g, it, p, draw) {
  const [cx, cy] = centre(it), k = back(p);
  g.save(); g.translate(cx, cy); g.scale(k, k); g.translate(-cx, -cy); draw(); g.restore();
}
function paint(g, it, { fill, line, width = 6, shadow, at = [0, 0] }) {
  g.save(); g.translate(...at);
  if (shadow) { g.shadowColor = shadow[0]; g.shadowBlur = shadow[1]; g.shadowOffsetX = shadow[2]; g.shadowOffsetY = shadow[3]; }
  g.lineWidth = width; g.lineCap = g.lineJoin = 'round';
  if (solid(it) && fill) { g.fillStyle = fill; g.fill(it.path); g.shadowColor = 'transparent'; }
  if (line) { g.strokeStyle = line; g.stroke(it.path); }
  g.restore();
}
