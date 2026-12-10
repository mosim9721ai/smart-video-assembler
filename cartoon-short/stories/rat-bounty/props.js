// 3D props for colonial Hanoi. Built from primitives + painted textures.
// (Positions are always set on the child before adding it, never through a chained add().)
import * as THREE from 'three';
import * as P from '../../src/props.js';
import * as X from './tex.js';

const { lam, mesh, box } = P;

export function villa({ w = 8, h = 8.5, d = 9, seed = 1, night = false, floors = 2 } = {}) {
  const g = new THREE.Group();
  const facade = X.toTex(X.villaFacadeCanvas({ seed, night, floors, bays: w > 9 ? 4 : 3 })); facade.wrapS = facade.wrapT = THREE.ClampToEdgeWrapping;
  const wall = X.WALLS[seed % X.WALLS.length];
  const side = lam({ map: X.plasterTex(d / 4, h / 4, wall, seed) });
  const front = new THREE.MeshLambertMaterial({ map: facade, emissive: night ? '#ffb060' : '#000000', emissiveMap: night ? facade : null, emissiveIntensity: night ? 0.25 : 0 });
  const body = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), [side, side, side, side, front, side]);
  body.position.set(0, h / 2, 0); body.castShadow = body.receiveShadow = true; g.add(body);
  // hip roof: 4-sided pyramid squashed to the footprint, with eaves
  const rg = new THREE.ConeGeometry(Math.SQRT1_2 * 1.0, 1, 4, 1); rg.rotateY(Math.PI / 4);
  const roof = new THREE.Mesh(rg, lam({ map: X.roofTileTex(3, 3, seed) })); roof.scale.set(w + 1.2, 2.6, d + 1.2); roof.position.set(0, h + 1.3, 0);
  roof.castShadow = roof.receiveShadow = true; g.add(roof);
  const eave = box(w + 1.0, 0.25, d + 1.0, lam(X.hsl(wall[0], 30, 86)), 0, h - 0.05, 0); g.add(eave);
  // balcony slab sticking out of the upper floor
  if (floors > 1) { const bal = box(w * 0.66, 0.18, 0.7, lam(X.hsl(wall[0], 30, 86)), 0, h / floors - 0.1, d / 2 + 0.35); g.add(bal); }
  return g;
}

// flame tree (phuong vi): umbrella canopy, red blossom clusters in June
export function flameTree(seed = 1, bloom = 0.6) {
  const g = new THREE.Group(); const r = X.rng(seed);
  const bark = lam('#6a5040');
  const trunk = mesh(new THREE.CylinderGeometry(0.16, 0.26, 3.6, 7), bark, 0, 1.8, 0); trunk.rotation.z = (r() - 0.5) * 0.12; g.add(trunk);
  for (let k = 0; k < 3; k++) { const br = mesh(new THREE.CylinderGeometry(0.06, 0.11, 1.6, 5), bark, 0, 3.6, 0); br.rotation.z = (k - 1) * 0.9; br.rotation.y = k * 2.1; br.translateY(0.6); g.add(br); }
  const leaf = new THREE.MeshLambertMaterial({ color: '#4f8a3a' }), leaf2 = new THREE.MeshLambertMaterial({ color: '#6aa246' });
  const red = new THREE.MeshLambertMaterial({ color: '#e8452c', emissive: '#5a1006', emissiveIntensity: 0.3 });
  for (let i = 0; i < 9; i++) {
    const a = i / 9 * Math.PI * 2 + r(), rr = 1.0 + r() * 1.3;
    const s = mesh(new THREE.IcosahedronGeometry(0.9 + r() * 0.6, 1), r() < bloom * 0.5 ? red : (i % 2 ? leaf : leaf2), Math.cos(a) * rr, 4.2 + r() * 0.7, Math.sin(a) * rr);
    s.scale.y = 0.55; g.add(s);
  }
  const top = mesh(new THREE.IcosahedronGeometry(1.6, 1), leaf2, 0, 4.9, 0); top.scale.y = 0.5; g.add(top);
  for (let i = 0; i < Math.round(10 * bloom); i++) { const a = r() * 7, rr = r() * 2.2; const s = mesh(new THREE.IcosahedronGeometry(0.42 + r() * 0.25, 0), red, Math.cos(a) * rr, 5.0 + r() * 0.5, Math.sin(a) * rr); s.scale.y = 0.6; g.add(s); }
  return g;
}

