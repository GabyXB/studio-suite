// node frames.cjs <work folder> stills <frame:label,frame:label,...> <out folder>   (writes 000.jpg, 001.jpg, ...)   |   video <from> <to> <out.mp4>   |   audit (one line per fault the page finds; "no audit" if the kit has none)
const { chromium } = require('playwright'), { spawn } = require('child_process'), fs = require('fs'), path = require('path');
(async () => {
  const [work, mode, a, b, c] = process.argv.slice(2);
  const browser = await chromium.launch({ channel: 'chrome', args: ['--allow-file-access-from-files', '--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage(); let bad = '';
  page.on('pageerror', (e) => { bad += e.stack + '\n'; }); page.on('console', (m) => { if (m.type() === 'error') bad += m.text() + '\n'; });
  await page.goto('file:///' + path.resolve(work, 'index.html').replace(/\\/g, '/'));
  try { await page.waitForFunction('window.READY', null, { timeout: 40000 }); } catch { console.error('page did not start\n' + bad); process.exit(1); }
  const grab = async (n, label) => Buffer.from((await page.evaluate(([k, l]) => window.grab(k, .93, l), [n, label])).split(',')[1], 'base64');
  if (mode === 'audit') console.log((await page.evaluate(async () => window.audit ? ['audited ' + (window.AUDITED || 'nothing covered, empty or cut'), ...(await window.audit())] : ['no audit'])).join('\n'));
  else if (mode === 'stills') { fs.mkdirSync(b, { recursive: true }); for (const [i, x] of a.split(',').entries()) { const [n, label] = x.split(':'); fs.writeFileSync(path.join(b, `${String(i).padStart(3, '0')}.jpg`), await grab(+n, label)); } }
  else {
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-r', '30', c], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let n = +a; n < +b; n++) if (!ff.stdin.write(await grab(n))) await new Promise((r) => ff.stdin.once('drain', r));
    ff.stdin.end(); if (await new Promise((r) => ff.on('close', r))) bad += 'ffmpeg failed\n';
  }
  await browser.close(); if (bad) { console.error(bad.slice(0, 3000)); process.exit(1); }
})();
