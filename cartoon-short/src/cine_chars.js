// "Clay toy" 3D characters for the cine renderer (src/cine.js).
// A vinyl-figure look on purpose: big smooth head, simple limbs, real PBR materials with soft wrap lighting,
// glossy eyes with lids and brows, a mouth that can smile, analytic two-bone IK for arms and legs,
// a procedural walk, and a pair of binoculars the hands actually hold.
// Everything is a pure function of the pose you pass in, so frames are reproducible.
import * as THREE from 'three';
import { softShade, noiseTexture, rampOf } from './cine_kit.js';

const { clamp, lerp, degToRad: D } = THREE.MathUtils;
const Yv = new THREE.Vector3(0, 1, 0);
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const ss = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

// ---- two-bone IK: elbow/knee position for a root, a target and a pole hint
export function ik2(root, target, l1, l2, pole) {
  const d0 = target.clone().sub(root); let d = d0.length();
  const dir = d0.multiplyScalar(1 / Math.max(d, 1e-6));
  d = clamp(d, Math.abs(l1 - l2) + 1e-3, l1 + l2 - 1e-3);
  const a = (l1 * l1 - l2 * l2 + d * d) / (2 * d), h = Math.sqrt(Math.max(l1 * l1 - a * a, 0));
  const pp = pole.clone().addScaledVector(dir, -pole.dot(dir));
  if (pp.lengthSq() < 1e-8) pp.set(0, 0, 1).addScaledVector(dir, -dir.z);
  pp.normalize();
  return { mid: root.clone().addScaledVector(dir, a).addScaledVector(pp, h), end: root.clone().addScaledVector(dir, d) };
}
// stretch a unit capsule between two points
export function place(mesh, a, b) {
  const d = b.clone().sub(a), L = d.length();
  mesh.position.copy(a).addScaledVector(d, 0.5);
  mesh.quaternion.setFromUnitVectors(Yv, d.multiplyScalar(1 / Math.max(L, 1e-6)));
  mesh.scale.set(1, L / mesh.userData.len, 1);
}
export function gait(p, A, lift, st = 0.58) {
  p = ((p % 1) + 1) % 1;
  if (p < st) return { z: lerp(A, -A, p / st), y: 0, swing: 0 };
  const u = (p - st) / (1 - st), e = u * u * (3 - 2 * u);
  return { z: lerp(-A, A, e), y: lift * Math.sin(Math.PI * u), swing: Math.sin(Math.PI * u) };
}

let _skinBump = null, _weave = null;
function skinBump() { return _skinBump || (_skinBump = noiseTexture(256, { seed: 4, scale: 28, oct: 3, fine: 0.5, srgb: false, ramp: rampOf([[0, [110, 110, 110]], [1, [165, 165, 165]]]), repeat: 3 })); }
function weaveBump() {
  if (_weave) return _weave;
  const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d');
  x.fillStyle = '#808080'; x.fillRect(0, 0, 128, 128);
  for (let i = 0; i < 128; i += 4) { x.fillStyle = (i / 4) % 2 ? '#9a9a9a' : '#6c6c6c'; x.fillRect(i, 0, 2, 128); x.fillStyle = (i / 4) % 2 ? '#6c6c6c88' : '#9a9a9a88'; x.fillRect(0, i, 128, 2); }
  _weave = new THREE.CanvasTexture(c); _weave.wrapS = _weave.wrapT = THREE.RepeatWrapping; _weave.repeat.set(6, 6); return _weave;
}

