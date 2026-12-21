// Indoor sets for the Pickles film: the stamp hall, the FA office, the Brazilian trophy room and the hero stage.
import * as THREE from 'three';
import { rng } from '../../src/cine_kit.js';
import { std, phys, soft, mesh, box, cyl, sph, baseEnv, buildStage } from './envs.js';
import * as B from './build.js';
import * as P from './props.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const plane = (sc, x0, x1, z0, z1, mat, y = 0) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, z1 - z0), mat); m.rotation.x = -Math.PI / 2; m.position.set((x0 + x1) / 2, y, (z0 + z1) / 2); m.receiveShadow = true; sc.add(m); return m; };
const noCast = (o) => { o.traverse(m => { if (m.isMesh) m.castShadow = false; }); return o; };

/** a soft volumetric-looking light cone (additive, fades along its length and at the silhouette) */
export function lightCone({ color = '#ffe2b0', radius = 1.2, height = 7, gain = 0.3 } = {}) {
  const geo = new THREE.ConeGeometry(radius, height, 48, 1, true); geo.translate(0, -height / 2, 0);
  const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: false,
    uniforms: { uColor: { value: new THREE.Color(color) }, uGain: { value: gain }, uH: { value: height } },
    vertexShader: 'varying float vY; varying vec3 vN; varying vec3 vV; uniform float uH; void main(){ vY = -position.y / uH; vN = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position,1.0); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'uniform vec3 uColor; uniform float uGain; varying float vY; varying vec3 vN; varying vec3 vV; void main(){ float e = pow(abs(dot(normalize(vN), normalize(vV))), 1.6); float a = (1.0 - vY) * (1.0 - vY) * e * uGain; gl_FragColor = vec4(uColor * a, a); }' });
  const m = new THREE.Mesh(geo, mat); m.renderOrder = 5; m.frustumCulled = false; m.userData.noInk = true; return m;
}

/** the hero stage: the existing dark studio + a key spot with a visible beam and floating dust */
export function buildStageFx(ctx, S = {}) {
  const env = buildStage(ctx, Object.assign({ sunIntensity: 1.3, fog: '#0c1022', fogDensity: 0.03, skyOver: { zenith: '#05080f', skyUp: '#080c18', skyMid: '#0a0f1c', skyLow: '#0c1220', horizon: '#0c1220', ground: '#07090f', cloudAmt: 0, sunGain: 0, glowWide: 0, glowTight: 0 } }, S)); const sc = env.scene;
  const spot = new THREE.SpotLight('#ffe6c2', 520, 40, 0.34, 0.65, 2); spot.position.set(0, 8.2, 1.2); spot.target.position.set(0, 0.5, 0); spot.castShadow = true; spot.shadow.mapSize.set(2048, 2048); spot.shadow.bias = -0.0004; spot.shadow.normalBias = 0.02; sc.add(spot, spot.target); env.spot = spot;
  env.cone = lightCone({ radius: 2.5, height: 8.2, gain: 0.3 }); env.cone.position.set(0, 8.2, 1.2); env.cone.lookAt(0, 0, 0); env.cone.rotateX(-Math.PI / 2); sc.add(env.cone);
  const kick = new THREE.PointLight('#ffcf8a', 9, 8, 2); kick.position.set(1.3, 0.9, 2.3); sc.add(kick); env.kick = kick;
  const R = rng(3), n = 280, g = new THREE.BufferGeometry(), p = new Float32Array(n * 3), ph = new Float32Array(n * 3); for (let i = 0; i < n; i++) { p[i * 3] = (R() - 0.5) * 4; p[i * 3 + 1] = R() * 6; p[i * 3 + 2] = (R() - 0.5) * 4 + 0.5; ph[i * 3] = R() * 6.28; ph[i * 3 + 1] = R() * 6.28; ph[i * 3 + 2] = 0.4 + R(); }
  g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('ph', new THREE.BufferAttribute(ph, 3)); const uT = { value: 0 }, uS = { value: 900 };
  const dm = new THREE.ShaderMaterial({ uniforms: { uT, uS }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false,
    vertexShader: 'uniform float uT; uniform float uS; attribute vec3 ph; varying float vA; void main(){ vec3 q = position + vec3(sin(uT*0.3*ph.z+ph.x), sin(uT*0.2+ph.y)*0.5, cos(uT*0.27*ph.z+ph.y))*0.4; vec4 mv = modelViewMatrix * vec4(q,1.0); gl_Position = projectionMatrix * mv; gl_PointSize = max(1.0, 0.035 * uS / -mv.z); float r = length(q.xz); vA = (0.4 + 0.6 * sin(uT*1.1*ph.z+ph.x*3.0)*0.5+0.3) * smoothstep(2.3, 0.2, r); }',
    fragmentShader: 'varying float vA; void main(){ float d = length(gl_PointCoord-0.5); float a = smoothstep(0.5,0.05,d); gl_FragColor = vec4(vec3(1.0,0.86,0.62)*3.0*vA, a*vA); }' });
  const dust = new THREE.Points(g, dm); dust.frustumCulled = false; sc.add(dust); env.ticks.push(t => { uT.value = t; uS.value = ctx.H / 2 / Math.tan(THREE.MathUtils.degToRad(15)); }); env.dust = dust;
  return env;
}

