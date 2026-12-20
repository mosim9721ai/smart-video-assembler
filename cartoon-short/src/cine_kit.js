// Building blocks for the cinematic renderer (src/cine.js): noise and procedural textures, an HDR sky,
// a sun + image-based light rig, terrain, wind-blown grass, trees, dust and a soft "wrap" shading patch.
// All of it is a pure function of the seed and of time, like every other shot in the engine.
import * as THREE from 'three';

// ------------------------------------------------------------------ random + noise
export function rng(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const hash2 = (x, y, s = 0) => { let h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263) + Math.imul(s | 0, 2147483647); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const sm = t => t * t * (3 - 2 * t);
// value noise; `period` makes it tile
export function vnoise(x, y, s = 0, period = 0) {
  const xi = Math.floor(x), yi = Math.floor(y), fx = sm(x - xi), fy = sm(y - yi);
  const w = (a) => period ? ((a % period) + period) % period : a;
  const a = hash2(w(xi), w(yi), s), b = hash2(w(xi + 1), w(yi), s), c = hash2(w(xi), w(yi + 1), s), d = hash2(w(xi + 1), w(yi + 1), s);
  return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
}
export function fbm(x, y, oct = 5, s = 0, period = 0) {
  let v = 0, amp = 0.5, f = 1, n = 0;
  for (let i = 0; i < oct; i++) { v += amp * vnoise(x * f, y * f, s + i * 17, period ? period * f : 0); n += amp; amp *= 0.5; f *= 2; }
  return v / n;
}

// tileable colour noise as a canvas: ramp(t) -> [r,g,b] in 0..255, plus a second octave set for fine detail
export function noiseTexture(size, { seed = 1, scale = 6, oct = 6, ramp, fine = 0.25, srgb = true, repeat = 1 } = {}) {
  const c = document.createElement('canvas'); c.width = c.height = size;
  const ctx = c.getContext('2d'), img = ctx.createImageData(size, size);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const u = x / size * scale, v = y / size * scale;
    let n = fbm(u, v, oct, seed, scale);
    n = n * (1 - fine) + fbm(u * 6, v * 6, 3, seed + 9, scale * 6) * fine;
    const col = ramp(n), i = (y * size + x) * 4;
    img.data[i] = col[0]; img.data[i + 1] = col[1]; img.data[i + 2] = col[2]; img.data[i + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(repeat, repeat); t.anisotropy = 8;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
const lerp3 = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
export const rampOf = (stops) => (n) => {        // stops: [[t, [r,g,b]], ...]
  n = Math.min(1, Math.max(0, n));
  for (let i = 0; i < stops.length - 1; i++) if (n <= stops[i + 1][0]) return lerp3(stops[i][1], stops[i + 1][1], (n - stops[i][0]) / (stops[i + 1][0] - stops[i][0]));
  return stops[stops.length - 1][1];
};

// ------------------------------------------------------------------ sky: a gradient, sun and clouds in one shader
const SKY_FS = /* glsl */`
precision highp float;
in vec3 vDir; out vec4 outColor;
uniform vec3 sunDir; uniform vec3 zenith; uniform vec3 horizon; uniform vec3 skyLow; uniform vec3 skyMid; uniform vec3 skyUp; uniform vec3 ground; uniform vec3 sunColor;
uniform vec3 cloudLit; uniform vec3 cloudShade; uniform float cloudAmt; uniform float cloudScale; uniform float time;
uniform float sunGain; uniform float sunSize; uniform float glowWide; uniform float glowTight; uniform float disc; uniform float skyGain;
float h12(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h12(i), h12(i + vec2(1,0)), f.x), mix(h12(i + vec2(0,1)), h12(i + vec2(1,1)), f.x), f.y); }
float fbm(vec2 p){ float v = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { v += a * vn(p); p = p * 2.03 + 11.7; a *= 0.5; } return v / 0.96875; }
void main(){
  vec3 d = normalize(vDir);
  float h = d.y;
  vec3 col = mix(horizon, skyLow, smoothstep(0.0, 0.10, h));
  col = mix(col, skyMid, smoothstep(0.06, 0.30, h));
  col = mix(col, skyUp, smoothstep(0.25, 0.62, h));
  col = mix(col, zenith, smoothstep(0.55, 1.0, h));
  float sd = max(dot(d, sunDir), 0.0);
  col += sunColor * (pow(sd, 6.0) * glowWide + pow(sd, 120.0) * glowTight);
  if (h > 0.0) {
    vec2 uv = d.xz / (h * 0.9 + 0.1) * cloudScale + vec2(time * 0.006, 0.0);
    float c = fbm(uv);
    float cov = smoothstep(1.0 - cloudAmt, 1.0 - cloudAmt + 0.3, c) * smoothstep(0.0, 0.14, h);
    float c2 = fbm(uv + sunDir.xz * 0.12);
    float lit = clamp(0.5 + (c - c2) * 5.0, 0.0, 1.0);
    vec3 cc = mix(cloudShade, cloudLit, lit) + sunColor * pow(sd, 10.0) * 0.5 * lit;
    col = mix(col, cc, cov * 0.92);
  }
  col = mix(col, ground, smoothstep(0.0, -0.06, h));
  col += sunColor * smoothstep(cos(sunSize * 1.35), cos(sunSize), sd) * sunGain * disc;
  outColor = vec4(col * skyGain, 1.0);
}`;
const SKY_VS_QUAD = /* glsl */`out vec3 vDir; uniform mat4 invProj; uniform mat4 camWorld;
void main(){ vec4 p = invProj * vec4(position.xy, 1.0, 1.0); vDir = mat3(camWorld) * (p.xyz / p.w); gl_Position = vec4(position.xy, 1.0, 1.0); }`;
const SKY_VS_DOME = /* glsl */`out vec3 vDir; void main(){ vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;

export const SKY_PRESETS = {
  golden: { zenith: '#2c5a9a', skyUp: '#5f93cf', skyMid: '#a9c9d2', skyLow: '#ffd08c', horizon: '#ffa64d', ground: '#a8742f', sunColor: '#ffb55c', cloudLit: '#ffe2b0', cloudShade: '#6f78a6', cloudAmt: 0.5, cloudScale: 1.6, sunGain: 60, sunSize: 0.045, glowWide: 0.45, glowTight: 1.6, skyGain: 1.0 },
  day: { zenith: '#2c6fd0', horizon: '#bcd8f5', ground: '#7a7466', sunColor: '#fff0d8', cloudLit: '#ffffff', cloudShade: '#9fb0c8', cloudAmt: 0.45, cloudScale: 1.8, sunGain: 80, sunSize: 0.03, glowWide: 0.25, glowTight: 1.0, skyGain: 1.0 },
  dusk: { zenith: '#28305f', horizon: '#e0708a', ground: '#3d2a3c', sunColor: '#ff8f6a', cloudLit: '#ffb79a', cloudShade: '#4c3a66', cloudAmt: 0.5, cloudScale: 1.5, sunGain: 40, sunSize: 0.05, glowWide: 0.5, glowTight: 1.5, skyGain: 0.9 },
  night: { zenith: '#050b1e', horizon: '#16264a', ground: '#0b0f1a', sunColor: '#8aa4ff', cloudLit: '#3b4f86', cloudShade: '#0f1830', cloudAmt: 0.3, cloudScale: 1.6, sunGain: 6, sunSize: 0.03, glowWide: 0.3, glowTight: 0.6, skyGain: 0.8 },
};

export function makeSky(preset = 'golden', over = {}, sunDir = new THREE.Vector3(0.45, 0.14, -0.88)) {
  const P = Object.assign({}, SKY_PRESETS[preset], over);
  const mixc = (a, b, t) => '#' + new THREE.Color(a).lerp(new THREE.Color(b), t).getHexString();
  P.skyLow = P.skyLow || P.horizon; P.skyMid = P.skyMid || mixc(P.horizon, P.zenith, 0.4); P.skyUp = P.skyUp || mixc(P.horizon, P.zenith, 0.75);
  const uni = (disc) => ({
    sunDir: { value: sunDir.clone().normalize() }, zenith: { value: new THREE.Color(P.zenith) }, horizon: { value: new THREE.Color(P.horizon) }, skyLow: { value: new THREE.Color(P.skyLow) }, skyMid: { value: new THREE.Color(P.skyMid) }, skyUp: { value: new THREE.Color(P.skyUp) }, ground: { value: new THREE.Color(P.ground) },
    sunColor: { value: new THREE.Color(P.sunColor) }, cloudLit: { value: new THREE.Color(P.cloudLit) }, cloudShade: { value: new THREE.Color(P.cloudShade) },
    cloudAmt: { value: P.cloudAmt }, cloudScale: { value: P.cloudScale }, time: { value: 0 }, sunGain: { value: P.sunGain }, sunSize: { value: P.sunSize },
    glowWide: { value: P.glowWide }, glowTight: { value: P.glowTight }, disc: { value: disc }, skyGain: { value: P.skyGain },
    invProj: { value: new THREE.Matrix4() }, camWorld: { value: new THREE.Matrix4() },
  });
  const quadMat = new THREE.ShaderMaterial({ vertexShader: SKY_VS_QUAD, fragmentShader: SKY_FS, uniforms: uni(1), glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), quadMat); quad.frustumCulled = false; quad.renderOrder = -1000;
  const dirNorm = sunDir.clone().normalize();
  return {
    quad, params: P, sunDir: dirNorm, uniforms: quadMat.uniforms,
    update(camera, t) { quadMat.uniforms.invProj.value.copy(camera.projectionMatrix).invert(); quadMat.uniforms.camWorld.value.copy(camera.matrixWorld); quadMat.uniforms.time.value = t; },
    // the sky as a lighting environment (no sun disc: the sun is a DirectionalLight)
    environment(renderer, extras = null) {          // extras(scene): add emissive panels (softboxes) so metals have something to reflect
      const sc = new THREE.Scene();
      const mat = new THREE.ShaderMaterial({ vertexShader: SKY_VS_DOME, fragmentShader: SKY_FS, uniforms: uni(0), glslVersion: THREE.GLSL3, side: THREE.BackSide, depthWrite: false });
      mat.uniforms.glowTight.value = 0.25;
      sc.add(new THREE.Mesh(new THREE.SphereGeometry(50, 48, 24), mat));
      if (extras) extras(sc);
      const pm = new THREE.PMREMGenerator(renderer);
      const rt = pm.fromScene(sc, 0, 0.1, 100); pm.dispose();
      return rt.texture;
    },
  };
}

// ------------------------------------------------------------------ soft "wrap" lighting for skin, clay and cloth
// Light wraps a little past the terminator and the edge warms up, like light scattering under the surface.
export function softShade(mat, { wrap = 0.35, tint = [1.0, 0.42, 0.28], amount = 0.5 } = {}) {
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uWrap = { value: wrap };
    sh.uniforms.uSssTint = { value: new THREE.Vector3(...tint) };
    sh.uniforms.uSssAmt = { value: amount };
    sh.fragmentShader = 'uniform float uWrap; uniform vec3 uSssTint; uniform float uSssAmt;\n' + sh.fragmentShader.replace('#include <lights_physical_pars_fragment>',
      THREE.ShaderChunk.lights_physical_pars_fragment.replace(
        'float dotNL = saturate( dot( geometryNormal, directLight.direction ) );\n\tvec3 irradiance = dotNL * directLight.color;',
        'float rawNL = dot( geometryNormal, directLight.direction );\n\tfloat dotNL = saturate( rawNL );\n\tfloat wrapNL = saturate( ( rawNL + uWrap ) / ( 1.0 + uWrap ) );\n\tvec3 irradiance = dotNL * directLight.color;\n\treflectedLight.directDiffuse += ( wrapNL - dotNL ) * directLight.color * mix( vec3( 1.0 ), uSssTint, uSssAmt ) * material.diffuseColor * RECIPROCAL_PI;'));
  };
  mat.customProgramCacheKey = () => 'soft' + wrap + tint.join(',') + amount;
  return mat;
}

// ------------------------------------------------------------------ terrain
export function makeTerrain({ size = 320, seg = 240, heightAt, texture, palette, bumpScale = 1.5 }) {
  const g = new THREE.PlaneGeometry(size, size, seg, seg); g.rotateX(-Math.PI / 2);
  const pos = g.attributes.position, col = new Float32Array(pos.count * 3), c = new THREE.Color(), a = new THREE.Color(), b = new THREE.Color(), d = new THREE.Color();
  a.set(palette.dry); b.set(palette.green); d.set(palette.earth);
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), z = pos.getZ(i);
    pos.setY(i, heightAt(x, z));
    const n = fbm(x * 0.05, z * 0.05, 4, 3), m = fbm(x * 0.12 + 40, z * 0.12, 3, 5);
    c.copy(a).lerp(b, Math.max(0, n - 0.5) * 2.2).lerp(d, Math.max(0, m - 0.58) * 3.0);
    col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b;
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.computeVertexNormals();
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, map: texture, bumpMap: texture, bumpScale, roughness: 0.96, metalness: 0 });
  const mesh = new THREE.Mesh(g, mat); mesh.receiveShadow = true;
  return mesh;
}

// ------------------------------------------------------------------ grass: instanced blades, wind in the vertex shader
export function makeGrass({ count, area, height = [0.35, 0.9], palette, heightAt, seed = 7, width = 0.045, wind = 0.22, castShadow = false, clearing = null }) {
  const R = rng(seed), segs = 3;
  const verts = [], idx = [];
  for (let i = 0; i <= segs; i++) {
    const y = i / segs, w = width * (1 - Math.pow(y, 1.4) * 0.94) * 0.5;
    verts.push(-w, y, 0.1 * y * y, w, y, 0.1 * y * y);
    if (i < segs) { const k = i * 2; idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3)); g.setIndex(idx);
  g.setAttribute('normal', new THREE.Float32BufferAttribute(verts.map((_, i) => i % 3 === 2 ? 1 : 0), 3));
  const mat = new THREE.MeshStandardMaterial({ roughness: 0.7, metalness: 0, side: THREE.DoubleSide });
  const uTime = { value: 0 }, uWind = { value: wind };
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = uTime; sh.uniforms.uWind = uWind;
    sh.vertexShader = 'uniform float uTime; uniform float uWind; varying float vH;\n' + sh.vertexShader
      .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = normalize(vec3(0.0, 1.0, 0.0) * 0.65 + vec3(normal) * 0.35);')
      .replace('#include <begin_vertex>', `vec3 transformed = vec3(position); vH = position.y;
        vec3 ip = vec3(instanceMatrix[3]);
        float sw = sin(uTime * 1.7 + ip.x * 0.31 + ip.z * 0.23) * 0.6 + sin(uTime * 3.3 + ip.x * 1.7 + ip.z * 1.1) * 0.25 + sin(uTime * 0.7 + ip.z * 0.15) * 0.4;
        float k = position.y * position.y * uWind;
        transformed.x += sw * k; transformed.z += cos(uTime * 1.3 + ip.x * 0.4) * k * 0.5;`);
    sh.fragmentShader = 'varying float vH;\n' + sh.fragmentShader
      .replace('#include <color_fragment>', '#include <color_fragment>\n diffuseColor.rgb *= mix(0.32, 1.12, vH);')
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        #if NUM_DIR_LIGHTS > 0
        { vec3 Lg = directionalLights[0].direction; vec3 Vg = normalize(vViewPosition);
          float back = pow(clamp(-dot(Lg, Vg), 0.0, 1.0), 2.5);
          reflectedLight.directDiffuse += diffuseColor.rgb * directionalLights[0].color * back * (0.2 + 0.8 * vH) * 1.1; }
        #endif`);
  };
  mat.customProgramCacheKey = () => 'grass';
  const mesh = new THREE.InstancedMesh(g, mat, count); mesh.frustumCulled = false; mesh.castShadow = castShadow; mesh.receiveShadow = false;
  const o = new THREE.Object3D(), c = new THREE.Color(), ca = new THREE.Color(palette.a), cb = new THREE.Color(palette.b), cc = new THREE.Color(palette.c || palette.a);
  for (let i = 0; i < count; i++) {
    const x = area[0] + R() * (area[1] - area[0]), z = area[2] + R() * (area[3] - area[2]);
    const patch = fbm(x * 0.15, z * 0.15, 3, 11);
    let h = height[0] + (height[1] - height[0]) * Math.pow(R(), 1.5) * (0.6 + 0.8 * patch);
    if (clearing) { const k = Math.min(1, Math.max(0, (Math.hypot(x - clearing[0], z - clearing[1]) - clearing[2]) / (clearing[3] - clearing[2]))); h *= clearing[4] + (1 - clearing[4]) * k * k * (3 - 2 * k); }
    o.position.set(x, heightAt(x, z) - 0.02, z);
    o.rotation.set((R() - 0.5) * 0.45, R() * Math.PI * 2, (R() - 0.5) * 0.45); o.scale.set(1, h, 1); o.updateMatrix(); mesh.setMatrixAt(i, o.matrix);
    c.copy(ca).lerp(cb, R() * 0.8 + patch * 0.4).lerp(cc, Math.pow(R(), 4)); c.multiplyScalar(0.8 + R() * 0.4); mesh.setColorAt(i, c);
  }
  mesh.instanceMatrix.needsUpdate = true; mesh.instanceColor.needsUpdate = true;
  return { mesh, tick(t) { uTime.value = t; } };
}

