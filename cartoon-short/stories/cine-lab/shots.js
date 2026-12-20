// Look-development lab for the cinematic renderer (src/cine.js).
// "scout": a clay-toy explorer walks into a golden-hour savanna, spots something through binoculars,
// gets a fright, then tips his hat to the camera. Every value is a pure function of the shot time.
import * as THREE from 'three';
import { buildSavanna } from '../../src/cine_kit.js';
import { Toon } from '../../src/cine_chars.js';

export const PIPELINE = 'cine';
export const SHADOW = 'pcf';

const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const lerp = (a, b, t) => a + (b - a) * t;
const V = (x, y, z) => new THREE.Vector3(x, y, z);

export function buildShots(timing) {
  const D = timing.duration, Q = new URLSearchParams(location.search);
  const T_CYCLE = 0.86, STRIDE = 0.21, ST = 0.58, V_WALK = 2 * STRIDE / (ST * T_CYCLE);
  const T1 = 1.75, T2 = 2.15;                       // walk ends, easing to a stop
  const walkAmt = (t) => 1 - ss(T1, T2, t);
  const walkS = (t) => {                              // distance travelled, closed form (so any frame can be rendered alone)
    if (t <= T1) return V_WALK * t;
    const u = Math.min(1, (t - T1) / (T2 - T1));
    return V_WALK * (T1 + (T2 - T1) * (u - (u ** 3 - u ** 4 / 2)));
  };
  const START = V(0.75, 0, -1.7), DIR = V(-0.15, 0, 0.99).normalize(), HEAD = Math.atan2(DIR.x, DIR.z);
  const FAR_A = V(-7, 1.2, -16), FAR_B = V(8, 1.5, -16);

  const scout = {
    name: 'scout', start: 0, end: D,
    look: { focus: 4.5, aperture: 17, maxCoc: 28, nearBlur: 1.0, exposure: 0.0, contrast: 1.08, saturation: 1.12, motionBlur: 1, subframes: +(Q.get('k') || 3), shutter: 0.5,
      rays: { strength: 0.3, color: '#ffbf7a' }, bloom: { strength: 0.13, threshold: 1.5 }, vignette: 0.3, push: 0.0, noCamLife: true, debug: +(Q.get('dbg') || 0) },
    init(ctx) {
      ctx.env = ctx.getEnv('savanna', () => buildSavanna(ctx, { focus: [0, 1, 0], sunDir: [0.32, 0.12, -0.94], clearing: [0, -0.4, 1.7, 3.6, 0.16], grassFront: 3.0, fillIntensity: 0.75, sunIntensity: 4.7 }));
      this.toon = new Toon({}); ctx.env.scene.add(this.toon.group);
    },
    update(lt, ctx) {
      const T = this.toon, g = T.group, c = ctx.camera;
      const s = walkS(lt), w = walkAmt(lt);
      const pos = START.clone().addScaledVector(DIR, s);
      g.position.copy(pos); g.position.y = ctx.env.hAt(pos.x, pos.z);
      // --- timeline
      const stop = ss(T1, T2 + 0.2, lt);
      const turn = ss(2.15, 2.55, lt);                              // head turns to the far point
      const grab = ss(2.5, 2.85, lt), raise = ss(2.75, 3.4, lt) * (1 - ss(4.55, 4.9, lt));
      const scan = ss(3.45, 4.35, lt);
      const startle = ss(4.4, 4.48, lt) * (1 - ss(5.0, 5.45, lt)); // eyes wide, mouth open
      const grin = ss(5.1, 5.45, lt);
      const tip = ss(5.55, 5.85, lt) * (1 - ss(6.25, 6.4, lt));
      const blinkT = (t0) => Math.max(0, 1 - Math.abs(lt - t0) / 0.07);
      const blink = Math.max(blinkT(1.1), blinkT(3.0), blinkT(5.2), blinkT(4.1));
      const face = -0.55 + 0.4 * ss(4.4, 4.7, lt);               // 3/4 profile while spotting; turns toward us for the fright
      g.rotation.y = HEAD + (face - HEAD) * ss(2.3, 2.9, lt) * (1 - ss(5.0, 5.45, lt)) + (-HEAD * 0.9) * ss(5.0, 5.45, lt);
      // look targets
      const farLook = FAR_A.clone().lerp(FAR_B, scan);
      let look = farLook.clone(); look.lerp(c.position.clone(), grin);
      look.lerp(V(pos.x, 1.0, pos.z + 6.0), 1 - turn);                // before noticing: straight ahead
      // arms
      const handR = tip > 0.001 ? { pos: V(-0.18, 1.7 + 0.015 * Math.sin(lt * 18) * tip, 0.14), pole: V(-0.9, -0.2, -0.4) } : null;
      T.pose({
        t: lt, walk: w, phase: lt / T_CYCLE, stride: STRIDE, look, lean: 0.03 * w + 0.07 * startle * -1 + 0.03 * raise,
        blink, lid: startle * -0.45 + 0.12 * grin, brow: 0.2 * turn + 0.9 * startle + 0.25 * grin + 0.35 * tip, browTilt: -0.35 * startle,
        smile: lerp(0.2, 1.0, grin) * (1 - startle) + 0.0, open: 0.85 * startle + 0.0, mouthW: lerp(1, 0.55, startle),
        binoOn: true, bino: raise, binoHold: grab * (1 - ss(4.95, 5.2, lt)),
        handR, handRk: tip, squash: -0.6 * startle,
        winkR: 0, headTilt: 0.05 * grin - 0.06 * startle,
      });
      // squash & stretch on the whole body when startled
      const pop = Math.sin(Math.PI * ss(4.4, 4.85, lt));
      g.scale.set(1 - 0.035 * pop, 1 + 0.06 * pop, 1 - 0.035 * pop);
      // --- camera: low, then a slow push-in and rise; focus follows the actor (auto-focus)
      const k = lt / D, e = k * k * (3 - 2 * k);
      c.fov = lerp(36, 32, e); c.near = 0.1; c.far = 1500; c.updateProjectionMatrix();
      const tgt = V(g.position.x * 0.6, lerp(1.0, 1.5, ss(0.3, 0.9, k)), g.position.z * 0.6);
      c.position.set(lerp(1.15, -0.1, e), lerp(0.62, 1.2, e), lerp(4.8, 3.95, e));
      c.lookAt(tgt); c.updateMatrixWorld();
      this.look.focus = c.position.distanceTo(V(g.position.x, 1.55, g.position.z));
    },
    teardown() { this.ctx.env.scene.remove(this.toon.group); },
  };
  return [scout];
}