// stamp sheets drawn on a canvas: a grid of small perforated rectangles in many colours
export function stampSheet(cols = 9, rows = 7, seed = 1, bg = '#f1ead6') {
  return B.ctex(512, 400, (x, W, H) => {
    const R = rng(seed); x.fillStyle = bg; x.fillRect(0, 0, W, H); const pal = ['#c8202a', '#1f4fa0', '#2e8b4a', '#d9a020', '#7a3a8c', '#e0743a', '#2a8a9c', '#8a5a2a'];
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) { const w = W / cols, h = H / rows, px = c * w + 4, py = r * h + 4; x.fillStyle = '#fbf8ee'; x.fillRect(px, py, w - 8, h - 8); x.fillStyle = pal[Math.floor(R() * pal.length)]; x.fillRect(px + 4, py + 4, w - 16, h - 16); x.fillStyle = 'rgba(255,255,255,0.5)'; x.beginPath(); x.arc(px + w * 0.45, py + h * 0.42, Math.min(w, h) * 0.2, 0, 7); x.fill(); x.fillStyle = '#fbf8ee'; for (let k = 0; k < 8; k++) { x.beginPath(); x.arc(px + 3 + k * (w - 8) / 7, py, 2, 0, 7); x.arc(px + 3 + k * (w - 8) / 7, py + h - 8, 2, 0, 7); x.fill(); } }
  });
}

