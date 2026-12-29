'use strict';
// Extra drawn kinds for the style templates (scripts/style.py). Loaded after ad.html, which it does not change.
// Same rule: every picture is a pure function of the film time, random numbers are seeded with hash().

// a question in a speech panel; the words are the element's text
KINDS.bubble = (g, e, s, T, z) => {
  const L = layout(s), w = Math.max(...L.words.map((q) => Math.abs(q.x) * 2 + 0), ...L.words.map((q) => (q.x + q.ww) * 2)) + L.size * 1.2;
  const h = (Math.max(...L.words.map((q) => q.y)) * 2) + L.size * 2;
  g.save(); g.shadowColor = 'rgba(0,0,0,.45)'; g.shadowBlur = 40; g.fillStyle = col(s.fill || 'panel'); round(g, -w / 2, -h / 2, w, h, 44); g.fill(); g.beginPath(); g.moveTo(-w / 2 + 90, h / 2 - 4); g.lineTo(-w / 2 + 60, h / 2 + 62); g.lineTo(-w / 2 + 180, h / 2 - 4); g.fill(); g.restore();
  drawText(g, e, s, T, z);
};

// a drawn wall with a window and a floor: "done" false = stained and peeling, true = painted. An invented room, not a client's work.
function room(g, w, h, done) {
  g.fillStyle = done ? '#4f7d6e' : '#8f8674'; g.fillRect(-w / 2, -h / 2, w, h);
  if (!done) {
    for (let i = 0; i < 14; i++) { const x = (hash(i) - .5) * w * .92, y = (hash(i + 20) - .7) * h * .75, r = 40 + 90 * hash(i + 40), q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, 'rgba(92,70,40,.55)'); q.addColorStop(1, 'rgba(92,70,40,0)'); g.fillStyle = q; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
    for (let i = 0; i < 9; i++) { let x = (hash(i + 60) - .5) * w * .85, y = (hash(i + 70) - .65) * h * .7; g.fillStyle = '#cfc7b4'; g.strokeStyle = 'rgba(40,30,18,.55)'; g.lineWidth = 3; g.beginPath(); g.moveTo(x, y); for (let k = 1; k < 7; k++) g.lineTo(x + Math.cos(k) * (30 + 60 * hash(i * 9 + k)), y + Math.sin(k) * (20 + 70 * hash(i * 5 + k))); g.closePath(); g.fill(); g.stroke(); }
    g.strokeStyle = 'rgba(40,30,18,.6)'; g.lineWidth = 3; g.beginPath(); let x = -w * .18, y = -h / 2; g.moveTo(x, y); for (let k = 0; k < 9; k++) { x += (hash(k + 90) - .4) * 60; y += 55; g.lineTo(x, y); } g.stroke();
  }
  const floor = h * .26; g.fillStyle = done ? '#8a623f' : '#5d4a39'; g.fillRect(-w / 2, floor, w, h / 2 - floor);
  g.strokeStyle = 'rgba(0,0,0,.25)'; g.lineWidth = 3; for (let i = -6; i <= 6; i++) { g.beginPath(); g.moveTo(i * w * .08, floor); g.lineTo(i * w * .17, h / 2); g.stroke(); }
  g.fillStyle = done ? '#c9c3b6' : '#756d5f'; g.fillRect(-w / 2, floor - 30, w, 30);
  const wx = w * .08, wy = -h * .3, ww = w * .3, wh = h * .34; g.fillStyle = done ? '#c9c3b6' : '#6a6356'; g.fillRect(wx - 16, wy - 16, ww + 32, wh + 32);
  const sky = g.createLinearGradient(0, wy, 0, wy + wh); sky.addColorStop(0, '#5f93c4'); sky.addColorStop(1, '#a9c6dd'); g.fillStyle = sky; g.fillRect(wx, wy, ww, wh); g.fillStyle = done ? '#c9c3b6' : '#6a6356'; g.fillRect(wx + ww / 2 - 6, wy, 12, wh); g.fillRect(wx, wy + wh / 2 - 6, ww, 12);
  if (done) { g.save(); g.globalCompositeOperation = 'lighter'; const q = g.createLinearGradient(wx, wy, -w * .35, floor); q.addColorStop(0, 'rgba(255,236,190,.1)'); q.addColorStop(1, 'rgba(255,236,190,0)'); g.fillStyle = q; g.beginPath(); g.moveTo(wx, wy); g.lineTo(wx + ww, wy + wh); g.lineTo(-w * .2, h * .45); g.lineTo(-w * .48, h * .36); g.fill(); g.restore(); }
}

