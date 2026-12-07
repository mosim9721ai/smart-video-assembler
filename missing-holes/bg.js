// bg.js — greyscale watercolour backgrounds, painted once into cached canvases (they never boil; thinner, greyer lines, mid greys).
// wash / paperGrain / withCanvas / makeBG / drawBG adapted from the Lemo-Opuscar rubber-hose demo (MIT, see CREDITS); the sets are this film's own.
import * as T from './toon.js';
import { P } from './chars.js';
import { mulberry } from '/core/lib.js';
const { shape, ell, arc, rr, rect, spline, quad } = T;

export function wash(pts, col, o = {}) {
  const g = T.g, Pth = shape(pts, { fill: col, stroke: false, boil: 0 });
  const rnd = mulberry(o.seed ?? 7);
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.clip(Pth);
  const bb = pts.map(p => T.tx(p[0], p[1])), xs = bb.map(p => p[0]), ys = bb.map(p => p[1]);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const n = Math.min(110, Math.max(8, ((x1 - x0) * (y1 - y0)) / 9000 | 0));
  g.filter = 'blur(10px)';
  for (let i = 0; i < n; i++) { const r = 20 + rnd() * 90; g.fillStyle = rnd() > .5 ? `rgba(26,28,30,${.03 + rnd() * .05})` : `rgba(250,252,255,${.03 + rnd() * .05})`; g.beginPath(); g.ellipse(x0 + rnd() * (x1 - x0), y0 + rnd() * (y1 - y0), r, r * (.5 + rnd() * .6), rnd() * 3, 0, 7); g.fill(); }
  if ((o.edge ?? .16) > 0) { g.filter = 'blur(7px)'; g.strokeStyle = `rgba(16,18,20,${o.edge ?? .16})`; g.lineWidth = 26; g.stroke(Pth); }
  g.filter = 'none'; g.restore();
  if (o.line !== false) T.outline(Pth, o.lw ?? 3.2, o.lineCol ?? '#272A2D');
  return Pth;
}
function paperGrain(g, w, h, seed = 3) {
  const rnd = mulberry(seed); g.setTransform(1, 0, 0, 1, 0, 0);
  for (let i = 0; i < w * h / 900; i++) { g.fillStyle = rnd() > .5 ? 'rgba(16,18,20,.06)' : 'rgba(252,254,255,.05)'; g.fillRect(rnd() * w, rnd() * h, 1 + rnd() * 2, 1 + rnd() * 2); }
}
function withCanvas(bg, fn) {
  const prev = T.g, oldB = T.BASE.slice(), oldL = T.S.lwScale, { PS, ox, oy } = bg;
  T.init(bg.cv); T.BASE.splice(0, 6, PS, 0, 0, PS, -ox * PS, -oy * PS); T.S.lwScale = PS; T.frame(0, { amp: 0 });
  const raw = () => T.g.setTransform(PS, 0, 0, PS, -ox * PS, -oy * PS);
  fn(T.g, raw); T.g.setTransform(1, 0, 0, 1, 0, 0);
  paperGrain(T.g, bg.cv.width, bg.cv.height, ox + 3);
  T.BASE.splice(0, 6, ...oldB); T.S.lwScale = oldL; T.init(prev.canvas);
}
function makeBG(x0, y0, x1, y1, PS) { const cv = document.createElement('canvas'); cv.width = Math.round((x1 - x0) * PS); cv.height = Math.round((y1 - y0) * PS); return { cv, ox: x0, oy: y0, PS, w: x1 - x0, h: y1 - y0 }; }
// cam = {x, y, z}: the world point at the frame centre (540, 960) and the zoom; squash = the painting breathes around pivotY
export function drawBG(sg, bg, cam, squash = 0, pivotY = 1700) {
  const z = cam.z, ox = 540 - cam.x * z, oy = 960 - cam.y * z;
  if (window.__bgCheck) {   // debug: does the painted set cover the whole gate at this camera?
    const sx = 1 - squash * .4, sy = 1 + squash, X0 = bg.ox * sx * z + ox, X1 = (bg.ox + bg.w) * sx * z + ox;
    const Y0 = (pivotY + (bg.oy - pivotY) * sy) * z + oy, Y1 = (pivotY + (bg.oy + bg.h - pivotY) * sy) * z + oy;
    if (X0 > 22 || X1 < 1058 || Y0 > 22 || Y1 < 1898) window.__bgCheck.push([+X0.toFixed(0), +X1.toFixed(0), +Y0.toFixed(0), +Y1.toFixed(0)]);
  }
  sg.save(); sg.setTransform(z, 0, 0, z, ox, oy);
  if (squash) { sg.translate(0, pivotY); sg.scale(1 - squash * .4, 1 + squash); sg.translate(0, -pivotY); }
  sg.drawImage(bg.cv, bg.ox, bg.oy, bg.w, bg.h); sg.restore();
}
export const camBase = cam => [cam.z, 0, 0, cam.z, 540 - cam.x * cam.z, 960 - cam.y * cam.z];

