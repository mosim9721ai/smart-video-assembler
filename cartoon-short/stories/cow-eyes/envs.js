// The world of "Eyes on Their Butts": one piece of the Okavango Delta, Botswana.
// A cattle kraal with a small village, a research camp, winding water channels with papyrus,
// open savanna with grass tufts and acacias, a low ridge to the west for sunsets.
// buildOkavango({ mode }) → { scene, rig, refs, tick(t) }, mode: day | gold | dusk | night | dawn.
import * as THREE from 'three';
import * as P from '../../src/props.js';
import { makeRig, LIGHTS } from '../../src/envs.js';
import * as X from './tex.js';
import * as R from './props.js';

Object.assign(LIGHTS, {
  okDay: { sky: '#cfe6ff', ground: '#b08a50', hemi: 1.05, sun: '#ffe6b5', sunI: 2.9, amb: 0.05, fog: '#f0e2c0', fogN: 90, fogF: 760, sunDir: [-0.5, 0.7, 0.5] },
  okGold: { sky: '#ffe2b8', ground: '#a07040', hemi: 1.0, sun: '#ffc27a', sunI: 2.8, amb: 0.06, fog: '#f4c892', fogN: 60, fogF: 480, sunDir: [-0.8, 0.38, 0.35] },
  okDusk: { sky: '#c49ad0', ground: '#7a4a50', hemi: 0.9, sun: '#ff8a4a', sunI: 2.4, amb: 0.07, fog: '#e89a78', fogN: 45, fogF: 420, sunDir: [-0.9, 0.2, -0.3] },
  okNight: { sky: '#4a64b0', ground: '#1e2238', hemi: 0.62, sun: '#9ab8ff', sunI: 0.95, amb: 0.06, fog: '#22305a', fogN: 25, fogF: 230, sunDir: [0.45, 0.75, -0.4] },
  okDawn: { sky: '#f0c8c0', ground: '#8a6050', hemi: 0.95, sun: '#ffb08a', sunI: 2.5, amb: 0.06, fog: '#f0c0a8', fogN: 45, fogF: 420, sunDir: [0.85, 0.3, 0.2] },
});
export const LIGHT_OF = { day: 'okDay', gold: 'okGold', dusk: 'okDusk', night: 'okNight', dawn: 'okDawn' };

// ------------------------------------------------------------------ layout (metres)
export const KRAAL = { x: 0, z: 0, R: 6.0 };
export const CAMP = { tent: [15.5, 0, 1.0], table: [12.4, 0, 4.4], truck: [18.0, 0, 8.6], easel: [11.2, 0, 1.6], fire: [11.6, 0, 7.6] };
export const CRUSH = { x: 0, z: 9.0 };            // painting station: a short chute outside the kraal gate
export const STALK = { x: -26, z: 6 };            // open grass where the lioness stalks
export const RIDGE = { x: -86, z: 10 };           // low ridge to the west (sunset silhouettes)
export const HUTS = [[-9.5, -12, 0.5, 1], [-3.0, -15.5, 0.1, 2], [4.2, -15, -0.15, 3], [10.8, -11.5, -0.6, 4], [-15.5, -5.5, 1.1, 5]];

// water channels: centre line z(x) (or x(z) for the side channel), half width
const CH = [
  { zc: x => -38 + 8 * Math.sin(x * 0.03) + 3 * Math.sin(x * 0.071 + 1), hw: 3.6 },
  { zc: x => -125 + 18 * Math.sin(x * 0.018 + 1.2), hw: 5.5 },
  { zc: x => -250 + 25 * Math.sin(x * 0.012 + 2.5), hw: 7.5 },
];
const SIDE = { xc: z => 70 + 10 * Math.sin(z * 0.05), z0: -125, z1: -38, hw: 2.6 };
const LAGOONS = [[-95, -185, 46, 22], [125, -315, 62, 30], [-190, -60, 26, 14]];
export const chanZ = x => CH[0].zc(x);
const WATER_Y = -0.38;

