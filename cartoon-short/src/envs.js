// Environments. Each builder returns { scene, refs, tick(t) } with its own lights.
import * as THREE from 'three';
import * as T from './textures.js';
import * as P from './props.js';

// ---------------------------------------------------------------------------------------
// Lighting rigs
export function makeRig(scene) {
  const hemi = new THREE.HemisphereLight('#bcd8ff', '#8a6a4a', 1.0);
  const sun = new THREE.DirectionalLight('#fff0d0', 2.6);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03;
  sun.shadow.radius = 3;
  scene.add(hemi, sun, sun.target);
  const amb = new THREE.AmbientLight('#ffffff', 0.0); scene.add(amb);
  return { hemi, sun, amb };
}

export const LIGHTS = {
  day: { sky: '#cfe6ff', ground: '#9a7650', hemi: 1.05, sun: '#ffedc8', sunI: 2.7, amb: 0.05, fog: '#e8dcc0', fogN: 40, fogF: 420, sunDir: [-0.55, 0.62, 0.55] },
  hot: { sky: '#d6e8ff', ground: '#a07a48', hemi: 1.0, sun: '#ffe2a8', sunI: 3.0, amb: 0.05, fog: '#efd9a8', fogN: 30, fogF: 360, sunDir: [-0.5, 0.7, 0.5] },
  stink: { sky: '#d9e6c2', ground: '#8a7a40', hemi: 0.95, sun: '#f6e8a6', sunI: 2.6, amb: 0.05, fog: '#d8d89a', fogN: 20, fogF: 300, sunDir: [-0.5, 0.65, 0.55] },
  interior: { sky: '#ffeccc', ground: '#7a5a40', hemi: 1.05, sun: '#ffe2b0', sunI: 2.6, amb: 0.22, fog: '#4a3628', fogN: 25, fogF: 90, sunDir: [0.7, 0.55, 0.25] },
  dusk: { sky: '#9a8ad0', ground: '#6a4a5a', hemi: 0.75, sun: '#ff9a5a', sunI: 2.2, amb: 0.06, fog: '#b49ab8', fogN: 18, fogF: 160, sunDir: [-0.8, 0.25, -0.3] },
  tunnel: { sky: '#6a5a6a', ground: '#3a2a20', hemi: 0.35, sun: '#ffcf8a', sunI: 0.5, amb: 0.08, fog: '#2c2028', fogN: 8, fogF: 60, sunDir: [0.2, 0.9, 0.3] },
  night: { sky: '#3a5aa8', ground: '#1e2238', hemi: 0.55, sun: '#9ab8ff', sunI: 0.9, amb: 0.05, fog: '#24305a', fogN: 15, fogF: 140, sunDir: [0.5, 0.75, -0.4] },
  bright: { sky: '#d6ecff', ground: '#9a8a5a', hemi: 1.1, sun: '#fff4d8', sunI: 2.8, amb: 0.06, fog: '#e6eef2', fogN: 40, fogF: 300, sunDir: [-0.45, 0.75, 0.5] },
};

export function applyLight(env, name, focus = new THREE.Vector3(), shadowSize = 25) {
  const L = LIGHTS[name], { hemi, sun, amb } = env.rig;
  hemi.color.set(L.sky); hemi.groundColor.set(L.ground); hemi.intensity = L.hemi;
  sun.color.set(L.sun); sun.intensity = L.sunI; amb.intensity = L.amb;
  const d = new THREE.Vector3(...L.sunDir).normalize();
  sun.position.copy(focus).addScaledVector(d, 120); sun.target.position.copy(focus);
  const c = sun.shadow.camera; c.left = -shadowSize; c.right = shadowSize; c.top = shadowSize; c.bottom = -shadowSize; c.near = 1; c.far = 300; c.updateProjectionMatrix();
  env.scene.fog = new THREE.Fog(L.fog, L.fogN, L.fogF);
}

