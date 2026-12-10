// Worlds for "The Rat Tail Bounty" (Hanoi, 1902). Each builder returns { scene, rig, refs, tick(t) }.
import * as THREE from 'three';
import * as T from '../../src/textures.js';
import * as P from '../../src/props.js';
import { makeRig, LIGHTS } from '../../src/envs.js';
import * as X from './tex.js';
import * as R from './props.js';

// light presets for this film (added to the shared table so applyLight finds them)
Object.assign(LIGHTS, {
  hanoi: { sky: '#cfe6ff', ground: '#a07a50', hemi: 1.05, sun: '#ffe9c0', sunI: 2.8, amb: 0.05, fog: '#f2dcb4', fogN: 55, fogF: 420, sunDir: [-0.5, 0.72, 0.45] },
  hanoiDusk: { sky: '#c4b0e0', ground: '#8a6050', hemi: 1.0, sun: '#ff9a5a', sunI: 2.3, amb: 0.07, fog: '#e6a890', fogN: 30, fogF: 260, sunDir: [-0.85, 0.3, -0.2] },
  hanoiNight: { sky: '#4a64b0', ground: '#1e2238', hemi: 0.6, sun: '#9ab8ff', sunI: 0.85, amb: 0.06, fog: '#22305a', fogN: 18, fogF: 160, sunDir: [0.45, 0.75, -0.4] },
  sewer: { sky: '#7a8a76', ground: '#2a2018', hemi: 0.42, sun: '#fff0c0', sunI: 1.4, amb: 0.07, fog: '#1c2420', fogN: 5, fogF: 38, sunDir: [0.08, 1, 0.12] },
  bath: { sky: '#fff4e0', ground: '#8a6a5a', hemi: 1.1, sun: '#fff0d0', sunI: 2.4, amb: 0.22, fog: '#e8dcd0', fogN: 18, fogF: 70, sunDir: [0.35, 0.62, 0.7] },
  office: { sky: '#ffeccc', ground: '#7a5a40', hemi: 1.05, sun: '#ffe2b0', sunI: 2.5, amb: 0.2, fog: '#5a4030', fogN: 22, fogF: 80, sunDir: [-0.7, 0.55, 0.3] },
  farm: { sky: '#d6e8ff', ground: '#8a8a48', hemi: 1.0, sun: '#ffe6b0', sunI: 2.9, amb: 0.05, fog: '#e8e4c4', fogN: 40, fogF: 360, sunDir: [-0.45, 0.7, 0.5] },
});

const tropicalSky = (mode) => mode === 'night' ? { top: '#0c1a46', mid: '#22397a', horizon: '#4a5aa0', stars: 0.9 }
  : mode === 'dusk' ? { top: '#3a3a8a', mid: '#b07ab0', horizon: '#ffb07a' } : { top: '#2a78dc', mid: '#84c6f6', horizon: '#fff0cc' };

function clouds(scene, mode, n = 6, z = -330, y = 70) {
  for (let i = 0; i < n; i++) {
    const c = P.skyCloudCard(70, 700 + i, mode === 'dusk' ? '#ffd0b8' : '#ffffff', mode === 'dusk' ? '#c890b8' : '#cfe0f5');
    c.position.set(-200 + i * 75, y + (i % 3) * 16, z - (i % 2) * 40); scene.add(c);
  }
}
function moon(scene) {
  const m = new THREE.Mesh(new THREE.CircleGeometry(9, 32), new THREE.MeshBasicMaterial({ color: '#f4f0d8', fog: false })); m.position.set(-45, 95, -320); m.userData.noInk = true; scene.add(m);
  const g = P.glowSprite('#9ab0ff', 60, 0.5); g.position.copy(m.position); scene.add(g);
}
// far tree line (painted card) to close gaps between buildings
function treeLineCard(w, h, seed, col = '#4f8040', col2 = '#3c6a34') {
  const c = T.makeCanvas(1024, 256), x = c.getContext('2d'), r = T.rng(seed);
  for (const [cc, off] of [[col2, 0], [col, 18]]) {
    x.fillStyle = cc; x.beginPath(); x.moveTo(0, 256);
    for (let i = 0; i <= 40; i++) { const xx = i * 1024 / 40; x.lineTo(xx, 120 + off - r() * 70 - Math.sin(i * 0.7) * 20); }
    x.lineTo(1024, 256); x.closePath(); x.fill();
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshLambertMaterial({ map: t, transparent: true, alphaTest: 0.3, side: THREE.DoubleSide }));
  m.userData.isCard = true; return m;
}

