// chars.js — rubber-hose parts (pie eyes, brows, mouths, gloves, shoes, hose limbs) copied from the Lemo-Opuscar rubber-hose demo (MIT, see CREDITS),
// plus this film’s own cast: people (Wald, officers, crew, winners, losers) and the planes. Origin = the ground between the feet, y down.
// All coordinates are character-local: origin = the ground between the feet, y positive downwards (the mug is about 280 tall)
import * as T from './toon.js';
import { clamp, lerp, TAU, hash } from '/core/lib.js';
const { shape, stroke, ell, arc, spline, noodle, quad, push, pop, translate, rotate, scale, transform, dot, tx, S, rr, rect } = T;

// 6 grey levels + character white
export const P = { white: '#FBFCFD', paper: '#EDEFF1', pale: '#DDE0E3', light: '#C2C6CA', mid: '#949A9F', dmid: '#656A6F', dark: '#373B3F', ink: '#0B0C0D' };   // cool silver-nitrate greys
const D2R = Math.PI / 180;

// ———————————————————— Utilities ————————————————————
// Build a closed outline with width along a centre line (tapering ribbons: steam, fingers, towel edge)
export function ribbon(c, w0, w1 = w0, caps = true) {
  const n = c.length, L = [], R = [];
  for (let i = 0; i < n; i++) {
    const a = c[Math.max(0, i - 1)], b = c[Math.min(n - 1, i + 1)];
    let dx = b[0] - a[0], dy = b[1] - a[1]; const l = Math.hypot(dx, dy) || 1; dx /= l; dy /= l;
    const w = lerp(w0, w1, i / (n - 1)) / 2;
    L.push([c[i][0] - dy * w, c[i][1] + dx * w]); R.push([c[i][0] + dy * w, c[i][1] - dx * w]);
  }
  if (!caps) return [...L, ...R.reverse()];
  const e = c[n - 1], e2 = c[n - 2], s0 = c[0], s1 = c[1];
  const aE = Math.atan2(e[1] - e2[1], e[0] - e2[0]), aS = Math.atan2(s1[1] - s0[1], s1[0] - s0[0]);
  return [...L, ...arc(e[0], e[1], w1 / 2, w1 / 2, aE + Math.PI / 2, aE - Math.PI / 2, 6), ...R.reverse(), ...arc(s0[0], s0[1], w0 / 2, w0 / 2, aS - Math.PI / 2, aS - Math.PI * 1.5, 6)];
}
// "Union outline" of several shapes: stroke all of them thick first, then fill all of them → only the outer contour remains
export function union(list, fill, lw = S.lw) {
  const ps = list.map(pts => shape(pts, { stroke: false }));
  ps.forEach(p => T.outline(p, lw * 2));
  T.g.setTransform(1, 0, 0, 1, 0, 0); T.g.fillStyle = fill; ps.forEach(p => T.g.fill(p));
  return ps;
}
// Draw a local polygon inside a clip, in screen space
function fillLocal(pts, col) { const s = pts.map(p => tx(p[0], p[1])); const g = T.g; g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = col; g.beginPath(); g.moveTo(s[0][0], s[0][1]); for (const q of s) g.lineTo(q[0], q[1]); g.closePath(); g.fill(); }
// Rounded polygon (convex)
function roundPoly(pts, r) {
  const n = pts.length, out = [];
  for (let i = 0; i < n; i++) {
    const a = pts[(i - 1 + n) % n], b = pts[i], c = pts[(i + 1) % n];
    const la = Math.hypot(a[0] - b[0], a[1] - b[1]), lc = Math.hypot(c[0] - b[0], c[1] - b[1]);
    const ra = Math.min(r, la * .45), rc = Math.min(r, lc * .45);
    const p0 = [b[0] + (a[0] - b[0]) / la * ra, b[1] + (a[1] - b[1]) / la * ra], p1 = [b[0] + (c[0] - b[0]) / lc * rc, b[1] + (c[1] - b[1]) / lc * rc];
    out.push(...quad(p0, b, p1, 5));
  }
  return out;
}
function hull(ps) {
  const p = ps.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo = [], up = [];
  for (const q of p) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop(); lo.push(q); }
  for (const q of p.slice().reverse()) { while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], q) <= 0) up.pop(); up.push(q); }
  return lo.slice(0, -1).concat(up.slice(0, -1));
}

