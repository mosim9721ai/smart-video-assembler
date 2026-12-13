// Small effect cards and 2D overlays for "Eyes on Their Butts".
import * as THREE from 'three';
import { SpriteCard, INK } from '../../src/chars.js';
import * as X from './tex.js';
import { drawPaintedEye, drawPaintedCross } from './cards.js';

const clamp01 = x => Math.max(0, Math.min(1, x));
const sm = x => { x = clamp01(x); return x * x * (3 - 2 * x); };
// effect cards that should read as solid objects write depth, so depth of field and ink treat them as foreground
const solidFx = card => { card.mat.depthWrite = true; return card; };

// a flock bursting out of a tree: k = 0..1 progress of the burst, t = time for wing flaps
export function birdsCard(w = 8, h = 6, n = 14, seed = 3) {
  const r = X.rng(seed), birds = [];
  for (let i = 0; i < n; i++) birds.push({ a: -Math.PI / 2 + (r() - 0.5) * 2.4, sp: 0.55 + r() * 0.6, ph: r() * 6, s: 0.7 + r() * 0.5, dl: r() * 0.15 });
  return new SpriteCard(w, h, (c, W, H, st) => {
    const k = st.k || 0; if (k <= 0) return;
    for (const b of birds) {
      const u = clamp01((k - b.dl) / (1 - b.dl)); if (u <= 0) continue;
      const d = u * b.sp, x = W * (0.5 + Math.cos(b.a) * d * 0.55), y = H * (0.92 + Math.sin(b.a) * d * 0.95 - u * u * 0.1);
      const f = Math.sin((st.t || 0) * 22 + b.ph), s = W * 0.034 * b.s * (1 + u * 0.4);
      c.strokeStyle = INK; c.lineWidth = s * 0.45; c.lineCap = 'round'; c.lineJoin = 'round';
      c.beginPath(); c.moveTo(x - s * 1.6, y - f * s); c.quadraticCurveTo(x - s * 0.6, y - s * 0.4 - f * s * 0.4, x, y); c.quadraticCurveTo(x + s * 0.6, y - s * 0.4 - f * s * 0.4, x + s * 1.6, y - f * s); c.stroke();
    }
  }, { pxW: 768, pxH: Math.round(768 * h / w) });
}
// a cartoon dust poof: k = 0..1 life
export function dustCard(size = 2, tone = '#e9d2a8') {
  const r = X.rng(7), puffs = [];
  for (let i = 0; i < 9; i++) puffs.push({ a: i / 9 * Math.PI * 2 + r() * 0.4, d: 0.18 + r() * 0.14, s: 0.16 + r() * 0.1 });
  return solidFx(new SpriteCard(size, size, (c, W, H, st) => {
    const k = st.k || 0; if (k <= 0 || k >= 1) return;
    const grow = sm(k * 2.2), fade = 1 - sm((k - 0.45) / 0.55);
    c.save(); c.translate(W / 2, H * 0.6); c.globalAlpha = fade;
    for (const p of puffs) {
      const x = Math.cos(p.a) * p.d * W * (0.5 + grow), y = Math.sin(p.a) * p.d * H * 0.6 * (0.5 + grow) - grow * H * 0.08, rr = p.s * W * (0.5 + grow * 0.7);
      c.fillStyle = tone; c.strokeStyle = INK; c.lineWidth = W * 0.012; c.beginPath(); c.arc(x, y, rr, 0, 7); c.fill(); c.stroke();
    }
    c.fillStyle = tone; c.beginPath(); c.arc(0, 0, W * 0.2 * (0.6 + grow * 0.6), 0, 7); c.fill();
    c.restore();
  }, { pxW: 512, pxH: 512 }));
}
// cartoon brawl cloud: a boiling dust ball with hooves, a tail and stars poking out. k = 0..1 life, t = time
function drawBit(c, kind, W) {
  c.lineCap = 'round'; c.lineJoin = 'round'; c.strokeStyle = INK;
  if (kind === 'hoof' || kind === 'paw') {
    const col = kind === 'hoof' ? '#f4efe6' : '#e2a94e', len = W * 0.17, th = W * 0.05;
    c.lineWidth = th + W * 0.018; c.beginPath(); c.moveTo(-W * 0.02, 0); c.lineTo(len, 0); c.stroke();
    c.strokeStyle = col; c.lineWidth = th; c.beginPath(); c.moveTo(-W * 0.02, 0); c.lineTo(len, 0); c.stroke();
    c.fillStyle = kind === 'hoof' ? '#3a2a2a' : '#e2a94e'; c.strokeStyle = INK; c.lineWidth = W * 0.009;
    c.beginPath(); c.ellipse(len + W * 0.012, 0, W * 0.034, W * 0.036, 0, 0, 7); c.fill(); c.stroke();
  } else if (kind === 'tail') {
    c.lineWidth = W * 0.03; c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(W * 0.1, -W * 0.08, W * 0.2, -W * 0.02); c.stroke();
    c.strokeStyle = '#e2a94e'; c.lineWidth = W * 0.016; c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(W * 0.1, -W * 0.08, W * 0.2, -W * 0.02); c.stroke();
    c.fillStyle = '#8a4a26'; c.strokeStyle = INK; c.lineWidth = W * 0.009; c.beginPath(); c.ellipse(W * 0.215, -W * 0.02, W * 0.035, W * 0.025, 0.4, 0, 7); c.fill(); c.stroke();
  } else if (kind === 'horn') {
    c.fillStyle = '#efe4c8'; c.lineWidth = W * 0.01; c.beginPath(); c.moveTo(0, -W * 0.025); c.quadraticCurveTo(W * 0.12, -W * 0.06, W * 0.15, -W * 0.13);
    c.quadraticCurveTo(W * 0.1, -W * 0.02, 0, W * 0.025); c.closePath(); c.fill(); c.stroke();
  }
}
function star(c, x, y, r, rot) {
  c.save(); c.translate(x, y); c.rotate(rot); c.beginPath();
  for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2 - Math.PI / 2, rr = i % 2 ? r * 0.45 : r; c.lineTo(Math.cos(a) * rr, Math.sin(a) * rr); }
  c.closePath(); c.fillStyle = '#ffd84a'; c.fill(); c.strokeStyle = INK; c.lineWidth = r * 0.22; c.stroke(); c.restore();
}
export function brawlCard(size = 2, tone = '#e3d6bd') {
  return solidFx(new SpriteCard(size, size, (c, W, H, st) => {
    const k = st.k || 0; if (k <= 0 || k >= 1) return;
    const t = st.t || 0, grow = sm(k / 0.1), fade = 1 - sm((k - 0.85) / 0.15), R = W * 0.26 * (0.4 + 0.6 * grow) * (1 - 0.35 * sm((k - 0.85) / 0.15));
    c.save(); c.translate(W / 2, H * 0.56); c.globalAlpha = fade;
    // bits poking out from behind the cloud, re-dealt every ~0.08 s
    const r = X.rng(Math.floor(t * 12) * 7 + 3), kinds = ['hoof', 'tail', 'hoof', 'paw', 'horn', 'paw'];
    for (let i = 0; i < 4; i++) { const a = (i / 4 + r() * 0.2) * Math.PI * 2; c.save(); c.rotate(a); c.translate(R * 0.82, 0); drawBit(c, kinds[Math.floor(r() * kinds.length)], W); c.restore(); }
    // the cloud: outline pass, then fill pass, so only the outer edge is inked
    const puffs = [];
    for (let i = 0; i < 11; i++) { const a = i / 11 * Math.PI * 2 + Math.sin(t * 6 + i) * 0.12; puffs.push([Math.cos(a) * R * (0.62 + 0.1 * Math.sin(t * 13 + i * 2.3)), Math.sin(a) * R * 0.78 * (0.62 + 0.1 * Math.sin(t * 11 + i)), R * (0.42 + 0.07 * Math.sin(t * 17 + i * 1.7))]); }
    c.fillStyle = INK; for (const [x, y, pr] of puffs) { c.beginPath(); c.arc(x, y, pr + W * 0.012, 0, 7); c.fill(); }
    c.beginPath(); c.arc(0, 0, R * 0.75 + W * 0.012, 0, 7); c.fill();
    c.fillStyle = tone; for (const [x, y, pr] of puffs) { c.beginPath(); c.arc(x, y, pr, 0, 7); c.fill(); }
    c.beginPath(); c.arc(0, 0, R * 0.75, 0, 7); c.fill();
    // swirl lines inside
    c.strokeStyle = 'rgba(60,40,60,0.35)'; c.lineWidth = W * 0.01; c.lineCap = 'round';
    for (let i = 0; i < 3; i++) { const a0 = t * 9 + i * 2.1; c.beginPath(); c.arc(0, 0, R * (0.3 + i * 0.16), a0, a0 + 1.6); c.stroke(); }
    // stars spinning around
    for (let i = 0; i < 3; i++) { const a = t * 5 + i * 2.1; star(c, Math.cos(a) * R * 1.2, Math.sin(a) * R * 0.8 - R * 0.3, W * 0.04, t * 6 + i); }
    c.restore();
  }, { pxW: 640, pxH: 640 }));
}
// notebook sketch, shared by the 3D card and the full-screen insert; k reveals it stroke by stroke
export function drawSketch(c, W, H, k) {
  c.fillStyle = '#fbf5e2'; c.fillRect(0, 0, W, H);
  c.strokeStyle = 'rgba(90,110,170,0.35)'; c.lineWidth = Math.max(1, W * 0.003); for (let i = 1; i < 12; i++) { c.beginPath(); c.moveTo(0, i * H / 12); c.lineTo(W, i * H / 12); c.stroke(); }
  c.strokeStyle = 'rgba(200,80,80,0.5)'; c.beginPath(); c.moveTo(W * 0.08, 0); c.lineTo(W * 0.08, H); c.stroke();
  c.save(); c.translate(W * 0.5, H * 0.58); const s = Math.min(H * 0.34, W * 0.24); c.scale(s, s); c.lineWidth = 0.035; c.strokeStyle = '#4a4458'; c.lineCap = 'round';
  const seg = (a, f) => { const u = clamp01((k - a) / 0.18); if (u > 0) { c.save(); c.globalAlpha = u; f(); c.restore(); } };
  seg(0.0, () => { c.beginPath(); c.moveTo(-0.62, 0.62); c.bezierCurveTo(-0.75, -0.35, -0.45, -0.72, 0, -0.58); c.bezierCurveTo(0.45, -0.72, 0.75, -0.35, 0.62, 0.62); c.stroke(); c.beginPath(); c.moveTo(0, -0.58); c.lineTo(0, 0.35); c.stroke(); });
  seg(0.15, () => { for (const sd of [-1, 1]) { c.beginPath(); c.moveTo(sd * 0.4, 0.62); c.lineTo(sd * 0.42, 1.05); c.stroke(); } });
  seg(0.32, () => drawPaintedEye(c, -0.3, -0.12, 0.2, 0.24, { k: 1, seed: 4 }));
  seg(0.48, () => drawPaintedEye(c, 0.3, -0.12, 0.2, 0.24, { k: 1, seed: 5 }));
  seg(0.64, () => { c.lineWidth = 0.03; c.beginPath(); c.moveTo(0.95, -0.8); c.quadraticCurveTo(0.75, -0.55, 0.62, -0.3); c.stroke(); c.beginPath(); c.moveTo(0.62, -0.3); c.lineTo(0.72, -0.42); c.moveTo(0.62, -0.3); c.lineTo(0.76, -0.3); c.stroke(); });
  c.restore();
  if (k > 0.8) { c.save(); c.globalAlpha = sm((k - 0.8) / 0.2); c.fillStyle = '#4a4458'; c.font = `700 ${Math.round(Math.min(H * 0.1, W * 0.075))}px Fredoka`; c.textAlign = 'center'; c.fillText('always watching?', W * 0.5, H * 0.14); c.restore(); }
}
// full-screen notebook insert: the page slides up (k01 = slide in, rev = drawing reveal)
export function sketchInsert(o, W, H, kin, rev) {
  if (kin <= 0) return;
  const pw = W * 0.9, ph = pw * 0.78, x = (W - pw) / 2, y = H * 0.12 + (1 - sm(kin)) * H * 0.9;
  o.fillStyle = `rgba(12,6,24,${0.5 * sm(kin)})`; o.fillRect(0, 0, W, H);
  o.save(); o.translate(x + pw / 2, y + ph / 2); o.rotate(-0.035 * sm(kin)); o.translate(-pw / 2, -ph / 2);
  o.fillStyle = 'rgba(20,10,30,0.35)'; o.fillRect(W * 0.012, W * 0.02, pw, ph);
  drawSketch(o, pw, ph, rev);
  o.strokeStyle = INK; o.lineWidth = W * 0.008; o.strokeRect(0, 0, pw, ph);
  o.restore();
}
// whiteboard face (portrait) — draw(c, W, H, st) paints the content
export function boardCard(w, h, draw) {
  return new SpriteCard(w, h, (c, W, H, st) => {
    c.fillStyle = '#9aa2aa'; c.beginPath(); c.roundRect(0, 0, W, H, W * 0.03); c.fill();
    c.fillStyle = '#fbfcf8'; c.beginPath(); c.roundRect(W * 0.035, W * 0.035, W - W * 0.07, H - W * 0.07, W * 0.02); c.fill();
    c.strokeStyle = INK; c.lineWidth = W * 0.012; c.beginPath(); c.roundRect(W * 0.006, W * 0.006, W - W * 0.012, H - W * 0.012, W * 0.03); c.stroke();
    c.fillStyle = 'rgba(160,180,200,0.12)'; c.beginPath(); c.moveTo(W * 0.6, W * 0.04); c.lineTo(W * 0.78, W * 0.04); c.lineTo(W * 0.4, H * 0.6); c.lineTo(W * 0.22, H * 0.6); c.fill();
    draw(c, W, H, st);
  }, { pxW: 900, pxH: Math.round(900 * h / w) });
}
// tiny cow-rear icon for the board (marks: 'none' | 'cross' | 'eyes'), drawn in marker style
export function cowIcon(c, x, y, s, marks, col = '#2a2a3a') {
  c.save(); c.translate(x, y); c.scale(s, s); c.lineWidth = 0.06; c.strokeStyle = col; c.lineJoin = 'round'; c.lineCap = 'round';
  c.fillStyle = '#fff'; c.beginPath(); c.moveTo(-0.55, 0.5); c.bezierCurveTo(-0.62, -0.3, -0.4, -0.62, 0, -0.5); c.bezierCurveTo(0.4, -0.62, 0.62, -0.3, 0.55, 0.5); c.closePath(); c.fill(); c.stroke();
  c.beginPath(); c.moveTo(0, -0.5); c.lineTo(0, 0.3); c.stroke();
  for (const sd of [-1, 1]) { c.beginPath(); c.moveTo(sd * 0.35, 0.5); c.lineTo(sd * 0.35, 0.9); c.stroke(); }
  if (marks === 'eyes') for (const sd of [-1, 1]) drawPaintedEye(c, sd * 0.27, -0.12, 0.17, 0.2, { k: 1, seed: 3 + sd });
  if (marks === 'cross') for (const sd of [-1, 1]) drawPaintedCross(c, sd * 0.27, -0.12, 0.15, { k: 1 });
  c.restore();
}
// notebook page with a pencil sketch of the idea; k reveals the drawing stroke by stroke
export function sketchCard(w = 0.5, h = 0.36) {
  return new SpriteCard(w, h, (c, W, H, st) => drawSketch(c, W, H, st.k ?? 1), { pxW: 768, pxH: Math.round(768 * h / w) });
}
// grass wall card for foregrounds (static plane with alpha)
export function grassWall(w = 4, h = 1.6, seed = 1, tone = 'gold') {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshLambertMaterial({ map: X.tallGrassTex(seed, tone), transparent: false, alphaTest: 0.45, side: THREE.DoubleSide }));
  m.geometry.translate(0, h / 2 - 0.05, 0); m.userData.isCard = true; return m;
}
// a rifle leaning on a wall (3D)
export function rifleMesh() { // ~1 m, matches the hand-held 2D rifle: shoulder stock, wrist, receiver, fore-end, thin barrel
  const g = new THREE.Group();
  const wood = new THREE.MeshLambertMaterial({ color: '#9a6238' }), metal = new THREE.MeshLambertMaterial({ color: '#3d3a46' }), dark = new THREE.MeshLambertMaterial({ color: '#2e2b36' });
  const add = (geo, m, x, y, rz = 0) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, 0); o.rotation.z = rz; g.add(o); return o; };
  add(new THREE.BoxGeometry(0.13, 0.28, 0.06), wood, 0.02, 0.16, -0.14);
  add(new THREE.BoxGeometry(0.15, 0.035, 0.065), dark, 0.035, 0.02);
  add(new THREE.BoxGeometry(0.058, 0.2, 0.052), wood, -0.005, 0.38);
  add(new THREE.BoxGeometry(0.075, 0.12, 0.06), dark, 0, 0.53);
  add(new THREE.BoxGeometry(0.06, 0.26, 0.054), wood, 0.004, 0.72);
  add(new THREE.CylinderGeometry(0.017, 0.019, 0.5, 10), metal, -0.012, 0.84);
  g.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  return g;
}