// ---------------------------------------------------------------------------------------
// BOULEVARD: the new French quarter. Road runs along -z; cathedral closes the view.
export function buildBoulevard({ mode = 'day' } = {}) {
  const night = mode === 'night', dusk = mode === 'dusk';
  const scene = new THREE.Scene();
  const rig = makeRig(scene);
  const refs = {};
  scene.add(P.skyDome(tropicalSky(mode)));
  const road = P.ground(9, 240, X.dirtRoadTex(1, 1, { l: night ? 44 : 66 }), 4); road.position.set(0, 0, -70); scene.add(road);
  const paveT = X.brickPaveTex(1, 1);
  for (const sd of [-1, 1]) {
    const pave = P.texBox(4, 0.18, 240, paveT, 2); pave.position.set(sd * 6.5, 0, -70); scene.add(pave);
    scene.add(P.box(0.22, 0.2, 240, P.lam('#b5ab98'), sd * 4.5, 0, -70));
    // low garden wall with pillars in front of the villas
    const wallMat = P.lam({ map: X.plasterTex(20, 1, [40, 45, 82], 9) });
    for (let i = 0; i < 18; i++) {
      const z = 14 - i * 11;
      const w = P.box(0.35, 1.0, 8.6, wallMat, sd * 8.7, 0.18, z - 1.2); scene.add(w);
      scene.add(P.box(0.5, 0.1, 8.7, P.lam('#b5523a'), sd * 8.7, 1.18, z - 1.2));
      for (const dz of [-5.5, 3.1]) { scene.add(P.box(0.6, 1.7, 0.6, P.lam('#f0e4cc'), sd * 8.7, 0.18, z + dz)); scene.add(P.box(0.7, 0.14, 0.7, P.lam('#b5523a'), sd * 8.7, 1.88, z + dz)); }
    }
    for (let i = 0; i < 18; i++) {
      const seed = 11 + i * 2 + (sd > 0 ? 1 : 0);
      const big = i % 3 === 1;
      const v = R.villa({ w: big ? 10 : 8.4, h: big ? 9.2 : 8, d: 9, seed, night, floors: 2 });
      v.rotation.y = -sd * Math.PI / 2; v.position.set(sd * 14.6, 0, 14 - i * 11); scene.add(v);
      if (i % 2 === 0) { const palm = R.bananaTree(seed); palm.position.set(sd * 10.5, 0, 9 - i * 11); scene.add(palm); }
    }
    const tl = treeLineCard(260, 16, 30 + sd); tl.rotation.y = -sd * Math.PI / 2; tl.position.set(sd * 26, 7, -60); scene.add(tl);
  }
  refs.trees = [];
  for (let i = 0; i < 13; i++) for (const sd of [-1, 1]) {
    const tr = R.flameTree(40 + i * 2 + (sd > 0 ? 1 : 0), night ? 0.5 : 0.75); tr.position.set(sd * 5.7, 0.18, 12 - i * 10 + (sd > 0 ? 4 : 0)); tr.rotation.y = i * 1.3; scene.add(tr); refs.trees.push(tr);
  }
  refs.lamps = [];
  for (let i = 0; i < 9; i++) for (const sd of [-1, 1]) {
    const l = R.streetLamp(night && i < 5); l.position.set(sd * 4.85, 0.18, 7 - i * 14 + (sd > 0 ? 7 : 0)); scene.add(l); refs.lamps.push(l);
  }
  const cat = R.cathedral(); cat.position.set(0, 0, -150); scene.add(cat);
  // square in front of the cathedral
  const sq = P.ground(40, 30, X.brickPaveTex(1, 1), 2); sq.position.set(0, 0.02, -140); scene.add(sq);
  const mh = R.manhole(); mh.group.position.set(1.4, 0.0, -4); scene.add(mh.group); refs.manhole = mh;
  if (!night) clouds(scene, mode); else moon(scene);
  return { scene, rig, refs, tick() { } };
}