// —— The hangar: corrugated walls, an arched truss, high windows, lamps, a chalkboard on an easel, a concrete floor ——
export const HG = { floor: 1700, board: { x: 1760, y: 820, w: 700, h: 560 }, planeX: 950 };
export function paintHangar() {
  const bg = makeBG(-300, -700, 2800, 3000, 1.2);
  withCanvas(bg, (g, raw) => {
    wash(rect(-310, -710, 3120, 2420), '#8E9499', { line: false, seed: 1, edge: 0 });
    raw(); for (let x = -300; x < 2800; x += 56) { g.fillStyle = 'rgba(250,252,255,.08)'; g.fillRect(x, -700, 20, 2400); g.fillStyle = 'rgba(16,18,20,.07)'; g.fillRect(x + 36, -700, 6, 2400); }
    // arched roof truss
    for (const [y0, col] of [[-560, '#3B3F43'], [-470, '#4A4E52']]) wash(spline([[-320, y0 + 380], [400, y0 + 40], [1250, y0 - 40], [2100, y0 + 40], [2820, y0 + 380], [2820, y0 + 410], [2100, y0 + 72], [1250, y0 - 8], [400, y0 + 72], [-320, y0 + 410]], true, 8), col, { seed: y0 & 63, edge: .1 });
    raw(); g.strokeStyle = 'rgba(40,43,46,.75)'; g.lineWidth = 6;
    for (let i = 0; i < 26; i++) { const x = -300 + i * 120, ya = -480 + Math.abs(x - 1250) * Math.abs(x - 1250) / 9000, yb = ya + 92; g.beginPath(); g.moveTo(x, ya); g.lineTo(x + 60, yb); g.lineTo(x + 120, ya + (Math.abs(x + 120 - 1250) ** 2 - Math.abs(x - 1250) ** 2) / 9000); g.stroke(); }
    // high windows
    for (let i = 0; i < 6; i++) { const x = -120 + i * 500; wash(rr(x, -90, 300, 200, 6), '#55595D', { seed: 30 + i }); wash(rr(x + 14, -76, 272, 172, 3), '#C7CBCF', { seed: 40 + i, edge: .08 }); raw(); g.strokeStyle = 'rgba(40,43,46,.6)'; g.lineWidth = 5; for (let k = 1; k < 3; k++) { g.beginPath(); g.moveTo(x + k * 100, -76); g.lineTo(x + k * 100, 96); g.stroke(); } g.beginPath(); g.moveTo(x + 14, 10); g.lineTo(x + 286, 10); g.stroke(); }
    // lamps
    for (const x of [600, 1400, 2250]) { raw(); g.strokeStyle = '#2A2D30'; g.lineWidth = 4; g.beginPath(); g.moveTo(x, -420); g.lineTo(x, 300); g.stroke(); wash(spline([[x - 90, 380], [x - 30, 300], [x + 30, 300], [x + 90, 380]], true, 5), '#4D5155', { seed: x }); wash(ell(x, 380, 90, 16), '#D4D8DB', { seed: x + 1, edge: .05 }); }
    // wall base, a toolboard, oil drums
    wash(rect(-310, 1560, 3120, 140), '#6E7378', { seed: 5, edge: .08 });
    wash(rr(-250, 1080, 420, 360, 8), '#6A6F74', { seed: 6 });
    raw(); g.strokeStyle = 'rgba(30,33,36,.7)'; g.lineWidth = 7;
    for (const [x, y, l, a] of [[-200, 1140, 140, .2], [-120, 1150, 160, -.1], [-30, 1135, 120, .05], [60, 1150, 150, .3], [-180, 1300, 180, -.2], [-20, 1290, 140, 0]]) { g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.sin(a) * l, y + Math.cos(a) * l); g.stroke(); }
    for (const [x, s] of [[-210, 1], [-60, .95]]) { wash(rr(x, 1700 - 230 * s, 140 * s, 230 * s, 14), '#5C6166', { seed: x & 31 }); raw(); g.strokeStyle = 'rgba(30,33,36,.55)'; g.lineWidth = 4; for (const f of [.3, .7]) { g.beginPath(); g.moveTo(x, 1700 - 230 * s * f); g.lineTo(x + 140 * s, 1700 - 230 * s * f); g.stroke(); } }
    // workbench (right)
    wash(rect(2530, 1440, 300, 30), '#4A4E52', { seed: 7 }); wash(rect(2550, 1470, 22, 230), '#4A4E52', { seed: 8 }); wash(rect(2780, 1470, 22, 230), '#4A4E52', { seed: 9 });
    wash(rr(2580, 1370, 120, 70, 6), '#73787D', { seed: 10 });
    // the floor
    wash(rect(-310, 1700, 3120, 1310), '#A7ACB0', { line: false, seed: 11, edge: 0 });
    raw(); g.strokeStyle = 'rgba(40,43,46,.22)'; g.lineWidth = 3;
    for (const y of [1760, 1860, 2010, 2220, 2500, 2850]) { g.beginPath(); g.moveTo(-300, y); g.lineTo(2800, y); g.stroke(); }
    for (let i = 0; i < 9; i++) { g.fillStyle = 'rgba(30,33,36,.06)'; g.beginPath(); g.ellipse(200 + i * 330, 1800 + (i % 3) * 170, 90, 22, 0, 0, 7); g.fill(); }
    wash(rect(-310, 1694, 3120, 12), '#4A4E52', { seed: 12, lw: 2.4 });
    // the chalkboard on its easel
    const B = HG.board;
    for (const s of [-1, 1]) wash(spline([[B.x + B.w / 2 + s * (B.w / 2 - 40), B.y + B.h - 10], [B.x + B.w / 2 + s * (B.w / 2 + 30), HG.floor + 4], [B.x + B.w / 2 + s * (B.w / 2 + 6), HG.floor + 4], [B.x + B.w / 2 + s * (B.w / 2 - 60), B.y + B.h - 10]], true, 3), '#4F453E', { seed: 13 + s });
    wash(rr(B.x - 26, B.y - 26, B.w + 52, B.h + 52, 10), '#4F453E', { seed: 15 });
    wash(rr(B.x, B.y, B.w, B.h, 4), '#3A3F43', { seed: 16, edge: .2, lineCol: '#1A1C1E' });
    raw(); for (let i = 0; i < 18; i++) { g.strokeStyle = 'rgba(235,238,240,.05)'; g.lineWidth = 30; g.beginPath(); g.moveTo(B.x + 30 + i * 37, B.y + 20); g.lineTo(B.x + 10 + i * 37, B.y + B.h - 20); g.stroke(); }
    wash(rect(B.x - 10, B.y + B.h + 2, B.w + 20, 18), '#5E544C', { seed: 17 });
  });
  return bg;
}

