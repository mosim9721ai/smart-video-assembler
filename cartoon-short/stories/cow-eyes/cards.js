// 2D drawables for "Eyes on Their Butts" (Okavango Delta): cows (side + rear), lions, impala,
// plus small story cards. Every animal is drawn in units where the ground is y = 0 and y is
// negative upward, facing right, so a card can mirror it with flip.
import * as THREE from 'three';
import { SpriteCard, INK, shadeColor, mixColor } from '../../src/chars.js';
export { emoteCard, sparkleCard } from '../rat-bounty/cards.js';

const clamp01 = x => Math.max(0, Math.min(1, x));
const sm = x => { x = clamp01(x); return x * x * (3 - 2 * x); };
const lerp = (a, b, t) => a + (b - a) * t;
function rng(seed) { let s = (seed * 9301 + 49297) % 233280 || 1; return () => { s = (s * 16807) % 2147483647; return s / 2147483647; }; }
function fillStroke(c, p, fill, lw = 0.05) { c.fillStyle = fill; c.fill(p); c.lineWidth = lw; c.strokeStyle = INK; c.stroke(p); }
// soft form shading: darker underside + light rim on top, clipped to a path
function shadeIn(c, p, bounds, k = 1) {
  const [x0, y0, x1, y1] = bounds;
  c.save(); c.clip(p);
  const g = c.createLinearGradient(0, y0, 0, y1);
  g.addColorStop(0, `rgba(255,248,225,${0.22 * k})`); g.addColorStop(0.35, 'rgba(255,255,255,0)');
  g.addColorStop(0.7, 'rgba(60,30,90,0)'); g.addColorStop(1, `rgba(60,30,90,${0.28 * k})`);
  c.fillStyle = g; c.fillRect(x0, y0, x1 - x0, y1 - y0);
  c.restore();
}
// two-bone IK in drawing units (y down on the canvas). bend +1: joint points back (-x), -1: forward
function ik2(hx, hy, fx, fy, l1, l2, bend) {
  let dx = fx - hx, dy = fy - hy, d = Math.hypot(dx, dy); const mx = (l1 + l2) * 0.999;
  if (d > mx) { fx = hx + dx * mx / d; fy = hy + dy * mx / d; d = mx; }
  d = Math.max(d, Math.abs(l1 - l2) + 1e-3);
  const a = Math.atan2(fy - hy, fx - hx), A = Math.acos(Math.max(-1, Math.min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))));
  return [hx + Math.cos(a + bend * A) * l1, hy + Math.sin(a + bend * A) * l1, fx, fy];
}
function limb(c, pts, col, w) {
  c.strokeStyle = INK; c.lineWidth = w + 0.07; c.beginPath(); c.moveTo(pts[0], pts[1]); for (let i = 2; i < pts.length; i += 2) c.lineTo(pts[i], pts[i + 1]); c.stroke();
  c.strokeStyle = col; c.lineWidth = w; c.stroke();
}
function blinkAt(t, seed) { const p = 3.3 + (seed % 5) * 0.41; return ((t + seed * 0.77) % p) < 0.11; }

// ------------------------------------------------------------------------------------
// Painted marks: a pair of cartoon eyes or a cross, as if brushed on in white and black.
// k: paint progress 0..1 (strokes appear in order). gaze: pupils' shift (-1..1).
export function drawPaintedEye(c, x, y, rx, ry, { k = 1, gaze = 0, gazeY = 0, ang = 0, seed = 1, lid = 0 } = {}) {
  if (k <= 0) return;
  const r = rng(seed);
  c.save(); c.translate(x, y); c.rotate(ang);
  const kw = clamp01(k / 0.55), kp = clamp01((k - 0.55) / 0.3), kh = clamp01((k - 0.85) / 0.15);
  // white: a rough brushed oval (wobbly edge), revealed as a sweep
  if (kw > 0) {
    c.save();
    c.beginPath(); c.moveTo(0, 0); c.arc(0, 0, Math.max(rx, ry) * 1.4, -Math.PI / 2, -Math.PI / 2 + kw * Math.PI * 2.02); c.closePath(); c.clip();
    c.beginPath();
    for (let i = 0; i <= 28; i++) { const a = i / 28 * Math.PI * 2, w = 1 + (r() - 0.5) * 0.08; c.lineTo(Math.cos(a) * rx * w, Math.sin(a) * ry * w); }
    c.closePath(); c.fillStyle = '#fbf8ef'; c.fill();
    c.lineWidth = Math.min(rx, ry) * 0.16; c.strokeStyle = '#1d1626'; c.stroke();
    c.restore();
  }
  // iris + pupil
  if (kp > 0) {
    const px = gaze * rx * 0.28, py = gazeY * ry * 0.22 + ry * 0.06;
    c.globalAlpha = kp;
    c.fillStyle = '#1d1626'; c.beginPath(); c.ellipse(px, py, rx * 0.5, ry * 0.56, 0, 0, 7); c.fill();
    c.globalAlpha = 1;
  }
  // highlight + lashes
  if (kh > 0) {
    c.globalAlpha = kh;
    c.fillStyle = '#ffffff'; c.beginPath(); c.ellipse(gaze * rx * 0.28 - rx * 0.16, -ry * 0.12, rx * 0.15, ry * 0.15, 0, 0, 7); c.fill();
    c.strokeStyle = '#1d1626'; c.lineWidth = Math.min(rx, ry) * 0.13; c.lineCap = 'round';
    for (let i = 0; i < 3; i++) { const a = -Math.PI / 2 + (i - 1) * 0.55; c.beginPath(); c.moveTo(Math.cos(a) * rx * 0.95, Math.sin(a) * ry * 0.95); c.lineTo(Math.cos(a) * rx * 1.32, Math.sin(a) * ry * 1.32); c.stroke(); }
    c.globalAlpha = 1;
  }
  if (lid > 0) { // painted eyes can't blink, but a stencil wipe can hide them (used for the plain cow)
    c.fillStyle = 'rgba(0,0,0,0)';
  }
  c.restore();
}
export function drawPaintedCross(c, x, y, s, { k = 1, ang = 0 } = {}) {
  if (k <= 0) return;
  c.save(); c.translate(x, y); c.rotate(ang); c.lineCap = 'round';
  for (let i = 0; i < 2; i++) {
    const kk = clamp01(k * 2 - i); if (kk <= 0) continue;
    const a = i ? [s, -s, -s, s] : [-s, -s, s, s];
    const ex = lerp(a[0], a[2], kk), ey = lerp(a[1], a[3], kk);
    c.strokeStyle = '#1d1626'; c.lineWidth = s * 0.62; c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(ex, ey); c.stroke();
    c.strokeStyle = '#fbf8ef'; c.lineWidth = s * 0.42; c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(ex, ey); c.stroke();
  }
  c.restore();
}