export class Toon {
  constructor(opts = {}) {
    const o = this.o = Object.assign({
      skin: '#c58f66', shirt: '#2f8f86', pants: '#b99a64', boots: '#4a2e1d', belt: '#3a2415', hat: '#dcc690', hatBand: '#a8322a',
      hair: '#2a1a12', eye: '#5b3a1e', stache: true, hatOn: true, bino: true, scale: 1,
      hatType: 'safari', coat: 0, coatColor: null, shorts: false, sock: '#f1f1f1', sockStripe: '#c8202a', tie: null, collarColor: null, shoeColor: null,
    }, opts);
    const g = this.group = new THREE.Group(); g.scale.setScalar(o.scale);
    const M = (color, { rough = 0.6, sheen = 0, bump = null, bs = 0.5, wrap = 0.35, sss = 0.5, cc = 0, metal = 0 } = {}) => {
      const m = new THREE.MeshPhysicalMaterial({ color, roughness: rough, metalness: metal, clearcoat: cc, clearcoatRoughness: 0.2, sheen, sheenColor: new THREE.Color(color).multiplyScalar(1.4), sheenRoughness: 0.45, bumpMap: bump, bumpScale: bs });
      return wrap > 0 ? softShade(m, { wrap, amount: sss }) : m;
    };
    this.mat = {
      skin: M(o.skin, { rough: 0.52, bump: skinBump(), bs: 0.35, wrap: 0.45, sss: 0.9, cc: 0.12 }),
      shirt: M(o.shirt, { rough: 0.78, sheen: 0.6, bump: weaveBump(), bs: 0.5, wrap: 0.3, sss: 0.2 }),
      pants: M(o.pants, { rough: 0.82, sheen: 0.4, bump: weaveBump(), bs: 0.5, wrap: 0.3, sss: 0.2 }),
      boots: M(o.boots, { rough: 0.45, wrap: 0.15, sss: 0.1, cc: 0.4 }),
      belt: M(o.belt, { rough: 0.5, wrap: 0.1, sss: 0, cc: 0.3 }),
      hat: M(o.hat, { rough: 0.85, sheen: 0.5, bump: weaveBump(), bs: 0.6, wrap: 0.3, sss: 0.15 }),
      band: M(o.hatBand, { rough: 0.7, wrap: 0.2, sss: 0.1 }),
      hair: M(o.hair, { rough: 0.55, sheen: 0.8, wrap: 0.2, sss: 0.1 }),
      sclera: M('#e6dccb', { rough: 0.3, wrap: 0.2, sss: 0.2, cc: 1.0 }),
      iris: M(o.eye, { rough: 0.25, wrap: 0, cc: 1.0 }),
      pupil: new THREE.MeshStandardMaterial({ color: '#050403', roughness: 0.2 }),
      glint: new THREE.MeshBasicMaterial({ color: new THREE.Color(1, 0.96, 0.9).multiplyScalar(3.0), toneMapped: false }),
      mouthIn: new THREE.MeshStandardMaterial({ color: '#3a0e12', roughness: 0.6 }),
      lip: M('#8a3f33', { rough: 0.45, wrap: 0.3, sss: 0.4 }),
      brow: M(o.hair, { rough: 0.6, wrap: 0, sss: 0 }),
      metal: M('#8d9096', { rough: 0.3, metal: 0.9, wrap: 0 }),
      rubber: M('#1a1b1e', { rough: 0.7, wrap: 0 }),
      glass: new THREE.MeshPhysicalMaterial({ color: '#16303a', roughness: 0.04, metalness: 0.1, clearcoat: 1, clearcoatRoughness: 0.02, envMapIntensity: 2.2 }),
    };
    this.mat.skinDS = M(o.skin, { rough: 0.52, bump: skinBump(), bs: 0.35, wrap: 0.45, sss: 0.9, cc: 0.12 }); this.mat.skinDS.side = THREE.DoubleSide;
    this.mat.hatDS = M(o.hat, { rough: 0.85, sheen: 0.5, bump: weaveBump(), bs: 0.6, wrap: 0.3, sss: 0.15 }); this.mat.hatDS.side = THREE.DoubleSide;
    const add = (parent, geo, mat, p = [0, 0, 0], s = [1, 1, 1]) => { const m = new THREE.Mesh(geo, mat); m.position.set(...p); m.scale.set(...s); m.castShadow = m.receiveShadow = true; parent.add(m); return m; };
    const capsule = (r, len, mat, parent = g) => { const m = add(parent, new THREE.CapsuleGeometry(r, Math.max(len - 2 * r, 0.001), 6, 16), mat); m.userData.len = len; return m; };
    this.add = add;
    // ---- dimensions
    const L = this.L = { hip: 0.105, thigh: 0.385, shin: 0.37, ankle: 0.075, shoulderX: 0.215, shoulderY: 0.42, upper: 0.29, fore: 0.27, neckY: 0.56, headR: [0.205, 0.225, 0.2] };
    // ---- torso (a lathe through a spline: soft barrel) + pelvis + belt
    const prof = new THREE.SplineCurve([[0.0, -0.05], [0.1, -0.048], [0.17, -0.035], [0.188, 0.03], [0.196, 0.14], [0.206, 0.26], [0.208, 0.36], [0.2, 0.43], [0.172, 0.49], [0.115, 0.53], [0.06, 0.552], [0.0, 0.56]].map(([r, y]) => new THREE.Vector2(r, y))).getPoints(48);
    this.torso = add(g, new THREE.LatheGeometry(prof, 40), this.mat.shirt, [0, 0, 0], [1, 1, 0.78]);
    this.pelvis = add(g, new THREE.SphereGeometry(1, 28, 18), this.mat.pants, [0, 0, 0], [0.192, 0.165, 0.145]);
    this.beltM = add(g, new THREE.TorusGeometry(0.183, 0.018, 10, 40), this.mat.belt); this.beltM.rotation.x = Math.PI / 2; this.beltM.scale.set(1, 0.78, 1);
    this.buckle = add(g, new THREE.BoxGeometry(0.045, 0.035, 0.012), this.mat.metal);
    this.neck = add(g, new THREE.CylinderGeometry(0.055, 0.065, 0.12, 20), this.mat.skin);
    this.collar = add(g, new THREE.TorusGeometry(0.078, 0.024, 12, 32), this.mat.shirt); this.collar.scale.set(1, 0.9, 1);
    this.placket = add(g, new THREE.CapsuleGeometry(0.0065, 0.42, 4, 8), this.mat.pants);
    this.buttons = [0.0, 0.11, 0.22, 0.33].map(() => add(g, new THREE.SphereGeometry(0.012, 10, 8), this.mat.belt));
    // ---- limbs
    const mkArm = (side) => ({ side, sh: add(g, new THREE.SphereGeometry(0.06, 20, 14), this.mat.shirt), up: capsule(0.06, L.upper, this.mat.shirt), el: add(g, new THREE.SphereGeometry(0.052, 18, 12), this.mat.skin), fo: capsule(0.047, L.fore, this.mat.skin), cuff: add(g, new THREE.TorusGeometry(0.058, 0.016, 10, 28), this.mat.shirt),
      hand: add(g, new THREE.SphereGeometry(0.058, 20, 14), this.mat.skin, [0, 0, 0], [0.9, 1, 1.1]), thumb: add(g, new THREE.SphereGeometry(0.026, 12, 10), this.mat.skin) });
    const mkLeg = (side) => ({ side, hp: add(g, new THREE.SphereGeometry(0.088, 20, 14), this.mat.pants), th: capsule(0.086, L.thigh, this.mat.pants), kn: add(g, new THREE.SphereGeometry(0.073, 18, 12), this.mat.pants), sh: capsule(0.068, L.shin, this.mat.pants),
      foot: add(g, new THREE.CapsuleGeometry(0.064, 0.14, 6, 16), this.mat.boots), boot: capsule(0.074, 0.19, this.mat.boots), cuff: add(g, new THREE.TorusGeometry(0.07, 0.016, 10, 24), this.mat.pants) });
    this.armL = mkArm(1); this.armR = mkArm(-1); this.legL = mkLeg(1); this.legR = mkLeg(-1);
    for (const l of [this.legL, this.legR]) l.foot.rotation.order = 'YXZ';
    if (o.shorts) {
      this.mat.sock = M(o.sock, { rough: 0.8, sheen: 0.5, bump: weaveBump(), bs: 0.4, wrap: 0.3, sss: 0.2 }); this.mat.sockStripe = M(o.sockStripe, { rough: 0.7, wrap: 0.2, sss: 0.1 });
      if (o.shoeColor) this.mat.boots.color.set(o.shoeColor);
      for (const l of [this.legL, this.legR]) {
        l.th.material = this.mat.skin; l.kn.material = this.mat.skin; l.sh.material = this.mat.skin; l.boot.material = this.mat.sock; l.cuff.material = this.mat.sockStripe;
        l.th2 = capsule(0.108, L.thigh * 0.62, this.mat.pants); l.hp.material = this.mat.pants;
      }
    }
    // ---- optional outfit parts
    this.coatM = null; this.tieM = null;
    if (o.coat) {
      const cm = M(o.coatColor || o.shirt, { rough: 0.8, sheen: 0.5, bump: weaveBump(), bs: 0.5, wrap: 0.3, sss: 0.2 }); cm.side = THREE.DoubleSide; this.mat.coat = cm;
      const len = o.coat, spread = 0.2 + len * 0.13;
      const prof = new THREE.SplineCurve([[spread + 0.012, -len], [spread - 0.01, -len * 0.7], [0.222, -len * 0.35], [0.205, -len * 0.08], [0.2, 0.025]].map(([r, y]) => new THREE.Vector2(r, y))).getPoints(32);
      this.coatM = add(g, new THREE.LatheGeometry(prof, 40), cm, [0, 0, 0], [1, 1, 0.82]);
      this.lapels = [1, -1].map(sd => { const m = add(g, new THREE.BoxGeometry(0.075, 0.32, 0.012), cm); m.userData.sd = sd; return m; });
    }
    if (o.tie) { const tm = M(o.tie, { rough: 0.5, wrap: 0.2, sss: 0.1, sheen: 0.6 }); this.tieM = add(g, new THREE.BoxGeometry(0.04, 0.2, 0.012), tm); this.knotM = add(g, new THREE.SphereGeometry(0.026, 14, 10), tm, [0, 0, 0], [1, 0.8, 0.8]); }
    if (o.collarColor) this.collar.material = M(o.collarColor, { rough: 0.6, wrap: 0.3, sss: 0.2 });
    // ---- head
    const head = this.head = new THREE.Group(); g.add(head);
    const R = L.headR;
    this.skull = add(head, new THREE.SphereGeometry(1, 56, 36), this.mat.skin, [0, 0, 0], R);
    this.nose = add(head, new THREE.SphereGeometry(0.044, 24, 16), this.mat.skin, [0, -0.028, 0.196], [1, 0.95, 1.05]);
    this.earL = add(head, new THREE.SphereGeometry(0.05, 16, 12), this.mat.skin, [0.2, -0.005, -0.005], [0.45, 1, 0.8]);
    this.earR = add(head, new THREE.SphereGeometry(0.05, 16, 12), this.mat.skin, [-0.2, -0.005, -0.005], [0.45, 1, 0.8]);
    this.hairBack = add(head, new THREE.SphereGeometry(1, 96, 48, 0, Math.PI * 2, 0, Math.PI * 0.6), this.mat.hair, [0, 0.012, -0.022], [R[0] * 1.045, R[1] * 1.04, R[2] * 1.045]);
    this.hairBack.rotation.x = -0.35;
    this.cheekL = add(head, new THREE.SphereGeometry(0.05, 16, 12), this.mat.skin, [0.095, -0.07, 0.15], [1, 0.8, 0.6]);
    this.cheekR = add(head, new THREE.SphereGeometry(0.05, 16, 12), this.mat.skin, [-0.095, -0.07, 0.15], [1, 0.8, 0.6]);
    this.eyes = [1, -1].map((side) => {
      const er = 0.043, root = new THREE.Group(); root.position.set(0.078 * side, 0.035, 0.152); head.add(root);
      const ball = new THREE.Group(); root.add(ball);
      add(ball, new THREE.SphereGeometry(er, 32, 22), this.mat.sclera);
      add(ball, new THREE.SphereGeometry(er * 0.6, 24, 16), this.mat.iris, [0, 0, er * 0.8], [1, 1, 0.5]);
      add(ball, new THREE.SphereGeometry(er * 0.32, 18, 12), this.mat.pupil, [0, 0, er * 1.0], [1, 1, 0.4]);
      const gl = add(ball, new THREE.SphereGeometry(er * 0.1, 10, 8), this.mat.glint, [er * 0.2, er * 0.22, er * 1.1]); gl.castShadow = false;
      const lid = new THREE.Mesh(new THREE.SphereGeometry(er * 1.08, 28, 14, 0, Math.PI * 2, 0, Math.PI / 2), this.mat.skinDS); lid.castShadow = lid.receiveShadow = true; root.add(lid);
      const brow = add(head, new THREE.CapsuleGeometry(0.0125, 0.07, 4, 10), this.mat.brow, [0.08 * side, 0.108, 0.168]); brow.rotation.z = Math.PI / 2;
      return { side, root, ball, lid, brow };
    });
    // mouth: a lip curve that is rebuilt only when the expression changes, plus a dark inner mouth
    this.lipM = new THREE.Mesh(new THREE.BufferGeometry(), this.mat.lip); this.lipM.castShadow = false; head.add(this.lipM);
    this.mouthIn = add(head, new THREE.SphereGeometry(1, 20, 12), this.mat.mouthIn); this.mouthIn.castShadow = false;
    this.stacheM = new THREE.Group(); head.add(this.stacheM);
    if (o.stache) for (const s of [1, -1]) { const m = add(this.stacheM, new THREE.CapsuleGeometry(0.015, 0.06, 4, 10), this.mat.hair, [0.038 * s, -0.068, 0.188]); m.rotation.z = Math.PI / 2 - 0.25 * s; }
    // hat
    this.hatG = new THREE.Group(); head.add(this.hatG); this.hatG.visible = !!o.hatOn && o.hatType !== 'none';
    const lathe = (pts, mat, seg = 56) => add(this.hatG, new THREE.LatheGeometry(new THREE.SplineCurve(pts.map(([r, y]) => new THREE.Vector2(r, y))).getPoints(60), seg), mat);
    if (o.hatType === 'safari') {
      lathe([[0.0, 0.178], [0.07, 0.17], [0.135, 0.152], [0.166, 0.11], [0.178, 0.045], [0.198, 0.0], [0.27, -0.006], [0.33, -0.024], [0.352, -0.04], [0.345, -0.047], [0.28, -0.03], [0.2, -0.016], [0.0, -0.01]], this.mat.hatDS);
      add(this.hatG, new THREE.CylinderGeometry(0.172, 0.183, 0.04, 48, 1, true), this.mat.band, [0, 0.052, 0]);
      this.hatG.position.set(0, 0.155, -0.004);
    } else if (o.hatType === 'trilby') {
      lathe([[0.0, 0.142], [0.06, 0.138], [0.118, 0.126], [0.156, 0.1], [0.172, 0.06], [0.178, 0.02], [0.2, 0.0], [0.255, -0.01], [0.3, -0.03], [0.312, -0.05], [0.304, -0.056], [0.255, -0.036], [0.19, -0.018], [0.0, -0.012]], this.mat.hatDS);
      add(this.hatG, new THREE.CylinderGeometry(0.173, 0.181, 0.036, 44, 1, true), this.mat.band, [0, 0.034, 0]);
      this.hatG.position.set(0, 0.168, -0.006); this.hatG.rotation.set(0.07, 0, -0.06);
    } else if (o.hatType === 'cap') {                                                  // flat cap: a squashed dome with a short peak
      const dome = add(this.hatG, new THREE.SphereGeometry(1, 44, 22, 0, Math.PI * 2, 0, Math.PI / 2), this.mat.hatDS, [0, 0, 0.012], [0.222, 0.092, 0.246]);
      add(this.hatG, new THREE.SphereGeometry(1, 28, 14), this.mat.hatDS, [0, -0.004, 0.2], [0.15, 0.013, 0.105]).rotation.x = 0.3;
      add(this.hatG, new THREE.SphereGeometry(0.014, 12, 8), this.mat.hatDS, [0, 0.092, 0.012]);
      this.hatG.position.set(0, 0.162, -0.012); this.hatG.rotation.x = -0.1;
    } else if (o.hatType === 'bobby') {                                                // custodian helmet
      const hm = M(o.hat, { rough: 0.34, cc: 0.8, wrap: 0.15, sss: 0.05 }); hm.side = THREE.DoubleSide;
      lathe([[0.0, 0.29], [0.035, 0.285], [0.08, 0.268], [0.125, 0.232], [0.16, 0.175], [0.186, 0.105], [0.2, 0.045], [0.208, 0.004], [0.228, -0.01], [0.24, -0.022], [0.234, -0.03], [0.206, -0.016], [0.0, -0.012]], hm);
      add(this.hatG, new THREE.CapsuleGeometry(0.011, 0.26, 4, 8), hm, [0, 0.285, 0]).rotation.x = Math.PI / 2;
      add(this.hatG, new THREE.SphereGeometry(0.026, 16, 12), this.mat.metal, [0, 0.312, 0.0]);
      const bd = add(this.hatG, new THREE.CylinderGeometry(0.04, 0.04, 0.01, 8), this.mat.metal, [0, 0.085, 0.188]); bd.rotation.x = Math.PI / 2 - 0.3;
      add(this.hatG, new THREE.SphereGeometry(0.014, 12, 8), this.mat.band, [0, 0.087, 0.196]);
      this.hatG.position.set(0, 0.158, -0.008);
    }
    // binoculars (held by both hands; the lens end points along +z)
    const B = this.binoG = new THREE.Group(); B.visible = !!o.bino; g.add(B);
    for (const s of [1, -1]) {
      const bar = add(B, new THREE.CylinderGeometry(0.034, 0.038, 0.17, 20), this.mat.rubber, [0.07 * s, 0, 0.0]); bar.rotation.x = Math.PI / 2;
      const obj = add(B, new THREE.CylinderGeometry(0.047, 0.043, 0.06, 24), this.mat.rubber, [0.07 * s, 0, 0.1]); obj.rotation.x = Math.PI / 2;
      const lens = add(B, new THREE.CylinderGeometry(0.041, 0.041, 0.006, 24), this.mat.glass, [0.07 * s, 0, 0.133]); lens.rotation.x = Math.PI / 2;
      const eye = add(B, new THREE.CylinderGeometry(0.027, 0.032, 0.045, 20), this.mat.rubber, [0.07 * s, 0, -0.105]); eye.rotation.x = Math.PI / 2;
      const ring = add(B, new THREE.TorusGeometry(0.036, 0.006, 8, 24), this.mat.metal, [0.07 * s, 0, 0.07]);
    }
    add(B, new THREE.BoxGeometry(0.1, 0.035, 0.09), this.mat.metal, [0, 0.012, 0.0]);
    this.strapL = capsule(0.007, 0.3, this.mat.belt); this.strapR = capsule(0.007, 0.3, this.mat.belt);
    this._lipKey = ''; this._tmp = {};
    g.traverse(m => { if (m.isMesh) { m.frustumCulled = false; } });
    this.pose({});
  }