// St Joseph's-style neo-gothic cathedral with twin square towers (Hanoi, 1886)
export function cathedral() {
  const g = new THREE.Group();
  const facadeT = X.toTex(X.cathedralFacadeCanvas()); facadeT.wrapS = facadeT.wrapT = THREE.ClampToEdgeWrapping;
  const towerT = X.toTex(X.towerFaceCanvas()); towerT.wrapS = towerT.wrapT = THREE.ClampToEdgeWrapping;
  const stone = lam('#86848f');
  const nave = new THREE.Mesh(new THREE.BoxGeometry(12, 18, 30), [stone, stone, stone, stone, lam({ map: facadeT }), stone]);
  nave.position.set(0, 9, -15); nave.castShadow = nave.receiveShadow = true; g.add(nave);
  const gable = P.gableRoof(12, 30, 5, lam('#5a5866'), 0.2); gable.position.set(0, 18, -15); g.add(gable);
  for (const sd of [-1, 1]) {
    const tw = new THREE.Mesh(new THREE.BoxGeometry(6, 31, 6), [lam({ map: towerT }), lam({ map: towerT }), stone, stone, lam({ map: towerT }), stone]);
    tw.position.set(sd * 8.2, 15.5, -2.5); tw.castShadow = tw.receiveShadow = true; g.add(tw);
    const cap = box(6.6, 0.8, 6.6, lam('#6e6c78'), sd * 8.2, 31, -2.5); g.add(cap);
    for (const [dx, dz] of [[-2.9, -2.9], [2.9, -2.9], [-2.9, 2.9], [2.9, 2.9]]) { const pin = mesh(new THREE.ConeGeometry(0.35, 2.4, 4), lam('#6e6c78'), sd * 8.2 + dx, 32.9, -2.5 + dz); g.add(pin); }
    const crossV = box(0.25, 2.2, 0.25, lam('#3a3440'), sd * 8.2, 31.8, -2.5), crossH = box(1.2, 0.25, 0.25, lam('#3a3440'), sd * 8.2, 32.9, -2.5); g.add(crossV, crossH);
  }
  return g;
}

// rickshaw (xe keo): two big spoked wheels, a hooded seat and long shafts
export function rickshaw() {
  const g = new THREE.Group();
  const wood = lam('#3a2a2a'), red = lam('#8a2a2a');
  for (const sd of [-1, 1]) {
    const wheel = mesh(new THREE.TorusGeometry(0.62, 0.04, 6, 24), wood, sd * 0.55, 0.64, 0); wheel.rotation.y = Math.PI / 2; g.add(wheel);
    for (let k = 0; k < 8; k++) { const sp = mesh(new THREE.BoxGeometry(0.02, 1.2, 0.02), wood, sd * 0.55, 0.64, 0); sp.rotation.x = k * Math.PI / 8; g.add(sp); }
  }
  const seat = box(1.1, 0.4, 0.7, red, 0, 0.75, 0.05); g.add(seat);
  const back = box(1.1, 0.7, 0.12, red, 0, 1.15, -0.28); g.add(back);
  const hood = mesh(new THREE.CylinderGeometry(0.6, 0.6, 1.15, 12, 1, true, 0, Math.PI), new THREE.MeshLambertMaterial({ color: '#2a2a36', side: THREE.DoubleSide }), 0, 1.5, -0.1);
  hood.rotation.z = Math.PI / 2; hood.rotation.y = Math.PI / 2; hood.scale.set(1, 1, 0.8); g.add(hood);
  for (const sd of [-1, 1]) { const sh = box(0.06, 0.06, 2.3, wood, sd * 0.42, 0.68, 1.3); sh.rotation.x = 0.08; g.add(sh); }
  return g;
}

