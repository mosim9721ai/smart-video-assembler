// "Pickles": a stylised black-and-white collie-cross for the cine renderer. Big head and eyes, floppy ears,
// a bushy tail, four IK legs with a walk / trot cycle, sniffing, sitting, and a collar with a name tag,
// a medal and a lead. Everything is a pure function of the pose, like src/cine_chars.js.
import * as THREE from 'three';
import { softShade, noiseTexture, rampOf } from './cine_kit.js';
import { ik2, place, gait } from './cine_chars.js';

const { clamp, lerp } = THREE.MathUtils;
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const ss = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
let _fur = null;
const furBump = () => _fur || (_fur = noiseTexture(256, { seed: 12, scale: 60, oct: 2, fine: 0.7, srgb: false, ramp: rampOf([[0, [96, 96, 96]], [1, [176, 176, 176]]]), repeat: 4 }));
function tagTexture(text) {
  const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d');
  x.fillStyle = '#e7b94a'; x.fillRect(0, 0, 128, 128); x.fillStyle = '#7a5410'; x.font = 'bold 22px sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle';
  x.fillText(text, 64, 52); x.font = '34px sans-serif'; x.fillText('\u2665', 64, 92);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

// a tapered capsule: radius r1 at the top end, r2 at the bottom end, total length len, centred on the origin
function taperGeo(r1, r2, len) {
  const pts = [], n = 8, h = len / 2;
  for (let i = 0; i <= n; i++) { const a = (i / n) * Math.PI / 2; pts.push(new THREE.Vector2(Math.cos(a) * r2, -h + r2 - Math.sin(a) * r2)); }       // bottom cap (from the tip up)
  pts.length = 0;
  for (let i = 0; i <= n; i++) { const a = (i / n) * Math.PI / 2; pts.push(new THREE.Vector2(Math.sin(a) * r2, -h + r2 - Math.cos(a) * r2)); }
  pts.push(new THREE.Vector2(lerp(r2, r1, 0.5), 0));
  for (let i = 0; i <= n; i++) { const a = (i / n) * Math.PI / 2; pts.push(new THREE.Vector2(Math.cos(a) * r1, h - r1 + Math.sin(a) * r1)); }
  return new THREE.LatheGeometry(pts, 20);
}

export class Dog {
  constructor(opts = {}) {
    const o = this.o = Object.assign({ black: '#2d2c33', white: '#ece6da', eye: '#2a1608', nose: '#0d0d10', tongue: '#d9667a', collar: '#c0332a', scale: 1, name: 'PICKLES' }, opts);
    const g = this.group = new THREE.Group(); g.scale.setScalar(o.scale);
    const fur = (color, extra = {}) => softShade(new THREE.MeshPhysicalMaterial(Object.assign({ color, roughness: 0.78, sheen: 1, sheenColor: new THREE.Color(color).lerp(new THREE.Color('#ffffff'), 0.35), sheenRoughness: 0.4, bumpMap: furBump(), bumpScale: 0.6 }, extra)), { wrap: 0.35, amount: 0.25 });
    this.mat = { black: fur(o.black), white: fur(o.white), nose: new THREE.MeshPhysicalMaterial({ color: o.nose, roughness: 0.25, clearcoat: 1 }),
      eye: new THREE.MeshPhysicalMaterial({ color: '#050405', roughness: 0.08, clearcoat: 1, clearcoatRoughness: 0.03 }), iris: new THREE.MeshPhysicalMaterial({ color: '#9a5a22', roughness: 0.15, clearcoat: 1, clearcoatRoughness: 0.03 }), eyeW: new THREE.MeshPhysicalMaterial({ color: '#efe9dc', roughness: 0.2, clearcoat: 1 }), glint: new THREE.MeshBasicMaterial({ color: new THREE.Color(1, 0.97, 0.92).multiplyScalar(3), toneMapped: false }),
      tongue: new THREE.MeshStandardMaterial({ color: o.tongue, roughness: 0.4 }), inner: new THREE.MeshStandardMaterial({ color: '#3a0d12', roughness: 0.6 }),
      collar: new THREE.MeshPhysicalMaterial({ color: o.collar, roughness: 0.45, clearcoat: 0.4 }), tag: new THREE.MeshPhysicalMaterial({ map: tagTexture(o.name), metalness: 0.7, roughness: 0.3 }),
      medal: new THREE.MeshPhysicalMaterial({ color: '#d9dde6', metalness: 1, roughness: 0.2 }), ribbon: new THREE.MeshStandardMaterial({ color: '#2a56c8', roughness: 0.6 }), lead: new THREE.MeshStandardMaterial({ color: '#6b4220', roughness: 0.7 }) };
    const add = (parent, geo, mat, p = [0, 0, 0], s = [1, 1, 1]) => { const m = new THREE.Mesh(geo, mat); m.position.set(...p); m.scale.set(...s); m.castShadow = m.receiveShadow = true; parent.add(m); return m; };
    const ball = (parent, mat, r, p, s) => add(parent, new THREE.SphereGeometry(r, 32, 20), mat, p, s);
    const capsule = (r, len, mat, r2 = r) => { const m = add(g, taperGeo(r, r2, len), mat); m.userData.len = len; return m; };
    // ---- body (rigid, pivots at the hips so the dog can sit)
    const body = this.body = new THREE.Group(); g.add(body);
    this.barrel = ball(body, this.mat.black, 1, [0, 0.07, 0.05], [0.145, 0.165, 0.36]);
    this.chest = ball(body, this.mat.black, 1, [0, 0.03, 0.4], [0.15, 0.19, 0.18]);
    this.blaze = ball(body, this.mat.white, 1, [0, 0.015, 0.545], [0.085, 0.14, 0.05]);
    this.rump = ball(body, this.mat.black, 1, [0, 0.06, -0.03], [0.14, 0.16, 0.17]);
    this.neck = capsule(0.088, 0.2, this.mat.black, 0.068); this.collarM = add(g, new THREE.TorusGeometry(0.083, 0.012, 10, 28), this.mat.collar);
    this.tag = add(g, new THREE.CylinderGeometry(0.02, 0.02, 0.005, 20), this.mat.tag); this.tag.rotation.x = Math.PI / 2;
    this.medalG = new THREE.Group(); g.add(this.medalG); this.medalG.visible = false;
    add(this.medalG, new THREE.CylinderGeometry(0.03, 0.03, 0.006, 28), this.mat.medal).rotation.x = Math.PI / 2;
    add(this.medalG, new THREE.BoxGeometry(0.018, 0.07, 0.004), this.mat.ribbon, [0, 0.045, 0]);
    // ---- head
    const head = this.head = new THREE.Group(); g.add(head); head.userData.k = 1.18;
    this.skull = ball(head, this.mat.black, 1, [0, 0, 0], [0.122, 0.112, 0.126]);
    this.snout = ball(head, this.mat.white, 1, [0, -0.03, 0.115], [0.056, 0.048, 0.09]);
    this.stripe = ball(head, this.mat.white, 1, [0, 0.086, 0.07], [0.02, 0.02, 0.085]);
    this.nose = ball(head, this.mat.nose, 0.03, [0, -0.012, 0.2], [1.1, 0.85, 0.9]);
    this.jaw = new THREE.Group(); this.jaw.position.set(0, -0.052, 0.045); head.add(this.jaw);
    add(this.jaw, new THREE.SphereGeometry(1, 20, 12), this.mat.white, [0, -0.008, 0.06], [0.044, 0.02, 0.075]);
    this.tongueM = add(this.jaw, new THREE.SphereGeometry(1, 16, 10), this.mat.tongue, [0, 0.004, 0.075], [0.028, 0.009, 0.05]);
    this.mouthIn = add(head, new THREE.SphereGeometry(1, 16, 10), this.mat.inner, [0, -0.05, 0.12], [0.04, 0.012, 0.07]); this.mouthIn.visible = false;
    this.eyes = [1, -1].map(side => {
      const e = new THREE.Group(); e.position.set(0.058 * side, 0.028, 0.1); head.add(e);
      ball(e, this.mat.eyeW, 0.036, [0, 0, 0], [1, 1.05, 0.72]);
      ball(e, this.mat.iris, 0.027, [0, 0, 0.021], [1, 1.02, 0.5]);
      ball(e, this.mat.eye, 0.0165, [0, 0, 0.0285], [1, 1.02, 0.45]);
      const gl = ball(e, this.mat.glint, 0.0105, [-0.009 * side, 0.012, 0.036]); gl.castShadow = false;
      ball(e, this.mat.glint, 0.0048, [0.01 * side, -0.01, 0.034]).castShadow = false;
      const lid = add(e, new THREE.SphereGeometry(0.0385, 20, 10, 0, Math.PI * 2, 0, Math.PI / 2), this.mat.black); lid.material = this.mat.black; lid.scale.set(1, 1.05, 0.78);
      const brow = ball(head, new THREE.MeshStandardMaterial({ color: '#c28a4a', roughness: 0.8 }), 0.014, [0.058 * side, 0.074, 0.106], [1.5, 0.8, 0.8]);
      return { side, e, lid, brow };
    });
    this.ears = [1, -1].map(side => { const pv = new THREE.Group(); pv.position.set(0.088 * side, 0.074, -0.02); head.add(pv); const m = add(pv, new THREE.SphereGeometry(1, 20, 12), this.mat.black, [0, 0.05, 0], [0.05, 0.098, 0.017]); return { side, pv, m }; });
    // ---- tail and legs
    this.tail = []; let prev = this.body;
    for (let i = 0; i < 6; i++) { const seg = new THREE.Group(); seg.position.set(0, 0, i === 0 ? 0 : -0.066); prev.add(seg); const rr = 0.028 + 0.03 * Math.sin(Math.PI * (i + 0.8) / 6.6); ball(seg, i === 5 ? this.mat.white : this.mat.black, 1, [0, 0, -0.033], [rr * 0.85, rr, 0.07]); this.tail.push(seg); prev = seg; }
    const mkLeg = (front, side) => ({ front, side, up: capsule(front ? 0.062 : 0.078, 0.17, this.mat.black, front ? 0.05 : 0.056), lo: capsule(front ? 0.047 : 0.05, 0.19, this.mat.white, 0.038), paw: ball(g, this.mat.white, 1, [0, 0, 0], [0.058, 0.036, 0.078]), jt: ball(g, this.mat.black, front ? 0.056 : 0.07) });
    this.legs = [mkLeg(true, 1), mkLeg(true, -1), mkLeg(false, 1), mkLeg(false, -1)];
    // ---- lead
    this.leadM = new THREE.Mesh(new THREE.BufferGeometry(), this.mat.lead); this.leadM.visible = false; this.leadM.castShadow = true; g.add(this.leadM);
    g.traverse(m => { if (m.isMesh) m.frustumCulled = false; });
    this._leadKey = '';
    this.pose({});
  }

  // hand: a point in the dog's local space where the lead is held (or null)
  setLead(handLocal) { this.lead = handLocal; }

  pose(P = {}) {
    const p = Object.assign({ t: 0, walk: 0, phase: 0, run: 0, sit: 0, headDown: 0, sniff: 0, look: null, lookLocal: null, mouth: 0, tongue: 0.5, ears: 0.4, brow: 0, blink: 0, wag: 0.5, tailUp: 0.3, bounce: 0, medal: 0, tilt: 0, lead: null, pitch: 0, crouch: 0, shake: 0, paw: null, pawK: 1 }, P);
    const g = this.group, t = p.t, w = p.walk * (1 - p.sit);
    const A = lerp(0.1, 0.17, p.run), lift = lerp(0.06, 0.1, p.run);
    const bobY = w * lerp(0.012, 0.03, p.run) * Math.abs(Math.sin(2 * Math.PI * p.phase * 1.0)) + p.bounce * 0.12;
    // --- body rig. rest: hips (0, 0.44, -0.2); sitting drops the haunches and pitches the chest up around them
    const sit = ss(0, 1, p.sit);
    const hipY = lerp(0.355, 0.17, sit) - p.crouch * 0.1 + bobY;
    const pitch = -sit * 0.82 + p.pitch + w * 0.02 * Math.sin(4 * Math.PI * p.phase) + p.headDown * 0.1;
    const body = this.body; body.position.set(Math.sin(t * 0.7) * 0.004, hipY, lerp(-0.2, -0.28, sit)); body.rotation.set(pitch, w * 0.05 * Math.sin(2 * Math.PI * p.phase), w * 0.03 * Math.sin(2 * Math.PI * p.phase + 1), 'YXZ');
    body.rotation.z += p.shake * 0.08 * Math.sin(t * 60);
    body.scale.set(1 + 0.012 * Math.sin(t * 2.6), 1 + 0.016 * Math.sin(t * 2.6), 1);
    body.updateMatrix(); const M = body.matrix;
    const B = (x, y, z) => V(x, y, z).applyMatrix4(M);
    // --- legs
    const defs = [[this.legs[0], B(0.085, 0.0, 0.5 - 0.2 + 0.0), 0], [this.legs[1], B(-0.085, 0.0, 0.5 - 0.2), 0.5], [this.legs[2], B(0.085, -0.0, 0.0), 0.5], [this.legs[3], B(-0.085, 0.0, 0.0), 0]];
    for (const [leg, _, off] of defs) {
      const front = leg.front, side = leg.side;
      const root = B(0.088 * side, front ? 0.02 : 0.02, front ? 0.38 : 0.0).add(V(0, 0, 0));
      const G = gait(p.phase + off, A, lift, 0.55);
      const rest = V(0.092 * side, 0.036, front ? 0.18 : -0.2);
      let tgt = rest.clone(); tgt.z += w * G.z * (front ? 1 : 1); tgt.y += w * G.y;
      if (sit > 0) {                                                // sitting: hind paws fold under the hips, front legs stay straight
        const sitRest = front ? V(0.088 * side, 0.032, 0.2) : V(0.12 * side, 0.032, -0.02);
        tgt.lerp(sitRest, sit);
      }
      if (p.paw && leg === this.legs[0]) tgt.lerp(p.paw, p.pawK);     // a raised front paw (wave), applied last so it works while sitting too
      const r = ik2(root, tgt, 0.17, 0.19, front ? V(0, 0.2, -1) : V(0, 0.1, 1));
      leg.jt.position.copy(root); place(leg.up, root, r.mid); place(leg.lo, r.mid, r.end);
      leg.paw.position.set(r.end.x, Math.max(0.034, r.end.y - 0.004), r.end.z + 0.026);
    }
    // --- neck and head: sniffing lowers the nose to the ground and twitches it
    const shoulder = B(0, 0.12, 0.46), nodY = Math.sin(t * 17) * 0.012 * p.sniff, nodZ = Math.sin(t * 13 + 1) * 0.01 * p.sniff;
    const headRest = B(0, lerp(0.2, 0.22, sit) + 0.0, 0.67).add(V(0, bobY * 0.0, 0));
    const down = ss(0, 1, Math.min(p.headDown, 0.66));   // past ~0.66 the nose would go through the pavement
    const hp = headRest.clone().lerp(V(0, 0.13, shoulder.z + 0.2), down); hp.y += nodY; hp.z += nodZ;
    hp.y += w * 0.01 * Math.sin(4 * Math.PI * p.phase);
    let yaw = 0, pit = 0;
    if (p.look || p.lookLocal) { g.updateMatrixWorld(true); const L = p.lookLocal ? p.lookLocal.clone() : g.worldToLocal(p.look.clone()); const d = L.sub(hp); yaw = clamp(Math.atan2(d.x, d.z), -1.1, 1.1); pit = clamp(-Math.atan2(d.y, Math.hypot(d.x, d.z)), -0.7, 0.9); }
    const hq = new THREE.Quaternion().setFromEuler(new THREE.Euler(pit + down * 1.15, yaw, p.tilt, 'YXZ'));
    this.head.position.copy(hp); this.head.quaternion.copy(hq); this.head.scale.setScalar(1.18);
    place(this.neck, shoulder, hp.clone().add(V(0, -0.03, -0.06).applyQuaternion(hq)));
    this.collarM.position.copy(shoulder.clone().lerp(hp, 0.28)); this.collarM.quaternion.setFromUnitVectors(V(0, 0, 1), hp.clone().sub(shoulder).normalize());
    const cdir = hp.clone().sub(shoulder).normalize(), cp = this.collarM.position;
    this.tag.quaternion.setFromUnitVectors(V(0, 1, 0), V(0, 0, 1));
    this.tag.position.copy(cp).addScaledVector(V(0, -1, 0), 0.085).addScaledVector(V(0, 0, 1), 0.02);
    this.medalG.visible = p.medal > 0.01; this.medalG.position.copy(cp).addScaledVector(V(0, -1, 0), 0.1).addScaledVector(V(0, 0, 1), 0.06); this.medalG.scale.setScalar(p.medal);
    // face
    const mo = clamp(p.mouth, 0, 1);
    this.jaw.rotation.x = mo * 0.55; this.mouthIn.visible = mo > 0.05; this.mouthIn.scale.set(0.04, 0.008 + mo * 0.03, 0.07); this.mouthIn.position.set(0, -0.052 - mo * 0.02, 0.12);
    this.tongueM.visible = p.tongue > 0.02 && mo > 0.04; this.tongueM.scale.set(0.028, 0.009, 0.05 + 0.04 * p.tongue); this.tongueM.position.z = 0.075 + 0.03 * p.tongue;
    const cl = clamp(p.blink, 0, 1);
    for (const e of this.eyes) { e.lid.rotation.x = lerp(-1.25, 0.35, cl); e.brow.position.y = 0.074 + p.brow * 0.012; e.brow.rotation.z = e.side * p.brow * 0.25; }
    this.ears.forEach(e => {
      const flop = Math.sin(t * 7 + e.side) * 0.05 * (w + p.sniff) + w * 0.12 * Math.sin(4 * Math.PI * p.phase + 1);
      // ears: 0 = flopped out and down, 1 = perked up; the tips fold forward either way
      e.pv.rotation.set(lerp(0.25, 0.6, p.ears) + flop, e.side * 0.28, -e.side * (lerp(1.4, 0.2, p.ears) + flop * 0.6), 'YXZ');
    });
    // --- tail: wag is a travelling wave down the chain; tailUp raises it
    const wagAmp = 0.5 * p.wag, wf = lerp(5, 11, p.wag);
    this.tail.forEach((seg, i) => { seg.rotation.set(-(i === 0 ? lerp(-0.2, 1.1, p.tailUp) : 0.12 * (0.7 - p.tailUp)), Math.sin(t * wf - i * 0.7) * wagAmp * (i === 0 ? 1.1 : 0.55), 0); });
    if (sit > 0.01) this.tail[0].rotation.x = lerp(this.tail[0].rotation.x, 1.9, sit);   // sitting: the tail rests on the ground behind
    // --- lead from the collar to a hand
    if (p.lead) {
      const a = cp.clone().add(V(0, 0.03, 0)), b = p.lead.clone(), mid = a.clone().lerp(b, 0.5); mid.y -= 0.08 + 0.1 * Math.max(0, 1 - a.distanceTo(b) / 1.2);
      const key = [a, mid, b].map(v => v.toArray().map(x => x.toFixed(3)).join()).join('|');
      if (key !== this._leadKey) { this._leadKey = key; this.leadM.geometry.dispose(); this.leadM.geometry = new THREE.TubeGeometry(new THREE.CatmullRomCurve3([a, mid, b]), 20, 0.0075, 5, false); }
      this.leadM.visible = true;
    } else this.leadM.visible = false;
    this.tailBase = this.tail[0];
  }
  // dog-local position of the nose (for props that follow it)
  nosePos() { return this.nose.getWorldPosition(new THREE.Vector3()); }
}