// ---------------------------------------------------------------------------------------
// CUTAWAY: the street sliced open. The new sewer runs left-right under the villas.
function soilCanvas(seed = 81) {
  const c = T.makeCanvas(1024, 512), sx = c.getContext('2d'), r = T.rng(seed);
  const bands = ['#7a5638', '#8c6a46', '#6e5034', '#9a7a54', '#64482f', '#7a5a3c', '#4e3626', '#5c3f2a', '#6a4a30'];
  for (let i = 0; i < bands.length; i++) {
    const y0 = i * 58 - 6; sx.fillStyle = bands[i]; sx.beginPath(); sx.moveTo(0, 512);
    for (let x = 0; x <= 1024; x += 16) sx.lineTo(x, y0 + Math.sin(x * 0.012 + i * 1.7) * 7 + Math.sin(x * 0.031 + i) * 3);
    sx.lineTo(1024, 512); sx.closePath(); sx.fill();
  }
  for (let i = 0; i < 200; i++) {
    const x = r() * 1024, y = 30 + r() * 480, rw = 4 + r() * 12, rh = 3 + r() * 8, g = 120 + r() * 70;
    sx.fillStyle = `rgb(${g},${g - 10},${g - 25})`; sx.strokeStyle = 'rgba(45,30,40,0.8)'; sx.lineWidth = 2;
    sx.beginPath(); sx.ellipse(x, y, rw, rh, r() * 3, 0, 7); sx.fill(); sx.stroke();
  }
  sx.strokeStyle = 'rgba(60,40,28,0.9)'; sx.lineCap = 'round';
  for (let i = 0; i < 40; i++) { let x = r() * 1024, y = 0; sx.lineWidth = 2 + r() * 2; sx.beginPath(); sx.moveTo(x, y); for (let k = 0; k < 5; k++) { x += (r() - 0.5) * 24; y += 6 + r() * 10; sx.lineTo(x, y); } sx.stroke(); }
  return c;
}
export function buildCutaway() {
  const scene = new THREE.Scene();
  const rig = makeRig(scene);
  const refs = {};
  scene.add(P.skyDome(tropicalSky('day')));
  const L = 120, Rr = 1.25, cy = -2.6;
  const soilT = T.toTex(soilCanvas(), L / 24, 1); const soil = P.lam({ map: soilT });
  const top = cy + Rr, bot = cy - Rr;
  // soil above and below the slot; front face at z = 0
  const above = new THREE.Mesh(new THREE.BoxGeometry(L, -top, 16), [soil, soil, P.lam('#6a5a4a'), soil, soil, soil]); above.position.set(0, top / 2, -8); above.receiveShadow = true; scene.add(above);
  const below = new THREE.Mesh(new THREE.BoxGeometry(L, 8, 16), soil); below.position.set(0, bot - 4, -8); below.receiveShadow = true; scene.add(below);
  // half pipe (back half) seen through the slot
  const brick = T.brickTex({ seed: 83, h: 18, s: 45, l: 50, rows: 10, cols: 8 }, 3, L / 3);
  const pg = new THREE.CylinderGeometry(Rr, Rr, L, 28, 1, true, Math.PI / 2, Math.PI); pg.rotateZ(Math.PI / 2);
  const pipe = new THREE.Mesh(pg, P.lam({ map: brick, side: THREE.BackSide })); pipe.position.set(0, cy, 0); pipe.receiveShadow = true; scene.add(pipe);
  const backWall = P.box(L, 2 * Rr, 0.2, P.lam('#2a1e1a'), 0, bot, -Rr - 0.3); scene.add(backWall);
  for (let x = -24; x <= 24; x += 8) { const pl = new THREE.PointLight('#ffd9a0', 4, 7, 1.5); pl.position.set(x, cy + 0.4, 0.6); scene.add(pl); }
  const wm = P.waterMaterial({ deep: '#3a3a20', shallow: '#5a5a2a', glint: '#c8c080', sky: '#8a8a5a', scale: 0.9, refl: 0.3 });
  const water = new THREE.Mesh(new THREE.PlaneGeometry(L, Rr * 0.8, 60, 4), wm); water.rotation.x = -Math.PI / 2; water.position.set(0, cy - Rr * 0.6, -Rr * 0.4); scene.add(water); refs.water = wm;
  // brick rim around the cut so the pipe reads as a pipe
  const rimMat = P.lam('#a0503a');
  scene.add(P.box(L, 0.25, 0.3, rimMat, 0, top - 0.02, 0.05)); scene.add(P.box(L, 0.25, 0.3, rimMat, 0, bot - 0.23, 0.05));
  // street on top: road, pavement, villas, trees
  const road = P.ground(L, 7, X.dirtRoadTex(1, 1, { l: 66 }), 4); road.position.set(0, 0.01, -3.5); scene.add(road);
  const pave = P.texBox(L, 0.18, 3.5, X.brickPaveTex(1, 1), 2); pave.position.set(0, 0, -8.7); scene.add(pave);
  for (let i = 0; i < 9; i++) {
    const v = R.villa({ w: 8.4, h: 8, d: 7, seed: 60 + i, floors: 2 }); v.position.set(-40 + i * 10, 0, -14.5); scene.add(v);
    const tr = R.flameTree(80 + i, 0.75); tr.position.set(-35 + i * 10, 0.18, -8.6); scene.add(tr);
    // drain pipe from each house down to the sewer, painted on the cut face
    const dp = P.mesh(new THREE.CylinderGeometry(0.1, 0.1, -top - 0.1, 8), P.lam('#b5704a'), -40 + i * 10 + 2.5, top / 2 - 0.05, 0.12); scene.add(dp);
  }
  const mh = R.manhole(); mh.group.position.set(0, 0, -2); scene.add(mh.group); refs.manhole = mh;
  clouds(scene, 'day', 5, -250, 55);
  return { scene, rig, refs, tick(t) { wm.uniforms.time.value = t; } };
}