// round iron manhole cover + dark shaft below (the cover can be slid off)
export function manhole() {
  const g = new THREE.Group();
  const cv = X.makeCanvas(256, 256), x = cv.getContext('2d');
  x.fillStyle = '#4a4650'; x.beginPath(); x.arc(128, 128, 126, 0, 7); x.fill();
  x.strokeStyle = '#2a2630'; x.lineWidth = 6; for (let rr = 30; rr < 126; rr += 24) { x.beginPath(); x.arc(128, 128, rr, 0, 7); x.stroke(); }
  for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4; x.beginPath(); x.moveTo(128, 128); x.lineTo(128 + Math.cos(a) * 126, 128 + Math.sin(a) * 126); x.stroke(); }
  x.fillStyle = '#c9c0a0'; x.font = 'bold 26px serif'; x.textAlign = 'center'; x.fillText('EGOUTS', 128, 138);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace;
  const lid = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.06, 28), [lam('#3a3640'), lam({ map: t }), lam('#3a3640')]);
  lid.position.set(0, 0.03, 0); lid.castShadow = lid.receiveShadow = true; g.add(lid);
  const ring = mesh(new THREE.TorusGeometry(0.44, 0.04, 6, 28), lam('#5a5660'), 0, 0.01, 0); ring.rotation.x = Math.PI / 2; g.add(ring);
  const hole = new THREE.Mesh(new THREE.CircleGeometry(0.42, 28), new THREE.MeshBasicMaterial({ color: '#120c14' })); hole.rotation.x = -Math.PI / 2; hole.position.y = 0.008; g.add(hole);
  return { group: g, lid, hole };
}

export function streetLamp(night = false) { return P.gasLamp(night, 3.4); }

// office/bank style wooden counter with a brass grille section
export function counter(len = 6) {
  const g = new THREE.Group();
  const panel = new THREE.Mesh(new THREE.BoxGeometry(len, 1.05, 0.7), lam('#7a4a2a'));
  panel.position.set(0, 0.525, 0); panel.castShadow = panel.receiveShadow = true; g.add(panel);
  for (let i = 0; i < Math.floor(len / 1.2); i++) { const fr = box(0.9, 0.7, 0.02, lam('#5e3820'), -len / 2 + 0.6 + i * 1.2, 0.17, 0.36); g.add(fr); }
  const top = box(len + 0.2, 0.08, 0.9, lam('#9a6a3a'), 0, 1.05, 0); g.add(top);
  const brass = lam({ color: '#c9a24a', emissive: '#3a2a08', emissiveIntensity: 0.2 });
  for (let i = 0; i <= 14; i++) { const bar = mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.75, 5), brass, len / 2 - 2.2 + i * 0.14, 1.5, -0.05); g.add(bar); }
  const rail = box(2.1, 0.05, 0.05, brass, len / 2 - 1.22, 1.85, -0.05); g.add(rail);
  return g;
}

// glass jar for tails (transparent), returns { group, glass }
export function jar() {
  const g = new THREE.Group();
  const glass = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.2, 0.55, 20, 1, true), new THREE.MeshLambertMaterial({ color: '#cfe8ee', transparent: true, opacity: 0.35, side: THREE.DoubleSide, depthWrite: false }));
  glass.position.y = 0.3; g.add(glass);
  const bottom = mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.03, 20), lam('#a9c9cf'), 0, 0.03, 0); g.add(bottom);
  const lip = mesh(new THREE.TorusGeometry(0.22, 0.02, 6, 20), lam('#bcd8de'), 0, 0.58, 0); lip.rotation.x = Math.PI / 2; g.add(lip);
  glass.userData.noInk = true;
  return { group: g, glass };
}

export function coinStack(n = 6) {
  const g = new THREE.Group(); const gold = lam({ color: '#f2c53d', emissive: '#5a3a00', emissiveIntensity: 0.25 });
  for (let i = 0; i < n; i++) { const c = mesh(new THREE.CylinderGeometry(0.07, 0.07, 0.018, 16), gold, (i % 2) * 0.005, 0.01 + i * 0.019, 0); g.add(c); }
  return g;
}
export function coin() { const c = mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.02, 20), lam({ color: '#f5cd45', emissive: '#6a4a00', emissiveIntensity: 0.3 }), 0, 0, 0); return c; }