// ------------------------------------------------------------------------------------
// COW, side view facing right. Units: withers ~1.45 high, nose to tail ~2.9 long.
// st: { t, pose: stand|walk|graze|lie|scared, phase, face: neutral|chew|confused|happy|shock|smug|scared|sleep|wink|proud,
//       coat: red|black|tan|brindle|white, seed, marks: eyes|cross|null, markK, look (0..1 turn head back),
//       headDown (0..1), tail (swish amount), bell, horns (bool), squash }
export const COATS = {
  red: ['#b4532f', '#f3ead8'], black: ['#3b3036', '#f3ead8'], tan: ['#d8a25a', '#f7efdc'],
  brindle: ['#8b4a2c', '#5a2e1e'], white: ['#efe6d4', '#8a6248'], choc: ['#6b3d2a', '#f1e6d2'],
};
const MUZZLE = '#f0b8a6', HORN = '#f1e5c4', HOOF = '#3a2a2e';
export function drawCow(c, st) {
  const t = st.t || 0, pose = st.pose || 'stand', seed = st.seed || 1, face = st.face || 'chew';
  const [base, patch] = COATS[st.coat || 'red'];
  const moving = pose === 'walk' || pose === 'run';
  const ph = st.phase ?? t * (pose === 'run' ? 11 : 6.5);
  const lying = pose === 'lie';
  c.save(); c.lineJoin = 'round'; c.lineCap = 'round';
  const bob = moving ? -Math.abs(Math.sin(ph)) * 0.035 : Math.sin(t * 1.7 + seed) * 0.008 + (lying ? 0.55 : 0);
  const breathe = 1 + Math.sin(t * 2.2 + seed) * 0.012;
  c.translate(0, bob);
  if (st.squash) c.scale(1 + st.squash * 0.5, 1 - st.squash);
  const dark = shadeColor(base, -0.22);
  // legs: [hipX, phaseOffset, far?]
  const legs = [[-0.78, 0, true], [0.62, Math.PI, true], [-0.58, Math.PI, false], [0.82, 0, false]];
  const drawLeg = ([x, off, far]) => {
    if (lying) return;
    const sw = moving ? Math.sin(ph + off) * (pose === 'run' ? 0.42 : 0.26) : (pose === 'scared' ? (x > 0 ? 0.16 : -0.14) : 0);
    const lift = moving ? Math.max(0, Math.cos(ph + off)) * 0.13 : 0;
    const hy = -0.86, fx = x + sw, fy = -lift;
    const [kx, ky] = ik2(x, hy, fx, fy - 0.08, 0.42, 0.42, x < 0 ? 1 : -1);
    limb(c, [x, hy, kx, ky, fx, fy - 0.08], far ? dark : base, 0.24);
    c.fillStyle = HOOF; c.strokeStyle = INK; c.lineWidth = 0.04; c.beginPath(); c.roundRect(fx - 0.13, fy - 0.13, 0.26, 0.13, 0.05); c.fill(); c.stroke();
  };
  legs.filter(l => l[2]).forEach(drawLeg);
  // tail (behind the body)
  const sw = Math.sin(t * 2.6 + seed) * 0.12 * (st.tail ?? 1) + (moving ? Math.sin(ph) * 0.05 : 0);
  c.strokeStyle = INK; c.lineWidth = 0.09; c.beginPath(); c.moveTo(-1.0, -1.32); c.bezierCurveTo(-1.18, -1.2, -1.16 + sw * 0.5, -0.85, -1.12 + sw, -0.62); c.stroke();
  c.strokeStyle = base; c.lineWidth = 0.05; c.stroke();
  c.fillStyle = shadeColor(base, -0.45); c.strokeStyle = INK; c.lineWidth = 0.035;
  c.beginPath(); c.ellipse(-1.12 + sw, -0.55, 0.075, 0.13, sw * 0.6, 0, 7); c.fill(); c.stroke();
  // body barrel
  const body = new Path2D();
  body.moveTo(-1.02, -1.18);
  body.bezierCurveTo(-1.06, -1.42 * breathe, -0.7, -1.46, -0.3, -1.4);
  body.bezierCurveTo(0.1, -1.36, 0.45, -1.5, 0.72, -1.46);
  body.bezierCurveTo(1.0, -1.4, 1.02, -1.0, 0.96, -0.78);
  body.bezierCurveTo(0.9, -0.62, 0.6, -0.6, 0.3, -0.6);
  body.bezierCurveTo(-0.1, -0.56 - 0.03 * breathe, -0.6, -0.6, -0.86, -0.7);
  body.bezierCurveTo(-1.02, -0.78, -1.04, -0.98, -1.02, -1.18); body.closePath();
  c.fillStyle = base; c.fill(body);
  // patches (seeded blobs clipped to the body)
  c.save(); c.clip(body);
  const r = rng(seed * 7 + 3);
  if (st.coat === 'brindle') { c.strokeStyle = patch; c.lineWidth = 0.05; for (let i = 0; i < 12; i++) { const x = -1 + i * 0.18; c.beginPath(); c.moveTo(x, -1.5); c.bezierCurveTo(x + 0.1, -1.2, x - 0.08, -0.9, x + 0.05, -0.55); c.stroke(); } }
  else for (let i = 0; i < 4; i++) {
    const px = -0.8 + r() * 1.5, py = -1.3 + r() * 0.6, pr = 0.16 + r() * 0.2;
    c.fillStyle = patch; c.beginPath();
    for (let k = 0; k <= 10; k++) { const a = k / 10 * Math.PI * 2, w = pr * (0.75 + r() * 0.45); c.lineTo(px + Math.cos(a) * w * 1.3, py + Math.sin(a) * w); }
    c.closePath(); c.fill();
  }
  c.restore();
  shadeIn(c, body, [-1.1, -1.5, 1.05, -0.55]);
  c.lineWidth = 0.055; c.strokeStyle = INK; c.stroke(body);
  // hip bone + shoulder hints
  c.strokeStyle = 'rgba(58,35,66,0.45)'; c.lineWidth = 0.03;
  c.beginPath(); c.moveTo(-0.62, -1.38); c.quadraticCurveTo(-0.55, -1.2, -0.68, -1.04); c.stroke();
  c.beginPath(); c.moveTo(0.55, -1.36); c.quadraticCurveTo(0.66, -1.12, 0.58, -0.92); c.stroke();
  // painted marks on the haunch (side view shows one eye, the other wraps round the rump)
  if (st.marks === 'eyes') {
    drawPaintedEye(c, -0.74, -1.1, 0.15, 0.17, { k: st.markK ?? 1, seed: seed + 1, gaze: -0.4 });
    c.save(); c.beginPath(); c.rect(-1.2, -1.6, 0.2, 1.2); c.clip();
    drawPaintedEye(c, -1.0, -1.12, 0.06, 0.16, { k: st.markK ?? 1, seed: seed + 2, gaze: -0.6 });
    c.restore();
  } else if (st.marks === 'cross') drawPaintedCross(c, -0.74, -1.1, 0.13, { k: st.markK ?? 1 });
  legs.filter(l => !l[2]).forEach(drawLeg);
  if (lying) { // folded legs
    c.fillStyle = base; c.strokeStyle = INK; c.lineWidth = 0.045;
    for (const x of [-0.6, 0.55]) { c.beginPath(); c.ellipse(x, -0.58, 0.28, 0.1, 0, 0, 7); c.fill(); c.stroke(); }
  }
  // --- neck + head (turns back over the shoulder as look goes 0 → 1)
  const look = sm(st.look || 0), hd = sm(st.headDown || 0);
  const flipX = Math.cos(look * Math.PI);
  const hx = lerp(lerp(1.18, 1.25, hd), 0.7, look), hy = lerp(lerp(-1.5, -0.42, hd), -1.78, look);
  // neck
  c.fillStyle = base; c.strokeStyle = INK; c.lineWidth = 0.05;
  const neck = new Path2D(); neck.moveTo(0.45, -1.44); neck.quadraticCurveTo(lerp(0.85, 0.5, look), hy - 0.25, hx - 0.18, hy - 0.22); neck.lineTo(hx + 0.02, hy + 0.3); neck.quadraticCurveTo(lerp(1.0, 0.75, look), lerp(-0.95, -1.1, look), 0.92, -0.8); neck.closePath();
  c.fill(neck); c.stroke(neck);
  // dewlap
  c.beginPath(); c.moveTo(0.86, -0.82); c.quadraticCurveTo(lerp(1.05, 0.8, look), lerp(-0.7, -1.2, look), hx + 0.05, hy + 0.2); c.stroke();
  if (st.bell) { // collar + bell
    const bx = lerp(0.98, 0.78, look), by = lerp(-0.95, -1.25, look) + hd * 0.2;
    c.strokeStyle = INK; c.lineWidth = 0.07; c.beginPath(); c.moveTo(bx - 0.18, by - 0.25); c.quadraticCurveTo(bx, by - 0.05, bx + 0.14, by - 0.3); c.stroke();
    c.strokeStyle = '#7a3a2a'; c.lineWidth = 0.045; c.stroke();
    const swing = Math.sin(t * 3.1 + seed) * 0.15 + (moving ? Math.sin(ph * 2) * 0.3 : 0);
    c.save(); c.translate(bx, by - 0.1); c.rotate(swing);
    c.fillStyle = '#e0b445'; c.lineWidth = 0.03; c.beginPath(); c.moveTo(-0.07, 0); c.lineTo(0.07, 0); c.lineTo(0.1, 0.18); c.lineTo(-0.1, 0.18); c.closePath(); c.fill(); c.stroke();
    c.restore();
  }
  c.save(); c.translate(hx, hy); c.rotate(lerp(hd * 0.85, -0.25, look)); c.scale(1.3 * Math.sign(flipX || 1) * Math.max(0.12, Math.abs(flipX)), 1.3);
  drawCowHead(c, { t, face, base, patch, seed, horns: st.horns !== false, look: st.eyeLook ?? (look > 0.5 ? 0.6 : 0), chew: face === 'chew' || face === 'neutral' });
  c.restore();
  c.restore();
}
function drawCowHead(c, { t, face, base, patch, seed, horns, look = 0, chew }) {
  const dark = shadeColor(base, -0.2);
  // far ear
  c.fillStyle = dark; c.strokeStyle = INK; c.lineWidth = 0.04;
  c.beginPath(); c.ellipse(-0.3, -0.12, 0.2, 0.09, -0.45, 0, 7); c.fill(); c.stroke();
  if (horns) { // far horn
    c.strokeStyle = INK; c.lineWidth = 0.1; c.beginPath(); c.moveTo(-0.14, -0.26); c.quadraticCurveTo(-0.16, -0.5, 0.02, -0.6); c.stroke();
    c.strokeStyle = shadeColor(HORN, -0.15); c.lineWidth = 0.06; c.stroke();
  }
  const head = new Path2D();
  head.moveTo(-0.3, -0.18); head.bezierCurveTo(-0.24, -0.36, 0.08, -0.36, 0.2, -0.28);
  head.bezierCurveTo(0.34, -0.18, 0.46, -0.04, 0.54, 0.06);
  head.bezierCurveTo(0.6, 0.2, 0.52, 0.34, 0.34, 0.34);
  head.bezierCurveTo(0.14, 0.34, -0.06, 0.26, -0.2, 0.14);
  head.bezierCurveTo(-0.32, 0.04, -0.34, -0.06, -0.3, -0.18); head.closePath();
  c.fillStyle = base; c.fill(head);
  c.save(); c.clip(head);
  // blaze/patch on the face
  c.fillStyle = patch; c.beginPath(); c.ellipse(0.12, -0.2, 0.12, 0.09, 0.5, 0, 7); c.fill();
  // muzzle
  c.fillStyle = MUZZLE; c.beginPath(); c.ellipse(0.42, 0.18, 0.2, 0.18, 0.3, 0, 7); c.fill();
  c.restore();
  shadeIn(c, head, [-0.35, -0.4, 0.62, 0.36], 0.8);
  c.lineWidth = 0.05; c.strokeStyle = INK; c.stroke(head);
  // nostril + mouth (jaw chews)
  const ch = chew ? Math.sin(t * 7.5) * 0.5 + 0.5 : 0;
  c.fillStyle = '#5a2a3a'; c.beginPath(); c.ellipse(0.5, 0.1, 0.035, 0.05, 0.4, 0, 7); c.fill();
  c.strokeStyle = INK; c.lineWidth = 0.03;
  if (face === 'shock' || face === 'scared') { c.fillStyle = '#6b2a3a'; c.beginPath(); c.ellipse(0.36, 0.29, 0.06, face === 'shock' ? 0.07 : 0.035, 0, 0, 7); c.fill(); c.stroke(); }
  else if (face === 'happy' || face === 'proud' || face === 'smug' || face === 'wink') { c.beginPath(); c.moveTo(0.22, 0.26); c.quadraticCurveTo(0.34, 0.33 + (face === 'smug' ? -0.02 : 0.02), 0.46, 0.26); c.stroke(); }
  else { c.beginPath(); c.moveTo(0.24, 0.28 + ch * 0.02); c.quadraticCurveTo(0.34 + ch * 0.03, 0.31 + ch * 0.03, 0.44, 0.28); c.stroke(); }
  // eye
  const ex = 0.04, ey = -0.1, blink = blinkAt(t, seed);
  c.fillStyle = INK; c.strokeStyle = INK;
  if (face === 'sleep' || ((face === 'happy' || face === 'proud') && true)) { c.lineWidth = 0.035; c.beginPath(); c.arc(ex, ey + 0.01, 0.06, Math.PI * 1.1, Math.PI * 1.9); c.stroke(); }
  else if (face === 'wink') { c.lineWidth = 0.035; c.beginPath(); c.moveTo(ex - 0.06, ey); c.quadraticCurveTo(ex, ey - 0.05, ex + 0.06, ey); c.stroke(); }
  else if (blink && face !== 'shock' && face !== 'scared') { c.lineWidth = 0.035; c.beginPath(); c.moveTo(ex - 0.06, ey + 0.01); c.lineTo(ex + 0.06, ey + 0.01); c.stroke(); }
  else {
    const wide = face === 'shock' || face === 'scared' || face === 'confused';
    const rx = wide ? 0.085 : 0.07, ry = wide ? 0.1 : 0.08;
    c.fillStyle = '#fbf7ef'; c.lineWidth = 0.03; c.beginPath(); c.ellipse(ex, ey, rx, ry, 0, 0, 7); c.fill(); c.stroke();
    const pr = face === 'shock' ? 0.025 : face === 'scared' ? 0.022 : 0.045;
    c.fillStyle = '#241a2c'; c.beginPath(); c.arc(ex + 0.02 + look * 0.03, ey + 0.01, pr, 0, 7); c.fill();
    if (pr > 0.03) { c.fillStyle = '#fff'; c.beginPath(); c.arc(ex + 0.0, ey - 0.02, 0.014, 0, 7); c.fill(); }
    // heavy lid for the calm chewing look
    if (face === 'chew' || face === 'neutral' || face === 'smug') { c.fillStyle = base; c.beginPath(); c.ellipse(ex, ey - ry * 0.35, rx * 1.15, ry * 0.75, 0, Math.PI, 0); c.fill(); c.lineWidth = 0.03; c.strokeStyle = INK; c.beginPath(); c.moveTo(ex - rx, ey - ry * 0.3); c.lineTo(ex + rx, ey - ry * 0.3); c.stroke(); }
    // lashes
    c.lineWidth = 0.022; c.strokeStyle = INK; for (let i = 0; i < 2; i++) { c.beginPath(); c.moveTo(ex - 0.05 + i * 0.05, ey - ry * 0.85); c.lineTo(ex - 0.08 + i * 0.05, ey - ry * 1.25); c.stroke(); }
  }
  // brows for attitude
  c.lineWidth = 0.03; c.strokeStyle = INK;
  if (face === 'confused') { c.beginPath(); c.moveTo(ex - 0.07, ey - 0.16); c.quadraticCurveTo(ex, ey - 0.24, ex + 0.08, ey - 0.18); c.stroke(); }
  if (face === 'scared') { c.beginPath(); c.moveTo(ex - 0.07, ey - 0.14); c.lineTo(ex + 0.07, ey - 0.2); c.stroke(); }
  // near ear + horn
  c.fillStyle = base; c.strokeStyle = INK; c.lineWidth = 0.04;
  c.save(); c.translate(-0.2, -0.16); c.rotate(-0.25 + Math.sin(t * 1.3 + seed) * 0.08);
  c.beginPath(); c.ellipse(-0.14, 0, 0.21, 0.095, 0, 0, 7); c.fill(); c.stroke();
  c.fillStyle = MUZZLE; c.beginPath(); c.ellipse(-0.15, 0.01, 0.13, 0.045, 0, 0, 7); c.fill();
  c.restore();
  if (horns) {
    c.strokeStyle = INK; c.lineWidth = 0.12; c.beginPath(); c.moveTo(-0.05, -0.28); c.quadraticCurveTo(-0.02, -0.55, 0.2, -0.62); c.stroke();
    c.strokeStyle = HORN; c.lineWidth = 0.075; c.stroke();
    c.strokeStyle = '#5a4a3a'; c.lineWidth = 0.075; c.beginPath(); c.moveTo(0.12, -0.61); c.lineTo(0.2, -0.62); c.stroke();
  }
  // forehead curl
  c.strokeStyle = shadeColor(base, -0.35); c.lineWidth = 0.025; c.beginPath(); c.arc(0.02, -0.29, 0.05, 0.5, 3.6); c.stroke();
}

