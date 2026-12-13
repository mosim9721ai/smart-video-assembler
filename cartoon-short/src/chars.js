// Flat 2D cartoon characters drawn with canvas 2D every frame and shown as
// camera-facing cards inside the 3D world. Original character designs.
// Units: "u" = one head height in canvas pixels. Origin = between the feet.
import * as THREE from 'three';

export const INK = '#3a2342';        // plum outline, never pure black
const EYE = '#2a1f33';
const SHADE = 'rgba(64,52,150,0.20)';
const HILITE = 'rgba(255,240,200,0.20)';

const EXPR = {
  neutral: { eyes: 'dot', brow: [0, 0], mouth: 'smile', ms: 0.25 },
  happy: { eyes: 'dot', brow: [-0.15, 0.06], mouth: 'grin', ms: 0.8 },
  laugh: { eyes: 'closed', brow: [-0.2, 0.08], mouth: 'open', ms: 1 },
  shocked: { eyes: 'wide', brow: [-0.3, 0.12], mouth: 'o', ms: 1 },
  disgust: { eyes: 'squint', brow: [0.35, -0.02], mouth: 'wavy', ms: 0.6, tint: 0.5 },
  sick: { eyes: 'squint', brow: [-0.3, 0.04], mouth: 'wavy', ms: 0.8, tint: 1 },
  worried: { eyes: 'dot', brow: [-0.4, 0.06], mouth: 'wavy', ms: 0.4, sweat: true },
  angry: { eyes: 'dot', brow: [0.45, -0.04], mouth: 'teeth', ms: 0.7 },
  smug: { eyes: 'half', brow: [0.1, 0.03], mouth: 'smirk', ms: 0.5 },
  sad: { eyes: 'dot', brow: [-0.45, 0.03], mouth: 'frown', ms: 0.5 },
  whistle: { eyes: 'dot', brow: [-0.1, 0.07], mouth: 'o', ms: 0.35, lookY: -1 },
  determined: { eyes: 'dot', brow: [0.3, -0.01], mouth: 'flat', ms: 0.5 },
  thinking: { eyes: 'dot', brow: [0.15, 0.05], mouth: 'flat', ms: 0.3, lookY: -1 },
  shout: { eyes: 'dot', brow: [0.3, 0.05], mouth: 'open', ms: 1 },
  innocent: { eyes: 'closed', brow: [-0.25, 0.08], mouth: 'smile', ms: 0.5 },
  scream: { eyes: 'wide', brow: [-0.35, 0.14], mouth: 'open', ms: 1.3 },
  proud: { eyes: 'closed', brow: [-0.1, 0.1], mouth: 'smirk', ms: 0.5, lookY: -1 },
  greedy: { eyes: 'coin', brow: [-0.2, 0.1], mouth: 'grin', ms: 0.9 },
  terrified: { eyes: 'wide', brow: [-0.45, 0.1], mouth: 'wavy', ms: 1, sweat: true },
};

function lerp(a, b, t) { return a + (b - a) * t; }

// Two-bone IK in canvas space; bendSign chooses elbow side.
function ik(sx, sy, tx, ty, l1, l2, bendSign) {
  let dx = tx - sx, dy = ty - sy;
  let d = Math.hypot(dx, dy);
  const maxd = (l1 + l2) * 0.999;
  if (d > maxd) { dx *= maxd / d; dy *= maxd / d; d = maxd; }
  d = Math.max(d, Math.abs(l1 - l2) + 1e-3);
  const phi = Math.atan2(dy, dx);
  const a = Math.acos(Math.min(1, Math.max(-1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))));
  const ex = sx + l1 * Math.cos(phi + bendSign * a), ey = sy + l1 * Math.sin(phi + bendSign * a);
  return [ex, ey, sx + dx, sy + dy];
}

export class CharacterPainter {
  constructor(spec) {
    this.s = Object.assign({
      skin: '#f6dcc2', coat: '#2e4a7a', pants: '#3b3346', shirt: '#f4efe6', shoes: '#3a2a2a',
      hat: null, hatColor: '#2b2533', hair: 'short', hairColor: '#5a3a2a', kid: false,
      dress: null, waistcoat: null, tie: '#8a2333', facial: {}, width: 1, nose: true, coatTails: true,
      apron: null, cap: null, collar: true,
    }, spec);
  }