// ———————————————————— Parts ————————————————————
// Pie-cut eye: white eye socket + big black pupil (a triangular "pie" slice cut out as the highlight)
// o = { lx, ly gaze -1..1, lid 0..1 upper eyelid, lidCol, type: open|wide|happy|squeeze|shut|sad, side: ±1 squint direction }
export function pieEye(cx, cy, rx, ry, o = {}) {
  const type = o.type || 'open', lw = S.lw * (o.lwk ?? .85);
  if (type === 'happy') { stroke(arc(cx, cy + ry * .35, rx * .95, ry * .55, Math.PI * 1.08, Math.PI * 1.92, 14), lw * 1.25); return; }
  if (type === 'shut') { stroke(arc(cx, cy - ry * .15, rx * .95, ry * .4, Math.PI * .1, Math.PI * .9, 12), lw * 1.2); return; }
  if (type === 'squeeze') { const s = o.side ?? 1; stroke([[cx - rx * s, cy - ry * .6], [cx + rx * .8 * s, cy], [cx - rx * s, cy + ry * .6]], lw * 1.35); return; }
  const big = type === 'wide' ? 1.18 : 1;
  const eR = rx * big, eY = ry * big;
  const lx = clamp(o.lx ?? 0, -1, 1), ly = clamp(o.ly ?? 0, -1, 1);
  const pr = type === 'wide' ? .42 : .64, pry = type === 'wide' ? .48 : .74;
  const pcx = cx + lx * eR * (1 - pr) * .95, pcy = cy + ly * eY * (1 - pry) * .9 + eY * .05;
  shape(ell(cx, cy, eR, eY), {
    fill: P.white, lw, shade: () => {
      // pupil: pie shape (a triangle missing towards the upper right)
      const w0 = -100 * D2R, w1 = -40 * D2R, prx = eR * pr, pry2 = eY * pry, pts = [];
      const apx = pcx + Math.cos((w0 + w1) / 2) * prx * .16, apy = pcy + Math.sin((w0 + w1) / 2) * pry2 * .16;
      for (let i = 0; i <= 28; i++) { const a = w1 + i / 28 * (TAU - (w1 - w0)); pts.push([pcx + Math.cos(a) * prx, pcy + Math.sin(a) * pry2]); }
      pts.push([apx, apy]);
      fillLocal(pts, P.ink);
      if (o.lid) { const yl = cy - eY + o.lid * 2 * eY; fillLocal([[cx - eR * 1.2, cy - eY * 1.3], [cx + eR * 1.2, cy - eY * 1.3], [cx + eR * 1.2, yl + (o.lidTilt || 0) * eR], [cx - eR * 1.2, yl - (o.lidTilt || 0) * eR]], o.lidCol || P.white); }
    }
  });
  if (o.lid) { const yl = cy - eY + o.lid * 2 * eY, hw = Math.sqrt(Math.max(0, 1 - Math.pow((yl - cy) / eY, 2))) * eR; if (hw > 2) stroke([[cx - hw, yl - (o.lidTilt || 0) * hw], [cx + hw, yl + (o.lidTilt || 0) * hw]], lw * 1.05); }
}
// Eyebrows: short thick arcs, type: up (surprised) sad (slanting down at the outer ends) angry determined
export function brow(cx, cy, w, type, side = 1) {
  // side = -1 left eye / +1 right eye; inner = the end near the bridge of the nose
  const s = side, lw = S.lw * 1.15, ix = cx - s * w * .5, ox = cx + s * w * .5;
  if (type === 'up') stroke(arc(cx, cy + w * .5, w * .55, w * .4, Math.PI * 1.15, Math.PI * 1.85, 10), lw);
  else if (type === 'sad') stroke(quad([ix, cy - w * .36], [cx, cy - w * .14], [ox, cy + w * .06]), lw);
  else if (type === 'angry') stroke(quad([ix, cy + w * .14], [cx, cy - w * .06], [ox, cy - w * .3]), lw);
  else if (type === 'flat') stroke([[cx - w * .45, cy], [cx + w * .45, cy]], lw);
}
// Mouth: smile / grin / open / o / frown / wavy / pucker / beam / yawn / flat
export function mouth(cx, cy, w, type = 'smile', o = {}) {
  const lw = S.lw * .95, h = w * (o.open ?? .6);
  const tongue = (pts) => () => { fillLocal(pts, P.dmid); };
  if (type === 'smile') { stroke(quad([cx - w / 2, cy - w * .08], [cx, cy + w * .32], [cx + w / 2, cy - w * .08]), lw * 1.1); stroke(arc(cx - w / 2 - 2, cy - w * .08, w * .09, w * .09, Math.PI * .6, Math.PI * 1.4, 6), lw * .8); stroke(arc(cx + w / 2 + 2, cy - w * .08, w * .09, w * .09, -Math.PI * .4, Math.PI * .4, 6), lw * .8); return; }
  if (type === 'frown') { stroke(quad([cx - w / 2, cy + w * .12], [cx, cy - w * .22], [cx + w / 2, cy + w * .12]), lw * 1.1); return; }
  if (type === 'flat') { stroke([[cx - w * .4, cy], [cx + w * .4, cy + 2]], lw * 1.1); return; }
  if (type === 'pucker') { // bitter: a small mouth scrunched up + two wrinkles
    stroke(spline([[cx - w * .28, cy], [cx - w * .14, cy - w * .1], [cx, cy + w * .06], [cx + w * .14, cy - w * .1], [cx + w * .28, cy]], false, 6), lw * 1.1);
    stroke(arc(cx - w * .42, cy - w * .02, w * .1, w * .16, Math.PI * .55, Math.PI * 1.45, 6), lw * .7); stroke(arc(cx + w * .42, cy - w * .02, w * .1, w * .16, -Math.PI * .45, Math.PI * .45, 6), lw * .7); return;
  }
  if (type === 'wavy') { // scared: wavy open mouth
    const top = [], bot = []; for (let i = 0; i <= 12; i++) { const u = i / 12, x = cx - w / 2 + u * w; top.push([x, cy - h * .25 + Math.sin(u * TAU * 2) * w * .05]); bot.push([x, cy + h * .35 + Math.sin(u * TAU * 2 + 1) * w * .05]); }
    shape([...top, ...bot.reverse()], { fill: P.ink, lw }); return;
  }
  if (type === 'o') { const r = w * .22; shape(ell(cx, cy + r * .2, r, r * 1.25 * (o.open ?? 1)), { fill: P.ink, lw, shade: tongue(ell(cx, cy + r * 1.25, r * .75, r * .55)) }); return; }
  if (type === 'bleh') { // blech: open mouth + tongue hanging out
    mouth(cx, cy, w, 'open', { open: .45 });
    shape(spline([[cx - w * .16, cy + w * .14], [cx - w * .2, cy + w * .42], [cx, cy + w * .58], [cx + w * .2, cy + w * .42], [cx + w * .16, cy + w * .14]], true, 6), { fill: P.dmid, lw: lw * .9 });
    stroke([[cx, cy + w * .2], [cx, cy + w * .42]], lw * .6); return;
  }
  if (type === 'yawn') { const r = w * .3; shape(ell(cx, cy + r * .5, r, r * 1.5), { fill: P.ink, lw, shade: tongue(ell(cx, cy + r * 1.6, r * .8, r * .6)) }); return; }
  // grin / open / beam: slightly curved top edge, big U bottom edge
  const up = type === 'beam' ? .1 : (type === 'grin' ? .04 : -.02);
  const pts = [...quad([cx - w / 2, cy - w * up], [cx, cy + w * (up * .6)], [cx + w / 2, cy - w * up], 10), ...quad([cx + w / 2, cy - w * up], [cx, cy + h * 1.55], [cx - w / 2, cy - w * up], 14).slice(1)];
  shape(pts, {
    fill: P.ink, lw, shade: () => {
      fillLocal(ell(cx, cy + h * .95, w * .26, h * .42), P.dmid);
      if (type === 'grin' || type === 'beam') fillLocal([[cx - w / 2, cy - w * up - 20], [cx + w / 2, cy - w * up - 20], [cx + w / 2, cy + h * .18], [cx - w / 2, cy + h * .18]], P.white);
    }
  });
  if (type === 'grin' || type === 'beam') { stroke(arc(cx - w / 2 - 3, cy - w * up, w * .08, w * .1, Math.PI * .5, Math.PI * 1.5, 6), lw * .8); stroke(arc(cx + w / 2 + 3, cy - w * up, w * .08, w * .1, -Math.PI * .5, Math.PI * .5, 6), lw * .8); }
}

