// Textures and props for the Pickles film: brick, facades, hedges, trees, lamps, a Routemaster bus, a toy car,
// a phone box, a post box, Big Ben and bunting. Everything is procedural (canvas textures + rounded primitives).
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { rng, noiseTexture, rampOf } from '../../src/cine_kit.js';
import { std, phys, soft, mesh, box, cyl, sph } from './envs.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const rbox = (w, h, d, r, mat, p = [0, 0, 0], rot = null) => mesh(new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2 - 0.001, h / 2 - 0.001, d / 2 - 0.001)), mat, p, rot);

export function ctex(w, h, draw, { repeat = null, srgb = true, aniso = 8 } = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = aniso; t.wrapS = t.wrapT = THREE.RepeatWrapping; if (repeat) t.repeat.set(...repeat); return t;
}
const shade = (hex, k) => { const c = new THREE.Color(hex); c.r = Math.min(1, c.r * k); c.g = Math.min(1, c.g * k); c.b = Math.min(1, c.b * k); return '#' + c.getHexString(); };

// ---- bricks: draws a brick wall into a canvas context region; returns nothing. bw/bh are the brick size in px.
export function drawBricks(x, W, H, base, seed = 1, bw = 28, bh = 9, mortar = '#bdb3a0') {
  const R = rng(seed); x.fillStyle = mortar; x.fillRect(0, 0, W, H);
  for (let r = 0; r * bh < H + bh; r++) for (let c = -1; c * bw < W + bw; c++) {
    const off = (r % 2) * bw / 2; x.fillStyle = shade(base, 0.84 + R() * 0.3); x.fillRect(c * bw + off + 1, r * bh + 1, bw - 2, bh - 2);
  }
  for (let i = 0; i < W * H / 90; i++) { x.fillStyle = `rgba(${R() < 0.5 ? '30,20,10' : '255,240,220'},${R() * 0.06})`; x.fillRect(R() * W, R() * H, 2 + R() * 3, 1 + R() * 2); }
}
const wallCache = new Map();
/** a tiling brick material; u/v repeat are set per mesh with wall(w, h) */
export function brickMat(base = '#a4523a', seed = 1, rep = [1, 1]) {
  const key = base + seed; let m = wallCache.get(key);
  if (!m) {
    const map = ctex(256, 256, (x, W, H) => drawBricks(x, W, H, base, seed, 32, 10.7));
    const bump = ctex(256, 256, (x, W, H) => { x.fillStyle = '#404040'; x.fillRect(0, 0, W, H); const bw = 32, bh = 10.7; for (let r = 0; r * bh < H + bh; r++) for (let c = -1; c * bw < W + bw; c++) { x.fillStyle = '#d0d0d0'; x.fillRect(c * bw + (r % 2) * bw / 2 + 1, r * bh + 1, bw - 2, bh - 2); } }, { srgb: false });
    m = { map, bump }; wallCache.set(key, m);
  }
  const map = m.map.clone(), bump = m.bump.clone(); map.needsUpdate = bump.needsUpdate = true; map.repeat.set(...rep); bump.repeat.set(...rep);
  return soft('#ffffff', { map, bumpMap: bump, bumpScale: 1.3, roughness: 0.92 }, { wrap: 0.3, amount: 0.15 });
}

