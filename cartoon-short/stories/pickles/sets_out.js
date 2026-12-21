// Outdoor sets for the Pickles film: Westminster street, a 1960s suburb, a park, two stadiums and Rio at night.
import * as THREE from 'three';
import { rng, noiseTexture, rampOf, makeGrass } from '../../src/cine_kit.js';
import { std, phys, soft, mesh, box, cyl, sph, baseEnv } from './envs.js';
import * as B from './build.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const plane = (env, x0, x1, z0, z1, mat, y = 0) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, z1 - z0), mat); m.rotation.x = -Math.PI / 2; m.position.set((x0 + x1) / 2, y, (z0 + z1) / 2); m.receiveShadow = true; env.scene.add(m); return m; };
const tiled = (tex, rx, rz) => { const t = tex.clone(); t.needsUpdate = true; t.repeat.set(rx, rz); return t; };
const asphalt = (rx, rz) => std('#ffffff', { map: tiled(noiseTexture(512, { seed: 3, scale: 30, oct: 3, fine: 0.9, ramp: rampOf([[0, [58, 58, 62]], [1, [104, 104, 108]]]), repeat: 1 }), rx, rz), roughness: 0.93 });
const slabsTex = () => B.ctex(256, 256, (x, W, H) => { const R = rng(9); x.fillStyle = '#9d9a92'; x.fillRect(0, 0, W, H); for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) { x.fillStyle = `hsl(40,6%,${60 + R() * 10}%)`; x.fillRect(i * 128 + 3, j * 128 + 3, 122, 122); } for (let i = 0; i < 1800; i++) { x.fillStyle = `rgba(0,0,0,${R() * 0.07})`; x.fillRect(R() * W, R() * H, 2, 2); } });
const pavement = (rx, rz) => std('#ffffff', { map: tiled(slabsTex(), rx, rz), roughness: 0.9 });
const lawn = (rx, rz, a = [60, 110, 50], b = [118, 160, 78]) => std('#ffffff', { map: tiled(noiseTexture(512, { seed: 14, scale: 24, oct: 4, fine: 0.8, ramp: rampOf([[0, a], [1, b]]), repeat: 1 }), rx, rz), roughness: 0.95 });
const kerb = (env, x0, x1, z, y = 0.08) => env.scene.add(box(x1 - x0, 0.16, 0.22, std('#8f8d88', { roughness: 0.8 }), [(x0 + x1) / 2, y, z]));

/** instanced petals/flowers: n small coloured blobs scattered in rectangles */
function flowers(env, rects, n, seed = 2, cols = ['#e8607a', '#f2c94c', '#f4f0e6', '#b46ad8']) {
  const R = rng(seed), im = new THREE.InstancedMesh(new THREE.SphereGeometry(0.06, 8, 5), std('#ffffff', { roughness: 0.7 }), n), o = new THREE.Object3D(), c = new THREE.Color();
  for (let i = 0; i < n; i++) { const r = rects[Math.floor(R() * rects.length)]; o.position.set(r[0] + R() * (r[1] - r[0]), 0.03, r[2] + R() * (r[3] - r[2])); { const fs = 0.5 + R() * 0.8; o.scale.set(fs, fs * 0.28, fs); } o.updateMatrix(); im.setMatrixAt(i, o.matrix); im.setColorAt(i, c.set(cols[Math.floor(R() * cols.length)])); }
  im.instanceMatrix.needsUpdate = true; im.instanceColor.needsUpdate = true; im.castShadow = true; env.scene.add(im); return im;
}

