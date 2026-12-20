// Props for the Pickles film: the Jules Rimet Trophy, glass case, newspapers, notes, bags...
import * as THREE from 'three';
import { std, phys, soft, mesh, box, cyl, sph } from './envs.js';

export const GOLD = () => phys('#f2bd4c', { metalness: 0.92, roughness: 0.26, clearcoat: 0.6, clearcoatRoughness: 0.1, emissive: '#4a2d06', emissiveIntensity: 0.6, envMapIntensity: 1.5 });
function lapis() {
  const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'); x.fillStyle = '#1c3c8c'; x.fillRect(0, 0, 128, 128);
  for (let i = 0; i < 260; i++) { x.fillStyle = Math.random() < 0.5 ? '#d9b84a' : '#3f66c8'; x.globalAlpha = 0.5 + Math.random() * 0.5; x.fillRect(Math.random() * 128, Math.random() * 128, 1 + Math.random() * 2, 1 + Math.random() * 2); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return phys('#ffffff', { map: t, roughness: 0.25, clearcoat: 0.7 });
}

/** The Jules Rimet Trophy: a winged Nike on a lapis base, arms raised to hold an octagonal cup. About 0.5 m tall at scale 1 (a touch bigger than life). */
export function makeTrophy(scale = 1) {
  const g = new THREE.Group(), gold = GOLD(), goldFlat = GOLD(); goldFlat.flatShading = true; goldFlat.side = THREE.DoubleSide; goldFlat.emissive.set('#8a5512'); goldFlat.emissiveIntensity = 0.85; goldFlat.roughness = 0.34;
  const prof = (pts, seg = 40) => new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r, y)), seg);
  g.add(cyl(0.097, 0.1, 0.012, gold, [0, 0.006, 0], 8));                       // base: gold foot, two lapis steps, gold ring
  g.add(cyl(0.083, 0.092, 0.05, lapis(), [0, 0.037, 0], 8));
  g.add(cyl(0.074, 0.08, 0.016, gold, [0, 0.07, 0], 8));
  g.add(cyl(0.062, 0.07, 0.03, lapis(), [0, 0.093, 0], 8));
  // the robed figure: flared hem, slim waist, soft chest, neck
  const body = prof([[0.001, 0.108], [0.058, 0.108], [0.056, 0.124], [0.046, 0.15], [0.034, 0.19], [0.028, 0.225], [0.034, 0.255], [0.03, 0.275], [0.015, 0.292], [0.014, 0.3]]);
  g.add(mesh(body, gold));
  g.add(mesh(new THREE.SphereGeometry(0.021, 20, 14), gold, [0, 0.322, 0], null, [0.95, 1.12, 1]));
  for (const s of [1, -1]) {                                                    // arms: shoulder -> elbow -> hand under the cup
    const arm = new THREE.CatmullRomCurve3([new THREE.Vector3(0.03 * s, 0.265, 0), new THREE.Vector3(0.07 * s, 0.295, 0.004), new THREE.Vector3(0.078 * s, 0.35, 0.004), new THREE.Vector3(0.056 * s, 0.402, 0)]);
    g.add(mesh(new THREE.TubeGeometry(arm, 18, 0.0125, 10, false), gold));
    g.add(mesh(new THREE.SphereGeometry(1, 14, 10), gold, [0.022 * s, 0.232, -0.032], [0.35, 0.1 * s, 0.1 * s], [0.006, 0.04, 0.017]));   // small folded wings
  }
  const cup = prof([[0.0, 0.0], [0.02, 0.0], [0.03, 0.014], [0.06, 0.048], [0.088, 0.098], [0.098, 0.126], [0.09, 0.126], [0.084, 0.11], [0.0, 0.098]], 8);
  g.add(mesh(cup, goldFlat, [0, 0.384, 0]));
  g.scale.setScalar(scale); g.userData.height = 0.52 * scale; return g;
}

/** a glass display case on a wooden plinth */
export function makeCase(w = 0.7, h = 0.7, d = 0.7) {
  const g = new THREE.Group();
  g.add(box(w + 0.1, 0.8, d + 0.1, soft('#4a3020', { roughness: 0.5, clearcoat: 0.3 }), [0, 0.4, 0]));
  const brass = phys('#b88a3a', { metalness: 1, roughness: 0.3 });
  g.add(box(w + 0.12, 0.03, d + 0.12, brass, [0, 0.815, 0]));
  const glass = phys('#cfe6f0', { roughness: 0.03, transparent: true, opacity: 0.16, clearcoat: 1, clearcoatRoughness: 0.02, envMapIntensity: 1.6, side: THREE.DoubleSide }); glass.depthWrite = false;
  const lid = new THREE.Group(); g.add(lid); g.userData.lid = lid;                       // glass + posts + top frame lift as one piece
  const gl = mesh(new THREE.BoxGeometry(w, h, d), glass, [0, 0.83 + h / 2, 0]); gl.castShadow = false; lid.add(gl); g.userData.glass = gl;
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) lid.add(box(0.02, h, 0.02, brass, [sx * w / 2, 0.83 + h / 2, sz * d / 2]));
  for (const s of [-1, 1]) { lid.add(box(w + 0.02, 0.02, 0.02, brass, [0, 0.83 + h, s * d / 2])); lid.add(box(0.02, 0.02, d + 0.02, brass, [s * w / 2, 0.83 + h, 0])); }
  g.userData.floorY = 0.83; return g;
}