// ---- a flat facade drawn on one canvas: a row of n terraced houses (brick, bay + sash windows, a door each)
export function terraceTexture(n, { brick = '#a4523a', door = ['#1f4d7a', '#7a1f1f', '#2d5a3a', '#1c1c1c'], trim = '#efe9dc', lit = 0, seed = 3, night = false } = {}) {
  const PW = 256, PH = 440, R = rng(seed);                                      // px per house (5.2 m x 9 m)
  return ctex(PW * n, PH, (x, W, H) => {
    drawBricks(x, W, H, brick, seed, 22, 7.2);
    for (let i = 0; i < n; i++) {
      const ox = i * PW;
      const b = (shade(brick, 0.9 + R() * 0.2)); x.fillStyle = 'rgba(0,0,0,0.12)'; x.fillRect(ox, 0, 2, H);                              // party wall line
      x.fillStyle = trim; x.fillRect(ox, H * 0.5 - 4, PW, 8); x.fillRect(ox, H * 0.86, PW, 6); x.fillRect(ox + 4, H - 20, PW - 8, 20);     // string courses, plinth
      const sash = (cx, cy, w, h, warm) => {
        x.fillStyle = trim; x.fillRect(cx - w / 2 - 6, cy - h / 2 - 6, w + 12, h + 12);
        const g = x.createLinearGradient(0, cy - h / 2, 0, cy + h / 2); if (warm) { g.addColorStop(0, '#ffd28a'); g.addColorStop(1, '#e89a4a'); } else { g.addColorStop(0, night ? '#243452' : '#93b4cc'); g.addColorStop(1, night ? '#101826' : '#3a4a5c'); }
        x.fillStyle = g; x.fillRect(cx - w / 2, cy - h / 2, w, h);
        x.fillStyle = trim; x.fillRect(cx - 2, cy - h / 2, 4, h); x.fillRect(cx - w / 2, cy - 2, w, 4); x.fillRect(cx - w / 2, cy - h / 4 - 1, w, 2); x.fillRect(cx - w / 2, cy + h / 4 - 1, w, 2);
        x.fillStyle = 'rgba(255,255,255,0.16)'; x.beginPath(); x.moveTo(cx - w / 2, cy + h / 2); x.lineTo(cx - w / 4, cy - h / 2); x.lineTo(cx, cy - h / 2); x.lineTo(cx - w / 4, cy + h / 2); x.fill();
      };
      const lamp = () => R() < lit;
      sash(ox + 62, H * 0.2, 50, 96, lamp()); sash(ox + 194, H * 0.2, 50, 96, lamp());                                   // upper floor
      sash(ox + 62, H * 0.66, 62, 104, lamp());                                                                         // bay window
      const dc = door[i % door.length], dx = ox + 188;                                                                  // door
      x.fillStyle = trim; x.fillRect(dx - 34, H * 0.56, 68, H * 0.4); x.fillStyle = dc; x.fillRect(dx - 28, H * 0.6, 56, H * 0.36);
      x.fillStyle = 'rgba(0,0,0,0.25)'; x.fillRect(dx - 20, H * 0.67, 18, 52); x.fillRect(dx + 2, H * 0.67, 18, 52); x.fillRect(dx - 20, H * 0.82, 18, 44); x.fillRect(dx + 2, H * 0.82, 18, 44);
      const fl = x.createLinearGradient(0, H * 0.57, 0, H * 0.6); fl.addColorStop(0, '#5c7894'); fl.addColorStop(1, '#2b3a4a'); x.fillStyle = fl; x.beginPath(); x.arc(dx, H * 0.6, 24, Math.PI, 0); x.fill();
      x.fillStyle = '#d6b24a'; x.beginPath(); x.arc(dx + 14, H * 0.8, 3.2, 0, 7); x.fill();
    }
  });
}
function bayTexture(brick) {
  return ctex(256, 256, (x, W, H) => {
    drawBricks(x, W, H, brick, 5, 22, 7.2); x.fillStyle = '#efe9dc'; x.fillRect(0, H * 0.84, W, 14);
    for (const cx of [48, 128, 208]) { x.fillStyle = '#efe9dc'; x.fillRect(cx - 34, 26, 68, H * 0.74); const g = x.createLinearGradient(0, 30, 0, H * 0.8); g.addColorStop(0, '#93b4cc'); g.addColorStop(1, '#3a4a5c'); x.fillStyle = g; x.fillRect(cx - 28, 32, 56, H * 0.72); x.fillStyle = '#efe9dc'; x.fillRect(cx - 2, 32, 4, H * 0.72); x.fillRect(cx - 28, H * 0.4, 56, 4); x.fillStyle = 'rgba(255,255,255,0.15)'; x.fillRect(cx - 28, 32, 18, H * 0.72); }
  });
}
/** a row of n terraced houses along +x, front at z = 0 facing +z, depth into -z. */
export function makeTerrace(n, o = {}) {
  const g = new THREE.Group(), w = 5.2 * n, h = 9, d = 9, brick = o.brick || '#a4523a';
  const tex = terraceTexture(n, o); const front = soft('#ffffff', { map: tex, roughness: 0.9 }, { wrap: 0.3, amount: 0.12 });
  front.emissiveMap = o.night ? tex : null; if (o.night) { front.emissive = new THREE.Color('#ffffff'); front.emissiveIntensity = 0.06; }
  const body = mesh(new THREE.BoxGeometry(w, h, d), [brickMat(brick, 5, [d / 0.9, h / 0.9]), brickMat(brick, 5, [d / 0.9, h / 0.9]), brickMat('#5a4a40', 2, [w, d]), brickMat(brick, 5, [1, 1]), front, brickMat(brick, 5, [w / 0.9, h / 0.9])], [w / 2, h / 2, -d / 2]);
  g.add(body);
  const slate = soft('#4d5560', { roughness: 0.8 }, { wrap: 0.2 }); const rf = mesh(new THREE.CylinderGeometry(1, 1, w + 0.4, 3), slate, [w / 2, h + 1.3, -d / 2], [0, 0, Math.PI / 2], [1, 1, 1]); rf.scale.set(1.6, 1, 5.6); rf.rotation.set(Math.PI / 2 * 0, 0, Math.PI / 2); g.add(rf);
  for (let i = 0; i < n; i++) {                                                  // bays, canopies, chimneys, steps
    const cx = i * 5.2;
    const bm = brickMat(brick, 5, [1.1 / 0.9, 2.9 / 0.9]), bf = soft('#ffffff', { map: bayTexture(brick), roughness: 0.9 }, { wrap: 0.3, amount: 0.12 });
    g.add(mesh(new THREE.BoxGeometry(2.4, 2.9, 1.1), [bm, bm, bm, bm, bf, bm], [cx + 1.2 + 0.02, 1.45 + 0.3, 0.55]));
    g.add(box(2.6, 0.18, 1.3, std('#e9e3d4'), [cx + 1.2, 3.34, 0.55]));
    g.add(box(2.0, 0.12, 1.1, std('#e9e3d4'), [cx + 3.9, 2.9, 0.5])); g.add(box(1.6, 0.25, 0.9, std('#b8b2a4'), [cx + 3.9, 0.12, 0.45]));
    const ch = box(0.9, 2.2, 0.9, brickMat(brick, 5, [1, 2.4]), [cx + (i % 2 ? 2.6 : 5.2 - 0.1), h + 2.2, -d / 2 + 1.6]); g.add(ch);
    for (const dx of [-0.2, 0.2]) g.add(cyl(0.13, 0.16, 0.5, std('#c26a3c', { roughness: 0.7 }), [ch.position.x + dx, h + 3.5, ch.position.z], 12));
  }
  g.userData = { w, h, d }; return g;
}