// =============================================================================================== Westminster
export function buildLondon(ctx, S = {}) {
  const env = baseEnv(ctx, Object.assign({ sky: 'golden', sunDir: [-0.5, 0.3, 0.62], sunIntensity: 4.4, sunColor: '#ffd9a0', shadow: 24, fog: '#e8c8a0', fogDensity: 0.0042, fillColor: '#a8c0ff', fillIntensity: 0.6, focus: [0, 0, -2] }, S));
  const sc = env.scene;
  plane(env, -260, 260, -2, 18, asphalt(52, 4)); plane(env, -260, 260, -9, -2, pavement(260, 6), 0.06); plane(env, -260, 260, -150, -9, lawn(120, 70), 0.0);
  kerb(env, -260, 260, -2); for (let x = -60; x < 60; x += 7) sc.add(box(2.4, 0.01, 0.16, std('#e9e6dc'), [x, 0.012, 8]));
  // railings along the park edge
  const rail = phys('#1a1f1d', { roughness: 0.5, metalness: 0.6 }); sc.add(box(260, 0.05, 0.05, rail, [0, 1.05, -9.1]), box(260, 0.05, 0.05, rail, [0, 0.35, -9.1]));
  const posts = new THREE.InstancedMesh(new THREE.BoxGeometry(0.05, 1.15, 0.05), rail, 170), o = new THREE.Object3D(); for (let i = 0; i < 170; i++) { o.position.set(-130 + i * 1.55, 0.58, -9.1); o.updateMatrix(); posts.setMatrixAt(i, o.matrix); } posts.castShadow = true; sc.add(posts);
  for (const [x, sd] of [[-34, 2], [-18, 5], [-9.5, 7], [14, 3], [30, 9], [46, 4]]) { const t = B.makeTree(sd, { h: 10.5, leaf: '#6e9a3e' }); t.position.set(x, 0, -6.2); sc.add(t); }
  env.lamps = []; for (const x of [-30, -14, 2, 18, 34]) { const l = B.makeLamp({ style: 'victorian' }); l.position.set(x, 0, -3.1); sc.add(l); env.lamps.push(l); }
  env.bunting = [B.makeBunting(16, 0.9), B.makeBunting(16, 0.9), B.makeBunting(16, 0.9)]; env.bunting.forEach((b, i) => { b.position.set(-14 + i * 16, 4.55, -3.1); sc.add(b); }); env.ticks.push(t => env.bunting.forEach(b => b.userData.flutter(t)));
  env.banner = B.makeBanner(8, 1.8, 'WORLD CUP 1966'); env.banner.position.set(-2.2, 2.75, -3.45); sc.add(env.banner); env.ticks.push(t => env.banner.userData.wave(t));
  env.postbox = B.makePostBox(); env.postbox.position.set(7, 0, -3.8); sc.add(env.postbox);
  env.phone = B.makePhoneBox(); env.phone.position.set(-9, 0, -4.2); sc.add(env.phone);
  env.bin = B.makeBin(); env.bin.position.set(-3.4, 0, -4.6); sc.add(env.bin);
  env.car = B.makeCar('#d9d2b4'); env.car.position.set(14, 0, 0.1); env.car.rotation.y = Math.PI / 2; sc.add(env.car);
  env.bus = B.makeBus(); env.bus.rotation.y = Math.PI / 2; env.bus.position.set(0, 0, 5); sc.add(env.bus);
  env.cab = B.makeCar('#16161b'); env.cab.rotation.y = -Math.PI / 2; env.cab.position.set(0, 0, 9.5); sc.add(env.cab);
  env.bigben = B.makeBigBen(1); env.bigben.position.set(18, 0, -150); sc.add(env.bigben);
  env.parl = B.makeParliament(150); env.parl.position.set(-58, 0, -150); sc.add(env.parl);
  const facade = (rx, ry) => { const t = B.ctex(128, 128, (x, w, h) => { x.fillStyle = '#d6c29a'; x.fillRect(0, 0, w, h); x.fillStyle = '#4a5a70'; for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { x.fillRect(8 + i * 30, 10 + j * 30, 16, 20); x.fillStyle = '#e9e0c8'; x.fillRect(6 + i * 30, 8 + j * 30, 20, 3); x.fillStyle = '#4a5a70'; } }); t.repeat.set(rx, ry); t.wrapS = t.wrapT = THREE.RepeatWrapping; return soft('#ffffff', { map: t, roughness: 0.9 }); };
  for (const [x, w, h] of [[70, 40, 26], [100, 36, 34], [-150, 50, 30], [-190, 40, 24]]) sc.add(box(w, h, 20, facade(w / 6, h / 6), [x, h / 2, -150]));
  return env;
}