const sm = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
// how deep inside water x,z is (0 dry … 1 channel centre)
function wetK(x, z) {
  let k = 0;
  for (const c of CH) { const zc = c.zc(x), d = Math.abs(z - zc); k = Math.max(k, 1 - sm(c.hw - 1.6, c.hw + 1.4, d)); }
  if (z > SIDE.z0 - 6 && z < SIDE.z1 + 6) { const d = Math.abs(x - SIDE.xc(z)); k = Math.max(k, 1 - sm(SIDE.hw - 1.2, SIDE.hw + 1.2, d)); }
  for (const [lx, lz, rx, rz] of LAGOONS) { const d = Math.hypot((x - lx) / rx, (z - lz) / rz); k = Math.max(k, 1 - sm(0.85, 1.08, d)); }
  return k;
}
// ground height: flat around the kraal and camp, gentle swells further out, the western ridge
export function groundY(x, z) {
  const far = sm(60, 95, Math.hypot(x - 2, z - 2));
  let h = far * (0.45 * Math.sin(x * 0.045 + 0.5) * Math.sin(z * 0.037) + 0.25 * Math.sin(x * 0.11 + z * 0.07));
  h += 5.2 * Math.exp(-((x - RIDGE.x) ** 2) / (2 * 13 ** 2) - ((z - RIDGE.z) ** 2) / (2 * 24 ** 2));
  const w = wetK(x, z);
  return h + (-1.05 - h) * w;
}