// two pictures in one window: "p" 0 = all before, 1 = all after, a bright line between. "before"/"after" are client files (never enlarged); without them the drawn room.
KINDS.beforeafter = (g, e, s) => {
  const w = s.w || 960, h = s.h || 900, p = clamp(s.p ?? 0), x = -w / 2 + w * p;
  const side = (done) => { const src = done ? e.after : e.before; if (!src) return room(g, w, h, done); const q = pic(src), k = Math.max(w / q.width, h / q.height); g.save(); g.scale(k, k); enlarged(g, { src }); g.drawImage(q, -q.width / 2, -q.height / 2); g.restore(); };
  g.save(); round(g, -w / 2, -h / 2, w, h, 36); g.clip(); side(false);
  g.save(); g.beginPath(); g.rect(-w / 2, -h / 2, w * p, h); g.clip(); side(true); g.restore();
  if (p > .001 && p < .999) { g.fillStyle = col('ink'); g.shadowColor = col('hot'); g.shadowBlur = 34; g.fillRect(x - 5, -h / 2, 10, h); }
  g.restore();
};

// things that multiply: "n" of "shape" (person, phone, car, box), each in its own seeded place inside w x h
KINDS.swarm = (g, e, s, T) => {
  const w = s.w || 940, h = s.h || 700, n = Math.floor(s.n || 0), cols = 8, rows = 7, order = [...Array(cols * rows).keys()].sort((a, b) => hash(a + (e.seed || 1)) - hash(b + (e.seed || 1)));
  if (!['person', 'phone', 'car', 'box'].includes(e.shape || 'person')) die(`unknown shape "${e.shape}"; use person, phone, car, box`);
  for (let i = 0; i < Math.min(n, order.length); i++) {
    const k = order[i], x = -w / 2 + (k % cols + .5 + (hash(k) - .5) * .4) * w / cols, y = -h / 2 + (Math.floor(k / cols) + .5 + (hash(k + 9) - .5) * .4) * h / rows + Math.sin(T * 2 + k) * 5, c = [col('hot'), col('ink'), col('soft')][k % 3];
    g.save(); g.translate(x, y); g.fillStyle = c;
    if (e.shape === 'phone') { round(g, -26, -46, 52, 92, 10); g.fill(); g.fillStyle = col('night'); g.fillRect(-20, -36, 40, 68); }
    else if (e.shape === 'car') { round(g, -48, -8, 96, 32, 12); g.fill(); round(g, -28, -30, 54, 28, 12); g.fill(); g.fillStyle = col('night'); for (const q of [-28, 28]) { g.beginPath(); g.arc(q, 25, 11, 0, 7); g.fill(); } }
    else if (e.shape === 'box') { round(g, -38, -34, 76, 68, 8); g.fill(); g.fillStyle = col('night'); g.fillRect(-5, -34, 10, 68); }
    else { g.beginPath(); g.arc(0, -24, 18, 0, 7); g.fill(); g.beginPath(); g.moveTo(-30, 42); g.quadraticCurveTo(-28, -2, 0, -2); g.quadraticCurveTo(28, -2, 30, 42); g.fill(); }
    g.restore();
  }
};

// a full-screen instrument for the one number that matters: "v" 0..1 is the needle, "label" the reading
KINDS.gauge = (g, e, s, T, z) => {
  const r = s.size || 330, v = clamp(s.v ?? 0), a = Math.PI * (.8 + 1.4 * v);
  g.lineCap = 'round'; g.lineWidth = r * .09; g.strokeStyle = 'rgba(255,255,255,.14)'; g.beginPath(); g.arc(0, 0, r, Math.PI * .8, Math.PI * 2.2); g.stroke();
  g.strokeStyle = col('hot'); g.beginPath(); g.arc(0, 0, r, Math.PI * .8, a); g.stroke();
  g.strokeStyle = col('ink'); g.lineWidth = 12; g.beginPath(); g.moveTo(0, 0); g.lineTo(Math.cos(a) * r * .78, Math.sin(a) * r * .78); g.stroke(); g.fillStyle = col('ink'); g.beginPath(); g.arc(0, 0, 24, 0, 7); g.fill();
  if (e.label) { g.save(); g.translate(0, r * .58); drawText(g, { ...e, enter: { type: 'cut', t: -9 } }, { text: e.label, size: 120, font: 'mono', maxw: r * 1.7 }, T, z); g.restore(); }
};
