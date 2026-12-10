// 2D drawables for "The Rat Tail Bounty": the rat star, rat swarms, emotes, printed matter.
import * as THREE from 'three';
import { SpriteCard, INK } from '../../src/chars.js';

const FUR = '#8f8aa0', FUR_D = '#6f6a82', BELLY = '#c9c3d6', PINK = '#eaa3ae', TAILC = '#e2a0aa', EYE = '#241a2c';

// ------------------------------------------------------------------------------------
// The rat. Side view facing right, origin between the feet. Units: 1 = body height-ish.
// st: { t, pose: walk|run|sit|stand|proud|lounge|dead|eat, phase, face, tail (0..1), stump,
//       look, blink, flip, chest (puff), wave (0..1 raises a paw), held (item in paws) }
export function drawRat(c, st) {
  const t = st.t || 0, pose = st.pose || 'sit', face = st.face || 'neutral';
  const tailK = st.tail ?? 1;
  c.save();
  if (st.onlyEyes) c.globalAlpha = 0; // draw nothing but (glowing) eyes
  c.lineJoin = 'round'; c.lineCap = 'round'; c.strokeStyle = INK;
  const lw = 0.065;
  const upright = pose === 'stand' || pose === 'proud' || pose === 'sit' || pose === 'eat';
  const lying = pose === 'lounge' || pose === 'dead';
  const ph = st.phase ?? t * (pose === 'run' ? 16 : 9);
  const moving = pose === 'walk' || pose === 'run';
  const bob = moving ? -Math.abs(Math.sin(ph)) * (pose === 'run' ? 0.12 : 0.05) : Math.sin(t * 2.6) * 0.012;
  const breathe = 1 + Math.sin(t * 3.1) * 0.015;
  if (lying) { c.translate(0, -0.42); c.scale(1, -1); c.rotate(0.12); c.translate(0, 0.42); }
  c.translate(0, bob);
  // body frame: pivot at hips (-0.35, -0.42); upright poses rotate the body up
  const bodyAng = pose === 'stand' || pose === 'proud' ? -1.25 : pose === 'sit' || pose === 'eat' ? -0.75 : moving ? Math.sin(ph * 2) * 0.04 : 0;
  const chest = (st.chest || 0) + (pose === 'proud' ? 0.25 : 0);
  // --- tail (behind everything)
  const tx0 = -0.72, ty0 = -0.38;
  if (tailK > 0.02) {
    const wv = Math.sin(t * (moving ? 9 : 2.4)) * 0.18;
    const L = 1.7 * tailK;
    const pts = [];
    for (let i = 0; i <= 16; i++) {
      const u = i / 16;
      pts.push([tx0 - u * L * 0.92, ty0 + 0.02 - Math.sin(u * Math.PI * 0.9) * 0.35 * L * 0.6 + Math.sin(u * 5 + t * 3) * wv * u]);
    }
    c.beginPath(); pts.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y));
    c.lineWidth = 0.13; c.strokeStyle = INK; c.stroke();
    c.lineWidth = 0.075; c.strokeStyle = TAILC; c.stroke();
    // a few ring marks on the tail
    c.strokeStyle = 'rgba(160,80,95,0.55)'; c.lineWidth = 0.02;
    for (let i = 3; i < 15; i += 3) { const [x, y] = pts[i]; c.beginPath(); c.moveTo(x - 0.02, y - 0.04); c.lineTo(x + 0.02, y + 0.04); c.stroke(); }
    c.strokeStyle = INK;
  } else if (st.stump) {
    // stub with a little white bandage
    c.lineWidth = 0.13; c.beginPath(); c.moveTo(tx0 + 0.05, ty0); c.lineTo(tx0 - 0.14, ty0 - 0.04); c.stroke();
    c.lineWidth = 0.075; c.strokeStyle = TAILC; c.stroke(); c.strokeStyle = INK;
    c.save(); c.translate(tx0 - 0.14, ty0 - 0.04); c.rotate(0.2);
    c.fillStyle = '#fbf8f0'; c.lineWidth = 0.035; c.beginPath(); c.roundRect(-0.12, -0.12, 0.24, 0.24, 0.06); c.fill(); c.stroke();
    c.strokeStyle = '#d06070'; c.lineWidth = 0.04; c.beginPath(); c.moveTo(-0.05, -0.05); c.lineTo(0.05, 0.05); c.moveTo(0.05, -0.05); c.lineTo(-0.05, 0.05); c.stroke();
    c.restore(); c.strokeStyle = INK;
  }
  // --- hind feet
  const feet = [];
  if (moving) { feet.push([-0.38 + Math.sin(ph) * 0.18, Math.min(0, -Math.sin(ph) * 0.1)], [-0.2 - Math.sin(ph) * 0.18, Math.min(0, Math.sin(ph) * 0.1)]); }
  else if (!lying || pose === 'lounge') feet.push([-0.42, 0], [-0.12, 0]);
  else feet.push([-0.42, 0.02], [-0.15, 0.02]);
  for (const [fx, fy] of feet) { c.fillStyle = PINK; c.lineWidth = 0.04; c.beginPath(); c.ellipse(fx + 0.06, fy - 0.04, 0.14, 0.06, 0, 0, 7); c.fill(); c.stroke(); }
  // --- body (rotates about the hips for upright poses)
  c.save();
  c.translate(-0.3, -0.42); c.rotate(bodyAng); c.translate(0.3, 0.42);
  const bx = 0.02, by = -0.52, brx = 0.74 * breathe, bry = (0.46 + chest * 0.08) * breathe;
  c.fillStyle = INK; c.beginPath(); c.ellipse(bx + 0.01, by + 0.03, brx, bry, 0, 0, 7); c.fill();
  c.fillStyle = FUR; c.beginPath(); c.ellipse(bx, by, brx, bry, 0, 0, 7); c.fill();
  // belly
  c.save(); c.beginPath(); c.ellipse(bx, by, brx, bry, 0, 0, 7); c.clip();
  c.fillStyle = BELLY; c.beginPath(); c.ellipse(bx + 0.28, by + 0.2 - chest * 0.05, 0.5 + chest * 0.15, 0.32 + chest * 0.12, -0.2, 0, 7); c.fill();
  c.fillStyle = 'rgba(64,52,150,0.18)'; c.beginPath(); c.ellipse(bx - 0.2, by - 0.32, 0.8, 0.3, 0.1, 0, 7); c.fill();
  // fur tufts on the back
  c.strokeStyle = FUR_D; c.lineWidth = 0.025;
  for (let i = 0; i < 4; i++) { const x = bx - 0.45 + i * 0.18; c.beginPath(); c.moveTo(x, by - bry * 0.82); c.lineTo(x + 0.05, by - bry * 0.66); c.stroke(); }
  c.restore();
  c.strokeStyle = INK; c.lineWidth = lw; c.beginPath(); c.ellipse(bx, by, brx, bry, 0, 0, 7); c.stroke();
  // --- head (attached at the front of the body)
  const hx = bx + 0.72, hy = by - 0.2;
  c.save(); c.translate(hx, hy);
  let headAng = (st.headAng || 0) - bodyAng * (upright ? 0.85 : 0);
  if (pose === 'proud') headAng -= 0.25;
  if (moving) headAng += Math.sin(ph * 2 + 0.6) * 0.05;
  c.rotate(headAng); c.scale(1.22, 1.22);
  // ear (back)
  c.fillStyle = FUR; c.lineWidth = lw; c.beginPath(); c.arc(-0.12, -0.36, 0.22, 0, 7); c.fill(); c.stroke();
  c.fillStyle = PINK; c.beginPath(); c.arc(-0.1, -0.35, 0.13, 0, 7); c.fill();
  // head shape: rounded wedge with a long snout
  const head = new Path2D();
  head.moveTo(-0.28, 0.12); head.bezierCurveTo(-0.34, -0.3, 0.05, -0.36, 0.25, -0.18);
  head.bezierCurveTo(0.42, -0.08, 0.56, -0.02, 0.62, 0.05); head.bezierCurveTo(0.6, 0.15, 0.4, 0.2, 0.18, 0.22);
  head.bezierCurveTo(0.0, 0.26, -0.22, 0.26, -0.28, 0.12); head.closePath();
  c.save(); c.translate(0.01, 0.025); c.fillStyle = INK; c.fill(head); c.restore();
  c.fillStyle = FUR; c.fill(head);
  c.save(); c.clip(head); c.fillStyle = BELLY; c.beginPath(); c.ellipse(0.25, 0.2, 0.42, 0.14, 0, 0, 7); c.fill(); c.restore();
  c.lineWidth = lw; c.stroke(head);
  // nose
  c.fillStyle = PINK; c.lineWidth = 0.035; c.beginPath(); c.arc(0.62, 0.04, 0.055, 0, 7); c.fill(); c.stroke();
  // whiskers
  c.strokeStyle = 'rgba(58,35,66,0.8)'; c.lineWidth = 0.018;
  const wk = Math.sin(t * 7) * 0.03;
  for (const [a, l] of [[-0.25, 0.32], [0.0, 0.36], [0.25, 0.3]]) { c.beginPath(); c.moveTo(0.52, 0.08); c.lineTo(0.52 + Math.cos(a + wk) * l, 0.08 + Math.sin(a + wk) * l); c.stroke(); }
  c.strokeStyle = INK;
  // teeth
  c.fillStyle = '#fbf6ec'; c.lineWidth = 0.022;
  c.beginPath(); c.rect(0.4, 0.17, 0.06, 0.09); c.fill(); c.stroke();
  c.beginPath(); c.rect(0.46, 0.17, 0.06, 0.08); c.fill(); c.stroke();
  // mouth by face
  c.lineWidth = 0.03;
  if (face === 'happy' || face === 'wink') { c.beginPath(); c.moveTo(0.22, 0.12); c.quadraticCurveTo(0.34, 0.24, 0.46, 0.15); c.stroke(); }
  else if (face === 'smug') { c.beginPath(); c.moveTo(0.24, 0.16); c.quadraticCurveTo(0.34, 0.18, 0.44, 0.1); c.stroke(); }
  else if (face === 'shock' || face === 'scream') { c.fillStyle = '#6b2a3a'; c.beginPath(); c.ellipse(0.32, 0.2, 0.07, face === 'scream' ? 0.11 : 0.07, 0, 0, 7); c.fill(); c.stroke(); }
  else if (face === 'scared') { c.beginPath(); c.moveTo(0.2, 0.17); for (let i = 1; i <= 4; i++) c.lineTo(0.2 + i * 0.06, 0.17 + (i % 2 ? -0.03 : 0.03)); c.stroke(); }
  else if (face === 'eat') { const ch = Math.abs(Math.sin(t * 14)) * 0.05; c.beginPath(); c.ellipse(0.32, 0.17, 0.06, 0.02 + ch, 0, 0, 7); c.stroke(); c.fillStyle = 'rgba(230,110,120,0.4)'; c.beginPath(); c.arc(0.1, 0.06, 0.08, 0, 7); c.fill(); }
  // eye
  const blink = st.blink ?? ((t * 0.8 + (st.seed || 0)) % 2.7 < 0.09);
  const ex = 0.18, ey = -0.08, lk = (st.look || 0) * 0.03;
  c.fillStyle = EYE; c.strokeStyle = EYE; c.lineWidth = 0.035;
  if (st.glow) {
    const ga = c.globalAlpha; c.globalAlpha = 1;
    const g = c.createRadialGradient(ex, ey, 0.01, ex, ey, 0.17); g.addColorStop(0, 'rgba(255,240,140,0.7)'); g.addColorStop(1, 'rgba(255,220,90,0)');
    c.fillStyle = g; c.beginPath(); c.arc(ex, ey, 0.17, 0, 7); c.fill();
    const open = blink ? 0.15 : 1;
    c.fillStyle = '#fff6b0'; c.beginPath(); c.ellipse(ex, ey, 0.055, 0.065 * open, 0, 0, 7); c.fill();
    c.fillStyle = '#2a1a10'; c.beginPath(); c.ellipse(ex + 0.01, ey, 0.014, 0.045 * open, 0, 0, 7); c.fill();
    c.globalAlpha = ga;
  } else if (pose === 'dead') { c.beginPath(); c.moveTo(ex - 0.05, ey - 0.05); c.lineTo(ex + 0.05, ey + 0.05); c.moveTo(ex + 0.05, ey - 0.05); c.lineTo(ex - 0.05, ey + 0.05); c.stroke(); }
  else if (face === 'sleep' || face === 'happy' && pose === 'lounge' || pose === 'proud' || (blink && face !== 'shock' && face !== 'scream' && face !== 'scared')) { c.beginPath(); c.arc(ex, ey + 0.02, 0.055, Math.PI * 1.1, Math.PI * 1.9); c.stroke(); }
  else if (face === 'wink') { c.beginPath(); c.moveTo(ex - 0.05, ey); c.quadraticCurveTo(ex, ey - 0.04, ex + 0.05, ey); c.stroke(); }
  else if (face === 'shock' || face === 'scared' || face === 'scream') {
    c.fillStyle = '#fbf7ef'; c.strokeStyle = INK; c.beginPath(); c.ellipse(ex, ey, 0.085, 0.1, 0, 0, 7); c.fill(); c.stroke();
    c.fillStyle = EYE; c.beginPath(); c.arc(ex + 0.02 + lk, ey + 0.01, face === 'scared' ? 0.022 : 0.03, 0, 7); c.fill();
  } else if (face === 'smug') { c.beginPath(); c.ellipse(ex, ey + 0.01, 0.045, 0.05, 0, 0, Math.PI); c.fill(); c.beginPath(); c.moveTo(ex - 0.06, ey + 0.005); c.lineTo(ex + 0.06, ey - 0.01); c.stroke(); }
  else { c.beginPath(); c.ellipse(ex + lk, ey, 0.048, 0.062, 0, 0, 7); c.fill(); c.fillStyle = '#fff'; c.beginPath(); c.arc(ex + lk - 0.015, ey - 0.025, 0.016, 0, 7); c.fill(); }
  // brow for attitude
  c.strokeStyle = EYE; c.lineWidth = 0.03;
  if (face === 'smug') { c.beginPath(); c.moveTo(ex - 0.07, ey - 0.12); c.lineTo(ex + 0.07, ey - 0.1); c.stroke(); }
  if (face === 'scared') { c.beginPath(); c.moveTo(ex - 0.07, ey - 0.13); c.lineTo(ex + 0.06, ey - 0.17); c.stroke(); }
  c.strokeStyle = INK;
  // front ear
  c.fillStyle = FUR; c.lineWidth = lw; c.beginPath(); c.arc(0.06, -0.33, 0.2, 0, 7); c.fill(); c.stroke();
  c.fillStyle = PINK; c.beginPath(); c.arc(0.07, -0.31, 0.12, 0, 7); c.fill();
  c.restore();
  // --- front paws
  c.fillStyle = PINK; c.strokeStyle = INK; c.lineWidth = 0.04;
  if (moving) {
    for (const k of [0, 1]) { const px = bx + 0.48 + Math.sin(ph + k * Math.PI) * 0.16, py = by + bry - 0.02 + Math.min(0, Math.cos(ph + k * Math.PI)) * 0.06; c.beginPath(); c.ellipse(px, py, 0.08, 0.05, 0, 0, 7); c.fill(); c.stroke(); }
  } else if (upright) {
    const wave = st.wave || 0;
    // one paw on the chest (or holding food), the other may wave
    c.beginPath(); c.ellipse(bx + 0.5, by + 0.05, 0.08, 0.06, 0, 0, 7); c.fill(); c.stroke();
    if (pose === 'eat' || st.held) {
      c.save(); c.translate(bx + 0.58, by - 0.02); c.rotate(-0.4 - bodyAng);
      c.fillStyle = '#e0a84a'; c.lineWidth = 0.03; c.beginPath(); c.roundRect(-0.07, -0.25, 0.14, 0.42, 0.07); c.fill(); c.stroke();
      c.strokeStyle = '#9a6a2a'; c.lineWidth = 0.02; for (let i = 0; i < 3; i++) { c.beginPath(); c.moveTo(-0.04, -0.15 + i * 0.12); c.lineTo(0.04, -0.19 + i * 0.12); c.stroke(); }
      c.restore();
    }
    const wy = by - 0.05 - wave * 0.55, wxp = bx + 0.42 + wave * 0.15 + Math.sin(t * 14) * 0.05 * wave;
    c.fillStyle = PINK; c.strokeStyle = INK; c.lineWidth = 0.04;
    if (wave > 0.05) { c.lineWidth = 0.09; c.strokeStyle = INK; c.beginPath(); c.moveTo(bx + 0.4, by + 0.02); c.lineTo(wxp, wy); c.stroke(); c.lineWidth = 0.055; c.strokeStyle = FUR; c.stroke(); c.strokeStyle = INK; c.lineWidth = 0.04; }
    c.beginPath(); c.ellipse(wxp, wy, 0.08, 0.065, 0, 0, 7); c.fill(); c.stroke();
  } else if (lying) {
    if (pose === 'lounge') { for (const k of [0, 1]) { c.beginPath(); c.ellipse(bx + 0.62 + k * 0.08, by - 0.28 - k * 0.04, 0.08, 0.06, 0, 0, 7); c.fill(); c.stroke(); } }
    else { for (const k of [0, 1]) { c.beginPath(); c.ellipse(bx + 0.42 + k * 0.14, by + bry + 0.06, 0.07, 0.05, 0, 0, 7); c.fill(); c.stroke(); } }
  } else { for (const k of [0, 1]) { c.beginPath(); c.ellipse(bx + 0.5 + k * 0.1, by + bry - 0.02, 0.08, 0.05, 0, 0, 7); c.fill(); c.stroke(); } }
  c.restore(); // body frame
  c.restore();
}

