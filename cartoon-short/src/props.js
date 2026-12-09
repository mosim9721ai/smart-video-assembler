// Reusable 3D props built from primitives + painted textures.
import * as THREE from 'three';
import * as T from './textures.js';

export function lam(opts = {}) {
  if (typeof opts === 'string' || opts instanceof THREE.Texture) opts = opts instanceof THREE.Texture ? { map: opts } : { color: opts };
  return new THREE.MeshLambertMaterial(opts);
}
export function shadowy(o, cast = true, recv = true) {
  o.traverse(m => { if (m.isMesh) { m.castShadow = cast; m.receiveShadow = recv; } });
  return o;
}
export function mesh(geo, mat, x = 0, y = 0, z = 0) {
  const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = true; m.receiveShadow = true; return m;
}
export function box(w, h, d, mat, x = 0, y = 0, z = 0) { return mesh(new THREE.BoxGeometry(w, h, d), mat, x, y + h / 2, z); }

// Box with per-face UV scale so textures keep world scale. texScale = metres per texture tile.
export function texBox(w, h, d, map, texScale = 4, color = 0xffffff) {
  const g = new THREE.BoxGeometry(w, h, d);
  const uv = g.attributes.uv, pos = g.attributes.position, nrm = g.attributes.normal;
  for (let i = 0; i < uv.count; i++) {
    const nx = Math.abs(nrm.getX(i)), ny = Math.abs(nrm.getY(i));
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    let u, v;
    if (nx > 0.5) { u = z; v = y; } else if (ny > 0.5) { u = x; v = z; } else { u = x; v = y; }
    uv.setXY(i, u / texScale, v / texScale);
  }
  const m = new THREE.Mesh(g, lam({ map, color }));
  m.castShadow = m.receiveShadow = true;
  return m;
}

// Plane with tiled texture in world units, lying flat (ground)
export function ground(w, d, map, texScale = 4, color = 0xffffff) {
  const g = new THREE.PlaneGeometry(w, d);
  const t = map.clone(); t.needsUpdate = true; t.repeat.set(w / texScale, d / texScale);
  const m = new THREE.Mesh(g, lam({ map: t, color })); m.rotation.x = -Math.PI / 2; m.receiveShadow = true;
  return m;
}

export function gableRoof(w, d, h, mat, overhang = 0.3) {
  const s = new THREE.Shape();
  s.moveTo(-w / 2 - overhang, 0); s.lineTo(0, h); s.lineTo(w / 2 + overhang, 0); s.lineTo(-w / 2 - overhang, 0);
  const g = new THREE.ExtrudeGeometry(s, { depth: d + overhang * 2, bevelEnabled: false });
  g.translate(0, 0, -(d + overhang * 2) / 2);
  // planar UVs on roof slopes
  const uv = g.attributes.uv, pos = g.attributes.position;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, pos.getZ(i) / 2.5, (pos.getY(i) + Math.abs(pos.getX(i))) / 2.5);
  const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true;
  return m;
}

