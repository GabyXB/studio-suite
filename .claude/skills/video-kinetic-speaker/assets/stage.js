// Settings (painted behind, soft as through a lens), the things in front (table, fern, pot, phone) and the colour grade.
'use strict';
const STAGE = (() => {
  const rnd = (seed) => () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const canvas = () => { const c = document.createElement('canvas'); c.width = 1080; c.height = 1920; return c; };
  const lin = (g, x0, y0, x1, y1, stops) => { const gr = g.createLinearGradient(x0, y0, x1, y1); stops.forEach(([o, c]) => gr.addColorStop(o, c)); return gr; };
  const rad = (g, x, y, r, stops) => { const gr = g.createRadialGradient(x, y, 0, x, y, r); stops.forEach(([o, c]) => gr.addColorStop(o, c)); return gr; };
  const fill = (g, style, x = 0, y = 0, w = 1080, h = 1920) => { g.fillStyle = style; g.fillRect(x, y, w, h); };
  const glow = (g, x, y, r, color) => { g.save(); g.globalCompositeOperation = 'lighter'; fill(g, rad(g, x, y, r, [[0, color], [1, 'rgba(0,0,0,0)']]), x - r, y - r, 2 * r, 2 * r); g.restore(); };

  // ---- fern ---------------------------------------------------------------
  function leaflet(g, x, y, a, len, c0, c1) {
    g.save(); g.translate(x, y); g.rotate(a);
    g.fillStyle = lin(g, 0, 0, len, 0, [[0, c0], [1, c1]]);
    g.beginPath(); g.moveTo(0, 0); g.quadraticCurveTo(len * .45, -len * .24, len, 0); g.quadraticCurveTo(len * .45, len * .2, 0, 0); g.fill();
    g.strokeStyle = 'rgba(0,0,0,.18)'; g.lineWidth = Math.max(1, len * .02); g.beginPath(); g.moveTo(0, 0); g.lineTo(len * .9, 0); g.stroke();
    g.restore();
  }
  // fronds rising from (x, y); dry = brown, curled and drooping; lean tips the whole plant
  function fern(g, x, y, size, seed, { dry = false, lean = 0, full = 1 } = {}) {
    const r = rnd(seed), cols = dry ? [['#4a2c12', '#b07a35'], ['#5d3a18', '#caa15a'], ['#38200d', '#8a5a26']] : [['#153f1c', '#6da83c'], ['#1d5024', '#9ac94d'], ['#0f3017', '#3f7f30']];
    const count = Math.round(15 * full);
    for (let i = 0; i < count; i++) {
      const side = i % 2 ? 1 : -1, spread = .12 + .88 * r(), len = size * (.62 + .55 * r()) * (dry ? .85 : 1);
      const x1 = x + side * len * .46 * spread + lean * size * .4, y1 = y - len * (dry ? .62 : 1.02) * (1.08 - spread * .35);
      const x2 = x + side * len * (.32 + .72 * spread) + lean * size * .8, y2 = y - len * (dry ? .05 - .5 * (1 - spread) : .95 - spread * .95);
      const [c0, c1] = cols[Math.floor(r() * 3)];
      const at = (t) => [(1 - t) * (1 - t) * x + 2 * (1 - t) * t * x1 + t * t * x2, (1 - t) * (1 - t) * y + 2 * (1 - t) * t * y1 + t * t * y2];
      g.strokeStyle = c0; g.lineWidth = size * .014; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x1, y1, x2, y2); g.stroke();
      for (let k = 2; k < 19; k++) {
        const t = k / 19, [px, py] = at(t), [qx, qy] = at(t + .02), a = Math.atan2(qy - py, qx - px), l = size * .15 * Math.sin(Math.PI * Math.min(.95, t * .85 + .12)) * (dry ? .55 + .5 * r() : 1);
        for (const s of [-1, 1]) leaflet(g, px, py, a + s * (dry ? 1.5 + r() : 1.05), l, c0, c1);
      }
    }
  }
  function pot(g, x, y, w, { color = ['#7c351c', '#d9774a', '#8a3b20'], soil = true } = {}) {
    const h = w * .86;
    g.save();
    g.fillStyle = lin(g, x - w / 2, 0, x + w / 2, 0, [[0, color[0]], [.36, color[1]], [1, color[2]]]);
    g.beginPath(); g.moveTo(x - w * .46, y); g.lineTo(x + w * .46, y); g.lineTo(x + w * .34, y + h); g.quadraticCurveTo(x, y + h * 1.07, x - w * .34, y + h); g.closePath(); g.fill();
    g.beginPath(); g.roundRect(x - w * .53, y - w * .08, w * 1.06, w * .17, w * .05); g.fill();
    g.fillStyle = 'rgba(255,230,200,.22)'; g.beginPath(); g.roundRect(x - w * .5, y - w * .075, w * 1.0, w * .035, 6); g.fill();
    g.fillStyle = 'rgba(40,12,4,.35)'; g.fillRect(x - w * .46, y + w * .09, w * .92, w * .035);
    if (soil) { g.fillStyle = '#22130a'; g.beginPath(); g.ellipse(x, y - w * .065, w * .44, w * .045, 0, 0, 7); g.fill(); }
    g.restore();
  }

  // ---- settings -----------------------------------------------------------
  function bokeh(g, r, n, colors, rmin, rmax, y0 = 0, y1 = 1920, alpha = .5) {
    g.save(); g.globalCompositeOperation = 'lighter';
    for (let i = 0; i < n; i++) { g.globalAlpha = alpha * (.35 + .65 * r()); g.fillStyle = colors[Math.floor(r() * colors.length)]; g.beginPath(); g.arc(r() * 1080, y0 + r() * (y1 - y0), rmin + r() * (rmax - rmin), 0, 7); g.fill(); }
    g.restore();
  }
  function curtain(g, x0, x1, dark, light) {
    for (let px = x0, i = 0; px < x1; px += 74, i++) fill(g, lin(g, px, 0, px + 74, 0, [[0, dark], [.5, light], [1, dark]]), px, 0, 75, 1920);
  }
  function shelf(g, r, y, x0, x1) {
    fill(g, '#3a2010', x0, y, x1 - x0, 22);
    for (let px = x0 + 10; px < x1 - 30;) { const w = 18 + r() * 24, h = 90 + r() * 80; fill(g, ['#7a2e1c', '#b5793a', '#2f4a44', '#d9c49a', '#54301f'][Math.floor(r() * 5)], px, y - h, w - 4, h); px += w; }
  }
  function lamp(g, x, y) {
    glow(g, x, y, 520, 'rgba(255,170,70,.55)');
    fill(g, '#2a180c', x - 8, y + 60, 16, 300);
    g.fillStyle = lin(g, x, y - 90, x, y + 80, [[0, '#ffd89a'], [1, '#fff3d4']]);
    g.beginPath(); g.moveTo(x - 75, y - 85); g.lineTo(x + 75, y - 85); g.lineTo(x + 130, y + 80); g.lineTo(x - 130, y + 80); g.closePath(); g.fill();
    glow(g, x, y + 20, 190, 'rgba(255,215,150,.5)');
  }
  const windowPane = (g, x, y, w, h, sky) => { fill(g, '#1a1210', x - 22, y - 22, w + 44, h + 44); fill(g, lin(g, 0, y, 0, y + h, sky), x, y, w, h); fill(g, '#2a1c16', x + w / 2 - 8, y, 16, h); fill(g, '#2a1c16', x, y + h * .46, w, 16); };

  const SETS = {
    // the home set: warm evening room
    lounge: { blur: 7, light: { dir: [.75, .55, .65], key: [2.1, 1.35, .80], fill: [.20, .17, .22], rim: [1.9, .95, .35], amb: [.20, .13, .10] }, paint(g, r) {
      fill(g, lin(g, 0, 0, 0, 1920, [[0, '#150b06'], [.35, '#3d2010'], [.75, '#5a3016'], [1, '#1c0e07']]));
      curtain(g, -20, 290, '#3a1d0b', '#a05c24');
      fill(g, '#241309', 500, 330, 290, 380); fill(g, lin(g, 0, 355, 0, 685, [[0, '#caa06a'], [.55, '#8a4a28'], [1, '#2e1a12']]), 525, 355, 240, 330);
      shelf(g, r, 1180, 660, 1080); shelf(g, r, 1440, 660, 1080);
      lamp(g, 900, 720);
      glow(g, 40, 500, 600, 'rgba(190,100,30,.28)');
      bokeh(g, r, 24, ['#ffb14a', '#ff8a3a', '#ffd9a0'], 8, 30, 150, 900, .22);
    } },
    sunday: { blur: 8, light: { dir: [-.8, .5, .55], key: [2.0, 1.65, 1.15], fill: [.34, .36, .44], rim: [1.3, 1.0, .65], amb: [.34, .30, .26] }, paint(g) {
      fill(g, lin(g, 0, 0, 0, 1920, [[0, '#b98f55'], [.55, '#d9ae6c'], [1, '#8a5c34']]));
      windowPane(g, 660, 200, 370, 660, [[0, '#cfe4ee'], [1, '#fff0c8']]);
      g.save(); g.globalCompositeOperation = 'lighter';
      for (let i = 0; i < 9; i++) { g.fillStyle = 'rgba(255,232,170,.13)'; g.beginPath(); const y = 330 + i * 130; g.moveTo(1080, y); g.lineTo(1080, y + 62); g.lineTo(-80, y + 640); g.lineTo(-80, y + 578); g.fill(); }
      g.restore();
      g.fillStyle = lin(g, 0, 1150, 0, 1700, [[0, '#2f6e6a'], [1, '#173c3b']]); g.beginPath(); g.roundRect(-80, 1190, 1240, 800, 130); g.fill();
      fill(g, '#3f8580', -80, 1190, 1240, 26);
      glow(g, 850, 520, 560, 'rgba(255,235,180,.35)');
    } },
    crisp: { blur: 4, light: { dir: [.45, .75, .55], key: [2.5, 1.45, .70], fill: [.40, .14, .06], rim: [2.0, .75, .18], amb: [.30, .13, .06] }, paint(g, r) {
      fill(g, lin(g, 0, 0, 0, 1920, [[0, '#5a1606'], [.45, '#b4440f'], [.8, '#8a2c08'], [1, '#2a0b03']]));
      glow(g, 540, 620, 760, 'rgba(255,150,40,.42)');
      g.save(); g.translate(540, 700); g.fillStyle = 'rgba(255,190,90,.075)';
      for (let i = 0; i < 18; i++) { g.rotate(Math.PI / 9); g.beginPath(); g.moveTo(0, 0); g.lineTo(1500, -90); g.lineTo(1500, 90); g.fill(); }
      g.restore();
      bokeh(g, r, 50, ['#ffb35a', '#e8842a'], 3, 12, 100, 1700, .45);
    } },
    paper: { blur: 0, light: { dir: [-.6, .6, .7], key: [1.75, 1.6, 1.45], fill: [.45, .42, .42], rim: [.9, .55, .35], amb: [.40, .36, .33] }, paint(g, r) {
      fill(g, '#efe3c8');
      g.save(); g.lineCap = 'round'; g.strokeStyle = '#c8692c'; g.lineWidth = 120; g.beginPath(); g.moveTo(-100, 1560); g.bezierCurveTo(320, 1180, 120, 700, 640, 660); g.bezierCurveTo(1100, 620, 900, 200, 1200, 80); g.stroke(); g.restore();
      for (let i = 0; i < 2600; i++) fill(g, r() > .5 ? 'rgba(90,60,20,.10)' : 'rgba(255,255,255,.35)', r() * 1080, r() * 1920, 3, 3);
    } },
    garden: { blur: 9, light: { dir: [-.55, .7, .6], key: [1.75, 1.75, 1.25], fill: [.14, .30, .24], rim: [.75, 1.5, .55], amb: [.12, .20, .14] }, paint(g, r) {
      fill(g, lin(g, 0, 0, 0, 1920, [[0, '#0b2015'], [.5, '#1b432b'], [1, '#08150d']]));
      for (let i = 0; i < 26; i++) fern(g, r() * 1180 - 50, 300 + r() * 1300, 150 + r() * 130, 100 + i, { full: .6 });
      fill(g, 'rgba(8,28,18,.45)');
      for (const [hx, hy] of [[120, 430], [950, 360]]) { fill(g, '#2a2014', hx - 4, 0, 8, hy); fern(g, hx, hy, 290, hx, { full: 1.1 }); pot(g, hx, hy - 6, 150); }
      for (let i = 0; i < 16; i++) { const px = i * 74 - 20, py = 170 + Math.sin(i / 2.3) * 60 + 60; glow(g, px, py, 46, 'rgba(255,205,110,.9)'); g.fillStyle = '#fff0c0'; g.beginPath(); g.arc(px, py, 11, 0, 7); g.fill(); }
      bokeh(g, r, 40, ['#d8ff9a', '#ffd98a'], 10, 34, 100, 1300, .2);
    } },
    door: { blur: 5, light: { dir: [.8, .5, .55], key: [2.0, 1.75, 1.4], fill: [.26, .34, .34], rim: [1.2, .85, .55], amb: [.26, .26, .24] }, paint(g, r) {
      fill(g, lin(g, 0, 0, 1080, 0, [[0, '#d8c3a0'], [1, '#efe0c0']]));
      fill(g, '#efe7d6', 40, 110, 800, 1810);
      fill(g, lin(g, 0, 140, 0, 1900, [[0, '#4f7a6a'], [1, '#2a4a3f']]), 80, 150, 720, 1770);
      for (const [px, py, pw, ph] of [[140, 230, 270, 420], [470, 230, 270, 420], [140, 730, 270, 560], [470, 730, 270, 560]]) { fill(g, 'rgba(0,0,0,.28)', px, py, pw, ph); fill(g, '#487263', px + 16, py + 16, pw - 22, ph - 22); }
      glow(g, 730, 1150, 70, 'rgba(255,210,120,.9)'); g.fillStyle = '#e0b152'; g.beginPath(); g.arc(730, 1150, 26, 0, 7); g.fill();
      lamp(g, 985, 520);
    } },
    // nineteen pots on three shelves: five, four and five per row, the last five low down
    shelves: { blur: 2, light: { dir: [-.5, .7, .6], key: [1.9, 1.5, 1.05], fill: [.12, .24, .30], rim: [.6, 1.1, 1.0], amb: [.14, .17, .19] }, paint(g, r) {
      fill(g, lin(g, 0, 0, 0, 1920, [[0, '#06181d'], [.45, '#123a41'], [1, '#051014']]));
      glow(g, 540, 560, 760, 'rgba(120,200,190,.20)');
      let n = 0;
      for (const [y, count] of [[1010, 7], [1250, 6], [1490, 6]]) {
        fill(g, '#7a4a26', 0, y + 86, 1080, 24); fill(g, 'rgba(0,0,0,.35)', 0, y + 110, 1080, 30);
        for (let i = 0; i < count; i++) { const px = (i + .5) * 1080 / count; n++; fern(g, px, y - 4, 92, 300 + n, { full: .7, dry: n < 19 }); pot(g, px, y, 96); }
      }
    } },
    night: { blur: 6, light: { dir: [-.8, .45, .5], key: [.72, .95, 1.45], fill: [.22, .12, .09], rim: [.45, .75, 1.6], amb: [.09, .11, .17] }, paint(g, r) {
      fill(g, lin(g, 0, 0, 0, 1920, [[0, '#050a18'], [.5, '#0e1a36'], [1, '#03060e']]));
      windowPane(g, 90, 260, 420, 640, [[0, '#132a55'], [1, '#2d4f86']]);
      glow(g, 250, 430, 260, 'rgba(180,210,255,.55)'); g.fillStyle = '#eef4ff'; g.beginPath(); g.arc(250, 430, 56, 0, 7); g.fill();
      for (let i = 0; i < 60; i++) fill(g, 'rgba(220,235,255,.8)', 100 + r() * 400, 270 + r() * 400, 4, 4);
      curtain(g, 870, 1100, '#0a1228', '#1c2c52');
    } },
    rain: { blur: 3, light: { dir: [.75, .5, .5], key: [.85, .95, 1.25], fill: [.14, .14, .22], rim: [1.4, .8, .35], amb: [.12, .13, .19] }, paint(g, r) {
      fill(g, '#141a26');
      windowPane(g, 250, 120, 760, 1120, [[0, '#2b3d55'], [1, '#56697c']]);
      bokeh(g, r, 34, ['#ffb860', '#7fc0ff', '#ff8a60'], 14, 46, 700, 1200, .5);
      g.strokeStyle = 'rgba(220,235,255,.32)'; g.lineWidth = 3;
      for (let i = 0; i < 260; i++) { const px = 250 + r() * 760, py = 120 + r() * 1080; g.beginPath(); g.moveTo(px, py); g.lineTo(px - 9, py + 26 + r() * 60); g.stroke(); }
      lamp(g, 30, 900);
    } },
    morning: { blur: 7, light: { dir: [.65, .5, .65], key: [2.2, 1.6, 1.0], fill: [.28, .24, .30], rim: [1.8, 1.0, .5], amb: [.28, .20, .16] }, paint(g, r) {
      fill(g, lin(g, 0, 0, 0, 1920, [[0, '#4a2118'], [.45, '#a85a36'], [1, '#3a1a10']]));
      windowPane(g, 650, 230, 380, 620, [[0, '#f7a878'], [1, '#ffe2ae']]);
      shelf(g, r, 1100, -20, 380); shelf(g, r, 1400, -20, 380);
      glow(g, 840, 520, 640, 'rgba(255,190,120,.42)');
      bokeh(g, r, 20, ['#ffc58a', '#ffe2ae'], 8, 30, 100, 1000, .25);
    } },
  };
  const cache = {};
  function back(x, shot, now) {
    const s = SETS[shot.set]; if (!s) throw Error('unknown set ' + shot.set);
    if (!cache[shot.set]) {
      const raw = canvas(), soft = canvas(), g = soft.getContext('2d');
      s.paint(raw.getContext('2d'), rnd(7 + Object.keys(SETS).indexOf(shot.set)));
      g.filter = `blur(${s.blur}px)`; g.drawImage(raw, -30, -53, 1140, 2026);   // overscan: no grey rim from the blur
      cache[shot.set] = soft;
    }
    x.drawImage(cache[shot.set], 0, 0);
  }

  const layer = canvas(), g = layer.getContext('2d');
  // shot.props: [{kind: "table"|"fern"|"pot"|"phone", ...}], positions in picture pixels
  function front(shot, now) {
    g.clearRect(0, 0, 1080, 1920);
    for (const p of shot.props || []) {
      g.save();
      if (p.kind === 'table') {
        g.fillStyle = lin(g, 0, p.y, 0, 1920, [[0, '#8a5128'], [.06, '#5a3016'], [1, '#1d0e06']]); g.fillRect(0, p.y, 1080, 1920 - p.y);
        g.fillStyle = 'rgba(255,205,140,.45)'; g.fillRect(0, p.y, 1080, 5);
        g.strokeStyle = 'rgba(30,12,4,.25)'; g.lineWidth = 3; const r = rnd(3);
        for (let i = 0; i < 24; i++) { const y = p.y + 20 + r() * (1900 - p.y); g.beginPath(); g.moveTo(-20, y); g.bezierCurveTo(300, y + r() * 30 - 15, 700, y + r() * 30 - 15, 1100, y + r() * 20 - 10); g.stroke(); }
      } else if (p.kind === 'fern') {
        g.shadowColor = 'rgba(15,6,2,.45)'; g.shadowBlur = 24; g.shadowOffsetY = 10;
        fern(g, p.x, p.y, p.size, p.seed || 5, { dry: !!p.dry, lean: p.lean || 0, full: p.full || 1 });
        pot(g, p.x, p.y, p.size * .62);
      } else if (p.kind === 'phone') {
        g.translate(p.x, p.y); g.rotate(p.rot || 0); g.shadowColor = 'rgba(0,0,0,.5)'; g.shadowBlur = 30;
        g.fillStyle = '#17181c'; g.beginPath(); g.roundRect(-p.w / 2, -p.w, p.w, p.w * 2, p.w * .14); g.fill();
        g.shadowColor = 'transparent'; g.fillStyle = '#2b2d34'; g.beginPath(); g.roundRect(-p.w / 2 + 14, -p.w + 14, p.w * .42, p.w * .42, 22); g.fill();
        for (const [cx, cy] of [[.13, .13], [.29, .29]]) { g.fillStyle = '#07080a'; g.beginPath(); g.arc(-p.w / 2 + p.w * cx + 14, -p.w + p.w * cy + 14, p.w * .08, 0, 7); g.fill(); }
      }
      g.restore();
    }
    return layer;
  }

  const grains = [0, 1, 2].map((k) => {
    const c = document.createElement('canvas'); c.width = c.height = 512; const q = c.getContext('2d'), d = q.createImageData(512, 512), r = rnd(900 + k);
    for (let i = 0; i < d.data.length; i += 4) { const v = 128 + (r() - .5) * 120; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; }
    q.putImageData(d, 0, 0); return c;
  });
  function grade(x, set, n) {
    x.save();
    const flat = set === 'paper';
    x.fillStyle = rad(x, 540, 900, 1400, [[0, 'rgba(0,0,0,0)'], [.55, 'rgba(0,0,0,0)'], [1, flat ? 'rgba(90,50,10,.30)' : 'rgba(8,3,0,.72)']]); x.fillRect(0, 0, 1080, 1920);
    x.globalCompositeOperation = 'overlay'; x.globalAlpha = .09; x.fillStyle = x.createPattern(grains[n % 3], 'repeat'); x.fillRect(0, 0, 1080, 1920);
    x.restore();
  }
  return { back, front, grade, light: (set) => SETS[set].light };
})();