// A single rat as a camera-facing card. size = card width in metres.
export function ratCard(size = 0.6) {
  return solid(new SpriteCard(size, size * 0.8, (c, W, H, st) => {
    c.save(); c.translate(W * 0.5, H * 0.86); const S = W / 4.2; c.scale(S * (st.flip ? -1 : 1), S);
    drawRat(c, st); c.restore();
  }, (() => { const pxW = Math.round(Math.min(1024, Math.max(384, size * 1100))); return { pxW, pxH: Math.round(pxW * 0.8) }; })()));
}

// A mother rat (stumpy) with babies that pop in and sprout tails
export function ratFamilyCard(w = 2.4) {
  return new SpriteCard(w, w * 0.55, (c, W, H, st) => {
    const t = st.t || 0;
    c.save(); c.translate(W * 0.3, H * 0.9); const S = W / 7; c.scale(S, S);
    drawRat(c, { t, pose: 'sit', face: st.momFace || 'happy', tail: 0, stump: true, seed: 3 });
    c.restore();
    const babies = st.babies || [];
    babies.forEach((b, i) => {
      const k = b.k ?? 1; if (k <= 0.01) return;
      c.save(); c.translate(W * (0.5 + i * 0.12), H * 0.92); const S2 = W / 15 * Math.min(1.15, k); c.scale(S2, S2 * (0.85 + 0.15 * Math.min(1, k)));
      drawRat(c, { t: t + i, pose: 'sit', face: b.face || 'happy', tail: b.tail ?? 0, seed: i + 5 });
      c.restore();
    });
  }, { pxW: 768, pxH: 422 });
}