// ------------------------------------------------------------------------------------
// COW from behind: the hero view for the painted eyes. Origin between the hind hooves.
// st: { t, coat, seed, marks, markK, gaze, look (-1 left / +1 right: head peeks round), face, tail }
export function drawCowRear(c, st) {
  const t = st.t || 0, seed = st.seed || 1;
  const [base, patch] = COATS[st.coat || 'red'];
  const dark = shadeColor(base, -0.25);
  c.save(); c.lineJoin = 'round'; c.lineCap = 'round';
  c.translate(0, Math.sin(t * 1.7 + seed) * 0.008);
  if (st.squash) c.scale(1 + st.squash * 0.5, 1 - st.squash);
  // the body going away from us (back and belly, darker), front legs between the hind legs
  c.fillStyle = dark; c.strokeStyle = INK; c.lineWidth = 0.05;
  c.beginPath(); c.ellipse(0, -1.06, 0.66, 0.48, 0, 0, 7); c.fill(); c.stroke();
  for (const x of [-0.17, 0.17]) { // front legs, far away between the hind legs
    limb(c, [x, -0.8, x * 1.08, -0.1], shadeColor(base, -0.42), 0.15);
    c.fillStyle = HOOF; c.lineWidth = 0.035; c.strokeStyle = INK; c.beginPath(); c.roundRect(x * 1.08 - 0.08, -0.1, 0.16, 0.1, 0.03); c.fill(); c.stroke();
  }
  // head peeking over a shoulder
  const look = st.look || 0;
  if (Math.abs(look) > 0.01) {
    const sd = Math.sign(look), k = sm(Math.abs(look));
    c.save(); c.translate(sd * lerp(0.35, 0.74, k), lerp(-1.25, -1.72, k)); c.scale(sd * 0.95, 0.95); c.rotate(lerp(0.6, -0.15, k));
    drawCowHead(c, { t, face: st.face || 'confused', base, patch, seed, horns: st.horns !== false, look: 0.9, chew: st.face === 'chew' });
    c.restore();
  }
  // hind legs
  for (const sd of [-1, 1]) {
    const x0 = sd * 0.37;
    limb(c, [x0, -0.95, x0 + sd * 0.04, -0.5, x0 + sd * 0.01, -0.11], base, 0.27);
    c.fillStyle = HOOF; c.strokeStyle = INK; c.lineWidth = 0.035; c.beginPath(); c.roundRect(x0 + sd * 0.01 - 0.14, -0.13, 0.28, 0.13, 0.05); c.fill(); c.stroke();
  }
  // the rump: two rounded buttocks under a broad back, hip bones at the corners
  const rump = new Path2D();
  rump.moveTo(0, -1.62);
  rump.bezierCurveTo(0.3, -1.66, 0.58, -1.62, 0.64, -1.46);
  rump.bezierCurveTo(0.76, -1.24, 0.74, -0.92, 0.56, -0.8);
  rump.bezierCurveTo(0.38, -0.68, 0.12, -0.7, 0.03, -0.82);
  rump.quadraticCurveTo(0, -0.86, -0.03, -0.82);
  rump.bezierCurveTo(-0.12, -0.7, -0.38, -0.68, -0.56, -0.8);
  rump.bezierCurveTo(-0.74, -0.92, -0.76, -1.24, -0.64, -1.46);
  rump.bezierCurveTo(-0.58, -1.62, -0.3, -1.66, 0, -1.62); rump.closePath();
  c.fillStyle = base; c.fill(rump);
  c.save(); c.clip(rump);
  const r = rng(seed * 5 + 11);
  if (st.coat !== 'brindle') for (let i = 0; i < 2; i++) { const px = (r() - 0.5) * 1.0, py = -1.5 + r() * 0.2; c.fillStyle = patch; c.beginPath(); c.ellipse(px, py, 0.22 + r() * 0.1, 0.12, r(), 0, 7); c.fill(); }
  // roundness of each buttock
  for (const sd of [-1, 1]) { const g = c.createRadialGradient(sd * 0.3, -1.2, 0.05, sd * 0.32, -1.12, 0.48); g.addColorStop(0, 'rgba(255,245,225,0.18)'); g.addColorStop(1, 'rgba(60,30,90,0.22)'); c.fillStyle = g; c.beginPath(); c.ellipse(sd * 0.32, -1.12, 0.42, 0.42, 0, 0, 7); c.fill(); }
  c.restore();
  shadeIn(c, rump, [-0.78, -1.68, 0.78, -0.68], 0.8);
  c.lineWidth = 0.055; c.strokeStyle = INK; c.stroke(rump);
  // hip bones
  c.strokeStyle = 'rgba(58,35,66,0.5)'; c.lineWidth = 0.03;
  for (const sd of [-1, 1]) { c.beginPath(); c.moveTo(sd * 0.48, -1.58); c.quadraticCurveTo(sd * 0.6, -1.5, sd * 0.62, -1.38); c.stroke(); }
  // the crease between the buttocks
  c.strokeStyle = INK; c.lineWidth = 0.035; c.beginPath(); c.moveTo(0, -1.45); c.quadraticCurveTo(0.015, -1.1, 0, -0.85); c.stroke();
  // marks
  const mk = st.markK ?? 1;
  if (st.marks === 'eyes') {
    for (const sd of [-1, 1]) drawPaintedEye(c, sd * 0.33, -1.14, 0.2, 0.235, { k: clamp01(mk * 2 - (sd > 0 ? 1 : 0)), gaze: st.gaze ?? 0, gazeY: st.gazeY ?? 0, ang: sd * 0.12, seed: seed + sd });
  } else if (st.marks === 'cross') {
    for (const sd of [-1, 1]) drawPaintedCross(c, sd * 0.33, -1.14, 0.15, { k: clamp01(mk * 2 - (sd > 0 ? 1 : 0)), ang: sd * 0.1 });
  }
  // tail hanging down the middle
  const sw = Math.sin(t * 2.4 + seed) * 0.1 * (st.tail ?? 1);
  c.strokeStyle = INK; c.lineWidth = 0.08; c.beginPath(); c.moveTo(0, -1.58); c.bezierCurveTo(0.02, -1.3, sw, -0.9, sw * 1.4, -0.48); c.stroke();
  c.strokeStyle = base; c.lineWidth = 0.045; c.stroke();
  c.fillStyle = shadeColor(base, -0.45); c.lineWidth = 0.03; c.strokeStyle = INK; c.beginPath(); c.ellipse(sw * 1.4, -0.42, 0.06, 0.12, sw, 0, 7); c.fill(); c.stroke();
  c.restore();
}