export function desk() {
  const g = new THREE.Group(); const wood = lam('#6a3e22');
  g.add(box(2.2, 0.08, 1.1, lam('#7e4c2a'), 0, 0.92, 0));
  for (const sx of [-1, 1]) g.add(box(0.7, 0.88, 1.0, wood, sx * 0.72, 0, 0));
  g.add(box(2.1, 0.02, 1.0, lam('#2f5a46'), 0, 1.0, 0)); // leather top
  return g;
}
export function chair(color = '#6a3e22') {
  const g = new THREE.Group(); const wood = lam(color);
  g.add(box(0.5, 0.06, 0.5, wood, 0, 0.48, 0)); g.add(box(0.5, 0.6, 0.06, wood, 0, 0.5, -0.22));
  for (const [x, z] of [[-0.21, -0.21], [0.21, -0.21], [-0.21, 0.21], [0.21, 0.21]]) g.add(box(0.05, 0.48, 0.05, wood, x, 0, z));
  return g;
}
export function ceilingFan() {
  const g = new THREE.Group(); const m = lam('#3a2a2a');
  g.add(mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.6, 5), m, 0, -0.3, 0));
  g.add(mesh(new THREE.CylinderGeometry(0.12, 0.1, 0.14, 10), lam('#c9a24a'), 0, -0.62, 0));
  const blades = new THREE.Group(); blades.position.y = -0.66; g.add(blades);
  for (let k = 0; k < 4; k++) { const b = box(0.9, 0.02, 0.16, lam('#7a5030'), 0, 0, 0); b.position.set(Math.cos(k * Math.PI / 2) * 0.5, 0, Math.sin(k * Math.PI / 2) * 0.5); b.rotation.y = -k * Math.PI / 2; blades.add(b); }
  return { group: g, blades };
}
// window opening with louvered shutters, bright outside and a sunbeam
export function brightWindow(w = 1.2, h = 2.2, shutter = '#3f7a5a') {
  const g = new THREE.Group();
  const sky = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: '#fff3d6' })); sky.position.set(0, h / 2, -0.05); sky.userData.noInk = true; g.add(sky);
  const frame = lam('#efe6d2');
  g.add(box(w + 0.2, 0.12, 0.15, frame, 0, h, 0), box(w + 0.2, 0.12, 0.25, frame, 0, -0.06, 0.05));
  g.add(box(0.1, h, 0.15, frame, -w / 2 - 0.05, 0, 0), box(0.1, h, 0.15, frame, w / 2 + 0.05, 0, 0));
  const sc = X.makeCanvas(64, 256), sx = sc.getContext('2d'); sx.fillStyle = shutter; sx.fillRect(0, 0, 64, 256); sx.strokeStyle = 'rgba(20,40,30,0.6)'; sx.lineWidth = 3; for (let y = 8; y < 250; y += 9) { sx.beginPath(); sx.moveTo(4, y); sx.lineTo(60, y); sx.stroke(); }
  const st = new THREE.CanvasTexture(sc); st.colorSpace = THREE.SRGBColorSpace;
  for (const sd of [-1, 1]) { const sh = new THREE.Mesh(new THREE.BoxGeometry(w / 2, h, 0.04), lam({ map: st })); sh.position.set(sd * (w / 2 + w / 4 + 0.05), h / 2, 0.25); sh.rotation.y = sd * -1.2; sh.castShadow = true; g.add(sh); }
  return g;
}
// additive light shaft (sunbeam / manhole beam)
export function lightShaft(w = 1.2, len = 5, color = '#fff0c0', opacity = 0.22) {
  const c = X.makeCanvas(64, 256), x = c.getContext('2d');
  const gr = x.createLinearGradient(0, 0, 0, 256); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = gr; x.fillRect(0, 0, 64, 256);
  const gh = x.createLinearGradient(0, 0, 64, 0); gh.addColorStop(0, 'rgba(0,0,0,1)'); gh.addColorStop(0.3, 'rgba(0,0,0,0)'); gh.addColorStop(0.7, 'rgba(0,0,0,0)'); gh.addColorStop(1, 'rgba(0,0,0,1)');
  x.globalCompositeOperation = 'destination-out'; x.fillStyle = gh; x.fillRect(0, 0, 64, 256);
  const t = new THREE.CanvasTexture(c);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, len), new THREE.MeshBasicMaterial({ map: t, color, transparent: true, opacity, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false }));
  m.geometry.translate(0, -len / 2, 0); m.userData.noInk = true; m.userData.isCard = true;
  return m;
}

