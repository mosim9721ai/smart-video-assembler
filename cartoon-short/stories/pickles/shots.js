// Pickles film: shot list (work in progress, starting with the character test bench)
import * as THREE from 'three';
import { Toon } from '../../src/cine_chars.js';
import { Dog } from '../../src/cine_dog.js';
import * as E from './envs.js';
import * as P from './props.js';

export const PIPELINE = 'cine';
export const SHADOW = 'pcf';
export const CAPTIONS = { hilite: [] };
const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const lerp = (a, b, t) => a + (b - a) * t;
const V = (x, y, z) => new THREE.Vector3(x, y, z);

export function buildShots(timing) {
  const bench = {
    name: 'bench', start: 0, end: 12,
    look: { focus: 3, aperture: 12, maxCoc: 22, nearBlur: 0.5, exposure: 0, contrast: 1.08, saturation: 1.1, motionBlur: 1, bloom: { strength: 0.12, threshold: 1.2 }, vignette: 0.3, noCamLife: true },
    init(ctx) {
      ctx.env = ctx.getEnv('stage', () => E.buildStage(ctx, { focus: [0, 0.3, 0] }));
      this.dog = new Dog(); this.tro = P.makeTrophy(1.2); this.tro.position.set(0.5, 0, -0.2); ctx.env.scene.add(this.dog.group, this.tro);
      ctx.env.pedestal.visible = false;
    },
    update(lt, ctx) {
      const c = ctx.camera, d = this.dog;
      const seg = Math.floor(lt / 3), u = lt - seg * 3;
      const o = { t: lt, wag: 0.6, tailUp: 0.5, ears: 0.5, mouth: 0.2, blink: Math.max(0, 1 - Math.abs((lt % 2.4) - 1.2) / 0.06) };
      if (seg === 0) Object.assign(o, { walk: 0 });
      if (seg === 1) Object.assign(o, { walk: 1, phase: lt * 1.6, run: 0.2 });
      if (seg === 2) Object.assign(o, { walk: 0.6, phase: lt * 1.3, headDown: 1, sniff: 1, wag: 0.3, tailUp: 0.2, mouth: 0 });
      if (seg === 3) Object.assign(o, { sit: ss(0, 0.8, u), mouth: 0.7, tongue: 1, wag: 1, tailUp: 0.4, ears: 0.8, brow: 1, medal: 1 });
      d.group.position.set(seg === 1 ? -1.2 + u * 0.55 : 0, 0, 0); d.pose(o);
      c.fov = 30; c.near = 0.05; c.far = 500; c.updateProjectionMatrix();
      c.position.set(seg === 1 ? -1.2 + u * 0.55 + 0.4 : 1.7, 0.6, 2.7); c.lookAt(seg === 1 ? -1.2 + u * 0.55 : 0.1, 0.35, 0); c.updateMatrixWorld();
      this.look.focus = c.position.distanceTo(V(d.group.position.x, 0.35, 0));
    },
    teardown() { this.ctx.env.scene.remove(this.dog.group, this.tro); },
  };
  return [bench];
}