// ---- organic things
let _leaf = null, _bark = null;
const leafBump = () => _leaf || (_leaf = noiseTexture(256, { seed: 31, scale: 40, oct: 3, fine: 0.8, srgb: false, ramp: rampOf([[0, [80, 80, 80]], [1, [200, 200, 200]]]), repeat: 3 }));
export function makeHedge(len, h = 1.1, d = 0.8, { color = '#2f6b34', seed = 4 } = {}) {
  // a trimmed hedge built from many small jittered leaf-balls (instanced, per-instance tint) over a solid core
  const g = new THREE.Group(), R = rng(seed), m = soft('#ffffff', { roughness: 0.92, bumpMap: leafBump(), bumpScale: 2.2 }, { wrap: 0.5, amount: 0.3 });
  const n = Math.round(len * 70), im = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 7), m, n), o = new THREE.Object3D(), c = new THREE.Color(), base = new THREE.Color(color);
  for (let i = 0; i < n; i++) {
    const u = R(), v = R(), side = R(), x = u * len, y = 0.12 + v * (h - 0.12), face = side < 0.55 ? 1 : side < 0.8 ? -1 : 0, zz = face === 0 ? (R() - 0.5) * d * 0.7 : face * (d / 2) * (0.75 + R() * 0.2);
    const top = y > h - 0.2 ? 1 : 0, r = 0.065 + R() * 0.075;
    o.position.set(x, top ? h - 0.06 - R() * 0.06 : y, top ? (R() - 0.5) * d * 0.8 : zz); o.scale.set(r * (1 + R() * 0.3), r * (0.8 + R() * 0.3), r); o.rotation.set(R() * 6, R() * 6, 0); o.updateMatrix(); im.setMatrixAt(i, o.matrix);
    im.setColorAt(i, c.copy(base).offsetHSL((R() - 0.5) * 0.03, (R() - 0.5) * 0.15, (R() - 0.5) * 0.12 + (y / h - 0.5) * 0.06));
  }
  im.instanceMatrix.needsUpdate = true; im.instanceColor.needsUpdate = true; im.castShadow = im.receiveShadow = true; g.add(im);
  g.add(box(len, h - 0.1, d * 0.62, soft(color, { roughness: 0.95 }, { wrap: 0.4 }), [len / 2, (h - 0.1) / 2, 0]));
  return g;
}
export function makeTree(seed = 1, { h = 9, leaf = '#3c7a3a', trunk = '#5a4636' } = {}) {
  const g = new THREE.Group(), R = rng(seed), lm = soft(leaf, { roughness: 0.9, bumpMap: leafBump(), bumpScale: 1.5 }, { wrap: 0.5, amount: 0.35 });
  const tm = soft(trunk, { roughness: 0.95 }, { wrap: 0.2 });
  const tr = mesh(new THREE.CylinderGeometry(0.22, 0.42, h * 0.62, 12), tm, [0, h * 0.31, 0]); g.add(tr);
  for (let i = 0; i < 3; i++) { const a = R() * 6.28, br = mesh(new THREE.CylinderGeometry(0.08, 0.16, h * 0.34, 8), tm, [Math.cos(a) * h * 0.1, h * 0.6, Math.sin(a) * h * 0.1], [Math.sin(a) * 0.6, 0, -Math.cos(a) * 0.6]); g.add(br); }
  const cl = 7, per = 46, im = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 7), soft('#ffffff', { roughness: 0.9, bumpMap: leafBump(), bumpScale: 2 }, { wrap: 0.55, amount: 0.35 }), cl * per), o = new THREE.Object3D(), col = new THREE.Color(), base = new THREE.Color(leaf);
  for (let k = 0; k < cl; k++) {
    const a = R() * 6.28, rr = R() * h * 0.2, cx = Math.cos(a) * rr, cy = h * (0.7 + R() * 0.26), cz = Math.sin(a) * rr, rad = h * (0.14 + R() * 0.07);
    for (let i = 0; i < per; i++) {
      const u = R() * 6.28, v = Math.acos(2 * R() - 1), q = Math.cbrt(R()) * rad, ls = h * (0.032 + R() * 0.03);
      o.position.set(cx + Math.sin(v) * Math.cos(u) * q, cy + Math.cos(v) * q * 0.8, cz + Math.sin(v) * Math.sin(u) * q); o.scale.set(ls * 1.3, ls, ls * 1.3); o.rotation.set(R() * 6, R() * 6, 0); o.updateMatrix(); im.setMatrixAt(k * per + i, o.matrix);
      im.setColorAt(k * per + i, col.copy(base).offsetHSL((R() - 0.5) * 0.04, (R() - 0.5) * 0.1, (R() - 0.5) * 0.14 + (Math.cos(v) * 0.05)));
    }
  }
  im.instanceMatrix.needsUpdate = true; im.instanceColor.needsUpdate = true; im.castShadow = im.receiveShadow = true; g.add(im);
  return g;
}
export function makeLamp({ style = 'victorian', glow = 0 } = {}) {
  const g = new THREE.Group(), iron = phys('#1f2a26', { roughness: 0.45, metalness: 0.6 });
  const glass = new THREE.MeshStandardMaterial({ color: '#fff3d0', emissive: new THREE.Color('#ffcf80'), emissiveIntensity: glow, roughness: 0.4 });
  g.add(cyl(0.16, 0.22, 0.7, iron, [0, 0.35, 0], 12)); g.add(cyl(0.07, 0.12, 3.6, iron, [0, 2.5, 0], 12)); g.add(cyl(0.2, 0.2, 0.08, iron, [0, 0.74, 0], 12));
  if (style === 'victorian') {
    g.add(cyl(0.34, 0.2, 0.12, iron, [0, 4.35, 0], 6)); const lan = cyl(0.3, 0.38, 0.7, glass, [0, 4.75, 0], 6); g.add(lan); g.add(cyl(0.05, 0.42, 0.3, iron, [0, 5.25, 0], 6)); g.add(sph(0.07, iron, [0, 5.45, 0]));
  } else {
    g.add(mesh(new THREE.TorusGeometry(0.9, 0.06, 8, 18, Math.PI / 2), iron, [0.9, 4.3, 0], [0, 0, Math.PI / 2])); g.add(rbox(0.9, 0.2, 0.34, 0.08, glass, [1.55, 5.18, 0]));
  }
  g.userData.glass = glass; return g;
}
export function makeBench() {
  const g = new THREE.Group(), wood = soft('#7a5a38', { roughness: 0.7 }, { wrap: 0.2 }), iron = phys('#1c2a24', { roughness: 0.5, metalness: 0.6 });
  for (let i = 0; i < 4; i++) g.add(rbox(1.8, 0.05, 0.1, 0.02, wood, [0, 0.45, -0.18 + i * 0.12]));
  for (let i = 0; i < 3; i++) g.add(rbox(1.8, 0.1, 0.04, 0.015, wood, [0, 0.72 + i * 0.13, -0.28], [-0.12, 0, 0]));
  for (const x of [-0.8, 0.8]) { g.add(box(0.06, 0.45, 0.5, iron, [x, 0.22, 0.0])); g.add(box(0.06, 0.6, 0.06, iron, [x, 0.7, -0.3], [-0.12, 0, 0])); }
  return g;
}
export function makeBin() {
  const g = new THREE.Group(), zinc = phys('#9aa2a6', { roughness: 0.38, metalness: 0.85 }), ridge = phys('#8a9296', { roughness: 0.4, metalness: 0.85 });
  g.add(cyl(0.3, 0.26, 0.75, zinc, [0, 0.38, 0], 24));
  for (const y of [0.15, 0.4, 0.62]) g.add(mesh(new THREE.TorusGeometry(0.285 - (0.7 - y) * 0.04, 0.012, 6, 24), ridge, [0, y, 0], [Math.PI / 2, 0, 0]));
  const lid = new THREE.Group(); lid.position.set(0, 0.76, 0); g.add(lid);
  lid.add(mesh(new THREE.SphereGeometry(0.31, 20, 10, 0, Math.PI * 2, 0, Math.PI / 2.4), zinc, [0, -0.02, 0], null, [1, 0.45, 1])); lid.add(sph(0.045, ridge, [0, 0.12, 0]));
  g.userData.lid = lid; return g;
}
export function makePostBox() {
  const g = new THREE.Group(), red = phys('#c8201e', { roughness: 0.35, clearcoat: 0.6 }), blk = std('#141414');
  g.add(cyl(0.34, 0.36, 0.16, blk, [0, 0.08, 0], 28)); g.add(cyl(0.3, 0.3, 1.15, red, [0, 0.74, 0], 28));
  g.add(mesh(new THREE.SphereGeometry(0.32, 28, 12, 0, Math.PI * 2, 0, Math.PI / 2), red, [0, 1.32, 0], null, [1, 0.62, 1]));
  g.add(cyl(0.325, 0.325, 0.07, blk, [0, 1.3, 0], 28)); g.add(box(0.3, 0.05, 0.05, blk, [0, 1.06, 0.3])); g.add(box(0.24, 0.12, 0.03, std('#e8dcb0'), [0, 0.8, 0.3]));
  return g;
}
export function makePhoneBox() {
  const g = new THREE.Group(), red = phys('#c8201e', { roughness: 0.35, clearcoat: 0.5 });
  const side = ctex(256, 512, (x, W, H) => { x.fillStyle = '#c8201e'; x.fillRect(0, 0, W, H); for (let i = 0; i < 3; i++) for (let j = 0; j < 8; j++) { const px = 30 + i * 64, py = 90 + j * 44; x.fillStyle = '#e6e0d0'; x.fillRect(px - 3, py - 3, 56, 40); const gr = x.createLinearGradient(0, py, 0, py + 34); gr.addColorStop(0, '#cfe2ee'); gr.addColorStop(1, '#6d8498'); x.fillStyle = gr; x.fillRect(px, py, 50, 34); } x.fillStyle = '#f0e8d0'; x.fillRect(60, 28, 136, 44); x.fillStyle = '#c8201e'; x.font = 'bold 30px serif'; x.textAlign = 'center'; x.fillText('TELEPHONE', 128, 60); });
  const sm = soft('#ffffff', { map: side, roughness: 0.4, clearcoat: 0.5 }, { wrap: 0.2 });
  g.add(mesh(new THREE.BoxGeometry(0.95, 2.3, 0.95), [sm, sm, red, red, sm, sm], [0, 1.2, 0]));
  g.add(mesh(new THREE.CylinderGeometry(0.62, 0.7, 0.95, 4, 1, false, 0, Math.PI * 2), red, [0, 2.45, 0], [0, Math.PI / 4, 0], [1, 0.34, 1]));
  g.add(box(1.02, 0.1, 1.02, red, [0, 0.05, 0]));
  return g;
}
export function makeCar(color = '#8fb8c8') {
  const g = new THREE.Group(), paint = phys(color, { roughness: 0.28, clearcoat: 0.9, clearcoatRoughness: 0.08, metalness: 0.2 });
  const glass = phys('#161e26', { roughness: 0.05, clearcoat: 1, metalness: 0.2 }), chrome = phys('#e2e6ea', { roughness: 0.12, metalness: 1 }), tyre = std('#101012', { roughness: 0.8 });
  g.add(rbox(1.72, 0.62, 3.9, 0.24, paint, [0, 0.64, 0])); g.add(rbox(1.5, 0.56, 2.1, 0.22, paint, [0, 1.18, -0.12]));
  g.add(rbox(1.54, 0.36, 1.78, 0.12, glass, [0, 1.2, -0.12]));
  g.add(rbox(1.85, 0.12, 0.34, 0.05, chrome, [0, 0.42, 2.0])); g.add(rbox(1.85, 0.12, 0.34, 0.05, chrome, [0, 0.42, -2.0]));
  for (const sx of [-1, 1]) {
    g.add(sph(0.14, phys('#fff4d0', { emissive: '#ffe9b0', emissiveIntensity: 0.3 }), [sx * 0.6, 0.78, 1.93], [1, 1, 0.6])); g.add(sph(0.1, phys('#a01818', { roughness: 0.3 }), [sx * 0.66, 0.78, -1.94], [1, 1, 0.6]));
    for (const z of [-1.25, 1.2]) { const w = cyl(0.33, 0.33, 0.24, tyre, [sx * 0.86, 0.33, z], 20, [0, 0, Math.PI / 2]); g.add(w); g.add(cyl(0.18, 0.18, 0.26, chrome, [sx * 0.86, 0.33, z], 16, [0, 0, Math.PI / 2])); }
  }
  return g;
}