/** a flat paper prop with a canvas texture: newspaper, note, poster... draw(ctx, w, h) paints it */
export function makePaper(w, h, draw, { px = 512, tint = '#f2ead6', curl = 0 } = {}) {
  const c = document.createElement('canvas'); c.width = px; c.height = Math.round(px * h / w); const x = c.getContext('2d');
  x.fillStyle = tint; x.fillRect(0, 0, c.width, c.height);
  for (let i = 0; i < 1200; i++) { x.fillStyle = `rgba(90,70,40,${Math.random() * 0.05})`; x.fillRect(Math.random() * c.width, Math.random() * c.height, 2, 2); }
  draw(x, c.width, c.height);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const geo = new THREE.PlaneGeometry(w, h, 12, 12);
  if (curl) { const p = geo.attributes.position; for (let i = 0; i < p.count; i++) { const x0 = p.getX(i); p.setZ(i, Math.sin(x0 / w * Math.PI) * curl + p.getY(i) * 0.1 * curl); } geo.computeVertexNormals(); }
  const m = mesh(geo, soft('#ffffff', { map: t, roughness: 0.9, side: THREE.DoubleSide }, { wrap: 0.4 })); return m;
}
export function headlineDraw(headline, sub = '', col = '#1a1a1a') {
  return (x, W, H) => {
    x.fillStyle = col; x.textAlign = 'center'; x.font = `bold ${Math.round(W * 0.07)}px serif`; x.fillText('THE DAILY NEWS', W / 2, H * 0.09);
    x.fillRect(W * 0.06, H * 0.12, W * 0.88, 3);
    const words = headline.split(' '); let lines = [], cur = ''; x.font = `900 ${Math.round(W * 0.15)}px Impact, sans-serif`;
    for (const wd of words) { const tst = cur ? cur + ' ' + wd : wd; if (x.measureText(tst).width > W * 0.88 && cur) { lines.push(cur); cur = wd; } else cur = tst; } lines.push(cur);
    lines.forEach((l, i) => x.fillText(l, W / 2, H * 0.3 + i * W * 0.17));
    x.fillStyle = 'rgba(40,40,40,0.55)'; for (let i = 0; i < 14; i++) x.fillRect(W * 0.06, H * (0.62 + i * 0.025), W * 0.88 * (0.7 + 0.3 * ((i * 7) % 5) / 5), 5);
  };
}
/** a lumpy bundle of newspaper tied with string (the parcel) */
export function makeParcel() {
  const g = new THREE.Group(), paper = soft('#e4dcc4', { roughness: 0.95 }, { wrap: 0.4 });
  const geo = new THREE.BoxGeometry(0.3, 0.42, 0.22, 6, 8, 5), p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) { const k = Math.sin(p.getX(i) * 31 + p.getY(i) * 17) * 0.012 + Math.sin(p.getZ(i) * 27 + p.getX(i) * 11) * 0.01; p.setXYZ(i, p.getX(i) * (1 + k), p.getY(i) * (1 + k * 0.5), p.getZ(i) * (1 + k)); }
  geo.computeVertexNormals(); const b = mesh(geo, paper, [0, 0.21, 0]); g.add(b);
  for (const y of [0.1, 0.3]) { const s = mesh(new THREE.TorusGeometry(0.17, 0.006, 6, 24), std('#b79a62'), [0, y, 0], [Math.PI / 2, 0, 0], [1, 0.75, 1]); g.add(s); }
  g.userData.body = b; return g;
}
export function makeMoneyBag() {
  const g = new THREE.Group(), cloth = soft('#8a6a3c', { roughness: 0.95 }, { wrap: 0.4 });
  g.add(sph(0.21, cloth, [0, 0.19, 0], [1, 0.95, 0.92])); g.add(cyl(0.06, 0.085, 0.1, cloth, [0, 0.38, 0], 16));
  g.add(mesh(new THREE.CylinderGeometry(0.13, 0.06, 0.12, 16, 1, true), soft('#8a6a3c', { roughness: 0.95, side: THREE.DoubleSide }, { wrap: 0.4 }), [0, 0.48, 0]));   // flared, floppy mouth
  g.add(mesh(new THREE.TorusGeometry(0.068, 0.014, 6, 16), std('#5a4020'), [0, 0.4, 0], [Math.PI / 2, 0, 0]));
  const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'); x.fillStyle = '#2a1a08'; x.font = 'bold 90px serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('\u00a3', 64, 70);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; const dec = new THREE.Mesh(new THREE.PlaneGeometry(0.2, 0.2), new THREE.MeshStandardMaterial({ map: t, transparent: true, roughness: 0.9 })); dec.position.set(0, 0.2, 0.185); g.add(dec);
  return g;
}