  // P: pose. light: -1 (light from left) .. 1 (from right)
  draw(ctx, W, H, P = {}) {
    const s = this.s;
    const u = P.u || H / 5.0;
    const kid = s.kid;
    const headS = kid ? 1.12 : 1.0;           // relative head size
    const bodyS = kid ? 0.62 : 1.0;           // relative body length
    ctx.save();
    ctx.clearRect(0, 0, W, H);
    ctx.translate(W / 2, H - 0.1 * u);
    if (P.flip) ctx.scale(-1, 1);
    ctx.scale(u, u);
    ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    const E = Object.assign({}, EXPR[P.expr || 'neutral']);
    const light = P.light ?? -0.6;
    const t = P.t || 0;
    // --- walk / run / idle ----------------------------------------------------
    let bob = 0, legA = [0.06, -0.06], knee = [0, 0], armSwing = 0, lean = P.lean || 0;
    if (P.walk != null) {
      const ph = P.walk, amp = P.run ? 0.55 : 0.32;
      legA = [Math.sin(ph) * amp, -Math.sin(ph) * amp];
      knee = [Math.max(0, Math.sin(ph + 1.2)) * (P.run ? 0.9 : 0.5), Math.max(0, -Math.sin(ph + 1.2)) * (P.run ? 0.9 : 0.5)];
      bob = -Math.abs(Math.cos(ph)) * (P.run ? 0.09 : 0.05);
      armSwing = Math.sin(ph) * (P.run ? 0.9 : 0.35);
    } else if (!P.noIdle) {
      // idle life: breathing + slow weight shift (micro-animation keeps a still character alive)
      const sd = P.seed || 0;
      bob = Math.sin(t * 2.3 + sd) * 0.018;
      lean += Math.sin(t * 0.85 + sd * 1.7) * 0.022 + Math.sin(t * 1.9 + sd) * 0.008;
    }
    if (P.squash) bob += P.squash;
    const hipY = -1.25 * bodyS, shY = -2.33 * bodyS + (kid ? 0.15 : 0);
    const torsoTop = -2.45 * bodyS + (kid ? 0.12 : 0);
    const W2 = s.width;
    ctx.translate(0, bob);
    ctx.rotate(lean);
    // --- legs (or dress) -----------------------------------------------------
    const legW = 0.085;
    const drawLimb = (pts, col, w) => {
      ctx.strokeStyle = INK; ctx.lineWidth = w + 0.06;
      ctx.beginPath(); ctx.moveTo(pts[0], pts[1]); for (let i = 2; i < pts.length; i += 2) ctx.lineTo(pts[i], pts[i + 1]); ctx.stroke();
      ctx.strokeStyle = col; ctx.lineWidth = w;
      ctx.beginPath(); ctx.moveTo(pts[0], pts[1]); for (let i = 2; i < pts.length; i += 2) ctx.lineTo(pts[i], pts[i + 1]); ctx.stroke();
    };
    const legLen = -hipY - bob;
    const feet = [];
    if (!s.dress) {
      for (let i = 0; i < 2; i++) {
        const side = i === 0 ? -1 : 1;
        const hx = side * 0.13 * W2, hy = hipY + 0.05;
        const a = legA[i];
        const l1 = legLen * 0.5, l2 = legLen * 0.52;
        const kx = hx + Math.sin(a) * l1 + side * knee[i] * 0.05, ky = hy + Math.cos(a) * l1 * (1 - knee[i] * 0.12);
        const fx = kx + Math.sin(a - knee[i] * 0.5 * Math.sign(a || 1)) * l2 * 0.98 + side * 0.03, fy = Math.min(-0.02 - knee[i] * 0.12, ky + l2);
        drawLimb([hx, hy, kx, ky, fx, fy], s.pants, legW);
        if (s.rolled) { const rx = kx + (fx - kx) * 0.45, ry = ky + (fy - ky) * 0.45; drawLimb([rx, ry, fx, fy], s.skin, legW * 0.8); ctx.strokeStyle = INK; ctx.lineWidth = 0.02; ctx.beginPath(); ctx.moveTo(rx - 0.06, ry); ctx.lineTo(rx + 0.06, ry); ctx.stroke(); }
        feet.push([fx, fy, side]);
      }
      if (s.tunic) { // long front panel of a tunic (ao dai style) hanging to the knees, slit at the sides
        const tp = new Path2D(); const tw0 = 0.3 * W2, tw1 = 0.36 * W2, ty1 = hipY + 0.62;
        tp.moveTo(-tw0, hipY - 0.1); tp.lineTo(tw0, hipY - 0.1); tp.lineTo(tw1 + legA[1] * 0.12, ty1); tp.quadraticCurveTo(0, ty1 + 0.05, -tw1 + legA[0] * 0.12, ty1); tp.closePath();
        this.fillPart(ctx, tp, s.tunic, light, true); ctx.strokeStyle = INK; ctx.lineWidth = 0.03; ctx.stroke(tp);
      }
    } else {
      feet.push([-0.13, -0.02, -1], [0.13, -0.02, 1]);
    }
    for (const [fx, fy, side] of feet) { // shoes
      ctx.fillStyle = INK; ctx.beginPath(); ctx.ellipse(fx + side * 0.06 + 0.005, fy + 0.012, 0.135, 0.075, side * 0.12, 0, 7); ctx.fill();
      ctx.fillStyle = s.shoes; ctx.beginPath(); ctx.ellipse(fx + side * 0.06, fy, 0.11, 0.055, side * 0.12, 0, 7); ctx.fill();
      ctx.fillStyle = 'rgba(255,255,255,0.22)'; ctx.beginPath(); ctx.ellipse(fx + side * 0.06 - 0.03, fy - 0.022, 0.04, 0.015, 0, 0, 7); ctx.fill();
    }
    // --- torso -----------------------------------------------------------------
    const tw = 0.29 * W2, bw = 0.37 * W2;
    const torso = new Path2D();
    if (s.dress) {
      // fitted bodice + bell skirt to the ground
      torso.moveTo(-tw * 0.85, torsoTop + 0.12);
      torso.quadraticCurveTo(-tw * 0.9, torsoTop - 0.02, 0, torsoTop - 0.02);
      torso.quadraticCurveTo(tw * 0.9, torsoTop - 0.02, tw * 0.85, torsoTop + 0.12);
      torso.lineTo(tw * 0.62, hipY - 0.1);
      torso.quadraticCurveTo(bw * 1.5, -0.5, bw * 1.75, -0.04);
      torso.quadraticCurveTo(0, 0.06, -bw * 1.75, -0.04);
      torso.quadraticCurveTo(-bw * 1.5, -0.5, -tw * 0.62, hipY - 0.1);
      torso.closePath();
    } else {
      torso.moveTo(-tw, torsoTop + 0.14);
      torso.bezierCurveTo(-tw, torsoTop - 0.04, tw, torsoTop - 0.04, tw, torsoTop + 0.14);
      torso.bezierCurveTo(bw * 1.02, hipY - 0.55, bw * 1.08, hipY - 0.05, bw * 0.8, hipY + 0.06);
      torso.quadraticCurveTo(0, hipY + 0.2, -bw * 0.8, hipY + 0.06);
      torso.bezierCurveTo(-bw * 1.08, hipY - 0.05, -bw * 1.02, hipY - 0.55, -tw, torsoTop + 0.14);
      torso.closePath();
    }
    // frock-coat tails behind
    if (s.coatTails && !s.dress && !kid) {
      const tails = new Path2D();
      tails.moveTo(-bw * 0.95, hipY - 0.2); tails.lineTo(-bw * 1.05, hipY + 0.42); tails.quadraticCurveTo(-bw * 0.5, hipY + 0.5, -0.03, hipY + 0.2);
      tails.lineTo(0.03, hipY + 0.2); tails.quadraticCurveTo(bw * 0.5, hipY + 0.5, bw * 1.05, hipY + 0.42); tails.lineTo(bw * 0.95, hipY - 0.2); tails.closePath();
      this.fillPart(ctx, tails, shadeColor(s.coat, -0.12), light);
    }
    this.fillPart(ctx, torso, s.dress || s.coat, light, true);
    // clothing details clipped to torso
    ctx.save(); ctx.clip(torso);
    if (!s.dress) {
      if (s.mandarin && !P.back) {
        ctx.strokeStyle = INK; ctx.lineWidth = 0.022;
        ctx.beginPath(); ctx.moveTo(0, torsoTop + 0.02); ctx.quadraticCurveTo(0.16 * W2, torsoTop + 0.12, 0.2 * W2, torsoTop + 0.36); ctx.stroke();
        ctx.fillStyle = s.mandarin === true ? shadeColor(s.coat, 0.3) : s.mandarin;
        for (let k = 0; k < 4; k++) { const u2 = k / 3; ctx.beginPath(); ctx.arc(0.02 + u2 * 0.17 * W2, torsoTop + 0.05 + u2 * u2 * 0.3, 0.02, 0, 7); ctx.fill(); }
      }
      if (s.sash && !P.back) { ctx.fillStyle = s.sash; ctx.fillRect(-0.5, hipY - 0.16, 1, 0.1); ctx.strokeStyle = INK; ctx.lineWidth = 0.018; ctx.strokeRect(-0.5, hipY - 0.16, 1, 0.1); }
      if (s.waistcoat && !P.back) {
        ctx.fillStyle = s.waistcoat;
        ctx.beginPath(); ctx.moveTo(-0.13 * W2, torsoTop); ctx.lineTo(0.13 * W2, torsoTop); ctx.lineTo(0.14 * W2, hipY - 0.05); ctx.lineTo(0, hipY + 0.04); ctx.lineTo(-0.14 * W2, hipY - 0.05); ctx.closePath(); ctx.fill();
        ctx.strokeStyle = INK; ctx.lineWidth = 0.022; ctx.stroke();
        ctx.fillStyle = '#e8d38a';
        for (let k = 0; k < 3; k++) { ctx.beginPath(); ctx.arc(0, torsoTop + 0.42 + k * 0.17, 0.018, 0, 7); ctx.fill(); }
      }
      if (s.collar && !P.back) { // shirt V + cravat
        ctx.fillStyle = s.shirt;
        ctx.beginPath(); ctx.moveTo(-0.11, torsoTop - 0.05); ctx.lineTo(0.11, torsoTop - 0.05); ctx.lineTo(0, torsoTop + 0.32); ctx.closePath(); ctx.fill();
        if (s.tie) {
          ctx.fillStyle = s.tie; ctx.beginPath(); ctx.moveTo(-0.07, torsoTop + 0.02); ctx.lineTo(0.07, torsoTop + 0.02); ctx.lineTo(0.03, torsoTop + 0.1); ctx.lineTo(0, torsoTop + 0.26); ctx.lineTo(-0.03, torsoTop + 0.1); ctx.closePath(); ctx.fill();
          ctx.strokeStyle = INK; ctx.lineWidth = 0.018; ctx.stroke();
        }
        // lapels
        ctx.strokeStyle = INK; ctx.lineWidth = 0.022;
        ctx.beginPath(); ctx.moveTo(-0.16 * W2, torsoTop); ctx.lineTo(-0.02, torsoTop + 0.48); ctx.moveTo(0.16 * W2, torsoTop); ctx.lineTo(0.02, torsoTop + 0.48); ctx.stroke();
      }
      if (s.apron) {
        ctx.fillStyle = s.apron; ctx.fillRect(-0.24 * W2, torsoTop + 0.35, 0.48 * W2, 1.2);
        ctx.strokeStyle = INK; ctx.lineWidth = 0.02; ctx.strokeRect(-0.24 * W2, torsoTop + 0.35, 0.48 * W2, 1.2);
      }
      if (s.suspenders) {
        ctx.strokeStyle = s.suspenders; ctx.lineWidth = 0.05;
        ctx.beginPath(); ctx.moveTo(-0.14, torsoTop); ctx.lineTo(-0.12, hipY + 0.1); ctx.moveTo(0.14, torsoTop); ctx.lineTo(0.12, hipY + 0.1); ctx.stroke();
      }
      if (s.stripes) {
        ctx.strokeStyle = s.stripes; ctx.lineWidth = 0.05;
        for (let yy = torsoTop + 0.1; yy < hipY + 0.2; yy += 0.16) { ctx.beginPath(); ctx.moveTo(-0.5, yy); ctx.lineTo(0.5, yy); ctx.stroke(); }
      }
    } else {
      ctx.fillStyle = shadeColor(s.dress, 0.18);
      ctx.fillRect(-0.5, torsoTop + 0.62, 1, 0.06);
      if (s.apron) { ctx.fillStyle = s.apron; ctx.fillRect(-0.22, hipY - 0.1, 0.44, 1.3); }
    }
    ctx.restore();
    ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.stroke(torso);
    if (s.mandarin && !s.dress) { const cb = new Path2D(); cb.roundRect(-0.13, torsoTop - 0.1, 0.26, 0.12, 0.03); this.fillPart(ctx, cb, s.coat, light); ctx.strokeStyle = INK; ctx.lineWidth = 0.025; ctx.stroke(cb); }
    // --- head ------------------------------------------------------------------
    const hs = headS;
    const hcx = (P.headX || 0), hcy = torsoTop - 0.5 * hs + 0.02 + (P.headY || 0);
    const tilt = (P.tilt || 0) + (P.walk == null && !P.noIdle ? Math.sin(t * 1.25 + (P.seed || 0) * 2.3) * 0.035 : Math.sin(P.walk || 0) * 0.04);
    ctx.save();
    ctx.translate(hcx, hcy + 0.5 * hs); ctx.rotate(tilt); ctx.translate(0, -0.5 * hs);
    ctx.scale(hs, hs);
    const a = 0.47, b = 0.5;
    const head = new Path2D();
    for (let i = 0; i <= 48; i++) {
      const th = (i / 48) * Math.PI * 2;
      const c = Math.cos(th), sn = Math.sin(th);
      const n = 2.35;
      let x = a * Math.sign(c) * Math.pow(Math.abs(c), 2 / n);
      let y = b * Math.sign(sn) * Math.pow(Math.abs(sn), 2 / n);
      x *= 1 + (y < 0 ? 0.03 : -0.01) + (x > 0 ? 0.015 : 0); // fuller crown, slight asymmetry
      if (i === 0) head.moveTo(x, y); else head.lineTo(x, y);
    }
    head.closePath();
    // ears
    for (const sd of [-1, 1]) {
      const ear = new Path2D(); ear.ellipse(sd * a * 0.98, 0.02, 0.075, 0.1, 0, 0, 7);
      this.fillPart(ctx, ear, s.skin, light);
      ctx.strokeStyle = INK; ctx.lineWidth = 0.032; ctx.stroke(ear);
    }
    const tint = Math.max(P.tint || 0, E.tint ? E.tint * (P.tintAmt ?? 1) : 0);
    const skin = tint > 0 ? mixColor(s.skin, '#b9d77a', Math.min(1, tint) * 0.7) : s.skin;
    // hair back layer (long hair / bun)
    if (s.hair === 'long') {
      const lh = new Path2D(); lh.moveTo(-0.5, -0.2); lh.quadraticCurveTo(-0.56, 0.5, -0.4, 0.95); lh.lineTo(0.4, 0.95); lh.quadraticCurveTo(0.56, 0.5, 0.5, -0.2); lh.closePath();
      this.fillPart(ctx, lh, s.hairColor, light); ctx.strokeStyle = INK; ctx.lineWidth = 0.03; ctx.stroke(lh);
    }
    if (s.hair === 'bun') {
      const bun = new Path2D(); bun.ellipse(0, -0.48, 0.17, 0.13, 0, 0, 7);
      this.fillPart(ctx, bun, s.hairColor, light); ctx.strokeStyle = INK; ctx.lineWidth = 0.03; ctx.stroke(bun);
    }
    this.fillPart(ctx, head, skin, light, true);
    ctx.save(); ctx.clip(head);
    // hair
    if (P.back) { ctx.fillStyle = s.hair === 'bald' ? shadeColor(s.skin, -0.05) : s.hairColor; ctx.fillRect(-1, -1, 2, s.hair === 'bun' || s.dress ? 1.6 : 1.25); }
    else this.drawHair(ctx, s, a, b);
    // sideburns / beard
    const F = s.facial || {};
    ctx.fillStyle = s.hairColor;
    if (F.mutton) {
      for (const sd of [-1, 1]) {
        ctx.beginPath(); ctx.moveTo(sd * a, -0.15); ctx.quadraticCurveTo(sd * (a - 0.2), 0.15, sd * (a - 0.18), 0.36);
        ctx.quadraticCurveTo(sd * (a - 0.02), 0.3, sd * a * 1.05, 0.05); ctx.closePath(); ctx.fill();
      }
    }
    if (F.beard) {
      ctx.beginPath(); ctx.moveTo(-a, 0.0); ctx.quadraticCurveTo(-a * 0.7, 0.42, 0, 0.56); ctx.quadraticCurveTo(a * 0.7, 0.42, a, 0.0);
      ctx.quadraticCurveTo(a * 0.55, 0.3, 0, 0.32); ctx.quadraticCurveTo(-a * 0.55, 0.3, -a, 0.0); ctx.fill();
    }
    if (tint > 0.3) { ctx.fillStyle = `rgba(120,170,60,${(tint - 0.3) * 0.25})`; ctx.fillRect(-1, 0.05, 2, 1); }
    // hat brim shadow on forehead
    if (s.hat === 'top' || s.hat === 'bowler' || s.hat === 'cap') { ctx.fillStyle = 'rgba(60,40,110,0.16)'; ctx.fillRect(-1, -0.52, 2, 0.2); }
    ctx.restore();
    ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.stroke(head);
    // face ---------------------------------------------------------------------
    if (!P.back) {
    const lx = (P.look || 0) * 0.11, ly = ((P.lookY ?? E.lookY ?? 0)) * 0.05;
    const blink = P.blink != null ? P.blink : blinkAt(t, P.seed || 0);
    const eyeY = -0.02 + ly, eyeDX = 0.15;
    const brow = P.brow || E.brow;
    // brows
    ctx.strokeStyle = s.browColor || darken(s.hairColor); ctx.lineWidth = 0.045;
    for (const sd of [-1, 1]) {
      const bx = sd * eyeDX + lx, by = eyeY - 0.15 - brow[1];
      const ang = brow[0] * sd; // positive = angry (inner down)
      ctx.beginPath();
      ctx.moveTo(bx - 0.07 * Math.cos(ang), by - 0.07 * Math.sin(ang) * -1);
      ctx.lineTo(bx + 0.07 * Math.cos(ang), by + 0.07 * Math.sin(ang) * -1);
      ctx.stroke();
    }
    // eyes
    ctx.fillStyle = EYE; ctx.strokeStyle = EYE;
    const eyes = blink ? 'closedLine' : (P.eyes || E.eyes);
    for (const sd of [-1, 1]) {
      const ex = sd * eyeDX + lx, ey = eyeY;
      ctx.lineWidth = 0.035;
      if (eyes === 'dot') { ctx.beginPath(); ctx.ellipse(ex, ey, 0.042, 0.062, 0, 0, 7); ctx.fill(); }
      else if (eyes === 'wide') { ctx.fillStyle = '#fbf7ef'; ctx.beginPath(); ctx.ellipse(ex, ey, 0.085, 0.1, 0, 0, 7); ctx.fill(); ctx.stroke(); ctx.fillStyle = EYE; ctx.beginPath(); ctx.arc(ex + lx * 0.2, ey + 0.01, 0.032, 0, 7); ctx.fill(); }
      else if (eyes === 'closed') { ctx.beginPath(); ctx.arc(ex, ey + 0.03, 0.05, Math.PI * 1.1, Math.PI * 1.9); ctx.stroke(); }
      else if (eyes === 'closedLine') { ctx.beginPath(); ctx.moveTo(ex - 0.045, ey); ctx.lineTo(ex + 0.045, ey); ctx.stroke(); }
      else if (eyes === 'squint') { ctx.beginPath(); ctx.moveTo(ex - sd * 0.05, ey - 0.04); ctx.lineTo(ex + sd * 0.04, ey); ctx.lineTo(ex - sd * 0.05, ey + 0.04); ctx.stroke(); }
      else if (eyes === 'half') { ctx.beginPath(); ctx.ellipse(ex, ey + 0.01, 0.045, 0.045, 0, 0, Math.PI); ctx.fill(); ctx.beginPath(); ctx.moveTo(ex - 0.06, ey + 0.005); ctx.lineTo(ex + 0.06, ey + 0.005); ctx.stroke(); }
      else if (eyes === 'coin') { ctx.fillStyle = '#f2c53d'; ctx.beginPath(); ctx.arc(ex, ey, 0.075, 0, 7); ctx.fill(); ctx.stroke(); ctx.lineWidth = 0.02; ctx.beginPath(); ctx.arc(ex, ey, 0.045, 0, 7); ctx.stroke(); ctx.fillStyle = 'rgba(255,255,255,0.7)'; ctx.beginPath(); ctx.arc(ex - 0.025, ey - 0.03, 0.017, 0, 7); ctx.fill(); ctx.fillStyle = EYE; }
      else if (eyes === 'x') { ctx.beginPath(); ctx.moveTo(ex - 0.04, ey - 0.04); ctx.lineTo(ex + 0.04, ey + 0.04); ctx.moveTo(ex + 0.04, ey - 0.04); ctx.lineTo(ex - 0.04, ey + 0.04); ctx.stroke(); }
    }
    // nose
    if (s.nose) {
      ctx.strokeStyle = shadeColor(skin, -0.35); ctx.lineWidth = 0.028;
      ctx.beginPath(); ctx.arc(lx * 1.3 + 0.01, 0.1 + ly * 0.5, 0.04, -Math.PI * 0.3, Math.PI * 0.6); ctx.stroke();
    }
    if (P.peg) { // wooden clothes peg clamped on the nose
      ctx.save(); ctx.translate(lx * 1.3 + 0.03, 0.08 + ly * 0.5); ctx.rotate(-0.5);
      ctx.fillStyle = '#d9b27a'; ctx.strokeStyle = INK; ctx.lineWidth = 0.022;
      for (const sd of [-1, 1]) { ctx.beginPath(); ctx.roundRect(-0.03 + sd * 0.025, -0.2, 0.05, 0.3, 0.02); ctx.fill(); ctx.stroke(); }
      ctx.fillStyle = '#9aa3ad'; ctx.beginPath(); ctx.arc(0, -0.02, 0.035, 0, 7); ctx.fill(); ctx.stroke();
      ctx.restore();
    }
    // mustache under nose
    if (F.mustache) this.drawMustache(ctx, F.mustache, lx * 1.2, 0.17 + ly * 0.5, s.hairColor);
    // mouth
    const mopen = P.mouth != null ? P.mouth : E.ms;
    this.drawMouth(ctx, P.mouthType || E.mouth, lx * 1.15, 0.27 + ly * 0.4 + (F.mustache ? 0.03 : 0), mopen, skin);
    if (F.goatee) {
      ctx.fillStyle = s.hairColor; ctx.beginPath(); ctx.moveTo(lx - 0.06, 0.4); ctx.quadraticCurveTo(lx, 0.6, lx + 0.06, 0.4); ctx.quadraticCurveTo(lx, 0.44, lx - 0.06, 0.4); ctx.fill();
    }
    }
    if (!P.back && (E.sweat || P.sweat)) {
      ctx.fillStyle = '#9fd3f5'; ctx.strokeStyle = INK; ctx.lineWidth = 0.02;
      ctx.beginPath(); ctx.moveTo(0.36, -0.28); ctx.quadraticCurveTo(0.43, -0.12, 0.36, -0.08); ctx.quadraticCurveTo(0.29, -0.12, 0.36, -0.28); ctx.fill(); ctx.stroke();
    }
    // hat on top
    this.drawHat(ctx, s, light);
    ctx.restore(); // head transform
    // --- arms --------------------------------------------------------------------
    const l1 = 0.5 * (kid ? 0.75 : 1), l2 = 0.47 * (kid ? 0.75 : 1);
    const arms = [P.armL, P.armR];
    for (let i = 0; i < 2; i++) {
      const side = i === 0 ? -1 : 1;
      const sx = side * (tw * 0.92), sy = shY + 0.06;
      let A = arms[i];
      let ex, ey, hx, hy, tx, ty;
      if (A && A.to) {
        // target in head-relative coords: [x, y] with y relative to head center
        tx = A.to[0]; ty = A.to[1];
        if (A.rel === 'head') { tx = hcx + tx * hs; ty = hcy + ty * hs; }
      } else {
        const swing = armSwing * (i === 0 ? 1 : -1);
        const idleSw = P.walk == null && !P.noIdle ? Math.sin(t * 1.6 + (P.seed || 0) + i * 2.1) * 0.05 : 0;
        const a1 = (A ? A.a1 : 0.18) + swing * 0.5 + idleSw, a2 = (A ? A.a2 : 0.15) + swing * 0.25;
        const fx = sx + side * Math.sin(a1) * l1, fy = sy + Math.cos(a1) * l1;
        tx = fx + side * Math.sin(a1 + a2) * l2; ty = fy + Math.cos(a1 + a2) * l2;
      }
      // spring-smoothed hand: poses ease in with a little overshoot instead of snapping
      const sm = P._sm;
      if (sm) {
        let st = sm.arms[i];
        const dt = P._dt || 0;
        if (!st || dt <= 0 || dt > 0.2) st = sm.arms[i] = { x: tx, y: ty, vx: 0, vy: 0 };
        else {
          const w = A && A.stiff ? A.stiff : 15, z = 0.58, n = Math.ceil(dt / (1 / 120)), h = dt / n;
          for (let k = 0; k < n; k++) {
            st.vx += (w * w * (tx - st.x) - 2 * z * w * st.vx) * h; st.vy += (w * w * (ty - st.y) - 2 * z * w * st.vy) * h;
            st.x += st.vx * h; st.y += st.vy * h;
          }
        }
        tx = st.x; ty = st.y;
      }
      const b0 = side > 0 ? -1 : 1;
      [ex, ey, hx, hy] = ik(sx, sy, tx, ty, l1, l2, b0);
      // raised hands: swing the elbow outward (opt-in per pose, or per arm with flip)
      // hand raised on its own side of the body -> elbow out, not crossed in front of the chest
      const above = Math.min(1, Math.max(0, (sy - ty + 0.05) / 0.3)), own = Math.min(1, Math.max(0, (side * tx + 0.02) / 0.12));
      const out = A && A.flip != null ? (A.flip ? 1 : 0) : P.elbowsOut !== false ? above * own : 0;
      if (out > 0) { const e2 = ik(sx, sy, tx, ty, l1, l2, -b0); const k = out * out * (3 - 2 * out); ex += (e2[0] - ex) * k; ey += (e2[1] - ey) * k; }
      if (A && A.bend) { ex += side * A.bend * 0.1; }
      drawLimb([sx, sy, ex, ey, hx, hy], s.sleeve || s.coat, 0.09);
      const prop = P.props && P.props[i];
      if (prop) this.drawProp(ctx, prop, hx, hy, side, t);
      // hand
      ctx.fillStyle = INK; ctx.beginPath(); ctx.arc(hx + 0.004, hy + 0.01, 0.085, 0, 7); ctx.fill();
      ctx.fillStyle = s.glove || skin; ctx.beginPath(); ctx.arc(hx, hy, 0.065, 0, 7); ctx.fill();
      if (prop && prop.front) this.drawProp(ctx, prop, hx, hy, side, t, true);
    }
    ctx.restore();
  }