// ---- Routemaster bus: a box with a drawn side, front and back
export function makeBus() {
  const g = new THREE.Group(), RED = '#cc1f26', W = 2.4, H = 3.9, L = 8.4;
  const sideTex = ctex(1024, 480, (x, w, h) => {
    x.fillStyle = RED; x.fillRect(0, 0, w, h); x.fillStyle = '#e8dfc6'; x.fillRect(0, h * 0.465, w, h * 0.04); x.fillRect(0, h * 0.04, w, h * 0.025);
    const win = (x0, x1, y0, y1) => { x.fillStyle = '#e8dfc6'; x.fillRect(x0 - 4, y0 - 4, x1 - x0 + 8, y1 - y0 + 8); const gr = x.createLinearGradient(0, y0, 0, y1); gr.addColorStop(0, '#9fbdd2'); gr.addColorStop(1, '#2a3a4a'); x.fillStyle = gr; x.fillRect(x0, y0, x1 - x0, y1 - y0); x.fillStyle = 'rgba(255,255,255,0.2)'; x.fillRect(x0, y0, (x1 - x0) * 0.3, y1 - y0); };
    for (let i = 0; i < 8; i++) win(64 + i * 118, 64 + i * 118 + 96, h * 0.09, h * 0.4);
    for (let i = 0; i < 6; i++) win(150 + i * 118, 150 + i * 118 + 96, h * 0.55, h * 0.78);
    x.fillStyle = '#e8dfc6'; x.fillRect(40, h * 0.55, 100, h * 0.3); x.fillStyle = '#1a1a1a'; x.fillRect(48, h * 0.58, 84, h * 0.24);
    x.fillStyle = '#f3ead0'; x.fillRect(150 + 6 * 118 - 10, h * 0.82, 220, h * 0.11); x.fillStyle = '#b01c22'; x.font = 'bold 40px serif'; x.fillText('KEEP LONDON MOVING', 150 + 6 * 118 - 4, h * 0.82 + 42);
    x.fillStyle = '#1b1b1b'; x.fillRect(0, h * 0.93, w, h * 0.07);
  });
  const sideR = sideTex;
  const frontTex = ctex(512, 512, (x, w, h) => { x.fillStyle = RED; x.fillRect(0, 0, w, h); x.fillStyle = '#e8dfc6'; x.fillRect(0, h * 0.46, w, 22); const gr = x.createLinearGradient(0, 0, 0, h * 0.4); gr.addColorStop(0, '#a8c4d8'); gr.addColorStop(1, '#2a3a4a'); x.fillStyle = gr; x.fillRect(40, 60, w - 80, h * 0.34); x.fillRect(40, h * 0.54, w - 80, h * 0.22); x.fillStyle = '#e8dfc6'; x.fillRect(w / 2 - 6, 60, 12, h * 0.34); x.fillStyle = '#f0e8c8'; x.fillRect(120, 14, 272, 36); x.fillStyle = '#111'; x.font = 'bold 28px sans-serif'; x.textAlign = 'center'; x.fillText('WESTMINSTER', 256, 42); x.fillStyle = '#2a2a2a'; x.fillRect(190, h * 0.8, 132, 60); x.fillStyle = '#ffe9a8'; x.beginPath(); x.arc(110, h * 0.84, 24, 0, 7); x.arc(402, h * 0.84, 24, 0, 7); x.fill(); });
  const m = (t) => soft('#ffffff', { map: t, roughness: 0.4, clearcoat: 0.5 }, { wrap: 0.2, amount: 0.1 });
  const body = mesh(new THREE.BoxGeometry(W, H, L), [m(sideTex), m(sideR), m(frontTex), phys(RED), m(frontTex), m(frontTex)], [0, 0.5 + H / 2, 0]);
  const redM = phys(RED, { roughness: 0.4, clearcoat: 0.5 }); body.material[2] = redM; body.material[3] = std('#222'); g.add(body);
  for (const sx of [-1, 1]) for (const z of [-2.8, 2.7]) { g.add(cyl(0.52, 0.52, 0.32, std('#111114'), [sx * 1.05, 0.52, z], 22, [0, 0, Math.PI / 2])); g.add(cyl(0.28, 0.28, 0.34, phys('#aab0b6', { metalness: 1, roughness: 0.3 }), [sx * 1.05, 0.52, z], 16, [0, 0, Math.PI / 2])); }
  g.userData = { W, H, L }; return g;
}