// White glove: in local coordinates the wrist is at the origin, fingers point +x; type: open fist point grab wave thumb
export function glove(x, y, ang, type = 'open', k = 1, o = {}) {
  push(); translate(x, y); rotate(ang); scale(k, k * (o.flip ? -1 : 1));
  const fw = 13.5, parts = [];
  const finger = (a, len, w = fw, curl = 0) => { const b = [22 + Math.cos(a * D2R) * len, Math.sin(a * D2R) * len]; const c = [22 + Math.cos(a * D2R) * len * .55 + Math.cos((a + 90) * D2R) * curl, Math.sin(a * D2R) * len * .55 + Math.sin((a + 90) * D2R) * curl]; parts.push(ribbon(quad([22, 0], c, b, 8), w, w * .96)); };
  if (type === 'open' || type === 'wave') { finger(-34, 30); finger(-4, 33); finger(27, 29); finger(-88, 22, fw * 1.05); }
  else if (type === 'point') { finger(-6, 44, fw * .95); finger(-95, 18, fw * 1.05); }
  else if (type === 'grab') { finger(-26, 24, fw, 9); finger(2, 26, fw, 9); finger(28, 22, fw, 9); finger(-88, 19, fw * 1.05); }
  else if (type === 'thumb') { finger(-90, 26, fw * 1.1); }
  else if (type === 'fist') { finger(-90, 14, fw * 1.1); }
  const palmR = type === 'fist' || type === 'point' || type === 'thumb' ? 19 : 17;
  parts.push(ell(22, 0, palmR, palmR * .95, 26));
  const cuff = spline([[-6, -12], [4, -20], [11, -15], [11, 15], [4, 20], [-6, 12], [-8, 0]], true, 5);
  union([...parts, cuff], P.white);
  // stitching on the back of the hand + cuff fold
  const lw = S.lw * .6;
  if (type !== 'fist' && type !== 'point' && type !== 'thumb') { for (const dy of [-6, 0, 6]) stroke([[14, dy * 1.1], [25, dy * 1.4]], lw, { boil: .5 }); }
  else { stroke(arc(30, 0, 9, 13, -1.2, 1.2, 8), lw); stroke([[31, -6], [38, -7]], lw); stroke([[31, 6], [38, 7]], lw); }
  stroke(quad([2, -16], [6, 0], [2, 16]), lw);
  pop();
}
// Big round-toed shoe (black): in local coordinates the heel is at the origin, toe points +x (dir = ±1)
export function shoe(x, y, dir = 1, k = 1, ang = 0) {
  push(); translate(x, y); rotate(ang); scale(dir * k, k);
  shape(spline([[-15, 0], [-17, -12], [-6, -19], [10, -21], [27, -18], [37, -8], [34, 3], [12, 5], [-8, 4]], true, 6), { fill: P.ink, lw: S.lw * .9 });
  shape(ell(22, -12, 7, 3.6, 12, 0), { fill: P.white, stroke: false, boil: .3 });
  pop();
}
// Rubber-hose limbs: constant-width hose (a→b, bend = amount of bend)
export const hose = (a, b, bend, w, col = P.ink) => shape(noodle(a, b, bend, w, w), { fill: col, lw: S.lw * .8 });

// Steam: a few wisps rising from (x,y); type: lazy bitter up heart sad none; t drives the drift
export function steam(x, y, type = 'lazy', t = 0, k = 1) {
  if (type === 'none') return;
  const lw = S.lw * .8, col = type === 'bitter' ? P.mid : P.white;
  if (type === 'sad') { // one wisp of steam droops like a wilted flower
    const c = spline([[x - 8 * k, y], [x - 14 * k, y - 42 * k], [x + 4 * k, y - 76 * k], [x + 36 * k, y - 70 * k], [x + 46 * k, y - 44 * k + Math.sin(t * 4) * 3 * k]], false, 6);
    shape(ribbon(c, 14 * k, 4 * k), { fill: col, lw }); return;
  }
  const wisps = type === 'heart' ? [] : [[-26, 0, .9], [2, .4, 1.1], [28, .8, .85]];
  for (const [dx, ph, sc] of wisps) {
    const c = [];
    for (let i = 0; i <= 16; i++) {
      const u = i / 16, hgt = 110 * sc * k;
      let px = x + dx * k, py = y - u * hgt;
      if (type === 'lazy') { px += Math.sin(u * 5 + t * 5 + ph * 7) * 10 * u * k; py += u * u * 30 * k; px += u * u * 22 * k * Math.sign(dx || 1); }
      if (type === 'bitter') { px += ((i % 4 < 2) ? 1 : -1) * 13 * k * (.5 + u); }
      if (type === 'blown') { px = x + dx * .4 * k - u * hgt * 1.1; py = y - u * 36 * k + Math.sin(u * 7 + t * 16 + ph * 5) * 7 * k * u + dx * .3 * k; }
      if (type === 'up') { px += Math.sin(i * 2.7 + t * 30) * 2 * k; py -= u * 20 * k; }
      if (type === 'sad') { const sd = dx > 5 ? 1 : dx < -5 ? -1 : 0; px = x + dx * .6 * k + sd * Math.sin(u * 2.2) * 46 * k * sc + (sd ? 0 : Math.sin(u * 4) * 6 * k); py = y - (sd ? Math.sin(u * 2.6) * 44 : u * 50) * k * sc; }
      c.push([px, py]);
    }
    const pts = type === 'bitter' ? c.filter((_, i) => i % 2 === 0) : spline(c.filter((_, i) => i % 2 === 0), false, 5);
    shape(ribbon(pts, (type === 'bitter' ? 16 : 13) * k, (type === 'bitter' ? 5 : 3) * k), { fill: col, lw });
  }
  if (type === 'heart') {
    // two wisps rise from the rim and curl into a heart at the top
    const hy = y - 95 * k, r = 26 * k;
    const L = [[x, y - 4 * k], [x - 8 * k, y - 30 * k], [x - 34 * k, hy + 34 * k], [x - 2 * r, hy], [x - r * 1.4, hy - r * 1.05], [x - r * .4, hy - r * .95], [x, hy - r * .35]];
    const R = L.map(p => [2 * x - p[0], p[1]]);
    shape(ribbon(spline(L, false, 6), 12 * k, 8 * k), { fill: P.white, lw });
    shape(ribbon(spline(R, false, 6), 12 * k, 8 * k), { fill: P.white, lw });
  }
}


