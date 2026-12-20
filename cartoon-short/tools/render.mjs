// Render the whole film (or a range) to an MP4 (video only) by piping JPEG frames into ffmpeg.
// node tools/render.mjs out.mp4 [--story name --w 1080 --h 1920 --from 0 --to N --step 1 --crf 16]
import { chromium } from 'playwright'; import { serve } from './server.mjs'; import path from 'path'; import { spawn } from 'child_process';
const args = process.argv.slice(2); const out = args.shift();
const opt = { w: 1080, h: 1920, from: 0, to: -1, step: 1, crf: 16, preset: 'medium', story: 'great-stink' };
for (let i = 0; i < args.length; i += 2) opt[args[i].replace(/^--/, '')] = isNaN(+args[i + 1]) ? args[i + 1] : +args[i + 1];
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const srv = await serve(root); const port = srv.address().port;
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 400, height: 700 } });
p.on('pageerror', e => console.log('[err]', e.message));
await p.goto(`http://127.0.0.1:${port}/src/index.html?w=${opt.w}&h=${opt.h}&story=${opt.story}`);
await p.waitForFunction('typeof window.setup === "function"');
const info = await p.evaluate(() => window.setup());
if (opt.info) { console.log(info.frames); await b.close(); srv.close(); process.exit(0); }   // --info 1: just print the frame count
const to = opt.to < 0 ? info.frames : Math.min(opt.to, info.frames);
const fps = 30 / opt.step;
const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
  '-c:v', 'libx264', '-preset', String(opt.preset), '-crf', String(opt.crf), '-pix_fmt', 'yuv420p', '-r', String(fps), out], { stdio: ['pipe', 'inherit', 'inherit'] });
const t0 = Date.now();
for (let f = opt.from; f < to; f += opt.step) {
  const b64 = await p.evaluate(f => window.renderFrame(f, { q: 0.95 }), f);
  const buf = Buffer.from(b64, 'base64');
  if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
  if ((f - opt.from) % 150 === 0) console.log(`frame ${f}/${to}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
}
ff.stdin.end();
await new Promise(r => ff.on('close', r));
console.log('done', out, ((Date.now() - t0) / 1000).toFixed(0) + 's');
await b.close(); srv.close();