// ---------------------------------------------------------------------------------------
// RIVER: the Thames, muddy foreshore, a wharf to stand on, Parliament across the water.
export function buildRiver({ night = false } = {}) {
  const scene = new THREE.Scene();
  const rig = makeRig(scene);
  const refs = {};
  scene.add(P.skyDome(night ? { top: '#0d1a44', mid: '#22397a', horizon: '#4a5aa0', stars: 0.9 } : { top: '#2a74dc', mid: '#7cc0f6', horizon: '#ffe6bd' }));
  // water
  const wm = P.waterMaterial(night ? { deep: '#18223a', shallow: '#2c3a58', glint: '#c9d8ff', sky: '#4a62b0', refl: 0.6 } : { deep: '#4a4520', shallow: '#6e6630', glint: '#fff0b0', sky: '#9fc4ea', refl: 0.7 });
  const water = new THREE.Mesh(new THREE.PlaneGeometry(600, 120, 120, 30), wm); water.rotation.x = -Math.PI / 2; water.position.set(0, -2.4, -40); scene.add(water);
  refs.water = wm;
  // near foreshore (mud sloping into the water)
  const mudG = new THREE.PlaneGeometry(600, 14, 60, 8); const mp = mudG.attributes.position;
  for (let i = 0; i < mp.count; i++) { const y = mp.getY(i); mp.setZ(i, -(y / 7) * 0.8 - 0.5 + Math.sin(mp.getX(i) * 0.3) * 0.12); }
  mudG.computeVertexNormals();
  const mud = new THREE.Mesh(mudG, P.lam({ map: T.mudTex(40, 2) })); mud.rotation.x = -Math.PI / 2; mud.position.set(0, -2.6, -7); mud.receiveShadow = true; scene.add(mud);
  // river wall (brick) and timber wharf on top
  const wallTex = T.brickTex({ seed: 21, h: 18, s: 35, l: 36, soot: 1 });
  const wall = P.texBox(600, 3.2, 1.2, wallTex, 3); wall.position.set(0, -1.6, -0.6); scene.add(wall);
  const deck = P.texBox(600, 0.3, 14, T.plankTex({ seed: 22, h: 28, s: 40, l: 44 }), 3); deck.position.set(0, 0.0 - 0.15, 7); scene.add(deck);
  // railing posts along the wharf edge
  const postGeo = new THREE.CylinderGeometry(0.08, 0.1, 1.1, 6); postGeo.translate(0, 0.55, 0);
  const posts = new THREE.InstancedMesh(postGeo, P.lam('#3a3030'), 120); const m4 = new THREE.Matrix4();
  for (let i = 0; i < 120; i++) { m4.makeTranslation(-120 + i * 2, 0, 0.3); posts.setMatrixAt(i, m4); }
  posts.castShadow = true; scene.add(posts);
  const rail = P.box(240, 0.08, 0.1, P.lam('#3a3030'), 0, 1.0, 0.3); scene.add(rail);
  // sewer outflow pipe in the wall
  const pipe = new THREE.Group();
  const ring = P.mesh(new THREE.TorusGeometry(0.75, 0.22, 10, 24), P.lam({ map: T.brickTex({ seed: 23, h: 20, s: 30, l: 40 }, 0.6, 0.3) }), 0, 0, 0); pipe.add(ring);
  const hole = P.mesh(new THREE.CircleGeometry(0.75, 24), new THREE.MeshBasicMaterial({ color: '#1c140f' }), 0, 0, -0.05); pipe.add(hole);
  pipe.position.set(14, -0.95, -1.25); pipe.rotation.y = Math.PI; scene.add(pipe); refs.pipe = pipe;
  // sewage stream (animated texture cylinder arc)
  const streamC = T.makeCanvas(128, 512), sx = streamC.getContext('2d');
  sx.fillStyle = '#8f7c34'; sx.fillRect(0, 0, 128, 512);
  const sr = T.rng(77);
  for (let i = 0; i < 110; i++) { // long vertical streaks = flowing liquid
    const c = [[205, 184, 92], [110, 90, 36], [150, 160, 64], [232, 220, 150]][i % 4];
    sx.fillStyle = `rgba(${c[0]},${c[1]},${c[2]},${0.4 + sr() * 0.45})`; sx.fillRect(14 + sr() * 100, sr() * 512, 2 + sr() * 7, 40 + sr() * 140);
  }
  for (let i = 0; i < 24; i++) { sx.fillStyle = 'rgba(245,238,200,0.75)'; sx.beginPath(); sx.ellipse(16 + sr() * 96, sr() * 512, 3 + sr() * 4, 8 + sr() * 10, 0, 0, 7); sx.fill(); }
  sx.fillStyle = '#3a2342'; sx.fillRect(0, 0, 9, 512); sx.fillRect(119, 0, 9, 512);
  const streamT = new THREE.CanvasTexture(streamC); streamT.wrapS = streamT.wrapT = THREE.RepeatWrapping; streamT.colorSpace = THREE.SRGBColorSpace;
  const edgeC = T.makeCanvas(64, 4), ex = edgeC.getContext('2d'); const eg = ex.createLinearGradient(0, 0, 64, 0);
  eg.addColorStop(0, '#000'); eg.addColorStop(0.18, '#bbb'); eg.addColorStop(0.5, '#fff'); eg.addColorStop(0.82, '#bbb'); eg.addColorStop(1, '#000'); ex.fillStyle = eg; ex.fillRect(0, 0, 64, 4);
  const edgeT = new THREE.CanvasTexture(edgeC);
  // parabolic fall from the pipe mouth to the river surface
  const fall = (k) => { const z = -1.2 - k * 1.7, y = -1.1 - 1.36 * k * k; return [z, y]; };
  const ribbon = (w0, w1, dz, dy) => {
    const N = 24, pos = [], uv = [], idx = [];
    for (let i = 0; i <= N; i++) {
      const k = i / N, [z, y] = fall(k), w = w0 + (w1 - w0) * k * k, wob = Math.sin(k * 9) * 0.03;
      pos.push(14 - w / 2 + wob, y + dy, z + dz, 14 + w / 2 + wob, y + dy, z + dz); uv.push(0, k * 2.2, 1, k * 2.2);
      if (i < N) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
    return g;
  };
  const streamMat = new THREE.MeshLambertMaterial({ map: streamT, side: THREE.DoubleSide, emissive: '#3a3010' });
  const streamBack = new THREE.Mesh(ribbon(0.95, 1.25, -0.05, -0.02), new THREE.MeshLambertMaterial({ map: streamT, color: '#9a8a6a', side: THREE.DoubleSide }));
  const stream = new THREE.Mesh(ribbon(0.8, 1.05, 0, 0), streamMat);
  for (const m of [streamBack, stream]) { m.userData.noInk = true; m.castShadow = false; scene.add(m); }
  refs.streamT = streamT;
  // foam where it hits the water + expanding ripples
  const foamC = T.makeCanvas(256, 256), fc = foamC.getContext('2d');
  for (let i = 0; i < 140; i++) { const a = sr() * 7, rr = 30 + sr() * 90; fc.fillStyle = `rgba(${215 + sr() * 30},${205 + sr() * 30},${160 + sr() * 40},${0.3 + sr() * 0.5})`; fc.beginPath(); fc.arc(128 + Math.cos(a) * rr, 128 + Math.sin(a) * rr, 4 + sr() * 12, 0, 7); fc.fill(); }
  const foamT = new THREE.CanvasTexture(foamC); foamT.colorSpace = THREE.SRGBColorSpace;
  const foam = new THREE.Mesh(new THREE.CircleGeometry(1.3, 32), new THREE.MeshLambertMaterial({ map: foamT, transparent: true, depthWrite: false }));
  foam.rotation.x = -Math.PI / 2; foam.position.set(14, -2.37, -2.9); foam.userData.noInk = true; scene.add(foam);
  const ripples = [];
  for (let i = 0; i < 4; i++) {
    const rp = new THREE.Mesh(new THREE.RingGeometry(0.9, 1.0, 40), new THREE.MeshBasicMaterial({ color: '#d8cfa0', transparent: true, depthWrite: false }));
    rp.rotation.x = -Math.PI / 2; rp.position.set(14, -2.36, -2.9); rp.userData.noInk = true; scene.add(rp); ripples.push(rp);
  }
  refs.foam = foam; refs.ripples = ripples;
  // far bank: Parliament
  const parl = buildParliament({ night }); parl.position.set(0, -2.4, -100); scene.add(parl); refs.parl = parl;
  // bridge on the right
  const bridge = buildBridge(); bridge.position.set(150, -2.4, -50); scene.add(bridge);
  // warehouses behind the near wharf (for reverse angles)
  for (let i = 0; i < 14; i++) {
    const hh = 8 + (i % 3) * 2;
    const hs = P.house({ w: 7, h: hh, d: 8, seed: 100 + i, night, brick: { h: 10 + (i % 4) * 6, s: 45, l: 36 + (i % 3) * 5 }, roofH: 2.2 });
    hs.rotation.y = Math.PI; hs.position.set(-45 + i * 7.2, 0, 18); scene.add(hs);
  }
  // boats
  const boats = [];
  for (const [x, z, ry, s] of [[-40, -55, 0.3, '#b4542e'], [60, -70, -0.2, '#a8452e'], [-90, -75, 0.1, '#c26a2e']]) {
    const b = P.sailBarge(s); b.position.set(x, -2.5, z); b.rotation.y = ry; scene.add(b); boats.push(b);
  }
  refs.boats = boats;
  const row = P.rowboat(); row.position.set(2, -2.45, -14); row.rotation.y = Math.PI / 2; scene.add(row); refs.rowboat = row;
  // floating junk
  const junk = [];
  const jm = [P.lam('#6a4a2a'), P.lam('#8a7a5a'), P.lam('#4a3a28')];
  for (let i = 0; i < 26; i++) {
    const r = T.rng(300 + i);
    const kind = i % 3;
    let o;
    if (kind === 0) o = P.barrel('#6a4a2a'); else if (kind === 1) o = P.box(1.2 + r(), 0.15, 0.3, jm[1]); else o = P.mesh(new THREE.DodecahedronGeometry(0.25 + r() * 0.2), jm[2]);
    if (kind === 0) { o.scale.setScalar(0.7); o.rotation.z = Math.PI / 2; }
    o.position.set(-60 + r() * 120, -2.45, -8 - r() * 50); o.rotation.y = r() * 6; scene.add(o);
    junk.push({ o, ph: r() * 6, x: o.position.x, z: o.position.z });
  }
  refs.junk = junk;
  // sky clouds + sun
  if (!night) {
    for (let i = 0; i < 6; i++) { const c = P.skyCloudCard(70 + i * 8, 400 + i); c.position.set(-300 + i * 120, 70 + (i % 3) * 25, -500); scene.add(c); }
    const sun = P.sunDisc(70); sun.position.set(60, 130, -430); scene.add(sun); refs.sun = sun;
  } else {
    const moon = new THREE.Mesh(new THREE.CircleGeometry(14, 32), new THREE.MeshBasicMaterial({ color: '#f4f0d8', fog: false })); moon.position.set(120, 150, -500); moon.userData.noInk = true; scene.add(moon);
    const mg = P.glowSprite('#9ab0ff', 90, 0.5); mg.position.copy(moon.position); scene.add(mg);
  }
  return { scene, rig, refs, tick(t) { wm.uniforms.time.value = t; streamT.offset.y = -t * 2.4; foam.rotation.z = t * 0.6; foam.scale.setScalar(1 + Math.sin(t * 7) * 0.05); ripples.forEach((rp, i) => { const ph = (t * 0.7 + i / ripples.length) % 1; rp.scale.setScalar(0.6 + ph * 1.8); rp.material.opacity = 0.55 * (1 - ph); }); for (const j of junk) { j.o.position.y = -2.45 + Math.sin(t * 1.4 + j.ph) * 0.05; j.o.position.x = j.x + t * 0.25; } } };
}

export function buildParliament({ night = false } = {}) {
  const g = new THREE.Group();
  const facC = T.gothicFacadeCanvas({ night });
  const L = 220, H = 24, D = 30;
  const fac = T.toTex(facC, L / 8, 1); fac.wrapT = THREE.ClampToEdgeWrapping;
  const facMat = P.lam({ map: fac, emissiveMap: night ? fac : null, emissive: night ? new THREE.Color(0.6, 0.45, 0.22) : new THREE.Color(0, 0, 0) });
  const sideMat = P.lam({ map: T.stoneTex({ seed: 31 }, 6, 2) });
  const body = new THREE.Mesh(new THREE.BoxGeometry(L, H, D), [sideMat, sideMat, sideMat, sideMat, facMat, sideMat]);
  body.position.y = H / 2; body.castShadow = body.receiveShadow = true; g.add(body);
  // river terrace
  { const terr = P.texBox(L + 10, 2.5, 8, T.stoneTex({ seed: 32 }), 4); terr.position.set(0, 1.25, D / 2 + 4); g.add(terr); }
  // projecting bays every 22m
  const trimMat = P.lam({ map: T.stoneTex({ seed: 33, l: 70 }, 1, 2) });
  const bayFac = fac.clone(); bayFac.repeat.set(6 / 8, 1); bayFac.needsUpdate = true;
  const bayMat = P.lam({ map: bayFac, emissiveMap: night ? bayFac : null, emissive: facMat.emissive.clone() });
  for (let i = -5; i <= 5; i++) {
    const bay = new THREE.Mesh(new THREE.BoxGeometry(6, H + 4, 2.5), [trimMat, trimMat, trimMat, trimMat, bayMat, trimMat]);
    bay.position.set(i * 20, (H + 4) / 2, D / 2 + 1.2); bay.castShadow = bay.receiveShadow = true; g.add(bay);
    for (const dx of [-2.6, 2.6]) { const pn = P.mesh(new THREE.ConeGeometry(1.2, 4.5, 4), trimMat, i * 20 + dx, H + 6, D / 2 + 1.2); pn.rotation.y = Math.PI / 4; g.add(pn); }
  }
  // roof
  const roof = P.gableRoof(D - 2, L - 2, 7, P.lam({ map: T.slateTex({ seed: 34, h: 200, s: 18, l: 34 }, 1, 1) }), 0.3); roof.rotation.y = Math.PI / 2; roof.position.y = H; g.add(roof);
  g.add(P.pinnacles(56, [-L / 2 + 2, H, D / 2 + 0.2], [L / 2 - 2, H, D / 2 + 0.2], 2.6, 0.32, trimMat));
  // Victoria Tower (left), central spire, clock tower (right) with 1858 scaffolding
  const vt = P.gothicTower({ w: 22, h: 62, night, flag: true }); vt.position.set(-L / 2 + 8, 0, 0); g.add(vt);
  const ct = P.gothicTower({ w: 11, h: 58, night, clock: true, spire: 26 }); ct.position.set(-11, 0, -42); g.add(ct); g.userData.clock = ct;
  const cen = new THREE.Group();
  cen.add(P.mesh(new THREE.CylinderGeometry(6, 6.5, 14, 8), trimMat, 0, H + 7, 0));
  cen.add(P.mesh(new THREE.ConeGeometry(6, 24, 8), P.lam({ map: T.stoneTex({ seed: 35, l: 62 }, 2, 4) }), 0, H + 26, 0));
  g.add(cen);
  // city skyline behind
  const sky = P.lam({ color: night ? '#3a4470' : '#c8b8a8' });
  for (let i = 0; i < 18; i++) { const b = P.box(14 + (i % 4) * 5, 14 + (i * 7) % 16, 12, sky, -200 + i * 24, 0, -40 - (i % 3) * 12); g.add(b); }
  return g;
}

export function buildBridge() {
  const g = new THREE.Group();
  const s = new THREE.Shape(); const len = 120, hgt = 9;
  s.moveTo(-len / 2, 0); s.lineTo(len / 2, 0); s.lineTo(len / 2, hgt); s.lineTo(-len / 2, hgt); s.lineTo(-len / 2, 0);
  for (let i = 0; i < 7; i++) {
    const cx = -len / 2 + 9 + i * 17, r = 6.5;
    const h = new THREE.Path(); h.moveTo(cx - r, 0); h.lineTo(cx - r, 2); h.absarc(cx, 2, r, Math.PI, 0, true); h.lineTo(cx + r, 0); h.lineTo(cx - r, 0); s.holes.push(h);
  }
  const geo = new THREE.ExtrudeGeometry(s, { depth: 12, bevelEnabled: false });
  const uv = geo.attributes.uv, pos = geo.attributes.position; for (let i = 0; i < uv.count; i++) uv.setXY(i, pos.getX(i) / 5 + pos.getZ(i) / 5, pos.getY(i) / 5);
  const m = new THREE.Mesh(geo, P.lam({ map: T.stoneTex({ seed: 36, h: 36, l: 64 }) })); m.castShadow = m.receiveShadow = true;
  m.rotation.y = Math.PI / 2; m.position.set(-6, 0, len / 2); g.add(m);
  return g;
}

// ---------------------------------------------------------------------------------------
// CHAMBER: the Commons debating chamber (green benches, oak, tall gothic windows)
export function buildChamber() {
  const scene = new THREE.Scene();
  const rig = makeRig(scene);
  const refs = {};
  const Lz = 34, Wx = 20, Hh = 14;
  scene.add(P.ground(Wx, Lz, T.plankTex({ seed: 51, h: 24, s: 45, l: 30 }), 3));
  // central carpet strip (red line rugs omitted; green-brown aisle)
  const carpet = P.ground(4, Lz - 4, T.paintedTex({ seed: 52, h: 145, s: 30, l: 24, count: 400 }), 2); carpet.position.y = 0.01; scene.add(carpet);
  // walls: panels low, stone high
  const panel = T.panelTex(Wx / 4, 1, { h: 26, s: 48, l: 28 });
  const stone = T.stoneTex({ seed: 53, h: 36, s: 30, l: 58 });
  for (const sd of [-1, 1]) {
    const w = P.texBox(0.6, 5, Lz, panel, 5); w.position.set(sd * Wx / 2, 2.5, 0); scene.add(w);
    const up = P.texBox(0.6, Hh - 5, Lz, stone, 4); up.position.set(sd * (Wx / 2 + 0.2), 5 + (Hh - 5) / 2, 0); scene.add(up);
  }
  const endW = P.texBox(Wx, Hh, 0.6, panel, 5); endW.position.set(0, Hh / 2, -Lz / 2); scene.add(endW);
  const endW2 = P.texBox(Wx, Hh, 0.6, panel, 5); endW2.position.set(0, Hh / 2, Lz / 2); scene.add(endW2);
  // ceiling with beams
  const ceil = P.texBox(Wx + 1, 0.4, Lz, T.plankTex({ seed: 54, h: 22, s: 40, l: 22 }), 3); ceil.position.set(0, Hh, 0); scene.add(ceil);
  for (let z = -Lz / 2 + 2; z < Lz / 2; z += 3.2) scene.add(P.box(Wx, 0.6, 0.4, P.lam('#4a3020'), 0, Hh - 0.8, z));
  // windows on both side walls, with glass, frames and curtains
  const frameMat = P.lam({ map: T.stoneTex({ seed: 55, l: 66 }, 0.5, 0.5) });
  refs.curtains = [];
  for (const sd of [-1, 1]) for (let k = 0; k < 4; k++) {
    const z = -12 + k * 7.5;
    const fr = P.gothicWindowFrame(2.4, 5.2, 0.5, frameMat); fr.position.set(sd * (Wx / 2 - 0.05), 5.4, z); fr.rotation.y = -sd * Math.PI / 2; scene.add(fr);
    const gl = P.windowGlass(2.4, 5.2); gl.position.set(sd * (Wx / 2 + 0.25), 5.4, z); gl.rotation.y = -sd * Math.PI / 2; gl.userData.noInk = true; scene.add(gl);
    for (const off of [-1.55, 1.55]) {
      const c = P.curtain(1.3, 6.4, '#a8323c'); c.position.set(sd * (Wx / 2 - 0.45), 8.3, z + off); c.rotation.y = -sd * Math.PI / 2; scene.add(c);
      refs.curtains.push({ m: c, sd, z: z + off, k });
    }
  }
  // tiered green benches on both sides
  const leather = T.leatherTex(4, 1);
  const benchMat = P.lam({ map: leather }), woodMat = P.lam({ map: T.plankTex({ seed: 56, h: 22, s: 45, l: 26 }) });
  refs.benchRows = [];
  for (const sd of [-1, 1]) for (let row = 0; row < 4; row++) {
    const x = sd * (3.2 + row * 1.45), y = row * 0.55;
    scene.add(P.box(1.45, y + 0.01, Lz - 8, woodMat, x, 0, -1)); // riser
    const seat = P.texBox(1.0, 0.18, Lz - 8, leather, 2); seat.position.set(x - sd * 0.2, y + 0.5, -1); scene.add(seat);
    const back = P.texBox(0.16, 0.75, Lz - 8, leather, 2); back.position.set(x + sd * 0.62, y + 0.85, -1); scene.add(back);
    scene.add(P.box(0.1, 0.55, Lz - 8, woodMat, x - sd * 0.72, y, -1)); // bench front hides legs
    refs.benchRows.push({ sd, row, x: x - sd * 0.2, y: y + 0.5 });
  }
  // the Table of the House and the Speaker's chair
  const table = new THREE.Group();
  { const top = P.texBox(2.2, 0.12, 5, T.plankTex({ seed: 57, h: 28, s: 50, l: 34 }), 2); top.position.set(0, 1.0, 0); table.add(top); }
  table.add(P.box(2.0, 0.95, 4.6, P.lam('#5a3a24'), 0, 0, 0));
  const cloth = P.box(2.25, 0.02, 5.05, P.lam('#2e6a4a'), 0, 1.06, 0); table.add(cloth);
  table.position.set(0, 0, -3); scene.add(table); refs.table = table;
  const chair = new THREE.Group();
  chair.add(P.box(2.4, 1.2, 2, woodMat, 0, 0, 0)); chair.add(P.box(2.6, 4, 0.4, woodMat, 0, 0, -0.9));
  { const cone = P.mesh(new THREE.ConeGeometry(1.8, 3, 4), woodMat, 0, 5.4, -0.4); cone.rotation.y = Math.PI / 4; chair.add(cone); }
  chair.add(P.box(1.6, 0.3, 1.4, P.lam('#2e7a4a'), 0, 1.2, 0));
  chair.position.set(0, 0, -13); scene.add(chair);
  // hanging lamps
  for (let z = -10; z <= 10; z += 6.5) {
    const lamp = new THREE.Group();
    lamp.add(P.mesh(new THREE.CylinderGeometry(0.02, 0.02, 4, 4), P.lam('#3a3030'), 0, 2, 0));
    { const ring = P.mesh(new THREE.TorusGeometry(0.8, 0.06, 6, 16), P.lam('#c9a04a'), 0, 0, 0); ring.rotation.x = Math.PI / 2; lamp.add(ring); }
    for (let k = 0; k < 6; k++) { const a = k / 6 * Math.PI * 2; lamp.add(P.mesh(new THREE.SphereGeometry(0.12, 8, 6), new THREE.MeshLambertMaterial({ color: '#fff2c0', emissive: '#ffcf70', emissiveIntensity: 1.4 }), Math.cos(a) * 0.8, 0.1, Math.sin(a) * 0.8)); }
    const gl = P.glowSprite('#ffcf80', 3.2, 0.3); lamp.add(gl);
    lamp.position.set(0, Hh - 4.5, z); scene.add(lamp);
    const pl = new THREE.PointLight('#ffc77a', 10, 16, 1.5); pl.position.set(0, Hh - 5, z); scene.add(pl);
  }
  return { scene, rig, refs, tick() { } };
}

// ---------------------------------------------------------------------------------------
// STREET: cobbled Victorian street with terraces, gas lamps and the water pump.
export function buildStreet({ night = false, clean = false } = {}) {
  const scene = new THREE.Scene();
  const rig = makeRig(scene);
  const refs = {};
  scene.add(P.skyDome(night ? { top: '#0c1840', mid: '#1f3a80', horizon: '#3a4f96', stars: 0.8 } : (clean ? { top: '#2a7ae0', mid: '#86c8f8', horizon: '#fff0cf' } : { top: '#3a3a80', mid: '#9a7ab8', horizon: '#ffb08a' })));
  const road = P.ground(9, 160, T.cobbleTex({ seed: 61, l: night ? 40 : 52 }), 2.2); road.position.set(0, 0, -40); scene.add(road);
  for (const sd of [-1, 1]) {
    const pave = P.texBox(3, 0.2, 160, T.stoneTex({ seed: 62, h: 30, s: 15, l: 62, rows: 4, cols: 4 }), 2); pave.position.set(sd * 6, 0.1, -40); scene.add(pave);
    const kerb = P.box(0.25, 0.22, 160, P.lam('#9a948a'), sd * 4.5, 0, -40); scene.add(kerb);
    for (let i = 0; i < 16; i++) {
      const seed = 200 + i * 2 + (sd > 0 ? 1 : 0);
      const fl = 3 + (i % 2);
      const shops = [{ name: 'BAKER', color: '#3a6a4a' }, { name: 'CHEMIST', color: '#6a2a3a' }, { name: 'TEA ROOM', color: '#2a4a6a' }];
      const hs = P.house({ w: 6.4, h: 3.2 * fl + 1, d: 8, seed, floors: fl, night, brick: { h: 8 + (seed % 5) * 6, s: 50, l: 36 + (seed % 3) * 6 }, door: ['#2f5d4a', '#7a2a2a', '#2a3f6a', '#5a3a6a'][seed % 4], shop: (i % 4 === 1) ? shops[(seed) % 3] : null });
      hs.rotation.y = -sd * Math.PI / 2; hs.position.set(sd * 11.6, 0, 20 - i * 6.5); scene.add(hs);
    }
  }
  // end of street: church
  const church = P.gothicTower({ w: 8, h: 26, night, spire: 22 }); church.position.set(0, 0, -125); scene.add(church);
  refs.lamps = [];
  for (let i = 0; i < 8; i++) for (const sd of [-1, 1]) {
    const l = P.gasLamp(night && Math.abs(i - 1) <= 2); l.position.set(sd * 4.9, 0, 12 - i * 13 + (sd > 0 ? 6 : 0)); scene.add(l); refs.lamps.push(l);
  }
  // the pump on the pavement
  const pump = P.waterPump(true); pump.position.set(-5.6, 0.2, -6); pump.rotation.y = Math.PI / 2; scene.add(pump); refs.pump = pump;
  // clutter
  for (const [x, z] of [[5.8, 3], [6.3, 3.8], [-6.2, -14], [6.0, -22]]) { const b = P.barrel(); b.position.set(x, 0.2, z); scene.add(b); }
  for (const [x, z] of [[6.5, 2.2], [-6.4, -15]]) { const c = P.crate(); c.position.set(x, 0.55, z); scene.add(c); }
  if (!night) for (let i = 0; i < 5; i++) { const c = P.skyCloudCard(60, 500 + i, clean ? '#ffffff' : '#ffd8c8', clean ? '#cfe0f5' : '#c8a0c8'); c.position.set(-120 + i * 60, 60 + (i % 2) * 20, -320); scene.add(c); }
  if (night) {
    const moon = new THREE.Mesh(new THREE.CircleGeometry(9, 32), new THREE.MeshBasicMaterial({ color: '#f4f0d8', fog: false })); moon.position.set(-40, 90, -300); moon.userData.noInk = true; scene.add(moon);
    const mg = P.glowSprite('#9ab0ff', 60, 0.5); mg.position.copy(moon.position); scene.add(mg);
  }
  return { scene, rig, refs, tick() { } };
}

// ---------------------------------------------------------------------------------------
// TUNNEL: Bazalgette's brick sewer under construction.
export function buildTunnel() {
  const scene = new THREE.Scene();
  const rig = makeRig(scene);
  const refs = {};
  const R = 3.2, L = 90;
  const brick = T.brickTex({ seed: 71, h: 16, s: 50, l: 40, rows: 16, cols: 6 });
  const tg = new THREE.CylinderGeometry(R, R, L, 40, 1, true, 0, Math.PI * 2);
  const uv = tg.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 7, uv.getY(i) * L / 2.2);
  const tube = new THREE.Mesh(tg, P.lam({ map: brick, side: THREE.BackSide })); tube.rotation.x = Math.PI / 2; tube.position.set(0, R, -L / 2 + 10);
  tube.receiveShadow = true; scene.add(tube);
  // walkway ledges + water channel
  for (const sd of [-1, 1]) { const ledge = P.texBox(1.0, 0.5, L, T.stoneTex({ seed: 72, l: 50, s: 20 }), 2); ledge.position.set(sd * 1.7, 0.55, -L / 2 + 10); scene.add(ledge); }
  const wm = P.waterMaterial({ deep: '#4a3a1e', shallow: '#7a6230', glint: '#e8c880', sky: '#c89a5a', scale: 0.8, refl: 0.35 }); wm.uniforms.flow.value.set(0, 1.6);
  const water = new THREE.Mesh(new THREE.PlaneGeometry(2.6, L, 4, 60), wm); water.rotation.x = -Math.PI / 2; water.position.set(0, 0.35, -L / 2 + 10); scene.add(water);
  refs.water = wm;
  // wooden centering arches + raw earth at the unfinished end
  const wood = P.lam('#9a7044');
  for (let k = 0; k < 4; k++) {
    const arch = P.mesh(new THREE.TorusGeometry(R - 0.15, 0.12, 6, 24, Math.PI), wood, 0, R, -30 - k * 2.5); scene.add(arch);
    scene.add(P.box(0.2, R, 0.2, wood, -R + 0.3, 0, -30 - k * 2.5)); scene.add(P.box(0.2, R, 0.2, wood, R - 0.3, 0, -30 - k * 2.5));
  }
  const earth = new THREE.Mesh(new THREE.CircleGeometry(R, 32), P.lam({ map: T.paintedTex({ seed: 73, h: 25, s: 40, l: 30, count: 900, dab: 20 }, 2, 2) })); earth.position.set(0, R, -40); scene.add(earth);
  // lanterns on the walls
  for (let z = 6; z > -40; z -= 7) for (const sd of [-1, 1]) {
    const lan = new THREE.Group();
    lan.add(P.mesh(new THREE.BoxGeometry(0.22, 0.32, 0.22), new THREE.MeshLambertMaterial({ color: '#ffd27a', emissive: '#ffb04a', emissiveIntensity: 2 }), 0, 0, 0));
    lan.add(P.glowSprite('#ffb45a', 2.2, 0.55));
    lan.position.set(sd * (R - 0.35), 2.4, z + (sd > 0 ? 3.5 : 0)); scene.add(lan);
    const pl = new THREE.PointLight('#ffae55', 7, 9, 1.6); pl.position.copy(lan.position); pl.position.x *= 0.85; scene.add(pl);
  }
  // brick stacks, buckets, barrow
  for (const z of [-4, -18, -27]) { const st = P.texBox(0.9, 0.6, 0.5, brick, 1); st.position.set(1.7, 1.1, z); scene.add(st); }
  return { scene, rig, refs, tick(t) { wm.uniforms.time.value = t; } };
}