// ---- Big Ben + a stretch of the Palace of Westminster
export function makeBigBen(S = 1) {
  const g = new THREE.Group(), stone = '#cdb98e';
  const clock = ctex(512, 512, (x, W, H) => {
    x.fillStyle = '#d3b24a'; x.beginPath(); x.arc(256, 256, 256, 0, 7); x.fill(); x.fillStyle = '#1a2230'; x.beginPath(); x.arc(256, 256, 238, 0, 7); x.fill(); x.fillStyle = '#f4eedd'; x.beginPath(); x.arc(256, 256, 222, 0, 7); x.fill();
    x.fillStyle = '#1a1a1a'; x.font = 'bold 40px serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; const rn = ['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI'];
    rn.forEach((s, i) => { const a = i / 12 * 6.2832 - Math.PI / 2; x.save(); x.translate(256 + Math.cos(a) * 176, 256 + Math.sin(a) * 176); x.rotate(a + Math.PI / 2); x.fillText(s, 0, 0); x.restore(); });
    x.strokeStyle = '#1a1a1a'; x.lineCap = 'round'; x.lineWidth = 16; x.beginPath(); x.moveTo(256, 256); x.lineTo(256 - 60, 256 - 100); x.stroke(); x.lineWidth = 10; x.beginPath(); x.moveTo(256, 256); x.lineTo(256 + 130, 256 - 40); x.stroke(); x.fillStyle = '#d3b24a'; x.beginPath(); x.arc(256, 256, 14, 0, 7); x.fill();
  });
  const wallTex = (cols, rows, arch) => ctex(256, 256, (x, W, H) => {
    x.fillStyle = stone; x.fillRect(0, 0, W, H); const R = rng(8); for (let i = 0; i < 1400; i++) { x.fillStyle = `rgba(${R() < 0.5 ? '60,40,20' : '255,245,220'},${R() * 0.08})`; x.fillRect(R() * W, R() * H, 2 + R() * 6, 1 + R() * 2); }
    x.fillStyle = 'rgba(90,70,40,0.35)'; for (let c = 0; c <= cols; c++) x.fillRect(c * W / cols - 3, 0, 6, H);
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) { const cx = (c + 0.5) * W / cols, cy = (r + 0.5) * H / rows; x.fillStyle = arch ? '#20242c' : '#3a3f48'; if (arch) { x.beginPath(); x.rect(cx - W / cols * 0.2, cy - H / rows * 0.05, W / cols * 0.4, H / rows * 0.45); x.arc(cx, cy - H / rows * 0.05, W / cols * 0.2, Math.PI, 0); x.fill(); } else x.fillRect(cx - 5, cy - H / rows * 0.3, 10, H / rows * 0.6); }
  }, { repeat: null });
  const stoneM = (t) => soft('#ffffff', { map: t, roughness: 0.9 }, { wrap: 0.3, amount: 0.12 }), gold = phys('#e0b450', { metalness: 1, roughness: 0.28, clearcoat: 0.3 });
  const shaftT = wallTex(3, 14, false); shaftT.repeat.set(1, 2.2); const shaft = mesh(new THREE.BoxGeometry(9, 40, 9), stoneM(shaftT), [0, 20, 0]); g.add(shaft);
  const stageT = wallTex(1, 1, false); const stage = mesh(new THREE.BoxGeometry(11, 15, 11), stoneM(stageT), [0, 47.5, 0]); g.add(stage);
  const cm = soft('#ffffff', { map: clock, roughness: 0.3, clearcoat: 0.5 }, { wrap: 0.1, amount: 0 });
  for (let i = 0; i < 4; i++) {
    const a = i * Math.PI / 2, nx = Math.sin(a), nz = Math.cos(a), grp = new THREE.Group(); grp.rotation.y = a; g.add(grp);
    grp.add(box(10, 10, 0.5, stoneM(stageT), [0, 49, 5.55])); const f = new THREE.Mesh(new THREE.CircleGeometry(4.3, 48), cm); f.position.set(0, 49, 5.83); grp.add(f);
    grp.add(box(10.4, 0.7, 0.9, gold, [0, 55.2, 5.6])); grp.add(box(10.4, 0.7, 0.9, gold, [0, 40.2, 5.6]));
  }
  const bel = mesh(new THREE.BoxGeometry(10, 9, 10), stoneM(wallTex(2, 1, true)), [0, 59.5, 0]); g.add(bel);
  g.add(box(11, 0.8, 11, gold, [0, 54.9, 0])); g.add(box(10.6, 0.8, 10.6, gold, [0, 64.1, 0]));
  const roofM = soft('#566274', { roughness: 0.6, metalness: 0.15 }, { wrap: 0.2 });
  const spire = mesh(new THREE.ConeGeometry(6.2, 22, 4), roofM, [0, 75.5, 0], [0, Math.PI / 4, 0]); g.add(spire); g.add(cyl(0.18, 0.3, 6, gold, [0, 89, 0], 8)); g.add(sph(0.4, gold, [0, 92.2, 0]));
  for (const [sx, sz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) { g.add(box(1.2, 5, 1.2, stoneM(stageT), [sx * 5.4, 66.5, sz * 5.4])); g.add(mesh(new THREE.ConeGeometry(1.1, 3.4, 4), roofM, [sx * 5.4, 70.5, sz * 5.4], [0, Math.PI / 4, 0])); }
  g.scale.setScalar(S); return g;
}
export function makeParliament(len = 120) {
  const g = new THREE.Group(), stone = '#c9b68c';
  const t = ctex(512, 256, (x, W, H) => {
    x.fillStyle = stone; x.fillRect(0, 0, W, H); const R = rng(5); for (let i = 0; i < 2400; i++) { x.fillStyle = `rgba(${R() < 0.5 ? '60,40,20' : '255,245,220'},${R() * 0.08})`; x.fillRect(R() * W, R() * H, 2 + R() * 6, 1 + R() * 2); }
    for (let c = 0; c < 8; c++) { const cx = (c + 0.5) * W / 8; x.fillStyle = 'rgba(100,80,50,0.4)'; x.fillRect(c * W / 8 - 3, 0, 6, H); for (let r = 0; r < 3; r++) { const cy = 40 + r * 70; x.fillStyle = '#273040'; x.beginPath(); x.rect(cx - 16, cy, 32, 38); x.arc(cx, cy, 16, Math.PI, 0); x.fill(); x.fillStyle = 'rgba(255,230,160,' + (R() < 0.3 ? 0.7 : 0) + ')'; x.fillRect(cx - 14, cy + 2, 28, 34); } }
  });
  t.repeat.set(len / 20, 1);
  const body = mesh(new THREE.BoxGeometry(len, 22, 16), [soft('#c9b68c'), soft('#c9b68c'), soft('#8a8a90', { roughness: 0.7 }), soft('#444'), soft('#ffffff', { map: t, roughness: 0.9 }, { wrap: 0.3, amount: 0.12 }), soft('#c9b68c')], [0, 11, 0]); g.add(body);
  const roof = soft('#566274', { roughness: 0.6 });
  for (let i = 0; i < len / 5; i++) { g.add(box(0.7, 3, 0.7, soft(stone), [-len / 2 + 2.5 + i * 5, 23.5, 7.6])); g.add(mesh(new THREE.ConeGeometry(0.6, 2, 4), roof, [-len / 2 + 2.5 + i * 5, 26, 7.6], [0, Math.PI / 4, 0])); }
  g.add(mesh(new THREE.CylinderGeometry(9, 9, 3, 3), roof, [0, 23.5, -2], [0, 0, Math.PI / 2], [1, 1.6, 1]));
  return g;
}