// pedestal toilet with a high cistern and pull chain; returns { group, lid }
export function toilet() {
  const g = new THREE.Group(); const china = lam({ color: '#f4f2ec' });
  const prof = [[0, 0], [0.2, 0], [0.18, 0.08], [0.13, 0.2], [0.14, 0.32], [0.24, 0.4], [0.27, 0.44], [0.25, 0.46], [0.0, 0.46]].map(([a, b]) => new THREE.Vector2(a, b));
  const ped = new THREE.Mesh(new THREE.LatheGeometry(prof, 20), china); ped.scale.set(1, 1, 1.25); ped.castShadow = ped.receiveShadow = true; g.add(ped);
  const water = new THREE.Mesh(new THREE.CircleGeometry(0.2, 20), new THREE.MeshLambertMaterial({ color: '#9ec9d4' })); water.rotation.x = -Math.PI / 2; water.position.y = 0.4; water.scale.set(1, 1.25, 1); g.add(water);
  const seat = mesh(new THREE.TorusGeometry(0.21, 0.035, 6, 20), lam('#6a3e22'), 0, 0.48, 0); seat.rotation.x = Math.PI / 2; seat.scale.set(1, 1.25, 1); g.add(seat);
  const lidPivot = new THREE.Group(); lidPivot.position.set(0, 0.5, -0.27); g.add(lidPivot);
  const lid = mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.03, 20), lam('#7a4a2a'), 0, 0, 0.27); lid.scale.set(1, 1, 1.15); lidPivot.add(lid);
  g.add(box(0.06, 1.3, 0.06, lam('#9aa6ad'), 0, 0.45, -0.3));
  g.add(box(0.55, 0.3, 0.22, lam('#f4f2ec'), 0, 1.75, -0.36));
  const chain = box(0.015, 0.6, 0.015, lam('#c9a24a'), 0.22, 1.15, -0.28); g.add(chain);
  g.add(mesh(new THREE.SphereGeometry(0.035, 8, 6), lam('#e8e0d0'), 0.22, 1.13, -0.28));
  return { group: g, lid: lidPivot, water };
}
export function bathtub() {
  const g = new THREE.Group(); const enamel = lam('#f4f2ec');
  const tub = mesh(new THREE.CylinderGeometry(0.42, 0.42, 1.6, 20, 1, false, 0, Math.PI), enamel, 0, 0.62, 0); tub.rotation.z = Math.PI / 2; tub.rotation.y = Math.PI / 2; tub.scale.set(1, 1, 0.85); g.add(tub);
  const rim = box(1.62, 0.06, 0.74, lam('#e8e4da'), 0, 0.6, 0); g.add(rim);
  for (const [x, z] of [[-0.65, -0.25], [0.65, -0.25], [-0.65, 0.25], [0.65, 0.25]]) g.add(mesh(new THREE.SphereGeometry(0.07, 8, 6), lam('#c9a24a'), x, 0.08, z));
  return g;
}
export function pottedPalm(seed = 1) {
  const g = new THREE.Group(); const r = X.rng(seed);
  g.add(mesh(new THREE.CylinderGeometry(0.28, 0.2, 0.5, 12), lam('#b5523a'), 0, 0.25, 0));
  const leaf = lam({ color: '#4f8a3a', side: THREE.DoubleSide });
  for (let i = 0; i < 9; i++) {
    const a = i / 9 * Math.PI * 2 + r(); const fr = new THREE.Mesh(new THREE.PlaneGeometry(0.22, 1.1), leaf);
    fr.geometry.translate(0, 0.55, 0); fr.position.set(0, 0.5, 0); fr.rotation.set(0.5 + r() * 0.5, a, 0, 'YXZ'); fr.castShadow = true; g.add(fr);
  }
  return g;
}
// wooden rack of bamboo rat cages (rat farm)
export function cageRack(cols = 4, rows = 3) {
  const g = new THREE.Group(); const wood = lam('#7a5a3a');
  const bc = X.makeCanvas(128, 128), bx = bc.getContext('2d'); bx.clearRect(0, 0, 128, 128); bx.strokeStyle = '#c9a85a'; bx.lineWidth = 7; for (let i = 6; i < 128; i += 16) { bx.beginPath(); bx.moveTo(i, 0); bx.lineTo(i, 128); bx.stroke(); } bx.lineWidth = 9; bx.strokeRect(3, 3, 122, 122);
  const bt = new THREE.CanvasTexture(bc); bt.colorSpace = THREE.SRGBColorSpace;
  const bars = new THREE.MeshLambertMaterial({ map: bt, transparent: true, alphaTest: 0.4, side: THREE.DoubleSide });
  const cw = 0.7, ch = 0.5, cd = 0.55;
  for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
    const cage = new THREE.Mesh(new THREE.BoxGeometry(cw, ch, cd), bars); cage.position.set(-cols * cw / 2 + cw / 2 + i * cw, 0.35 + j * (ch + 0.12) + ch / 2, 0); cage.castShadow = true; g.add(cage);
    const floor = box(cw, 0.04, cd, lam('#a07a4a'), cage.position.x, cage.position.y - ch / 2 - 0.04, 0); g.add(floor);
  }
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) g.add(box(0.07, 0.35 + rows * (ch + 0.12) + 0.1, 0.07, wood, sx * (cols * cw / 2 + 0.03), 0, sz * cd / 2));
  return g;
}
export function hut() {
  const g = new THREE.Group();
  const walls = new THREE.Mesh(new THREE.BoxGeometry(5, 2.4, 4), lam({ map: X.bambooWeaveTex(3, 1.5) })); walls.position.y = 1.2; walls.castShadow = walls.receiveShadow = true; g.add(walls);
  const door = new THREE.Mesh(new THREE.PlaneGeometry(1.0, 1.8), new THREE.MeshBasicMaterial({ color: '#2a1e1a' })); door.position.set(0.6, 0.9, 2.01); g.add(door);
  const roof = P.gableRoof(5.6, 4.4, 2.0, lam({ map: X.thatchTex(2, 2) }), 0.5); roof.position.y = 2.4; roof.rotation.y = Math.PI / 2; g.add(roof);
  for (const sx of [-1, 1]) g.add(box(0.12, 2.6, 0.12, lam('#6a4a2a'), sx * 2.6, 0, 2.3));
  return g;
}
export function bambooClump(seed = 1) {
  const g = new THREE.Group(); const r = X.rng(seed); const cane = lam('#7a9a4a'), leaf = new THREE.MeshLambertMaterial({ color: '#5a8a3a' });
  for (let i = 0; i < 9; i++) { const h = 5 + r() * 3; const c = mesh(new THREE.CylinderGeometry(0.05, 0.07, h, 5), cane, (r() - 0.5) * 0.8, h / 2, (r() - 0.5) * 0.8); c.rotation.z = (r() - 0.5) * 0.3; c.rotation.x = (r() - 0.5) * 0.3; g.add(c); }
  for (let i = 0; i < 7; i++) { const s = mesh(new THREE.IcosahedronGeometry(0.9 + r() * 0.5, 1), leaf, (r() - 0.5) * 2, 4.5 + r() * 3, (r() - 0.5) * 2); s.scale.set(1, 1.4, 1); g.add(s); }
  return g;
}
export function bananaTree(seed = 1) {
  const g = new THREE.Group(); const r = X.rng(seed);
  g.add(mesh(new THREE.CylinderGeometry(0.14, 0.2, 2.4, 8), lam('#8aa25a'), 0, 1.2, 0));
  const lc = X.makeCanvas(64, 256), lx = lc.getContext('2d'); lx.fillStyle = '#5a9a3a'; lx.beginPath(); lx.moveTo(32, 0); lx.quadraticCurveTo(64, 80, 34, 256); lx.lineTo(30, 256); lx.quadraticCurveTo(0, 80, 32, 0); lx.fill(); lx.strokeStyle = '#3a6a2a'; lx.lineWidth = 3; lx.beginPath(); lx.moveTo(32, 0); lx.lineTo(32, 256); lx.stroke();
  const lt = new THREE.CanvasTexture(lc); lt.colorSpace = THREE.SRGBColorSpace;
  const lm = new THREE.MeshLambertMaterial({ map: lt, transparent: true, alphaTest: 0.5, side: THREE.DoubleSide });
  for (let i = 0; i < 7; i++) { const l = new THREE.Mesh(new THREE.PlaneGeometry(0.7, 2.2), lm); l.geometry.translate(0, 1.1, 0); l.position.y = 2.3; l.rotation.set(0.7 + r() * 0.5, i / 7 * Math.PI * 2, 0, 'YXZ'); l.castShadow = true; g.add(l); }
  return g;
}