// ---------------------------------------------------------------------------------------
// SECTION: cut-away diagram of the city with the new sewer carrying filth away.
export function buildSection() {
  const scene = new THREE.Scene();
  const rig = makeRig(scene);
  const refs = {};
  scene.add(P.skyDome({ top: '#2a7ae0', mid: '#86c8f8', horizon: '#fff0cf' }));
  const L = 200;
  // soil block with painted strata on the front face
  // painted strata: wavy bands, outlined pebbles, roots in the topsoil
  const soilC = T.makeCanvas(1024, 384), sx = soilC.getContext('2d');
  const bands = ['#5c3f2a', '#7a5638', '#8c6a46', '#6e5034', '#9a7a54', '#64482f', '#4e3626'];
  const r = T.rng(81);
  for (let i = 0; i < bands.length; i++) {
    const y0 = i * 56 - 6; sx.fillStyle = bands[i]; sx.beginPath(); sx.moveTo(0, 384);
    for (let x = 0; x <= 1024; x += 16) sx.lineTo(x, y0 + Math.sin(x * 0.012 + i * 1.7) * 7 + Math.sin(x * 0.031 + i) * 3);
    sx.lineTo(1024, 384); sx.closePath(); sx.fill();
    sx.strokeStyle = 'rgba(40,24,30,0.35)'; sx.lineWidth = 2; sx.beginPath();
    for (let x = 0; x <= 1024; x += 16) { const y = y0 + Math.sin(x * 0.012 + i * 1.7) * 7 + Math.sin(x * 0.031 + i) * 3; x ? sx.lineTo(x, y) : sx.moveTo(x, y); } sx.stroke();
  }
  for (let i = 0; i < 160; i++) { // pebbles
    const x = r() * 1024, y = 40 + r() * 340, rw = 4 + r() * 12, rh = 3 + r() * 8, g = 120 + r() * 70;
    sx.fillStyle = `rgb(${g},${g - 10},${g - 25})`; sx.strokeStyle = 'rgba(45,30,40,0.8)'; sx.lineWidth = 2;
    sx.beginPath(); sx.ellipse(x, y, rw, rh, r() * 3, 0, 7); sx.fill(); sx.stroke();
    sx.fillStyle = 'rgba(255,245,220,0.35)'; sx.beginPath(); sx.ellipse(x - rw * 0.3, y - rh * 0.3, rw * 0.35, rh * 0.25, 0, 0, 7); sx.fill();
  }
  sx.strokeStyle = 'rgba(60,40,28,0.9)'; sx.lineCap = 'round';
  for (let i = 0; i < 30; i++) { // roots
    let x = r() * 1024, y = 0; sx.lineWidth = 2 + r() * 2; sx.beginPath(); sx.moveTo(x, y);
    for (let k = 0; k < 5; k++) { x += (r() - 0.5) * 24; y += 6 + r() * 10; sx.lineTo(x, y); } sx.stroke();
  }
  const soilT = T.toTex(soilC, L / 30, 1);
  const soilMat = P.lam({ map: soilT });
  const block = new THREE.Mesh(new THREE.BoxGeometry(L, 18, 20), [soilMat, soilMat, P.lam('#6a5a4a'), soilMat, soilMat, soilMat]);
  block.position.set(0, -9, -10); block.receiveShadow = true; scene.add(block);
  const road = P.ground(L, 20, T.cobbleTex({ seed: 82 }), 2); road.position.set(0, 0.01, -10); scene.add(road);
  // the big intercepting sewer seen in section (a dark channel in the front face)
  const tunnelBack = P.box(L, 3.2, 0.2, P.lam({ map: T.brickTex({ seed: 83, h: 16, s: 45, l: 38 }, L / 4, 1) }), 0, -7.6, -0.6); scene.add(tunnelBack);
  const flowC = T.makeCanvas(256, 64), fx = flowC.getContext('2d');
  fx.fillStyle = '#6b5524'; fx.fillRect(0, 0, 256, 64);
  for (let i = 0; i < 30; i++) { fx.fillStyle = `rgba(${170 + (i % 3) * 20},${130 + (i % 4) * 10},60,0.6)`; fx.fillRect((i * 47) % 256, (i * 13) % 64, 30 + (i % 5) * 8, 4 + (i % 3) * 3); }
  const flowT = new THREE.CanvasTexture(flowC); flowT.wrapS = flowT.wrapT = THREE.RepeatWrapping; flowT.repeat.set(L / 8, 1); flowT.colorSpace = THREE.SRGBColorSpace;
  const flow = new THREE.Mesh(new THREE.PlaneGeometry(L, 1.3), new THREE.MeshLambertMaterial({ map: flowT, emissive: '#2a1e08' })); flow.position.set(0, -8.55, 0.02); scene.add(flow);
  // tunnel opening edge (brick arch rim) cut out of the soil face
  const rim = P.box(L, 0.35, 0.4, P.lam('#9a4a32'), 0, -6.2, 0.1); scene.add(rim);
  const rim2 = P.box(L, 0.35, 0.4, P.lam('#9a4a32'), 0, -9.4, 0.1); scene.add(rim2);
  const hole = P.box(L, 2.9, 0.1, new THREE.MeshLambertMaterial({ color: '#3a2a22' }), 0, -9.05, 0.05); scene.add(hole);
  // houses on top with little drain pipes going down into the main sewer
  for (let i = 0; i < 18; i++) {
    const hs = P.house({ w: 7, h: 9 + (i % 3) * 3, d: 7, seed: 600 + i, brick: { h: 8 + (i % 5) * 7, s: 50, l: 38 + (i % 3) * 5 }, floors: 3 + (i % 2) });
    hs.position.set(-80 + i * 9, 0, -12); scene.add(hs);
    if (i % 2 === 0) { const d = P.box(0.4, 6, 0.3, P.lam('#5a6a6a'), -80 + i * 9 + 2, -6.2, 0.15); scene.add(d); }
  }
  // the river far to the right (outfall, far from the city)
  for (let i = 0; i < 4; i++) { const c = P.skyCloudCard(50, 700 + i); c.position.set(-90 + i * 60, 40 + (i % 2) * 12, -150); scene.add(c); }
  refs.flowT = flowT;
  return { scene, rig, refs, tick(t) { flowT.offset.x = -t * 0.9; } };
}