// A river of small rats running across (for floods / swarms). dir: +1 right, -1 left
function solid(card) { card.mat.depthWrite = true; return card; }
export function ratSwarmCard(w = 6, h = 1.2, n = 18, seed = 1) {
  const R = []; let s = seed * 97;
  const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  for (let i = 0; i < n; i++) R.push({ x: rnd(), y: rnd(), sp: 0.7 + rnd() * 0.6, sz: 0.75 + rnd() * 0.4, ph: rnd() * 7 });
  return solid(new SpriteCard(w, h, (c, W, H, st) => {
    const t = st.t || 0, dir = st.dir ?? 1, dens = st.density ?? 1, speed = st.speed ?? 0.35;
    R.slice().sort((a, b) => a.y - b.y).forEach((r, i) => {
      if (i / n > dens) return;
      const x = ((r.x + t * speed * r.sp) % 1.2) - 0.1;
      const xx = dir > 0 ? x : 1 - x;
      c.save(); c.translate(xx * W, H * (0.45 + r.y * 0.5)); const S = H / 5.5 * r.sz; c.scale(S * dir, S);
      drawRat(c, { t: t + r.ph, pose: 'run', phase: t * 16 * r.sp + r.ph, face: st.face || 'happy', tail: st.tails === false ? 0 : 1, stump: st.tails === false, seed: i });
      c.restore();
    });
  }, { pxW: 1024, pxH: Math.round(1024 * h / w) }));
}