export function makeBunting(len, sag = 0.9, cols = ['#c8202a', '#f2f0ea', '#1f4fa0']) {
  const g = new THREE.Group(), n = Math.round(len / 0.55), tri = new THREE.BufferGeometry();
  tri.setAttribute('position', new THREE.Float32BufferAttribute([-0.22, 0, 0, 0.22, 0, 0, 0, -0.42, 0], 3)); tri.computeVertexNormals();
  const pts = []; for (let i = 0; i <= 24; i++) { const u = i / 24; pts.push(V(u * len, -4 * sag * u * (1 - u), 0)); }
  g.add(mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 24, 0.012, 4), std('#f0ece0')));
  const mats = cols.map(c => std(c, { roughness: 0.8, side: THREE.DoubleSide })), flags = [];
  for (let i = 0; i < n; i++) { const u = (i + 0.5) / n, f = new THREE.Mesh(tri, mats[i % cols.length]); f.position.set(u * len, -4 * sag * u * (1 - u) - 0.01, 0); f.castShadow = true; f.userData.u = u; g.add(f); flags.push(f); }
  g.userData.flutter = (t) => { for (const f of flags) { f.rotation.y = Math.sin(t * 2.4 + f.userData.u * 17) * 0.35; f.rotation.z = Math.sin(t * 1.7 + f.userData.u * 9) * 0.06; } };
  return g;
}

