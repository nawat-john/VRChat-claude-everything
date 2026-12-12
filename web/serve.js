// Static server for the project root, localhost only. `npm start` -> http://127.0.0.1:8123/web/
// (python -m http.server sends .mjs as text/plain, which browsers refuse to run as a module.)
import dgram from 'node:dgram'; import fs from 'node:fs'; import http from 'node:http'; import path from 'node:path';
export const root = path.resolve(import.meta.dirname, '..');
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.wasm': 'application/wasm' };
const udp = dgram.createSocket('udp4'); udp.unref();
const str = s => { const b = Buffer.alloc((s.length >> 2) * 4 + 4); b.write(s); return b; }; // OSC strings end in 1-4 zeros
export const oscFace = body => Buffer.concat([str('/tracking/face/v1'), str(',b'), Buffer.from([0, 0, 0, 102]), body, Buffer.alloc(2)]);
/** POST /osc/face, 102 bytes -> VRChat's OSC input. The content type forces a CORS preflight, so other web sites cannot post here. */
function face(req, res, oscPort) {
  const parts = []; let n = 0;
  req.on('data', d => { if ((n += d.length) > 102) req.destroy(); else parts.push(d); });
  req.on('end', () => {
    const ok = n === 102 && req.headers['content-type'] === 'application/octet-stream';
    if (ok) udp.send(oscFace(Buffer.concat(parts)), oscPort, '127.0.0.1');
    res.writeHead(ok ? 204 : 400).end();
  });
}
export const serve = (port, oscPort = 9000) => new Promise((resolve, reject) => {
  const server = http.createServer((req, res) => {
    if (req.method === 'POST' && req.url === '/osc/face') return face(req, res, oscPort);
  let f = path.join(root, decodeURIComponent(new URL(req.url, 'http://x').pathname));
    if (f.endsWith(path.sep)) f += 'index.html';
    if (!f.startsWith(root + path.sep) || !fs.statSync(f, { throwIfNoEntry: false })?.isFile()) return res.writeHead(404).end();
    res.writeHead(200, { 'content-type': MIME[path.extname(f)] ?? 'application/octet-stream' }); fs.createReadStream(f).pipe(res);
  }).listen(port, '127.0.0.1', () => resolve(server)).on('error', reject);
});
if (process.argv[1] === import.meta.filename) { await serve(8123); console.log('http://127.0.0.1:8123/web/'); }