  fillPart(ctx, path, color, light, shade = false) {
    // bottom-weighted outline: an offset ink silhouette under the fill
    ctx.save(); ctx.translate(0.006, 0.024); ctx.fillStyle = INK; ctx.fill(path); ctx.restore();
    ctx.fillStyle = color; ctx.fill(path);
    if (shade) {
      // crescent shading: the part minus a copy of itself shifted toward the light
      ctx.save(); ctx.clip(path);
      const sh = new Path2D(); sh.rect(-6, -6, 12, 12);
      sh.addPath(path, new DOMMatrix().translate(light * 0.13, -0.05));
      ctx.fillStyle = SHADE; ctx.fill(sh, 'evenodd');
      const hl = new Path2D(); hl.rect(-6, -6, 12, 12);
      hl.addPath(path, new DOMMatrix().translate(-light * 0.06, 0.03));
      ctx.fillStyle = HILITE; ctx.fill(hl, 'evenodd');
      ctx.restore();
    }
  }

  drawHair(ctx, s, a, b) {
    const c = s.hairColor;
    ctx.fillStyle = c;
    switch (s.hair) {
      case 'short':
        ctx.beginPath(); ctx.moveTo(-a * 1.1, -0.05); ctx.quadraticCurveTo(-a * 1.05, -0.62, 0.05, -0.56);
        ctx.quadraticCurveTo(a * 1.1, -0.6, a * 1.1, -0.05); ctx.lineTo(a * 0.92, -0.12); ctx.quadraticCurveTo(a * 0.6, -0.34, 0.1, -0.33);
        ctx.quadraticCurveTo(-a * 0.55, -0.36, -a * 0.92, -0.1); ctx.closePath(); ctx.fill(); break;
      case 'side': // side parting
        ctx.beginPath(); ctx.moveTo(-a * 1.1, 0.0); ctx.quadraticCurveTo(-a * 1.1, -0.6, -0.1, -0.56);
        ctx.quadraticCurveTo(a * 1.1, -0.62, a * 1.12, 0.0); ctx.lineTo(a * 0.95, -0.08); ctx.quadraticCurveTo(a * 0.4, -0.42, -0.12, -0.28);
        ctx.lineTo(-a * 0.85, -0.06); ctx.closePath(); ctx.fill(); break;
      case 'curly': { // dark ringlets + a single forelock curl
        for (let i = 0; i < 9; i++) {
          const th = Math.PI * (1.0 + i / 8);
          ctx.beginPath(); ctx.arc(Math.cos(th) * a * 0.95, Math.sin(th) * b * 0.82 - 0.06, 0.13, 0, 7); ctx.fill();
        }
        ctx.beginPath(); ctx.ellipse(0, -0.42, a * 0.9, 0.16, 0, 0, 7); ctx.fill();
        ctx.strokeStyle = c; ctx.lineWidth = 0.05;
        ctx.beginPath(); ctx.arc(0.02, -0.22, 0.06, -Math.PI * 0.6, Math.PI * 1.1); ctx.stroke();
        break;
      }
      case 'bald': // fringe at the sides only
        for (const sd of [-1, 1]) { ctx.beginPath(); ctx.ellipse(sd * a * 0.95, -0.08, 0.12, 0.2, 0, 0, 7); ctx.fill(); }
        break;
      case 'messy':
        ctx.beginPath(); ctx.moveTo(-a * 1.1, -0.02);
        for (let i = 0; i <= 8; i++) { const x = -a * 1.1 + (i / 8) * a * 2.2; ctx.lineTo(x, -0.5 - (i % 2) * 0.1 - Math.sin(i) * 0.03); }
        ctx.lineTo(a * 1.1, -0.02); ctx.lineTo(a * 0.9, -0.2); ctx.lineTo(0.2, -0.3); ctx.lineTo(0, -0.22); ctx.lineTo(-0.25, -0.32); ctx.lineTo(-a * 0.9, -0.2); ctx.closePath(); ctx.fill(); break;
      case 'long': // centre parting, hair framing the face
        ctx.beginPath(); ctx.moveTo(-a * 1.12, 0.3); ctx.quadraticCurveTo(-a * 1.15, -0.62, 0, -0.56); ctx.quadraticCurveTo(a * 1.15, -0.62, a * 1.12, 0.3);
        ctx.lineTo(a * 0.86, 0.25); ctx.quadraticCurveTo(a * 0.8, -0.3, 0.02, -0.36); ctx.quadraticCurveTo(-a * 0.8, -0.3, -a * 0.86, 0.25); ctx.closePath(); ctx.fill(); break;
      case 'bun':
        ctx.beginPath(); ctx.moveTo(-a * 1.1, 0.05); ctx.quadraticCurveTo(-a * 1.1, -0.6, 0, -0.55);
        ctx.quadraticCurveTo(a * 1.1, -0.6, a * 1.1, 0.05); ctx.quadraticCurveTo(a * 0.7, -0.3, 0, -0.32); ctx.quadraticCurveTo(-a * 0.7, -0.3, -a * 1.1, 0.05); ctx.fill(); break;
      default: break;
    }
  }