// two glowing eyes in the dark (a lion beyond the fence): almond irises with slit pupils and a soft halo.
// Additive, so the cut-out pupils show the night behind them. Blink by squashing scale.y.
export function nightEyes(size = 0.6, color = '#dcff66') {
  const W = 256, H = 128, cv = document.createElement('canvas'); cv.width = W; cv.height = H; const c = cv.getContext('2d');
  for (const sx of [-1, 1]) {
    const x = W / 2 + sx * W * 0.19, y = H * 0.5;
    const g = c.createRadialGradient(x, y, 2, x, y, W * 0.17); g.addColorStop(0, 'rgba(220,255,102,0.5)'); g.addColorStop(1, 'rgba(220,255,102,0)');
    c.fillStyle = g; c.beginPath(); c.arc(x, y, W * 0.17, 0, 7); c.fill();
    c.save(); c.translate(x, y); c.rotate(sx * 0.2);
    const rx = W * 0.085, ry = H * 0.17;
    const eye = new Path2D(); eye.moveTo(-rx, 0); eye.quadraticCurveTo(0, -ry * 1.9, rx, 0); eye.quadraticCurveTo(0, ry * 1.9, -rx, 0); eye.closePath();
    const ig = c.createRadialGradient(0, 0, 1, 0, 0, rx); ig.addColorStop(0, '#fbffd8'); ig.addColorStop(0.6, color); ig.addColorStop(1, '#9fd23a');
    c.fillStyle = ig; c.fill(eye);
    c.globalCompositeOperation = 'destination-out'; c.beginPath(); c.ellipse(rx * 0.08, 0, rx * 0.16, ry * 0.85, 0, 0, 7); c.fill();
    c.restore();
  }
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
  s.scale.set(size, size / 2, 1); s.userData.noInk = true; s.userData.size = size;
  return s;
}

