// node shoot.cjs <page.html> <build folder> stills <frame,...> <out folder> | probe <frame,...> | video <frames> <out.mp4>   (NODE_PATH = folder with playwright)
const { chromium } = require('playwright'), { spawn } = require('child_process'), fs = require('fs'), path = require('path');
(async () => {
  const [html, dir, mode, a, b] = process.argv.slice(2), url = p => 'file:///' + path.resolve(p).replace(/\\/g, '/').replace(/^\//, '');
  const where = process.env.CHROME ? { executablePath: process.env.CHROME } : { channel: 'chrome' };
  const browser = await chromium.launch({ ...where, args: ['--allow-file-access-from-files'] }); let bad = '';
  const open = async () => {
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
    page.on('pageerror', e => { bad += e.message + '\n'; }); page.on('console', m => { if (m.type() === 'error') bad += m.text() + '\n'; });
    await page.goto(`${url(html)}?dir=${encodeURIComponent(url(dir))}`); await page.waitForFunction('window.READY', null, { timeout: 30000 }).catch(e => { bad += e.message + '\n'; }); return page;
  };
  const pages = await Promise.all([1, 2, 3, 4].map(open)), report = [];
  if (bad) { console.error(bad.slice(0, 2000)); await browser.close(); process.exit(1); }
  const shot = async (page, f, k) => {
    await page.evaluate(n => window.draw(n), f);
    if (mode !== 'video') report[k] = { frame: f, problems: await page.evaluate(n => window.inspect(n), f) };
    return mode === 'probe' ? null : page.screenshot({ type: 'jpeg', quality: 95 });
  };
  const list = mode === 'video' ? [...Array(+a).keys()] : a.split(',').map(Number);
  const ff = mode === 'video' && spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', b], { stdio: ['pipe', 'inherit', 'inherit'] });
  if (mode === 'stills') fs.mkdirSync(b, { recursive: true });
  for (let i = 0; i < list.length; i += pages.length) {                 // four pages draw neighbouring frames, written in order
    const got = await Promise.all(pages.map((p, k) => list[i + k] === undefined ? null : shot(p, list[i + k], i + k)));
    for (const [k, data] of got.entries()) if (data) {
      if (ff) { if (!ff.stdin.write(data)) await new Promise(r => ff.stdin.once('drain', r)); } else fs.writeFileSync(path.join(b, String(i + k).padStart(3, '0') + '.jpg'), data);
    }
  }
  if (ff) { ff.stdin.end(); if (await new Promise(r => ff.on('close', r))) bad += 'ffmpeg failed\n'; }
  await browser.close(); if (bad) { console.error(bad.slice(0, 2000)); process.exit(1); }
  if (mode !== 'video') console.log(JSON.stringify(report));
})();
