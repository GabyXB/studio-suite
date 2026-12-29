// Word treatments. A block in production.json: {"k": style, "z": "back"|"front", "text": "two|lines", "x": centre, "y": centre, "size": px, ...}
// Words appear on their own spoken time (matched by spelling); a block with "t" uses that time instead. "from": "w:she#2" skips earlier words with the same spelling.
'use strict';
const TEXT = (() => {
  const STYLE = {
    slab:  { font: (s) => `400 ${s}px Slab`, color: '#f6efe2', shadow: [34, 10, .5], lh: 1.06 },
    gold:  { font: (s) => `400 ${s}px Slab`, color: 'gold', shadow: [40, 12, .55], lh: 1.06 },
    serif: { font: (s) => `italic 800 ${s}px Serif`, color: '#fbf3e4', shadow: [22, 6, .55], lh: 1.02 },
    sans:  { font: (s) => `700 ${s}px Sans`, color: '#fbf3e4', shadow: [18, 4, .65], lh: 1.16 },
    soft:  { font: (s) => `400 ${s}px Instrument`, color: '#dfe8ff', shadow: [26, 0, .7], lh: 1.1 },
    hand:  { font: (s) => `700 ${s}px Hand`, color: '#fbf3e4', shadow: [14, 4, .6], lh: .92 },
    echo:  { font: (s) => `400 ${s}px Slab`, color: '#fbf3e4', shadow: [30, 10, .35], lh: 1.04 },
    crunch:{ font: (s) => `400 ${s}px Slab`, color: '#ffd9a0', shadow: [0, 14, .55], lh: 1.06 },
    quote: { font: (s) => `italic 700 ${s}px Serif`, color: '#fff1d6', shadow: [30, 0, .45], lh: 1.08 },
    arc:   { font: (s) => `700 ${s}px Sans`, color: '#fbf3e4', shadow: [18, 4, .65], lh: 1 },
  };
  const m = document.createElement('canvas').getContext('2d');
  const norm = (w) => w.toLowerCase().replace(/[^a-z0-9]/g, '');
  let warnings = [];

  function layout(shot, words) {
    const items = []; let cursor = 0; warnings = [];
    for (const b of shot.fx || []) {
      if (PANELS[b.k]) { items.push({ ...b, panel: true, z: b.z || 'back', t: b.t ?? 0 }); continue; }
      const st = STYLE[b.k]; if (!st) throw Error('unknown text style ' + b.k);
      const lines = b.text.split('|').map((l) => l.split(' '));
      let size = b.size;
      const width = (l, s) => { m.font = st.font(s); return m.measureText(l.join(' ')).width; };
      if (b.w) size = Math.min(size, ...lines.map((l) => size * b.w / width(l, size)));
      if (size < 64) warnings.push(`text under 64 px: ${b.text} (${Math.round(size)})`);
      const lh = size * (b.lh || st.lh), top = b.y - lh * (lines.length - 1) / 2;
      const when = (w) => {
        if (b.t !== undefined) return b.t;
        for (let i = cursor; i < words.length; i++) if (words[i].s >= (b.from ?? 0) - .01 && norm(words[i].w) === norm(w)) { cursor = i + 1; return words[i].s - .08; }
        const any = words.find((q) => norm(q.w) === norm(w)); return any ? any.s - .08 : 0;
      };
      if (b.k === 'arc') {
        const text = lines.flat().join(' '); m.font = st.font(size);
        const R = b.r, total = m.measureText(text).width; let a = -total / 2 / R;
        for (const w of text.split(' ')) {
          const letters = [], t = when(w);
          for (const ch of w + ' ') { const cw = m.measureText(ch).width, mid = a + cw / 2 / R; if (ch !== ' ') letters.push({ ch, x: b.x + R * Math.sin(mid), y: b.y - R * Math.cos(mid), rot: mid }); a += cw / R; }
          items.push({ ...b, z: b.z || 'back', word: w, letters, size, t });
        }
        continue;
      }
      lines.forEach((line, i) => {
        m.font = st.font(size);
        const total = m.measureText(line.join(' ')).width, space = m.measureText(' ').width, cap = m.measureText('H').actualBoundingBoxAscent;   // one baseline per line
        let px = b.align === 'left' ? b.x : b.align === 'right' ? b.x - total : b.x - total / 2;
        const y = top + i * lh, first = items.length;
        for (let j = 0; j < line.length; j++) {
          const w = line[j];
          const mm = m.measureText(w);
          const cx = px + mm.width / 2, rot = (b.rot || 0) * Math.PI / 180;
          items.push({ ...b, z: b.z || 'back', word: w, open: b.open && i === 0 && j === 0, close: b.close && i === lines.length - 1 && j === line.length - 1, size, t: when(w), cx: b.x + (cx - b.x) * Math.cos(rot) - (y - b.y) * Math.sin(rot), cy: b.y + (cx - b.x) * Math.sin(rot) + (y - b.y) * Math.cos(rot), wpx: mm.width, asc: cap, desc: 0, line: i });
          px += mm.width + space;
        }
      });
    }
    return items;
  }

  const hash = (n) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };
  const off = document.createElement('canvas'); off.width = 1080; off.height = 1920;
  const ox = off.getContext('2d');

  // the glyphs alone, centred on the baseline middle of the word (0 = its visual centre)
  function glyphs(g, it, fill) {
    const st = STYLE[it.k], by = (it.asc - it.desc) / 2;
    g.font = st.font(it.size); g.textAlign = 'center'; g.textBaseline = 'alphabetic';
    let color = it.color || st.color;
    if (color === 'gold') { const gr = g.createLinearGradient(0, -it.size * .5, 0, it.size * .5); gr.addColorStop(0, '#fff3c4'); gr.addColorStop(.42, '#f6c453'); gr.addColorStop(.56, '#b9791c'); gr.addColorStop(1, '#f8d98a'); color = gr; }
    g.fillStyle = fill || color;
    g.fillText(it.word, 0, by);
  }

  function word(x, it, a) {
    const st = STYLE[it.k], [blur, dy, alpha] = st.shadow, rot = (it.rot || 0) * Math.PI / 180;
    x.save(); x.translate(it.cx, it.cy + (1 - a) * 30); x.rotate(rot); x.scale(1 + (1 - a) * .1, 1 + (1 - a) * .1);
    x.globalAlpha = a * (it.alpha ?? 1); if (a < 1) x.filter = `blur(${((1 - a) * 14).toFixed(1)}px)`;
    if (it.k === 'echo') {
      x.save(); x.font = st.font(it.size); x.textAlign = 'center'; x.lineWidth = 3; x.strokeStyle = it.color || st.color;
      for (const k of [-2, -1, 1, 2]) { x.globalAlpha = a * (Math.abs(k) === 1 ? .55 : .26); x.strokeText(it.word, 0, (it.asc - it.desc) / 2 + k * it.size * 1.04); }
      x.restore();
    }
    x.shadowColor = `rgba(20,8,2,${alpha})`; x.shadowBlur = blur; x.shadowOffsetY = dy;
    if (it.k === 'crunch') crunch(x, it);
    else {
      if (it.outline) { x.save(); x.font = st.font(it.size); x.textAlign = 'center'; x.lineJoin = 'round'; x.lineWidth = it.size * .12; x.strokeStyle = it.outline; x.strokeText(it.word, 0, (it.asc - it.desc) / 2); x.restore(); }
      glyphs(x, it);
    }
    if (it.k === 'quote') {
      x.shadowBlur = 0; x.fillStyle = it.accent || '#ffb454'; x.font = st.font(it.size * 2.1); x.textAlign = 'center';
      if (it.open) x.fillText('“', -it.wpx / 2 - it.size * .32, it.size * .35);
      if (it.close) x.fillText('”', it.wpx / 2 + it.size * .3, it.size * .8);
    }
    if (it.under) { x.shadowBlur = 0; x.strokeStyle = it.under; x.lineWidth = 12; x.lineCap = 'round'; x.beginPath(); x.moveTo(-it.wpx / 2, it.size * .46); x.quadraticCurveTo(0, it.size * .38, it.wpx / 2 * a, it.size * .42); x.stroke(); }
    x.restore();
  }

  // dry letters: each one tilted, split by cracks, with crumbs falling off
  function crunch(x, it) {
    const st = STYLE.crunch; m.font = st.font(it.size);
    let px = -it.wpx / 2, i = 0; const by = (it.asc - it.desc) / 2;
    for (const ch of it.word) {
      const cw = m.measureText(ch).width, seed = it.word.charCodeAt(0) + i * 7.3;
      ox.clearRect(0, 0, 1080, 1920); ox.save(); ox.translate(540, 960); ox.font = st.font(it.size); ox.textAlign = 'center';
      const gr = ox.createLinearGradient(0, -it.size * .5, 0, it.size * .5); gr.addColorStop(0, '#ffe9c0'); gr.addColorStop(1, '#d58a3a'); ox.fillStyle = gr; ox.fillText(ch, 0, by);
      ox.globalCompositeOperation = 'destination-out'; ox.strokeStyle = '#000'; ox.lineJoin = 'miter';
      for (let k = 0; k < 2; k++) {
        let cx = -cw * .7, cy = (hash(seed + k) - .5) * it.size * .8; ox.lineWidth = 3 + 3 * hash(seed + k + 2); ox.beginPath(); ox.moveTo(cx, cy);
        for (let j = 1; j <= 5; j++) ox.lineTo(cx + cw * 1.4 * j / 5, cy + (hash(seed + k * 9 + j) - .5) * it.size * .16);
        ox.stroke();
      }
      ox.restore();
      x.save(); x.translate(px + cw / 2, (hash(seed + 3) - .5) * it.size * .1); x.rotate((hash(seed + 4) - .5) * .2);
      x.drawImage(off, 540 - cw, 960 - it.size, cw * 2, it.size * 2, -cw, -it.size, cw * 2, it.size * 2); x.restore();
      for (let k = 0; k < 4; k++) { x.fillStyle = k % 2 ? '#e0a35a' : '#f4cf93'; const sx = px + hash(seed + k * 3) * cw, sy = it.size * .5 + hash(seed + k * 5) * it.size * .45, r = 4 + 9 * hash(seed + k * 11); x.beginPath(); x.moveTo(sx, sy); x.lineTo(sx + r, sy + r * .3); x.lineTo(sx + r * .2, sy + r); x.fill(); }
      px += cw; i++;
    }
  }

  function arcWord(x, it, a) {
    x.save(); x.globalAlpha = a; if (a < 1) x.filter = `blur(${((1 - a) * 12).toFixed(1)}px)`;
    x.font = STYLE.arc.font(it.size); x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillStyle = it.color || STYLE.arc.color; x.shadowColor = 'rgba(20,8,2,.7)'; x.shadowBlur = 18;
    for (const l of it.letters) { x.save(); x.translate(l.x, l.y); x.rotate(l.rot); x.fillText(l.ch, 0, 0); x.restore(); }
    x.restore();
  }

  const round = (g, px, py, w, h, r) => { g.beginPath(); g.roundRect(px, py, w, h, r); };
  // paper and glass objects that carry words; "lines" appear one by one from "t", "step" seconds apart
  const PANELS = {
    note(x, b, t) {
      const w = b.w, h = b.h, a = b.t ? Math.min(1, Math.max(0, (t - b.t) / .13)) : 1; if (!a) return;   // a timed note lands like a word
      x.save(); x.globalAlpha = a; x.translate(b.x, b.y + (1 - a) * 30); x.rotate((b.rot || 0) * Math.PI / 180); x.scale(1.1 - .1 * a, 1.1 - .1 * a);
      x.shadowColor = 'rgba(20,8,2,.55)'; x.shadowBlur = 40; x.shadowOffsetY = 22; x.fillStyle = b.paper || '#f7d86a'; round(x, -w / 2, -h / 2, w, h, 10); x.fill(); x.shadowColor = 'transparent';
      const g = x.createLinearGradient(0, -h / 2, 0, h / 2); g.addColorStop(0, 'rgba(255,255,255,.25)'); g.addColorStop(1, 'rgba(120,70,0,.14)'); x.fillStyle = g; round(x, -w / 2, -h / 2, w, h, 10); x.fill();
      x.fillStyle = 'rgba(255,250,235,.55)'; x.fillRect(-70, -h / 2 - 24, 140, 52);
      x.fillStyle = '#3a2410'; x.font = `700 ${b.size}px Hand`; x.textAlign = 'left'; x.textBaseline = 'middle';
      b.lines.forEach((l, i) => { if (t >= (b.times?.[i] ?? b.t + i * (b.step || .3))) x.fillText(l, -w / 2 + 44, -h / 2 + 90 + i * b.size * .98); });
      if (b.box && t >= b.box) { x.strokeStyle = '#3a2410'; x.lineWidth = 7; round(x, w / 2 - 130, h / 2 - 130, 76, 76, 8); x.stroke(); }
      x.restore();
    },
    tag(x, b) {
      x.save(); x.translate(b.x, b.y); x.rotate((b.rot || 0) * Math.PI / 180);
      x.shadowColor = 'rgba(10,20,5,.55)'; x.shadowBlur = 34; x.shadowOffsetY = 18;
      x.fillStyle = '#f4ead2'; x.beginPath(); x.moveTo(-b.w / 2, -b.h / 2); x.lineTo(b.w / 2 - b.h / 2, -b.h / 2); x.lineTo(b.w / 2, 0); x.lineTo(b.w / 2 - b.h / 2, b.h / 2); x.lineTo(-b.w / 2, b.h / 2); x.closePath(); x.fill();
      x.shadowColor = 'transparent'; x.strokeStyle = '#8a6a3a'; x.lineWidth = 4; x.beginPath(); x.arc(b.w / 2 - b.h * .42, 0, 16, 0, 7); x.stroke();
      x.fillStyle = '#23421c'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = `700 ${b.size}px Hand`; x.fillText(b.label, -b.h * .2, 4);
      x.restore();
    },
    card(x, b, t) {
      const w = b.w, h = b.h, a = Math.min(1, Math.max(0, (t - b.t) / .18)); if (!a) return;
      x.save(); x.globalAlpha = a; x.translate(b.x, b.y - (1 - a) * 60);
      x.shadowColor = 'rgba(0,0,0,.55)'; x.shadowBlur = 50; x.shadowOffsetY = 24; x.fillStyle = 'rgba(244,240,236,.95)'; round(x, -w / 2, -h / 2, w, h, 46); x.fill(); x.shadowColor = 'transparent';
      x.fillStyle = '#e2793a'; round(x, -w / 2 + 36, -h / 2 + 36, 90, 90, 22); x.fill(); x.fillStyle = '#fff'; x.beginPath(); x.arc(-w / 2 + 81, -h / 2 + 79, 24, Math.PI, 0); x.lineTo(-w / 2 + 110, -h / 2 + 96); x.lineTo(-w / 2 + 52, -h / 2 + 96); x.fill(); x.beginPath(); x.arc(-w / 2 + 81, -h / 2 + 106, 8, 0, 7); x.fill();
      x.fillStyle = '#6a625c'; x.font = '700 64px Sans'; x.textAlign = 'left'; x.textBaseline = 'middle'; x.fillText(b.head, -w / 2 + 156, -h / 2 + 82);
      x.fillStyle = '#17120f'; x.font = `700 ${b.size}px Sans`; b.lines.forEach((l, i) => x.fillText(l, -w / 2 + 40, -h / 2 + 196 + i * b.size * 1.18));
      x.restore();
    },
  };

  function draw(x, items, t) {
    for (const it of items) {
      if (it.until !== undefined && t > it.until) continue;
      if (it.panel) { if (t >= it.t) PANELS[it.k](x, it, t); continue; }
      const a = Math.min(1, (t - it.t) / .13); if (a <= 0) continue;
      it.letters ? arcWord(x, it, a) : word(x, it, a);
    }
  }

  // ---- checks, run on stills -----------------------------------------------
  const q = 4, mk = () => { const cv = document.createElement('canvas'); cv.width = 270; cv.height = 480; return cv.getContext('2d', { willReadFrequently: true }); };
  const A = mk(), B = mk();
  function mask(it) {
    A.setTransform(1, 0, 0, 1, 0, 0); A.clearRect(0, 0, 270, 480); A.scale(1 / q, 1 / q);
    if (it.panel) { PANELS[it.k](A, { ...it }, 99); }
    else if (it.letters) { A.font = STYLE.arc.font(it.size); A.textAlign = 'center'; A.textBaseline = 'middle'; A.fillStyle = '#000'; for (const l of it.letters) { A.save(); A.translate(l.x, l.y); A.rotate(l.rot); A.fillText(l.ch, 0, 0); A.restore(); } }
    else { A.save(); A.translate(it.cx, it.cy); A.rotate((it.rot || 0) * Math.PI / 180); glyphs(A, it, '#000'); A.restore(); }
    return A.getImageData(0, 0, 270, 480).data;
  }
  // exceptions, written in production.json: "behind": "why" on a word block, "cut": "why" on a prop, "empty": "why" on a panel
  const VISIBLE = .85, EMPTY = .4;
  function cutProps(shot, front) {
    const bad = [];
    for (const p of shot.props || []) {
      if (p.kind === 'table' || p.cut) continue;   // a table is meant to leave the frame
      const d = front({ ...shot, props: [p] }).getContext('2d').getImageData(0, 0, 1080, 1920).data, hit = (x, y) => d[(y * 1080 + x) * 4 + 3] > 128;
      const row = (y) => Array.from({ length: 1080 }, (_, x) => x).some((x) => hit(x, y)), col = (x) => Array.from({ length: 1920 }, (_, y) => y).some((y) => hit(x, y));
      const sides = [['left', col(0)], ['right', col(1079)], ['top', row(0)], ['bottom', row(1919)]].filter((s) => s[1]).map((s) => s[0]);
      if (sides.length) bad.push(`${p.kind}: cut by the frame (${sides.join(', ')})`);
    }
    return bad;
  }
  function emptyPanels(items, dur) {
    return items.filter((i) => i.panel && i.lines && !i.empty).flatMap((i) => {
      const from = i.t, first = Math.min(...i.lines.map((_, k) => i.times?.[k] ?? from + k * (i.step || .3)), dur), gap = first - from;
      return gap > EMPTY ? [`${i.k}: empty for ${gap.toFixed(2)} s`] : [];
    });
  }
  function check(items, person, props, shot, t) {
    const bad = [...warnings]; if (t !== undefined) items = items.filter((i) => t >= i.t + .15 && (i.until === undefined || t < i.until));
    B.clearRect(0, 0, 270, 480); B.drawImage(person, 0, 0, 270, 480); B.drawImage(props, 0, 0, 270, 480);
    const cover = B.getImageData(0, 0, 270, 480).data;
    const { x: hx, y: hy, s } = shot.cam, face = { x0: hx - .82 * s, x1: hx + .82 * s, y0: hy - .55 * s, y1: hy + 1.0 * s };
    for (const it of items) {
      const d = mask(it); let n = 0, seen = 0, onFace = 0, x0 = 1e4, x1 = -1e4, y0 = 1e4, y1 = -1e4;
      for (let i = 3, p = 0; i < d.length; i += 4, p++) {
        if (d[i] < 200) continue;
        const px = (p % 270) * q, py = Math.floor(p / 270) * q; n++; if (cover[i] < 128) seen++;
        if (px > face.x0 && px < face.x1 && py > face.y0 && py < face.y1) onFace++;
        x0 = Math.min(x0, px); x1 = Math.max(x1, px); y0 = Math.min(y0, py); y1 = Math.max(y1, py);
      }
      const name = it.word || it.k;
      if (!n) { bad.push(`${name}: outside the picture`); continue; }
      const vis = seen / n;
      if (it.z === 'back' && vis < VISIBLE && !it.behind) bad.push(`${name}: only ${Math.round(vis * 100)}% visible`);
      if (it.z !== 'back' && onFace > 0) bad.push(`${name}: covers the face`);
      if (y0 < 220 || y1 > 1540 || x0 < 36 || x1 > 1044 || (y1 > 1000 && x1 > 960)) bad.push(`${name}: outside safe area x${x0}-${x1} y${y0}-${y1}`);
    }
    return bad.slice(0, 12);
  }
  return { layout, draw, check, cutProps, emptyPanels };
})();