// ---------------------------------------------------------------------------------------
// SEWER: brick tube along -z, a manhole shaft of daylight, side inlets, scraps of food.
export function baguette() {
  const g = new THREE.Group();
  const b = P.mesh(new THREE.CapsuleGeometry(0.09, 0.7, 4, 10), P.lam('#d99a4a'), 0, 0.09, 0); b.rotation.z = Math.PI / 2; g.add(b);
  for (let k = -2; k <= 2; k++) { const s = P.box(0.03, 0.02, 0.12, P.lam('#f2d9a0'), k * 0.14, 0.17, 0); s.rotation.y = 0.5; g.add(s); }
  return g;
}
export function buildSewer() {
  const scene = new THREE.Scene();
  const rig = makeRig(scene);
  const refs = {};
  const Rr = 2.1, L = 70, z0 = 8;
  const brick = T.brickTex({ seed: 91, h: 22, s: 40, l: 38, rows: 16, cols: 6, soot: 1 });
  const tg = new THREE.CylinderGeometry(Rr, Rr, L, 36, 1, true);
  const uv = tg.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 6, uv.getY(i) * L / 2);
  const tube = new THREE.Mesh(tg, P.lam({ map: brick, side: THREE.BackSide })); tube.rotation.x = Math.PI / 2; tube.position.set(0, Rr - 0.4, z0 - L / 2); tube.receiveShadow = true; scene.add(tube);
  // slime band along the waterline
  const slimeC = T.makeCanvas(256, 64), sx = slimeC.getContext('2d'); const gr = sx.createLinearGradient(0, 0, 0, 64); gr.addColorStop(0, 'rgba(90,120,50,0)'); gr.addColorStop(1, 'rgba(90,120,50,0.85)'); sx.fillStyle = gr; sx.fillRect(0, 0, 256, 64);
  for (let i = 0; i < 40; i++) { sx.fillStyle = 'rgba(110,150,60,0.8)'; sx.fillRect((i * 37) % 256, 30 + (i % 5) * 4, 4, 34); }
  const slT = new THREE.CanvasTexture(slimeC); slT.wrapS = THREE.RepeatWrapping; slT.repeat.set(L / 3, 1);
  for (const sd of [-1, 1]) { const s = new THREE.Mesh(new THREE.PlaneGeometry(L, 0.6), new THREE.MeshLambertMaterial({ map: slT, transparent: true, depthWrite: false })); s.rotation.y = sd * -Math.PI / 2; s.position.set(sd * 1.62, 0.05, z0 - L / 2); s.userData.noInk = true; scene.add(s); }
  // ledges and the water channel
  for (const sd of [-1, 1]) { const ledge = P.texBox(0.85, 0.42, L, T.stoneTex({ seed: 92, l: 44, s: 15 }), 2); ledge.position.set(sd * 1.35, -0.4, z0 - L / 2); scene.add(ledge); }
  const wm = P.waterMaterial({ deep: '#2e3a22', shallow: '#4e5a2e', glint: '#d8d090', sky: '#7a8a5a', scale: 0.8, refl: 0.35 }); wm.uniforms.flow.value.set(0, 1.2);
  const water = new THREE.Mesh(new THREE.PlaneGeometry(1.9, L, 4, 60), wm); water.rotation.x = -Math.PI / 2; water.position.set(0, -0.15, z0 - L / 2); scene.add(water); refs.water = wm;
  // manhole shaft: ladder up the wall and a daylight beam
  const mz = -6;
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.45, 2.5, 16, 1, true), P.lam({ map: brick, side: THREE.BackSide })); shaft.position.set(0, 2 * Rr - 0.4 + 1.1, mz); scene.add(shaft);
  const sky = new THREE.Mesh(new THREE.CircleGeometry(0.45, 16), new THREE.MeshBasicMaterial({ color: '#fff8e0', fog: false })); sky.rotation.x = Math.PI / 2; sky.position.set(0, 2 * Rr - 0.4 + 2.3, mz); sky.userData.noInk = true; scene.add(sky);
  const beam = R.lightShaft(0.9, 4.6, '#fff2c8', 0.28); beam.position.set(0, 2 * Rr + 1.4, mz); scene.add(beam); refs.beam = beam;
  const beam2 = R.lightShaft(0.9, 4.6, '#fff2c8', 0.2); beam2.position.copy(beam.position); beam2.rotation.y = Math.PI / 2; scene.add(beam2); refs.beam2 = beam2;
  const pool = P.glowSprite('#fff0c0', 2.2, 0.35); pool.position.set(0, -0.05, mz); scene.add(pool);
  // rope ladder hanging out of the shaft
  const rope = P.lam('#8a6a40'), rung = P.lam('#6a4a2a');
  refs.ladder = new THREE.Group(); scene.add(refs.ladder);
  for (const sd of [-1, 1]) refs.ladder.add(P.mesh(new THREE.CylinderGeometry(0.018, 0.018, 4.6, 5), rope, sd * 0.2, 2.1, 0));
  for (let k = 0; k < 11; k++) { const r = P.box(0.46, 0.035, 0.06, rung, 0, -0.05 + k * 0.4, 0); r.rotation.z = (k % 2 ? 1 : -1) * 0.03; refs.ladder.add(r); }
  refs.ladder.position.set(0, 0, mz - 0.25); refs.ladder.rotation.y = 0.25;
  // side inlet pipes with dribbles
  refs.inlets = [];
  for (const [sd, z, y] of [[-1, 2, 1.6], [1, -12, 1.5], [-1, -20, 1.7], [1, -28, 1.4]]) {
    const ip = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 0.8, 16, 1, true), P.lam({ map: T.brickTex({ seed: 93, h: 20, s: 40, l: 30 }), side: THREE.DoubleSide }));
    ip.rotation.z = Math.PI / 2; ip.position.set(sd * 1.95, y, z); scene.add(ip);
    const dark = new THREE.Mesh(new THREE.CircleGeometry(0.3, 16), new THREE.MeshBasicMaterial({ color: '#100c0c' })); dark.rotation.y = sd * -Math.PI / 2; dark.position.set(sd * 2.0, y, z); scene.add(dark);
    refs.inlets.push(new THREE.Vector3(sd * 1.6, y - 0.3, z));
  }
  // warm lanterns far down the tunnel (very faint, mainly for depth)
  for (const z of [-16, -30]) { const g = P.glowSprite('#ffb45a', 1.6, 0.4); g.position.set(-1.6, 2.2, z); scene.add(g); const pl = new THREE.PointLight('#ffae55', 3, 8, 1.6); pl.position.set(-1.2, 2.2, z); scene.add(pl); }
  // food scraps on the ledge (the rats' buffet)
  refs.food = [];
  const bg = baguette(); bg.position.set(1.25, 0.02, -3.2); bg.rotation.y = 0.4; scene.add(bg); refs.food.push(bg);
  const peel = P.mesh(new THREE.SphereGeometry(0.12, 8, 6, 0, Math.PI * 2, 0, Math.PI / 2), P.lam('#f2cf3a'), -1.3, 0.02, -1.5); peel.scale.set(1.4, 0.4, 0.8); scene.add(peel);
  for (let k = 0; k < 5; k++) { const sc = P.mesh(new THREE.IcosahedronGeometry(0.08, 0), P.lam(['#c98a4a', '#e0c070', '#8aa04a'][k % 3]), (k % 2 ? 1 : -1) * (1.1 + (k % 3) * 0.12), 0.06, -8 - k * 1.7); scene.add(sc); }
  // warm point light at the shaft so faces read
  const sp = new THREE.PointLight('#fff0c8', 6, 9, 1.5); sp.position.set(0, 2.6, mz); scene.add(sp); refs.shaftLight = sp;
  return { scene, rig, refs, tick(t) { wm.uniforms.time.value = t; } };
}

