// Usage: node render.js preview t1,t2,...   -> PNG frames in build/preview
//        node render.js video               -> build/frames.mp4 (silent, 30 fps)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), { spawn } = require('child_process');
(async () => {
  const mode = process.argv[2] || 'preview';
  const tl = JSON.parse(fs.readFileSync(path.join(__dirname, 'build/timeline.json')));
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  await page.goto('file://' + path.join(__dirname, 'animasi.html'));
  await page.evaluate(async tl => { window.TIMELINE = tl; await document.fonts.load('900 40px "Inter Display"'); await document.fonts.load('700 40px "Inter Display"'); }, tl);
  const grab = async t => {
    const b64 = await page.evaluate(t => { render(t); return document.getElementById('c').toDataURL('image/jpeg', 0.93).split(',')[1]; }, t);
    return Buffer.from(b64, 'base64');
  };
  if (mode === 'preview') {
    fs.mkdirSync(path.join(__dirname, 'build/preview'), { recursive: true });
    for (const t of (process.argv[3] || '2').split(',').map(Number)) {
      const buf = await page.evaluate(t => { render(t); return document.getElementById('c').toDataURL('image/png').split(',')[1]; }, t);
      fs.writeFileSync(path.join(__dirname, `build/preview/t${t.toFixed(2)}.png`), Buffer.from(buf, 'base64'));
    }
  } else {
    const fps = 30, n = Math.round(tl.duration * fps);
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', path.join(__dirname, 'build/frames.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = 0; f < n; f++) {
      const buf = await grab(f / fps);
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (f % 150 === 0) console.log('frame', f, '/', n);
    }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
  }
  await browser.close();
})();
