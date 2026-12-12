// node capture.js <video> <vrm> <outDir> [fps=5] [seconds=999]: headless run over a video file; saves frames + stats.json
import fs from 'node:fs'; import path from 'node:path';
import puppeteer from 'puppeteer-core';
import { root, serve } from './serve.js';
const [video, vrm, out, fps = 5, secs = 999] = process.argv.slice(2);
const server = await serve(0);
const browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
  args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'], defaultViewport: { width: 1200, height: 600 } });
try {
  const page = await browser.newPage();
  page.on('pageerror', e => console.error('PAGE', e.message));
  page.on('requestfailed', r => r.url().startsWith('blob:') || console.error('REQ', r.url()));
  page.on('response', r => r.status() >= 400 && !r.url().endsWith('favicon.ico') && console.error(r.status(), r.url()));
  await page.goto(`http://127.0.0.1:${server.address().port}/web/index.html?manual&video=/${video}&vrm=/${vrm}`);
  await page.waitForFunction('window.ready', { timeout: 120000 });
  const dur = Math.min(await page.evaluate('video.duration'), secs), dir = path.resolve(root, out); fs.mkdirSync(dir, { recursive: true });
  const stats = [];
  for (let i = 0, t = 0; t < dur; t = ++i / fps) {
    stats.push(await page.evaluate(async (t, dt) => {
      const s = await window.seekStep(t, dt);
      return { t, pose: s.pose, face: s.face, hands: s.hands > 0, hip: s.solved && s.solved.hipHeight / s.solved.legLength };
    }, t, 1 / fps));
    await page.screenshot({ path: path.join(dir, `f${String(i).padStart(4, '0')}.png`) });
  }
  fs.writeFileSync(path.join(dir, 'stats.json'), JSON.stringify(stats));
  const hip = stats.filter(s => s.hip).map(s => s.hip), pct = k => (100 * stats.filter(s => s[k]).length / stats.length).toFixed(0);
  console.log(`frames=${stats.length} pose=${pct('pose')}% face=${pct('face')}% hands=${pct('hands')}% hip/leg min=${Math.min(...hip).toFixed(2)} max=${Math.max(...hip).toFixed(2)}`);
} finally { await browser.close(); server.close(); }
