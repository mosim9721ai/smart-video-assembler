// Look-development lab for the cinematic renderer (src/cine.js): one golden-hour savanna, a few shots.
import * as THREE from 'three';
import { buildSavanna, softShade } from '../../src/cine_kit.js';

export const PIPELINE = 'cine';
export const SHADOW = 'pcf';

export function buildShots(timing) {
  const D = timing.duration, Q = new URLSearchParams(location.search);
  const hero = {
    name: 'hero', start: 0, end: D,
    look: { focus: 5.6, aperture: 9, maxCoc: 22, nearBlur: 0.0, exposure: 0.0, contrast: 1.06, saturation: 1.08, motionBlur: 1,
      rays: { strength: 0.5, color: '#ffbf7a' }, bloom: { strength: 0.16, threshold: 1.1 }, vignette: 0.28, noCamLife: false, push: 0.01, debug: +(Q.get('dbg') || 0) },
    init(ctx) {
      ctx.env = ctx.getEnv('savanna', () => buildSavanna(ctx, { focus: [0, 1, 0] }));
      const m = new THREE.Group();
      const skin = softShade(new THREE.MeshPhysicalMaterial({ color: '#d9a074', roughness: 0.55, clearcoat: 0.15, clearcoatRoughness: 0.5 }));
      const shirt = softShade(new THREE.MeshPhysicalMaterial({ color: '#c9b27a', roughness: 0.85, sheen: 0.6, sheenColor: new THREE.Color('#ffe9b0'), sheenRoughness: 0.5 }), { amount: 0.2 });
      const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.22, 0.45, 12, 24), shirt); body.position.y = 1.15; body.scale.z = 0.8; body.castShadow = body.receiveShadow = true;
      const head = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), skin); head.scale.set(0.19, 0.205, 0.185); head.position.y = 1.78; head.castShadow = head.receiveShadow = true;
      const legs = new THREE.Mesh(new THREE.CapsuleGeometry(0.1, 0.7, 8, 16), shirt); legs.position.y = 0.45; legs.castShadow = true;
      m.add(body, head, legs); ctx.env.scene.add(m); ctx.stand = m;
    },
    update(lt, ctx) {
      const c = ctx.camera; c.fov = 38; c.near = 0.1; c.far = 1500; c.updateProjectionMatrix();
      c.position.set(1.0 - lt * 0.05, 0.62, 5.6); c.lookAt(-0.05, 1.42, 0); c.updateMatrixWorld();
    },
    teardown() { this.ctx.env.scene.remove(this.ctx.stand); },
  };
  return [hero];
}