// ------------------------------------------------------------------ acacia: a bent trunk, forked limbs and a flat canopy of leaf cards
export function makeAcacia({ seed = 3, height = 7, spread = 5.5 } = {}) {
  const R = rng(seed), grp = new THREE.Group();
  const bark = new THREE.MeshStandardMaterial({ color: '#4a3524', roughness: 0.95, map: noiseTexture(256, { seed: 4, scale: 8, ramp: rampOf([[0, [58, 40, 28]], [0.5, [96, 70, 48]], [1, [140, 108, 76]]]), repeat: 2 }) });
  bark.bumpMap = bark.map; bark.bumpScale = 3;
  const limb = (p0, p1, r0, r1) => {
    const len = p0.distanceTo(p1), m = new THREE.Mesh(new THREE.CylinderGeometry(r1, r0, len, 10, 4), bark);
    m.position.copy(p0).add(p1).multiplyScalar(0.5); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), p1.clone().sub(p0).normalize()); m.castShadow = true; m.receiveShadow = true; grp.add(m);
  };
  const top = new THREE.Vector3(0.5, height * 0.62, 0.2); limb(new THREE.Vector3(0, -0.1, 0), top, 0.34, 0.2);
  const tips = [];
  for (let i = 0; i < 5; i++) {
    const a = i / 5 * Math.PI * 2 + R(), p = top.clone().add(new THREE.Vector3(Math.cos(a) * spread * 0.55, height * 0.2 + R() * 1.0, Math.sin(a) * spread * 0.55));
    limb(top, p, 0.16, 0.06); tips.push(p);
  }
  // leaf cards: soft green clusters, flat-topped
  const lc = document.createElement('canvas'); lc.width = lc.height = 128; const x = lc.getContext('2d');
  for (let i = 0; i < 70; i++) { const a = R() * Math.PI * 2, r = Math.sqrt(R()) * 52; x.fillStyle = `hsl(${78 + R() * 28},${42 + R() * 18}%,${22 + R() * 20}%)`; x.beginPath(); x.ellipse(64 + Math.cos(a) * r, 64 + Math.sin(a) * r, 9 + R() * 8, 4 + R() * 4, R() * 3.14, 0, 7); x.fill(); }
  const lt = new THREE.CanvasTexture(lc); lt.colorSpace = THREE.SRGBColorSpace;
  const leaf = new THREE.MeshStandardMaterial({ map: lt, alphaTest: 0.45, side: THREE.DoubleSide, roughness: 0.8 });
  leaf.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
    #if NUM_DIR_LIGHTS > 0
    { vec3 Lg = directionalLights[0].direction; vec3 Vg = normalize(vViewPosition); float back = pow(clamp(-dot(Lg, Vg), 0.0, 1.0), 2.0);
      reflectedLight.directDiffuse += diffuseColor.rgb * directionalLights[0].color * back * 0.9; }
    #endif`); };
  leaf.customProgramCacheKey = () => 'leaf';
  const N = 700, cards = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), leaf, N), o = new THREE.Object3D();
  for (let i = 0; i < N; i++) {
    const tp = tips[Math.floor(R() * tips.length)], a = R() * Math.PI * 2, r = Math.sqrt(R()) * spread * 0.55;
    o.position.set(tp.x + Math.cos(a) * r * 0.7, tp.y + (R() - 0.3) * 0.5 - r * 0.05, tp.z + Math.sin(a) * r * 0.7);
    o.rotation.set(-Math.PI / 2 + (R() - 0.5) * 0.9, R() * 6.28, (R() - 0.5) * 0.9); const s = 1.1 + R() * 1.3; o.scale.set(s, s, s); o.updateMatrix(); cards.setMatrixAt(i, o.matrix);
  }
  cards.castShadow = true; cards.receiveShadow = true; cards.frustumCulled = false; grp.add(cards);
  return grp;
}