// Terraced house: front facade texture + brick sides + slate roof + chimneys.
export function house({ w = 6, h = 9, d = 8, seed = 1, brick, door, night = false, shop = null, roofH = 2.4, floors = 3 } = {}) {
  const g = new THREE.Group();
  const facadeC = T.houseFacadeCanvas({ seed, brick, door, night, shop, floors });
  const facade = T.toTex(facadeC); facade.wrapS = facade.wrapT = THREE.ClampToEdgeWrapping;
  const sideTex = T.brickTex(brick ? { ...brick, seed: seed + 3 } : { seed: seed + 3 });
  const sideMat = lam({ map: sideTex });
  const frontMat = lam({ map: facade, emissiveMap: night ? facade : null, emissive: night ? new THREE.Color(0.55, 0.42, 0.25) : new THREE.Color(0, 0, 0) });
  const body = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), [sideMat, sideMat, sideMat, sideMat, frontMat, sideMat]);
  // side uvs in metres
  const uv = body.geometry.attributes.uv, pos = body.geometry.attributes.position, nrm = body.geometry.attributes.normal;
  for (let i = 0; i < uv.count; i++) {
    if (Math.abs(nrm.getZ(i)) > 0.5 && nrm.getZ(i) > 0) continue; // front keeps 0..1
    const nx = Math.abs(nrm.getX(i));
    uv.setXY(i, (nx > 0.5 ? pos.getZ(i) : pos.getX(i)) / 3, pos.getY(i) / 3);
  }
  body.position.y = h / 2; body.castShadow = body.receiveShadow = true; g.add(body);
  const roofMat = lam({ map: T.slateTex({ seed: seed + 9, h: 205 + (seed % 3) * 8, l: 34 + (seed % 4) * 3 }) });
  const roof = gableRoof(d, w, roofH, roofMat, 0.25); roof.rotation.y = Math.PI / 2; roof.position.y = h; g.add(roof);
  // cornice
  g.add(box(w + 0.3, 0.3, d + 0.3, lam('#e6dac0'), 0, h - 0.3, 0));
  // chimneys
  const chimMat = lam({ map: T.brickTex({ seed: seed + 5, h: 12, s: 45, l: 38 }, 0.5, 0.5) });
  for (const sx of [-w / 2 + 0.6, w / 2 - 0.6]) {
    const c = box(0.8, 2.2, 1.6, chimMat, sx, h + roofH * 0.25, -d * 0.1); g.add(c);
    for (let k = 0; k < 2; k++) g.add(mesh(new THREE.CylinderGeometry(0.13, 0.16, 0.5, 8), lam('#b5603e'), sx, h + roofH * 0.25 + 2.45, -d * 0.1 - 0.35 + k * 0.7));
  }
  // front step
  g.add(box(w * 0.4, 0.2, 0.6, lam('#cfc4ae'), w * 0.13, 0, d / 2 + 0.3));
  return g;
}

export function gasLamp(night = false, h = 3.6) {
  const g = new THREE.Group();
  const iron = lam('#2c3a3a');
  g.add(mesh(new THREE.CylinderGeometry(0.07, 0.1, h, 8), iron, 0, h / 2, 0));
  g.add(mesh(new THREE.CylinderGeometry(0.16, 0.2, 0.35, 8), iron, 0, 0.17, 0));
  g.add(mesh(new THREE.BoxGeometry(0.6, 0.05, 0.05), iron, 0, h - 0.25, 0));
  const glass = new THREE.MeshLambertMaterial({ color: night ? '#ffd27a' : '#e9f0e0', emissive: night ? new THREE.Color('#ffb84a') : new THREE.Color('#222'), emissiveIntensity: night ? 2.2 : 0.2 });
  const head = mesh(new THREE.CylinderGeometry(0.26, 0.16, 0.5, 4), glass, 0, h + 0.2, 0); head.rotation.y = Math.PI / 4; g.add(head);
  { const cap = mesh(new THREE.ConeGeometry(0.32, 0.3, 4), iron, 0, h + 0.6, 0); cap.rotation.y = Math.PI / 4; g.add(cap); }
  if (night) {
    const glow = glowSprite('#ffc766', 2.6, 0.75); glow.position.set(0, h + 0.2, 0); g.add(glow);
    const light = new THREE.PointLight('#ffb35a', 14, 14, 1.6); light.position.set(0, h + 0.1, 0); g.add(light);
  }
  return g;
}

let glowTexCache = null;
export function glowSprite(color = '#ffd27a', size = 2, opacity = 0.8) {
  if (!glowTexCache) {
    const c = T.makeCanvas(128, 128), x = c.getContext('2d');
    const gr = x.createRadialGradient(64, 64, 0, 64, 64, 64);
    gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.25, 'rgba(255,255,255,0.45)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    x.fillStyle = gr; x.fillRect(0, 0, 128, 128);
    glowTexCache = new THREE.CanvasTexture(c);
  }
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexCache, color, transparent: true, opacity, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
  s.scale.set(size, size, 1); s.userData.noInk = true;
  return s;
}

