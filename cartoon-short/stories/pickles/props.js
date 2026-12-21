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
    const arm = new THREE.CatmullRomCurve3([new THREE.Vector3(0.03 * s, 0.265, 0), new THREE.Vector3(0.07 * s, 0.295, 0.004), new THREE.Vector3(0.076 * s, 0.352, 0.004), new THREE.Vector3(0.05 * s, 0.416, 0)]);
    g.add(mesh(new THREE.TubeGeometry(arm, 18, 0.0125, 10, false), gold));
    g.add(mesh(new THREE.SphereGeometry(0.0135, 12, 10), gold, [0.05 * s, 0.416, 0]));                 // the hand, pressed into the cup
    g.add(mesh(new THREE.SphereGeometry(1, 14, 10), gold, [0.022 * s, 0.232, -0.032], [0.35, 0.1 * s, 0.1 * s], [0.006, 0.04, 0.017]));   // small folded wings
  }
  const cup = prof([[0.0, 0.0], [0.026, 0.0], [0.04, 0.016], [0.064, 0.05], [0.088, 0.098], [0.098, 0.126], [0.09, 0.126], [0.084, 0.11], [0.0, 0.098]], 8);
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
  const news = (() => {                                                                  // newsprint: columns of grey text, a bold headline block, a photo box
    const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'); x.fillStyle = '#e6dec8'; x.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 700; i++) { x.fillStyle = `rgba(80,64,40,${Math.random() * 0.08})`; x.fillRect(Math.random() * 256, Math.random() * 256, 2, 2); }
    x.fillStyle = '#2a2a2a'; x.fillRect(10, 12, 236, 5); x.fillStyle = '#1c1c1c'; x.font = '900 40px Impact, sans-serif'; x.fillText('LATE', 12, 62); x.fillText('NEWS', 118, 62);
    x.fillStyle = 'rgba(40,40,40,0.55)'; for (let col = 0; col < 3; col++) for (let r = 0; r < 14; r++) x.fillRect(12 + col * 80, 80 + r * 11, 62 - ((r * 7 + col * 3) % 5) * 5, 4);
    x.fillStyle = 'rgba(60,60,60,0.45)'; x.fillRect(132, 150, 100, 70);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
  })();
  const g = new THREE.Group(), paper = soft('#ffffff', { roughness: 0.95, map: news }, { wrap: 0.4 });
  const geo = new THREE.BoxGeometry(0.3, 0.42, 0.22, 6, 8, 5), p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) { const k = Math.sin(p.getX(i) * 31 + p.getY(i) * 17) * 0.012 + Math.sin(p.getZ(i) * 27 + p.getX(i) * 11) * 0.01; p.setXYZ(i, p.getX(i) * (1 + k), p.getY(i) * (1 + k * 0.5), p.getZ(i) * (1 + k)); }
  geo.computeVertexNormals(); const b = mesh(geo, paper, [0, 0.21, 0]); g.add(b);
  for (const y of [0.1, 0.3]) { const s = mesh(new THREE.TorusGeometry(0.17, 0.006, 6, 24), std('#b79a62'), [0, y, 0], [Math.PI / 2, 0, 0], [1, 0.75, 1]); g.add(s); }
  g.userData.body = b; return g;
}
export function makeMoneyBag() {
  const g = new THREE.Group();
  const weave = (() => { const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'); x.fillStyle = '#a98250'; x.fillRect(0, 0, 256, 256); for (let i = 0; i < 256; i += 4) { x.fillStyle = `rgba(70,44,14,${0.12 + 0.1 * ((i / 4) % 3) / 2})`; x.fillRect(i, 0, 2, 256); x.fillRect(0, i, 256, 2); } const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(3, 3); t.anisotropy = 4; return t; })();
  const cloth = soft('#ffffff', { map: weave, roughness: 0.96 }, { wrap: 0.4 });
  const prof = [[0.0, 0.0], [0.14, 0.008], [0.225, 0.07], [0.255, 0.17], [0.225, 0.28], [0.15, 0.37], [0.085, 0.425], [0.058, 0.455]].map(([r, y]) => new THREE.Vector2(r, y));
  g.add(mesh(new THREE.LatheGeometry(prof, 28), cloth));                                                                        // squat sack, wide at the bottom, gathered at the neck
  const mouth = mesh(new THREE.CylinderGeometry(0.115, 0.058, 0.11, 16, 1, true), soft('#ffffff', { map: weave, roughness: 0.96, side: THREE.DoubleSide }, { wrap: 0.4 }), [0.025, 0.505, 0]);
  mouth.rotation.z = -0.38; g.add(mouth);                                                                                        // the floppy, tilted top
  g.add(mesh(new THREE.TorusGeometry(0.062, 0.016, 6, 16), std('#4a3418'), [0, 0.452, 0], [Math.PI / 2, 0, 0]));                 // the string round the neck
  g.add(sph(0.022, std('#4a3418'), [0.06, 0.445, 0.03]), sph(0.019, std('#4a3418'), [0.075, 0.43, 0.0]));                         // knot
  const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'); x.fillStyle = '#2a1a08'; x.font = 'bold 96px serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('\u00a3', 64, 70);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; const dec = new THREE.Mesh(new THREE.PlaneGeometry(0.17, 0.17), new THREE.MeshStandardMaterial({ map: t, transparent: true, roughness: 0.9 })); dec.position.set(0, 0.18, 0.252); g.add(dec);
  return g;
}


/** a desk flip calendar. userData.set(i, f): page i is showing and page i+1 is flipping up and over the top (f 0..1 = how far it has flipped) */
export function makeCalendar(pages) {
  const W = 0.26, H = 0.2, g = new THREE.Group(), wood = soft('#5a3a22', { roughness: 0.45, clearcoat: 0.3 }), brass = phys('#c9a050', { metalness: 1, roughness: 0.3 });
  g.add(box(0.32, 0.025, 0.16, wood, [0, 0.0125, 0]));
  const tilt = new THREE.Group(); tilt.position.set(0, 0.025, -0.03); tilt.rotation.x = -0.2; g.add(tilt);
  tilt.add(box(W + 0.03, H + 0.03, 0.014, wood, [0, (H + 0.03) / 2, -0.01]));
  const draw = (idx) => {
    const c = document.createElement('canvas'); c.width = 260; c.height = 200; const x = c.getContext('2d'); const pg = pages[Math.min(pages.length - 1, Math.max(0, idx))];
    x.fillStyle = '#f6f0e0'; x.fillRect(0, 0, 260, 200); x.fillStyle = '#b32428'; x.fillRect(0, 0, 260, 46); x.fillStyle = '#fff5e0'; x.font = '700 28px Fredoka, sans-serif'; x.textAlign = 'center'; x.fillText(pg.head, 130, 33);
    x.fillStyle = '#1c1c1c'; x.font = '900 104px Impact, sans-serif'; x.fillText(pg.day, 130, 143); x.fillStyle = '#7a1f1f'; x.font = '700 26px Fredoka, sans-serif'; x.fillText(pg.wd, 130, 182);
    x.fillStyle = '#2a2a2a'; for (const px of [38, 222]) { x.beginPath(); x.arc(px, 12, 6, 0, 7); x.fill(); }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
  };
  const pageMat = (i) => soft('#ffffff', { map: draw(i), roughness: 0.9 }, { wrap: 0.35 });
  const under = new THREE.Mesh(new THREE.PlaneGeometry(W, H), pageMat(1)); under.position.set(0, H / 2, 0.004); tilt.add(under);
  const hinge = new THREE.Group(); hinge.position.set(0, H, 0.01); tilt.add(hinge);
  const top = new THREE.Mesh(new THREE.PlaneGeometry(W, H), pageMat(0)); top.position.set(0, -H / 2, 0); hinge.add(top);
  const back = new THREE.Mesh(new THREE.PlaneGeometry(W, H), soft('#efe7d2', { roughness: 0.9, side: THREE.BackSide }, { wrap: 0.35 })); back.position.copy(top.position); hinge.add(back);   // a flipped page shows blank paper, never mirrored print
  for (const px of [-0.09, 0.09]) tilt.add(mesh(new THREE.TorusGeometry(0.014, 0.003, 6, 14), brass, [px, H, 0.012], [0, Math.PI / 2, 0]));
  const cache = { u: -1, t: -1 };
  g.userData.set = (i, f) => {
    if (cache.t !== i) { top.material.map.dispose(); top.material.map = draw(i); top.material.needsUpdate = true; cache.t = i; }
    if (cache.u !== i + 1) { under.material.map.dispose(); under.material.map = draw(i + 1); under.material.needsUpdate = true; cache.u = i + 1; }
    const e = f * f * (3 - 2 * f); hinge.rotation.x = -e * Math.PI * 0.98; top.visible = back.visible = f < 0.94;
  };
  g.userData.set(0, 0); return g;
}

/** a pair of handcuffs: userData.at(a, b) puts a ring round each wrist point and stretches the chain between them */
export function makeCuffs() {
  const g = new THREE.Group(), steel = phys('#c9ced6', { metalness: 1, roughness: 0.22, clearcoat: 0.4 });
  const r1 = mesh(new THREE.TorusGeometry(0.052, 0.011, 8, 20), steel), r2 = r1.clone(), ch = mesh(new THREE.CapsuleGeometry(0.008, 0.1, 3, 6), steel);
  g.add(r1, r2, ch); const up = V0(0, 1, 0);
  g.userData.at = (a, b) => { r1.position.copy(a); r2.position.copy(b); const d = b.clone().sub(a), L = Math.max(0.001, d.length()); ch.position.copy(a).addScaledVector(d, 0.5); ch.scale.set(1, L / 0.1, 1); ch.quaternion.setFromUnitVectors(up, d.clone().normalize());
    for (const r of [r1, r2]) r.quaternion.setFromUnitVectors(V0(0, 0, 1), d.clone().normalize()); };
  return g;
}
const V0 = (x, y, z) => new THREE.Vector3(x, y, z);
