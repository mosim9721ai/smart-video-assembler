// Try several cameras on one moment of a shot and save one still per camera (then build a sheet with sheet.py).
//   node tools/camgrid.mjs OUTDIR --story pickles --shot parcel:1.2 [--w 540 --h 960] "px,py,pz,tx,ty,tz,fov[,focus]" "..." ...
// The shot's own update() still runs (so props/dog pose are right); only the camera and focus distance are replaced.
import { chromium } from 'playwright'; import { serve } from './server.mjs'; import path from 'path'; import fs from 'fs';
const args = process.argv.slice(2); const outDir = args.shift(); let story = 'great-stink', shot = null, w = 540, h = 960; const cams = [];
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--story') story = args[++i]; else if (args[i] === '--shot') shot = args[++i]; else if (args[i] === '--w') w = +args[++i]; else if (args[i] === '--h') h = +args[++i]; else cams.push(args[i].split(',').map(Number));
}
fs.mkdirSync(outDir, { recursive: true });
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const srv = await serve(root); const port = srv.address().port;
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const pg = await b.newPage({ viewport: { width: 400, height: 700 } });
pg.on('pageerror', e => console.log('[err]', e.message));
await pg.goto(`http://127.0.0.1:${port}/src/index.html?w=${w}&h=${h}&story=${story}&profile=0&ov=subframes:1`);
await pg.waitForFunction('typeof window.setup === "function"'); await pg.evaluate(() => window.setup());
const [name, lt] = shot.split(':');
for (let i = 0; i < cams.length; i++) {
  const c = cams[i];
  await pg.evaluate(c => { window.__camOv = { p: c.slice(0, 3), t: c.slice(3, 6), fov: c[6], focus: c[7] }; }, c);
  const b64 = await pg.evaluate(([n, lt]) => window.renderFrame(0, { shot: n, lt: +lt, noCaptions: true }), [name, lt]);
  fs.writeFileSync(path.join(outDir, `cam${i}.jpg`), Buffer.from(b64, 'base64')); console.log('cam', i, c.join(','));
}
await b.close(); srv.close();