// Cast-iron street water pump (the Broad Street kind)
export function waterPump(withHandle = true) {
  const g = new THREE.Group();
  const iron = lam('#2f4a44');
  g.add(mesh(new THREE.CylinderGeometry(0.42, 0.5, 0.3, 12), lam('#8a8278'), 0, 0.15, 0));
  g.add(mesh(new THREE.CylinderGeometry(0.22, 0.26, 1.7, 12), iron, 0, 1.15, 0));
  g.add(mesh(new THREE.CylinderGeometry(0.3, 0.3, 0.12, 12), iron, 0, 2.05, 0));
  g.add(mesh(new THREE.SphereGeometry(0.2, 12, 8), iron, 0, 2.18, 0));
  const spout = mesh(new THREE.CylinderGeometry(0.06, 0.08, 0.5, 8), iron, 0, 1.25, 0.32); spout.rotation.x = Math.PI / 2.4; g.add(spout);
  g.add(mesh(new THREE.BoxGeometry(0.6, 0.15, 0.5), lam('#7f776c'), 0, 0.42, 0.55));
  if (withHandle) {
    const h = new THREE.Group(); h.position.set(0, 1.75, -0.18);
    const bar = mesh(new THREE.CylinderGeometry(0.04, 0.04, 1.1, 6), iron, 0, 0, -0.5); bar.rotation.x = Math.PI / 2; h.add(bar);
    h.add(mesh(new THREE.SphereGeometry(0.07, 8, 6), iron, 0, 0, -1.05));
    h.rotation.x = 0.35; g.add(h); g.userData.handle = h;
  }
  return g;
}

export function barrel(color = '#8b5a33') {
  const g = new THREE.Group();
  const geo = new THREE.CylinderGeometry(0.32, 0.32, 0.9, 14, 4);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) { const y = pos.getY(i); const k = 1 + 0.12 * (1 - (y / 0.45) ** 2); pos.setX(i, pos.getX(i) * k); pos.setZ(i, pos.getZ(i) * k); }
  geo.computeVertexNormals();
  g.add(mesh(geo, lam({ map: T.plankTex({ seed: 44, h: 26, l: 40, vertical: true }, 1, 1), color }), 0, 0.45, 0));
  for (const y of [0.15, 0.75]) { const hoop = mesh(new THREE.TorusGeometry(0.35, 0.025, 6, 16), lam('#3b3533'), 0, y, 0); hoop.rotation.x = Math.PI / 2; g.add(hoop); }
  return g;
}

export function crate(s = 0.7) {
  return texBox(s, s, s, T.plankTex({ seed: 45, h: 32, l: 52 }), 1.2);
}

export function rowboat(color = '#8a5a3a', trim = '#d9c48a') {
  const g = new THREE.Group();
  const geo = new THREE.SphereGeometry(1, 20, 10, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2);
  geo.scale(1.0, 0.45, 2.3);
  // taper towards bow and stern so it reads as a boat, not a tub
  const taper = (u) => 1 - 0.62 * Math.pow(Math.min(1, Math.abs(u)), 1.6);
  { const hp = geo.attributes.position; for (let i = 0; i < hp.count; i++) hp.setX(i, hp.getX(i) * taper(hp.getZ(i) / 2.3)); geo.computeVertexNormals(); }
  const hull = mesh(geo, lam({ map: T.plankTex({ seed: 46, h: 24, l: 40 }, 1, 2), color, side: THREE.DoubleSide }), 0, 0.42, 0);
  g.add(hull);
  { const rg = new THREE.TorusGeometry(1, 0.05, 6, 40); const rp = rg.attributes.position; for (let i = 0; i < rp.count; i++) rp.setX(i, rp.getX(i) * taper(rp.getY(i))); rg.computeVertexNormals();
    const rim = mesh(rg, lam(trim), 0, 0.42, 0); rim.scale.set(1, 2.3, 1); rim.rotation.x = Math.PI / 2; g.add(rim); }
  g.add(box(1.9, 0.08, 0.3, lam('#9a7048'), 0, 0.3, 0.2));
  { const fg = new THREE.CircleGeometry(0.86, 32); const fp = fg.attributes.position; for (let i = 0; i < fp.count; i++) fp.setX(i, fp.getX(i) * taper(fp.getY(i) / 0.86 * 0.95));
    const fl = new THREE.Mesh(fg, lam({ map: T.plankTex({ seed: 47, h: 26, l: 30 }, 1, 2) })); fl.rotation.x = -Math.PI / 2; fl.scale.set(1, 2.05, 1); fl.position.y = 0.16; g.add(fl); } // floorboards inside the hull
  return g;
}