// =============================================================================================== the stamp hall
export function buildHall(ctx, S = {}) {
  const night = !!S.night;
  const env = baseEnv(ctx, Object.assign({ sky: 'night', skyOver: night ? { zenith: '#04081a', skyUp: '#0a1230', skyMid: '#101a3c', skyLow: '#18244a', horizon: '#202c50' } : { zenith: '#1a2548', skyUp: '#2a3560', skyMid: '#5a4a6a', skyLow: '#b0705a', horizon: '#e8944a' }, sunDir: [0.45, 0.55, 0.55], sunColor: night ? '#9db4ff' : '#ffd0a0', sunIntensity: night ? 0.7 : 1.4, shadow: 14, fog: night ? '#0b1020' : '#241a14', fogDensity: 0.011, envIntensity: night ? 0.32 : 0.55, fillIntensity: 0.05, softboxes: true, focus: [0, 1, -5] }, S));
  const sc = env.scene, W = 9, D0 = -22, D1 = 9, H = 7.2;
  const floorTex = B.ctex(512, 512, (x, w, h) => { const R = rng(4); for (let i = 0; i < 16; i++) for (let j = 0; j < 4; j++) { x.fillStyle = `hsl(25,${38 + R() * 10}%,${22 + R() * 8}%)`; x.fillRect(i * 32 + (j % 2) * 16 - 16, j * 128, 31, 127); } for (let i = 0; i < 4; i++) { x.fillStyle = 'rgba(0,0,0,0.25)'; x.fillRect(0, i * 128, w, 2); } });
  floorTex.repeat.set(7, 8); const floor = plane(sc, -W, W, D0, D1, phys('#ffffff', { map: floorTex, roughness: 0.35, clearcoat: 0.5, clearcoatRoughness: 0.25 }), 0);
  const wallM = soft('#4f6a68', { roughness: 0.85 }, { wrap: 0.3, amount: 0.12 }), trim = soft('#e6dfcf', { roughness: 0.6 });
  const wall = (w, h, d, p) => { const m = box(w, h, d, wallM, p); m.castShadow = false; sc.add(m); return m; };
  wall(0.4, H, D1 - D0, [-W - 0.2, H / 2, (D0 + D1) / 2]); wall(0.4, H, D1 - D0, [W + 0.2, H / 2, (D0 + D1) / 2]); wall(2 * W + 0.8, H, 0.4, [0, H / 2, D0 - 0.2]); wall(2 * W + 0.8, H, 0.4, [0, H / 2, D1 + 0.2]);
  const ceil = box(2 * W, 0.3, D1 - D0, soft('#d9d0bc'), [0, H + 0.15, (D0 + D1) / 2]); ceil.castShadow = false; sc.add(ceil);
  for (const sx of [-1, 1]) { sc.add(box(0.12, 1.3, D1 - D0, trim, [sx * (W - 0.05), 0.65, (D0 + D1) / 2])); sc.add(box(0.14, 0.18, D1 - D0, trim, [sx * (W - 0.05), 4.6, (D0 + D1) / 2])); }
  sc.add(box(2 * W, 1.3, 0.12, trim, [0, 0.65, D0 + 0.05]));
  for (let i = 0; i < 6; i++) sc.add(box(0.5, 0.3, D1 - D0, trim, [-W + 1.7 + i * 3.1, H - 0.1, (D0 + D1) / 2]));
  const sky = night ? ['#1a2650', '#0c1430'] : ['#f0a460', '#3a3a6a'], glowMat = new THREE.MeshBasicMaterial({ map: B.ctex(64, 128, (x, w, h) => { const g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, sky[1]); g.addColorStop(1, sky[0]); x.fillStyle = g; x.fillRect(0, 0, w, h); }), toneMapped: false });
  for (const sx of [-1, 1]) for (let i = 0; i < 4; i++) { const z = D0 + 4 + i * 5.4; const win = new THREE.Mesh(new THREE.PlaneGeometry(2.0, 3.6), glowMat); win.position.set(sx * (W - 0.01), 3.1, z); win.rotation.y = -sx * Math.PI / 2; sc.add(win); for (const [dx, dy, w, h] of [[0, 0, 2.3, 0.14], [0, 3.6, 2.3, 0.14], [-1.08, 1.8, 0.14, 3.7], [1.08, 1.8, 0.14, 3.7], [0, 1.8, 0.07, 3.6]]) { const f = box(0.1, h, w, trim, [sx * (W - 0.04), 1.3 + dy, z + dx]); sc.add(f); } }
  // stamp tables and wall frames
  const wood = soft('#5a3a22', { roughness: 0.5, clearcoat: 0.3 }, { wrap: 0.2 });
  env.tables = []; [[-5.2, -2], [5.2, -2], [-5.2, -8], [5.2, -8], [-5.2, -14], [5.2, -14], [0, -14], [0, -19]].forEach(([x, z], i) => {
    const g = new THREE.Group(); g.position.set(x, 0, z); sc.add(g); g.add(box(3.2, 0.9, 1.3, wood, [0, 0.45, 0]));
    const top = new THREE.Mesh(new THREE.PlaneGeometry(2.9, 1.0), std('#ffffff', { map: stampSheet(9, 5, i + 2), roughness: 0.4 })); top.rotation.x = -Math.PI / 2 + 0.08; top.position.set(0, 0.93, 0); g.add(top);
    g.add(box(3.0, 0.03, 1.1, phys('#cfe6f0', { transparent: true, opacity: 0.14, roughness: 0.03, clearcoat: 1 }), [0, 0.97, 0]).clone()); env.tables.push(g);
  });
  for (let i = 0; i < 4; i++) for (const sx of [-1, 1]) { const fr = new THREE.Group(); fr.position.set(sx * (W - 0.1), 2.6, D0 + 4 + i * 5.4 + 2.7); fr.rotation.y = -sx * Math.PI / 2; sc.add(fr); fr.add(box(2.0, 1.5, 0.08, wood, [0, 0, 0])); const sh = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 1.3), std('#ffffff', { map: stampSheet(8, 5, 20 + i + (sx > 0 ? 9 : 0)) })); sh.position.z = 0.05; fr.add(sh); }
  const ban = new THREE.Mesh(new THREE.PlaneGeometry(9, 1.4), std('#ffffff', { map: B.ctex(1024, 160, (x, w, h) => { x.fillStyle = '#7a1f2a'; x.fillRect(0, 0, w, h); x.fillStyle = '#f0e2b4'; x.fillRect(10, 10, w - 20, h - 20); x.fillStyle = '#7a1f2a'; x.fillRect(16, 16, w - 32, h - 32); x.fillStyle = '#f0e2b4'; x.font = 'bold 84px serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('STAMP EXHIBITION', w / 2, h / 2 + 4); }) })); ban.position.set(0, 5.4, D0 + 0.05); sc.add(ban);
  // chandeliers
  env.chand = []; for (const z of [-3, -10, -17]) { const c = new THREE.Group(); c.position.set(0, H - 1.0, z); sc.add(c); const brass = phys('#c9a050', { metalness: 1, roughness: 0.3 }); c.add(cyl(0.02, 0.02, 1.0, brass, [0, 0.55, 0], 6)); c.add(mesh(new THREE.TorusGeometry(0.7, 0.04, 8, 28), brass, [0, 0, 0], [Math.PI / 2, 0, 0]));
    for (let k = 0; k < 8; k++) { const a = k / 8 * 6.28; c.add(sph(0.075, new THREE.MeshStandardMaterial({ color: '#fff0c8', emissive: '#ffd890', emissiveIntensity: night ? 0.25 : 2.5 }), [Math.cos(a) * 0.7, 0.12, Math.sin(a) * 0.7])); } const pl = new THREE.PointLight('#ffd9a0', night ? 12 : 110, 14, 2); pl.position.set(0, -0.2, 0); c.add(pl); env.chand.push(c); }
  // the central plinth, glass case and trophy, ropes
  env.plinth = new THREE.Group(); env.plinth.position.set(0, 0, -5); sc.add(env.plinth);
  env.case = P.makeCase(0.74, 0.7, 0.74); if (night) { const gm = env.case.userData.glass.material; gm.opacity = 0.06; gm.envMapIntensity = 0.2; } env.plinth.add(env.case); env.trophy = P.makeTrophy(1.15); env.trophy.position.set(0, env.case.userData.floorY, 0); env.plinth.add(env.trophy);
  env.plinth.add(box(1.3, 0.05, 1.3, phys('#7a1f2a', { roughness: 0.9 }), [0, 0.03, 0]));
  const brass = phys('#c9a050', { metalness: 1, roughness: 0.28 }), rope = std('#8a1a22', { roughness: 0.9 }); const posts = [[-0.95, -0.95], [0.95, -0.95], [0.95, 0.95], [-0.95, 0.95]];
  posts.forEach(([x, z], i) => { const g = new THREE.Group(); g.position.set(x, 0, z); env.plinth.add(g); g.add(cyl(0.2, 0.22, 0.05, brass, [0, 0.025, 0], 20), cyl(0.04, 0.04, 0.95, brass, [0, 0.5, 0], 10), sph(0.07, brass, [0, 1.0, 0])); const [x2, z2] = posts[(i + 1) % 4]; const a = V(x, 0.95, z), b = V(x2, 0.95, z2), m = a.clone().lerp(b, 0.5); m.y -= 0.14; env.plinth.add(mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([a, m, b]), 12, 0.022, 6), rope)); });
  const sp = new THREE.SpotLight(night ? '#cfe0ff' : '#ffe2b8', night ? 40 : 520, 30, 0.42, 0.6, 2); sp.position.set(0.5, H - 0.6, -2.8); sp.target.position.set(0, 1.0, -5); sp.castShadow = true; sp.shadow.mapSize.set(2048, 2048); sp.shadow.bias = -0.0004; sc.add(sp, sp.target); env.spot = sp;
  env.cone = lightCone({ color: night ? '#9db8ff' : '#ffe2b8', radius: 1.7, height: 6.7, gain: night ? 0.05 : 0.22 }); env.cone.position.copy(sp.position); env.cone.lookAt(0, 0, -5); env.cone.rotateX(-Math.PI / 2); sc.add(env.cone);
  return env;
}

// =============================================================================================== the FA office
export function ransomLetter(w = 0.42, h = 0.3) {
  return P.makePaper(w, h, (x, W, H) => {
    const R = rng(12), words = 'WE HAVE THE CUP'.split(''), fonts = ['serif', 'sans-serif', 'monospace', 'Impact'], bgs = ['#f3ead8', '#1c1c1c', '#c8202a', '#e8d460', '#2a5ca8'];
    let px = 28, py = 64; x.textBaseline = 'middle';
    words.forEach((ch) => { if (ch === ' ') { px += 30; return; } const s = 54 + R() * 22, bg = bgs[Math.floor(R() * bgs.length)]; x.fillStyle = bg; x.fillRect(px - 4, py - s * 0.6 + (R() - 0.5) * 8, s * 0.75 + 8, s * 1.1); x.fillStyle = bg === '#1c1c1c' || bg === '#c8202a' || bg === '#2a5ca8' ? '#f4f0e0' : '#111'; x.font = `bold ${s}px ${fonts[Math.floor(R() * 4)]}`; x.textAlign = 'left'; x.fillText(ch, px, py + (R() - 0.5) * 6); px += s * 0.75 + 12; if (px > W - 70) { px = 28; py += 96; } });
    px = 40; py = 262; '\u00a315,000'.split('').forEach((ch) => { const s = 64 + R() * 18, bg = bgs[Math.floor(R() * bgs.length)]; x.fillStyle = bg; x.fillRect(px - 4, py - s * 0.6, s * 0.7 + 8, s * 1.1); x.fillStyle = bg === '#1c1c1c' || bg === '#c8202a' || bg === '#2a5ca8' ? '#f4f0e0' : '#111'; x.font = `bold ${s}px ${fonts[Math.floor(R() * 4)]}`; x.fillText(ch, px, py); px += s * 0.7 + 10; });
  }, { px: 640, tint: '#efe6cf' });
}
export function buildOffice(ctx, S = {}) {
  const env = baseEnv(ctx, Object.assign({ sky: 'golden', sunDir: [0.32, 0.2, -0.92], sunColor: '#ffbf70', sunIntensity: 6.5, shadow: 9, shadowMap: 2048, fog: '#d9a060', fogDensity: 0.0052, envIntensity: 0.5, fillColor: '#ffd2a0', fillIntensity: 0.22, softboxes: true, focus: [0, 1, -3] }, S));
  const sc = env.scene, X = 4.2, Z0 = -6, Z1 = 3, H = 3.4;
  const rug = B.ctex(512, 512, (x, w, h) => { x.fillStyle = '#7a1f28'; x.fillRect(0, 0, w, h); x.strokeStyle = '#d9b868'; x.lineWidth = 10; x.strokeRect(24, 24, w - 48, h - 48); x.lineWidth = 4; x.strokeRect(54, 54, w - 108, h - 108); x.fillStyle = '#2a3a5a'; x.beginPath(); x.ellipse(w / 2, h / 2, 150, 110, 0, 0, 7); x.fill(); x.strokeStyle = '#d9b868'; x.lineWidth = 6; x.stroke(); const R = rng(2); for (let i = 0; i < 2500; i++) { x.fillStyle = `rgba(255,255,255,${R() * 0.05})`; x.fillRect(R() * w, R() * h, 3, 3); } });
  const floorTex = B.ctex(512, 512, (x, w, h) => { const R = rng(7); for (let i = 0; i < 12; i++) for (let j = 0; j < 4; j++) { x.fillStyle = `hsl(28,${40 + R() * 8}%,${24 + R() * 8}%)`; x.fillRect(i * 43 + (j % 2) * 21 - 21, j * 128, 42, 127); } });
  floorTex.repeat.set(3.2, 2.6); plane(sc, -X, X, Z0, Z1, phys('#ffffff', { map: floorTex, roughness: 0.4, clearcoat: 0.4 }), 0); plane(sc, -2.4, 2.4, -3.6, 1.2, std('#ffffff', { map: rug, roughness: 0.95 }), 0.012);
  const panel = soft('#5a3a26', { roughness: 0.55, clearcoat: 0.25 }, { wrap: 0.3, amount: 0.15 }), paper = soft('#b9a77c', { roughness: 0.9 }, { wrap: 0.3 });
  sc.add(box(0.2, H, Z1 - Z0, panel, [-X - 0.1, H / 2, (Z0 + Z1) / 2])); sc.add(box(0.2, H, Z1 - Z0, panel, [X + 0.1, H / 2, (Z0 + Z1) / 2])); sc.add(box(2 * X, H, 0.2, panel, [0, H / 2, Z1 + 0.1]));
  const ceil = box(2 * X, 0.2, Z1 - Z0, soft('#e6dcc6'), [0, H + 0.1, (Z0 + Z1) / 2]); sc.add(ceil);
  for (const sx of [-1, 1]) sc.add(box(0.06, 1.0, Z1 - Z0, soft('#3d2616'), [sx * (X - 0.02), 0.5, (Z0 + Z1) / 2]));
  // back wall with a real window opening so the low sun makes a window-shaped patch on the floor
  const wx0 = -1.7, wx1 = 1.7, wy0 = 0.95, wy1 = 2.85;
  sc.add(box(X + wx0, H, 0.24, paper, [(-X + wx0) / 2, H / 2, Z0 - 0.12])); sc.add(box(X - wx1, H, 0.24, paper, [(X + wx1) / 2, H / 2, Z0 - 0.12]));
  sc.add(box(wx1 - wx0, wy0, 0.24, paper, [0, wy0 / 2, Z0 - 0.12])); sc.add(box(wx1 - wx0, H - wy1, 0.24, paper, [0, (H + wy1) / 2, Z0 - 0.12]));
  const fr = std('#f1ebdb', { roughness: 0.5 }); sc.add(box(wx1 - wx0 + 0.2, 0.1, 0.3, fr, [0, wy0 - 0.02, Z0 - 0.12]), box(wx1 - wx0 + 0.2, 0.1, 0.3, fr, [0, wy1 + 0.02, Z0 - 0.12]), box(0.08, wy1 - wy0, 0.3, fr, [wx0, (wy0 + wy1) / 2, Z0 - 0.12]), box(0.08, wy1 - wy0, 0.3, fr, [wx1, (wy0 + wy1) / 2, Z0 - 0.12]), box(0.05, wy1 - wy0, 0.3, fr, [0, (wy0 + wy1) / 2, Z0 - 0.12]), box(wx1 - wx0, 0.05, 0.3, fr, [0, (wy0 + wy1) / 2, Z0 - 0.12]));
  const gl = new THREE.Mesh(new THREE.PlaneGeometry(wx1 - wx0, wy1 - wy0), phys('#cfe6f0', { transparent: true, opacity: 0.06, roughness: 0.02, clearcoat: 1 })); gl.position.set(0, (wy0 + wy1) / 2, Z0 - 0.02); gl.material.depthWrite = false; sc.add(gl);
  const bb = B.makeBigBen(1); bb.position.set(-17, 0, Z0 - 120); sc.add(bb); const pl = B.makeParliament(110); pl.position.set(-77, 0, Z0 - 120); sc.add(pl);
  for (const [x, w, h] of [[22, 20, 9], [44, 24, 13], [66, 20, 8], [12, 14, 6], [88, 30, 16]]) sc.add(box(w, h, 16, soft('#6f5f58'), [x, h / 2, Z0 - 85]));
  // the desk
  const mah = phys('#6a3420', { roughness: 0.32, clearcoat: 0.6, clearcoatRoughness: 0.2 });
  env.desk = new THREE.Group(); env.desk.position.set(0, 0, -3.5); sc.add(env.desk); const dk = env.desk;
  dk.add(box(2.3, 0.07, 1.05, mah, [0, 0.76, 0]), box(0.08, 0.72, 0.95, mah, [-1.08, 0.36, 0]), box(0.08, 0.72, 0.95, mah, [1.08, 0.36, 0]), box(2.1, 0.6, 0.05, mah, [0, 0.4, -0.45]));
  for (const sx of [-1, 1]) for (let i = 0; i < 3; i++) { dk.add(box(0.62, 0.17, 0.04, mah, [sx * 0.72, 0.62 - i * 0.2, 0.5])); dk.add(sph(0.025, phys('#c9a050', { metalness: 1, roughness: 0.3 }), [sx * 0.72, 0.62 - i * 0.2, 0.53])); }
  dk.add(box(2.1, 0.01, 0.9, soft('#244a34', { roughness: 0.9 }), [0, 0.8, 0.02]));
  const lampG = new THREE.Group(); lampG.position.set(-0.8, 0.8, -0.15); dk.add(lampG); const brs = phys('#c9a050', { metalness: 1, roughness: 0.3 });
  lampG.add(cyl(0.12, 0.14, 0.04, brs, [0, 0.02, 0], 20), cyl(0.018, 0.018, 0.34, brs, [0, 0.2, 0], 8)); lampG.add(mesh(new THREE.SphereGeometry(0.17, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), phys('#1f6a42', { roughness: 0.25, clearcoat: 0.8, side: THREE.DoubleSide }), [0, 0.4, 0.0], [0.2, 0, 0], [1, 0.62, 1]));
  lampG.add(sph(0.05, new THREE.MeshStandardMaterial({ color: '#fff0c0', emissive: '#ffc870', emissiveIntensity: 3 }), [0, 0.38, 0])); const dl = new THREE.PointLight('#ffc878', 20, 4.5, 2); dl.position.set(-0.8, 1.15, -3.5); sc.add(dl); env.deskLamp = dl;
  const ph = new THREE.Group(); ph.position.set(0.6, 0.8, -0.1); dk.add(ph); ph.add(B.rbox(0.22, 0.09, 0.2, 0.03, std('#161618', { roughness: 0.3 }), [0, 0.045, 0]), cyl(0.07, 0.07, 0.02, std('#d8d8d8', { roughness: 0.3, metalness: 0.8 }), [0, 0.095, 0.0], 24)); const hs = mesh(new THREE.CapsuleGeometry(0.022, 0.2, 4, 10), std('#161618', { roughness: 0.3 }), [0, 0.12, 0.0], [0, 0, Math.PI / 2]); ph.add(hs); env.phone = ph;
  const chair = new THREE.Group(); chair.position.set(0, 0, -4.3); sc.add(chair); const leather = soft('#3a2418', { roughness: 0.5, clearcoat: 0.3 }, { wrap: 0.3 }); chair.add(B.rbox(0.62, 0.12, 0.6, 0.05, leather, [0, 0.52, 0]), B.rbox(0.62, 0.8, 0.12, 0.05, leather, [0, 0.98, -0.28]), cyl(0.04, 0.04, 0.5, brs, [0, 0.26, 0], 10), cyl(0.3, 0.3, 0.04, brs, [0, 0.03, 0], 5)); env.chair = chair;
  for (const z of [-1.4, -2.4]) { const c = new THREE.Group(); c.position.set(z === -1.4 ? -0.7 : 0.7, 0, z + 0.5); c.rotation.y = Math.PI; sc.add(c); c.add(B.rbox(0.55, 0.1, 0.5, 0.04, leather, [0, 0.46, 0]), B.rbox(0.55, 0.6, 0.1, 0.04, leather, [0, 0.8, -0.22]), box(0.05, 0.46, 0.05, mah, [-0.24, 0.23, 0.2]), box(0.05, 0.46, 0.05, mah, [0.24, 0.23, 0.2]), box(0.05, 0.46, 0.05, mah, [-0.24, 0.23, -0.2]), box(0.05, 0.46, 0.05, mah, [0.24, 0.23, -0.2])); }
  // bookshelf + filing cabinets + clock + pictures
  const bs = new THREE.Group(); bs.position.set(-X + 0.25, 0, -1.2); sc.add(bs); bs.add(box(0.45, 2.4, 2.4, mah, [0, 1.2, 0])); const Rb = rng(5); for (let s = 0; s < 5; s++) { let z = -1.1; while (z < 1.05) { const w = 0.05 + Rb() * 0.05, h = 0.28 + Rb() * 0.12; bs.add(box(0.3, h, w, std(`hsl(${Math.floor(Rb() * 360)},${35 + Rb() * 30}%,${28 + Rb() * 18}%)`, { roughness: 0.7 }), [0.06, 0.28 + s * 0.44 + h / 2 - 0.12, z + w / 2])); z += w + 0.004; } }
  for (let i = 0; i < 2; i++) { const f = new THREE.Group(); f.position.set(X - 0.4, 0, -4.8 + i * 0.7); sc.add(f); f.add(box(0.6, 1.3, 0.6, phys('#5e6a66', { roughness: 0.4, metalness: 0.5 }), [0, 0.65, 0])); for (let d = 0; d < 3; d++) { f.add(box(0.02, 0.3, 0.5, phys('#a6b0aa', { roughness: 0.35, metalness: 0.6 }), [-0.31, 0.28 + d * 0.42, 0])); f.add(box(0.02, 0.04, 0.16, brs, [-0.33, 0.3 + d * 0.42, 0])); } }
  const clock = new THREE.Group(); clock.position.set(X - 0.06, 2.4, -2.6); clock.rotation.y = -Math.PI / 2; sc.add(clock); clock.add(cyl(0.3, 0.3, 0.05, brs, [0, 0, 0], 28, [Math.PI / 2, 0, 0]), cyl(0.26, 0.26, 0.06, std('#f4eedd'), [0, 0, 0.01], 28, [Math.PI / 2, 0, 0])); const hh = box(0.02, 0.16, 0.01, std('#111'), [0, 0.07, 0.05]); clock.add(hh); const mh = box(0.015, 0.22, 0.01, std('#111'), [0.07, 0.07, 0.056], [0, 0, -1.0]); clock.add(mh); env.clockHands = [hh, mh];
  for (let i = 0; i < 3; i++) { const fr2 = new THREE.Group(); fr2.position.set(-X + 0.05 + 0.0, 2.2 - (i % 2) * 0.55, -3.8 + i * 0.85); fr2.rotation.y = Math.PI / 2; sc.add(fr2); fr2.add(box(0.6, 0.45, 0.04, mah)); const pic = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 0.35), std(['#c8d4c0', '#d8c8a8', '#bcc8d8'][i])); pic.position.z = 0.025; fr2.add(pic); }
  return env;
}