// =============================================================================================== suburb (Upper Norwood)
export function buildSuburb(ctx, S = {}) {
  const env = baseEnv(ctx, Object.assign({ sky: 'golden', sunDir: [-0.62, 0.3, 0.55], sunIntensity: 4.7, sunColor: '#ffcf94', shadow: 20, fog: '#ecd2b0', fogDensity: 0.0052, fillColor: '#9db6ff', fillIntensity: 0.62, focus: [0, 0, -2] }, S));
  const sc = env.scene;
  plane(env, -260, 260, -0.8, 22, asphalt(52, 5)); plane(env, -260, 260, -3.6, -0.8, pavement(230, 2.5), 0.05); plane(env, -260, 260, -40, -3.6, lawn(160, 30), 0.0);
  kerb(env, -260, 260, -0.8);
  sc.add(env.t1 = (() => { const t = B.makeTerrace(8, { brick: '#a4523a', seed: 3 }); t.position.set(-42, 0, -9); return t; })());
  sc.add(env.t2 = (() => { const t = B.makeTerrace(8, { brick: '#b8873f', seed: 6, door: ['#2a5c80', '#7e1f24', '#1d1d1d'] }); t.position.set(0, 0, -9); return t; })());
  sc.add(env.t3 = (() => { const t = B.makeTerrace(8, { brick: '#9b4a35', seed: 11, door: ['#245a3a', '#1f4d7a'] }); t.position.set(42, 0, -9); return t; })());
  sc.add(env.t0 = (() => { const t = B.makeTerrace(8, { brick: '#b8873f', seed: 12, door: ['#7a1f1f', '#1c1c1c'] }); t.position.set(-84, 0, -9); return t; })());
  const wallM = B.brickMat('#8e4a36', 7, [120, 0.6]); sc.add(box(260, 0.55, 0.24, wallM, [0, 0.28, -3.7]));
  let k = 0; for (let i = -8; i < 11; i++) { const x0 = i * 5.2; const h = B.makeHedge(3.2, 1.25, 0.8, { seed: 3 + (k++ % 5), color: ['#2f6b34', '#35743a', '#2b6130'][k % 3] }); h.position.set(x0 + 0.1, 0.55, -4.25); sc.add(h); }
  flowers(env, [[-60, 60, -8.8, -4.8]], 360, 5);
  for (const [x, sd] of [[-7, 4], [15, 8], [-31, 12]]) { const t = B.makeTree(sd, { h: 6.5, leaf: '#f2b8cc', trunk: '#4b3a30' }); t.position.set(x, 0, -6.2); sc.add(t); }
  env.lamps = []; for (const x of [-30, -9, 12, 33]) { const l = B.makeLamp({ style: 'modern' }); l.position.set(x, 0, -1.4); l.rotation.y = Math.PI; sc.add(l); env.lamps.push(l); }
  env.cars = [['#d7cfae', -15], ['#7ea5c4', 6.5], ['#8bb08a', 27]].map(([c, x]) => { const car = B.makeCar(c); car.rotation.y = Math.PI / 2; car.position.set(x, 0, 0.75); sc.add(car); return car; });
  env.bins = [-12.6, 2.6, 18.4].map(x => { const b = B.makeBin(); b.position.set(x, 0, -5.4); sc.add(b); return b; });
  env.hedge0 = null; return env;
}

// =============================================================================================== park (the stake-out)
export function buildPark(ctx, S = {}) {
  const env = baseEnv(ctx, Object.assign({ sky: 'golden', sunDir: [0.55, 0.26, 0.6], sunIntensity: 4.2, sunColor: '#ffc88a', shadow: 20, fog: '#e6caa4', fogDensity: 0.0058, fillColor: '#9fb6ff', fillIntensity: 0.62, focus: [0, 0, 0] }, S));
  const sc = env.scene;
  plane(env, -200, 200, -120, 40, lawn(130, 100, [70, 120, 52], [128, 170, 84]), 0);
  const path = std('#c9b894', { roughness: 0.95 }); sc.add(box(60, 0.03, 2.6, path, [0, 0.016, -1.0]));
  flowers(env, [[-14, 14, -8, 5]], 260, 8, ['#f4f0e6', '#f4f0e6', '#f2d24a', '#f4f0e6']);
  for (const [x, z, sd, h] of [[-8, -10, 3, 9], [9, -12, 6, 10], [-18, -16, 8, 11], [22, -20, 2, 10], [-3, -26, 5, 12]]) { const t = B.makeTree(sd, { h, leaf: '#5f8f3a' }); t.position.set(x, 0, z); sc.add(t); }
  const hd = B.makeHedge(26, 1.4, 0.9, { seed: 9 }); hd.position.set(-14, 0.3, -6.4); sc.add(hd); env.hedge = hd;
  env.bench = B.makeBench(); env.bench.position.set(3.2, 0, -2.4); sc.add(env.bench);
  env.bench2 = B.makeBench(); env.bench2.position.set(-6.5, 0, -2.5); env.bench2.rotation.y = 0.2; sc.add(env.bench2);
  env.lamp = B.makeLamp({ style: 'victorian' }); env.lamp.position.set(-1.4, 0, -3.6); sc.add(env.lamp);
  env.bin = B.makeBin(); env.bin.position.set(5.1, 0, -2.5); sc.add(env.bin);
  const t = B.makeTerrace(8, { brick: '#a4523a', seed: 3 }); t.position.set(-30, 0, -60); sc.add(t); const t2 = B.makeTerrace(8, { brick: '#b8873f', seed: 6 }); t2.position.set(12, 0, -60); sc.add(t2);
  return env;
}

