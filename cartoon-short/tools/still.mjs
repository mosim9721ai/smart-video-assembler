// Render specific frames to JPEG for inspection: node tools/still.mjs outdir f1 f2 ... [--story name] [--w 540 --h 960] [--shot name:lt]
//   [--nocap] leaves the captions out (covers, thumbnails); [--q 0.98] sets the JPEG quality (default 0.93); [--param "ov=k:v,..."] overrides look values
import { chromium } from 'playwright'; import { serve } from './server.mjs'; import path from 'path'; import fs from 'fs';
const args = process.argv.slice(2); const outDir = args.shift();
let w = 1080, h = 1920, story = 'great-stink', profile = 0, extra = '', noCaptions = false, q = 0.93; const frames = []; const shots = [];
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--w') w = +args[++i]; else if (args[i] === '--story') story = args[++i]; else if (args[i] === '--h') h = +args[++i];
  else if (args[i] === '--shot') shots.push(args[++i]); else if (args[i] === '--profile') profile = 1; else if (args[i] === '--nocap') noCaptions = true; else if (args[i] === '--q') q = +args[++i]; else if (args[i] === '--param') extra += '&' + args[++i]; else frames.push(+args[i]);
}
fs.mkdirSync(outDir, { recursive: true });
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const srv = await serve(root); const port = srv.address().port;
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 400, height: 700 } });
p.on('console', m => console.log('[page]', m.text())); p.on('pageerror', e => console.log('[err]', e.message));
await p.goto(`http://127.0.0.1:${port}/src/index.html?w=${w}&h=${h}&story=${story}&profile=${profile}${extra}`);
await p.waitForFunction('typeof window.setup === "function"');
const info = await p.evaluate(() => window.setup());
console.log(JSON.stringify(info.shots));
for (const f of frames) {
  const t0 = Date.now();
  const b64 = await p.evaluate(([f, o]) => window.renderFrame(f, o), [f, { noCaptions, q }]);
  fs.writeFileSync(path.join(outDir, `f${String(f).padStart(5, '0')}.jpg`), Buffer.from(b64, 'base64'));
  console.log('frame', f, Date.now() - t0, 'ms');
}
for (const s of shots) {
  const [name, lt] = s.split(':');
  const t0 = Date.now();
  const b64 = await p.evaluate(([n, lt, o]) => window.renderFrame(0, Object.assign({ shot: n, lt: +lt }, o)), [name, lt, { noCaptions, q }]);
  fs.writeFileSync(path.join(outDir, `${name}_${lt}.jpg`), Buffer.from(b64, 'base64'));
  console.log('shot', name, lt, Date.now() - t0, 'ms');
}
await b.close(); srv.close();