  drawMustache(ctx, type, x, y, c) {
    ctx.fillStyle = c; ctx.strokeStyle = INK; ctx.lineWidth = 0.02;
    ctx.beginPath();
    if (type === 'walrus') { // big, drooping
      ctx.moveTo(x, y - 0.03);
      ctx.bezierCurveTo(x + 0.12, y - 0.07, x + 0.25, y - 0.02, x + 0.24, y + 0.16);
      ctx.bezierCurveTo(x + 0.17, y + 0.08, x + 0.09, y + 0.07, x, y + 0.06);
      ctx.bezierCurveTo(x - 0.09, y + 0.07, x - 0.17, y + 0.08, x - 0.24, y + 0.16);
      ctx.bezierCurveTo(x - 0.25, y - 0.02, x - 0.12, y - 0.07, x, y - 0.03);
    } else if (type === 'handlebar') {
      ctx.moveTo(x, y - 0.02);
      ctx.bezierCurveTo(x + 0.1, y - 0.05, x + 0.2, y + 0.04, x + 0.24, y - 0.06);
      ctx.bezierCurveTo(x + 0.2, y + 0.08, x + 0.1, y + 0.05, x, y + 0.04);
      ctx.bezierCurveTo(x - 0.1, y + 0.05, x - 0.2, y + 0.08, x - 0.24, y - 0.06);
      ctx.bezierCurveTo(x - 0.2, y + 0.04, x - 0.1, y - 0.05, x, y - 0.02);
    } else {
      ctx.ellipse(x, y + 0.01, 0.12, 0.035, 0, 0, 7);
    }
    ctx.fill(); ctx.stroke();
  }

  drawMouth(ctx, type, x, y, open, skin) {
    ctx.strokeStyle = INK; ctx.lineWidth = 0.032;
    const mouthFill = '#6b2a3a', tongue = '#e0717a';
    ctx.beginPath();
    switch (type) {
      case 'smile': ctx.arc(x, y - 0.06, 0.1, Math.PI * 0.2, Math.PI * 0.8); ctx.stroke(); break;
      case 'grin': case 'open': {
        const w = type === 'open' ? 0.13 : 0.14, h = 0.05 + open * (type === 'open' ? 0.11 : 0.06);
        ctx.moveTo(x - w, y - 0.03); ctx.quadraticCurveTo(x, y - 0.01, x + w, y - 0.03);
        ctx.quadraticCurveTo(x + w * 0.9, y + h, x, y + h * 1.1); ctx.quadraticCurveTo(x - w * 0.9, y + h, x - w, y - 0.03);
        ctx.fillStyle = mouthFill; ctx.fill(); ctx.save(); ctx.clip();
        ctx.fillStyle = '#fbf6ee'; ctx.fillRect(x - w, y - 0.05, w * 2, 0.04);
        ctx.fillStyle = tongue; ctx.beginPath(); ctx.ellipse(x, y + h * 1.05, w * 0.55, h * 0.4, 0, 0, 7); ctx.fill();
        ctx.restore(); ctx.beginPath();
        ctx.moveTo(x - w, y - 0.03); ctx.quadraticCurveTo(x, y - 0.01, x + w, y - 0.03);
        ctx.quadraticCurveTo(x + w * 0.9, y + h, x, y + h * 1.1); ctx.quadraticCurveTo(x - w * 0.9, y + h, x - w, y - 0.03);
        ctx.stroke(); break;
      }
      case 'o': {
        const r = 0.035 + open * 0.035;
        ctx.ellipse(x, y + 0.01, r * 0.85, r * 1.15, 0, 0, 7); ctx.fillStyle = mouthFill; ctx.fill(); ctx.stroke(); break;
      }
      case 'flat': ctx.moveTo(x - 0.07, y); ctx.lineTo(x + 0.07, y); ctx.stroke(); break;
      case 'puff': { // holding breath: pressed lips + puffed cheeks
        ctx.moveTo(x - 0.05, y); ctx.quadraticCurveTo(x, y - 0.02, x + 0.05, y); ctx.stroke();
        for (const sd of [-1, 1]) { ctx.beginPath(); ctx.arc(x + sd * 0.25, y - 0.05, 0.1, sd > 0 ? -1.2 : Math.PI - 0.8, sd > 0 ? 0.8 : Math.PI + 1.2); ctx.stroke(); }
        ctx.fillStyle = 'rgba(230,110,120,0.35)'; for (const sd of [-1, 1]) { ctx.beginPath(); ctx.ellipse(x + sd * 0.25, y - 0.04, 0.07, 0.045, 0, 0, 7); ctx.fill(); }
        break;
      }
      case 'tongue': { // "bleh": open grimace with the tongue hanging out
        const w = 0.13, h = 0.06 + open * 0.05;
        ctx.moveTo(x - w, y - 0.02); ctx.lineTo(x + w, y - 0.02); ctx.quadraticCurveTo(x + w * 0.8, y + h, x, y + h); ctx.quadraticCurveTo(x - w * 0.8, y + h, x - w, y - 0.02);
        ctx.fillStyle = mouthFill; ctx.fill(); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(x - 0.06, y + h * 0.5); ctx.lineTo(x - 0.06, y + h + 0.06); ctx.arc(x, y + h + 0.06, 0.06, Math.PI, 0, true); ctx.lineTo(x + 0.06, y + h * 0.5);
        ctx.fillStyle = tongue; ctx.fill(); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(x, y + h * 0.7); ctx.lineTo(x, y + h + 0.05); ctx.lineWidth = 0.015; ctx.stroke();
        break;
      }
      case 'frown': ctx.arc(x, y + 0.08, 0.09, Math.PI * 1.2, Math.PI * 1.8); ctx.stroke(); break;
      case 'wavy': ctx.moveTo(x - 0.1, y); for (let i = 1; i <= 6; i++) ctx.lineTo(x - 0.1 + i * 0.2 / 6, y + ((i % 2) ? -0.025 : 0.025) * (0.6 + open)); ctx.stroke(); break;
      case 'teeth': {
        ctx.roundRect(x - 0.1, y - 0.03, 0.2, 0.07 + open * 0.03, 0.02); ctx.fillStyle = '#fbf6ee'; ctx.fill(); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(x - 0.1, y + 0.005 + open * 0.015); ctx.lineTo(x + 0.1, y + 0.005 + open * 0.015); ctx.lineWidth = 0.018; ctx.stroke(); break;
      }
      case 'smirk': ctx.moveTo(x - 0.08, y + 0.01); ctx.quadraticCurveTo(x + 0.02, y + 0.03, x + 0.1, y - 0.04); ctx.stroke(); break;
      default: break;
    }
  }

