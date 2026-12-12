// node live.js : end-to-end check of the real command. npm start -> fake camera -> VRM, and face OSC arriving on VRChat's port. Close VRChat first.
import assert from 'node:assert/strict'; import { spawn } from 'node:child_process'; import dgram from 'node:dgram';
import puppeteer from 'puppeteer-core';
const osc = dgram.createSocket('udp4'), got = []; osc.on('message', m => got.push(m));
await new Promise((ok, no) => osc.once('error', no).bind(9000, '127.0.0.1', ok));
const server = spawn(process.execPath, ['serve.js'], { cwd: import.meta.dirname, stdio: ['ignore', 'pipe', 'inherit'] });
await new Promise(r => server.stdout.once('data', r));
const browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--ignore-gpu-blocklist', '--enable-gpu', '--use-angle=d3d11',
  '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', `--use-file-for-fake-video-capture=${process.argv[2]}`] });
try {
  const page = await browser.newPage(); page.on('pageerror', e => console.error('PAGE', e.message));
  await page.goto('http://127.0.0.1:8123/web/?vrm=/work/p4/avatar.vrm'); await page.waitForFunction('window.ready', { timeout: 120000 });
  await page.click('#webcam'); await page.click('#osc'); await new Promise(r => setTimeout(r, 6000));
  const ms = []; for (let i = 0; i < 30; i++) { ms.push(await page.$eval('#status', e => e.textContent)); await new Promise(r => setTimeout(r, 100)); }
  console.log(ms.at(-1), '| median', ms.map(s => +s.match(/(\d+) ms/)?.[1]).sort((a, b) => a - b)[15], 'ms | OSC packets', got.length, '|', await page.$eval('#oscState', e => e.textContent));
  assert.ok(got.length > 30 && got.every(m => m.length === 132)); const b = got.at(-1).subarray(28); console.log('smile', b[70], 'jaw', b[36], 'blinkL', b[9]);
} finally { await browser.close(); server.kill(); osc.close(); }
