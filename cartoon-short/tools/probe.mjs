// Probe a shot: set it up at local time lt, then evaluate a JS expression in the page.
//   node tools/probe.mjs --story pickles --shot parcel:1.3 'JSON.stringify([...])'
// In the expression: s = the shot object (so s.D, s.Cb ... are its props), c = camera, T = THREE-free helpers:
//   at(lt) re-runs s.update(lt) and returns nothing; wp(obj) = world position of an Object3D as [x,y,z] (rounded to mm).
import { chromium } from 'playwright'; import { serve } from './server.mjs'; import path from 'path';
const args = process.argv.slice(2); let story = 'great-stink', shot = null; const exprs = [];
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--story') story = args[++i]; else if (args[i] === '--shot') shot = args[++i]; else exprs.push(args[i]);
}
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const srv = await serve(root); const port = srv.address().port;
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 400, height: 700 } });
p.on('pageerror', e => console.log('[err]', e.message));
await p.goto(`http://127.0.0.1:${port}/src/index.html?w=270&h=480&story=${story}&profile=0`);
await p.waitForFunction('typeof window.setup === "function"');
await p.evaluate(() => window.setup());
const [name, lt] = shot.split(':');
await p.evaluate(([n, lt]) => window.renderFrame(0, { shot: n, lt: +lt, noReturn: true }), [name, lt]);
for (const e of exprs) {
  const r = await p.evaluate(`(() => { const s = window.__dbg.current, c = s.ctx.camera;
    const wp = o => { o.updateWorldMatrix(true, false); const m = o.matrixWorld.elements; return [m[12], m[13], m[14]].map(v => Math.round(v * 1000) / 1000); };
    const at = l => { s.update(l, s.ctx); s.ctx.camera.updateMatrixWorld(true); };
    ${e} })()`);
  console.log(r);
}
await b.close(); srv.close();