// ———————————————————— People ————————————————————
// Proportions per kind: leg length, hip half-width, torso w×h, head radius, jacket colour, hat
export const KIND = {
  wald:    { leg: 66,  hip: 17, tw: 96,  th: 116, R: 70, jacket: P.mid,   hat: null,   nose: .17, ear: 1 },
  general: { leg: 70,  hip: 26, tw: 176, th: 150, R: 74, jacket: P.dark,  hat: 'peak', nose: .27, ear: 1 },
  major:   { leg: 112, hip: 17, tw: 98,  th: 176, R: 62, jacket: P.dmid,  hat: 'peak', nose: .2,  ear: 1, long: 1.22 },
  crew:    { leg: 80,  hip: 20, tw: 116, th: 128, R: 64, jacket: P.light, hat: 'crew', nose: .2,  ear: 1 },
  tux:     { leg: 78,  hip: 19, tw: 112, th: 130, R: 64, jacket: P.ink,   hat: 'top',  nose: .2,  ear: 1 },
  lady:    { leg: 74,  hip: 16, tw: 104, th: 136, R: 62, jacket: P.dark,  hat: 'feather', nose: .14, ear: 0 },
  coat:    { leg: 70,  hip: 19, tw: 112, th: 150, R: 60, jacket: P.mid,   hat: 'flat', nose: .2,  ear: 1 },
};
const torsoPts = (kind, w, h, y0) => {
  const top = y0 - h;
  if (kind === 'general') return spline([[-w * .34, top + 6], [w * .34, top + 6], [w * .52, top + h * .45], [w * .44, y0], [-w * .44, y0], [-w * .52, top + h * .45]], true, 8);
  if (kind === 'coat' || kind === 'lady') return spline([[-w * .3, top], [w * .3, top], [w * .44, top + h * .5], [w * .54, y0 + 4], [-w * .54, y0 + 4], [-w * .44, top + h * .5]], true, 8);
  return spline([[-w * .34, top], [w * .34, top], [w * .5, top + h * .55], [w * .45, y0], [-w * .45, y0], [-w * .5, top + h * .55]], true, 8);
};
function costume(kind, w, h, y0, dir) {
  const top = y0 - h, L = (pts, c) => fillLocal(pts, c);
  // one hard-edged form-shadow band, away from the upper-left light
  const shadeCol = kind === 'tux' ? '#000000' : kind === 'general' ? P.ink : kind === 'crew' ? P.mid : P.dark;
  if (kind === 'wald') {
    L([[-w * .16, top - 4], [w * .16, top - 4], [0, top + h * .58]], P.white);                        // shirt front
    L([[-6, top + 4], [-26, top - 6], [-26, top + 20]], P.ink); L([[6, top + 4], [26, top - 6], [26, top + 20]], P.ink);   // bow tie
    shape(ell(0, top + 7, 7, 7), { fill: P.ink, lw: S.lw * .5 });
    for (const yy of [.66, .84]) shape(ell(w * .1, top + h * yy, 5, 5), { fill: P.ink, lw: S.lw * .4, boil: .3 });
    stroke([[0, top + h * .58], [w * .06, y0]], S.lw * .6);
  } else if (kind === 'general' || kind === 'major') {
    L([[-w * .7, y0 - h * .3], [w * .7, y0 - h * .3], [w * .7, y0 - h * .19], [-w * .7, y0 - h * .19]], P.ink);   // belt
    shape(rr(-13, y0 - h * .315, 26, h * .14, 3), { fill: P.light, lw: S.lw * .5 });
    for (let i = 0; i < 4; i++) shape(ell(w * .02, top + h * (.14 + i * .16), 5, 5), { fill: P.light, lw: S.lw * .4, boil: .3 });
    const nM = kind === 'general' ? 4 : 2;                                                                   // medal ribbons
    for (let i = 0; i < nM; i++) { const mx = -w * .36 + (i % 2) * 22, my = top + h * .2 + Math.floor(i / 2) * 18; shape(rect(mx, my, 20, 12), { fill: i % 2 ? P.light : P.pale, lw: S.lw * .4, boil: .3 }); stroke([[mx + 10, my], [mx + 10, my + 12]], S.lw * .5); }
    if (kind === 'general') for (const s of [-1, 1]) shape(rr(s * w * .36 - 24, top + 2, 48, 14, 5), { fill: P.light, lw: S.lw * .5 });   // epaulettes
    L([[-w * .2, top - 4], [w * .2, top - 4], [0, top + 26]], P.white);                                      // collar
  } else if (kind === 'crew') {
    L([[-w * .3, top + h * .2], [w * .3, top + h * .2], [w * .34, y0 + 6], [-w * .34, y0 + 6]], P.mid);     // bib
    for (const s of [-1, 1]) L([[s * w * .3, top + h * .2], [s * w * .2, top - 2], [s * w * .32, top - 2], [s * w * .38, top + h * .2]], P.mid);
    shape(rr(-w * .14, top + h * .36, w * .28, h * .2, 4), { fill: P.light, lw: S.lw * .5 });
  } else if (kind === 'tux') {
    L([[-w * .2, top - 4], [w * .2, top - 4], [w * .06, y0], [-w * .06, y0]], P.white);
    L([[-5, top + 6], [-22, top - 2], [-22, top + 16]], P.ink); L([[5, top + 6], [22, top - 2], [22, top + 16]], P.ink);
    shape(ell(-w * .32, top + h * .26, 9, 9), { fill: P.white, lw: S.lw * .5 });                            // carnation
  } else if (kind === 'lady') {
    for (let i = 0; i < 7; i++) { const a = Math.PI * (.15 + i * .7 / 6); shape(ell(Math.cos(a) * w * .26, top + 4 + Math.sin(a) * 18, 5, 5), { fill: P.white, lw: S.lw * .35, boil: .3 }); }
  } else if (kind === 'coat') {
    L([[-w * .2, top - 4], [w * .2, top - 4], [0, top + 30]], P.light);
    for (let i = 0; i < 3; i++) shape(ell(w * .06, top + h * (.3 + i * .2), 5, 5), { fill: P.ink, lw: S.lw * .4, boil: .3 });
  }
  // the shadow band goes last so it darkens the costume details on the far side too
  T.g.save(); T.g.globalAlpha = .38; L([[w * .26 * (dir || 1), top - 20], [w * 1.2 * (dir || 1), top - 20], [w * 1.2 * (dir || 1), y0 + 20], [w * .2 * (dir || 1), y0 + 20]], shadeCol); T.g.restore();
}
function hat(kind, cx, cy, R, dir) {
  if (kind === 'peak') {
    shape(spline([[cx - R * .92, cy - R * .5], [cx - R * .7, cy - R * 1.05], [cx + R * .1 * dir, cy - R * 1.2], [cx + R * .95, cy - R * .95], [cx + R * .98, cy - R * .5]], true, 6), { fill: P.dark, shade: () => fillLocal([[cx - R, cy - R * .66], [cx + R, cy - R * .66], [cx + R, cy - R * .5], [cx - R, cy - R * .5]], P.ink) });
    shape(spline([[cx - R * .1 * dir, cy - R * .52], [cx + R * .8 * dir, cy - R * .56], [cx + R * 1.18 * dir, cy - R * .4], [cx + R * .6 * dir, cy - R * .36]], true, 5), { fill: P.ink });
    shape(ell(cx + R * .12 * dir, cy - R * .86, R * .14, R * .12), { fill: P.white, lw: S.lw * .5 });
  } else if (kind === 'crew') {
    shape(spline([[cx - R * .9, cy - R * .48], [cx - R * .5, cy - R * 1.02], [cx + R * .5, cy - R * 1.02], [cx + R * .9, cy - R * .48]], true, 6), { fill: P.mid });
    shape(spline([[cx, cy - R * .5], [cx + R * .9 * dir, cy - R * .52], [cx + R * 1.12 * dir, cy - R * .4], [cx + R * .4 * dir, cy - R * .38]], true, 5), { fill: P.dark });
  } else if (kind === 'top') {
    shape(rr(cx - R * .62, cy - R * 2.15, R * 1.24, R * 1.5, 6), { fill: P.ink, shade: () => fillLocal([[cx - R, cy - R * 1.0], [cx + R, cy - R * 1.0], [cx + R, cy - R * .82], [cx - R, cy - R * .82]], P.mid) });
    shape(ell(cx, cy - R * .7, R * 1.05, R * .2), { fill: P.ink });
  } else if (kind === 'flat') {
    shape(spline([[cx - R * .95, cy - R * .42], [cx - R * .6, cy - R * .92], [cx + R * .6, cy - R * .95], [cx + R * 1.0, cy - R * .5]], true, 6), { fill: P.dmid });
    shape(spline([[cx + R * .2 * dir, cy - R * .5], [cx + R * 1.2 * dir, cy - R * .48], [cx + R * .9 * dir, cy - R * .36]], true, 5), { fill: P.dark });
  } else if (kind === 'feather') {
    shape(ell(cx - R * .1, cy - R * .78, R * .95, R * .32), { fill: P.dark });
    shape(ribbon(spline([[cx - R * .3, cy - R * .9], [cx - R * .8, cy - R * 1.5], [cx - R * 1.3, cy - R * 1.7]], false, 6), R * .28, R * .06), { fill: P.white, lw: S.lw * .6 });
  }
}
// p = { x,y,k, kind, dir(±1 facing), sx,sy, lean, bob, legL/legR, armL/armR {x,y,hand,rot,bend,front,flip,hk,prop}, headTilt, jaw, eyes, brows, mouth, t, noHat }
export function person(p) {
  const K = KIND[p.kind] || KIND.crew, dir = p.dir || 1, R = K.R, hy0 = -K.leg + 8;
  push(); translate(p.x, p.y); scale((p.k || 1)); if (p.lean) rotate(p.lean); scale(p.sx || 1, p.sy || 1);
  translate(0, p.bob || 0);
  const shY = hy0 - K.th + 22, shX = K.tw * .4;
  const arm = (key, s) => {
    const A = p[key]; if (!A) return;
    const sh = [s * shX, shY], tgt = [A.x, A.y];
    hose(sh, tgt, A.bend ?? s * -12, 13);
    const ang = A.rot ?? Math.atan2(tgt[1] - sh[1], tgt[0] - sh[0]);
    if (A.prop && !A.propFront) A.prop(tgt, ang);
    glove(tgt[0], tgt[1], ang, A.hand || 'open', A.hk || 1, { flip: A.flip ?? s < 0 });
    if (A.prop && A.propFront) A.prop(tgt, ang);
  };
  for (const [key, s] of [['armL', -1], ['armR', 1]]) if (p[key] && !p[key].front) arm(key, s);
  // legs and shoes
  for (const [key, s] of [['legL', -1], ['legR', 1]]) { const L = p[key] || { x: s * (K.hip + 14), y: 0 }; hose([s * K.hip, hy0 - 6], [L.x, L.y - 8], L.bend ?? s * 4, 14); }
  for (const [key, s] of [['legL', -1], ['legR', 1]]) { const L = p[key] || { x: s * (K.hip + 14), y: 0 }; shoe(L.x - (L.dir ?? s) * 6, L.y, L.dir ?? s, 1, L.ang || 0); }
  // torso + costume
  const tp = torsoPts(p.kind, K.tw, K.th, hy0);
  shape(tp, { fill: K.jacket, shade: () => costume(p.kind, K.tw, K.th, hy0, dir) });
  // head
  const tilt = p.headTilt || 0, jaw = p.jaw || 0;
  const hcY = hy0 - K.th - R * .72, long = K.long || 1;
  push(); translate(0, hcY + R * .6); rotate(tilt); translate(0, -R * .6);
  const fx = R * .16 * dir, hsy = long * (1 + jaw * .55);
  if (K.ear) shape(ell(-dir * R * .93, R * .05, R * .2, R * .26), { fill: P.white, lw: S.lw * .8 });
  shape(ell(0, jaw * R * .3, R, R * hsy), { fill: P.pale, shade: () => fillLocal(ell(-R * .2, jaw * R * .3 - R * .14 * hsy, R * .97, R * hsy * .97), P.white) });   // a hard crescent of form shadow, lower right
  if (p.kind === 'wald') {   // side tufts on a bald crown
    for (const s of [-1, 1]) shape(spline([[s * R * .78, -R * .12], [s * R * 1.04, -R * .34], [s * R * 1.12, -R * .02], [s * R * 1.0, R * .22], [s * R * .84, R * .14]], true, 6), { fill: P.dmid, lw: S.lw * .8 });
    stroke(arc(-R * .1, -R * .62, R * .3, R * .12, Math.PI * 1.1, Math.PI * 1.7, 8), S.lw * .5, { line: P.light });
  }
  const E = p.eyes || {}, ex = R * .3, ey = -R * .14 * long, erx = R * .23, ery = R * .32;
  const eyeL = [fx - ex, ey], eyeR = [fx + ex, ey];
  pieEye(eyeL[0], eyeL[1], erx * (dir > 0 ? .92 : 1), ery, { ...E, lidCol: P.white, side: 1, lwk: .75 });
  pieEye(eyeR[0], eyeR[1], erx * (dir < 0 ? .92 : 1), ery, { ...E, lidCol: P.white, side: -1, lwk: .75 });
  if (p.kind === 'wald') {   // round glasses
    for (const c of [eyeL, eyeR]) stroke(ell(c[0], c[1], erx * 1.45, erx * 1.45, 28), S.lw * .75);
    stroke(arc(fx, ey - erx * .2, ex - erx * 1.45, erx * .5, Math.PI * 1.15, Math.PI * 1.85, 6), S.lw * .7);
    stroke([[eyeL[0] - erx * 1.45, ey], [-R * .9, ey + 4]], S.lw * .6); stroke([[eyeR[0] + erx * 1.45, ey], [R * .9, ey + 4]], S.lw * .6);
  }
  if (p.brows) { brow(eyeL[0], ey - ery - (p.kind === 'wald' ? 22 : 12), R * .36, p.brows, -1); brow(eyeR[0], ey - ery - (p.kind === 'wald' ? 22 : 12), R * .36, p.brows, 1); }
  else if (p.kind === 'general') { brow(eyeL[0], ey - ery - 10, R * .4, 'flat', -1); brow(eyeR[0], ey - ery - 10, R * .4, 'flat', 1); }
  // nose
  const nX = fx + R * .14 * dir, nY = R * .2 * long, nr = R * K.nose;
  const M = p.mouth || { type: 'smile' };
  mouth(fx + R * .06 * dir, R * .55 * long + jaw * R * .55, (M.w || R * .78), M.type, { ...M, open: (M.open ?? .6) + jaw * 1.6 });
  if (p.kind === 'general') {   // walrus moustache
    for (const s of [-1, 1]) shape(spline([[nX, nY + nr * .5], [nX + s * R * .36, nY + nr * .3], [nX + s * R * .62, nY + nr * 1.5], [nX + s * R * .42, nY + nr * 1.7], [nX + s * R * .2, nY + nr * 1.1]], true, 6), { fill: P.ink, lw: S.lw * .6 });
  } else if (p.kind === 'major') stroke([[nX - R * .3, nY + nr * 1.2], [nX + R * .3, nY + nr * 1.2]], S.lw * 1.3);
  shape(ell(nX, nY, nr, nr * .82), { fill: P.white, shade: () => fillLocal(ell(nX + nr * .35 * dir, nY + nr * .2, nr * .6, nr * .6), P.pale) });
  if (!p.noHat && K.hat) hat(K.hat, 0, 0, R, dir);
  pop();
  for (const [key, s] of [['armL', -1], ['armR', 1]]) if (p[key] && p[key].front) arm(key, s);
  pop();
}
export const headY = kind => { const K = KIND[kind]; return -K.leg + 8 - K.th - K.R * .72; };
export const shoulder = (kind, s) => { const K = KIND[kind]; return [s * K.tw * .4, -K.leg + 8 - K.th + 22]; };