/** a burst of sparkles: call .at(tSinceBurst) every frame (a pure function of time). */
export function makeSparkles(n = 140, { color = '#ffe2a0', size = 0.09, speed = [1.2, 3.4], life = 1.0, gravity = 1.2, seed = 5, gain = 3.0 } = {}) {
  const R = rng(seed), g = new THREE.BufferGeometry(), pos = new Float32Array(n * 3), dir = new Float32Array(n * 3), rn = new Float32Array(n);
  for (let i = 0; i < n; i++) { const u = R() * 6.2832, v = Math.acos(2 * R() - 1), sp = speed[0] + R() * (speed[1] - speed[0]); dir[i * 3] = Math.sin(v) * Math.cos(u) * sp; dir[i * 3 + 1] = Math.cos(v) * sp * 0.8 + 0.4; dir[i * 3 + 2] = Math.sin(v) * Math.sin(u) * sp; rn[i] = R(); }
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('dir', new THREE.BufferAttribute(dir, 3)); g.setAttribute('rn', new THREE.BufferAttribute(rn, 1));
  const uT = { value: -1 }, uC = { value: new THREE.Vector3() }, uS = { value: 900 };
  const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, uniforms: { uT, uC, uS, uCol: { value: new THREE.Color(color) }, uSize: { value: size }, uLife: { value: life }, uG: { value: gravity }, uGain: { value: gain } },
    vertexShader: `uniform float uT; uniform vec3 uC; uniform float uS; uniform float uSize; uniform float uLife; uniform float uG; attribute vec3 dir; attribute float rn; varying float vA; varying float vR;
      void main(){ float a = uT / uLife; vA = (a < 0.0 || a > 1.0) ? 0.0 : (1.0 - a) * (0.55 + 0.45 * sin(uT * 30.0 + rn * 20.0)); vR = rn;
        vec3 p = uC + dir * uT * (1.0 - 0.45 * a) + vec3(0.0, -0.5 * uG * uT * uT, 0.0); vec4 mv = modelViewMatrix * vec4(p, 1.0); gl_Position = projectionMatrix * mv;
        gl_PointSize = vA <= 0.0 ? 0.0 : max(1.0, uSize * (0.5 + rn) * (1.0 - 0.6 * a) * uS / -mv.z); }`,
    fragmentShader: `uniform vec3 uCol; uniform float uGain; varying float vA; varying float vR;
      void main(){ vec2 c = gl_PointCoord - 0.5; float d = length(c); float core = smoothstep(0.5, 0.0, d); float star = max(smoothstep(0.07, 0.0, abs(c.x)) * smoothstep(0.5, 0.1, abs(c.y)), smoothstep(0.07, 0.0, abs(c.y)) * smoothstep(0.5, 0.1, abs(c.x)));
        float a = (core * 0.6 + star) * vA; gl_FragColor = vec4(uCol * uGain * a, a); }` });
  const pts = new THREE.Points(g, mat); pts.frustumCulled = false; pts.userData.noInk = true; pts.renderOrder = 6;
  return { points: pts, at(t, center = null, H = 1920, fovDeg = 34) { uT.value = t; if (center) uC.value.copy(center); uS.value = H / 2 / Math.tan(THREE.MathUtils.degToRad(fovDeg) / 2); } };
}