// ------------------------------------------------------------------------------------
// LION, side view facing right. Units: shoulder ~1.0 high. Lioness by default.
// st: { t, pose: walk|stalk|freeze|sit|lie|run|leap|sneak|whistle|stand, phase, face: neutral|sly|busted|embarrassed|happy|sad|roar|hungry|sleep,
//       male, cub, seed, tail, crouch (override), pawLift, look (eye shift), blush }
const LION = '#d9a04c', LION_D = '#b97f34', LION_L = '#f4dcaa', MANE = '#8a4a22', MANE_L = '#b8662c';
export function drawLion(c, st) {
  const t = st.t || 0, pose = st.pose || 'stand', seed = st.seed || 2, face = st.face || 'neutral';
  const cub = !!st.cub, male = !!st.male && !cub;
  const moving = pose === 'walk' || pose === 'run' || pose === 'stalk' || pose === 'sneak';
  const sp = pose === 'run' ? 12 : pose === 'stalk' ? 3.2 : pose === 'sneak' ? 7 : 6.5;
  const ph = st.phase ?? t * sp;
  const crouch = st.crouch ?? (pose === 'stalk' || pose === 'freeze' ? 1 : pose === 'sneak' ? 0.5 : 0);
  const sit = pose === 'sit', lie = pose === 'lie' || pose === 'sleep';
  c.save(); c.lineJoin = 'round'; c.lineCap = 'round';
  if (st.squash) c.scale(1 + st.squash * 0.5, 1 - st.squash);
  const K = cub ? 0.62 : 1;                       // leg-length scale (cubs are stumpy)
  const bob = moving ? -Math.abs(Math.sin(ph)) * (pose === 'run' ? 0.07 : pose === 'stalk' ? 0.01 : 0.025) : Math.sin(t * 2.1 + seed) * 0.008;
  // back line height: standing ~ -0.98, crouched low, lying on the ground
  const backY = (lie ? -0.5 : -0.98 * (cub ? 0.72 : 1) + crouch * (cub ? 0.15 : 0.36)) + bob;
  const hipY = backY + 0.24, shY = backY + 0.22 - crouch * 0.05;
  const l1 = 0.43 * K, l2 = 0.43 * K, LW = cub ? 0.2 : 0.23;
  // tail
  const tw = Math.sin(t * (pose === 'stalk' || pose === 'freeze' ? 5.5 : 2) + seed) * 0.12;
  const tailDown = pose === 'sneak' || face === 'embarrassed' || face === 'sad';
  const t0 = sit ? [-0.42, -0.14] : [-0.84, backY + 0.12];
  let tip;
  c.strokeStyle = INK; c.lineWidth = 0.09; c.beginPath(); c.moveTo(...t0);
  if (sit) { tip = [0.25 + tw * 0.3, -0.05]; c.bezierCurveTo(-0.6, -0.02, -0.2, 0.02, tip[0], tip[1]); }
  else if (tailDown) { tip = [-1.02 + tw * 0.3, -0.12]; c.bezierCurveTo(-1.04, backY + 0.3, -1.06, -0.3, tip[0], tip[1]); }
  else if (lie) { tip = [-1.5 + tw, -0.08]; c.bezierCurveTo(-1.1, backY + 0.35, -1.3, -0.06, tip[0], tip[1]); }
  else { tip = [-1.55 + tw, backY + (pose === 'stalk' || pose === 'freeze' ? 0.42 : 0.24)]; c.bezierCurveTo(-1.18, backY + 0.22, -1.42, backY + 0.6, tip[0], tip[1]); }
  c.stroke(); c.strokeStyle = LION; c.lineWidth = 0.055; c.stroke();
  c.fillStyle = MANE; c.strokeStyle = INK; c.lineWidth = 0.03; c.beginPath(); c.ellipse(tip[0], tip[1], 0.075, 0.105, 0.5, 0, 7); c.fill(); c.stroke();
  // legs: hip/shoulder -> foot with IK; joints point back, and crouching pushes elbows up
  const leg = (hx, hy, off, far, front) => {
    if (lie) return;
    let stride = 0, lift = 0, pl = 0;
    if (moving) { stride = Math.sin(ph + off) * (pose === 'run' ? 0.5 : pose === 'stalk' ? 0.2 : 0.3); lift = Math.max(0, Math.cos(ph + off)) * (pose === 'stalk' ? 0.07 : pose === 'run' ? 0.2 : 0.12); }
    if (pose === 'freeze' && front && !far) pl = st.pawLift ?? 1;
    let fx = hx + stride + (front ? 0.04 : -0.04) + pl * 0.2, fy = -lift - pl * 0.3;
    if (pose === 'leap') { fx = hx + (front ? 0.55 : -0.6); fy = hy + 0.25; }
    if (sit && !front) return;
    const [kx, ky] = ik2(hx, hy, fx, fy - 0.05, l1, l2, front ? (crouch > 0.3 ? 1 : 0.6) : 1);
    limb(c, [hx, hy, kx, ky, fx, fy - 0.05], far ? LION_D : LION, LW);
    c.fillStyle = far ? LION_D : LION; c.strokeStyle = INK; c.lineWidth = 0.035; c.beginPath(); c.ellipse(fx + 0.06, fy - 0.05, 0.12, 0.07, 0, 0, 7); c.fill(); c.stroke();
    if (!far) { c.lineWidth = 0.018; for (let k = 0; k < 2; k++) { c.beginPath(); c.moveTo(fx + 0.08 + k * 0.05, fy - 0.1); c.lineTo(fx + 0.08 + k * 0.05, fy - 0.05); c.stroke(); } }
  };
  if (!sit) leg(-0.64, hipY, 0, true, false);
  leg(0.5, shY, Math.PI, true, true);
  // body (+ neck); sitting: a tilted torso over a big haunch
  const body = new Path2D();
  if (sit) {
    body.moveTo(0.72, -0.98); body.bezierCurveTo(0.45, -1.1, 0.0, -0.9, -0.38, -0.5);
    body.bezierCurveTo(-0.55, -0.25, -0.35, -0.02, 0.05, -0.04); body.bezierCurveTo(0.42, -0.06, 0.62, -0.5, 0.82, -0.78); body.bezierCurveTo(0.88, -0.88, 0.82, -0.96, 0.72, -0.98);
  } else {
    const su = crouch * 0.12;
    body.moveTo(0.86, backY - 0.02);
    body.bezierCurveTo(0.7, backY - 0.16 - su, 0.4, backY - 0.12 - su, 0.18, backY - 0.02);
    body.bezierCurveTo(-0.15, backY + 0.06, -0.62, backY - 0.06, -0.84, backY + 0.08);
    body.bezierCurveTo(-1.0, backY + 0.26, -0.94, backY + 0.5, -0.72, backY + 0.52);
    body.bezierCurveTo(-0.45, backY + 0.54, -0.2, backY + 0.38, 0.12, backY + 0.42);
    body.bezierCurveTo(0.5, backY + 0.5, 0.82, backY + 0.46, 0.92, backY + 0.28);
    body.bezierCurveTo(0.98, backY + 0.16, 0.96, backY + 0.04, 0.86, backY - 0.02);
  }
  body.closePath();
  c.fillStyle = LION; c.fill(body);
  c.save(); c.clip(body);
  c.fillStyle = LION_L; c.beginPath(); c.ellipse(sit ? 0.4 : 0.1, sit ? -0.45 : backY + 0.56, sit ? 0.3 : 0.9, sit ? 0.5 : 0.18, sit ? 0.6 : 0, 0, 7); c.fill();
  if (cub) { c.fillStyle = 'rgba(150,100,50,0.33)'; const r = rng(seed); for (let i = 0; i < 9; i++) { c.beginPath(); c.arc(-0.6 + r() * 1.3, backY + 0.12 + r() * 0.3, 0.035, 0, 7); c.fill(); } }
  c.restore();
  shadeIn(c, body, [-1, (sit ? -1.1 : backY - 0.3), 1, (sit ? 0 : backY + 0.6)], 0.9);
  c.lineWidth = 0.05; c.strokeStyle = INK; c.stroke(body);
  // shoulder blade bump when crouched
  if (crouch > 0.3 && !sit) { c.strokeStyle = 'rgba(58,35,66,0.55)'; c.lineWidth = 0.03; c.beginPath(); c.moveTo(0.36, backY - 0.06); c.quadraticCurveTo(0.5, backY + 0.14, 0.46, backY + 0.34); c.stroke(); }
  if (sit) { // haunch and folded hind foot
    c.fillStyle = LION; c.strokeStyle = INK; c.lineWidth = 0.05; c.beginPath(); c.ellipse(-0.24, -0.3, 0.36, 0.29, -0.3, 0, 7); c.fill(); c.stroke();
    c.beginPath(); c.ellipse(0.02, -0.06, 0.2, 0.07, 0, 0, 7); c.fill(); c.stroke();
  } else leg(-0.46, hipY, Math.PI, false, false);
  leg(0.7, shY, 0, false, true);
  if (lie) { // front paws stretched out on the ground + folded hind leg
    c.fillStyle = LION; c.strokeStyle = INK; c.lineWidth = 0.045;
    c.beginPath(); c.ellipse(-0.5, backY + 0.42, 0.3, 0.12, 0, 0, 7); c.fill(); c.stroke();
    for (const k of [0, 1]) { c.beginPath(); c.roundRect(0.6 + k * 0.08, -0.13 - k * 0.02, 0.48, 0.13, 0.06); c.fill(); c.stroke(); }
  }
  // neck + head
  let hx = 1.0, hy = backY - 0.18;
  if (pose === 'stalk' || pose === 'freeze') { hx = 1.08; hy = backY + 0.06; }
  if (pose === 'sneak') { hx = 1.04; hy = backY + 0.16; }
  if (sit) { hx = 0.88; hy = -1.18; }
  if (lie) { hx = 0.95; hy = backY - 0.2; }
  if (pose === 'whistle') hy -= 0.1;
  if (cub) { hx -= 0.06; hy -= 0.04; }
  c.fillStyle = LION; c.strokeStyle = INK; c.lineWidth = 0.05;
  const nk = new Path2D(); const nb = sit ? [0.6, -0.95] : [0.62, backY + 0.02];
  nk.moveTo(nb[0] - 0.1, nb[1] - 0.04); nk.quadraticCurveTo(hx - 0.3, hy - 0.2, hx - 0.15, hy - 0.16); nk.lineTo(hx + 0.05, hy + 0.2); nk.quadraticCurveTo(nb[0] + 0.3, nb[1] + 0.35, nb[0] + 0.2, nb[1] + 0.42); nk.closePath();
  c.fill(nk); c.stroke(nk);
  c.save(); c.translate(hx, hy);
  let ha = st.headAng || 0;
  if (pose === 'whistle') ha -= 0.35; if (pose === 'sneak' || face === 'embarrassed') ha += 0.18;
  if (moving && pose !== 'stalk') ha += Math.sin(ph * 2) * 0.04;
  c.rotate(ha); const hs = cub ? 1.45 : 1.12; c.scale(hs, hs);
  drawLionHead(c, { t, face, male, seed, look: st.look || 0, blush: st.blush || 0 });
  c.restore();
  c.restore();
}
function drawLionHead(c, { t, face, male, seed, look, blush }) {
  if (male) { // mane behind the head
    c.fillStyle = MANE; c.strokeStyle = INK; c.lineWidth = 0.045;
    const mn = new Path2D(); for (let i = 0; i <= 18; i++) { const a = i / 18 * Math.PI * 2, w = 0.5 + (i % 2) * 0.07 + Math.sin(t * 2 + i) * 0.005; mn.lineTo(-0.1 + Math.cos(a) * w * 1.05, 0.05 + Math.sin(a) * w); }
    mn.closePath(); c.fill(mn); c.stroke(mn);
    c.fillStyle = MANE_L; c.beginPath(); c.ellipse(-0.05, 0.02, 0.38, 0.38, 0, 0, 7); c.fill();
  }
  const earBack = face === 'embarrassed' || face === 'sad' || face === 'busted' ? 0.5 : 0;
  // ear (back)
  c.fillStyle = LION_D; c.strokeStyle = INK; c.lineWidth = 0.035;
  c.beginPath(); c.arc(-0.2 - earBack * 0.06, -0.26 + earBack * 0.06, 0.09, 0, 7); c.fill(); c.stroke();
  const head = new Path2D();
  head.moveTo(-0.3, -0.05); head.bezierCurveTo(-0.3, -0.28, -0.05, -0.34, 0.12, -0.26);
  head.bezierCurveTo(0.24, -0.2, 0.36, -0.1, 0.42, -0.02);
  head.bezierCurveTo(0.46, 0.06, 0.42, 0.16, 0.32, 0.2);
  head.bezierCurveTo(0.2, 0.26, 0.0, 0.26, -0.14, 0.2);
  head.bezierCurveTo(-0.28, 0.14, -0.31, 0.06, -0.3, -0.05); head.closePath();
  c.fillStyle = LION; c.fill(head);
  c.save(); c.clip(head); c.fillStyle = LION_L; c.beginPath(); c.ellipse(0.28, 0.13, 0.2, 0.12, 0.2, 0, 7); c.fill();
  c.beginPath(); c.ellipse(0.04, 0.2, 0.2, 0.08, 0, 0, 7); c.fill(); c.restore();
  shadeIn(c, head, [-0.32, -0.34, 0.46, 0.27], 0.7);
  c.lineWidth = 0.045; c.strokeStyle = INK; c.stroke(head);
  // nose
  c.fillStyle = '#8a4a4a'; c.lineWidth = 0.025; c.beginPath(); c.moveTo(0.36, -0.04); c.lineTo(0.45, -0.01); c.lineTo(0.42, 0.05); c.closePath(); c.fill(); c.stroke();
  // whisker dots
  c.fillStyle = 'rgba(58,35,66,0.6)'; for (let i = 0; i < 3; i++) { c.beginPath(); c.arc(0.26 + i * 0.04, 0.08 + (i % 2) * 0.03, 0.01, 0, 7); c.fill(); }
  // mouth
  c.strokeStyle = INK; c.lineWidth = 0.028;
  if (face === 'roar') { c.fillStyle = '#7a2a3a'; c.beginPath(); c.moveTo(0.38, 0.08); c.lineTo(0.06, 0.12); c.lineTo(0.3, 0.32); c.closePath(); c.fill(); c.stroke(); c.fillStyle = '#fff'; c.beginPath(); c.moveTo(0.3, 0.1); c.lineTo(0.32, 0.17); c.lineTo(0.34, 0.1); c.fill(); }
  else if (face === 'hungry') { c.beginPath(); c.moveTo(0.4, 0.1); c.quadraticCurveTo(0.24, 0.2, 0.1, 0.14); c.stroke(); const lk = Math.sin(t * 5) * 0.5 + 0.5; c.fillStyle = '#e8788a'; c.beginPath(); c.ellipse(0.36 + lk * 0.04, 0.13 + lk * 0.02, 0.05, 0.03, 0.4, 0, 7); c.fill(); c.stroke(); }
  else if (face === 'busted' || face === 'embarrassed') { c.beginPath(); c.moveTo(0.4, 0.11); for (let i = 1; i <= 4; i++) c.lineTo(0.4 - i * 0.07, 0.11 + (i % 2 ? 0.025 : -0.005)); c.stroke(); }
  else if (face === 'sad') { c.beginPath(); c.moveTo(0.4, 0.13); c.quadraticCurveTo(0.26, 0.08, 0.14, 0.15); c.stroke(); }
  else if (face === 'whistle') { c.fillStyle = '#7a2a3a'; c.beginPath(); c.arc(0.42, 0.1, 0.03, 0, 7); c.fill(); c.stroke(); }
  else { c.beginPath(); c.moveTo(0.4, 0.1); c.quadraticCurveTo(0.27, 0.17 + (face === 'happy' || face === 'sly' ? 0.03 : 0), 0.12, 0.12); c.stroke(); }
  // eye: almond with dark liner
  const ex = 0.14, ey = -0.11, blink = blinkAt(t, seed);
  c.strokeStyle = INK;
  if (face === 'happy' || face === 'sleep' || face === 'whistle' || (blink && face !== 'busted')) { c.lineWidth = 0.03; c.beginPath(); c.arc(ex, ey + 0.015, 0.05, Math.PI * 1.15, Math.PI * 1.9); c.stroke(); }
  else {
    const wide = face === 'busted';
    const rx = wide ? 0.08 : 0.065, ry = wide ? 0.08 : face === 'sly' ? 0.03 : 0.045;
    c.fillStyle = '#fbf1d0'; c.lineWidth = 0.03; c.beginPath(); c.ellipse(ex, ey, rx, ry, -0.15, 0, 7); c.fill(); c.stroke();
    c.fillStyle = '#e0a030'; c.beginPath(); c.arc(ex + 0.015 + look * 0.03, ey, Math.min(ry * 0.9, 0.04), 0, 7); c.fill();
    c.fillStyle = '#241a2c'; c.beginPath(); c.arc(ex + 0.018 + look * 0.03, ey, wide ? 0.012 : 0.022, 0, 7); c.fill();
    if (face === 'sly') { c.lineWidth = 0.03; c.beginPath(); c.moveTo(ex - 0.08, ey - 0.03); c.lineTo(ex + 0.08, ey - 0.05); c.stroke(); }
    // dark liner tail towards the nose
    c.lineWidth = 0.025; c.beginPath(); c.moveTo(ex + rx, ey + 0.01); c.lineTo(ex + rx + 0.06, ey + 0.05); c.stroke();
  }
  if (face === 'embarrassed' || blush > 0) { c.fillStyle = `rgba(240,110,120,${0.45 * Math.max(blush, face === 'embarrassed' ? 1 : 0)})`; c.beginPath(); c.ellipse(0.12, 0.05, 0.09, 0.045, 0, 0, 7); c.fill(); }
  if (face === 'sad' || face === 'busted') { c.lineWidth = 0.025; c.beginPath(); c.moveTo(ex - 0.07, ey - 0.08); c.lineTo(ex + 0.06, ey - 0.13); c.stroke(); }
  // ear (front)
  c.fillStyle = LION; c.strokeStyle = INK; c.lineWidth = 0.035;
  c.save(); c.translate(-0.08, -0.28); c.rotate(-earBack * 0.8);
  c.beginPath(); c.arc(0, 0, 0.095, 0, 7); c.fill(); c.stroke();
  c.fillStyle = '#5a3a2a'; c.beginPath(); c.arc(0.0, 0.01, 0.05, 0, 7); c.fill();
  c.restore();
}
// Lion face, front view, for close-ups (the freeze reaction). Units: head ~1 wide.
export function drawLionFace(c, st) {
  const t = st.t || 0, face = st.face || 'neutral', male = !!st.male;
  c.save(); c.lineJoin = 'round'; c.lineCap = 'round';
  if (male) {
    c.fillStyle = MANE; c.strokeStyle = INK; c.lineWidth = 0.05;
    const mn = new Path2D(); for (let i = 0; i <= 24; i++) { const a = i / 24 * Math.PI * 2, w = 0.98 + (i % 2) * 0.12 + Math.sin(t * 2 + i) * 0.01; mn.lineTo(Math.cos(a) * w, -0.05 + Math.sin(a) * w * 1.02); }
    mn.closePath(); c.fill(mn); c.stroke(mn);
  }
  const eb = face === 'busted' || face === 'embarrassed' || face === 'sad' ? 1 : 0;
  // ears
  for (const sd of [-1, 1]) {
    c.save(); c.translate(sd * 0.48, -0.52 + eb * 0.1); c.rotate(sd * (0.3 + eb * 0.6));
    c.fillStyle = LION; c.strokeStyle = INK; c.lineWidth = 0.04; c.beginPath(); c.arc(0, 0, 0.17, 0, 7); c.fill(); c.stroke();
    c.fillStyle = '#5a3a2a'; c.beginPath(); c.arc(0, 0.02, 0.09, 0, 7); c.fill(); c.restore();
  }
  const head = new Path2D();
  head.moveTo(0, -0.66); head.bezierCurveTo(0.42, -0.66, 0.62, -0.36, 0.6, -0.02); head.bezierCurveTo(0.58, 0.34, 0.32, 0.6, 0, 0.62);
  head.bezierCurveTo(-0.32, 0.6, -0.58, 0.34, -0.6, -0.02); head.bezierCurveTo(-0.62, -0.36, -0.42, -0.66, 0, -0.66); head.closePath();
  c.fillStyle = LION; c.fill(head);
  c.save(); c.clip(head);
  c.fillStyle = LION_L; for (const sd of [-1, 1]) { c.beginPath(); c.ellipse(sd * 0.17, 0.28, 0.22, 0.18, 0, 0, 7); c.fill(); }
  c.beginPath(); c.ellipse(0, 0.48, 0.2, 0.12, 0, 0, 7); c.fill();
  c.restore();
  shadeIn(c, head, [-0.62, -0.68, 0.62, 0.64], 0.7);
  c.lineWidth = 0.05; c.strokeStyle = INK; c.stroke(head);
  // nose bridge + nose
  c.fillStyle = 'rgba(160,100,40,0.35)'; c.beginPath(); c.moveTo(-0.1, -0.3); c.lineTo(0.1, -0.3); c.lineTo(0.12, 0.1); c.lineTo(-0.12, 0.1); c.closePath(); c.fill();
  c.fillStyle = '#8a4a4a'; c.strokeStyle = INK; c.lineWidth = 0.03; c.beginPath(); c.moveTo(-0.13, 0.1); c.lineTo(0.13, 0.1); c.lineTo(0, 0.22); c.closePath(); c.fill(); c.stroke();
  c.beginPath(); c.moveTo(0, 0.22); c.lineTo(0, 0.3); c.stroke();
  // mouth
  if (face === 'busted' || face === 'embarrassed') { c.beginPath(); c.moveTo(-0.18, 0.36); for (let i = 1; i <= 6; i++) c.lineTo(-0.18 + i * 0.06, 0.36 + (i % 2 ? 0.025 : -0.005)); c.stroke(); }
  else if (face === 'roar') { c.fillStyle = '#7a2a3a'; c.beginPath(); c.ellipse(0, 0.42, 0.2, 0.14, 0, 0, 7); c.fill(); c.stroke(); }
  else { c.beginPath(); c.moveTo(-0.16, 0.33); c.quadraticCurveTo(-0.08, 0.38, 0, 0.3); c.quadraticCurveTo(0.08, 0.38, 0.16, 0.33); c.stroke(); }
  // whisker dots
  c.fillStyle = 'rgba(58,35,66,0.55)'; for (const sd of [-1, 1]) for (let i = 0; i < 3; i++) { c.beginPath(); c.arc(sd * (0.12 + i * 0.05), 0.26 + (i % 2) * 0.04, 0.013, 0, 7); c.fill(); }
  // eyes
  for (const sd of [-1, 1]) {
    const ex = sd * 0.24, ey = -0.14;
    const wide = face === 'busted', blink = blinkAt(t, 4) && !wide;
    if (face === 'happy' || blink) { c.lineWidth = 0.035; c.strokeStyle = INK; c.beginPath(); c.arc(ex, ey + 0.02, 0.08, Math.PI * 1.15, Math.PI * 1.85); c.stroke(); continue; }
    const rx = wide ? 0.13 : 0.11, ry = wide ? 0.13 : face === 'sly' ? 0.05 : 0.08;
    c.fillStyle = '#fbf1d0'; c.strokeStyle = INK; c.lineWidth = 0.035; c.beginPath(); c.ellipse(ex, ey, rx, ry, sd * 0.15, 0, 7); c.fill(); c.stroke();
    const lk = st.look || 0;
    c.fillStyle = '#e0a030'; c.beginPath(); c.arc(ex + lk * 0.04, ey, Math.min(ry * 0.85, 0.065), 0, 7); c.fill();
    c.fillStyle = '#241a2c'; c.beginPath(); c.arc(ex + lk * 0.04, ey, wide ? 0.016 : 0.032, 0, 7); c.fill();
    if (wide) { c.lineWidth = 0.035; c.beginPath(); c.moveTo(ex - sd * 0.12, ey - 0.2); c.lineTo(ex + sd * 0.06, ey - 0.25); c.stroke(); }
  }
  c.restore();
}