// ------------------------------------------------------------------ dust motes: HDR points that catch the sun
export function makeDust({ count = 400, box, size = 0.05, seed = 5 }) {
  const R = rng(seed), g = new THREE.BufferGeometry(), p = new Float32Array(count * 3), ph = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) { p[i * 3] = box[0] + R() * (box[1] - box[0]); p[i * 3 + 1] = box[2] + R() * (box[3] - box[2]); p[i * 3 + 2] = box[4] + R() * (box[5] - box[4]); ph[i * 3] = R() * 6.28; ph[i * 3 + 1] = R() * 6.28; ph[i * 3 + 2] = 0.4 + R(); }
  g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('ph', new THREE.BufferAttribute(ph, 3));
  const uTime = { value: 0 }, uScale = { value: 900 };
  const mat = new THREE.ShaderMaterial({
    uniforms: { uTime, uScale, uSize: { value: size }, uColor: { value: new THREE.Color('#ffc57a') }, uGain: { value: 2.4 } },
    vertexShader: `uniform float uTime; uniform float uScale; uniform float uSize; attribute vec3 ph; varying float vA;
      void main(){ vec3 q = position + vec3(sin(uTime * 0.3 * ph.z + ph.x), sin(uTime * 0.23 + ph.y) * 0.6 + uTime * 0.05 * ph.z, cos(uTime * 0.27 * ph.z + ph.y)) * 0.5;
        q.y = mod(q.y + 3.0, 6.0) - 3.0 + position.y * 0.0; vec4 mv = modelViewMatrix * vec4(q, 1.0);
        gl_Position = projectionMatrix * mv; gl_PointSize = max(1.0, uSize * uScale / -mv.z); vA = 0.5 + 0.5 * sin(uTime * 1.3 * ph.z + ph.x * 3.0); }`,
    fragmentShader: `uniform vec3 uColor; uniform float uGain; varying float vA;
      void main(){ vec2 c = gl_PointCoord - 0.5; float d = length(c); float a = smoothstep(0.5, 0.05, d); gl_FragColor = vec4(uColor * uGain * vA, a * 0.8); }`,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  });
  const pts = new THREE.Points(g, mat); pts.frustumCulled = false; pts.userData.noInk = true;
  return { points: pts, tick(t, H) { uTime.value = t; if (H) uScale.value = H / 2 / Math.tan(THREE.MathUtils.degToRad(38) / 2); } };
}

