// Dump the motion-blur settings of every film frame: which shot, local time, sub-frames K, shutter and gap-fill.
//   node tools/ghost_looks.mjs --story pickles > looks.json
//   --only <shot>  dump just that shot;  --debug  add the per-mesh kept/dropped list;  --no-adaptive  fixed-K settings only
// Used by ghost_audit.py (optical flow of the rendered film x these settings = pixel gap between sub-frames).
import { chromium } from 'playwright'; import { serve } from './server.mjs'; import path from 'path';
const args = process.argv.slice(2); let story = 'great-stink', NOADAPT = false, ONLY = null, DEBUG = false;
for (let i = 0; i < args.length; i++) { if (args[i] === '--story') story = args[++i]; else if (args[i] === '--no-adaptive') NOADAPT = true; else if (args[i] === '--only') ONLY = args[++i]; else if (args[i] === '--debug') DEBUG = true; }
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const srv = await serve(root); const port = srv.address().port;
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 400, height: 700 } });
p.on('pageerror', e => console.error('[err]', e.message));
await p.goto(`http://127.0.0.1:${port}/src/index.html?w=270&h=480&story=${story}&profile=0`);
await p.waitForFunction('typeof window.setup === "function"');
const info = await p.evaluate(() => window.setup());
if (DEBUG) await p.evaluate(() => { window.__mbDebug = true; });
const FPS = 30, N = info.frames;
const rows = [];
for (const [name, a, z] of info.shots) {
  if (ONLY && name !== ONLY) continue;
  await p.evaluate((n) => window.renderFrame(0, { shot: n, lt: 0, noReturn: true }), name);   // builds the shot (init)
  const f0 = Math.ceil(+a * FPS - 1e-6), f1 = Math.min(N, Math.ceil(+z * FPS - 1e-6));
  const out = await p.evaluate(([n, f0, f1, FPS, start, NOADAPT]) => {
    const s = window.__dbg.shots.find(x => x.name === n), r = [];
    for (let f = f0; f < f1; f++) {
      const lt = f / FPS - start; s.update(lt, s.ctx);
      const L = s.look; let K = Math.max(1, L.subframes | 0), sh = L.shutter ?? 0.5, fill = L.mbFill ?? 0, ex = null;
      if (L.adaptive && !NOADAPT) { ex = JSON.parse(window.renderFrame(0, { shot: n, lt, noReturn: true, adaptOnly: true })); K = ex.K; sh = ex.shutter; fill = ex.fill || fill; }
      r.push([f, +lt.toFixed(4), K, sh, fill, L.motionBlur ?? 0, ex ? ex.Dobj : 0, ex ? ex.Dcam : 0, ex && ex.dbg ? ex.dbg : null]);
    }
    return r;
  }, [name, f0, f1, FPS, +a, NOADAPT]);
  for (const [f, lt, K, sh, fill, mb, Dobj, Dcam, dbg] of out) rows.push({ f, shot: name, lt, K, shutter: sh, fill, mb, Dobj, Dcam, ...(dbg ? { dbg } : {}) });
}
console.log(JSON.stringify(rows));
await b.close(); srv.close();