// Comic reaction marks: '!', '?', 'sweat', 'idea', 'zzz', 'coins', 'lines', 'anger', 'heart'
export function emoteCard(size = 0.6) {
  return new SpriteCard(size, size, (c, W, H, st) => {
    const k = st.k ?? 1, t = st.t || 0; if (k <= 0.01) return;
    c.save(); c.translate(W / 2, H / 2); c.scale(W / 2.2 * k, W / 2.2 * k); c.rotate(st.rot || 0);
    c.lineJoin = 'round'; c.lineCap = 'round'; c.strokeStyle = INK; c.lineWidth = 0.09;
    const type = st.type || '!';
    if (type === '!' || type === '?') {
      c.font = '900 1.6px Fredoka'; c.textAlign = 'center'; c.textBaseline = 'middle';
      c.lineWidth = 0.18; c.strokeText(type, 0, 0.05); c.fillStyle = type === '!' ? '#ff5a4a' : '#ffd23f'; c.fillText(type, 0, 0.05);
    } else if (type === 'sweat') {
      for (const [x, y, s] of [[-0.3, -0.2, 1], [0.35, 0.1, 0.7]]) { c.save(); c.translate(x, y + Math.sin(t * 6) * 0.04); c.scale(s, s); c.fillStyle = '#9fd3f5'; c.beginPath(); c.moveTo(0, -0.45); c.quadraticCurveTo(0.32, 0.05, 0, 0.25); c.quadraticCurveTo(-0.32, 0.05, 0, -0.45); c.fill(); c.stroke(); c.restore(); }
    } else if (type === 'idea') {
      c.fillStyle = '#ffe36a'; c.beginPath(); c.arc(0, -0.15, 0.5, 0, 7); c.fill(); c.stroke();
      c.fillStyle = '#b9b2a6'; c.fillRect(-0.22, 0.32, 0.44, 0.3); c.strokeRect(-0.22, 0.32, 0.44, 0.3);
      c.strokeStyle = '#ffb02a'; c.lineWidth = 0.08; for (let i = 0; i < 7; i++) { const a = -Math.PI / 2 + (i - 3) * 0.45; c.beginPath(); c.moveTo(Math.cos(a) * 0.68, -0.15 + Math.sin(a) * 0.68); c.lineTo(Math.cos(a) * 0.92, -0.15 + Math.sin(a) * 0.92); c.stroke(); }
    } else if (type === 'zzz') {
      c.font = '900 0.7px Fredoka'; c.fillStyle = '#e8e2ff'; c.lineWidth = 0.08;
      for (let i = 0; i < 3; i++) { const u = (t * 0.5 + i / 3) % 1; c.globalAlpha = Math.sin(u * Math.PI); c.strokeText('z', -0.4 + u * 0.8, 0.5 - u * 1.0); c.fillText('z', -0.4 + u * 0.8, 0.5 - u * 1.0); }
      c.globalAlpha = 1;
    } else if (type === 'coins') {
      for (let i = 0; i < 3; i++) { const a = t * 3 + i * 2.1, sq = Math.abs(Math.cos(a)); c.save(); c.translate(-0.5 + i * 0.5, Math.sin(t * 4 + i) * 0.1); c.fillStyle = '#f2c53d'; c.lineWidth = 0.06; c.beginPath(); c.ellipse(0, 0, 0.3 * Math.max(0.15, sq), 0.3, 0, 0, 7); c.fill(); c.stroke(); c.restore(); }
    } else if (type === 'lines') { // shock lines around a head
      c.lineWidth = 0.07; for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2 + 0.2; const r0 = 0.62 + (i % 2) * 0.1; c.beginPath(); c.moveTo(Math.cos(a) * r0, Math.sin(a) * r0); c.lineTo(Math.cos(a) * 0.98, Math.sin(a) * 0.98); c.stroke(); }
    } else if (type === 'anger') {
      c.strokeStyle = '#e8384a'; c.lineWidth = 0.14;
      for (let q = 0; q < 4; q++) { c.save(); c.rotate(q * Math.PI / 2); c.beginPath(); c.moveTo(0.12, 0.45); c.quadraticCurveTo(0.14, 0.14, 0.45, 0.12); c.stroke(); c.restore(); }
    } else if (type === 'heart') {
      c.fillStyle = '#ff6a8a'; c.beginPath(); c.moveTo(0, 0.5); c.bezierCurveTo(-0.9, -0.1, -0.4, -0.8, 0, -0.3); c.bezierCurveTo(0.4, -0.8, 0.9, -0.1, 0, 0.5); c.fill(); c.stroke();
    }
    c.restore();
  }, { pxW: 256, pxH: 256 });
}