// ---------------------------------------------------------------------------------------
// BATHROOM in a villa: encaustic tiles, a high-tank toilet, clawfoot tub, tall shuttered window.
export function buildBathroom() {
  const scene = new THREE.Scene();
  const rig = makeRig(scene);
  const refs = {};
  const W = 6, D = 6, H = 3.8;
  const floor = P.ground(W, D, X.cementTileTex(1, 1), 1.2); scene.add(floor);
  const plaster = P.lam({ map: X.plasterTex(3, 2, [150, 30, 82], 4) });
  const tile = P.lam({ map: X.subwayTileTex(3, 1) });
  const wall = (w, x, z, ry) => {
    const g = new THREE.Group();
    const up = P.mesh(new THREE.PlaneGeometry(w, H - 1.3), plaster, 0, 1.3 + (H - 1.3) / 2, 0); up.castShadow = false; g.add(up);
    const lo = P.mesh(new THREE.PlaneGeometry(w, 1.3), tile, 0, 0.65, 0.001); lo.castShadow = false; g.add(lo);
    const cap = P.box(w, 0.08, 0.06, P.lam('#2f5f7a'), 0, 1.28, 0.03); cap.castShadow = false; g.add(cap);
    g.position.set(x, 0, z); g.rotation.y = ry; scene.add(g); return g;
  };
  wall(W, 0, -D / 2, 0); wall(D, -W / 2, 0, Math.PI / 2); wall(D, W / 2, 0, -Math.PI / 2);
  const ceil = P.mesh(new THREE.PlaneGeometry(W, D), P.lam('#f2efe6'), 0, H, 0); ceil.rotation.x = Math.PI / 2; ceil.castShadow = false; scene.add(ceil);
  scene.add(P.box(W, 0.12, 0.12, P.lam('#2f5f7a'), 0, H - 0.06, -D / 2 + 0.06));
  // front wall with a door, so reverse angles never look into the void
  const fw = wall(W, 0, D / 2, Math.PI);
  const door = P.box(1.0, 2.2, 0.06, P.lam('#5a7a6a'), -1.4, 0, D / 2 - 0.04); scene.add(door);
  scene.add(P.box(1.16, 0.08, 0.08, P.lam('#2f5f7a'), -1.4, 2.2, D / 2 - 0.05));
  // tall window on the back wall (left) with a sunbeam
  const win = R.brightWindow(1.1, 2.2, '#3f7a5a'); win.position.set(-1.75, 1.05, -D / 2 + 0.06); scene.add(win);
  const beam = R.lightShaft(1.1, 5.5, '#fff2c8', 0.16); beam.position.set(-1.75, 3.3, -D / 2 + 0.4); beam.rotation.x = -0.75; scene.add(beam);
  const t = R.toilet(); t.group.position.set(1.4, 0, -D / 2 + 0.45); scene.add(t.group); refs.toilet = t;
  const tub = R.bathtub(); tub.position.set(-1.3, 0, 0.4); tub.rotation.y = Math.PI / 2; tub.position.x = -W / 2 + 0.55; scene.add(tub);
  const palm = R.pottedPalm(3); palm.position.set(W / 2 - 0.5, 0, 0.6); scene.add(palm);
  const ch = R.chair('#e8e0d0'); ch.position.set(0.0, 0, -0.4); ch.rotation.y = 0.3; scene.add(ch); refs.chair = ch;
  // oval mirror + sink on the back wall, between the window and the toilet
  const MX = 0.15, MZ = -D / 2 + 0.02;
  const mirror = P.mesh(new THREE.CircleGeometry(0.4, 24), new THREE.MeshLambertMaterial({ color: '#cfe3ea', emissive: '#4a6a7a', emissiveIntensity: 0.25 }), 0, 0, 0); mirror.scale.set(0.8, 1.1, 1); mirror.position.set(MX, 1.9, MZ); scene.add(mirror);
  const frame = P.mesh(new THREE.TorusGeometry(0.4, 0.04, 6, 24), P.lam('#c9a24a'), 0, 0, 0); frame.scale.set(0.8, 1.1, 1); frame.position.set(MX, 1.9, MZ + 0.01); scene.add(frame);
  const sink = P.mesh(new THREE.CylinderGeometry(0.3, 0.12, 0.25, 16), P.lam('#f4f2ec'), MX, 0.95, -D / 2 + 0.35); scene.add(sink); scene.add(P.box(0.1, 0.85, 0.1, P.lam('#f4f2ec'), MX, 0, -D / 2 + 0.35));
  const towel = P.box(0.04, 0.7, 0.5, P.lam('#e8a0a0'), W / 2 - 0.05, 1.0, -0.9); scene.add(towel);
  return { scene, rig, refs, tick() { } };
}