// ------------------------------------------------------------------ 2D overlays
export function tag(o, W, H, text, sub, k, y = 0.2, color = '#d8473a') {
  if (k <= 0.01) return;
  o.save(); o.translate(W / 2, H * y); const s = W / 1080; o.scale(s * (0.6 + 0.4 * k), s * (0.6 + 0.4 * k)); o.rotate(-0.03);
  o.globalAlpha = Math.min(1, k * 1.5);
  o.font = '700 104px Fredoka'; o.textAlign = 'center'; o.textBaseline = 'middle';
  const w = o.measureText(text).width + 90;
  o.fillStyle = '#3a2342'; o.beginPath(); o.roundRect(-w / 2 + 8, -78 + 10, w, 156, 30); o.fill();
  o.fillStyle = '#fff4dc'; o.beginPath(); o.roundRect(-w / 2, -78, w, 156, 30); o.fill();
  o.lineWidth = 10; o.strokeStyle = '#3a2342'; o.stroke();
  o.fillStyle = color; o.fillText(text, 0, 4);
  if (sub) { o.font = '700 46px Fredoka'; o.fillStyle = '#fff4dc'; o.strokeStyle = '#3a2342'; o.lineWidth = 12; o.strokeText(sub, 0, 128); o.fillText(sub, 0, 128); }
  o.restore();
}
// binocular view: two overlapping circles, the rest black; k fades it in
let _bino = null;
export function binoMask(o, W, H, k = 1, dx = 0, dy = 0) {
  if (k <= 0) return;
  if (!_bino || _bino.width !== W || _bino.height !== H) { _bino = document.createElement('canvas'); _bino.width = W; _bino.height = H; }
  const m = _bino.getContext('2d'); m.globalCompositeOperation = 'source-over'; m.clearRect(0, 0, W, H);
  const r = W * 0.43, cy = H * 0.45 + dy, cx = W / 2 + dx;
  m.fillStyle = '#0d0a14'; m.fillRect(0, 0, W, H);
  // soft-edged holes for the two eyepieces
  m.globalCompositeOperation = 'destination-out';
  for (const sx of [-1, 1]) {
    const g = m.createRadialGradient(cx + sx * r * 0.55, cy, r * 0.8, cx + sx * r * 0.55, cy, r);
    g.addColorStop(0, 'rgba(0,0,0,1)'); g.addColorStop(1, 'rgba(0,0,0,0)'); m.fillStyle = g; m.beginPath(); m.arc(cx + sx * r * 0.55, cy, r, 0, 7); m.fill();
  }
  o.save(); o.globalAlpha = Math.min(1, k); o.drawImage(_bino, 0, 0); o.restore();
}
// theatre spotlight: darken everything but a circle (x, y in 0..1)
export function spotlight(o, W, H, x, y, r, k) {
  if (k <= 0) return;
  o.save(); const g = o.createRadialGradient(W * x, H * y, W * r * 0.8, W * x, H * y, W * r * 1.25);
  g.addColorStop(0, 'rgba(10,6,20,0)'); g.addColorStop(1, `rgba(10,6,20,${0.82 * k})`);
  o.fillStyle = g; o.fillRect(0, 0, W, H);
  o.globalCompositeOperation = 'lighter'; const g2 = o.createRadialGradient(W * x, H * y, 0, W * x, H * y, W * r);
  g2.addColorStop(0, `rgba(255,250,220,${0.18 * k})`); g2.addColorStop(1, 'rgba(255,250,220,0)'); o.fillStyle = g2; o.fillRect(0, 0, W, H);
  o.restore();
}
// full-frame flash (gunshot, stamp)
export function flash(o, W, H, k, color = '255,250,230') { if (k <= 0.01) return; o.save(); o.fillStyle = `rgba(${color},${Math.min(1, k)})`; o.fillRect(0, 0, W, H); o.restore(); }
// letterbox bars for the dramatic twist push-in
export function bars(o, W, H, k) { if (k <= 0) return; const h = H * 0.09 * k; o.save(); o.fillStyle = '#0d0a14'; o.fillRect(0, 0, W, h); o.fillRect(0, H - h, W, h); o.restore(); }