// ------------------------------------------------------------------ ground: detail texture + painted macro map
const MAC = { x0: -320, z0: -400, size: 640 };
function macroCanvas() {
  const S = 1024, c = X.makeCanvas(S, S), x = c.getContext('2d'), r = X.rng(901);
  const k = S / MAC.size, px = wx => (wx - MAC.x0) * k, pz = wz => (wz - MAC.z0) * k;
  x.clearRect(0, 0, S, S); x.lineCap = 'round'; x.lineJoin = 'round';
  // broad blotches: a little greener here, drier there
  for (let i = 0; i < 90; i++) {
    const g = r() < 0.5; x.fillStyle = g ? 'rgba(140,160,70,0.28)' : 'rgba(225,185,110,0.25)';
    x.beginPath(); x.ellipse(r() * S, r() * S, 20 + r() * 70, 10 + r() * 40, r() * 3, 0, 7); x.fill();
  }
  const chPath = (c0) => { x.beginPath(); for (let wx = MAC.x0; wx <= MAC.x0 + MAC.size; wx += 4) { const wz = c0.zc(wx); wx === MAC.x0 ? x.moveTo(px(wx), pz(wz)) : x.lineTo(px(wx), pz(wz)); } };
  const sidePath = () => { x.beginPath(); for (let wz = SIDE.z0; wz <= SIDE.z1; wz += 3) { const wx = SIDE.xc(wz); wz === SIDE.z0 ? x.moveTo(px(wx), pz(wz)) : x.lineTo(px(wx), pz(wz)); } };
  const lagoon = (pad, style) => { x.fillStyle = style; for (const [lx, lz, rx, rz] of LAGOONS) { x.beginPath(); x.ellipse(px(lx), pz(lz), (rx + pad) * k, (rz + pad) * k, 0, 0, 7); x.fill(); } };
  // lush floodplain along the water, in soft layers
  for (const [pad, a] of [[38, 0.16], [24, 0.22], [12, 0.3]]) {
    x.strokeStyle = `rgba(105,150,58,${a})`;
    for (const c0 of CH) { x.lineWidth = (c0.hw + pad) * 2 * k; chPath(c0); x.stroke(); }
    x.lineWidth = (SIDE.hw + pad) * 2 * k; sidePath(); x.stroke();
    lagoon(pad, `rgba(105,150,58,${a})`);
  }
  // muddy banks right at the waterline
  x.strokeStyle = 'rgba(92,78,58,0.95)';
  for (const c0 of CH) { x.lineWidth = (c0.hw + 1.6) * 2 * k; chPath(c0); x.stroke(); }
  x.lineWidth = (SIDE.hw + 1.4) * 2 * k; sidePath(); x.stroke(); lagoon(1.5, 'rgba(92,78,58,0.95)');
  // trampled red earth: kraal, village yards, camp, and the paths between them
  const dirt = 'rgba(176,112,74,0.92)';
  x.fillStyle = dirt; x.beginPath(); x.arc(px(0), pz(0), 9.5 * k, 0, 7); x.fill();
  for (const [hx, hz] of HUTS) { x.beginPath(); x.ellipse(px(hx), pz(hz + 1.5), 5.2 * k, 4.4 * k, 0, 0, 7); x.fill(); }
  x.beginPath(); x.ellipse(px(14.2), pz(4.6), 7.5 * k, 6.5 * k, 0.3, 0, 7); x.fill();
  x.strokeStyle = 'rgba(176,112,74,0.8)'; x.lineWidth = 1.8 * k;
  const path = pts => { x.beginPath(); pts.forEach(([a, b], i) => i ? x.lineTo(px(a), pz(b)) : x.moveTo(px(a), pz(b))); x.stroke(); };
  path([[0, 6], [2, 11], [7, 12], [12, 8]]);                       // gate → camp
  path([[-5, -5], [-8, -9]]); path([[3, -6], [4, -11]]);             // kraal → huts
  path([[-6, 4], [-16, 9], [-30, 6], [-40, -10], [-48, -30], [-50, -36]]); // to the water
  path([[16, 10], [30, 30], [55, 60], [90, 120]]);                  // the track the truck came in on
  return c;
}
function groundMaterial(night) {
  const det = X.savannaTex(1, 1, { l: 60 }); det.repeat.set(1, 1);
  const mac = new THREE.CanvasTexture(macroCanvas()); mac.colorSpace = THREE.SRGBColorSpace; mac.anisotropy = 4; mac.flipY = false;
  const m = new THREE.MeshLambertMaterial({ map: det });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.macroMap = { value: mac };
    sh.uniforms.macroBox = { value: new THREE.Vector3(MAC.x0, MAC.z0, MAC.size) };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vWxz;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWxz = (modelMatrix * vec4(transformed, 1.0)).xz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vWxz; uniform sampler2D macroMap; uniform vec3 macroBox;')
      .replace('#include <map_fragment>', `
        vec4 sampledDiffuseColor = texture2D(map, vWxz / 11.0);
        vec4 sampledFar = texture2D(map, vWxz / 53.0 + 0.37);
        float farK = smoothstep(25.0, 140.0, length(cameraPosition.xz - vWxz) + abs(cameraPosition.y) * 0.6);
        diffuseColor *= mix(sampledDiffuseColor, sampledFar, farK * 0.6);
        vec2 muv = (vWxz - macroBox.xy) / macroBox.z;
        vec4 mc = texture2D(macroMap, muv);
        float inside = step(0.0, muv.x) * step(muv.x, 1.0) * step(0.0, muv.y) * step(muv.y, 1.0);
        float lum = dot(diffuseColor.rgb, vec3(0.299, 0.587, 0.114));
        diffuseColor.rgb = mix(diffuseColor.rgb, mc.rgb * clamp(lum / 0.36, 0.55, 1.5), mc.a * inside);
      `);
  };
  m.customProgramCacheKey = () => 'okGround';
  return m;
}
function buildGround(scene) {
  const S = 640, N = 320;
  const g = new THREE.PlaneGeometry(S, S, N, N); g.rotateX(-Math.PI / 2); g.translate(0, 0, -80);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setY(i, groundY(p.getX(i), p.getZ(i)));
  g.computeVertexNormals();
  const mat = groundMaterial();
  const m = new THREE.Mesh(g, mat); m.receiveShadow = true; scene.add(m);
  // wide skirt beyond the detailed patch (same material, flat, a hair lower)
  // (a square ring, so it never covers the carved channels inside the patch)
  const outer = new THREE.Shape([new THREE.Vector2(-1200, -1200), new THREE.Vector2(1200, -1200), new THREE.Vector2(1200, 1200), new THREE.Vector2(-1200, 1200)]);
  outer.holes.push(new THREE.Path([new THREE.Vector2(-317, -317), new THREE.Vector2(-317, 317), new THREE.Vector2(317, 317), new THREE.Vector2(317, -317)]));
  const sk = new THREE.Mesh(new THREE.ShapeGeometry(outer), mat); sk.rotation.x = -Math.PI / 2; sk.position.set(0, -0.06, -80); sk.receiveShadow = true; scene.add(sk);
  return m;
}