// four-point sparkle
export function sparkleCard(size = 0.5) {
  return new SpriteCard(size, size, (c, W, H, s) => {
    const k = s.k ?? 1; if (k <= 0.01) return;
    c.save(); c.translate(W / 2, H / 2); c.rotate(s.rot || 0); c.scale(k * W / 2.4, k * W / 2.4);
    c.beginPath(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, r = i % 2 ? 0.22 : 1; c.lineTo(Math.cos(a) * r, Math.sin(a) * r); } c.closePath();
    c.fillStyle = s.color || '#fff6c8'; c.strokeStyle = INK; c.lineWidth = 0.08; c.fill(); c.stroke();
    c.restore();
  }, { pxW: 128, pxH: 128 });
}

// rising steam / warm air wisps
export function steamCard(w = 1.2, h = 1.6) {
  return new SpriteCard(w, h, (c, W, H, s) => {
    const t = s.t || 0, a = s.alpha ?? 0.6;
    c.lineCap = 'round';
    for (let k = 0; k < 3; k++) {
      const x0 = W * (0.25 + k * 0.25), rise = ((t * 0.35 + k * 0.33) % 1);
      c.globalAlpha = a * Math.sin(rise * Math.PI);
      c.strokeStyle = s.color || '#f4efe6'; c.lineWidth = W * 0.05;
      c.beginPath();
      for (let i = 0; i <= 20; i++) { const y = H * (0.95 - i / 20 * 0.75) - rise * H * 0.15, x = x0 + Math.sin(i * 0.5 + t * 2 + k) * W * 0.07; i ? c.lineTo(x, y) : c.moveTo(x, y); }
      c.stroke();
    }
    c.globalAlpha = 1;
  }, { pxW: 192, pxH: 256 });
}

