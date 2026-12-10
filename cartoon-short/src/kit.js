// Shared shot-building helpers for stories in stories/<name>/shots.js.
// Every shot is a pure function of its local time, so any frame can be rendered alone.
import * as THREE from 'three';
import { Actor } from './chars.js';
import { applyLight } from './envs.js';

export const clamp01 = x => Math.max(0, Math.min(1, x));
export const smooth = x => { x = clamp01(x); return x * x * (3 - 2 * x); };
export const smoother = x => { x = clamp01(x); return x * x * x * (x * (x * 6 - 15) + 10); };
export const lerp = (a, b, t) => a + (b - a) * t;
export const V = (x, y, z) => new THREE.Vector3(x, y, z);
// gaussian bump: a short impulse centred on c (gags, hiccups, impacts)
export const bump = (t, c, w) => Math.exp(-(((t - c) / w) ** 2));
// eased 0→1 over [a, a+d]
export const ramp = (t, a, d) => smooth((t - a) / d);
// overshooting ease-out (springy arrival), 0→1 over d seconds from a
export function springIn(t, a, d = 0.35, over = 0.12) {
  const x = (t - a) / d; if (x <= 0) return 0; if (x >= 3) return 1;
  return 1 - Math.exp(-x * (4.6 - over * 8)) * Math.cos(x * 7.5);
}

// keyframes [[t, value]] with smootherstep segments (value: number or array)
export function kf(t, keys, ease = smoother) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 0; i < keys.length - 1; i++) {
    const [t0, v0] = keys[i], [t1, v1] = keys[i + 1];
    if (t <= t1) {
      const u = ease((t - t0) / (t1 - t0));
      return Array.isArray(v0) ? v0.map((v, k) => lerp(v, v1[k], u)) : lerp(v0, v1, u);
    }
  }
  return keys[keys.length - 1][1];
}
export function setCam(cam, pos, look, fov, roll = 0) {
  cam.position.set(...pos); cam.fov = fov; cam.updateProjectionMatrix(); cam.up.set(Math.sin(roll), Math.cos(roll), 0); cam.lookAt(...look);
}
// keys: [[t, pos[3], look[3], fov, roll?]]
export function camKeys(cam, t, keys, ease = smoother) {
  const pos = kf(t, keys.map(k => [k[0], k[1]]), ease);
  const look = kf(t, keys.map(k => [k[0], k[2]]), ease);
  const fov = kf(t, keys.map(k => [k[0], k[3]]), ease);
  const roll = kf(t, keys.map(k => [k[0], k[4] || 0]), ease);
  setCam(cam, pos, look, fov, roll);
}
// handheld-ish shake that decays from an impact at time c
export function shake(t, c, amp = 0.05, dur = 0.4) {
  const k = t - c; if (k < 0 || k > dur) return [0, 0];
  const e = (1 - k / dur) ** 2 * amp;
  return [Math.sin(k * 71) * e, Math.cos(k * 53) * e];
}

export function textCanvas(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return { c, t };
}

// Shot factory. def: { env(ctx), light, focus, shadow, look, setup(ctx), update(t, ctx, st) }
export function makeShot(cast, name, start, end, def) {
  return Object.assign({
    name, start, end, look: {},
    init(ctx) {
      ctx.env = def.env(ctx);
      ctx.extra = [];
      ctx.add = (o) => { ctx.env.scene.add(o); ctx.extra.push(o); return o; };
      ctx.actor = (spec, opts, pos) => { const a = new Actor(typeof spec === 'string' ? cast[spec] : spec, opts); a.set(...pos); ctx.add(a.group); return a; };
      applyLight(ctx.env, def.light, def.focus ? V(...def.focus) : V(0, 0, 0), def.shadow || 20);
      ctx.st = def.setup ? def.setup(ctx) : {};
    },
    update(lt, ctx) { def.update(lt, ctx, ctx.st); },
    teardown() { for (const o of this.ctx.extra) this.ctx.env.scene.remove(o); if (def.teardown) def.teardown(this.ctx); },
  }, { look: def.look || {}, overlay: def.overlay ? function (o, W, H, lt, ctx) { def.overlay(o, W, H, lt, ctx, ctx.st); } : null });
}