// ---------------------------------------------------------------------------------------
// OFFICE of the municipal health service: a counter with a grille, the boss's desk,
// shuttered windows with sunbeams, a ceiling fan, a chalkboard and a door to the street.
export function buildOffice() {
  const scene = new THREE.Scene();
  const rig = makeRig(scene);
  const refs = {};
  const W = 12, D = 12, H = 4.6;
  const floor = P.ground(W, D, X.cementTileTex(1, 1, { a: '#7a3a2a', b: '#c9a04a', bg: '#efe0c4', d: '#3a5a4a' }), 1.4); floor.position.set(0, 0, -1); scene.add(floor);
  const plaster = P.lam({ map: X.plasterTex(4, 2, [42, 55, 76], 7) });
  const wain = P.lam({ map: T.panelTex(3, 1, { h: 24, s: 45, l: 30 }) });
  const wall = (w, x, z, ry, windows = []) => {
    const g = new THREE.Group();
    const up = P.mesh(new THREE.PlaneGeometry(w, H - 1.2), plaster, 0, 1.2 + (H - 1.2) / 2, 0); up.castShadow = false; g.add(up);
    const lo = P.mesh(new THREE.PlaneGeometry(w, 1.2), wain, 0, 0.6, 0.002); lo.castShadow = false; g.add(lo);
    const rail = P.box(w, 0.07, 0.06, P.lam('#4a2a18'), 0, 1.18, 0.03); rail.castShadow = false; g.add(rail);
    for (const wx of windows) { const wi = R.brightWindow(1.3, 2.5); wi.position.set(wx, 0.9, 0.06); g.add(wi); }
    g.position.set(x, 0, z); g.rotation.y = ry; scene.add(g); return g;
  };
  wall(W, 0, -7, 0, [-3.6, 3.8]); wall(D, -W / 2, -1, Math.PI / 2, [-2]); wall(D, W / 2, -1, -Math.PI / 2, []); wall(W, 0, 5, Math.PI, [2.6]);
  refs.beams = [];
  for (const wx of [-3.6, 3.8]) { const b = R.lightShaft(1.4, 7, '#fff0c0', 0.13); b.position.set(wx + 0.8, 3.4, -6.4); b.rotation.x = -0.9; b.rotation.z = 0.25; scene.add(b); refs.beams.push(b); }
  // counter across the room (customers stand at z > 0.5, clerks behind at z < -0.5)
  const ctr = R.counter(7); ctr.position.set(-1.2, 0, 0); scene.add(ctr); refs.counter = ctr;
  const jar = R.jar(); jar.group.position.set(-1.05, 1.09, -0.1); scene.add(jar.group); refs.jar = jar;
  const cs = R.coinStack(7); cs.position.set(-1.6, 1.09, -0.15); scene.add(cs);
  const cs2 = R.coinStack(4); cs2.position.set(-1.45, 1.09, -0.22); scene.add(cs2);
  const ledger = P.box(0.55, 0.06, 0.4, P.lam('#7a2a2a'), -2.4, 1.09, -0.1); ledger.rotation.y = 0.15; scene.add(ledger);
  const page = P.box(0.5, 0.01, 0.36, P.lam('#f2ead8'), -2.4, 1.155, -0.1); page.rotation.y = 0.15; scene.add(page);
  refs.counterTop = new THREE.Vector3(0, 1.09, 0);
  // the boss's desk in the back
  const dk = R.desk(); dk.position.set(2.8, 0, -4.4); dk.rotation.y = -0.15; scene.add(dk); refs.desk = dk;
  const ch = R.chair(); ch.position.set(2.9, 0, -5.3); scene.add(ch);
  const lamp = new THREE.Group(); lamp.add(P.mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.4, 6), P.lam('#c9a24a'), 0, 0.2, 0)); lamp.add(P.mesh(new THREE.ConeGeometry(0.16, 0.14, 12, 1, true), new THREE.MeshLambertMaterial({ color: '#3f7a5a', side: THREE.DoubleSide }), 0, 0.42, 0)); lamp.position.set(2.2, 1.0, -4.5); scene.add(lamp);
  // tricolour flag on a pole
  const flagC = T.makeCanvas(96, 64), fx = flagC.getContext('2d'); fx.fillStyle = '#2a4aa0'; fx.fillRect(0, 0, 32, 64); fx.fillStyle = '#f4f0e8'; fx.fillRect(32, 0, 32, 64); fx.fillStyle = '#d0303a'; fx.fillRect(64, 0, 32, 64);
  const flagT = new THREE.CanvasTexture(flagC); flagT.colorSpace = THREE.SRGBColorSpace;
  const fg = new THREE.PlaneGeometry(1.2, 0.8, 12, 4); const fp = fg.attributes.position; for (let i = 0; i < fp.count; i++) { const u = (fp.getX(i) + 0.6) / 1.2; fp.setZ(i, Math.sin(u * 5) * 0.08 * u); fp.setY(i, fp.getY(i) - u * u * 0.25); } fg.computeVertexNormals();
  const flag = new THREE.Mesh(fg, new THREE.MeshLambertMaterial({ map: flagT, side: THREE.DoubleSide })); flag.position.set(5.0, 2.7, -6.2); scene.add(flag);
  scene.add(P.mesh(new THREE.CylinderGeometry(0.025, 0.025, 3.3, 6), P.lam('#c9a24a'), 4.38, 1.65, -6.2));
  // chalkboard spot on the back wall (shots attach their own drawn card here)
  const board = P.box(2.6, 1.7, 0.08, P.lam('#5a3a22'), -0.6, 1.5, -6.95); board.castShadow = false; scene.add(board);
  refs.boardPos = new THREE.Vector3(-0.6, 2.35, -6.88);
  // filing cabinets, potted palm, wall clock, hat stand
  for (let k = 0; k < 3; k++) scene.add(P.box(0.7, 1.6, 0.6, P.lam('#6a4028'), -5.4, 0, -5.8 + k * 0.75));
  const palm = R.pottedPalm(7); palm.position.set(5.2, 0, -2.2); scene.add(palm);
  const clock = P.mesh(new THREE.CylinderGeometry(0.3, 0.3, 0.06, 24), P.lam('#f4ecd8'), 2.6, 3.4, -6.95); clock.rotation.x = Math.PI / 2; scene.add(clock);
  const rimC = P.mesh(new THREE.TorusGeometry(0.3, 0.04, 6, 24), P.lam('#6a4028'), 2.6, 3.4, -6.92); scene.add(rimC);
  const fan = R.ceilingFan(); fan.group.position.set(0, H, -2); scene.add(fan.group); refs.fan = fan;
  const ceil = new THREE.Mesh(new THREE.PlaneGeometry(W, D + 2), P.lam({ map: X.plasterTex(3, 3, [40, 35, 86], 8) })); ceil.rotation.x = Math.PI / 2; ceil.position.set(0, H, 0); ceil.receiveShadow = true; scene.add(ceil);
  for (const [w, x, z, ry] of [[W, 0, -6.95, 0], [D + 2, -W / 2 + 0.05, 0, Math.PI / 2], [D + 2, W / 2 - 0.05, 0, -Math.PI / 2]]) { const cm = P.box(w, 0.18, 0.12, P.lam('#f0e4cc'), 0, H - 0.18, 0); cm.castShadow = false; const g = new THREE.Group(); g.add(cm); g.position.set(x, 0, z); g.rotation.y = ry; scene.add(g); }
  // door to the street (front, behind the queue) with bright daylight
  const door = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 2.6), new THREE.MeshBasicMaterial({ color: '#fff3d6' })); door.position.set(-3.0, 1.3, 4.97); door.rotation.y = Math.PI; door.userData.noInk = true; scene.add(door);
  const dframe = lamFrame => { const g = new THREE.Group(); const m = P.lam('#4a2a18'); g.add(P.box(1.85, 0.14, 0.12, m, 0, 2.6, 0), P.box(0.14, 2.7, 0.12, m, -0.86, 0, 0), P.box(0.14, 2.7, 0.12, m, 0.86, 0, 0)); return g; };
  const df = dframe(); df.position.set(-3.0, 0, 4.94); scene.add(df);
  const db = R.lightShaft(1.6, 6, '#fff0c0', 0.12); db.position.set(-3.0, 2.6, 4.6); db.rotation.x = 1.05; scene.add(db);
  return { scene, rig, refs, tick(t) { fan.blades.rotation.y = t * 2.6; } };
}