export function sailBarge(sail = '#b4542e') {
  const g = new THREE.Group();
  const geo = new THREE.BoxGeometry(3, 1.2, 10, 1, 1, 6);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) { const z = pos.getZ(i); const taper = 1 - Math.max(0, (Math.abs(z) - 3) / 2) * 0.6; pos.setX(i, pos.getX(i) * taper); }
  geo.computeVertexNormals();
  g.add(mesh(geo, lam({ map: T.plankTex({ seed: 47, h: 20, s: 30, l: 26 }, 2, 2) }), 0, 0.4, 0));
  g.add(mesh(new THREE.CylinderGeometry(0.1, 0.12, 11, 8), lam('#5a4030'), 0, 5.8, -0.5));
  const sg = new THREE.PlaneGeometry(5, 8, 6, 6);
  const sp = sg.attributes.position; for (let i = 0; i < sp.count; i++) { const x = sp.getX(i); sp.setZ(i, Math.sin((x / 5 + 0.5) * Math.PI) * 0.6); }
  sg.computeVertexNormals();
  const s = mesh(sg, lam({ color: sail, side: THREE.DoubleSide }), 0, 6, 1.5); s.rotation.y = Math.PI / 2; g.add(s);
  const s2 = mesh(new THREE.PlaneGeometry(2.5, 3.5), lam({ color: shade(sail), side: THREE.DoubleSide }), 0, 3, -4); s2.rotation.y = Math.PI / 2; g.add(s2);
  return g;
}
function shade(c) { const col = new THREE.Color(c); col.multiplyScalar(0.8); return col; }

// Puffy cartoon cloud made of spheres (stink or sky)
export function puffCloud(color = '#c9d66a', n = 7, seed = 1, emissive = 0.15) {
  const r = T.rng(seed);
  const g = new THREE.Group();
  const mat = new THREE.MeshLambertMaterial({ color, emissive: new THREE.Color(color).multiplyScalar(emissive) });
  for (let i = 0; i < n; i++) {
    const s = 0.5 + r() * 0.6;
    const m = mesh(new THREE.IcosahedronGeometry(s, 2), mat, (r() - 0.5) * 2.2, (r() - 0.3) * 0.8, (r() - 0.5) * 1.0);
    m.castShadow = false; g.add(m);
  }
  return g;
}

// Water: murky -> clean, animated ripples, sky reflection at grazing angles, fog aware.
export function waterMaterial({ deep = '#5a5a2a', shallow = '#8a8a3e', glint = '#f2e6a0', sky = '#a9c9ec', scale = 0.35, refl = 0.55 } = {}) {
  const m = new THREE.ShaderMaterial({
    fog: true,
    uniforms: THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {
      time: { value: 0 }, deep: { value: new THREE.Color(deep) }, shallow: { value: new THREE.Color(shallow) },
      glint: { value: new THREE.Color(glint) }, sky: { value: new THREE.Color(sky) }, scale: { value: scale }, refl: { value: refl },
      flow: { value: new THREE.Vector2(0.0, 0.0) },
    }]),
    vertexShader: /* glsl */`
      uniform float time; varying vec3 vW;
      #include <fog_pars_vertex>
      void main(){
        vec4 w = modelMatrix * vec4(position, 1.0);
        w.y += sin(w.x * 0.5 + time * 1.3) * 0.03 + sin(w.z * 0.7 - time * 1.1) * 0.03;
        vW = w.xyz;
        vec4 mvPosition = viewMatrix * w;
        gl_Position = projectionMatrix * mvPosition;
        #include <fog_vertex>
      }`,
    fragmentShader: /* glsl */`
      uniform float time; uniform vec3 deep; uniform vec3 shallow; uniform vec3 glint; uniform vec3 sky; uniform float scale; uniform float refl; uniform vec2 flow;
      varying vec3 vW;
      #include <fog_pars_fragment>
      float n2(vec2 p){ return sin(p.x) * sin(p.y); }
      void main(){
        vec2 p = vW.xz * scale + flow * time;
        float r = n2(p * 1.0 + vec2(time * 0.4, time * 0.3)) + 0.5 * n2(p * 2.3 - vec2(time * 0.5, -time * 0.2)) + 0.25 * n2(p * 5.1 + time * 0.7);
        vec3 col = mix(deep, shallow, smoothstep(-0.8, 1.0, r) * 0.7);
        vec3 V = normalize(cameraPosition - vW);
        float fres = pow(1.0 - clamp(V.y + r * 0.04, 0.0, 1.0), 4.0);
        col = mix(col, sky, fres * refl);
        // short painted ripple dashes
        vec2 q = vec2(vW.x * 0.9 + sin(vW.z * 1.7 + time) * 0.4, vW.z * 3.0);
        float dash = smoothstep(0.92, 0.98, sin(q.x) * sin(q.y + time * 0.8)) * (0.4 + 0.6 * fres);
        col = mix(col, glint, dash * 0.55);
        float g = smoothstep(1.1, 1.3, r + 0.3 * n2(p * 9.0 + time));
        col = mix(col, glint, g * 0.5);
        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        #include <fog_fragment>
      }`,
  });
  return m;
}

