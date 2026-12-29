'use strict';
// Shared by the pages of styles S1-S5. Every picture depends only on (shot, local time): no clock,
// no random without a seed.
const W = 1080, H = 1920, FPS = 30, F = window.FILM, SHOTS = F.shots;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, p) => a + (b - a) * p;
const ease = (p) => { p = clamp(p); return p < .5 ? 4 * p * p * p : 1 - (-2 * p + 2) ** 3 / 2; };
const out = (p) => 1 - (1 - clamp(p)) ** 3;
const back = (p) => { p = clamp(p); return 1 + 2.7 * (p - 1) ** 3 + 1.7 * (p - 1) ** 2; };
const rng = (seed) => () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const plain = (s) => (s || '').replace(/[*^]/g, '').replace(/\|/g, ' ').replace(/\s+/g, ' ').trim();

const canvas = document.getElementById('c'), ctx = canvas.getContext('2d');
let seen = null;  // while auditing: the box of every text drawn

function wrap(g, str, maxw) {
  const lines = [];
  for (const part of String(str).split('\n')) {
    let line = '';
    for (const word of part.split(' ')) {
      const next = line ? line + ' ' + word : word;
      if (line && g.measureText(next).width > maxw) { lines.push(line); line = word; } else line = next;
    }
    lines.push(line);
  }
  return lines;
}

// Wrapped text, centred on (x, y) unless align says otherwise. y is the middle of the block.
// Returns the height of the block. Text that is fading in or out is not audited.
function text(g, str, x, y, o = {}) {
  const { size = 64, font = 'Body', weight = 700, color = '#fff', align = 'center', maxw = 860, leading = 1.22, alpha = 1 } = o;
  g.save();
  g.globalAlpha *= clamp(alpha);
  g.font = `${weight} ${size}px ${font}`; g.textAlign = align; g.textBaseline = 'middle'; g.fillStyle = color;
  const lines = wrap(g, str, maxw), step = size * leading, top = y - step * (lines.length - 1) / 2;
  lines.forEach((l, i) => g.fillText(l, x, top + i * step));
  if (seen && g.globalAlpha > .9 && o.audit !== false) {
    const wide = Math.max(...lines.map((l) => g.measureText(l).width));
    const left = align === 'center' ? x - wide / 2 : align === 'right' ? x - wide : x;
    const m = g.getTransform(), a = m.transformPoint({ x: left, y: top - size * .5 }), b = m.transformPoint({ x: left + wide, y: top + step * (lines.length - 1) + size * .5 });
    seen.push({ str: lines.join(' '), size: size * m.a, x0: a.x, y0: a.y, x1: b.x, y1: b.y });
  }
  g.restore();
  return step * lines.length;
}

function roundRect(g, x, y, w, h, r, fill) { g.beginPath(); g.roundRect(x, y, w, h, r); g.fillStyle = fill; g.fill(); }

// draw(g, shotIndex, localTime, shot) paints one whole frame.
function boot(draw, ready = Promise.resolve()) {
  const index = (n) => { let i = 0; while (i + 1 < SHOTS.length && n / FPS >= SHOTS[i + 1].start - 1e-6) i++; return i; };
  const paint = (i, t) => { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.clearRect(0, 0, W, H); draw(ctx, i, t, SHOTS[i]); };
  window.grab = (n, quality = .92, label = '') => {
    const i = index(n);
    paint(i, n / FPS - SHOTS[i].start);
    if (label) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, 420, 70); ctx.fillStyle = '#ff0'; ctx.font = '48px monospace'; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic'; ctx.fillText(label, 14, 52); }
    return canvas.toDataURL('image/jpeg', quality);
  };
  window.AUDITED = 'text at least 40 px, inside the safe area, no two texts on each other';
  window.audit = () => {
    const faults = new Set();
    SHOTS.forEach((sh, i) => {
      for (const at of [.6, .97]) {
        seen = []; paint(i, sh.dur * at);
        const boxes = seen; seen = null;
        boxes.forEach((b, k) => {
          const name = `${sh.id} "${b.str.slice(0, 40)}"`;
          if (b.size < 39.5) faults.add(`${name} is ${Math.round(b.size)} px`);
          if (b.x0 < 40 || b.x1 > W - 40 || b.y0 < 220 || b.y1 > H - 380 || (b.x1 > W - 120 && b.y1 > 1000 && b.y0 < 1600)) faults.add(`${name} leaves the safe area`);
          for (const c of boxes.slice(k + 1)) if (Math.min(b.x1, c.x1) - Math.max(b.x0, c.x0) > 4 && Math.min(b.y1, c.y1) - Math.max(b.y0, c.y0) > 8) faults.add(`${name} covers "${c.str.slice(0, 30)}"`);
        });
      }
    });
    return [...faults];
  };
  const style = document.createElement('style');
  style.textContent = '@font-face{font-family:Display;src:url(fonts/Display.ttf)}@font-face{font-family:Body;src:url(fonts/Manrope.ttf);font-weight:200 800}';
  document.head.appendChild(style);
  Promise.all([document.fonts.load('100px Display', 'A'), document.fonts.load('700 100px Body', 'A'), ready]).then(([a, b]) => {
    if (!a.length || !b.length) console.error('font missing'); else window.READY = true;
  });
}