// ———————————————————— The plane (side view, oblique from slightly above, nose to +x) ————————————————————
// Plane-local 3D: X along the body (+ = nose), Y up, Z toward the camera; origin = the ground under the main wheels.
export const pr = (X, Y, Z = 0) => [X + Z * .22, -Y + Z * .42];
const FUS = { cy: 200, x0: -560, x1: 330 };
export const ENG = pr(280, 160, 40);   // the clean spot on the engine: the chalk X, later the armour plate
export const fusR = X => { const u = clamp((X - FUS.x0) / (FUS.x1 - FUS.x0)); return 42 + 66 * Math.sin(Math.min(1, u * 1.25) * Math.PI / 2) ** 1.4; };
// holes in surface coordinates: body (X, Y on the near side), wing (X, Z on the top of the near wing), fin (X, Y), tailplane (X, Z)
export const HOLES = {
  body: [[-380, 205], [-300, 240], [-250, 170], [-170, 220], [-90, 250], [-40, 165], [60, 190], [120, 236], [-460, 222], [-210, 262], [10, 230], [180, 175]],
  wing: [[-60, 120], [40, 150], [120, 110], [-30, 260], [70, 300], [-10, 400], [60, 440], [20, 520], [110, 230], [-80, 340]],
  fin: [[-520, 300], [-470, 340], [-500, 250], [-445, 285]],
  tail: [[-540, 90], [-500, 170], [-560, 150]],
};
function holeAt(c, r, flat = 1) {
  shape(ell(c[0], c[1], r, r * flat, 14), { fill: P.ink, lw: S.lw * .35, boil: .4 });
  for (let i = 0; i < 5; i++) { const a = i / 5 * TAU + .4; const p0 = [c[0] + Math.cos(a) * r * 1.05, c[1] + Math.sin(a) * r * flat * 1.05]; fillLocal([[p0[0] + Math.cos(a + 1.4) * r * .3, p0[1] + Math.sin(a + 1.4) * r * .3 * flat], [c[0] + Math.cos(a) * r * 1.75, c[1] + Math.sin(a) * r * 1.75 * flat], [p0[0] + Math.cos(a - 1.4) * r * .3, p0[1] + Math.sin(a - 1.4) * r * .3 * flat]], P.white); }
}
export const holeScreen = (part, i) => {   // plane-local 2D position of a hole (for fingers, beams, chalk)
  const h = HOLES[part][i];
  if (part === 'body') return pr(h[0], h[1], fusR(h[0]) * .8);
  if (part === 'wing') return pr(h[0], 150, h[1]);
  if (part === 'fin') return pr(h[0], h[1], 0);
  return pr(h[0], 210, h[1]);
};
// p = { x,y,k, sx,sy, pitch, t, prop (0 still … 1 spinning), face {eyes, mouth, brows}, holes {body,wing,fin,tail: count shown}, armor 0..1, plate 0..1,
//       xMark [a,b] stroke progress, gear {squash, buckle}, smoke, beams, ghost }
export function plane(p) {
  push(); translate(p.x, p.y); scale(p.k || 1); if (p.pitch) rotate(p.pitch); scale(p.sx || 1, p.sy || 1);
  const t = p.t || 0, cy = FUS.cy, H = p.holes || {}, bodyCol = P.white, wingCol = P.pale;
  const buckle = p.gear?.buckle || 0, gsq = p.gear?.squash || 0;
  const lift = -buckle * 60;   // the body sinks when the wheels buckle
  translate(0, -lift);
  // far wing and far tailplane (behind the body)
  const wingPts = s => spline([pr(-130, 150, 50 * s), pr(170, 150, 50 * s), pr(110, 150, 470 * s), pr(70, 150, 560 * s), pr(-50, 150, 560 * s), pr(-90, 150, 470 * s)], true, 6);
  shape(wingPts(-1), { fill: P.light });
  shape(spline([pr(-590, 210, -20), pr(-470, 210, -20), pr(-520, 210, -220), pr(-580, 210, -220)], true, 5), { fill: P.light });
  // far gear
  const gearX = 40, wheelR = 46;
  const gear = (s) => {
    const top = pr(gearX, 140, 130 * s), wc = pr(gearX + 6, wheelR - gsq * 8, 150 * s);
    hose(top, [wc[0] + buckle * 50 * s, wc[1] - buckle * 30], -14 - buckle * 30, 14);
    shape(ell(wc[0] + buckle * 50 * s, wc[1] - buckle * 30, wheelR * (1 + gsq * .1), wheelR * (1 - gsq * .25), 26), { fill: P.ink, shade: () => fillLocal(ell(wc[0] + buckle * 50 * s - 6, wc[1] - buckle * 30 - 6, wheelR * .42, wheelR * .42), P.white) });
  };
  gear(-1);
  // body (side silhouette)
  const top = [], bot = [];
  for (let i = 0; i <= 22; i++) { const X = lerp(FUS.x0, FUS.x1 + 20, i / 22), r = fusR(X); top.push(pr(X, cy + r, r * .2)); bot.push(pr(X, cy - r * .95, r * .2)); }
  const tailTip = pr(FUS.x0 - 26, cy + 18, 4);
  const body = [...top, pr(FUS.x1 + 36, cy + 98, 30), pr(FUS.x1 + 36, cy - 96, 30), ...bot.reverse(), tailTip];
  // vertical fin (behind the body edge, in front of the far tailplane)
  shape(spline([pr(-430, cy + 30), pr(-470, cy + 190), pr(-540, cy + 215), pr(-585, cy + 170), pr(-575, cy + 20)], true, 6), { fill: bodyCol, shade: () => { if (p.ghost) return; fillLocal([pr(-480, cy + 30), pr(-500, cy + 230), pr(-600, cy + 230), pr(-600, cy + 20)], P.pale); } });
  for (let i = 0; i < (H.fin || 0); i++) holeAt(holeScreen('fin', i), 9);
  shape(body, {
    fill: bodyCol, shade: () => {
      // underside shadow band + a panel line
      fillLocal([...bot.map(q => [q[0], q[1] - 34]), pr(FUS.x1 + 40, cy - 40, 30), pr(FUS.x1 + 40, cy - 140, 30), pr(FUS.x0 - 40, cy - 140, 0)], P.pale);
      stroke([pr(-150, cy + 104, 20), pr(-150, cy - 98, 20)], S.lw * .45, { line: P.mid, boil: .4 });
      stroke([pr(-420, cy + 70, 10), pr(-420, cy - 64, 10)], S.lw * .45, { line: P.mid, boil: .4 });
    }
  });
  // canopy
  shape(spline([pr(10, cy + 96, 18), pr(60, cy + 150, 14), pr(160, cy + 150, 16), pr(220, cy + 100, 20)], true, 6), { fill: P.light, shade: () => { stroke([pr(110, cy + 150, 16), pr(110, cy + 96, 20)], S.lw * .6); fillLocal([pr(40, cy + 130, 16), pr(70, cy + 146, 16), pr(60, cy + 104, 18)], P.white); } });
  for (let i = 0; i < (H.body || 0); i++) holeAt(holeScreen('body', i), 9.5);
  // cowling (the engine): a darker ring at the nose, its face on it
  const cow = [pr(FUS.x1 - 70, cy + 104, 22), pr(FUS.x1 + 40, cy + 102, 28), pr(FUS.x1 + 52, cy - 98, 28), pr(FUS.x1 - 70, cy - 102, 22)];
  shape(spline(cow, true, 4), { fill: P.light, shade: () => {
    for (let i = 0; i < 4; i++) stroke([pr(FUS.x1 - 40 + i * 2, cy + 90 - i * 8, 26), pr(FUS.x1 - 40 + i * 2, cy - 80 + i * 6, 26)], S.lw * .4, { line: P.mid, boil: .3 });
    fillLocal([pr(FUS.x1 - 80, cy - 40, 22), pr(FUS.x1 + 60, cy - 40, 28), pr(FUS.x1 + 60, cy - 120, 28), pr(FUS.x1 - 80, cy - 120, 22)], P.mid);
  } });
  // engine plate (the ending): a riveted armour plate on the cowling
  if (p.plate) {
    const k = p.plate, pc = ENG, w = 100, h = 88;
    push(); translate(pc[0], pc[1] - (1 - k) * 260); rotate((1 - k) * -.4);
    shape(rr(-w / 2, -h / 2, w, h, 12), { fill: P.dmid, shade: () => fillLocal(rect(w * .12, -h, w, h * 2), P.dark) });
    for (const [rx, ry] of [[-.36, -.36], [.36, -.36], [-.36, .36], [.36, .36], [0, -.4], [0, .4]]) shape(ell(rx * w, ry * h, 6.5, 6.5), { fill: P.light, lw: S.lw * .45, boil: .3 });
    pop();
  }
  // the chalk X on the clean engine
  if (p.xMark) chalkX(ENG, 40, p.xMark[0], p.xMark[1], t);
  // face on the cowling side
  const F = p.face || {}, ec = pr(FUS.x1 - 28, cy + 52, 64);
  if (!p.ghost && !p.noFace) {
    pieEye(ec[0], ec[1] - (p.plate ? 6 : 0), 30, 42, { ...(F.eyes || {}), lidCol: P.light, side: -1, lwk: .8 });
    if (F.brows) brow(ec[0], ec[1] - 58, 38, F.brows, 1);
    const M = F.mouth || { type: 'smile' };
    mouth(...pr(FUS.x1 + 8, cy - 58, 64), M.w || 54, M.type, M);
  }
  // spinner + propeller
  const hub = pr(FUS.x1 + 58, cy, 30);
  const spin = p.prop || 0, ang = (p.propAng ?? t * (2 + spin * 40)) * TAU, L = 190;
  if (spin > .55) {
    const disc = []; for (let i = 0; i < 40; i++) { const a = i / 40 * TAU; disc.push(pr(FUS.x1 + 74, cy + Math.cos(a) * L, 30 + Math.sin(a) * L)); }
    shape(disc, { fill: P.pale, alpha: .42, lw: S.lw * .4, line: P.mid });
    for (let j = 0; j < 2; j++) { const a0 = ang + j * Math.PI; stroke([0, 1, 2, 3, 4, 5].map(i => { const a = a0 + i * .12; return pr(FUS.x1 + 74, cy + Math.cos(a) * L * .86, 30 + Math.sin(a) * L * .86); }), S.lw * .6, { line: P.mid }); }
  } else {
    for (let j = 0; j < 2; j++) { const a = ang + j * Math.PI, tip = pr(FUS.x1 + 74, cy + Math.cos(a) * L, 30 + Math.sin(a) * L), side = pr(FUS.x1 + 74, cy + Math.cos(a + .14) * L * .5, 30 + Math.sin(a + .14) * L * .5), side2 = pr(FUS.x1 + 74, cy + Math.cos(a - .1) * L * .5, 30 + Math.sin(a - .1) * L * .5);
      shape(spline([hub, side, tip, side2], true, 5), { fill: P.dark, lw: S.lw * .7 }); }
  }
  shape(spline([pr(FUS.x1 + 40, cy + 40, 30), pr(FUS.x1 + 92, cy + 12, 30), pr(FUS.x1 + 92, cy - 12, 30), pr(FUS.x1 + 40, cy - 40, 30)], true, 6), { fill: P.white, shade: () => fillLocal([pr(FUS.x1 + 40, cy - 6, 30), pr(FUS.x1 + 100, cy - 6, 30), pr(FUS.x1 + 100, cy - 50, 30), pr(FUS.x1 + 40, cy - 50, 30)], P.light) });
  // near tailplane
  shape(spline([pr(-600, 210, 10), pr(-460, 210, 10), pr(-500, 210, 230), pr(-580, 210, 230)], true, 5), { fill: wingCol });
  for (let i = 0; i < (H.tail || 0); i++) holeAt(holeScreen('tail', i), 8, .55);
  // near gear, near wing (in front of everything)
  gear(1);
  shape(wingPts(1), { fill: wingCol, shade: () => { if (p.ghost) return; stroke([pr(-100, 150, 300), pr(150, 150, 300)], S.lw * .4, { line: P.light, boil: .3 }); fillLocal([pr(-140, 150, 40), pr(-60, 150, 40), pr(-40, 150, 600), pr(-140, 150, 600)], P.light); } });
  for (let i = 0; i < (H.wing || 0); i++) holeAt(holeScreen('wing', i), 10, .6);
  // armour plates piled on (the overloaded plane)
  if (p.armor) {
    const spots = [[-400, 230, 1], [-260, 250, 1], [-120, 255, 1], [0, 250, 1], [-330, 160, 1], [-180, 170, 1], [-40, 175, 1], ['w', -40, 200], ['w', 60, 330], ['w', -20, 470], ['w', 90, 160], ['f', -500, 300]];
    const n = Math.floor(p.armor * spots.length + 1e-6);
    for (let i = 0; i < n; i++) {
      const s = spots[i]; let c, w = 96, h = 70, rot = (hash(i * 3.3) - .5) * .25;
      if (s[0] === 'w') c = pr(s[1], 152, s[2]); else if (s[0] === 'f') c = pr(s[1], s[2], 4); else c = pr(s[0], s[1], fusR(s[0]) * .8);
      push(); translate(c[0], c[1]); rotate(rot);
      shape(rr(-w / 2, -h / 2, w, h, 8), { fill: P.dmid, shade: () => fillLocal(rect(w * .15, -h, w, h * 2), P.dark) });
      for (const [rx, ry] of [[-.38, -.32], [.38, -.32], [-.38, .32], [.38, .32]]) shape(ell(rx * w, ry * h, 5, 5), { fill: P.light, lw: S.lw * .4, boil: .3 });
      pop();
    }
  }
  pop();
}
// ———————————————————— Chalk ————————————————————
// A chalk stroke: a few thin rough passes along a polyline, drawn up to progress u (0..1); world coordinates
export function chalk(pts, u = 1, w = 7, col = 'rgba(246,247,248,.92)', seed = 1) {
  if (u <= 0 || pts.length < 2) return;
  const lens = [0]; for (let i = 1; i < pts.length; i++) lens.push(lens[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const Lt = lens[lens.length - 1] * clamp(u), out = [pts[0]];
  for (let i = 1; i < pts.length; i++) { if (lens[i] <= Lt) out.push(pts[i]); else { const f = (Lt - lens[i - 1]) / (lens[i] - lens[i - 1]); out.push([lerp(pts[i - 1][0], pts[i][0], f), lerp(pts[i - 1][1], pts[i][1], f)]); break; } }
  const g = T.g, z = T.zoom(), s = out.map(q => tx(q[0], q[1]));
  g.setTransform(1, 0, 0, 1, 0, 0); g.lineCap = 'round'; g.lineJoin = 'round';
  for (let pass = 0; pass < 3; pass++) {
    g.strokeStyle = col; g.globalAlpha = pass === 0 ? .9 : .45; g.lineWidth = Math.max(1.2, w * z * (pass === 0 ? .8 : .45));
    g.beginPath();
    s.forEach((q, i) => { const j = (hash(seed * 7 + i * 3.1 + pass * 11) - .5) * w * z * .35; i ? g.lineTo(q[0] + j, q[1] - j) : g.moveTo(q[0] + j, q[1] + j); });
    g.stroke();
  }
  g.globalAlpha = 1;
}
export function chalkX(c, r, a, b, t) {
  chalk([[c[0] - r, c[1] - r], [c[0] + r, c[1] + r]], a, 13, 'rgba(250,251,252,.95)', 3);
  chalk([[c[0] + r, c[1] - r * 1.05], [c[0] - r * .95, c[1] + r]], b, 13, 'rgba(250,251,252,.95)', 5);
}
export function chalkCircle(c, rx, ry, u, seed = 2, w = 7) { const pts = []; for (let i = 0; i <= 40; i++) { const a = -Math.PI * .6 + i / 40 * TAU * 1.08; pts.push([c[0] + Math.cos(a) * rx * (1 + (hash(seed + i) - .5) * .06), c[1] + Math.sin(a) * ry]); } chalk(pts, u, w, undefined, seed); }