  drawHat(ctx, s, light) {
    if (!s.hat) return;
    const c = s.hatColor;
    if (s.hat === 'top') {
      const crown = new Path2D();
      crown.moveTo(-0.3, -0.42); crown.lineTo(-0.33, -1.12); crown.quadraticCurveTo(0, -1.17, 0.33, -1.12); crown.lineTo(0.3, -0.42); crown.closePath();
      this.fillPart(ctx, crown, c, light, true);
      ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.stroke(crown);
      ctx.fillStyle = s.hatBand || shadeColor(c, 0.25); ctx.fillRect(-0.305, -0.6, 0.61, 0.1);
      const brim = new Path2D(); brim.ellipse(0, -0.42, 0.5, 0.075, 0, 0, 7);
      this.fillPart(ctx, brim, c, light); ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.stroke(brim);
    } else if (s.hat === 'bowler') {
      const dome = new Path2D(); dome.ellipse(0, -0.44, 0.34, 0.32, 0, Math.PI, 0); dome.closePath();
      this.fillPart(ctx, dome, c, light, true); ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.stroke(dome);
      const brim = new Path2D(); brim.ellipse(0, -0.44, 0.47, 0.07, 0, 0, 7);
      this.fillPart(ctx, brim, c, light); ctx.stroke(brim);
    } else if (s.hat === 'cap') { // flat cap
      const cap = new Path2D();
      cap.moveTo(-0.5, -0.3); cap.quadraticCurveTo(-0.48, -0.72, 0.05, -0.68); cap.quadraticCurveTo(0.5, -0.66, 0.52, -0.36);
      cap.quadraticCurveTo(0.7, -0.3, 0.62, -0.24); cap.quadraticCurveTo(0, -0.3, -0.5, -0.3); cap.closePath();
      this.fillPart(ctx, cap, c, light, true); ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.stroke(cap);
    } else if (s.hat === 'bonnet') {
      const bon = new Path2D();
      bon.moveTo(-0.55, 0.1); bon.quadraticCurveTo(-0.62, -0.75, 0, -0.72); bon.quadraticCurveTo(0.62, -0.75, 0.55, 0.1);
      bon.quadraticCurveTo(0.44, -0.3, 0, -0.38); bon.quadraticCurveTo(-0.44, -0.3, -0.55, 0.1); bon.closePath();
      this.fillPart(ctx, bon, c, light, true); ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.stroke(bon);
      ctx.strokeStyle = s.hatBand || '#c94b6a'; ctx.lineWidth = 0.05; ctx.beginPath(); ctx.moveTo(-0.5, 0.05); ctx.quadraticCurveTo(-0.3, 0.5, -0.1, 0.55); ctx.stroke();
    } else if (s.hat === 'helmet') { // worker's cloth hat (sewer workers)
      const h = new Path2D(); h.ellipse(0, -0.44, 0.42, 0.26, 0, Math.PI, 0); h.closePath();
      this.fillPart(ctx, h, c, light, true); ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.stroke(h);
      const brim = new Path2D(); brim.ellipse(0, -0.44, 0.55, 0.08, 0, 0, 7); this.fillPart(ctx, brim, c, light); ctx.stroke(brim);
    } else if (s.hat === 'conical') { // non la: woven palm-leaf cone with a chin strap
      ctx.strokeStyle = shadeColor(c, -0.35); ctx.lineWidth = 0.022;
      ctx.beginPath(); ctx.moveTo(-0.36, -0.36); ctx.quadraticCurveTo(-0.2, 0.42, 0, 0.5); ctx.quadraticCurveTo(0.2, 0.42, 0.36, -0.36); ctx.stroke();
      const cone = new Path2D(); cone.moveTo(0, -1.08); cone.quadraticCurveTo(0.42, -0.72, 0.82, -0.36); cone.quadraticCurveTo(0, -0.22, -0.82, -0.36); cone.quadraticCurveTo(-0.42, -0.72, 0, -1.08); cone.closePath();
      this.fillPart(ctx, cone, c, light, true); ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.stroke(cone);
      ctx.save(); ctx.clip(cone); ctx.strokeStyle = shadeColor(c, -0.18); ctx.lineWidth = 0.016;
      for (let k = 1; k < 5; k++) { const f = k / 5; ctx.beginPath(); ctx.moveTo(-0.82 * f, -1.08 + 0.72 * f); ctx.quadraticCurveTo(0, -1.08 + 0.86 * f, 0.82 * f, -1.08 + 0.72 * f); ctx.stroke(); }
      ctx.restore();
    } else if (s.hat === 'pith') { // colonial sun helmet
      const dome = new Path2D(); dome.moveTo(-0.4, -0.46); dome.bezierCurveTo(-0.42, -1.02, 0.42, -1.02, 0.4, -0.46); dome.closePath();
      this.fillPart(ctx, dome, c, light, true); ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.stroke(dome);
      ctx.fillStyle = s.hatBand || shadeColor(c, -0.25); ctx.fillRect(-0.4, -0.56, 0.8, 0.08);
      ctx.fillStyle = shadeColor(c, -0.1); ctx.beginPath(); ctx.arc(0, -0.95, 0.04, 0, 7); ctx.fill();
      const brim = new Path2D(); brim.ellipse(0, -0.45, 0.6, 0.11, 0, 0, 7);
      this.fillPart(ctx, brim, c, light); ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.stroke(brim);
    } else if (s.hat === 'turban') { // khan xep: folded cloth turban
      const tb = new Path2D(); tb.roundRect(-0.5, -0.66, 1.0, 0.3, 0.12);
      this.fillPart(ctx, tb, c, light, true); ctx.strokeStyle = INK; ctx.lineWidth = 0.03; ctx.stroke(tb);
      ctx.strokeStyle = shadeColor(c, 0.25); ctx.lineWidth = 0.018;
      for (let k = 1; k < 4; k++) { ctx.beginPath(); ctx.moveTo(-0.46, -0.66 + k * 0.075); ctx.quadraticCurveTo(0, -0.62 + k * 0.075, 0.46, -0.66 + k * 0.075); ctx.stroke(); }
    } else if (s.hat === 'wrap') { // labourer's knotted head cloth
      const hb = new Path2D(); hb.moveTo(-0.5, -0.2); hb.quadraticCurveTo(-0.52, -0.6, 0, -0.62); hb.quadraticCurveTo(0.52, -0.6, 0.5, -0.2); hb.quadraticCurveTo(0, -0.36, -0.5, -0.2); hb.closePath();
      this.fillPart(ctx, hb, c, light, true); ctx.strokeStyle = INK; ctx.lineWidth = 0.03; ctx.stroke(hb);
      const kn = new Path2D(); kn.moveTo(0.46, -0.28); kn.lineTo(0.7, -0.4); kn.lineTo(0.66, -0.18); kn.closePath(); kn.moveTo(0.46, -0.28); kn.lineTo(0.68, -0.08); kn.lineTo(0.56, -0.02); kn.closePath();
      this.fillPart(ctx, kn, c, light); ctx.stroke(kn);
    } else if (s.hat === 'picture') { // Edwardian lady's wide hat with flowers and a plume
      const brim = new Path2D(); brim.ellipse(0, -0.5, 0.78, 0.13, -0.06, 0, 7);
      const crown = new Path2D(); crown.ellipse(0, -0.6, 0.38, 0.2, 0, Math.PI, 0); crown.closePath();
      this.fillPart(ctx, brim, c, light); ctx.strokeStyle = INK; ctx.lineWidth = 0.03; ctx.stroke(brim);
      this.fillPart(ctx, crown, c, light, true); ctx.stroke(crown);
      ctx.fillStyle = s.hatBand || '#e86a8a';
      for (let k = 0; k < 4; k++) { ctx.beginPath(); ctx.arc(-0.28 + k * 0.13, -0.62 - (k % 2) * 0.05, 0.075, 0, 7); ctx.fill(); ctx.stroke(); }
      ctx.strokeStyle = INK; ctx.lineWidth = 0.06; ctx.beginPath(); ctx.moveTo(0.2, -0.7); ctx.bezierCurveTo(0.45, -1.15, 0.8, -1.0, 0.9, -0.82); ctx.stroke();
      ctx.strokeStyle = s.plume || '#f7f1e6'; ctx.lineWidth = 0.035; ctx.stroke();
    } else if (s.hat === 'bush') { // wide-brimmed bush hat with a pinched crown
      const crown = new Path2D(); crown.moveTo(-0.36, -0.44); crown.bezierCurveTo(-0.37, -0.7, -0.3, -0.86, -0.12, -0.84);
      crown.quadraticCurveTo(0, -0.76, 0.12, -0.84); crown.bezierCurveTo(0.3, -0.86, 0.37, -0.7, 0.36, -0.44); crown.closePath();
      this.fillPart(ctx, crown, c, light, true); ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.stroke(crown);
      ctx.strokeStyle = shadeColor(c, -0.3); ctx.lineWidth = 0.02; ctx.beginPath(); ctx.moveTo(0, -0.78); ctx.lineTo(0, -0.6); ctx.stroke();
      ctx.fillStyle = s.hatBand || shadeColor(c, -0.35); ctx.fillRect(-0.355, -0.57, 0.71, 0.09);
      const brim = new Path2D(); brim.moveTo(-0.78, -0.36); brim.quadraticCurveTo(-0.7, -0.52, 0, -0.53); brim.quadraticCurveTo(0.7, -0.52, 0.78, -0.36);
      brim.quadraticCurveTo(0.4, -0.3, 0, -0.31); brim.quadraticCurveTo(-0.4, -0.3, -0.78, -0.36); brim.closePath();
      this.fillPart(ctx, brim, c, light); ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.stroke(brim);
    } else if (s.hat === 'ballcap') { // baseball cap, peak to the front
      const dome = new Path2D(); dome.ellipse(0, -0.44, 0.43, 0.34, 0, Math.PI, 0); dome.closePath();
      this.fillPart(ctx, dome, c, light, true); ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.stroke(dome);
      ctx.strokeStyle = shadeColor(c, -0.25); ctx.lineWidth = 0.018; ctx.beginPath(); ctx.moveTo(0, -0.78); ctx.lineTo(0, -0.46); ctx.stroke();
      if (s.hatBand) { ctx.fillStyle = s.hatBand; ctx.beginPath(); ctx.ellipse(0, -0.6, 0.16, 0.08, 0, 0, 7); ctx.fill(); }
      const peak = new Path2D(); peak.moveTo(-0.44, -0.44); peak.quadraticCurveTo(0, -0.5, 0.44, -0.44); peak.quadraticCurveTo(0.42, -0.3, 0, -0.29); peak.quadraticCurveTo(-0.42, -0.3, -0.44, -0.44); peak.closePath();
      this.fillPart(ctx, peak, shadeColor(c, -0.12), light); ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.stroke(peak);
      ctx.fillStyle = shadeColor(c, -0.2); ctx.beginPath(); ctx.arc(0, -0.79, 0.035, 0, 7); ctx.fill();
    } else if (s.hat === 'kepi') { // gendarme's kepi
      const kp = new Path2D(); kp.moveTo(-0.38, -0.4); kp.lineTo(-0.34, -0.86); kp.lineTo(0.34, -0.86); kp.lineTo(0.38, -0.4); kp.closePath();
      this.fillPart(ctx, kp, c, light, true); ctx.strokeStyle = INK; ctx.lineWidth = 0.03; ctx.stroke(kp);
      ctx.fillStyle = s.hatBand || '#c23b3b'; ctx.fillRect(-0.37, -0.56, 0.74, 0.12); ctx.strokeRect(-0.37, -0.56, 0.74, 0.12);
      const vz = new Path2D(); vz.ellipse(0.08, -0.4, 0.4, 0.07, 0.05, 0, Math.PI); this.fillPart(ctx, vz, '#2a2433', light); ctx.stroke(vz);
    }
  }