export function makeRidge({ radius = 250, height = 20, seed = 3, color = '#996' }) {
  const seg = 360, pos = [], idx = [];
  for (let i = 0; i <= seg; i++) {
    const a = i / seg * Math.PI * 2, x = Math.cos(a) * radius, z = Math.sin(a) * radius;
    const n = fbm(Math.cos(a) * 1.7 + 5, Math.sin(a) * 1.7 + 5, 5, seed) * 0.8 + fbm(Math.cos(a) * 9, Math.sin(a) * 9, 3, seed + 4) * 0.2;
    pos.push(x, -20, z, x, -2 + n * height, z);
    if (i < seg) { const k = i * 2; idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide, fog: false }));
  m.frustumCulled = false; m.userData.noInk = true; return m;
}

// ------------------------------------------------------------------ a complete golden-hour savanna, built once and shared by shots
export function buildSavanna(ctx, spec = {}) {
  const S = Object.assign({ sky: 'golden', sunDir: [0.45, 0.15, -0.88], seed: 11, grass: 70000, shadow: 7, shadowMap: 4096, fogDensity: 0.011, fog: '#f0b078', exposureIBL: 0.9, sunIntensity: 4.2, sunColor: '#ffb870' }, spec);
  const scene = new THREE.Scene();
  const sunDir = new THREE.Vector3(...S.sunDir).normalize();
  const sky = makeSky(S.sky, S.skyOver || {}, sunDir); scene.add(sky.quad);
  scene.environment = sky.environment(ctx.renderer); scene.environmentIntensity = S.exposureIBL;
  scene.fog = new THREE.FogExp2(new THREE.Color(S.fog), S.fogDensity);
  // sun
  const sun = new THREE.DirectionalLight(S.sunColor, S.sunIntensity);
  sun.castShadow = true; sun.shadow.mapSize.set(S.shadowMap, S.shadowMap);
  const sc = sun.shadow.camera; sc.left = -S.shadow; sc.right = S.shadow; sc.top = S.shadow; sc.bottom = -S.shadow; sc.near = 1; sc.far = 160;
  sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.035; sun.shadow.radius = 4;
  const target = new THREE.Object3D(); scene.add(target); sun.target = target; scene.add(sun);
  // soft cool fill from the camera side, so backlit characters keep their faces (no shadows)
  const fill = new THREE.DirectionalLight(S.fillColor || '#bfd4ff', S.fillIntensity ?? 0.9); fill.position.set(...(S.fillDir || [-0.55, 0.35, 0.8])).multiplyScalar(30); scene.add(fill);
  const focus = new THREE.Vector3(...(S.focus || [0, 1, 0]));
  target.position.copy(focus); sun.position.copy(focus).addScaledVector(sunDir, 70);
  // ground
  const hAt = (x, z) => { const f = Math.min(1, Math.max(0, (Math.hypot(x - focus.x, z - focus.z) - 3) / 14)); return (fbm(x * 0.02, z * 0.02, 4, 2) - 0.45) * 6.0 * f * f + fbm(x * 0.35, z * 0.35, 3, 8) * 0.12 * f; };
  const groundTex = noiseTexture(1024, { seed: 21, scale: 8, ramp: rampOf([[0, [120, 96, 52]], [0.5, [176, 146, 84]], [1, [214, 184, 116]]]), repeat: 70, fine: 0.4 });
  const ground = makeTerrain({ heightAt: hAt, texture: groundTex, palette: { dry: '#d9b36a', green: '#8c9a45', earth: '#a7683a' }, bumpScale: 1.2 }); scene.add(ground);
  const grass = [];
  const dens = S.grass;
  const g1 = makeGrass({ count: Math.round(dens * 0.55), area: [focus.x - 9, focus.x + 9, focus.z - 10, focus.z + (S.grassFront ?? 2.6)], height: [0.45, 1.1], palette: { a: '#c9a24f', b: '#9aa04a', c: '#e8c46c' }, heightAt: hAt, seed: S.seed, clearing: S.clearing });
  const g2 = makeGrass({ count: Math.round(dens * 0.45), area: [focus.x - 30, focus.x + 30, focus.z - 46, focus.z + (S.grassFront ?? 2.6)], height: [0.5, 1.25], palette: { a: '#bd9a4c', b: '#8c9645', c: '#dfba62' }, heightAt: hAt, seed: S.seed + 1, width: 0.07, clearing: S.clearing });
  scene.add(g1.mesh, g2.mesh); grass.push(g1, g2);
  // trees and far land
  const trees = new THREE.Group();
  const R = rng(S.seed + 5);
  for (const [x, z, s, sd] of (S.trees || [[-9, -16, 1.0, 3], [14, -30, 1.4, 8], [-24, -48, 1.8, 5]])) { const t = makeAcacia({ seed: sd, height: 6.5 * s, spread: 5 * s }); t.position.set(x, hAt(x, z), z); t.rotation.y = R() * 6; trees.add(t); }
  scene.add(trees);
  // hazy ridges: three layers of silhouettes, lighter and bluer with distance (atmospheric perspective)
  const ridges = new THREE.Group();
  const hor = new THREE.Color(sky.params.horizon), skl = new THREE.Color(sky.params.skyLow);
  [[210, 16, 0.80, '#8a5a4a'], [300, 30, 0.62, '#9a6c5c'], [420, 55, 0.45, '#b98a72']].forEach(([r, hgt, mixv, col], i) => ridges.add(makeRidge({ radius: r, height: hgt, seed: S.seed + 30 + i, color: new THREE.Color(col).lerp(hor, mixv * 0.55).lerp(skl, 0.12) })));
  scene.add(ridges);
  // dust
  const dust = makeDust({ count: 500, box: [focus.x - 5, focus.x + 5, 0.1, 3.5, focus.z - 7, focus.z + 5], seed: S.seed + 9 }); scene.add(dust.points);
  const env = {
    scene, sky, sun, fill, sunDir, hAt, focus, grass, trees, dust, ridges,
    tick(t) { sky.update(ctx.camera, t); for (const g of grass) g.tick(t); dust.tick(t, ctx.H); },
  };
  return env;
}