// ------------------------------------------------------------------------------------
// IMPALA, side view facing right. Units: shoulder ~0.95. st: { t, pose: stand|graze|alert|run|leap,
//   phase, look (0..1: head turns to face the camera), male, seed, face: calm|stare|happy }
const IMP = '#b8683a', IMP_F = '#dca46a', IMP_B = '#f6efe2';
export function drawImpala(c, st) {
  const t = st.t || 0, pose = st.pose || 'stand', seed = st.seed || 3;
  const moving = pose === 'run' || pose === 'walk';
  const ph = st.phase ?? t * (pose === 'run' ? 12 : 6);
  c.save(); c.lineJoin = 'round'; c.lineCap = 'round';
  const leap = pose === 'leap' ? Math.sin(clamp01(st.leapK ?? 0.5) * Math.PI) : 0;
  c.translate(0, (moving ? -Math.abs(Math.sin(ph)) * 0.06 : Math.sin(t * 2 + seed) * 0.006) - leap * 0.6);
  const backY = -1.0;
  const leg = (hx, off, far, front) => {
    let a = moving ? Math.sin(ph + off) * 0.45 : 0, lift = moving ? Math.max(0, Math.cos(ph + off)) * 0.14 : 0;
    if (pose === 'leap') { a = front ? 0.9 : -0.9; lift = 0.1; }
    const hy = backY + 0.34, kx = hx + Math.sin(a) * 0.3, ky = hy + 0.32 - lift * 0.4, fx = kx + Math.sin(a * 0.6) * 0.36 + (front ? 0.02 : -0.05), fy = -lift;
    c.strokeStyle = INK; c.lineWidth = 0.1; c.beginPath(); c.moveTo(hx, hy); c.lineTo(kx, ky); c.lineTo(fx, fy - 0.04); c.stroke();
    c.strokeStyle = far ? shadeColor(IMP, -0.2) : IMP; c.lineWidth = 0.06; c.stroke();
    c.fillStyle = '#2a2026'; c.beginPath(); c.ellipse(fx + 0.02, fy - 0.03, 0.045, 0.035, 0, 0, 7); c.fill();
  };
  leg(-0.5, 0, true, false); leg(0.48, Math.PI, true, true);
  // tail
  c.fillStyle = IMP_B; c.strokeStyle = INK; c.lineWidth = 0.03; c.beginPath(); c.ellipse(-0.72, backY + 0.18, 0.06, 0.13, 0.4, 0, 7); c.fill(); c.stroke();
  c.strokeStyle = '#2a2026'; c.lineWidth = 0.025; c.beginPath(); c.moveTo(-0.7, backY + 0.08); c.lineTo(-0.76, backY + 0.28); c.stroke();
  const body = new Path2D();
  body.moveTo(0.62, backY + 0.02); body.bezierCurveTo(0.4, backY - 0.08, -0.2, backY - 0.02, -0.6, backY - 0.02);
  body.bezierCurveTo(-0.78, backY + 0.0, -0.8, backY + 0.3, -0.62, backY + 0.38);
  body.bezierCurveTo(-0.3, backY + 0.46, 0.2, backY + 0.42, 0.5, backY + 0.4);
  body.bezierCurveTo(0.72, backY + 0.36, 0.74, backY + 0.12, 0.62, backY + 0.02); body.closePath();
  c.fillStyle = IMP; c.fill(body);
  c.save(); c.clip(body); c.fillStyle = IMP_F; c.beginPath(); c.ellipse(0, backY + 0.3, 0.8, 0.1, 0.02, 0, 7); c.fill();
  c.fillStyle = IMP_B; c.beginPath(); c.ellipse(0, backY + 0.46, 0.75, 0.09, 0, 0, 7); c.fill();
  c.strokeStyle = '#2a2026'; c.lineWidth = 0.03; c.beginPath(); c.moveTo(-0.62, backY + 0.04); c.lineTo(-0.58, backY + 0.3); c.stroke(); // rump stripe
  c.restore();
  shadeIn(c, body, [-0.8, backY - 0.1, 0.75, backY + 0.48], 0.8);
  c.lineWidth = 0.045; c.strokeStyle = INK; c.stroke(body);
  leg(-0.38, Math.PI, false, false); leg(0.58, 0, false, true);
  // neck + head
  const graze = pose === 'graze' ? 1 : 0, alert = pose === 'alert' || (st.look || 0) > 0 ? 1 : 0;
  const hx = graze ? 0.95 : 0.78, hy = graze ? -0.18 : backY - (alert ? 0.62 : 0.48);
  c.fillStyle = IMP; c.strokeStyle = INK; c.lineWidth = 0.045;
  const neck = new Path2D(); neck.moveTo(0.42, backY + 0.02); neck.quadraticCurveTo(hx - 0.1, hy + 0.05, hx - 0.06, hy - 0.02); neck.lineTo(hx + 0.08, hy + 0.12); neck.quadraticCurveTo(0.7, backY + 0.1, 0.66, backY + 0.3); neck.closePath();
  c.fill(neck); c.stroke(neck);
  c.fillStyle = IMP_B; c.beginPath(); c.moveTo(0.66, backY + 0.28); c.quadraticCurveTo(hx, hy + 0.2, hx + 0.06, hy + 0.12); c.lineTo(hx + 0.02, hy + 0.06); c.quadraticCurveTo(0.66, backY + 0.12, 0.62, backY + 0.26); c.closePath(); c.fill();
  const look = sm(st.look || 0);
  c.save(); c.translate(hx, hy); c.rotate(graze ? 1.1 : alert ? -0.1 : 0.1);
  if (look < 0.5) { c.scale(1 - look * 1.4, 1); drawImpalaHeadSide(c, { t, male: st.male !== false, seed, face: st.face }); }
  else { c.rotate(-(graze ? 1.1 : -0.1)); c.scale(Math.min(1, (look - 0.5) * 2.4 + 0.15), 1); drawImpalaHeadFront(c, { t, male: st.male !== false, face: st.face || 'stare', seed }); }
  c.restore();
  c.restore();
}
function drawImpalaHorns(c, side) {
  c.strokeStyle = INK; c.lineWidth = 0.06; c.beginPath();
  if (side) { c.moveTo(-0.02, -0.2); c.bezierCurveTo(-0.16, -0.45, 0.06, -0.55, -0.06, -0.85); }
  c.stroke(); c.strokeStyle = '#4a3a30'; c.lineWidth = 0.035; c.stroke();
}
function drawImpalaHeadSide(c, { t, male, seed }) {
  if (male) drawImpalaHorns(c, true);
  c.fillStyle = IMP; c.strokeStyle = INK; c.lineWidth = 0.035;
  c.save(); c.translate(-0.08, -0.16); c.rotate(-0.6 + Math.sin(t * 1.7 + seed) * 0.08); c.beginPath(); c.ellipse(0, -0.12, 0.06, 0.15, 0, 0, 7); c.fill(); c.stroke(); c.fillStyle = IMP_B; c.beginPath(); c.ellipse(0, -0.12, 0.03, 0.1, 0, 0, 7); c.fill(); c.restore();
  const head = new Path2D(); head.moveTo(-0.14, -0.12); head.bezierCurveTo(-0.06, -0.22, 0.12, -0.16, 0.36, 0.02); head.bezierCurveTo(0.42, 0.08, 0.36, 0.14, 0.28, 0.13); head.bezierCurveTo(0.1, 0.1, -0.06, 0.08, -0.14, 0.0); head.closePath();
  c.fillStyle = IMP; c.fill(head); c.lineWidth = 0.04; c.stroke(head);
  c.fillStyle = '#2a2026'; c.beginPath(); c.arc(0.37, 0.05, 0.025, 0, 7); c.fill();
  c.fillStyle = IMP_B; c.beginPath(); c.ellipse(0.0, -0.06, 0.06, 0.04, 0, 0, 7); c.fill();
  const blink = blinkAt(t, seed);
  if (blink) { c.lineWidth = 0.025; c.beginPath(); c.moveTo(-0.03, -0.06); c.lineTo(0.05, -0.06); c.stroke(); }
  else { c.fillStyle = '#241a2c'; c.beginPath(); c.ellipse(0.01, -0.06, 0.035, 0.04, 0, 0, 7); c.fill(); c.fillStyle = '#fff'; c.beginPath(); c.arc(0.0, -0.075, 0.011, 0, 7); c.fill(); }
}
function drawImpalaHeadFront(c, { t, male, face, seed }) {
  if (male) for (const sd of [-1, 1]) { c.save(); c.scale(sd, 1); c.strokeStyle = INK; c.lineWidth = 0.06; c.beginPath(); c.moveTo(0.07, -0.18); c.bezierCurveTo(0.22, -0.42, 0.02, -0.55, 0.12, -0.85); c.stroke(); c.strokeStyle = '#4a3a30'; c.lineWidth = 0.035; c.stroke(); c.restore(); }
  for (const sd of [-1, 1]) { c.save(); c.translate(sd * 0.17, -0.16); c.rotate(sd * 1.1); c.fillStyle = IMP; c.strokeStyle = INK; c.lineWidth = 0.035; c.beginPath(); c.ellipse(0, -0.1, 0.06, 0.15, 0, 0, 7); c.fill(); c.stroke(); c.fillStyle = IMP_B; c.beginPath(); c.ellipse(0, -0.1, 0.03, 0.1, 0, 0, 7); c.fill(); c.restore(); }
  const head = new Path2D(); head.moveTo(0, -0.26); head.bezierCurveTo(0.16, -0.26, 0.17, -0.06, 0.1, 0.18); head.bezierCurveTo(0.07, 0.3, -0.07, 0.3, -0.1, 0.18); head.bezierCurveTo(-0.17, -0.06, -0.16, -0.26, 0, -0.26); head.closePath();
  c.fillStyle = IMP; c.fill(head); c.lineWidth = 0.04; c.strokeStyle = INK; c.stroke(head);
  c.fillStyle = '#2a2026'; c.beginPath(); c.ellipse(0, 0.22, 0.06, 0.04, 0, 0, 7); c.fill();
  for (const sd of [-1, 1]) {
    const ex = sd * 0.085, ey = -0.08;
    c.fillStyle = IMP_B; c.beginPath(); c.ellipse(ex, ey, 0.06, 0.06, 0, 0, 7); c.fill();
    if (face === 'happy') { c.strokeStyle = INK; c.lineWidth = 0.025; c.beginPath(); c.arc(ex, ey + 0.01, 0.035, Math.PI * 1.15, Math.PI * 1.85); c.stroke(); continue; }
    c.fillStyle = '#241a2c'; c.beginPath(); c.ellipse(ex, ey, 0.04, 0.045, 0, 0, 7); c.fill();
    c.fillStyle = '#fff'; c.beginPath(); c.arc(ex - 0.012, ey - 0.016, 0.012, 0, 7); c.fill();
    if (face === 'stare') { c.strokeStyle = INK; c.lineWidth = 0.025; c.beginPath(); c.moveTo(ex - sd * 0.05, ey - 0.07); c.lineTo(ex + sd * 0.04, ey - 0.06); c.stroke(); }
  }
}