  drawProp(ctx, p, hx, hy, side, t, front = false) {
    ctx.save(); ctx.translate(hx, hy); ctx.lineWidth = 0.025; ctx.strokeStyle = INK;
    const type = p.type;
    if (type === 'hanky') { // handkerchief bunched in hand
      ctx.scale(0.75, 0.75); ctx.translate(0, 0.06);
      ctx.fillStyle = '#fbfbf6';
      ctx.beginPath(); ctx.moveTo(-0.13, -0.08); ctx.quadraticCurveTo(0, -0.18, 0.13, -0.08); ctx.lineTo(0.16, 0.12);
      ctx.quadraticCurveTo(0.05, 0.3 + Math.sin(t * 9) * 0.03, -0.02, 0.22); ctx.quadraticCurveTo(-0.1, 0.3, -0.16, 0.12); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.strokeStyle = '#9fb7d8'; ctx.lineWidth = 0.015; ctx.beginPath(); ctx.moveTo(-0.1, 0.05); ctx.lineTo(0.1, 0.05); ctx.stroke();
    } else if (type === 'flower') {
      const wilt = p.wilt || 0;
      ctx.strokeStyle = '#3d7a3a'; ctx.lineWidth = 0.025;
      const tipX = Math.sin(wilt * 2.2) * 0.25 * side, tipY = -0.35 + wilt * 0.28;
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.quadraticCurveTo(0, -0.25, tipX, tipY); ctx.stroke();
      const col = mixColor('#e8435a', '#7a5a3a', wilt);
      ctx.fillStyle = col; ctx.strokeStyle = INK; ctx.lineWidth = 0.018;
      for (let k = 0; k < 5; k++) { const a = k * 1.256 + wilt; ctx.beginPath(); ctx.ellipse(tipX + Math.cos(a) * 0.05, tipY + Math.sin(a) * 0.05 + wilt * 0.04, 0.045, 0.03 + (1 - wilt) * 0.01, a, 0, 7); ctx.fill(); ctx.stroke(); }
      ctx.fillStyle = '#f2c94c'; ctx.beginPath(); ctx.arc(tipX, tipY, 0.025, 0, 7); ctx.fill();
    } else if (type === 'paper') { // newspaper held up
      ctx.fillStyle = '#efe6cf'; ctx.beginPath(); ctx.rect(-0.05 * side - 0.18, -0.35, 0.36, 0.48); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#3a2a35'; for (let k = 0; k < 6; k++) ctx.fillRect(-0.05 * side - 0.14, -0.28 + k * 0.06 + (k ? 0.04 : 0), k ? 0.28 : 0.28, k ? 0.012 : 0.04);
    } else if (type === 'bucket') {
      ctx.fillStyle = '#9aa6ad'; ctx.beginPath(); ctx.moveTo(-0.13, 0.05); ctx.lineTo(0.13, 0.05); ctx.lineTo(0.1, 0.3); ctx.lineTo(-0.1, 0.3); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#d9f0e8'; ctx.beginPath(); ctx.ellipse(0, 0.05, 0.13, 0.03, 0, 0, 7); ctx.fill(); ctx.stroke();
    } else if (type === 'scroll') { // rolled plans
      ctx.rotate(p.angle ?? -0.4);
      ctx.fillStyle = '#e9e1c8'; ctx.beginPath(); ctx.roundRect(-0.05, -0.32, 0.1, 0.62, 0.04); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#c94b4b'; ctx.fillRect(-0.05, -0.02, 0.1, 0.035);
    } else if (type === 'lantern') {
      ctx.strokeStyle = INK; ctx.lineWidth = 0.02; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, 0.08); ctx.stroke();
      ctx.fillStyle = '#4a3b33'; ctx.fillRect(-0.08, 0.08, 0.16, 0.04);
      ctx.fillStyle = '#ffd772'; ctx.beginPath(); ctx.roundRect(-0.07, 0.12, 0.14, 0.18, 0.03); ctx.fill(); ctx.stroke();
      ctx.fillStyle = 'rgba(255,230,140,0.25)'; ctx.beginPath(); ctx.arc(0, 0.21, 0.3, 0, 7); ctx.fill();
    } else if (type === 'glass') {
      ctx.fillStyle = 'rgba(210,235,255,0.7)'; ctx.beginPath(); ctx.moveTo(-0.07, -0.18); ctx.lineTo(0.07, -0.18); ctx.lineTo(0.055, 0.06); ctx.lineTo(-0.055, 0.06); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.fillStyle = p.dirty ? 'rgba(140,150,80,0.8)' : 'rgba(120,180,230,0.6)'; ctx.fillRect(-0.06, -0.08, 0.12, 0.13);
      if (p.dirty) { ctx.fillStyle = '#5b6b2a'; for (let k = 0; k < 5; k++) { ctx.beginPath(); ctx.arc(-0.04 + k * 0.02, -0.04 + (k % 2) * 0.05, 0.008, 0, 7); ctx.fill(); } }
    } else if (type === 'pick') {
      ctx.rotate(p.angle ?? 0);
      ctx.strokeStyle = '#7b5a3a'; ctx.lineWidth = 0.04; ctx.beginPath(); ctx.moveTo(0, 0.12); ctx.lineTo(0, -0.55); ctx.stroke();
      ctx.fillStyle = '#8b96a0'; ctx.strokeStyle = INK; ctx.lineWidth = 0.02;
      ctx.beginPath(); ctx.moveTo(-0.3, -0.48); ctx.quadraticCurveTo(0, -0.66, 0.3, -0.48); ctx.quadraticCurveTo(0, -0.58, -0.3, -0.48); ctx.fill(); ctx.stroke();
    } else if (type === 'brick') {
      ctx.fillStyle = '#b5523a'; ctx.beginPath(); ctx.rect(-0.12, -0.07, 0.24, 0.1); ctx.fill(); ctx.stroke();
    } else if (type === 'stamp') {
      ctx.fillStyle = '#7b4a2a'; ctx.beginPath(); ctx.roundRect(-0.04, -0.25, 0.08, 0.2, 0.03); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#c23b3b'; ctx.fillRect(-0.1, -0.05, 0.2, 0.07); ctx.strokeRect(-0.1, -0.05, 0.2, 0.07);
    } else if (type === 'cane') {
      ctx.strokeStyle = '#3a2a2a'; ctx.lineWidth = 0.03; ctx.beginPath(); ctx.moveTo(0, -0.05); ctx.lineTo(side * 0.05, 1.0); ctx.stroke();
      ctx.fillStyle = '#d8b04a'; ctx.beginPath(); ctx.arc(0, -0.05, 0.04, 0, 7); ctx.fill();
    } else if (type === 'oar') {
      ctx.rotate(p.angle ?? 0.6); const L = p.len || 1.0;
      ctx.strokeStyle = INK; ctx.lineWidth = 0.075; ctx.beginPath(); ctx.moveTo(0, -0.3); ctx.lineTo(0, L); ctx.stroke();
      ctx.strokeStyle = '#a07a4a'; ctx.lineWidth = 0.045; ctx.beginPath(); ctx.moveTo(0, -0.3); ctx.lineTo(0, L); ctx.stroke();
      ctx.fillStyle = '#a07a4a'; ctx.strokeStyle = INK; ctx.lineWidth = 0.025; ctx.beginPath(); ctx.ellipse(0, L + 0.05, 0.08, 0.24, 0, 0, 7); ctx.fill(); ctx.stroke();
    } else if (type === 'papers') { // papers flying from hand
      for (let k = 0; k < 3; k++) {
        const tt = (t * 1.5 + k * 0.33) % 1;
        ctx.save(); ctx.translate(-side * (0.1 + tt * 0.6), -0.2 - tt * 0.5 + k * 0.1); ctx.rotate(tt * 4 + k);
        ctx.globalAlpha = 1 - tt; ctx.fillStyle = '#f4efe0'; ctx.fillRect(-0.08, -0.1, 0.16, 0.2); ctx.strokeRect(-0.08, -0.1, 0.16, 0.2); ctx.restore();
      }
    } else if (type === 'fan') { // folded newspaper fanned in front of the face
      ctx.rotate((p.angle ?? 0) - side * 0.3);
      ctx.fillStyle = '#efe6cf';
      ctx.beginPath(); ctx.moveTo(0, 0.02);
      for (let k = 0; k <= 8; k++) { const a = -Math.PI / 2 - 0.7 + k * 0.175, r = k % 2 ? 0.36 : 0.4; ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r); }
      ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.strokeStyle = 'rgba(58,42,53,0.6)'; ctx.lineWidth = 0.012;
      for (let k = 1; k < 8; k++) { const a = -Math.PI / 2 - 0.7 + k * 0.175; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(a) * 0.36, Math.sin(a) * 0.36); ctx.stroke(); }
    } else if (type === 'germglass') { // big glass of dirty water with wriggling cartoon germs
      const S = p.scale || 1; ctx.scale(S, S);
      ctx.fillStyle = 'rgba(210,235,255,0.75)'; ctx.beginPath(); ctx.moveTo(-0.1, -0.26); ctx.lineTo(0.1, -0.26); ctx.lineTo(0.08, 0.06); ctx.lineTo(-0.08, 0.06); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.save(); ctx.beginPath(); ctx.moveTo(-0.093, -0.16); ctx.lineTo(0.093, -0.16); ctx.lineTo(0.08, 0.06); ctx.lineTo(-0.08, 0.06); ctx.closePath(); ctx.clip();
      ctx.fillStyle = 'rgba(150,160,80,0.85)'; ctx.fillRect(-0.12, -0.17, 0.24, 0.25);
      const show = p.germs ?? 1;
      for (let k = 0; k < 3; k++) {
        const gx = -0.045 + k * 0.045 + Math.sin(t * 5 + k * 2) * 0.012, gy = -0.07 + (k % 2) * 0.06 + Math.cos(t * 4 + k) * 0.01, r = 0.026 * show;
        if (r < 0.002) continue;
        ctx.fillStyle = ['#6fbf3a', '#a3d14a', '#58a83a'][k]; ctx.lineWidth = 0.01;
        ctx.beginPath(); for (let j = 0; j <= 12; j++) { const a = j / 12 * Math.PI * 2, rr = r * (1 + 0.25 * Math.sin(a * 5 + t * 8 + k)); j ? ctx.lineTo(gx + Math.cos(a) * rr, gy + Math.sin(a) * rr) : ctx.moveTo(gx + Math.cos(a) * rr, gy + Math.sin(a) * rr); } ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(gx - r * 0.35, gy - r * 0.15, r * 0.3, 0, 7); ctx.arc(gx + r * 0.35, gy - r * 0.15, r * 0.3, 0, 7); ctx.fill();
        ctx.fillStyle = '#2a1f33'; ctx.beginPath(); ctx.arc(gx - r * 0.3, gy - r * 0.1, r * 0.14, 0, 7); ctx.arc(gx + r * 0.4, gy - r * 0.1, r * 0.14, 0, 7); ctx.fill();
        ctx.strokeStyle = '#2a1f33'; ctx.lineWidth = 0.008; ctx.beginPath(); ctx.arc(gx, gy + r * 0.25, r * 0.35, 0.2, Math.PI - 0.2); ctx.stroke(); ctx.strokeStyle = INK;
      }
      ctx.restore();
    } else if (type === 'net') { // rat catcher's net on a bamboo pole
      ctx.rotate(p.angle ?? -0.5); const L = p.len || 1.4;
      ctx.strokeStyle = INK; ctx.lineWidth = 0.07; ctx.beginPath(); ctx.moveTo(0, 0.25); ctx.lineTo(0, -L); ctx.stroke();
      ctx.strokeStyle = '#c9a85a'; ctx.lineWidth = 0.04; ctx.stroke();
      ctx.strokeStyle = '#8a6a3a'; ctx.lineWidth = 0.012; for (let k = 1; k < 6; k++) { ctx.beginPath(); ctx.moveTo(-0.025, -k * L / 6); ctx.lineTo(0.025, -k * L / 6); ctx.stroke(); }
      ctx.translate(0, -L - 0.2); ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.beginPath(); ctx.ellipse(0, 0, 0.2, 0.2, 0, 0, 7); ctx.stroke();
      ctx.fillStyle = 'rgba(240,230,200,0.35)'; ctx.beginPath(); ctx.moveTo(-0.2, 0); ctx.quadraticCurveTo(0, 0.5 + Math.sin(t * 6) * 0.04, 0.2, 0); ctx.closePath(); ctx.fill();
      ctx.lineWidth = 0.01; for (let k = -3; k <= 3; k++) { ctx.beginPath(); ctx.moveTo(k * 0.06, -0.19 + Math.abs(k) * 0.02); ctx.quadraticCurveTo(k * 0.03, 0.3, 0, 0.42); ctx.stroke(); }
      if (p.full) { ctx.fillStyle = '#8d8a9a'; ctx.beginPath(); ctx.ellipse(0, 0.25, 0.1, 0.07, 0.3, 0, 7); ctx.fill(); ctx.lineWidth = 0.02; ctx.stroke(); }
    } else if (type === 'trap') { // small bamboo cage
      const S = p.scale || 1; ctx.scale(S, S); ctx.translate(0, 0.17);
      ctx.fillStyle = 'rgba(120,80,40,0.15)'; ctx.fillRect(-0.18, -0.12, 0.36, 0.26);
      ctx.strokeStyle = INK; ctx.lineWidth = 0.035; ctx.strokeRect(-0.18, -0.12, 0.36, 0.26);
      ctx.strokeStyle = '#c9a85a'; ctx.lineWidth = 0.02; for (let k = 0; k <= 6; k++) { ctx.beginPath(); ctx.moveTo(-0.18 + k * 0.06, -0.12); ctx.lineTo(-0.18 + k * 0.06, 0.14); ctx.stroke(); }
      if (p.rat) { ctx.fillStyle = '#8d8a9a'; ctx.strokeStyle = INK; ctx.lineWidth = 0.02; ctx.beginPath(); ctx.ellipse(0, 0.06, 0.1, 0.06, 0, 0, 7); ctx.fill(); ctx.stroke(); ctx.fillStyle = '#2a1f33'; ctx.beginPath(); ctx.arc(-0.06, 0.04, 0.012, 0, 7); ctx.fill(); }
      ctx.strokeStyle = INK; ctx.lineWidth = 0.02; ctx.beginPath(); ctx.moveTo(-0.08, -0.12); ctx.quadraticCurveTo(0, -0.22, 0.08, -0.12); ctx.stroke();
    } else if (type === 'tail' || type === 'tails') { // rat tail(s) pinched in the fingers, dangling
      const n = type === 'tails' ? (p.n || 6) : 1;
      for (let k = 0; k < n; k++) {
        const sw = Math.sin(t * 5 + k * 1.3) * 0.12 + (p.swing || 0), dx = (k - (n - 1) / 2) * 0.025;
        ctx.strokeStyle = INK; ctx.lineWidth = 0.05; ctx.beginPath(); ctx.moveTo(dx, -0.02); ctx.bezierCurveTo(dx + sw * 0.5, 0.15, dx - sw, 0.28, dx + sw * 0.6, 0.45 + (k % 3) * 0.04); ctx.stroke();
        ctx.strokeStyle = '#e3a1aa'; ctx.lineWidth = 0.028; ctx.stroke();
      }
      if (n > 1) { ctx.fillStyle = '#a0784a'; ctx.fillRect(-0.09, -0.02, 0.18, 0.05); ctx.strokeRect(-0.09, -0.02, 0.18, 0.05); }
    } else if (type === 'deadrat') { // rat held up by the tail, X eyes
      const sw = Math.sin(t * 4) * 0.1; ctx.rotate(sw);
      ctx.strokeStyle = INK; ctx.lineWidth = 0.05; ctx.beginPath(); ctx.moveTo(0, 0); ctx.quadraticCurveTo(0.04, 0.12, 0, 0.24); ctx.stroke(); ctx.strokeStyle = '#e3a1aa'; ctx.lineWidth = 0.028; ctx.stroke();
      ctx.translate(0, 0.42); ctx.fillStyle = '#8d8a9a'; ctx.strokeStyle = INK; ctx.lineWidth = 0.025;
      ctx.beginPath(); ctx.ellipse(0, 0, 0.12, 0.2, 0, 0, 7); ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.ellipse(0, 0.22, 0.08, 0.09, 0, 0, 7); ctx.fill(); ctx.stroke();
      for (const sd of [-1, 1]) { ctx.beginPath(); ctx.arc(sd * 0.08, 0.16, 0.05, 0, 7); ctx.fill(); ctx.stroke(); }
      ctx.lineWidth = 0.018; for (const sd of [-1, 1]) { ctx.beginPath(); ctx.moveTo(sd * 0.04 - 0.015, 0.2); ctx.lineTo(sd * 0.04 + 0.015, 0.24); ctx.moveTo(sd * 0.04 + 0.015, 0.2); ctx.lineTo(sd * 0.04 - 0.015, 0.24); ctx.stroke(); }
      ctx.fillStyle = '#e8a0a8'; ctx.beginPath(); ctx.arc(0, 0.31, 0.02, 0, 7); ctx.fill();
    } else if (type === 'scissors') {
      ctx.rotate(p.angle ?? -0.6); const o = (p.open ?? 0.5) * 0.45;
      for (const sd of [-1, 1]) {
        ctx.save(); ctx.rotate(sd * o);
        ctx.fillStyle = '#c9d2da'; ctx.strokeStyle = INK; ctx.lineWidth = 0.02;
        ctx.beginPath(); ctx.moveTo(0, -0.02); ctx.lineTo(sd * 0.025, -0.36); ctx.lineTo(-sd * 0.005, -0.36); ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.beginPath(); ctx.ellipse(-sd * 0.05, 0.08, 0.05, 0.065, 0, 0, 7); ctx.lineWidth = 0.03; ctx.strokeStyle = '#3a2a2a'; ctx.stroke();
        ctx.restore();
      }
    } else if (type === 'coin') {
      ctx.rotate(p.angle ?? 0); const sq = Math.abs(Math.cos(p.spin ?? 0));
      ctx.fillStyle = '#f2c53d'; ctx.strokeStyle = INK; ctx.lineWidth = 0.02;
      ctx.beginPath(); ctx.ellipse(0, -0.06, 0.08 * Math.max(0.15, sq), 0.08, 0, 0, 7); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#8a6a20'; ctx.beginPath(); ctx.rect(-0.015 * sq, -0.075, 0.03 * sq, 0.03); ctx.fill();
    } else if (type === 'tongs') {
      ctx.rotate(p.angle ?? -1.2); ctx.strokeStyle = INK; ctx.lineWidth = 0.05;
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-0.02, -0.55); ctx.moveTo(0, 0); ctx.lineTo(0.03, -0.55); ctx.stroke();
      ctx.strokeStyle = '#9aa6ad'; ctx.lineWidth = 0.025; ctx.stroke();
      if (p.tail) { ctx.translate(0.005, -0.56); ctx.rotate(-(p.angle ?? -1.2)); const sw = Math.sin(t * 6) * 0.1; ctx.strokeStyle = INK; ctx.lineWidth = 0.045; ctx.beginPath(); ctx.moveTo(0, 0); ctx.bezierCurveTo(sw, 0.12, -sw, 0.24, sw * 0.6, 0.38); ctx.stroke(); ctx.strokeStyle = '#e3a1aa'; ctx.lineWidth = 0.025; ctx.stroke(); }
    } else if (type === 'stick') {
      ctx.rotate(p.angle ?? -0.8); ctx.strokeStyle = INK; ctx.lineWidth = 0.05; ctx.beginPath(); ctx.moveTo(0, 0.1); ctx.lineTo(0, -(p.len || 0.8)); ctx.stroke(); ctx.strokeStyle = '#a07a4a'; ctx.lineWidth = 0.028; ctx.stroke();
    } else if (type === 'chalk') {
      ctx.rotate(-0.5); ctx.fillStyle = '#f5f2ea'; ctx.strokeStyle = INK; ctx.lineWidth = 0.015; ctx.beginPath(); ctx.roundRect(-0.02, -0.12, 0.04, 0.12, 0.01); ctx.fill(); ctx.stroke();
    } else if (type === 'yoke') { // shoulder pole with two hanging baskets
      const L = p.len || 0.9, bob = Math.sin(t * 7) * 0.03;
      ctx.translate(-hx, 0); ctx.rotate(p.angle ?? 0);
      ctx.strokeStyle = INK; ctx.lineWidth = 0.06; ctx.beginPath(); ctx.moveTo(-L, -0.02); ctx.quadraticCurveTo(0, 0.06, L, -0.02); ctx.stroke();
      ctx.strokeStyle = '#c9a85a'; ctx.lineWidth = 0.035; ctx.stroke();
      for (const sd of [-1, 1]) {
        const bx = sd * (L - 0.06), by = 0.55 + bob * sd;
        ctx.strokeStyle = INK; ctx.lineWidth = 0.012; ctx.beginPath(); ctx.moveTo(bx - 0.14, by - 0.1); ctx.lineTo(bx, 0); ctx.lineTo(bx + 0.14, by - 0.1); ctx.stroke();
        ctx.fillStyle = '#c99a50'; ctx.lineWidth = 0.025; ctx.beginPath(); ctx.moveTo(bx - 0.17, by - 0.1); ctx.lineTo(bx + 0.17, by - 0.1); ctx.quadraticCurveTo(bx + 0.15, by + 0.16, bx, by + 0.17); ctx.quadraticCurveTo(bx - 0.15, by + 0.16, bx - 0.17, by - 0.1); ctx.fill(); ctx.stroke();
        ctx.fillStyle = p.goods ? p.goods[(sd + 1) / 2] : '#7fbf4a'; ctx.beginPath(); ctx.ellipse(bx, by - 0.12, 0.15, 0.06, 0, Math.PI, 0); ctx.fill(); ctx.stroke();
      }
    } else if (type === 'brush') { // paintbrush, p.paint = colour on the bristles
      ctx.rotate(p.angle ?? -0.5);
      ctx.strokeStyle = INK; ctx.lineWidth = 0.065; ctx.beginPath(); ctx.moveTo(0, 0.14); ctx.lineTo(0, -0.3); ctx.stroke();
      ctx.strokeStyle = '#c98a4a'; ctx.lineWidth = 0.038; ctx.stroke();
      ctx.fillStyle = '#b9c2c9'; ctx.strokeStyle = INK; ctx.lineWidth = 0.02; ctx.beginPath(); ctx.rect(-0.04, -0.39, 0.08, 0.1); ctx.fill(); ctx.stroke();
      ctx.fillStyle = p.paint || '#fbf8ef'; ctx.beginPath(); ctx.moveTo(-0.045, -0.39); ctx.quadraticCurveTo(-0.05, -0.52, 0, -0.57); ctx.quadraticCurveTo(0.05, -0.52, 0.045, -0.39); ctx.closePath(); ctx.fill(); ctx.stroke();
    } else if (type === 'can') { // paint can by its handle
      const col = p.paint || '#fbf8ef';
      ctx.strokeStyle = INK; ctx.lineWidth = 0.02; ctx.beginPath(); ctx.arc(0, 0.13, 0.12, Math.PI, 0); ctx.stroke();
      ctx.fillStyle = '#c9d0d6'; ctx.beginPath(); ctx.rect(-0.13, 0.13, 0.26, 0.28); ctx.fill(); ctx.stroke();
      ctx.fillStyle = p.label || '#e0573a'; ctx.fillRect(-0.13, 0.2, 0.26, 0.11); ctx.strokeRect(-0.13, 0.2, 0.26, 0.11);
      ctx.fillStyle = col; ctx.beginPath(); ctx.ellipse(0, 0.13, 0.13, 0.035, 0, 0, 7); ctx.fill(); ctx.stroke();
      ctx.fillStyle = col; for (const [dx, dl] of [[-0.08, 0.07], [0.05, 0.11]]) { ctx.beginPath(); ctx.roundRect(dx, 0.13, 0.03, dl, 0.015); ctx.fill(); }
    } else if (type === 'binoculars') { // held up to the eyes with both hands (put it on one hand)
      ctx.translate(-hx, (p.dy ?? 0));
      for (const sd of [-1, 1]) {
        ctx.fillStyle = '#3a3542'; ctx.strokeStyle = INK; ctx.lineWidth = 0.025; ctx.beginPath(); ctx.roundRect(sd * 0.11 - 0.08, -0.07, 0.16, 0.2, 0.04); ctx.fill(); ctx.stroke();
        ctx.fillStyle = '#8fb6d8'; ctx.beginPath(); ctx.ellipse(sd * 0.11, 0.12, 0.06, 0.03, 0, 0, 7); ctx.fill(); ctx.stroke();
        ctx.fillStyle = 'rgba(255,255,255,0.6)'; ctx.beginPath(); ctx.ellipse(sd * 0.11 - 0.02, 0.115, 0.018, 0.01, 0, 0, 7); ctx.fill();
      }
      ctx.fillStyle = '#2a2532'; ctx.fillRect(-0.04, -0.02, 0.08, 0.07);
    } else if (type === 'rifle') { // hunting rifle held at the wrist of the stock; p.angle points the barrel, p.flash 0..1 muzzle flash
      ctx.rotate(p.angle ?? -0.9);
      const L = 1.35, wood = '#9a6238';
      ctx.strokeStyle = '#5a3a26'; ctx.lineWidth = 0.022; ctx.beginPath(); ctx.moveTo(0.04, -0.62); ctx.quadraticCurveTo(0.24, -0.05, 0.12, 0.46); ctx.stroke();   // sling
      ctx.fillStyle = wood; ctx.strokeStyle = INK; ctx.lineWidth = 0.025;
      ctx.beginPath(); ctx.moveTo(-0.04, -0.14); ctx.lineTo(0.04, -0.14); ctx.lineTo(0.05, 0.08); ctx.lineTo(0.17, 0.5); ctx.lineTo(-0.07, 0.55); ctx.lineTo(-0.055, 0.1); ctx.closePath(); ctx.fill(); ctx.stroke();   // stock
      ctx.fillStyle = '#3a2a2a'; ctx.beginPath(); ctx.moveTo(-0.07, 0.55); ctx.lineTo(0.17, 0.5); ctx.lineTo(0.18, 0.55); ctx.lineTo(-0.065, 0.6); ctx.closePath(); ctx.fill(); ctx.stroke();   // butt pad
      ctx.fillStyle = '#3d3a46'; ctx.beginPath(); ctx.rect(-0.02, -L, 0.038, L - 0.26); ctx.fill(); ctx.stroke();   // barrel
      ctx.fillStyle = wood; ctx.beginPath(); ctx.roundRect(-0.045, -0.7, 0.07, 0.42, 0.025); ctx.fill(); ctx.stroke();   // fore-end
      ctx.fillStyle = '#2e2b36'; ctx.beginPath(); ctx.rect(-0.05, -0.34, 0.095, 0.21); ctx.fill(); ctx.stroke();   // receiver
      ctx.lineWidth = 0.02; ctx.beginPath(); ctx.moveTo(0.045, -0.22); ctx.lineTo(0.12, -0.2); ctx.stroke(); ctx.beginPath(); ctx.arc(0.13, -0.2, 0.026, 0, 7); ctx.fill(); ctx.stroke();   // bolt
      ctx.lineWidth = 0.016; ctx.beginPath(); ctx.arc(0.06, -0.06, 0.045, -1.3, 1.5); ctx.stroke();   // trigger guard
      ctx.fillStyle = '#2e2b36'; ctx.fillRect(-0.035, -L + 0.01, 0.02, 0.05);   // front sight
      if ((p.flash || 0) > 0.01) {
        const f = p.flash; ctx.save(); ctx.translate(0, -L - 0.07); ctx.scale(f, f);
        ctx.fillStyle = '#ffd23f'; ctx.strokeStyle = INK; ctx.lineWidth = 0.025; ctx.beginPath();
        for (let k = 0; k < 16; k++) { const a = k / 16 * Math.PI * 2, r = k % 2 ? 0.12 : 0.3; ctx.lineTo(Math.sin(a) * r, -Math.cos(a) * r); }
        ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.fillStyle = '#fff6c0'; ctx.beginPath(); ctx.arc(0, 0, 0.08, 0, 7); ctx.fill(); ctx.restore();
      }
    } else if (type === 'bottle') { // poison bottle with a skull label; p.pour 0..1 tips it and pours
      const pr = p.pour || 0; ctx.rotate((p.angle ?? 0) + pr * 2.2 * -side);
      ctx.fillStyle = '#5f7a3a'; ctx.strokeStyle = INK; ctx.lineWidth = 0.025;
      ctx.beginPath(); ctx.roundRect(-0.09, -0.12, 0.18, 0.28, 0.05); ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.rect(-0.035, -0.24, 0.07, 0.13); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#efe6cf'; ctx.beginPath(); ctx.roundRect(-0.07, -0.05, 0.14, 0.13, 0.02); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#2a2230'; ctx.beginPath(); ctx.arc(0, 0.0, 0.035, 0, 7); ctx.fill(); ctx.fillRect(-0.02, 0.02, 0.04, 0.03);
      ctx.fillStyle = '#efe6cf'; ctx.beginPath(); ctx.arc(-0.013, -0.002, 0.01, 0, 7); ctx.arc(0.013, -0.002, 0.01, 0, 7); ctx.fill();
      if (pr > 0.4) { ctx.rotate(-((p.angle ?? 0) + pr * 2.2 * -side)); const mx = Math.sin(pr * 2.2 * side) * -0.24, my = -Math.cos(pr * 2.2) * 0.24; ctx.strokeStyle = '#8fd14a'; ctx.lineWidth = 0.035; ctx.beginPath(); ctx.moveTo(mx, my); ctx.quadraticCurveTo(mx + side * 0.04, my + 0.4, mx + side * 0.02, my + (p.len || 1.2)); ctx.stroke(); }
    } else if (type === 'notebook') { // open sketchbook
      ctx.rotate(p.angle ?? 0.1); ctx.fillStyle = '#fbf6e8'; ctx.strokeStyle = INK; ctx.lineWidth = 0.022;
      ctx.beginPath(); ctx.rect(-0.22, -0.14, 0.44, 0.3); ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.moveTo(0, -0.14); ctx.lineTo(0, 0.16); ctx.stroke();
      ctx.strokeStyle = 'rgba(80,90,140,0.4)'; ctx.lineWidth = 0.01; for (let k = 0; k < 4; k++) { ctx.beginPath(); ctx.moveTo(-0.19, -0.07 + k * 0.06); ctx.lineTo(-0.03, -0.07 + k * 0.06); ctx.stroke(); }
    } else if (type === 'marker' || type === 'pencil') {
      ctx.rotate(p.angle ?? -0.6); ctx.fillStyle = type === 'marker' ? '#2a5ab0' : '#f2c53d'; ctx.strokeStyle = INK; ctx.lineWidth = 0.02;
      ctx.beginPath(); ctx.roundRect(-0.025, -0.3, 0.05, 0.36, 0.02); ctx.fill(); ctx.stroke();
      ctx.fillStyle = type === 'marker' ? '#1a1a2a' : '#e8b88a'; ctx.beginPath(); ctx.moveTo(-0.025, -0.3); ctx.lineTo(0, -0.38); ctx.lineTo(0.025, -0.3); ctx.closePath(); ctx.fill(); ctx.stroke();
    } else if (type === 'bell') { // cowbell dangling from the fingers
      const sw = Math.sin(t * 5) * 0.25 * (p.swing ?? 1);
      ctx.rotate(sw); ctx.strokeStyle = INK; ctx.lineWidth = 0.02; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, 0.1); ctx.stroke();
      ctx.fillStyle = '#e0b445'; ctx.beginPath(); ctx.moveTo(-0.08, 0.1); ctx.lineTo(0.08, 0.1); ctx.lineTo(0.12, 0.32); ctx.lineTo(-0.12, 0.32); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#3a2a2a'; ctx.beginPath(); ctx.arc(0, 0.34, 0.03, 0, 7); ctx.fill();
    } else if (type === 'fist') {
      // nothing extra
    }
    ctx.restore();
  }
}

