// Screenshot a test page: node tools/shot.mjs test/sheet.html out.png W H
import { chromium } from 'playwright'; import { serve } from './server.mjs'; import path from 'path';
const [,, page, out, W = 1080, H = 1920] = process.argv;
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const srv = await serve(root); const port = srv.address().port;
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: +W, height: +H } });
p.on('console', m => console.log('[page]', m.text())); p.on('pageerror', e => console.log('[err]', e.message));
await p.goto(`http://127.0.0.1:${port}/${page}`);
await p.waitForFunction('window.done === true', null, { timeout: 120000 });
await p.screenshot({ path: out });
await b.close(); srv.close();
