// Character test bench (not part of the film): lines characters up in different poses for a contact sheet.
import * as THREE from 'three';
import { Toon } from '../../src/cine_chars.js';
import { Dog } from '../../src/cine_dog.js';
import * as E from '../pickles/envs.js';
import * as P from '../pickles/props.js';
import * as SO from '../pickles/sets_out.js';
import * as SI from '../pickles/sets_in.js';

export const PIPELINE = 'cine';
export const SHADOW = 'pcf';
export const CAPTIONS = { hilite: [] };
const V = (x, y, z) => new THREE.Vector3(x, y, z);

export function buildShots(timing) {
  const bench = {
    name: 'bench', start: 0, end: 12,
    look: { focus: 5, aperture: 3, maxCoc: 8, nearBlur: 0.3, exposure: 0, contrast: 1.06, saturation: 1.1, motionBlur: 0, bloom: { strength: 0.1, threshold: 1.2 }, vignette: 0.2, noCamLife: true },
    init(ctx) {
      ctx.env = ctx.getEnv('bench', () => {
        const env = E.baseEnv(ctx, { sky: 'day', sunDir: [0.5, 0.65, 0.6], sunIntensity: 3.2, shadow: 6, fog: '#cfd8e6', fogDensity: 0.004, focus: [0, 0.4, 0], fillIntensity: 0.6, softboxes: true });
        const floor = E.mesh(new THREE.CircleGeometry(60, 48), E.soft('#6e7f55', { roughness: 0.95 }), [0, 0, 0], [-Math.PI / 2, 0, 0]); floor.castShadow = false; env.scene.add(floor);
        return env;
      });
      const q = new URLSearchParams(location.search), mode = q.get('mode') || 'dogs';
      this.items = [];
      if (mode === 'set') {
        const name = q.get('set'), SETS = { london: c => SO.buildLondon(c), suburb: c => SO.buildSuburb(c), park: c => SO.buildPark(c), wembley: c => SO.buildStadium(c, { kind: 'wembley' }), azteca: c => SO.buildStadium(c, { kind: 'azteca' }), rio: c => SO.buildRio(c),
          hall: c => SI.buildHall(c), hallnight: c => SI.buildHall(c, { night: true }), office: c => SI.buildOffice(c), cab: c => SI.buildCabinetRoom(c), cabnight: c => SI.buildCabinetRoom(c, { night: true }), stage: c => SI.buildStageFx(c) };
        ctx.env = ctx.getEnv(name, () => SETS[name](ctx)); this.set = name;
        const nums = (k, d) => (q.get(k) ? q.get(k).split(',').map(Number) : d);
        this.cam = nums('cam', [0, 1.6, 8]); this.tgt = nums('look', [0, 1.2, 0]); this.fv = +(q.get('fov') || 34); this.ap = +(q.get('ap') || 4);
        const wantDog = q.get('dog'); if (wantDog) { const d = new Dog(); d.group.position.set(...nums('dogpos', [0, 0, 0])); d.group.rotation.y = +(q.get('dogyaw') || 0); ctx.env.scene.add(d.group); this.items.push([d, {}]); }
      }
      if (mode === 'dogs') {
        const poses = [
          { walk: 0, ears: 0.5, mouth: 0.2, tongue: 0.5 },
          { walk: 1, phase: 0.1, run: 0.3, ears: 0.4, mouth: 0.5 },
          { walk: 1, phase: 0.55, run: 0.3, ears: 0.4, mouth: 0.5 },
          { walk: 0.6, phase: 0.3, headDown: 1, sniff: 1, wag: 0.3, tailUp: 0.2, mouth: 0 },
          { sit: 1, mouth: 0.7, tongue: 1, wag: 1, ears: 0.9, brow: 1, medal: 1 },
          { walk: 0, ears: 0.0, mouth: 0.0, brow: 0.2, tilt: 0.3, wag: 0.9 },
        ];
        poses.forEach((o, i) => { const d = new Dog(); d.group.position.set(-3.0 + i * 1.2, 0, 0); d.group.rotation.y = 0.5; ctx.env.scene.add(d.group); this.items.push([d, o]); });
      }
      if (mode === 'toons') {
        const T = (o, pose = {}) => { const t = new Toon(Object.assign({ bino: false, stache: false }, o)); return [t, pose]; };
        const list = [
          T({ hat: '#dcc690', hatType: 'safari', stache: true }, { walk: 0 }),
          T({ hat: '#16161c', hatType: 'bobby', shirt: '#1d2a4a', pants: '#1d2a4a', boots: '#0d0d10', belt: '#111114', coat: 0.17, skin: '#e0ab88' }, { walk: 1, phase: 0.2, stride: 0.2 }),
          T({ hat: '#7c7c84', hatType: 'trilby', hatBand: '#1d1d22', shirt: '#b0956a', coatColor: '#b0956a', coat: 0.55, pants: '#3a3a44', tie: '#7a1f1f', collarColor: '#f0f0f0', skin: '#e2b393', hair: '#3a2a1a' }, { walk: 1, phase: 0.6 }),
          T({ hat: '#7a6a52', hatType: 'cap', shirt: '#6b4a2e', coatColor: '#6b4a2e', coat: 0.22, pants: '#3b3a40', stache: true, skin: '#e8bd9d', hair: '#8a8a8a', collarColor: '#d8d2c4' }, { walk: 0.5, phase: 0.3 }),
          T({ hatType: 'none', shirt: '#c8202a', pants: '#f4f4f4', shorts: true, sock: '#f4f4f4', sockStripe: '#c8202a', boots: '#111114', hair: '#6a4a2a', skin: '#e2b393' }, { walk: 1, phase: 0.1, stride: 0.3 }),
          T({ hatType: 'none', shirt: '#f5d300', pants: '#1f4fb0', shorts: true, sock: '#f4f4f4', sockStripe: '#1a8a3a', boots: '#111114', hair: '#1a120c', skin: '#8f5d3d' }, { walk: 0, headTilt: 0.1, smile: 1, open: 0.6 }),
          T({ hatType: 'none', shirt: '#2c2f3d', coatColor: '#2c2f3d', coat: 0.15, pants: '#2c2f3d', tie: '#a0242a', collarColor: '#f4f4f4', hair: '#c4c4c4', skin: '#e2b393', boots: '#111114' }, { walk: 0, open: 0.5 }),
          T({ hat: '#1a1a20', hatType: 'cap', shirt: '#22232b', coatColor: '#22232b', coat: 0.5, pants: '#22232b', skin: '#c58f66', boots: '#0d0d10' }, { walk: 1, phase: 0.4, lean: 0.08 }),
        ];
        list.forEach(([t, o], i) => { t.group.position.set(-3.15 + i * 0.9, 0, 0); t.group.rotation.y = 0.35; ctx.env.scene.add(t.group); this.items.push([t, o]); });
      }
      if (mode === 'faces') {
        const poses = [
          { ears: 0.7, mouth: 0.15, tongue: 0.4, brow: 0 },
          { ears: 0.9, mouth: 0.7, tongue: 1, brow: 1, tilt: 0.2, medal: 1 },
          { ears: 0.2, mouth: 0.0, brow: -0.5, tilt: -0.25, blink: 1 },
          { ears: 0.8, mouth: 0.4, tongue: 0.6, brow: 1, look: V(-3, 1, 4) },
        ];
        poses.forEach((o, i) => { const d = new Dog(); d.group.position.set(-0.95 + i * 0.63, 0, 0); d.group.rotation.y = 0.0; ctx.env.scene.add(d.group); this.items.push([d, o]); });
      }
      if (mode === 'trophy') {
        ctx.env = ctx.getEnv('stage', () => SI.buildStageFx(ctx)); const q2 = new URLSearchParams(location.search);
        const tr = P.makeTrophy(1.35); tr.position.set(0, 0.745, 0); tr.rotation.y = +(q2.get('ry') || 0); ctx.env.scene.add(tr); this.items.push([{ group: tr, pose() {} }, {}]);
      }
      this.mode = mode;
    },
    update(lt, ctx) {
      const c = ctx.camera; if (this.mode === 'set') ctx.env.tick?.(lt);
      for (const [d, o] of this.items) d.pose(Object.assign({ t: lt, wag: 0.6, tailUp: 0.5, blink: 0 }, o));
      c.near = 0.05; c.far = 500;
      if (this.mode === 'set') { c.fov = this.fv; c.near = 0.1; c.far = 2500; c.position.set(...this.cam); c.lookAt(...this.tgt); c.updateProjectionMatrix(); c.updateMatrixWorld(); this.look.focus = c.position.distanceTo(V(...this.tgt)); this.look.aperture = this.ap; this.look.maxCoc = 24; }
      else if (this.mode === 'trophy') { const q = new URLSearchParams(location.search); const cy = +(q.get('cy') || 1.25), cd = +(q.get('cd') || 2.4); c.fov = 26; c.position.set(0, cy, cd); c.lookAt(0, 1.08, 0); this.look.focus = Math.hypot(cy - 1.08, cd); this.look.aperture = 6; }
      else if (this.mode === 'faces') { c.fov = 20; c.position.set(0, 0.62, 2.6); c.lookAt(0, 0.56, 0); this.look.focus = 2.6; this.look.aperture = 6; }
      else if (this.mode === 'toons') { c.fov = 24; c.position.set(0.2, 1.1, 9.2); c.lookAt(0, 0.92, 0); this.look.focus = 9.2; this.look.aperture = 2; }
      else { c.fov = 24; c.position.set(0.5, 1.3, 6.2); c.lookAt(0, 0.28, 0); this.look.focus = 6.2; }
      c.updateProjectionMatrix(); c.updateMatrixWorld();
    },
    teardown() { for (const [d] of this.items) this.ctx?.env?.scene?.remove(d.group); },
  };
  return [bench];
}