// =============================================================================================== trophy room (Rio)
export function brazilFlag(w = 1.5) { const h = w * 0.7; const t = B.ctex(256, 180, (x, W, H) => { x.fillStyle = '#1a8a3a'; x.fillRect(0, 0, W, H); x.fillStyle = '#f5d300'; x.beginPath(); x.moveTo(W / 2, 14); x.lineTo(W - 18, H / 2); x.lineTo(W / 2, H - 14); x.lineTo(18, H / 2); x.fill(); x.fillStyle = '#1f4fb0'; x.beginPath(); x.arc(W / 2, H / 2, 40, 0, 7); x.fill(); x.fillStyle = '#f4f4f4'; x.fillRect(W / 2 - 38, H / 2 - 5, 76, 8); }); const f = new THREE.Mesh(new THREE.PlaneGeometry(w, h, 10, 6), soft('#ffffff', { map: t, side: THREE.DoubleSide, roughness: 0.85 }, { wrap: 0.4 })); f.userData.wave = (tt) => { const p = f.geometry.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i); p.setZ(i, Math.sin(x * 3 - tt * 2.2) * 0.04 * (x / w + 0.5)); } p.needsUpdate = true; f.geometry.computeVertexNormals(); }; f.castShadow = true; return f; }
export function buildCabinetRoom(ctx, S = {}) {
  const night = !!S.night;
  const env = baseEnv(ctx, Object.assign({ sky: night ? 'night' : 'golden', sunDir: night ? [-0.55, 0.45, -0.7] : [0.55, 0.3, -0.75], sunColor: night ? '#8fa8ff' : '#ffc07a', sunIntensity: night ? 1.1 : 3.4, shadow: 9, shadowMap: 2048, fog: night ? '#0a0f1c' : '#d2a778', fogDensity: night ? 0.012 : 0.004, envIntensity: night ? 0.28 : 0.55, fillColor: '#ffd2a0', fillIntensity: night ? 0.02 : 0.2, softboxes: true, focus: [0, 1, -3] }, S));
  const sc = env.scene, X = 4.5, Z0 = -6.5, Z1 = 3, H = 3.4;
  plane(sc, -X, X, Z0, Z1, phys('#1f4a30', { roughness: 0.95 }), 0); const tile = B.ctex(256, 256, (x, w, h) => { x.fillStyle = '#d9d2c2'; x.fillRect(0, 0, w, h); x.fillStyle = '#b8b0a0'; x.fillRect(0, 0, 128, 128); x.fillRect(128, 128, 128, 128); }); tile.repeat.set(8, 6);
  const wall = soft('#b09468', { roughness: 0.85 }, { wrap: 0.3, amount: 0.12 }), wood = soft('#7a4a2a', { roughness: 0.45, clearcoat: 0.35 }, { wrap: 0.3 });
  sc.add(box(0.2, H, Z1 - Z0, wall, [-X - 0.1, H / 2, (Z0 + Z1) / 2]), box(2 * X, H, 0.2, wall, [0, H / 2, Z1 + 0.1]), box(2 * X, 0.2, Z1 - Z0, soft('#efe6d0'), [0, H + 0.1, (Z0 + Z1) / 2]), box(2 * X, H, 0.24, wall, [0, H / 2, Z0 - 0.12]));
  const wy0 = 0.9, wy1 = 2.8, wz0 = -4.6, wz1 = -1.8;                                   // right wall with a window
  sc.add(box(0.24, H, wz0 - Z0 + 0, wall, [X + 0.12, H / 2, (Z0 + wz0) / 2]), box(0.24, H, Z1 - wz1, wall, [X + 0.12, H / 2, (wz1 + Z1) / 2]), box(0.24, wy0, wz1 - wz0, wall, [X + 0.12, wy0 / 2, (wz0 + wz1) / 2]), box(0.24, H - wy1, wz1 - wz0, wall, [X + 0.12, (H + wy1) / 2, (wz0 + wz1) / 2]));
  const fr = std('#f1ebdb'); sc.add(box(0.3, 0.08, wz1 - wz0 + 0.16, fr, [X + 0.1, wy0, (wz0 + wz1) / 2]), box(0.3, 0.08, wz1 - wz0 + 0.16, fr, [X + 0.1, wy1, (wz0 + wz1) / 2]), box(0.3, wy1 - wy0, 0.06, fr, [X + 0.1, (wy0 + wy1) / 2, wz0]), box(0.3, wy1 - wy0, 0.06, fr, [X + 0.1, (wy0 + wy1) / 2, wz1]));
  const hp = new THREE.Mesh(new THREE.PlaneGeometry(wz1 - wz0, wy1 - wy0), new THREE.MeshBasicMaterial({ color: night ? '#10183a' : '#ffd9a0', transparent: true, opacity: night ? 0.0 : 0.0 })); hp.visible = false; sc.add(hp);
  sc.add(box(2 * X, 1.0, 0.06, wood, [0, 0.5, Z0 + 0.03])); sc.add(box(0.06, 1.0, Z1 - Z0, wood, [-X + 0.03, 0.5, (Z0 + Z1) / 2]));
  // the cabinet
  const cab = new THREE.Group(); cab.position.set(0, 0, -5.4); sc.add(cab); env.cab = cab;
  cab.add(box(2.6, 0.9, 0.9, wood, [0, 0.45, 0]), box(2.7, 0.08, 1.0, phys('#a8783c', { roughness: 0.35, clearcoat: 0.4 }), [0, 0.94, 0]));
  const glassM = phys('#cfe6f0', { roughness: 0.03, transparent: true, opacity: 0.05, clearcoat: 0.6, envMapIntensity: 0.5, side: THREE.DoubleSide }); glassM.depthWrite = false;
  const frontG = new THREE.Mesh(new THREE.PlaneGeometry(2.5, 1.6), glassM); frontG.position.set(0, 1.78, 0.4); cab.add(frontG); env.frontGlass = frontG;
  for (const [x, w, d, y, z] of [[-1.25, 0.06, 0.8, 1.78, 0], [1.25, 0.06, 0.8, 1.78, 0]]) cab.add(box(w, 1.6, d, glassM.clone(), [x, y, z])); cab.add(box(2.6, 0.06, 0.9, glassM.clone(), [0, 2.6, 0]), box(2.6, 1.7, 0.04, soft('#2a2218'), [0, 1.78, -0.42]));
  for (const x of [-1.25, 1.25]) cab.add(box(0.05, 1.7, 0.05, wood, [x, 1.78, 0.4]));
  const velvet = soft('#7a1a2a', { roughness: 1, sheen: 1 }, { wrap: 0.4 }); cab.add(cyl(0.34, 0.38, 0.14, velvet, [0, 1.05, 0.0], 24));
  env.trophy = P.makeTrophy(1.45); env.trophy.position.set(0, 1.12, 0); cab.add(env.trophy);
  for (const [x, s] of [[-0.8, 0.5], [0.85, 0.55], [-0.4, 0.4]]) { const c = P.makeTrophy(s); c.position.set(x, 1.0, 0.1); c.children.forEach(ch => { if (ch.material && ch.material.color) ch.material = ch.material.clone(); }); cab.add(c); c.visible = c.userData.vis = x !== -0.4; (env.smallTr ||= []).push(c); }
  const f1 = brazilFlag(1.5); f1.position.set(-X + 0.9, 2.2, -2.3); f1.rotation.y = Math.PI / 2 - 0.2; sc.add(f1); sc.add(cyl(0.025, 0.025, 2.6, phys('#c9a050', { metalness: 1, roughness: 0.3 }), [-X + 0.9, 1.3, -2.3 - 0.0], 8)); env.flag = f1; env.ticks.push(t => f1.userData.wave(t));
  for (let i = 0; i < 4; i++) { const f = new THREE.Group(); f.position.set(-X + 0.04, 2.0 + (i % 2) * 0.1, -5.6 + i * 0.1 - 0.0); f.rotation.y = Math.PI / 2; } 
  for (let i = 0; i < 3; i++) { const p = new THREE.Group(); p.position.set(-2.2 + i * 2.2, 2.4, Z0 + 0.03); sc.add(p); p.add(box(1.1, 0.8, 0.05, wood), (() => { const m = new THREE.Mesh(new THREE.PlaneGeometry(0.98, 0.68), std(['#e8d8a0', '#c8d8c0', '#e0c8b0'][i])); m.position.z = 0.03; return m; })()); }
  env.light = new THREE.PointLight(night ? '#9db4ff' : '#ffe2b8', night ? 6 : 90, 12, 2); env.light.position.set(0, 3.0, -2); sc.add(env.light);
  env.cabLight = new THREE.SpotLight(night ? '#ffffff' : '#ffeccc', night ? 0 : 60, 8, 0.6, 0.7, 2); env.cabLight.position.set(0, 3.2, -3.4); env.cabLight.target.position.set(0, 1.3, -5.4); sc.add(env.cabLight, env.cabLight.target);
  env.flash = new THREE.SpotLight('#fff5dc', 0, 20, 0.28, 0.5, 1.6); env.flash.castShadow = true; env.flash.shadow.mapSize.set(1024, 1024); env.flash.shadow.bias = -0.0005; sc.add(env.flash, env.flash.target);
  return env;
}