// dust motes drifting in a sunbeam
export function motesCard(w = 3, h = 3, n = 26, seed = 2) {
  const M = []; let s = seed * 131; const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  for (let i = 0; i < n; i++) M.push([rnd(), rnd(), rnd() * 7, 0.5 + rnd()]);
  return new SpriteCard(w, h, (c, W, H, st) => {
    const t = st.t || 0;
    for (const [x, y, p, r] of M) {
      const xx = (x + Math.sin(t * 0.3 + p) * 0.05) * W, yy = ((y + t * 0.02 * r) % 1) * H;
      c.globalAlpha = 0.35 + 0.35 * Math.sin(t * 2 + p); c.fillStyle = '#fff2c8'; c.beginPath(); c.arc(xx, yy, W * 0.004 * r, 0, 7); c.fill();
    }
    c.globalAlpha = 1;
  }, { pxW: 256, pxH: 256 });
}

// ------------------------------------------------------------------------------------
// Printed matter (canvas textures on planes)
function tex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
function paper(x, w, h, base = '#efe4c8') {
  x.fillStyle = base; x.fillRect(0, 0, w, h);
  let sd = 12345; const rnd = () => { sd = (sd * 16807) % 2147483647; return sd / 2147483647; };
  for (let i = 0; i < 260; i++) { x.fillStyle = `rgba(120,90,40,${rnd() * 0.05})`; x.beginPath(); x.arc(rnd() * w, rnd() * h, 4 + rnd() * 30, 0, 7); x.fill(); }
  const g = x.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.3, w / 2, h / 2, Math.max(w, h) * 0.75); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(110,70,30,0.28)'); x.fillStyle = g; x.fillRect(0, 0, w, h);
}
function ratSilhouette(x, cx, cy, s, col = '#3a2342') {
  x.save(); x.translate(cx, cy); x.scale(s, s); x.fillStyle = col;
  x.beginPath(); x.ellipse(0, 0, 1, 0.6, 0, 0, 7); x.fill();
  x.beginPath(); x.moveTo(0.7, -0.4); x.quadraticCurveTo(1.6, -0.3, 1.75, 0.0); x.quadraticCurveTo(1.4, 0.3, 0.8, 0.3); x.fill();
  x.beginPath(); x.arc(0.75, -0.55, 0.28, 0, 7); x.fill();
  x.lineWidth = 0.14; x.strokeStyle = col; x.beginPath(); x.moveTo(-0.95, 0.1); x.bezierCurveTo(-1.8, 0.4, -2.0, -0.6, -2.6, -0.3); x.stroke();
  x.restore();
}
// "GUERRE AUX RATS!" (war on rats) proclamation
export function warPosterTex() {
  return tex(512, 720, (x, w, h) => {
    paper(x, w, h, '#f1e6c6');
    x.strokeStyle = '#3a2342'; x.lineWidth = 10; x.strokeRect(18, 18, w - 36, h - 36); x.lineWidth = 3; x.strokeRect(34, 34, w - 68, h - 68);
    x.fillStyle = '#3a2342'; x.textAlign = 'center';
    x.font = '400 40px "Abril Fatface"'; x.fillText('VILLE DE HANOI', w / 2, 100);
    x.font = '400 110px "Abril Fatface"'; x.fillStyle = '#c0302f'; x.fillText('GUERRE', w / 2, 230); x.fillText('AUX RATS!', w / 2, 340);
    ratSilhouette(x, w / 2 + 20, 480, 62);
    x.strokeStyle = '#c0302f'; x.lineWidth = 22; x.beginPath(); x.arc(w / 2, 480, 120, 0, 7); x.stroke(); x.beginPath(); x.moveTo(w / 2 - 85, 395); x.lineTo(w / 2 + 85, 565); x.stroke();
    x.fillStyle = '#3a2342'; x.font = '400 34px "Abril Fatface"'; x.fillText('ARRÊTÉ MUNICIPAL · 1902', w / 2, 660);
  });
}
// "1 CENT PAR RAT" bounty notice
export function bountyPosterTex() {
  return tex(512, 720, (x, w, h) => {
    paper(x, w, h, '#f4ead0');
    x.strokeStyle = '#3a2342'; x.lineWidth = 10; x.strokeRect(18, 18, w - 36, h - 36);
    x.fillStyle = '#3a2342'; x.textAlign = 'center';
    x.font = '400 64px "Abril Fatface"'; x.fillText('PRIME', w / 2, 110);
    x.font = '400 170px "Abril Fatface"'; x.fillStyle = '#c0302f'; x.fillText('1¢', w / 2, 290);
    x.font = '400 62px "Abril Fatface"'; x.fillStyle = '#3a2342'; x.fillText('PAR RAT', w / 2, 370);
    ratSilhouette(x, w / 2 + 30, 480, 50);
    x.font = '400 36px "Abril Fatface"'; x.fillText('Apportez la queue', w / 2, 600);
    x.font = '400 28px "Abril Fatface"'; x.fillText('Mairie de Hanoi', w / 2, 650);
  });
}
// "TAILS ONLY" counter sign
export function tailsOnlyTex() {
  return tex(512, 200, (x, w, h) => {
    x.fillStyle = '#2f5a46'; x.fillRect(0, 0, w, h); x.strokeStyle = '#e8d38a'; x.lineWidth = 8; x.strokeRect(10, 10, w - 20, h - 20);
    x.fillStyle = '#f4ead0'; x.textAlign = 'center'; x.font = '400 64px "Abril Fatface"'; x.fillText('QUEUES', w / 2, 88); x.font = '400 50px "Abril Fatface"'; x.fillText('SEULEMENT', w / 2, 160);
  });
}
// The colonial newspaper: plague headline with a map of spreading red blots
export function plagueNewsTex() {
  return tex(640, 860, (x, w, h) => {
    paper(x, w, h, '#ece2c6');
    x.fillStyle = '#2a2230'; x.textAlign = 'center';
    x.font = '400 50px Unifraktur'; x.fillText("L'Avenir du Tonkin", w / 2, 78);
    x.fillRect(30, 96, w - 60, 4); x.font = '400 20px "Abril Fatface"'; x.fillText('HANOI · JUIN 1902 · 5 CENTS', w / 2, 124); x.fillRect(30, 136, w - 60, 2);
    x.font = '400 120px "Abril Fatface"'; x.fillStyle = '#b0282a'; x.fillText('LA PESTE!', w / 2, 262);
    x.fillStyle = '#2a2230'; x.font = '400 30px "Abril Fatface"'; x.fillText('HONG KONG · CANTON · BOMBAY', w / 2, 310);
    // simple map panel
    x.fillStyle = '#d9cfae'; x.fillRect(60, 340, w - 120, 330); x.strokeStyle = '#2a2230'; x.lineWidth = 4; x.strokeRect(60, 340, w - 120, 330);
    x.fillStyle = '#b7c49a'; x.beginPath();
    x.moveTo(70, 360); x.lineTo(560, 352); x.lineTo(570, 430); x.lineTo(520, 470); x.lineTo(540, 520); x.lineTo(470, 560); x.lineTo(430, 640); x.lineTo(400, 600); x.lineTo(380, 520);
    x.lineTo(300, 540); x.lineTo(250, 620); x.lineTo(210, 560); x.lineTo(160, 520); x.lineTo(110, 540); x.lineTo(72, 500); x.closePath(); x.fill(); x.stroke();
    x.fillStyle = '#2a2230'; x.font = '400 18px "Abril Fatface"'; x.fillText('ASIE', 300, 420);
    x.fillStyle = '#b0282a'; for (const [px, py] of [[455, 515], [430, 500], [240, 560], [470, 470]]) { x.beginPath(); x.arc(px, py, 10, 0, 7); x.fill(); }
    x.beginPath(); x.arc(410, 545, 8, 0, 7); x.strokeStyle = '#2a2230'; x.lineWidth = 3; x.stroke(); x.fillStyle = '#2a2230'; x.fillText('Hanoi', 410, 578);
    x.fillStyle = 'rgba(42,34,48,0.55)'; for (let col = 0; col < 3; col++) for (let r = 0; r < 7; r++) x.fillRect(60 + col * 180, 700 + r * 20, 160, 7);
  });
}
// chalkboard with live-drawn text (redrawn each frame by the shot)
export function chalkboardCard(w = 2.4, h = 1.5, draw) {
  return new SpriteCard(w, h, (c, W, H, st) => {
    c.fillStyle = '#2d3f36'; c.fillRect(0, 0, W, H);
    for (let i = 0; i < 40; i++) { c.fillStyle = `rgba(255,255,255,${0.015 + (i % 5) * 0.004})`; c.beginPath(); c.ellipse((i * 137) % W, (i * 71) % H, 60, 20, i, 0, 7); c.fill(); }
    c.strokeStyle = '#8a5a34'; c.lineWidth = W * 0.03; c.strokeRect(0, 0, W, H);
    draw(c, W, H, st);
  }, { pxW: 1024, pxH: Math.round(1024 * h / w) });
}