/** torn paper: instanced scraps that fly out of a point. .at(tSinceTear) */
export function makePaperScraps(n = 26, seed = 3) {
  const R = rng(seed), im = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.16, 0.11), new THREE.MeshStandardMaterial({ color: '#efe6cf', roughness: 0.95, side: THREE.DoubleSide }), n), o = new THREE.Object3D();
  const P = []; for (let i = 0; i < n; i++) P.push({ d: V((R() - 0.5) * 2.4, 1.2 + R() * 2.2, (R() - 0.2) * 2.0), r: V(R() * 9, R() * 9, R() * 9), s: 0.6 + R() * 1.4 }); im.frustumCulled = false; im.castShadow = true;
  const at = (t, c) => { for (let i = 0; i < n; i++) { const p = P[i], tt = Math.max(0, t); o.position.set(c.x + p.d.x * tt, c.y + p.d.y * tt - 4.2 * tt * tt, c.z + p.d.z * tt); o.rotation.set(p.r.x * tt, p.r.y * tt, p.r.z * tt); o.scale.setScalar(t < 0 ? 0.0001 : p.s * (1 - 0.35 * Math.min(1, tt / 1.6))); o.updateMatrix(); im.setMatrixAt(i, o.matrix); } im.instanceMatrix.needsUpdate = true; };
  at(-1, V()); return { mesh: im, at };
}

/** a hanging banner (plane with a canvas) */
export function makeBanner(w, h, text, bg = '#c8202a', fg = '#f6f1e2') {
  const t = ctex(1024, Math.round(1024 * h / w), (x, W, H) => { x.fillStyle = bg; x.fillRect(0, 0, W, H); x.strokeStyle = fg; x.lineWidth = 10; x.strokeRect(14, 14, W - 28, H - 28); x.fillStyle = fg; x.font = `900 ${Math.round(H * 0.42)}px Impact, sans-serif`; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(text, W / 2, H * 0.52); });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h, 16, 4), soft('#ffffff', { map: t, side: THREE.DoubleSide, roughness: 0.85 }, { wrap: 0.4 })); m.castShadow = true;
  m.userData.wave = (tt) => { const p = m.geometry.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i); p.setZ(i, Math.sin(x * 1.3 + tt * 1.6) * 0.06 + Math.sin(x * 0.5 - tt) * 0.04); } p.needsUpdate = true; m.geometry.computeVertexNormals(); };
  return m;
}