function blinkAt(t, seed) {
  const period = 3.1 + (seed % 7) * 0.37;
  const ph = (t + seed * 0.71) % period;
  return ph < 0.1;
}

// colour helpers ----------------------------------------------------------------
export function hexToRgb(h) {
  const n = parseInt(h.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
export function rgbToHex([r, g, b]) {
  return '#' + [r, g, b].map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
}
export function mixColor(a, b, t) {
  const A = hexToRgb(a), B = hexToRgb(b);
  return rgbToHex(A.map((v, i) => v + (B[i] - v) * t));
}
export function shadeColor(c, amt) { return amt >= 0 ? mixColor(c, '#ffffff', amt) : mixColor(c, '#1d1630', -amt); }
function darken(c) { return shadeColor(c, -0.35); }

// ------------------------------------------------------------------------------------
// Actor: a card in the 3D scene that redraws its character each frame.
export class Actor {
  constructor(spec, { height = 1.75, res = 1, name = '', wide = 1 } = {}) {
    this.painter = new CharacterPainter(spec);
    this.name = name;
    this.kid = !!spec.kid;
    const CW = Math.round(420 * wide * res), CH = Math.round(1000 * res);
    this.canvas = document.createElement('canvas'); this.canvas.width = CW; this.canvas.height = CH;
    this.ctx = this.canvas.getContext('2d');
    this.tex = new THREE.CanvasTexture(this.canvas);
    this.tex.colorSpace = THREE.SRGBColorSpace;
    this.tex.anisotropy = 4;
    // world size: u pixels per head; body = 3.5 heads (kid ~2.6)
    const heads = this.kid ? 2.75 : 3.55;
    this.u = CH / 5.0;
    const pxPerM = (heads * this.u) / height;
    this.w = CW / pxPerM; this.h = CH / pxPerM;
    this.footOffset = (0.1 * this.u) / pxPerM;
    const geo = new THREE.PlaneGeometry(this.w, this.h);
    geo.translate(0, this.h / 2 - this.footOffset, 0);
    this.mat = new THREE.MeshBasicMaterial({ map: this.tex, transparent: true, alphaTest: 0.04, side: THREE.DoubleSide, depthWrite: true });
    this.mesh = new THREE.Mesh(geo, this.mat);
    this.mesh.castShadow = true;
    this.mesh.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: this.tex, alphaTest: 0.5, side: THREE.DoubleSide });
    this.mesh.userData.isCard = true;
    // soft contact shadow
    const sc = document.createElement('canvas'); sc.width = sc.height = 64;
    const sx = sc.getContext('2d'); const g = sx.createRadialGradient(32, 32, 2, 32, 32, 31);
    g.addColorStop(0, 'rgba(40,30,70,0.55)'); g.addColorStop(1, 'rgba(40,30,70,0)'); sx.fillStyle = g; sx.fillRect(0, 0, 64, 64);
    const st = new THREE.CanvasTexture(sc);
    this.shadow = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: st, transparent: true, depthWrite: false }));
    this.shadow.rotation.x = -Math.PI / 2; this.shadow.scale.set(height * 0.42, height * 0.16, 1);
    this.shadow.userData.isCard = true;
    this.group = new THREE.Group(); this.group.add(this.mesh); this.group.add(this.shadow);
    this.shadow.position.y = 0.012;
    this.pose = {};
    this.sm = { arms: [] }; this.lastT = null; this.lastExpr = null; this.popT = -9;
  }
  set(x, y, z) { this.group.position.set(x, y, z); return this; }
  update(pose, camera) {
    const t = pose.t || 0;
    const dt = this.lastT == null ? 0 : t - this.lastT; this.lastT = t;
    if (dt <= 0 || dt > 0.2) this.sm.arms = [];
    if (pose.expr !== this.lastExpr) { if (this.lastExpr != null && dt > 0 && dt < 0.2) this.popT = t; this.lastExpr = pose.expr; }
    this.painter.draw(this.ctx, this.canvas.width, this.canvas.height, Object.assign({ u: this.u, _sm: this.sm, _dt: dt }, pose));
    this.tex.needsUpdate = true;
    // reaction pop: quick squash then stretch, settling (anchored at the feet)
    const k = t - this.popT;
    const pop = k >= 0 && k < 0.6 ? -Math.sin(k * 21) * Math.exp(-k * 7) * (pose.popAmt ?? 0.09) : 0;
    const sq = (pose.stretch || 0) + pop;
    this.mesh.scale.set(1 - sq * 0.55, 1 + sq, 1);
    // yaw toward camera
    const p = this.group.position;
    const dx = camera.position.x - p.x, dz = camera.position.z - p.z;
    this.mesh.rotation.y = Math.atan2(dx, dz);
  }
}

// A drawable that isn't a person (e.g., the stink cloud with a face, fish).
export class SpriteCard {
  constructor(w, h, drawFn, { pxW = 512, pxH = 512 } = {}) {
    this.canvas = document.createElement('canvas'); this.canvas.width = pxW; this.canvas.height = pxH;
    this.ctx = this.canvas.getContext('2d'); this.drawFn = drawFn;
    this.tex = new THREE.CanvasTexture(this.canvas); this.tex.colorSpace = THREE.SRGBColorSpace;
    const geo = new THREE.PlaneGeometry(w, h);
    this.mat = new THREE.MeshBasicMaterial({ map: this.tex, transparent: true, alphaTest: 0.03, side: THREE.DoubleSide, depthWrite: false });
    this.mesh = new THREE.Mesh(geo, this.mat); this.mesh.userData.isCard = true;
  }
  update(state, camera, billboard = true) {
    this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
    this.drawFn(this.ctx, this.canvas.width, this.canvas.height, state);
    this.tex.needsUpdate = true;
    if (billboard) this.mesh.quaternion.copy(camera.quaternion);
  }
}
