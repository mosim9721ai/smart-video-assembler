// Shared helpers for the Pickles shots: easing, camera aim, overlays, character wrappers.
import * as THREE from 'three';
import { Toon } from '../../src/cine_chars.js';
import { Dog } from '../../src/cine_dog.js';

export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const clamp01 = (x) => Math.min(1, Math.max(0, x));
export const ss = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const lerp = (a, b, t) => a + (b - a) * t;
export const mix = (a, b, t) => a.clone().lerp(b, t);
export const easeOut = (t) => 1 - Math.pow(1 - clamp01(t), 3);
export const easeInOut = (t) => { t = clamp01(t); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
export const win = (lt, a, b, f = 0.12) => ss(a, a + f, lt) * (1 - ss(b - f, b, lt));           // 0 -> 1 -> 0 plateau
export const pulse = (lt, t0, w = 0.07) => Math.max(0, 1 - Math.abs(lt - t0) / w);
export const blinks = (lt, ...ts) => Math.max(0, ...ts.map(t => pulse(lt, t)));
export const walkPhase = (s, stride, st = 0.58) => s * st / (2 * stride);                      // feet never slide: one cycle per 2*stride/st metres
export const spring = (t, k = 9, d = 0.45) => 1 - Math.exp(-d * k * t) * Math.cos(k * t * Math.sqrt(1 - d * d * 0.5));   // overshoot pop

/** aim the camera */
export function aim(c, pos, tgt, fov = null, roll = 0) {
  c.position.copy(pos); c.up.set(0, 1, 0); c.lookAt(tgt); if (roll) c.rotateZ(roll);
  if (fov) { c.fov = fov; c.updateProjectionMatrix(); } c.near = 0.05; c.far = 2500; c.updateProjectionMatrix(); c.updateMatrixWorld();
}
/** handheld life: tiny deterministic drift added to a position */
export const hand = (t, a = 0.01) => V(Math.sin(t * 1.3) * a + Math.sin(t * 2.9 + 1) * a * 0.4, Math.sin(t * 1.7 + 2) * a * 0.7 + Math.sin(t * 3.7) * a * 0.3, Math.sin(t * 1.1 + 4) * a * 0.5);

/** the base look for most shots */
export const LOOK = (over = {}) => Object.assign({ focus: 4, aperture: 9, maxCoc: 22, nearBlur: 0.8, exposure: 0, contrast: 1.07, saturation: 1.12, motionBlur: 1, subframes: 2, shutter: 0.5, adaptive: { gap: 4, kmax: 12 },
  bloom: { strength: 0.13, threshold: 1.3 }, vignette: 0.3, noCamLife: true, ca: 0.5, grain: 0.02 }, over);

/** a shot that tracks the objects it adds so teardown can remove them */
export function shot(name, start, end, look, spec) {
  const s = Object.assign({ name, start, end, look }, spec); const init = spec.init, tear = spec.teardown;
  s.init = function (ctx) { this.own = []; this.add = (o) => { this.env.scene.add(o); this.own.push(o); return o; }; init.call(this, ctx); };
  s.teardown = function () { if (tear) tear.call(this); for (const o of this.own || []) this.env.scene.remove(o); this.own = []; };
  return s;
}

/** characters */
export const OUTFIT = {
  bobby: { hat: '#16161c', hatType: 'bobby', shirt: '#1d2a4a', pants: '#1d2a4a', boots: '#0d0d10', belt: '#111114', coat: 0.17, skin: '#e0ab88', bino: false, stache: false },
  detective: { hat: '#7c7c84', hatType: 'trilby', hatBand: '#1d1d22', shirt: '#b0956a', coatColor: '#b0956a', coat: 0.55, pants: '#3a3a44', tie: '#7a1f1f', collarColor: '#f0f0f0', skin: '#e2b393', hair: '#3a2a1a', bino: false, stache: false },
  detective2: { hat: '#4a4a52', hatType: 'trilby', hatBand: '#7a1f1f', shirt: '#6f6a5a', coatColor: '#6f6a5a', coat: 0.55, pants: '#2e2e36', tie: '#1f3a6a', collarColor: '#f0f0f0', skin: '#d9a47e', hair: '#2a1a12', bino: false, stache: true },
  corbett: { hat: '#7a6a52', hatType: 'cap', shirt: '#6b4a2e', coatColor: '#6b4a2e', coat: 0.22, pants: '#3b3a40', stache: true, skin: '#e8bd9d', hair: '#8a8a8a', collarColor: '#d8d2c4', bino: false },
  england: { hatType: 'none', shirt: '#c8202a', pants: '#f4f4f4', shorts: true, sock: '#f4f4f4', sockStripe: '#c8202a', boots: '#111114', hair: '#6a4a2a', skin: '#e2b393', bino: false, stache: false },
  brazil: { hatType: 'none', shirt: '#f5d300', pants: '#1f4fb0', shorts: true, sock: '#f4f4f4', sockStripe: '#1a8a3a', boots: '#111114', hair: '#1a120c', skin: '#8f5d3d', bino: false, stache: false },
  official: { hatType: 'none', shirt: '#2c2f3d', coatColor: '#2c2f3d', coat: 0.15, pants: '#2c2f3d', tie: '#a0242a', collarColor: '#f4f4f4', hair: '#c4c4c4', skin: '#e2b393', boots: '#111114', bino: false, stache: false },
  official2: { hatType: 'none', shirt: '#4a3a30', coatColor: '#4a3a30', coat: 0.15, pants: '#4a3a30', tie: '#2a4a7a', collarColor: '#f4f4f4', hair: '#2a1a12', skin: '#e8bd9d', boots: '#111114', bino: false, stache: true },
  thief: { hat: '#1a1a20', hatType: 'cap', shirt: '#22232b', coatColor: '#22232b', coat: 0.5, pants: '#22232b', skin: '#c58f66', boots: '#0d0d10', bino: false, stache: false },
  thief2: { hat: '#2a2a30', hatType: 'cap', shirt: '#2f3038', coatColor: '#2f3038', coat: 0.45, pants: '#1c1c22', skin: '#8f5d3d', boots: '#0d0d10', bino: false, stache: false },
  visitor1: { hat: '#8a8a92', hatType: 'trilby', hatBand: '#3a3a42', shirt: '#7a6a58', coatColor: '#7a6a58', coat: 0.5, pants: '#3a3a44', skin: '#e8bd9d', hair: '#8a8a8a', bino: false, stache: true },
  visitor2: { hatType: 'none', shirt: '#4a6a5a', coatColor: '#4a6a5a', coat: 0.3, pants: '#33333a', skin: '#e2b393', hair: '#5a3a22', bino: false, stache: false },
  gobetween: { hat: '#5a4a3a', hatType: 'trilby', hatBand: '#2a2a2a', shirt: '#8a7a64', coatColor: '#8a7a64', coat: 0.5, pants: '#3a3630', skin: '#e2b393', hair: '#3a2a1a', bino: false, stache: true },
  cleaner: { hat: '#5a6a78', hatType: 'cap', shirt: '#5a6a78', coatColor: '#5a6a78', coat: 0.25, pants: '#44505c', skin: '#a8704a', hair: '#2a1a12', bino: false, stache: false },
};
export function toon(kind, extra = {}) { return new Toon(Object.assign({}, OUTFIT[kind], extra)); }
export { Toon, Dog };

/** overlays: a typed location tag and a pop-in name badge (drawn on the 2D layer after the 3D frame) */
export function typedTag(octx, W, H, text, lt, t0, { y = 0.1, size = 0.034, cps = 22, hold = 99, col = '#fff5dc' } = {}) {
  const a = lt - t0; if (a < 0 || a > hold) return;
  const n = Math.min(text.length, Math.floor(a * cps)), fade = 1 - ss(hold - 0.3, hold, a), sz = Math.round(H * size);
  octx.save(); octx.globalAlpha = fade; octx.font = `700 ${sz}px Fredoka, sans-serif`; octx.textAlign = 'center'; octx.textBaseline = 'middle';
  const full = octx.measureText(text).width, pad = sz * 0.7, bx = W / 2 - full / 2 - pad, by = H * y - sz * 0.85, bw = full + pad * 2, bh = sz * 1.7;
  octx.fillStyle = 'rgba(14,14,20,0.72)'; octx.beginPath(); octx.roundRect(bx, by, bw, bh, sz * 0.4); octx.fill();
  octx.fillStyle = '#e8b53a'; octx.fillRect(bx + pad * 0.5, by + bh - sz * 0.2, Math.max(0, (bw - pad) * Math.min(1, a * 3)), sz * 0.08);
  octx.fillStyle = col; octx.textAlign = 'left'; octx.fillText(text.slice(0, n) + (n < text.length && Math.floor(a * 8) % 2 ? '\u258c' : ''), W / 2 - full / 2, H * y); octx.restore();
}
export function badge(octx, W, H, text, lt, t0, { x = 0.5, y = 0.2, size = 0.05, bg = '#e8b53a', fg = '#241a08', hold = 99, tilt = -0.05 } = {}) {
  const a = lt - t0; if (a < 0 || a > hold) return; const k = spring(Math.min(a, 1.2), 11, 0.5), out = 1 - ss(hold - 0.25, hold, a), sz = Math.round(H * size);
  octx.save(); octx.globalAlpha = out; octx.translate(W * x, H * y); octx.rotate(tilt); octx.scale(Math.max(0.01, k), Math.max(0.01, k)); octx.font = `700 ${sz}px Fredoka, sans-serif`; octx.textAlign = 'center'; octx.textBaseline = 'middle';
  const w = octx.measureText(text).width + sz * 1.2, h = sz * 1.6; octx.shadowColor = 'rgba(0,0,0,0.45)'; octx.shadowBlur = sz * 0.3; octx.shadowOffsetY = sz * 0.1;
  octx.fillStyle = bg; octx.beginPath(); octx.roundRect(-w / 2, -h / 2, w, h, h * 0.35); octx.fill(); octx.shadowColor = 'transparent'; octx.lineWidth = sz * 0.12; octx.strokeStyle = fg; octx.stroke();
  octx.fillStyle = fg; octx.fillText(text, 0, sz * 0.04); octx.restore();
}
export function stars(octx, W, H, lt, t0, n, { x = 0.5, y = 0.22, size = 0.05, gap = 0.15, delay = 0.3 } = {}) {
  for (let i = 0; i < n; i++) { const a = lt - (t0 + i * delay); if (a < 0) continue; const k = spring(Math.min(a, 1), 12, 0.5), sx = W * (x + (i - (n - 1) / 2) * gap), sy = H * y, r = H * size * Math.max(0.01, k);
    octx.save(); octx.translate(sx, sy); octx.rotate(-0.1 + i * 0.1); octx.shadowColor = 'rgba(0,0,0,0.5)'; octx.shadowBlur = r * 0.3; octx.fillStyle = '#ffd23a'; octx.strokeStyle = '#7a4a08'; octx.lineWidth = r * 0.1; octx.beginPath();
    for (let p = 0; p < 10; p++) { const rr = p % 2 ? r * 0.45 : r, an = -Math.PI / 2 + p * Math.PI / 5; octx[p ? 'lineTo' : 'moveTo'](Math.cos(an) * rr, Math.sin(an) * rr); } octx.closePath(); octx.fill(); octx.stroke(); octx.restore(); }
}

// ---- small character helpers
export function place(T, x, y, z, yaw = 0) { T.group.position.set(x, y, z); T.group.rotation.y = yaw; T.group.updateMatrixWorld(true); return T; }
/** world point -> the character's local frame (arm targets live there) */
export const loc = (T, v) => { T.group.updateMatrixWorld(true); return T.group.worldToLocal(v.clone()); };
/** world position of a Toon's hand (side +1 = the character's left) after pose() */
export const handW = (T, side) => { T.group.updateMatrixWorld(true); return T.group.localToWorld((side > 0 ? T.armL : T.armR).hand.position.clone()); };
export const headW = (T) => { T.group.updateMatrixWorld(true); return T.group.localToWorld(T.head.position.clone()); };
/** arm target spec in the character's local frame from a world point */
export const arm = (T, w, pole = null) => ({ pos: loc(T, w), pole: pole || null });
/** the hands-out shrug */
export const shrug = (T, k) => ({ L: { pos: V(0.56, 0.84 + 0.1 * k, 0.2), pole: V(1, -0.3, -0.2) }, R: { pos: V(-0.56, 0.84 + 0.1 * k, 0.2), pole: V(-1, -0.3, -0.2) } });

/** yaw (about +y) that makes a character at (x,z) face the point (tx,tz) */
export const faceYaw = (x, z, tx, tz) => Math.atan2(tx - x, tz - z);
/** vertical fov (deg) so that `width` metres fit the 9:16 frame at `dist` metres */
export const fovW = (width, dist) => 2 * Math.atan(width / (2 * dist) / 0.5625) * 180 / Math.PI;
/** smooth 0..1..0 bump between a and b */
export const bump = (lt, a, b) => ss(a, (a + b) / 2, lt) * (1 - ss((a + b) / 2, b, lt));

/** dog gait phase for a distance walked: one cycle covers 2A/0.55 metres (A = stride amplitude, 0.1 walk .. 0.17 run) */
export const dogPhase = (dist, run = 0.5) => dist * 0.55 / (2 * lerp(0.1, 0.17, run));

/** trapezoid distance profile 0..1 (accelerate for a, cruise, brake for d): a run that starts and stops without foot slide */
export const trap = (u, a = 0.15, d = 0.25) => { u = clamp01(u); const v = 1 / (1 - a / 2 - d / 2); if (u < a) return v * u * u / (2 * a); if (u < 1 - d) return v * (a / 2 + (u - a)); const w = 1 - u; return 1 - v * w * w / (2 * d); };

/** a hat "take": lifts the hat `up` metres off the head and tips it by `tilt` radians (call after pose()) */
export function hatPop(T, up = 0, tilt = 0) {
  const g = T.hatG; if (!g) return; if (!g.userData.rest) g.userData.rest = { p: g.position.clone(), r: g.rotation.clone() };
  const r = g.userData.rest; g.position.set(r.p.x, r.p.y + up, r.p.z); g.rotation.set(r.r.x + tilt * 0.5, r.r.y, r.r.z + tilt);
}