// —— Sky and airfield: clouds, a far line of hills and hangars, a control tower, the runway ——
export const SKY = { horizon: 1000, runway: 1240 };
export function paintSky() {
  const bg = makeBG(-900, -2900, 4300, 2300, .9);
  withCanvas(bg, (g, raw) => {
    wash(rect(-910, -2910, 5220, 3920), '#B4BABF', { line: false, seed: 21, edge: 0 });
    raw(); for (let i = 0; i < 10; i++) { g.fillStyle = `rgba(250,252,255,${.04 + i * .011})`; g.fillRect(-900, -2900 + i * 390, 5200, 390); }
    const rnd = mulberry(22);
    for (let i = 0; i < 22; i++) { const cx = -600 + rnd() * 4800, cy = -2300 + rnd() * 3000, w = 220 + rnd() * 360; const pts = []; for (let k = 0; k < 9; k++) { const a = Math.PI + k / 8 * Math.PI; pts.push([cx + Math.cos(a) * w * (.6 + rnd() * .4), cy + Math.sin(a) * w * .35 * (.6 + rnd() * .5)]); } pts.push([cx + w * .9, cy + 30], [cx - w * .9, cy + 30]); wash(spline(pts, true, 5), '#E3E6E9', { seed: 23 + i, edge: .07, lineCol: '#80868B', lw: 2.4 }); }
    wash(spline([[-910, 1010], [-200, 900], [400, 950], [900, 860], [1600, 940], [2300, 870], [3000, 930], [3700, 860], [4310, 940], [4310, 1100], [-910, 1100]], true, 8), '#7F858A', { seed: 24, edge: .08 });
    for (const [x, w, h] of [[300, 520, 190], [1100, 380, 150], [2600, 600, 210], [3500, 420, 160]]) { wash(spline([[x, 1060], [x, 1060 - h * .6], [x + w / 2, 1060 - h], [x + w, 1060 - h * .6], [x + w, 1060]], true, 6), '#686E73', { seed: x & 63 }); wash(rect(x + w * .3, 1060 - h * .5, w * .4, h * .5), '#4D5257', { seed: (x & 63) + 1 }); }
    wash(rect(1900, 760, 70, 300), '#5D6267', { seed: 25 }); wash(rr(1860, 690, 150, 90, 6), '#5D6267', { seed: 26 }); wash(rr(1878, 708, 114, 46, 3), '#C9CDD1', { seed: 27, edge: .06 });
    raw(); g.strokeStyle = '#2E3134'; g.lineWidth = 4; g.beginPath(); g.moveTo(2400, 1060); g.lineTo(2400, 860); g.stroke();
    wash(spline([[2400, 868], [2520, 880], [2510, 920], [2400, 912]], true, 4), '#D2D6DA', { seed: 28 });
    wash(rect(-910, 1060, 5220, 1250), '#959BA0', { line: false, seed: 29, edge: 0 });
    wash(rect(-910, 1160, 5220, 170), '#B9BEC2', { seed: 30, edge: .06 });
    raw(); g.fillStyle = 'rgba(250,252,255,.7)'; for (let x = -900; x < 4300; x += 220) g.fillRect(x, 1240, 110, 12);
    g.fillStyle = 'rgba(30,33,36,.08)'; for (let i = 0; i < 30; i++) g.fillRect(-900 + rnd() * 5200, 1340 + rnd() * 500, 60 + rnd() * 200, 6);
  });
  return bg;
}