// ------------------------------------------------------------------------------------
// Cards: camera-facing planes that redraw their animal every frame. solid = writes depth so the
// ink pass and depth of field treat it like a body in the world.
function solid(card) { card.mat.depthWrite = true; card.mesh.castShadow = true; card.mesh.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: card.tex, alphaTest: 0.5, side: THREE.DoubleSide }); return card; }
function animalCard(w, h, ox, oy, unitsW, draw, pxMax = 1024, pad = 0) {
  // pad (drawing units) widens the canvas equally on both sides: the drawing keeps its size and place in the world
  if (pad > 0) { const U2 = unitsW + 2 * pad; ox = (ox * unitsW + pad) / U2; w = w * U2 / unitsW; unitsW = U2; pxMax = Math.round(pxMax * U2 / (U2 - 2 * pad)); }
  const pxW = Math.round(Math.min(pxMax, Math.max(384, w * 700))), pxH = Math.round(pxW * h / w);
  const card = solid(new SpriteCard(w, h, (c, W, H, st) => {
    c.save(); c.translate(W * ox, H * oy); const S = W / unitsW; c.scale(S * (st.flip ? -1 : 1), S); draw(c, st); c.restore();
  }, { pxW, pxH }));
  // feet on the ground: shift the plane so the drawing's ground line sits at y = 0
  card.mesh.geometry.translate(0, h * (oy - 0.5), 0);
  return card;
}
// cow side card: w = card width in metres (a real cow is ~2.4 m nose to tail)
export const cowCard = (w = 2.6) => animalCard(w, w * 0.78, 0.47, 0.93, 3.5, drawCow);
export const cowRearCard = (w = 1.6) => animalCard(w, w * 1.32, 0.5, 0.95, 1.9, drawCowRear);
export const lionCard = (w = 2.6) => animalCard(w, w * 0.62, 0.55, 0.92, 3.4, drawLion, 1024, 0.42);
export const lionFaceCard = (w = 1.4) => animalCard(w, w, 0.5, 0.52, 2.4, drawLionFace);
export const impalaCard = (w = 1.9) => animalCard(w, w * 1.05, 0.45, 0.94, 2.2, drawImpala);
// contact shadow under an animal (soft ellipse on the ground)
export function shadowBlob(w = 2, d = 0.8, a = 0.5) {
  const sc = document.createElement('canvas'); sc.width = sc.height = 64;
  const sx = sc.getContext('2d'); const g = sx.createRadialGradient(32, 32, 2, 32, 32, 31);
  g.addColorStop(0, `rgba(40,30,70,${a})`); g.addColorStop(1, 'rgba(40,30,70,0)'); sx.fillStyle = g; sx.fillRect(0, 0, 64, 64);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(sc), transparent: true, depthWrite: false }));
  m.rotation.x = -Math.PI / 2; m.userData.isCard = true; return m;
}
