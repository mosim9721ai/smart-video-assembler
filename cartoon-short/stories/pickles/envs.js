// Sets for "The Dog That Saved the World Cup". Each builder returns { scene, sky, sun, tick(t), sunDir, ... } like buildSavanna.
import * as THREE from 'three';
import { makeSky, softShade, rng, fbm, noiseTexture, rampOf } from '../../src/cine_kit.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const std = (color, o = {}) => new THREE.MeshStandardMaterial(Object.assign({ color, roughness: 0.8 }, o));
export const phys = (color, o = {}) => new THREE.MeshPhysicalMaterial(Object.assign({ color, roughness: 0.6 }, o));
export const soft = (color, o = {}, w = {}) => softShade(new THREE.MeshPhysicalMaterial(Object.assign({ color, roughness: 0.75 }, o)), Object.assign({ wrap: 0.3, amount: 0.2 }, w));

// a mesh helper: box / cylinder / sphere with shadows on
export function mesh(geo, mat, p = [0, 0, 0], r = null, s = null) {
  const m = new THREE.Mesh(geo, mat); m.position.set(...p); if (r) m.rotation.set(...r); if (s) m.scale.set(...s); m.castShadow = m.receiveShadow = true; return m;
}
export const box = (w, h, d, mat, p, r, s) => mesh(new THREE.BoxGeometry(w, h, d), mat, p, r, s);
export const cyl = (rt, rb, h, mat, p, seg = 24, r) => mesh(new THREE.CylinderGeometry(rt, rb, h, seg), mat, p, r);
export const sph = (rad, mat, p, s) => mesh(new THREE.SphereGeometry(rad, 28, 18), mat, p, null, s);

/** sky + image based light + sun with shadows + a soft fill. Everything else is added by the specific set. */
export function baseEnv(ctx, S = {}) {
  S = Object.assign({ sky: 'day', skyOver: {}, sunDir: [0.4, 0.5, -0.6], sunColor: '#fff0d8', sunIntensity: 3.0, shadow: 14, shadowMap: 2048, fog: '#cfd8e6', fogDensity: 0.008, envIntensity: 1.0,
    fillColor: '#bcd0ff', fillIntensity: 0.5, fillDir: [-0.5, 0.35, 0.8], softboxes: false, focus: [0, 1, 0] }, S);
  const scene = new THREE.Scene(), sunDir = new THREE.Vector3(...S.sunDir).normalize();
  const sky = makeSky(S.sky, S.skyOver, sunDir); scene.add(sky.quad);
  scene.environment = sky.environment(ctx.renderer, S.softboxes ? (sc) => {
    for (const [col, k, pos, w, h] of [['#fff1dc', 9, [-14, 12, 16], 14, 9], ['#cfe0ff', 4, [16, 6, 8], 4, 16], ['#ffe2b0', 6, [0, 10, -20], 24, 5]]) {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(k), side: THREE.DoubleSide, toneMapped: false }));
      m.position.set(...pos); m.lookAt(0, 0, 0); sc.add(m);
    }
  } : null);
  scene.environmentIntensity = S.envIntensity;
  if (S.fogDensity > 0) scene.fog = new THREE.FogExp2(new THREE.Color(S.fog), S.fogDensity);
  const sun = new THREE.DirectionalLight(S.sunColor, S.sunIntensity); sun.castShadow = true; sun.shadow.mapSize.set(S.shadowMap, S.shadowMap);
  const sc = sun.shadow.camera; sc.left = -S.shadow; sc.right = S.shadow; sc.top = S.shadow; sc.bottom = -S.shadow; sc.near = 1; sc.far = 160;
  sun.shadow.bias = -0.0004; sun.shadow.normalBias = S.shadowNormalBias ?? 0.03; sun.shadow.radius = 4;
  const target = new THREE.Object3D(); target.position.set(...S.focus); scene.add(target, sun); sun.target = target; sun.position.copy(target.position).addScaledVector(sunDir, 70);
  const fill = new THREE.DirectionalLight(S.fillColor, S.fillIntensity); fill.position.set(...S.fillDir).multiplyScalar(30); scene.add(fill);
  const env = { scene, sky, sun, fill, sunDir, ticks: [], tick(t) { sky.update(ctx.camera, t); for (const f of env.ticks) f(t); } };
  return env;
}

/** a dark studio with a pedestal: the trophy hero set */
export function buildStage(ctx, S = {}) {
  const env = baseEnv(ctx, Object.assign({ sky: 'night', skyOver: { zenith: '#070b18', skyUp: '#0c1428', skyMid: '#141c34', skyLow: '#1c2442', horizon: '#241e30', ground: '#0a0b10', cloudAmt: 0, sunGain: 0, glowWide: 0, glowTight: 0 },
    sunDir: [-0.45, 0.8, 0.55], sunColor: '#ffe6c0', sunIntensity: 5.5, shadow: 3.5, shadowMap: 2048, fog: '#10152a', fogDensity: 0.02, envIntensity: 0.9, fillColor: '#8fb0ff', fillIntensity: 0.35, softboxes: true, focus: [0, 0.6, 0] }, S));
  const floor = mesh(new THREE.CircleGeometry(40, 64), phys('#17181f', { roughness: 0.32, metalness: 0.1, clearcoat: 0.4 }), [0, 0, 0], [-Math.PI / 2, 0, 0]); floor.castShadow = false; env.scene.add(floor);
  const ped = cyl(0.32, 0.36, 0.7, phys('#15161d', { roughness: 0.22, clearcoat: 0.9, clearcoatRoughness: 0.08 }), [0, 0.35, 0], 48); env.pedestal = ped; env.scene.add(ped);
  const gold = phys('#e0b450', { metalness: 1, roughness: 0.25, clearcoat: 0.3 });
  env.scene.add(cyl(0.345, 0.345, 0.035, gold, [0, 0.715, 0], 48), cyl(0.375, 0.375, 0.03, gold, [0, 0.015, 0], 48), cyl(0.33, 0.33, 0.012, phys('#7a1a2a', { roughness: 0.9, sheen: 1 }), [0, 0.737, 0], 48));
  return env;
}