// ------------------------------------------------------------------ grass tufts (instanced, crossed cards)
function tufts(scene, n, seed, tone, place, size = [0.55, 1.1]) {
  const tex = X.tuftTex(seed, tone);
  const q1 = new THREE.PlaneGeometry(1, 1); q1.translate(0, 0.5, 0);
  const q2 = q1.clone(); q2.rotateY(Math.PI / 2);
  const geo = mergeTwo(q1, q2);
  const mat = new THREE.MeshLambertMaterial({ map: tex, transparent: false, alphaTest: 0.5, side: THREE.DoubleSide });
  const im = new THREE.InstancedMesh(geo, mat, n); im.userData.isCard = true; im.castShadow = false; im.receiveShadow = true;
  const r = X.rng(seed * 17 + 11), m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), pos = new THREE.Vector3();
  let i = 0, guard = 0;
  while (i < n && guard++ < n * 40) {
    const pt = place(r); if (!pt) continue;
    const [x, z] = pt; if (wetK(x, z) > 0.05) continue;
    const sc = size[0] + r() * (size[1] - size[0]);
    q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), r() * Math.PI);
    s.set(sc * (0.8 + r() * 0.5), sc, sc); pos.set(x, groundY(x, z) - 0.04, z);
    m4.compose(pos, q, s); im.setMatrixAt(i++, m4);
  }
  im.count = i; scene.add(im); return im;
}
function mergeTwo(a, b) {
  const g = new THREE.BufferGeometry();
  for (const key of ['position', 'normal', 'uv']) {
    const A = a.attributes[key].array, B = b.attributes[key].array, out = new Float32Array(A.length + B.length);
    out.set(A); out.set(B, A.length); g.setAttribute(key, new THREE.BufferAttribute(out, a.attributes[key].itemSize));
  }
  const ia = a.index.array, ib = b.index.array, off = a.attributes.position.count, idx = new Uint16Array(ia.length + ib.length);
  idx.set(ia); for (let k = 0; k < ib.length; k++) idx[ia.length + k] = ib[k] + off; g.setIndex(new THREE.BufferAttribute(idx, 1));
  return g;
}
const nearZones = (x, z) => Math.hypot(x, z) < 7.4 || (Math.abs(x) < 3.2 && z > 5 && z < 13) || Math.hypot(x - 14.2, z - 4.6) < 7.8
  || HUTS.some(([hx, hz]) => Math.hypot(x - hx, z - hz - 1) < 5.2);

// ------------------------------------------------------------------ sky helpers
const SKY = {
  day: { top: '#2a78dc', mid: '#84c6f6', horizon: '#fff0cc' },
  gold: { top: '#3266c4', mid: '#9cc0ea', horizon: '#ffd49a' },
  dusk: { top: '#2a2870', mid: '#b0709a', horizon: '#ff9a5a' },
  night: { top: '#0b1844', mid: '#20367a', horizon: '#4a5aa0', stars: 0.95 },
  dawn: { top: '#4458b0', mid: '#d6a0b8', horizon: '#ffc89e' },
};
function clouds(scene, mode) {
  const tint = mode === 'dusk' ? ['#ffc8a8', '#c07ca8'] : mode === 'dawn' ? ['#ffe0d0', '#d8a8c8'] : mode === 'gold' ? ['#fff0d8', '#e8b8a0'] : ['#ffffff', '#cfe0f5'];
  for (let i = 0; i < 9; i++) {
    const a = -0.4 + i * 0.75, rr = 520 + (i % 3) * 60;
    const c = P.skyCloudCard(80 + (i % 3) * 25, 900 + i, tint[0], tint[1]);
    c.position.set(Math.sin(a) * rr, 70 + (i % 4) * 22, -Math.cos(a) * rr); c.lookAt(0, c.position.y, 0); scene.add(c);
  }
}