// =============================================================================================== stadiums
function crowdTexture(cols, seed = 3) {
  return B.ctex(1024, 256, (x, W, H) => {
    const R = rng(seed); x.fillStyle = '#20202a'; x.fillRect(0, 0, W, H);
    for (let i = 0; i < 9000; i++) { const px = R() * W, py = R() * H; x.fillStyle = cols[Math.floor(R() * cols.length)]; x.beginPath(); x.arc(px, py, 2.4 + R() * 1.6, 0, 7); x.fill(); x.fillStyle = '#e0b090'; x.beginPath(); x.arc(px, py - 3.5, 1.7, 0, 7); x.fill(); }
  });
}
export function makeConfetti(n, area, cols, seed = 1) {
  const R = rng(seed), im = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.1, 0.06), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, toneMapped: true }), n), o = new THREE.Object3D(), c = new THREE.Color();
  const P = []; for (let i = 0; i < n; i++) { P.push([area[0] + R() * (area[1] - area[0]), R(), area[4] + R() * (area[5] - area[4]), R() * 6.28, 0.6 + R() * 1.6, 1 + R() * 3, R() * 6.28]); im.setColorAt(i, c.set(cols[Math.floor(R() * cols.length)]).multiplyScalar(1.15)); }
  im.instanceColor.needsUpdate = true; im.frustumCulled = false; im.userData.noInk = true;
  const H = area[3] - area[2];
  const update = (t) => { for (let i = 0; i < n; i++) { const p = P[i], y = area[3] - (((p[1] * H + t * (1.0 + p[4] * 0.5)) % H)); o.position.set(p[0] + Math.sin(t * 0.8 + p[3]) * 0.8, y, p[2] + Math.cos(t * 0.6 + p[3]) * 0.6); o.rotation.set(t * p[5] + p[6], t * p[5] * 0.7, p[6]); o.updateMatrix(); im.setMatrixAt(i, o.matrix); } im.instanceMatrix.needsUpdate = true; };
  update(0); return { mesh: im, update };
}
export function buildStadium(ctx, S = {}) {
  const kind = S.kind || 'wembley', wem = kind === 'wembley';
  const env = baseEnv(ctx, Object.assign({ sky: 'golden', sunDir: wem ? [-0.4, 0.42, 0.7] : [0.3, 0.55, 0.6], sunIntensity: 4.6, sunColor: '#ffe0b0', shadow: 22, fog: '#e8d6b8', fogDensity: 0.0042, fillColor: '#a8c0ff', fillIntensity: 0.6, focus: [0, 1, -20] }, S));
  const sc = env.scene;
  const pitch = B.ctex(512, 512, (x, W, H) => { for (let i = 0; i < 16; i++) { x.fillStyle = i % 2 ? '#4f9a3a' : '#5aa844'; x.fillRect(0, i * 32, W, 32); } }, { repeat: [1, 1] });
  plane(env, -50, 50, -34, 80, std('#ffffff', { map: pitch, roughness: 0.95 }), 0.0);
  const podMat = soft('#8a6a44', { roughness: 0.6, clearcoat: 0.3 }), carpet = std('#a8202a', { roughness: 0.95 });
  env.pod = new THREE.Group(); env.pod.position.set(0, 0, -22); sc.add(env.pod);
  for (let i = 0; i < 4; i++) { env.pod.add(box(7 - i * 0.3, 0.3, 3.2 - i * 0.3, podMat, [0, 0.15 + i * 0.3, i * -0.3 + 0.9]), box(5 - i * 0.2, 0.31, 2.8 - i * 0.3, carpet, [0, 0.15 + i * 0.3 + 0.001, i * -0.3 + 0.9])); }
  if (wem) {
    const crowd = soft('#ffffff', { map: crowdTexture(['#c8202a', '#f2f0ea', '#1f4fa0', '#e0b030', '#2a2a30'], 3), roughness: 0.9 }, { wrap: 0.3, amount: 0.1 });
    for (const sx of [-1, 1]) { for (let s = 0; s < 10; s++) sc.add(box(24 - s, 1.1, 118, s % 2 ? crowd : soft('#7a7a82'), [sx * (42 + s * 1.2), 0.55 + s * 1.1, 24]), box(0.4, 12, 118, soft('#c9c6bc'), [sx * 55, 6, 24])); }
    const back = box(120, 13, 18, soft('#e8e1d0', { roughness: 0.85 }), [0, 6.5, -42]); sc.add(back); const archTex = B.ctex(1024, 128, (x, W, H) => { x.fillStyle = '#e8e1d0'; x.fillRect(0, 0, W, H); for (let i = 0; i < 44; i++) { x.fillStyle = '#4a4a52'; x.beginPath(); x.rect(i * 23.3 + 6, 70, 12, 50); x.arc(i * 23.3 + 12, 70, 6, Math.PI, 0); x.fill(); } x.fillStyle = '#d3cbb6'; x.fillRect(0, 54, W, 5); }); const face = new THREE.Mesh(new THREE.PlaneGeometry(120, 13), soft('#ffffff', { map: archTex }, { wrap: 0.3 })); face.position.set(0, 6.5, -32.98); sc.add(face);
    sc.add(box(15, 2.4, 2.6, soft('#d9d2bf'), [0, 8.2, -33.4]), box(14, 3, 2.2, soft('#e8e1d0'), [0, 5.8, -33.2]));
    for (const sx of [-1, 1]) { const tw = new THREE.Group(); tw.position.set(sx * 7.6, 0, -36); sc.add(tw); tw.add(box(9, 26, 9, soft('#eee8d8', { roughness: 0.85 }), [0, 13, 0]), box(10.4, 1.2, 10.4, soft('#d9d2bf'), [0, 26.6, 0])); tw.add(mesh(new THREE.SphereGeometry(4.6, 28, 14, 0, Math.PI * 2, 0, Math.PI / 2), phys('#f4f0e4', { roughness: 0.4, clearcoat: 0.4 }), [0, 27.2, 0])); tw.add(cyl(0.12, 0.12, 9, std('#ddd'), [0, 35, 0], 8)); const fl = new THREE.Mesh(new THREE.PlaneGeometry(3, 1.8), std('#c8202a', { side: THREE.DoubleSide })); fl.position.set(1.6, 38.5, 0); tw.add(fl); for (let r = 0; r < 4; r++) tw.add(box(5.6, 1.2, 0.2, std('#2e3340'), [0, 6 + r * 5, 4.55])); }
    // a stepped grandstand of fans right behind the podium (it is what the camera sees past the captain), with bunting strung in front of it
    for (let q = 0; q < 7; q++) sc.add(box(64 - q * 1.5, 1.2, 1.7, q % 2 ? crowd : soft('#6a6a74'), [0, 0.6 + q * 1.2, -27.2 - q * 1.7]));
    env.bunt2 = [[26, 0.9, 9.4, -26.2], [26, 1.2, 7.8, -26.6]].map(([len, sag, y, z]) => { const b = B.makeBunting(len, sag); b.scale.setScalar(1.6); b.position.set(-len * 0.8, y, z); sc.add(b); return b; });
    env.ticks.push(t => env.bunt2.forEach(b => b.userData.flutter(t)));
  } else {
    const crowd = soft('#ffffff', { map: crowdTexture(['#f5d300', '#1a8a3a', '#f2f0ea', '#f5d300', '#1f4fb0'], 5), roughness: 0.9 }, { wrap: 0.3, amount: 0.1 });
    const bowl = new THREE.Mesh(new THREE.CylinderGeometry(84, 58, 30, 64, 1, true), crowd.clone()); bowl.material.side = THREE.BackSide; bowl.material.map.repeat.set(6, 1); bowl.position.y = 15; bowl.position.z = 6; sc.add(bowl);
    const rim = mesh(new THREE.TorusGeometry(84, 1.2, 8, 64), soft('#d9d4c6'), [0, 30, 6], [Math.PI / 2, 0, 0]); sc.add(rim);
    const flags = B.ctex(256, 128, (x, W, H) => { x.fillStyle = '#1a8a3a'; x.fillRect(0, 0, W, H); x.fillStyle = '#f5d300'; x.beginPath(); x.moveTo(W / 2, 8); x.lineTo(W - 14, H / 2); x.lineTo(W / 2, H - 8); x.lineTo(14, H / 2); x.fill(); x.fillStyle = '#1f4fb0'; x.beginPath(); x.arc(W / 2, H / 2, 30, 0, 7); x.fill(); });
    for (let i = 0; i < 26; i++) { const a = i / 26 * Math.PI * 2, f = new THREE.Mesh(new THREE.PlaneGeometry(5, 2.5), std('#ffffff', { map: flags, side: THREE.DoubleSide })); f.position.set(Math.cos(a) * 60, 9 + (i % 3) * 3.4, 6 + Math.sin(a) * 60); f.lookAt(0, f.position.y, 6); if (Math.sin(a) > -0.15) f.visible = false; sc.add(f); }
    sc.add(box(30, 4, 1, soft('#1a8a3a'), [0, 2, -32]), box(30, 1, 1.1, soft('#f5d300'), [0, 3.5, -31.99]));
  }
  env.confetti = makeConfetti(520, [-9, 9, 0, 14, -26, -14], wem ? ['#c8202a', '#f2f0ea', '#1f4fa0', '#e8c13a'] : ['#f5d300', '#1a8a3a', '#f2f0ea', '#1f4fb0'], 7); sc.add(env.confetti.mesh);
  env.ticks.push(t => env.confetti.update(t));
  return env;
}