// —— The apron at dusk: a row of parking spots with painted lines and chocks (the planes are drawn live) ——
export const APRON = { ground: 1500, spots: [200, 900, 1600, 2300, 3000, 3700, 4400] };
export function paintApron() {
  const bg = makeBG(-600, -400, 5000, 2600, .9);
  withCanvas(bg, (g, raw) => {
    wash(rect(-610, -410, 5620, 1530), '#7C8287', { line: false, seed: 31, edge: 0 });
    raw(); for (let i = 0; i < 8; i++) { g.fillStyle = `rgba(240,243,246,${.02 + i * .03})`; g.fillRect(-600, -400 + i * 190, 5600, 190); }
    wash(ell(2400, 1110, 900, 120), '#C9CDD1', { seed: 32, edge: 0, line: false });
    wash(spline([[-610, 1110], [400, 1050], [1300, 1090], [2300, 1030], [3300, 1080], [4300, 1040], [5010, 1080], [5010, 1160], [-610, 1160]], true, 8), '#50555A', { seed: 33, edge: .06 });
    wash(rect(-610, 1150, 5620, 1460), '#6C7277', { line: false, seed: 34, edge: 0 });
    raw(); g.strokeStyle = 'rgba(235,238,241,.5)'; g.lineWidth = 9;
    for (const x of APRON.spots) { g.beginPath(); g.moveTo(x - 330, APRON.ground + 60); g.lineTo(x - 330, APRON.ground - 160); g.stroke(); }
    g.beginPath(); g.moveTo(-600, APRON.ground + 60); g.lineTo(5000, APRON.ground + 60); g.stroke();
    g.fillStyle = 'rgba(20,22,24,.1)'; for (const x of APRON.spots) { g.beginPath(); g.ellipse(x + 40, APRON.ground + 20, 260, 34, 0, 0, 7); g.fill(); }
  });
  return bg;
}

