// 3D props for the Okavango Delta: acacias, fan palms, rondavels, a thorn-and-pole kraal,
// termite mounds, papyrus, the research camp (tent, truck, table, easel). Primitives + painted textures.
import * as THREE from 'three';
import * as P from '../../src/props.js';
import * as X from './tex.js';

const { lam, mesh, box } = P;
const shadowAll = g => { g.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } }); return g; };

// umbrella thorn acacia: a leaning trunk that forks into a flat-topped canopy
export function acacia(seed = 1, s = 1) {
  const g = new THREE.Group(); const r = X.rng(seed * 13 + 1);
  const bark = lam('#5e4a3e'), fol = new THREE.MeshLambertMaterial({ map: X.foliageTex(seed % 3) }), fol2 = new THREE.MeshLambertMaterial({ color: '#7d9a48' });
  const H = (4.2 + r() * 1.8) * s, lean = (r() - 0.5) * 0.25;
  const trunk = mesh(new THREE.CylinderGeometry(0.14 * s, 0.24 * s, H * 0.55, 7), bark, 0, H * 0.27, 0); trunk.rotation.z = lean; g.add(trunk);
  const top = new THREE.Vector3(-Math.sin(lean) * H * 0.55, H * 0.55, 0);
  const tips = [];
  for (let k = 0; k < 4; k++) {
    const a = k / 4 * Math.PI * 2 + r(), out = (1.4 + r() * 1.1) * s, up = H * (0.36 + r() * 0.12);
    const tip = new THREE.Vector3(top.x + Math.cos(a) * out, top.y + up, Math.sin(a) * out); tips.push(tip);
    const len = tip.distanceTo(top), br = mesh(new THREE.CylinderGeometry(0.05 * s, 0.11 * s, len, 5), bark, 0, 0, 0);
    br.position.copy(top).lerp(tip, 0.5); br.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), tip.clone().sub(top).normalize()); g.add(br);
  }
  // flat canopy: overlapping squashed blobs at the branch tips + a broad top
  for (const tp of tips) for (let k = 0; k < 2; k++) { const b = mesh(new THREE.IcosahedronGeometry((1.2 + r() * 0.6) * s, 1), k ? fol2 : fol, tp.x + (r() - 0.5) * 0.8 * s, tp.y + 0.1 * s, tp.z + (r() - 0.5) * 0.8 * s); b.scale.set(1.3, 0.32, 1.3); g.add(b); }
  const cy = tips.reduce((a, b) => a + b.y, 0) / tips.length;
  const cap = mesh(new THREE.IcosahedronGeometry(2.3 * s, 1), fol, top.x, cy + 0.25 * s, 0); cap.scale.set(1.25, 0.24, 1.15); g.add(cap);
  return shadowAll(g);
}
// fan palm (Hyphaene): slim trunk, a crown of fan leaves
export function fanPalm(seed = 1, s = 1) {
  const g = new THREE.Group(); const r = X.rng(seed * 7 + 5);
  const H = (6.5 + r() * 3) * s, lean = (r() - 0.5) * 0.14;
  const tr = mesh(new THREE.CylinderGeometry(0.13 * s, 0.22 * s, H, 7), lam('#7a6a58'), 0, H / 2, 0); tr.rotation.z = lean; g.add(tr);
  const top = new THREE.Vector3(-Math.sin(lean) * H / 2, H / 2 + Math.cos(lean) * H / 2, 0);
  const skirt = mesh(new THREE.ConeGeometry(0.55 * s, 1.3 * s, 8, 1, true), lam({ color: '#8a7050', side: THREE.DoubleSide }), top.x, top.y - 0.55 * s, 0); g.add(skirt);
  const m = new THREE.MeshLambertMaterial({ map: X.fanLeafTex(), transparent: true, alphaTest: 0.5, side: THREE.DoubleSide });
  const n = 15;
  for (let i = 0; i < n; i++) {
    const l = new THREE.Mesh(new THREE.PlaneGeometry(2.7 * s, 2.7 * s), m); l.geometry.translate(0, 1.2 * s, 0);
    const up = i < 5;   // a few young leaves stand up in the middle of the crown
    l.position.copy(top); l.rotation.set(up ? 0.25 + r() * 0.3 : 0.95 + r() * 0.55, i / n * Math.PI * 2 + r() * 0.3, 0, 'YXZ'); g.add(l);
  }
  return shadowAll(g);
}
// rondavel: round mud-walled hut with a conical thatch roof; door faces +z
export function rondavel(seed = 1, s = 1) {
  const g = new THREE.Group(); const R = 2.1 * s, H = 2.1 * s;
  const tones = [[30, 52, 64], [22, 46, 58], [36, 40, 70]];
  const wallT = X.mudWallTex(seed, tones[seed % 3]); wallT.wrapS = THREE.RepeatWrapping; wallT.repeat.set(3, 1);
  const wall = mesh(new THREE.CylinderGeometry(R, R * 1.03, H, 28, 1, true), new THREE.MeshLambertMaterial({ map: wallT, side: THREE.DoubleSide }), 0, H / 2, 0); g.add(wall);
  const roof = mesh(new THREE.ConeGeometry(R * 1.35, H * 1.05, 28, 1, true), lam({ map: X.thatchTex(3, 1.5), side: THREE.DoubleSide }), 0, H + H * 0.5, 0); g.add(roof);
  const tip = mesh(new THREE.ConeGeometry(0.16 * s, 0.5 * s, 8), lam('#6a4a2a'), 0, H * 2.05, 0); g.add(tip);
  const door = new THREE.Mesh(new THREE.PlaneGeometry(0.9 * s, 1.6 * s), new THREE.MeshBasicMaterial({ color: '#2a1c18' })); door.position.set(0, 0.8 * s, R + 0.01); g.add(door);
  const frame = box(1.1 * s, 0.12 * s, 0.1, lam('#6a4a2a'), 0, 1.6 * s, R + 0.03); g.add(frame);
  // low courtyard wall arc in front (lelapa)
  const arc = mesh(new THREE.TorusGeometry(R + 1.6 * s, 0.14 * s, 6, 24, Math.PI * 0.7), lam({ map: X.mudWallTex(seed + 5, [28, 40, 72]) }), 0, 0.12, 0);
  arc.rotation.x = -Math.PI / 2; arc.rotation.z = Math.PI * 0.15; arc.scale.z = 3; g.add(arc);
  return shadowAll(g);
}
// cattle kraal: a ring of rough poles packed with thorn branches; a gap (gate) toward +z
export function kraal(R = 5.5, seed = 1, gate = [Math.PI * 0.42, Math.PI * 0.58]) {
  const g = new THREE.Group(); const r = X.rng(seed * 31 + 7);
  const pole = lam('#7a5f48'), pole2 = lam('#6a5040');
  const thornM = new THREE.MeshLambertMaterial({ map: X.thornTex(seed), transparent: true, alphaTest: 0.45, side: THREE.DoubleSide });
  const thornM2 = new THREE.MeshLambertMaterial({ map: X.thornTex(seed + 1), transparent: true, alphaTest: 0.45, side: THREE.DoubleSide });
  const n = Math.round(R * 2 * Math.PI / 0.42);
  for (let i = 0; i < n; i++) {
    const a = i / n * Math.PI * 2; if (a > gate[0] && a < gate[1]) continue;
    const rr = R + (r() - 0.5) * 0.12, h = 1.3 + r() * 0.55;
    const p = mesh(new THREE.CylinderGeometry(0.045 + r() * 0.03, 0.07 + r() * 0.03, h, 5), i % 3 ? pole : pole2, Math.cos(a) * rr, h / 2, Math.sin(a) * rr);
    p.rotation.set((r() - 0.5) * 0.12, 0, (r() - 0.5) * 0.12); g.add(p);
    if (i % 2 === 0) { // a thorn bundle leaning between poles, facing outward
      const a2 = (i + 1) / n * Math.PI * 2; if (a2 > gate[0] && a2 < gate[1]) continue;
      const tb = new THREE.Mesh(new THREE.PlaneGeometry(1.25, 1.0 + r() * 0.35), i % 4 ? thornM : thornM2);
      tb.position.set(Math.cos(a2) * R, 0.55, Math.sin(a2) * R); tb.rotation.y = -a2 + Math.PI / 2; tb.rotation.z = (r() - 0.5) * 0.2; g.add(tb);
    }
  }
  // two horizontal rails
  for (const y of [0.55, 1.1]) {
    const rail = mesh(new THREE.TorusGeometry(R, 0.035, 4, 64, Math.PI * 2 - (gate[1] - gate[0])), pole, 0, y, 0);
    rail.rotation.x = -Math.PI / 2; rail.rotation.z = -gate[0]; g.add(rail);
  }
  // gate posts
  for (const a of gate) { const p = mesh(new THREE.CylinderGeometry(0.09, 0.11, 2.1, 6), pole2, Math.cos(a) * R, 1.05, Math.sin(a) * R); g.add(p); }
  return shadowAll(g);
}
export function termiteMound(seed = 1, s = 1) {
  const r = X.rng(seed * 17 + 3); const pts = [];
  for (let i = 0; i <= 12; i++) { const u = i / 12; pts.push(new THREE.Vector2((1 - u) ** 1.4 * (1.2 + r() * 0.3) * s + 0.05, u * (2.4 + r() * 1.2) * s)); }
  const m = new THREE.Mesh(new THREE.LatheGeometry(pts, 9), lam({ map: X.kraalDirtTex(1, 1), color: '#e8b48c' }));
  const g = new THREE.Group(); g.add(m);
  const sp = mesh(new THREE.ConeGeometry(0.35 * s, 1.4 * s, 7), lam('#c98a64'), 0.5 * s, 0.7 * s + 1.2 * s, 0.2 * s); g.add(sp);
  return shadowAll(g);
}
// papyrus / reed clump card pair (crossed planes)
export function papyrus(seed = 1, s = 1) {
  const g = new THREE.Group(); const m = new THREE.MeshLambertMaterial({ map: X.papyrusTex(seed % 3), transparent: true, alphaTest: 0.4, side: THREE.DoubleSide });
  for (let k = 0; k < 2; k++) { const p = new THREE.Mesh(new THREE.PlaneGeometry(3 * s, 3 * s), m); p.position.y = 1.5 * s; p.rotation.y = k * Math.PI / 2 + seed; p.userData.isCard = true; g.add(p); }
  return g;
}
// research camp ----------------------------------------------------------------------
export function tent() {
  const g = new THREE.Group(); const cm = new THREE.MeshLambertMaterial({ map: X.canvasTex(2, 2), side: THREE.DoubleSide });
  const W = 2.8, D = 3.4, H = 2.2;
  const tri = new THREE.Shape([new THREE.Vector2(-W / 2, 0), new THREE.Vector2(W / 2, 0), new THREE.Vector2(0, H)]);
  const body = new THREE.Mesh(new THREE.ExtrudeGeometry(tri, { depth: D, bevelEnabled: false }), cm); body.position.z = -D / 2; g.add(body);
  // dark doorway on the front face, two flaps tied back to the sides
  const door = new THREE.Mesh(new THREE.ShapeGeometry(new THREE.Shape([new THREE.Vector2(-0.75, 0), new THREE.Vector2(0.75, 0), new THREE.Vector2(0, 1.75)])), new THREE.MeshBasicMaterial({ color: '#3a2c22' }));
  door.position.z = D / 2 + 0.012; g.add(door);
  for (const sd of [-1, 1]) {
    const f = new THREE.Mesh(new THREE.ShapeGeometry(new THREE.Shape([new THREE.Vector2(0, 0), new THREE.Vector2(sd * 0.62, 0), new THREE.Vector2(0, 1.75)])), cm);
    f.position.set(sd * 0.75, 0, D / 2 + 0.02); f.rotation.y = sd * 0.5; g.add(f);
  }
  // fly sheet ridge pole, guy ropes and pegs
  g.add(box(0.06, 0.06, D + 0.6, lam('#6a5040'), 0, H - 0.02, 0));
  for (const sd of [-1, 1]) for (const z of [-D / 2, D / 2]) {
    const a = new THREE.Vector3(sd * W * 0.25, H * 0.5, z), b = new THREE.Vector3(sd * (W / 2 + 0.9), 0.02, z + Math.sign(z) * 0.5);
    const rope = mesh(new THREE.CylinderGeometry(0.008, 0.008, a.distanceTo(b), 4), lam('#e8dcc0'), 0, 0, 0); rope.position.copy(a).lerp(b, 0.5);
    rope.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize()); g.add(rope);
  }
  return shadowAll(g);
}
// safari truck (generic, no badges): sand body, open back, spare wheel, roof rack
export function truck(color = '#d7c08a') {
  const g = new THREE.Group(); const body = lam(color), dark = lam('#3a3440'), glass = new THREE.MeshLambertMaterial({ color: '#9ec4dc', emissive: '#203040', emissiveIntensity: 0.2 });
  g.add(box(1.9, 0.75, 4.4, body, 0, 0.55, 0));
  g.add(box(1.86, 0.75, 1.8, body, 0, 1.3, 0.55));
  const ws = box(1.7, 0.6, 0.06, glass, 0, 1.38, 1.47); ws.rotation.x = -0.2; g.add(ws);
  for (const sd of [-1, 1]) g.add(box(0.05, 0.5, 1.4, glass, sd * 0.94, 1.38, 0.6));
  g.add(box(1.95, 0.25, 0.3, dark, 0, 0.5, 2.25)); // bumper
  for (const [x, z] of [[-0.9, 1.35], [0.9, 1.35], [-0.9, -1.35], [0.9, -1.35]]) { const w = mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.32, 16), dark, x, 0.42, z); w.rotation.z = Math.PI / 2; g.add(w); const hub = mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.34, 10), lam('#c9c4bd'), x, 0.42, z); hub.rotation.z = Math.PI / 2; g.add(hub); }
  const sp = mesh(new THREE.CylinderGeometry(0.4, 0.4, 0.28, 16), dark, 0, 0.95, -2.3); sp.rotation.x = Math.PI / 2; g.add(sp);
  for (const x of [-0.8, 0.8]) g.add(box(0.05, 0.08, 1.7, dark, x, 1.72, 0.55));
  g.add(box(1.6, 0.06, 0.05, dark, 0, 1.72, -0.2)); g.add(box(1.6, 0.06, 0.05, dark, 0, 1.72, 1.3));
  for (const x of [-0.6, 0.6]) { const hl = mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.05, 12), lam({ color: '#fff4c0', emissive: '#806a20', emissiveIntensity: 0.3 }), x, 0.72, 2.22); hl.rotation.x = Math.PI / 2; g.add(hl); }
  return shadowAll(g);
}
export function campTable() {
  const g = new THREE.Group(); const wood = lam('#b08050'), metal = lam('#6a6a74');
  g.add(box(1.6, 0.06, 0.8, wood, 0, 0.78, 0));
  for (const [x, z] of [[-0.72, -0.32], [0.72, -0.32], [-0.72, 0.32], [0.72, 0.32]]) g.add(box(0.04, 0.78, 0.04, metal, x, 0, z));
  // paint cans (white, black) with drips, brushes, a stencil board
  const can = (col, x, z) => { const c = mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.22, 14), lam('#c9d0d6'), x, 0.92, z); g.add(c); const top = mesh(new THREE.CylinderGeometry(0.105, 0.105, 0.012, 14), lam(col), x, 1.03, z); g.add(top); const lab = mesh(new THREE.CylinderGeometry(0.112, 0.112, 0.08, 14, 1, true), lam('#e0573a'), x, 0.9, z); g.add(lab); };
  can('#fbf8ef', -0.45, 0.1); can('#1d1626', -0.15, -0.12);
  for (let k = 0; k < 2; k++) { const b = box(0.32, 0.025, 0.035, lam('#c98a4a'), 0.2 + k * 0.08, 0.82, 0.15 - k * 0.1); b.rotation.y = 0.4 + k * 0.3; g.add(b); }
  const st = box(0.5, 0.012, 0.36, lam('#e8dcc0'), 0.5, 0.81, -0.12); st.rotation.y = -0.2; g.add(st);
  return shadowAll(g);
}
export function easel() {
  const g = new THREE.Group(); const wood = lam('#8a6040');
  for (const sd of [-1, 1]) { const l = box(0.06, 2.0, 0.06, wood, sd * 0.55, 0, 0); l.rotation.z = -sd * 0.08; g.add(l); }
  const bl = box(0.06, 1.9, 0.06, wood, 0, 0, -0.5); bl.rotation.x = -0.25; g.add(bl);
  g.add(box(1.3, 0.06, 0.12, wood, 0, 0.72, 0.05));
  return shadowAll(g);
}
export function woodpile() {
  const g = new THREE.Group(); const r = X.rng(5);
  for (let i = 0; i < 9; i++) { const l = mesh(new THREE.CylinderGeometry(0.07, 0.08, 1.6 + r() * 0.5, 6), lam(i % 2 ? '#7a5a40' : '#6a4a34'), (i % 3 - 1) * 0.17, 0.08 + Math.floor(i / 3) * 0.14, 0); l.rotation.z = Math.PI / 2; l.rotation.y = (r() - 0.5) * 0.3; g.add(l); }
  return shadowAll(g);
}
export function trough() {
  const g = new THREE.Group(); const m = lam('#8a8c94');
  g.add(box(2.2, 0.08, 0.7, m, 0, 0.0, 0));
  for (const sd of [-1, 1]) { g.add(box(2.2, 0.45, 0.06, m, 0, 0, sd * 0.33)); g.add(box(0.06, 0.45, 0.7, m, sd * 1.08, 0, 0)); }
  const w = new THREE.Mesh(new THREE.PlaneGeometry(2.1, 0.6), new THREE.MeshLambertMaterial({ color: '#7aa8c0', emissive: '#203848', emissiveIntensity: 0.3 })); w.rotation.x = -Math.PI / 2; w.position.y = 0.36; g.add(w);
  return shadowAll(g);
}
export function granary() { // small thatched store on stilts
  const g = new THREE.Group();
  for (const [x, z] of [[-0.5, -0.5], [0.5, -0.5], [-0.5, 0.5], [0.5, 0.5]]) g.add(box(0.1, 1.0, 0.1, lam('#6a4a2a'), x, 0, z));
  g.add(mesh(new THREE.CylinderGeometry(0.75, 0.7, 1.0, 14), lam({ map: X.mudWallTex(9, [32, 40, 60]) }), 0, 1.5, 0));
  g.add(mesh(new THREE.ConeGeometry(1.05, 0.9, 14), lam({ map: X.thatchTex(2, 1) }), 0, 2.45, 0));
  return shadowAll(g);
}
// a piece of meat on the ground (poison scene)
export function meat() {
  const g = new THREE.Group();
  const m = mesh(new THREE.SphereGeometry(0.28, 12, 8), lam('#c8505a'), 0, 0.12, 0); m.scale.set(1.4, 0.45, 0.9); g.add(m);
  const fat = mesh(new THREE.SphereGeometry(0.29, 12, 8), lam('#f2e2d0'), 0.05, 0.13, 0.02); fat.scale.set(1.2, 0.3, 0.6); g.add(fat);
  const bone = mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.5, 8), lam('#f6efe0'), 0.42, 0.12, 0); bone.rotation.z = Math.PI / 2; g.add(bone);
  for (const sd of [-1, 1]) { const k = mesh(new THREE.SphereGeometry(0.075, 8, 6), lam('#f6efe0'), 0.67, 0.12, sd * 0.05); g.add(k); }
  return shadowAll(g);
}
export function lanternPole() {
  const g = new THREE.Group(); g.add(box(0.06, 2.2, 0.06, lam('#6a4a2a'), 0, 0, 0)); g.add(box(0.5, 0.05, 0.05, lam('#6a4a2a'), 0.22, 2.1, 0));
  const lamp = mesh(new THREE.CylinderGeometry(0.09, 0.11, 0.24, 10), new THREE.MeshLambertMaterial({ color: '#ffd772', emissive: '#ffb030', emissiveIntensity: 0.9 }), 0.45, 1.88, 0); g.add(lamp);
  return shadowAll(g);
}