// =============================================================================================== Rio at night
export function buildRio(ctx, S = {}) {
  const env = baseEnv(ctx, Object.assign({ sky: 'night', skyOver: { zenith: '#050a1c', skyUp: '#0a1530', skyMid: '#14264a', skyLow: '#26365e', horizon: '#3a4468' }, sunDir: [-0.3, 0.6, 0.55], sunColor: '#a9c0ff', sunIntensity: 0.55, shadow: 18, fog: '#1b2542', fogDensity: 0.006, envIntensity: 0.55, fillColor: '#6f8cff', fillIntensity: 0.3, focus: [0, 0, 0] }, S));
  const sc = env.scene;
  plane(env, -300, 300, -80, 20, phys('#16181e', { roughness: 0.35, metalness: 0.1 }), 0); plane(env, -300, 300, -400, -80, std('#0d1018'), -0.05);
  // hill with Christ the Redeemer
  const hill = new THREE.Mesh(new THREE.SphereGeometry(1, 40, 24), soft('#0e1a16', { roughness: 1 })); hill.scale.set(150, 130, 90); hill.position.set(40, -25, -330); sc.add(hill);
  const christ = new THREE.Group(); christ.position.set(40, 104, -330); const stat = phys('#e9eef8', { roughness: 0.5, emissive: '#aebfe0', emissiveIntensity: 0.45 });
  christ.add(box(6, 8, 6, stat, [0, 4, 0])); christ.add(mesh(new THREE.CylinderGeometry(1.5, 3.3, 20, 16), stat, [0, 18, 0])); christ.add(box(24, 1.6, 1.8, stat, [0, 26, 0])); christ.add(sph(1.9, stat, [0, 29.5, 0], [1, 1.2, 1])); sc.add(christ); christ.scale.setScalar(1.5); env.christ = christ;
  const glow = new THREE.PointLight('#cfe0ff', 5000, 140, 2); glow.position.set(40, 118, -318); sc.add(glow);
  // city lights
  const R = rng(4), n = 1600, lights = new THREE.InstancedMesh(new THREE.PlaneGeometry(1.2, 1.2), new THREE.MeshBasicMaterial({ toneMapped: false }), n), o = new THREE.Object3D(), c = new THREE.Color();
  for (let i = 0; i < n; i++) { const a = R(); const x = -260 + R() * 520, z = -70 - R() * 240; const hy = R() < 0.55 ? Math.max(0, 60 - Math.hypot(x - 40, (z + 330) * 0.7) * 0.5) : 0; o.position.set(x, 0.4 + R() * 14 + hy * R(), z); o.scale.setScalar(0.6 + R() * 1.4); o.updateMatrix(); lights.setMatrixAt(i, o.matrix); lights.setColorAt(i, c.set(a < 0.6 ? '#ffc870' : a < 0.85 ? '#fff0d0' : '#9cc8ff').multiplyScalar(2.2 + R() * 2)); }
  lights.instanceMatrix.needsUpdate = true; lights.instanceColor.needsUpdate = true; lights.frustumCulled = false; sc.add(lights);
  for (let i = 0; i < 60; i++) { const w = 6 + R() * 10, h = 8 + R() * 36, b = box(w, h, 8, soft('#161a26'), [-160 + R() * 320, h / 2, -90 - R() * 60]); sc.add(b); }
  // stars + moon
  const sp = new Float32Array(900 * 3); for (let i = 0; i < 900; i++) { const a = R() * 6.28, e = 0.15 + R() * 1.2, r = 900; sp[i * 3] = Math.cos(a) * Math.cos(e) * r; sp[i * 3 + 1] = Math.sin(e) * r; sp[i * 3 + 2] = -Math.abs(Math.sin(a)) * Math.cos(e) * r - 60; }
  const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(sp, 3)); const stars = new THREE.Points(sg, new THREE.PointsMaterial({ color: '#dfe8ff', size: 2.2, sizeAttenuation: false, toneMapped: false, transparent: true, opacity: 0.8, depthWrite: false })); stars.frustumCulled = false; sc.add(stars);
  const moon = new THREE.Mesh(new THREE.CircleGeometry(26, 40), new THREE.MeshBasicMaterial({ color: new THREE.Color('#fff3d8').multiplyScalar(2.4), toneMapped: false })); moon.position.set(-170, 230, -700); sc.add(moon);
  // the HQ: a 1980s office block with a glass lobby
  const hq = new THREE.Group(); hq.position.set(-3, 0, -18); sc.add(hq); env.hq = hq;
  const hqTex = B.ctex(512, 512, (x, W, H) => { x.fillStyle = '#c9c2b2'; x.fillRect(0, 0, W, H); const Rr = rng(11); for (let r = 0; r < 8; r++) for (let q = 0; q < 8; q++) { const lit = Rr() < 0.32; x.fillStyle = lit ? '#ffd78a' : '#1c2434'; x.fillRect(q * 64 + 10, r * 64 + 12, 44, 38); } });
  const hqEm = B.ctex(512, 512, (x, W, H) => { x.fillStyle = '#000'; x.fillRect(0, 0, W, H); const Rr = rng(11); for (let r = 0; r < 8; r++) for (let q = 0; q < 8; q++) { if (Rr() < 0.32) { x.fillStyle = '#ffd78a'; x.fillRect(q * 64 + 10, r * 64 + 12, 44, 38); } } });
  hq.add(mesh(new THREE.BoxGeometry(22, 26, 14), [soft('#6e6a62'), soft('#6e6a62'), soft('#55524c'), soft('#333'), soft('#ffffff', { map: hqTex, roughness: 0.85, emissive: '#ffffff', emissiveMap: hqEm, emissiveIntensity: 1.5 }, { wrap: 0.2 }), soft('#6e6a62')], [0, 13, 0]));
  hq.add(box(10, 4.2, 1.4, phys('#1a2a3a', { roughness: 0.1, clearcoat: 1 }), [0, 2.2, 7.5]), box(11, 0.5, 2.4, soft('#9a958a'), [0, 4.5, 7.8]));
  const lobby = new THREE.PointLight('#ffd08a', 140, 14, 2); lobby.position.set(0, 3, 11); hq.add(lobby);
  for (const x of [-16, 14]) { const lp = B.makeLamp({ style: 'modern', glow: 3 }); lp.position.set(x, 0, 6); lp.rotation.y = x < 0 ? 0 : Math.PI; sc.add(lp); const pl = new THREE.PointLight('#ffc878', 380, 22, 2); pl.position.set(x + (x < 0 ? 1.5 : -1.5), 5, 6); sc.add(pl); }
  for (const [x, z, sd] of [[-10, 5, 2], [11, 4, 7]]) { const t = B.makeTree(sd, { h: 8, leaf: '#1f4a2a', trunk: '#3a3028' }); t.position.set(x, 0, z); sc.add(t); }
  return env;
}