  // look-at in the character's local frame -> yaw/pitch (radians)
  _ang(v) { return { yaw: Math.atan2(v.x, v.z), pitch: Math.atan2(v.y, Math.hypot(v.x, v.z)) }; }

  pose(P = {}) {
    const o = this.o, L = this.L, g = this.group;
    const p = Object.assign({ t: 0, walk: 0, phase: 0, lean: 0, twist: 0, roll: 0, look: null, lookLocal: null, headYaw: 0, headPitch: 0, headTilt: 0, eyeYaw: 0, eyePitch: 0,
      blink: 0, lid: 0, winkL: 0, winkR: 0, sit: 0, brow: 0, browTilt: 0, smile: 0.3, open: 0, mouthW: 1, squash: 0, crouch: 0, handL: null, handR: null, handLk: 1, handRk: 1, bino: 0, binoHold: 1, binoOn: false, stride: 0.21, tiltBody: 0 }, P);
    const t = p.t, w = p.walk;
    // --- idle life: breathing and a slow weight shift, never perfectly still
    const breath = Math.sin(t * 2.1) * 0.5 + 0.5, sway = Math.sin(t * 0.8 + 1.3);
    // --- legs
    const A = p.stride, GA = gait(p.phase, A, 0.09), GB = gait(p.phase + 0.5, A, 0.09);
    const bob = w * 0.03 * (0.5 - 0.5 * Math.cos(4 * Math.PI * p.phase));
    const hipY = lerp(lerp(0.805, 0.782, w) + bob - p.crouch * 0.2, 0.5, p.sit);
    const pelvis = V(sway * 0.008 * (1 - w) + p.tiltBody * 0.0, hipY + 0.02, 0);
    const pelvisQ = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, w * 0.07 * Math.sin(2 * Math.PI * p.phase), w * 0.05 * Math.sin(2 * Math.PI * p.phase) + sway * 0.01 * (1 - w)));
    const tq = new THREE.Quaternion().setFromEuler(new THREE.Euler(p.lean + Math.sin(t * 2.1) * 0.006, p.twist - w * 0.1 * Math.sin(2 * Math.PI * p.phase), p.roll - w * 0.04 * Math.sin(2 * Math.PI * p.phase), 'YXZ'));
    const tPos = (x, y, z) => V(x, y, z).applyQuaternion(tq).add(pelvis);
    this.pelvis.position.copy(pelvis).add(V(0, -0.085, 0).applyQuaternion(pelvisQ)); this.pelvis.quaternion.copy(pelvisQ);
    this.torso.position.copy(pelvis); this.torso.quaternion.copy(tq);
    this.torso.scale.set(1 + 0.012 * breath, (1 + 0.014 * breath) * (1 - p.squash * 0.1), 0.78 * (1 + 0.016 * breath));
    this.beltM.position.copy(tPos(0, -0.025, 0)); this.beltM.quaternion.copy(tq).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0)));
    this.buckle.position.copy(tPos(0, -0.025, 0.183 * 0.78 + 0.01)); this.buckle.quaternion.copy(tq);
    this.collar.position.copy(tPos(0, 0.545, 0.012)); this.collar.quaternion.copy(tq).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2 - 0.25, 0, 0)));
    this.placket.position.copy(tPos(0, 0.27, 0.0)); this.placket.quaternion.copy(tq);
    this.buttons.forEach((b, i) => { const yy = 0.1 + i * 0.1, zz = 0.206 * 0.78 * Math.sqrt(Math.max(0.2, 1 - ((yy - 0.3) / 0.45) ** 2 * 0.2)); b.position.copy(tPos(0, yy, zz + 0.002)); });
    for (const [leg, G, side] of [[this.legL, GA, 1], [this.legR, GB, -1]]) {
      const hip = pelvis.clone().add(V(L.hip * side, -0.02, 0).applyQuaternion(pelvisQ));
      const ank = V(L.hip * 1.05 * side, L.ankle + w * G.y * (1 - p.sit), lerp(w * G.z, 0.4, p.sit));
      const r = ik2(hip, ank, L.thigh, L.shin, V(0.08 * side, 0, 1));
      leg.hp.position.copy(hip); leg.kn.position.copy(r.mid);
      place(leg.th, hip, r.mid); place(leg.sh, r.mid, r.end);
      leg.foot.position.set(r.end.x, r.end.y - 0.011, r.end.z + 0.06);
      { const up = r.mid.clone().sub(r.end).normalize(); place(leg.boot, r.end.clone().addScaledVector(up, 0.17), r.end.clone().addScaledVector(up, -0.015)); leg.cuff.position.copy(r.end).addScaledVector(up, 0.19); leg.cuff.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), up); }
      leg.foot.scale.set(1.05, 1, 0.9); leg.foot.rotation.set(Math.PI / 2 - w * 0.35 * G.swing, 0, 0);
      if (o.shorts) {
        const up = r.mid.clone().sub(r.end).normalize();
        place(leg.th2, hip, hip.clone().lerp(r.mid, 0.64)); place(leg.boot, r.end.clone().addScaledVector(up, 0.31), r.end.clone().addScaledVector(up, -0.015));
        leg.cuff.position.copy(r.end).addScaledVector(up, 0.3); leg.cuff.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), up);
      }
    }
    if (this.coatM) {
      this.coatM.position.copy(pelvis).add(V(0, 0.02, 0)); this.coatM.quaternion.copy(tq);
      const fl = w * 0.05 * Math.sin(4 * Math.PI * p.phase); this.coatM.rotation.x += fl; this.coatM.scale.set(1 + w * 0.03 * Math.sin(4 * Math.PI * p.phase + 1), 1 - p.crouch * 0.25 - p.sit * 0.4, 0.98);
      for (const m of this.lapels) { const sd = m.userData.sd; m.position.copy(tPos(0.07 * sd, 0.42, 0.158)); m.quaternion.copy(tq).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, -0.22 * sd))); }
    }
    if (this.tieM) { this.tieM.position.copy(tPos(0, 0.4, 0.166)); this.tieM.quaternion.copy(tq); this.knotM.position.copy(tPos(0, 0.505, 0.158)); this.knotM.quaternion.copy(tq); }
    // --- head & face (local to the head group)
    const neckTop = tPos(0, L.neckY, 0.0);
    this.neck.position.copy(tPos(0, L.neckY - 0.02, 0.005)); this.neck.quaternion.copy(tq);
    let hy = p.headYaw, hp = p.headPitch, lookLoc = null;
    if (p.look || p.lookLocal) {
      g.updateMatrixWorld(true);
      lookLoc = p.lookLocal ? p.lookLocal.clone() : g.worldToLocal(p.look.clone());
      const a = this._ang(lookLoc.clone().sub(neckTop.clone().add(V(0, 0.2, 0.0))));
      hy += clamp(a.yaw, -1.25, 1.25) * 0.75; hp += clamp(-a.pitch, -0.6, 0.6) * 0.7;
    }
    const noiseY = Math.sin(t * 0.7) * 0.03 + Math.sin(t * 1.9) * 0.012, noiseP = Math.sin(t * 0.55 + 2) * 0.02;
    const hq = new THREE.Quaternion().setFromEuler(new THREE.Euler(hp + noiseP + p.lean * 0.4 * -1, hy + noiseY, p.headTilt + sway * 0.015, 'YXZ'));
    this.head.quaternion.copy(hq); this.head.position.copy(neckTop).add(V(0, 0.2, 0.012).applyQuaternion(hq));
    this.head.scale.set(1 + p.squash * 0.06, 1 - p.squash * 0.09, 1 + p.squash * 0.06);
    // eyes
    const headWorldTarget = lookLoc ? lookLoc.clone().applyQuaternion(hq.clone().invert()).sub(this.head.position.clone().applyQuaternion(hq.clone().invert())) : V(0, 0, 3);
    for (const e of this.eyes) {
      const d = headWorldTarget.clone().sub(e.root.position); const a = this._ang(d);
      const ey = clamp(a.yaw + p.eyeYaw, -0.55, 0.55), ep = clamp(-a.pitch + p.eyePitch, -0.45, 0.45);
      e.ball.rotation.set(ep * 0.9, ey * 0.9, 0, 'YXZ');
      const closed = clamp(p.blink + p.lid + (e.side > 0 ? p.winkL : p.winkR), 0, 1);
      e.lid.rotation.x = lerp(D(-52), D(62), closed) - ep * 0.55 * (1 - closed);
      e.brow.position.set(0.08 * e.side, 0.108 + p.brow * 0.026, 0.168 - Math.abs(p.brow) * 0.004);
      e.brow.rotation.z = Math.PI / 2 + (e.side > 0 ? 1 : -1) * p.browTilt * 0.45;
      e.brow.rotation.y = -e.side * 0.1;
    }
    // mouth
    const key = [p.smile.toFixed(2), p.open.toFixed(2), p.mouthW.toFixed(2)].join();
    if (key !== this._lipKey) {
      this._lipKey = key; const wd = 0.05 * p.mouthW, y0 = -0.098, pts = [];
      for (let i = 0; i <= 14; i++) {
        const x = lerp(-wd, wd, i / 14), uu = x / wd;
        const y = y0 + p.smile * 0.032 * (uu * uu - 0.35) ;
        const z = 0.2 * Math.sqrt(Math.max(0.02, 1 - (x / L.headR[0]) ** 2 - (y / L.headR[1]) ** 2)) + 0.003;
        pts.push(V(x, y, z));
      }
      this.lipM.geometry.dispose(); this.lipM.geometry = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 24, 0.0085, 6, false);
      const zz = pts[7].z;
      this.mouthIn.visible = p.open > 0.03;
      this.mouthIn.position.set(0, y0 - p.open * 0.022 + p.smile * -0.003, zz - 0.004);
      this.mouthIn.scale.set(wd * 0.9, 0.006 + p.open * 0.034, 0.012);
    }
    this.stacheM.position.y = 0;
    // --- arms
    const sh = [tPos(L.shoulderX, L.shoulderY, 0), tPos(-L.shoulderX, L.shoulderY, 0)];
    const arms = [this.armL, this.armR], hands = [p.handL, p.handR], ks = [p.handLk, p.handRk];
    const bn = this.binoG;
    if (p.binoOn) {
      const rest = V(0, 1.04, 0.27), eyeP = this.head.position.clone().add(V(0, 0.035, 0.345).applyQuaternion(hq));
      const k = ss(0, 1, p.bino);
      bn.position.copy(rest).lerp(eyeP.add(V(0, 0, 0.0)), k);
      const qRest = new THREE.Quaternion().setFromEuler(new THREE.Euler(0.55, 0, 0));
      bn.quaternion.copy(qRest).slerp(hq, k);
      bn.visible = true;
      for (const [st, sd] of [[this.strapL, 1], [this.strapR, -1]]) { st.visible = true; place(st, tPos(0.062 * sd, L.neckY - 0.03, 0.0), V(0.07 * sd, 0.03, -0.03).applyQuaternion(bn.quaternion).add(bn.position)); }
    } else { bn.visible = false; this.strapL.visible = this.strapR.visible = false; }
    arms.forEach((a, i) => {
      const side = a.side, s = sh[i];
      // default: relaxed hang with a swing that opposes the leg on the same side
      const sw = w * 0.2 * Math.sin(2 * Math.PI * (p.phase + (side > 0 ? 0.5 : 0)));
      const hang = tPos(side * (L.shoulderX + 0.055), L.shoulderY - 0.52, 0.02 + sw);
      let tgt = hang, pole = V(side * 0.5, -0.4, -0.7), kk = 0;
      if (p.binoOn) {                                              // the hands hold the barrels; binoHold says how firmly (0 = arms free)
        tgt = V(side * 0.125, -0.02, -0.01).applyQuaternion(bn.quaternion).add(bn.position);
        pole = V(side * 0.9, -0.1 + 0.5 * ss(0.3, 1, p.bino), -0.5); kk = p.binoHold;
      }
      const goal = hang.clone().lerp(tgt, kk);
      if (hands[i]) { goal.lerp(hands[i].pos, ks[i]); if (hands[i].pole) pole = hands[i].pole.clone(); }   // an explicit hand target wins (tipping the hat)
      const r = ik2(s, goal, L.upper, L.fore, pole);
      a.sh.position.copy(s); a.el.position.copy(r.mid); place(a.up, s, r.mid); place(a.fo, r.mid, r.end);
      a.cuff.position.copy(s).lerp(r.mid, 0.86); a.cuff.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), r.mid.clone().sub(s).normalize());
      a.hand.position.copy(r.end).add(r.end.clone().sub(r.mid).normalize().multiplyScalar(0.05));
      a.hand.quaternion.setFromUnitVectors(Yv, r.end.clone().sub(r.mid).normalize());
      a.thumb.position.copy(a.hand.position).add(V(-side * 0.045, 0.0, 0.025));
    });
  }
}