// Sky dome with vertical gradient (zenith -> horizon) and optional stars.
export function skyDome({ top = '#2f7fe0', mid = '#7fc0f5', horizon = '#ffe7c2', stars = 0, radius = 900 } = {}) {
  const m = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { top: { value: new THREE.Color(top) }, mid: { value: new THREE.Color(mid) }, horizon: { value: new THREE.Color(horizon) }, stars: { value: stars } },
    vertexShader: `varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
    fragmentShader: `uniform vec3 top; uniform vec3 mid; uniform vec3 horizon; uniform float stars; varying vec3 vP;
      float h(vec3 p){ return fract(sin(dot(p, vec3(12.9898,78.233,37.719))) * 43758.5453); }
      void main(){ float y = clamp(vP.y, -0.2, 1.0);
        vec3 c = mix(horizon, mid, smoothstep(-0.02, 0.18, y)); c = mix(c, top, smoothstep(0.18, 0.75, y));
        if (stars > 0.0) { vec3 q = floor(vP * 300.0); float s = step(0.997, h(q)) * smoothstep(0.05, 0.3, y); c += vec3(s) * stars; }
        gl_FragColor = vec4(c, 1.0);
        #include <colorspace_fragment>
      }`,
  });
  const s = new THREE.Mesh(new THREE.SphereGeometry(radius, 32, 16), m);
  s.userData.noInk = true; s.frustumCulled = false; s.renderOrder = -10;
  return s;
}

// Flat painted cartoon cloud card for the sky
export function skyCloudCard(w = 40, seed = 1, tint = '#ffffff', shadowTint = '#c9d8f0') {
  const r = T.rng(seed);
  const c = T.makeCanvas(512, 256), x = c.getContext('2d');
  const puffs = [];
  for (let i = 0; i < 7; i++) puffs.push([80 + i * 55 + (r() - 0.5) * 20, 150 - Math.sin(i / 6 * Math.PI) * 50 + (r() - 0.5) * 20, 45 + Math.sin(i / 6 * Math.PI) * 35 + r() * 10]);
  const draw = (dx, dy, col) => { x.fillStyle = col; x.beginPath(); for (const [px, py, pr] of puffs) { x.moveTo(px + dx + pr, py + dy); x.arc(px + dx, py + dy, pr, 0, 7); } x.fill(); };
  draw(0, 0, shadowTint); draw(-6, -12, tint);
  x.fillStyle = shadowTint; x.fillRect(40, 175, 440, 60);
  x.globalCompositeOperation = 'destination-out'; x.fillRect(0, 200, 512, 56);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, w / 2), new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, fog: false }));
  m.userData.noInk = true;
  return m;
}

// Gothic pointed-arch window frame (interior) as an extruded shape with a hole
export function gothicWindowFrame(w = 2, h = 5, depth = 0.3, mat) {
  const s = new THREE.Shape();
  const W = w / 2 + 0.25, Hh = h + 0.4;
  s.moveTo(-W, 0); s.lineTo(W, 0); s.lineTo(W, Hh - W); s.quadraticCurveTo(W, Hh, 0, Hh + 0.6); s.quadraticCurveTo(-W, Hh, -W, Hh - W); s.lineTo(-W, 0);
  const hole = new THREE.Path();
  const w2 = w / 2;
  hole.moveTo(-w2, 0.2); hole.lineTo(-w2, h - w2); hole.quadraticCurveTo(-w2, h, 0, h + 0.45); hole.quadraticCurveTo(w2, h, w2, h - w2); hole.lineTo(w2, 0.2); hole.lineTo(-w2, 0.2);
  s.holes.push(hole);
  const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: false });
  const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true;
  return m;
}

export function windowGlass(w, h, lit = '#fff1c9') {
  const c = T.makeCanvas(128, 256), x = c.getContext('2d');
  const gr = x.createLinearGradient(0, 0, 0, 256); gr.addColorStop(0, '#fff7da'); gr.addColorStop(1, lit);
  x.fillStyle = gr; x.fillRect(0, 0, 128, 256);
  x.strokeStyle = '#6a5a4a'; x.lineWidth = 4;
  for (let i = 1; i < 4; i++) { x.beginPath(); x.moveTo(0, i * 64); x.lineTo(128, i * 64); x.stroke(); }
  x.beginPath(); x.moveTo(64, 0); x.lineTo(64, 256); x.stroke();
  for (let i = 0; i < 12; i++) { x.fillStyle = `hsla(${[40, 200, 350, 120][i % 4]},60%,70%,0.25)`; x.fillRect((i % 2) * 64 + 4, Math.floor(i / 2) * 43, 56, 40); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Shape(); const w2 = w / 2;
  s.moveTo(-w2, 0.2); s.lineTo(-w2, h - w2); s.quadraticCurveTo(-w2, h, 0, h + 0.45); s.quadraticCurveTo(w2, h, w2, h - w2); s.lineTo(w2, 0.2);
  const g = new THREE.ShapeGeometry(s);
  const uv = g.attributes.uv, pos = g.attributes.position;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, (pos.getX(i) + w2) / w, pos.getY(i) / (h + 0.5));
  return new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: t }));
}

export function curtain(w = 2.6, h = 6, color = '#b0303a', wet = 0) {
  const g = new THREE.PlaneGeometry(w, h, 40, 12);
  const pos = g.attributes.position;
  for (let i = 0; i < pos.count; i++) { const x = pos.getX(i), y = pos.getY(i); pos.setZ(i, Math.sin(x * 9) * 0.09 * (1 + (h / 2 - y) / h * 0.4)); }
  g.computeVertexNormals();
  const c = T.makeCanvas(256, 512), x = c.getContext('2d');
  x.fillStyle = color; x.fillRect(0, 0, 256, 512);
  for (let i = 0; i < 18; i++) { x.fillStyle = `rgba(255,230,180,${0.05 + (i % 3) * 0.02})`; x.fillRect(i * 14, 0, 4, 512); }
  x.fillStyle = '#e2b84a'; x.fillRect(0, 470, 256, 16); x.fillStyle = 'rgba(0,0,0,0.15)'; x.fillRect(0, 486, 256, 26);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const m = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ map: t, side: THREE.DoubleSide }));
  m.castShadow = m.receiveShadow = true;
  return m;
}

// Chunky cartoon sun disc with glow (noInk)
export function sunDisc(size = 60, color = '#fff2b0') {
  const g = new THREE.Group();
  const d = new THREE.Mesh(new THREE.CircleGeometry(size * 0.3, 40), new THREE.MeshBasicMaterial({ color, fog: false }));
  d.userData.noInk = true; g.add(d);
  const glow = glowSprite('#ffd27a', size * 2.4, 0.85); g.add(glow);
  return g;
}

// Instanced pinnacles along a line (gothic roofline)
export function pinnacles(count, from, to, h = 2.4, r = 0.35, mat) {
  const geo = new THREE.ConeGeometry(r, h, 6); geo.translate(0, h / 2, 0);
  const im = new THREE.InstancedMesh(geo, mat, count);
  const m4 = new THREE.Matrix4();
  for (let i = 0; i < count; i++) {
    const t = count === 1 ? 0.5 : i / (count - 1);
    m4.makeTranslation(from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t, from[2] + (to[2] - from[2]) * t);
    im.setMatrixAt(i, m4);
  }
  im.castShadow = true; im.receiveShadow = true;
  return im;
}

// Square gothic tower with corner pinnacles and optional clock faces / spire
export function gothicTower({ w = 12, h = 60, night = false, clock = false, spire = 0, scaffold = false, flag = false } = {}) {
  const g = new THREE.Group();
  const facC = T.gothicFacadeCanvas({ night }); const fac = T.toTex(facC, w / 8, h / 16);
  const stone = lam({ map: fac, emissiveMap: night ? fac : null, emissive: night ? new THREE.Color(0.5, 0.38, 0.2) : new THREE.Color(0, 0, 0) });
  const body = new THREE.Mesh(new THREE.BoxGeometry(w, h, w), stone); body.position.y = h / 2; body.castShadow = body.receiveShadow = true; g.add(body);
  const trim = lam({ map: T.stoneTex({ seed: 12 }, 1, 1) });
  g.add(box(w + 1, 1.2, w + 1, trim, 0, h, 0));
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    g.add(mesh(new THREE.BoxGeometry(1.2, 4, 1.2), trim, sx * w / 2, h + 2.6, sz * w / 2));
    { const pn = mesh(new THREE.ConeGeometry(0.75, 4.5, 4), trim, sx * w / 2, h + 6.8, sz * w / 2); pn.rotation.y = Math.PI / 4; g.add(pn); }
  }
  let top = h + 1.2;
  if (clock) {
    const belfry = box(w * 0.92, 9, w * 0.92, trim, 0, top, 0); g.add(belfry);
    const faceC = T.makeCanvas(256, 256), x = faceC.getContext('2d');
    x.fillStyle = '#3a2f2a'; x.fillRect(0, 0, 256, 256);
    x.fillStyle = night ? '#fff0c0' : '#f4ecd8'; x.beginPath(); x.arc(128, 128, 110, 0, 7); x.fill();
    x.strokeStyle = '#2a2230'; x.lineWidth = 6; x.stroke();
    for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2; x.lineWidth = 6; x.beginPath(); x.moveTo(128 + Math.cos(a) * 90, 128 + Math.sin(a) * 90); x.lineTo(128 + Math.cos(a) * 104, 128 + Math.sin(a) * 104); x.stroke(); }
    x.lineWidth = 9; x.beginPath(); x.moveTo(128, 128); x.lineTo(128, 52); x.moveTo(128, 128); x.lineTo(180, 140); x.stroke();
    const ft = new THREE.CanvasTexture(faceC); ft.colorSpace = THREE.SRGBColorSpace;
    const fm = new THREE.MeshLambertMaterial({ map: ft, emissive: night ? new THREE.Color(0.9, 0.75, 0.4) : new THREE.Color(0, 0, 0), emissiveMap: night ? ft : null });
    for (let k = 0; k < 4; k++) {
      const f = new THREE.Mesh(new THREE.PlaneGeometry(w * 0.75, w * 0.75), fm);
      const a = k * Math.PI / 2; f.position.set(Math.sin(a) * (w * 0.46 + 0.02), top + 4.5, Math.cos(a) * (w * 0.46 + 0.02)); f.rotation.y = a; g.add(f);
    }
    top += 9;
  }
  if (spire) {
    const sp = mesh(new THREE.ConeGeometry(w * 0.55, spire, 4), lam({ map: T.slateTex({ seed: 15, h: 200, s: 20, l: 30 }, 2, 6) }), 0, top + spire / 2, 0); sp.rotation.y = Math.PI / 4; g.add(sp);
    g.add(mesh(new THREE.CylinderGeometry(0.15, 0.15, 4, 6), lam('#c9a04a'), 0, top + spire + 2, 0));
  }
  if (scaffold) { // 1858: the clock tower still had scaffolding up top
    const wood = lam('#8a6a44');
    const H0 = top - 2, H1 = top + spire * 0.55, ext = w * 0.62;
    for (let y = H0; y <= H1; y += 3.5) for (let k = 0; k < 4; k++) {
      const a = k * Math.PI / 2;
      const b = mesh(new THREE.BoxGeometry(ext * 2, 0.25, 0.25), wood, Math.sin(a) * ext, y, Math.cos(a) * ext); b.rotation.y = a; g.add(b);
    }
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) g.add(mesh(new THREE.CylinderGeometry(0.15, 0.15, H1 - H0 + 1, 5), wood, sx * ext, (H0 + H1) / 2, sz * ext));
  }
  if (flag) {
    g.add(mesh(new THREE.CylinderGeometry(0.15, 0.15, 10, 6), lam('#ddd'), 0, top + 5, 0));
    const fg = new THREE.PlaneGeometry(6, 3.6, 8, 2);
    const fl = mesh(fg, lam({ color: '#c83a3a', side: THREE.DoubleSide }), 3, top + 8, 0); g.add(fl); g.userData.flag = fl;
  }
  return g;
}