// ---------------------------------------------------------------------------------------
// FARM outside the city: rice paddies, a thatched hut, racks of rat cages, bamboo and hills.
export function buildFarm() {
  const scene = new THREE.Scene();
  const rig = makeRig(scene);
  const refs = {};
  scene.add(P.skyDome({ top: '#2a78dc', mid: '#8acaf6', horizon: '#fff2d0' }));
  const yard = P.ground(30, 24, X.dirtRoadTex(1, 1, { l: 60 }), 4); yard.position.set(0, 0, -4); scene.add(yard);
  // paddies beyond the yard: water with rows of seedlings, dikes between
  const pad = P.ground(400, 300, X.paddyTex(1, 1), 6); pad.position.set(0, -0.12, -170); scene.add(pad);
  const dikeMat = P.lam({ map: T.grassTex(40, 1) });
  for (let k = 0; k < 8; k++) scene.add(P.box(400, 0.25, 0.8, dikeMat, 0, -0.12, -18 - k * 18));
  for (let k = 0; k < 10; k++) scene.add(P.box(0.8, 0.25, 160, dikeMat, -180 + k * 40, -0.12, -90));
  // hut with a lean-to over the cage racks
  const h = R.hut(); h.position.set(-6.5, 0, -9); h.rotation.y = 0.25; scene.add(h);
  const roofMat = P.lam({ map: X.thatchTex(2, 1) });
  const lean = P.box(7, 0.18, 3.6, roofMat, 1.8, 2.5, -6.2); lean.rotation.x = 0.18; scene.add(lean);
  for (const [x, z] of [[-1.5, -4.6], [5.1, -4.6], [-1.5, -7.8], [5.1, -7.8]]) scene.add(P.box(0.14, 2.6, 0.14, P.lam('#6a4a2a'), x, 0, z));
  refs.racks = [];
  for (const [x, z, ry] of [[0.2, -6.6, 0], [3.6, -6.6, 0]]) { const rk = R.cageRack(4, 3); rk.position.set(x, 0, z); rk.rotation.y = ry; scene.add(rk); refs.racks.push(rk); }
  refs.cageOrigin = new THREE.Vector3(0.2, 0, -6.6);
  for (let i = 0; i < 6; i++) { const b = R.bambooClump(120 + i); b.position.set(-14 + i * 5.5 + (i % 2) * 1.3, 0, -16 - (i % 3) * 2); scene.add(b); }
  for (let i = 0; i < 5; i++) { const b = R.bananaTree(140 + i); b.position.set(-11 + i * 6, 0, -12.5 + (i % 2) * 1.2); scene.add(b); }
  // limestone karst hills on the horizon (painted cards)
  for (let i = 0; i < 5; i++) {
    const c = T.makeCanvas(512, 512), x = c.getContext('2d'), r = T.rng(150 + i);
    x.fillStyle = i % 2 ? '#6f9a9c' : '#82aaa6'; x.beginPath(); x.moveTo(0, 512);
    x.bezierCurveTo(60, 200 + r() * 80, 120, 60 + r() * 40, 250, 50 + r() * 30); x.bezierCurveTo(380, 40 + r() * 60, 430, 250, 512, 512); x.closePath(); x.fill();
    x.fillStyle = 'rgba(255,255,255,0.18)'; x.beginPath(); x.ellipse(200, 140, 70, 40, -0.5, 0, 7); x.fill();
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(90, 90), new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, fog: false }));
    m.position.set(-220 + i * 110, 30, -330 - (i % 2) * 40); m.userData.noInk = true; scene.add(m);
  }
  // a water buffalo shape far away? keep it simple: a few conical-hat farmers via shots
  clouds(scene, 'day', 6, -320, 75);
  return { scene, rig, refs, tick() { } };
}