// ------------------------------------------------------------------ the world
export function buildOkavango({ mode = 'day' } = {}) {
  const night = mode === 'night';
  const scene = new THREE.Scene();
  const rig = makeRig(scene);
  const refs = { mode };
  scene.add(P.skyDome(SKY[mode]));
  if (night) {
    const moon = new THREE.Mesh(new THREE.CircleGeometry(16, 40), new THREE.MeshBasicMaterial({ color: '#f6f2dc', fog: false }));
    moon.position.set(300, 230, -540); moon.lookAt(0, 0, 0); moon.userData.noInk = true; scene.add(moon);
    const mg = P.glowSprite('#9ab0ff', 120, 0.45); mg.position.copy(moon.position); scene.add(mg);
  } else {
    const d = new THREE.Vector3(...LIGHTS[LIGHT_OF[mode]].sunDir).normalize();
    if (mode !== 'day') { const sun = P.sunDisc(mode === 'gold' ? 70 : 95, mode === 'gold' ? '#fff2c0' : '#ffe0a0'); sun.position.copy(d.clone().multiplyScalar(760)); sun.position.y = Math.max(sun.position.y, mode === 'gold' ? 170 : 52); sun.lookAt(0, 0, 0); scene.add(sun); refs.sun = sun; }
    clouds(scene, mode);
  }
  buildGround(scene);
  // water: one sheet under the carved channels
  const wcol = night ? { deep: '#132042', shallow: '#20365c', glint: '#c9d8ff', sky: '#4a62b0', refl: 0.6 }
    : mode === 'dusk' ? { deep: '#3a2e5a', shallow: '#6a5480', glint: '#ffd6a0', sky: '#ff9a68', refl: 0.75 }
      : mode === 'dawn' ? { deep: '#3a4a7a', shallow: '#6a7aa0', glint: '#fff0d0', sky: '#f0b8b0', refl: 0.7 }
        : { deep: '#25617a', shallow: '#3f93a0', glint: '#f2f8e6', sky: mode === 'gold' ? '#ffd8a0' : '#a8d4f4', refl: 0.65 };
  const wm = P.waterMaterial({ ...wcol, scale: 0.42 });
  const water = new THREE.Mesh(new THREE.PlaneGeometry(1400, 1400, 1, 1), wm); water.rotation.x = -Math.PI / 2; water.position.set(0, WATER_Y, -80); scene.add(water);
  refs.water = wm;
  // papyrus and reeds along the near channel and the lagoon edges, lily pads on the water
  const rp = X.rng(77);
  for (let i = 0; i < 70; i++) {
    const x = -140 + i * 4 + (rp() - 0.5) * 3, side = rp() < 0.5 ? -1 : 1, zc = CH[0].zc(x), z = zc + side * (CH[0].hw + 0.4 + rp() * 1.6);
    if (Math.abs(x - STALK.x) < 10 && side > 0 && rp() < 0.7) continue;     // keep the demo bank open
    const pp = R.papyrus(i % 3, 0.75 + rp() * 0.6); pp.position.set(x, groundY(x, z) - 0.1, z); scene.add(pp);
  }
  for (let i = 0; i < 40; i++) {
    const a = rp() * Math.PI * 2, [lx, lz, rx, rz] = LAGOONS[i % 2]; const x = lx + Math.cos(a) * rx * 1.02, z = lz + Math.sin(a) * rz * 1.02;
    const pp = R.papyrus(i % 3, 1.1 + rp() * 0.6); pp.position.set(x, groundY(x, z) - 0.1, z); scene.add(pp);
  }
  const padMat = new THREE.MeshLambertMaterial({ color: '#4f8a3a' }), flowerMat = new THREE.MeshLambertMaterial({ color: '#f6e8f8', emissive: '#40304a', emissiveIntensity: 0.2 });
  for (let i = 0; i < 60; i++) {
    const x = -60 + rp() * 70, zc = CH[0].zc(x), z = zc + (rp() - 0.5) * CH[0].hw * 1.5;
    const pad = new THREE.Mesh(new THREE.CircleGeometry(0.28 + rp() * 0.25, 14, 0.3, Math.PI * 2 - 0.5), padMat); pad.rotation.x = -Math.PI / 2; pad.rotation.z = rp() * 6; pad.position.set(x, WATER_Y + 0.02, z); pad.userData.noInk = true; scene.add(pad);
    if (i % 6 === 0) { const f = new THREE.Mesh(new THREE.ConeGeometry(0.12, 0.14, 7), flowerMat); f.position.set(x, WATER_Y + 0.1, z); scene.add(f); }
  }
  // kraal, crush, village
  const kr = R.kraal(KRAAL.R, 3); scene.add(kr); refs.kraal = kr;
  const kd = new THREE.Mesh(new THREE.CircleGeometry(KRAAL.R + 0.2, 48), P.lam({ map: X.kraalDirtTex(5, 5) })); kd.rotation.x = -Math.PI / 2; kd.position.y = 0.012; kd.receiveShadow = true; kd.userData.noInk = true; scene.add(kd);
  const crush = new THREE.Group(); const cw = P.lam('#7a5f48');
  for (const sd of [-1, 1]) for (const y of [0.45, 0.95, 1.35]) crush.add(P.box(0.08, 0.1, 3.2, cw, sd * 0.78, y, 0));
  for (const sd of [-1, 1]) for (const z of [-1.5, 0, 1.5]) crush.add(P.box(0.12, 1.55, 0.12, cw, sd * 0.78, 0, z));
  crush.position.set(CRUSH.x, 0, CRUSH.z); P.shadowy(crush); scene.add(crush); refs.crush = crush;
  for (const [x, z, ry, seed] of HUTS) { const h = R.rondavel(seed); h.position.set(x, 0, z); h.rotation.y = ry; scene.add(h); }
  const gr = R.granary(); gr.position.set(-13.5, 0, -11); scene.add(gr);
  const wp = R.woodpile(); wp.position.set(-6.8, 0, -9.5); wp.rotation.y = 0.4; scene.add(wp);
  const tr = R.trough(); tr.position.set(-7.6, 0, 2.6); tr.rotation.y = 1.2; scene.add(tr);
  const lp = R.lanternPole(); lp.position.set(2.3, 0, 7.0); scene.add(lp); refs.lantern = lp;
  if (night) {
    const g = P.glowSprite('#ffc860', 2.6, 0.9); g.position.set(2.75, 1.88, 7.0); scene.add(g);
    const pl = new THREE.PointLight('#ffb860', 14, 16, 2); pl.position.set(2.75, 1.9, 7.2); scene.add(pl);
  }
  // research camp
  const tent = R.tent(); tent.position.set(...CAMP.tent); tent.rotation.y = -Math.PI / 2 + 0.25; scene.add(tent);
  const truck = R.truck(); truck.position.set(...CAMP.truck); truck.rotation.y = -0.55; scene.add(truck); refs.truck = truck;
  const table = R.campTable(); table.position.set(...CAMP.table); table.rotation.y = -0.2; scene.add(table);
  for (const [dx, dz] of [[-1.0, 0.9], [1.0, 0.9]]) { const st = new THREE.Group(); st.add(P.box(0.4, 0.04, 0.4, P.lam('#5a6a4a'), 0, 0.45, 0)); for (const sx of [-0.17, 0.17]) st.add(P.box(0.03, 0.45, 0.03, P.lam('#4a4a50'), sx, 0, 0)); st.position.set(CAMP.table[0] + dx, 0, CAMP.table[2] + dz); P.shadowy(st); scene.add(st); }
  // campfire (lit at night)
  const fire = new THREE.Group(); fire.position.set(...CAMP.fire);
  for (let i = 0; i < 4; i++) { const l = P.mesh(new THREE.CylinderGeometry(0.07, 0.08, 0.9, 6), P.lam('#5a3a28'), 0, 0.08, 0); l.rotation.z = Math.PI / 2; l.rotation.y = i * Math.PI / 4; fire.add(l); }
  for (let i = 0; i < 9; i++) { const a = i / 9 * Math.PI * 2; fire.add(P.mesh(new THREE.DodecahedronGeometry(0.15, 0), P.lam('#8a8a90'), Math.cos(a) * 0.55, 0.06, Math.sin(a) * 0.55)); }
  scene.add(fire); refs.fire = { group: fire, flames: [], light: null };
  if (night) {
    const fm = [new THREE.MeshBasicMaterial({ color: '#ffb02a' }), new THREE.MeshBasicMaterial({ color: '#ffe27a' })];
    for (let i = 0; i < 5; i++) { const f = new THREE.Mesh(new THREE.ConeGeometry(0.16 - (i % 2) * 0.05, 0.7, 7), fm[i % 2]); f.position.set((i - 2) * 0.09, 0.4, ((i * 7) % 3 - 1) * 0.08); f.userData.noInk = true; fire.add(f); refs.fire.flames.push(f); }
    const g = P.glowSprite('#ffa040', 4.5, 0.75); g.position.set(0, 0.6, 0); fire.add(g);
    const pl = new THREE.PointLight('#ff9a40', 30, 22, 2); pl.position.set(0, 0.9, 0); fire.add(pl); refs.fire.light = pl;
  }
  // trees: a big shade acacia by the village, scattered acacias, palm islands near the water
  const big = R.acacia(5, 1.5); big.position.set(12, 0, -7.5); scene.add(big);
  const rt = X.rng(41);
  const free = (x, z) => !nearZones(x, z) && wetK(x, z) < 0.01 && Math.hypot(x - STALK.x, z - STALK.z) > 14 && Math.hypot(x - CRUSH.x, z - CRUSH.z) > 8 && Math.abs(x - RIDGE.x) > 22;
  let made = 0;
  while (made < 34) {
    const a = rt() * Math.PI * 2, d = 26 + rt() * 230, x = Math.cos(a) * d, z = Math.sin(a) * d - 40;
    if (!free(x, z)) continue;
    const tre = R.acacia(made + 11, 0.8 + rt() * 0.6); tre.position.set(x, groundY(x, z), z); tre.rotation.y = rt() * 6; scene.add(tre); made++;
  }
  // palm islands: clumps of fan palms with a bush, between the channels
  const islands = [[-60, -80], [-20, -95], [40, -160], [-140, -140], [100, -90], [10, -205], [-40, -300], [160, -210], [-230, -230], [200, -40]];
  islands.forEach(([ix, iz], k) => {
    for (let i = 0; i < 4; i++) { const x = ix + (rt() - 0.5) * 14, z = iz + (rt() - 0.5) * 10; if (wetK(x, z) > 0.2) continue; const p = R.fanPalm(k * 5 + i, 0.9 + rt() * 0.5); p.position.set(x, groundY(x, z), z); scene.add(p); }
    const b = P.mesh(new THREE.IcosahedronGeometry(4, 1), new THREE.MeshLambertMaterial({ map: X.foliageTex(k % 3) }), ix, groundY(ix, iz) + 0.6, iz); b.scale.set(1.6, 0.5, 1.2); scene.add(b);
  });
  for (const [x, z] of [[-34, -22], [32, -26], [-46, 30], [44, 40], [-58, -8]]) { const p = R.fanPalm(x * 3 + z, 1.05); p.position.set(x, groundY(x, z), z); scene.add(p); }
  // termite mounds
  for (const [x, z, s] of [[-16, 18, 1.1], [22, -20, 0.9], [-36, -14, 1.3], [-84, 14, 1.0]]) { const t = R.termiteMound(Math.round(x), s); t.position.set(x, groundY(x, z) - 0.05, z); scene.add(t); }
  // distant tree line ring
  for (let i = 0; i < 18; i++) {
    const a = i / 18 * Math.PI * 2, rr = 330 + (i % 3) * 30;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(140, 30), new THREE.MeshLambertMaterial({ map: X.treelineTex(i % 4, night ? '#3a4a5a' : '#5d7a3e', night ? '#2e3a4c' : '#48663a'), transparent: true, alphaTest: 0.4, side: THREE.DoubleSide }));
    m.position.set(Math.sin(a) * rr, 12, -80 - Math.cos(a) * rr); m.lookAt(0, 12, -80); scene.add(m);
  }
  // grass: a wide scatter, a thicker band around the kraal fence, and tall cover at the stalk site
  // where the lioness acts, and the binocular sight-line toward it from the south: short grass only
  const lane = (x, z) => Math.abs(x - STALK.x) < 8 && z > STALK.z - 4.5 && z < STALK.z + 14;
  tufts(scene, 2400, 3, 'gold', r => { const a = r() * Math.PI * 2, d = 7 + Math.pow(r(), 0.7) * 150, x = Math.cos(a) * d, z = Math.sin(a) * d - 10; return nearZones(x, z) || lane(x, z) || (x < RIDGE.x + 30 && Math.abs(z - RIDGE.z) < 4.5 && x > RIDGE.x + 0.8) ? null : [x, z]; }, [0.5, 1.0]);
  tufts(scene, 260, 13, 'gold', r => [STALK.x + (r() - 0.5) * 16, STALK.z + (r() - 0.5) * 9], [0.28, 0.5]);
  tufts(scene, 700, 5, 'dry', r => { const a = r() * Math.PI * 2, d = 7.3 + r() * 3.5, x = Math.cos(a) * d, z = Math.sin(a) * d; return nearZones(x, z) ? null : [x, z]; }, [0.45, 0.85]);
  tufts(scene, 420, 7, 'gold', r => { const x = STALK.x + (r() - 0.5) * 30, z = STALK.z + (r() - 0.5) * 26; return lane(x, z) ? null : [x, z]; }, [0.7, 1.3]);
  tufts(scene, 400, 9, 'green', r => { const x = -150 + r() * 300, side = r() < 0.5 ? -1 : 1, z = CH[0].zc(x) + side * (CH[0].hw + 1.5 + r() * 10); return [x, z]; }, [0.5, 1.0]);
  // keep the sight-line from the east slope up to the crest clear (the pride and the lonely cub stand there)
  const crestView = (x, z) => x > RIDGE.x + 0.8 && x < RIDGE.x + 26 && Math.abs(z - RIDGE.z) < 4.5;
  tufts(scene, 300, 11, 'gold', r => { const x = RIDGE.x + (r() - 0.5) * 40, z = RIDGE.z + (r() - 0.5) * 70; return crestView(x, z) ? null : [x, z]; }, [0.6, 1.2]);
  return {
    scene, rig, refs,
    tick(t) {
      wm.uniforms.time.value = t;
      for (const [i, f] of refs.fire.flames.entries()) { const s = 0.8 + 0.25 * Math.sin(t * (11 + i * 2.3) + i) + 0.12 * Math.sin(t * 23 + i * 3); f.scale.set(1, s, 1); f.position.y = 0.32 + s * 0.16; }
      if (refs.fire.light) refs.fire.light.intensity = 30 + 6 * Math.sin(t * 13) + 4 * Math.sin(t * 29);
    },
  };
}