// —— The ballroom: damask wallpaper, wainscot, a chandelier, a checker floor ——
export const BALL = { floor: 1720 };
export function paintBallroom() {
  const bg = makeBG(-200, -300, 1500, 3000, 1.1);
  withCanvas(bg, (g, raw) => {
    wash(rect(-210, -310, 1720, 1720), '#8B9196', { line: false, seed: 41, edge: 0 });
    raw(); for (let x = -160; x < 1500; x += 120) for (let y = -260; y < 1300; y += 150) { const o = ((y / 150) | 0) % 2 ? 60 : 0; g.fillStyle = 'rgba(30,33,36,.16)'; g.beginPath(); g.ellipse(x + o, y, 18, 30, 0, 0, 7); g.fill(); g.beginPath(); g.moveTo(x + o, y - 46); g.lineTo(x + o + 12, y - 30); g.lineTo(x + o - 12, y - 30); g.fill(); g.fillStyle = 'rgba(250,252,255,.08)'; g.fillRect(x + o - 2, y - 70, 4, 140); }
    wash(rect(-210, -310, 1720, 70), '#3D4145', { seed: 42 }); wash(rect(-210, -240, 1720, 18), '#5A5F63', { seed: 43 });
    wash(rect(-210, 1300, 1720, 420), '#5E6368', { seed: 44, edge: .08 });
    raw(); g.strokeStyle = 'rgba(25,27,29,.4)'; g.lineWidth = 4; for (let x = -160; x < 1500; x += 220) { g.strokeRect(x, 1350, 170, 320); }
    wash(rect(-210, 1290, 1720, 20), '#3D4145', { seed: 45 });
    // tall windows with drapes
    for (const x of [-120, 1180]) { wash(rr(x, 80, 260, 900, 10), '#B9BEC2', { seed: 46 + (x & 7) }); wash(spline([[x - 30, 40], [x + 80, 60], [x + 50, 600], [x + 90, 1010], [x - 40, 1010]], true, 6), '#4A4F53', { seed: 48 }); wash(spline([[x + 290, 40], [x + 180, 60], [x + 210, 600], [x + 170, 1010], [x + 300, 1010]], true, 6), '#4A4F53', { seed: 49 }); }
    // checker floor
    wash(rect(-210, 1720, 1720, 1290), '#A3A8AC', { line: false, seed: 50, edge: 0 });
    raw(); g.fillStyle = 'rgba(30,33,36,.35)'; for (let r = 0; r < 13; r++) for (let c = -2; c < 18; c++) if ((r + c) % 2) { const y0 = 1720 + r * 100, sh = (r * 22); g.beginPath(); g.moveTo(c * 110 - sh, y0); g.lineTo(c * 110 + 110 - sh, y0); g.lineTo(c * 110 + 110 - sh - 22, y0 + 100); g.lineTo(c * 110 - sh - 22, y0 + 100); g.fill(); }
    wash(rect(-210, 1712, 1720, 14), '#3D4145', { seed: 51, lw: 2.4 });
  });
  return bg;
}

// —— The street in the rain: a brick facade with a lit doorway (the ballroom shows through it), a pavement, a lamp ——
export const STREET = { door: { x: 640, y: 860, w: 300, h: 480 }, ground: 1340 };
export function paintStreet() {
  const bg = makeBG(-1600, -1100, 3200, 2900, .8);
  withCanvas(bg, (g, raw) => {
    wash(rect(-1610, -1110, 4820, 2460), '#6F757A', { line: false, seed: 61, edge: 0 });
    raw(); g.strokeStyle = 'rgba(30,33,36,.28)'; g.lineWidth = 3;
    for (let y = -1100; y < 1340; y += 44) { g.beginPath(); g.moveTo(-1600, y); g.lineTo(3200, y); g.stroke(); const o = ((y / 44) | 0) % 2 ? 50 : 0; for (let x = -1600 + o; x < 3200; x += 100) { g.beginPath(); g.moveTo(x, y); g.lineTo(x, y + 44); g.stroke(); } }
    const D = STREET.door;
    wash(spline([[D.x - 70, D.y + D.h], [D.x - 70, D.y - 20], [D.x + D.w / 2, D.y - 130], [D.x + D.w + 70, D.y - 20], [D.x + D.w + 70, D.y + D.h]], true, 6), '#4F5458', { seed: 62 });
    wash(rr(D.x - 160, D.y - 290, D.w + 320, 90, 8), '#7C8287', { seed: 63 });   // a marquee of bulbs over the door (no lettering)
    for (let i = 0; i < 11; i++) { const bx = D.x - 130 + i * (D.w + 260) / 10; wash(ell(bx, D.y - 245, 15, 15), '#F2F4F6', { seed: 90 + i, edge: 0, lw: 2.4 }); }
    for (const x of [-1300, -700, 1500, 2200, 2800]) { wash(rr(x, 300, 240, 380, 6), '#3B3F43', { seed: 64 + (x & 15) }); wash(rr(x + 16, 316, 208, 348, 3), '#8E9499', { seed: 65 }); }
    wash(rect(-1610, 1340, 4820, 160), '#8A9095', { seed: 66, edge: .08 });
    wash(rect(-1610, 1500, 4820, 1410), '#53585D', { line: false, seed: 67, edge: 0 });
    raw(); g.fillStyle = 'rgba(220,224,228,.12)'; for (let i = 0; i < 14; i++) { g.beginPath(); g.ellipse(-1400 + i * 340, 1700 + (i % 3) * 180, 120, 18, 0, 0, 7); g.fill(); }
    wash(rect(-300, 300, 26, 1040), '#2E3134', { seed: 68 }); wash(spline([[-340, 300], [-287, 230], [-234, 300]], true, 3), '#2E3134', { seed: 69 }); wash(ell(-287, 310, 34, 22), '#DDE0E3', { seed: 70, edge: 0 });
  });
  return bg;
}
