// Screenshot a 2D test page (e.g. stories/<name>/test/animals.html): node tools/sheet.mjs <page> <out.png>
import { chromium } from 'playwright';
import { serve } from './server.mjs';
const [page, out] = process.argv.slice(2);
const srv = await serve(new URL('..', import.meta.url).pathname); const port = srv.address().port;
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 2400, height: 2200 } });
p.on('console', m => console.log('[page]', m.text())); p.on('pageerror', e => console.log('[err]', e.message));
await p.goto(`http://127.0.0.1:${port}/${page}`);
await p.waitForFunction('window.done === true', null, { timeout: 60000 });
await (await p.$('canvas')).screenshot({ path: out });
await b.close(); srv.close();
