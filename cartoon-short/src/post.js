// Render pipeline: scene -> world normals/depth -> ink lines -> depth of field -> grade.
// Ink is applied BEFORE the blur so background lines soften with the background
// (the tutorial's bug was the blur pass erasing the ink).
import * as THREE from 'three';

const VS = /* glsl */`
out vec2 vUv;
void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

const COMMON = /* glsl */`
uniform float near; uniform float far;
float linDepth(float d){ float z = d * 2.0 - 1.0; return 2.0 * near * far / (far + near - z * (far - near)); }
`;

const INK_FS = /* glsl */`
precision highp float;
in vec2 vUv; out vec4 outColor;
uniform sampler2D tColor; uniform sampler2D tDepthMain; uniform sampler2D tNormal; uniform sampler2D tDepthWorld;
uniform vec2 res; uniform float lineW; uniform vec3 inkColor; uniform vec3 fogColor; uniform float fogNear; uniform float fogFar;
uniform float inkStrength; uniform float depthThresh; uniform float normalThresh;
${COMMON}
float invD(vec2 uv){ return 1.0 / linDepth(texture(tDepthWorld, uv).r); }
vec3 nrm(vec2 uv){ return texture(tNormal, uv).rgb * 2.0 - 1.0; }
void main(){
  vec3 col = texture(tColor, vUv).rgb;
  float dW = linDepth(texture(tDepthWorld, vUv).r);
  float dM = linDepth(texture(tDepthMain, vUv).r);
  vec2 px = lineW * 0.5 / res;
  float w0 = 1.0 / dW;
  vec2 dirs[4] = vec2[4](vec2(1.0,0.0), vec2(0.0,1.0), vec2(0.7071,0.7071), vec2(0.7071,-0.7071));
  float de = 0.0, ne = 0.0;
  for (int i = 0; i < 4; i++) {
    vec2 o = dirs[i] * px;
    float a = invD(vUv + o), b = invD(vUv - o);
    // second derivative of inverse depth is ~0 on planes -> only true creases/silhouettes
    de = max(de, abs(a + b - 2.0 * w0) / max(w0, 1e-6));
    vec3 na = nrm(vUv + o), nb = nrm(vUv - o);
    ne = max(ne, 1.0 - dot(na, nb));
  }
  float edge = max(smoothstep(depthThresh, depthThresh * 2.2, de), smoothstep(normalThresh, normalThresh * 1.8, ne));
  // no world ink on top of characters standing in front
  if (dM < dW * 0.985) edge = 0.0;
  float f = smoothstep(fogNear, fogFar, dW);
  vec3 ink = mix(inkColor, fogColor, f * 0.85);
  edge *= inkStrength * (1.0 - f * 0.6);
  outColor = vec4(mix(col, ink, clamp(edge, 0.0, 1.0)), 1.0);
}`;

const DOF_FS = /* glsl */`
precision highp float;
in vec2 vUv; out vec4 outColor;
uniform sampler2D tColor; uniform sampler2D tDepth; uniform vec2 res; uniform float focus; uniform float aperture; uniform float maxCoc; uniform float nearBlur;
${COMMON}
float coc(float d){
  float far_ = max(0.0, (d - focus) / d) * aperture;
  float near_ = max(0.0, (focus - d) / focus) * aperture * nearBlur;
  return min(maxCoc, far_ + near_);
}
void main(){
  float c0 = coc(linDepth(texture(tDepth, vUv).r));
  vec3 acc = texture(tColor, vUv).rgb; float wsum = 1.0;
  if (c0 > 0.5) {
    const int N = 36;
    for (int i = 0; i < N; i++) {
      float fi = float(i) + 0.5;
      float r = sqrt(fi / float(N)) * c0;
      float th = fi * 2.39996;
      vec2 o = vec2(cos(th), sin(th)) * r / res;
      vec2 uv = vUv + o;
      float cs = coc(linDepth(texture(tDepth, uv).r));
      float w = smoothstep(r - 1.5, r + 0.5, cs); // sample's own blur must reach us
      acc += texture(tColor, uv).rgb * w; wsum += w;
    }
  }
  outColor = vec4(acc / wsum, c0);
}`;

const FINAL_FS = /* glsl */`
precision highp float;
in vec2 vUv; out vec4 outColor;
uniform sampler2D tSharp; uniform sampler2D tBlur; uniform sampler2D tDepth; uniform vec2 res;
uniform float focus; uniform float aperture; uniform float maxCoc; uniform float nearBlur;
uniform float exposure; uniform float contrast; uniform float saturation;
uniform vec3 lift; uniform vec3 shadowTint; uniform vec3 highTint; uniform float time; uniform float fade;
uniform vec3 fadeColor; uniform float vignette;
${COMMON}
float coc(float d){
  float far_ = max(0.0, (d - focus) / d) * aperture;
  float near_ = max(0.0, (focus - d) / focus) * aperture * nearBlur;
  return min(maxCoc, far_ + near_);
}
vec3 toSRGB(vec3 c){ return mix(c * 12.92, 1.055 * pow(c, vec3(1.0/2.4)) - 0.055, step(0.0031308, c)); }
float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233)) + time) * 43758.5453); }
void main(){
  vec3 sharp = texture(tSharp, vUv).rgb;
  vec3 blur = texture(tBlur, vUv).rgb;
  float c = coc(linDepth(texture(tDepth, vUv).r));
  vec3 col = mix(sharp, blur, smoothstep(0.6, 2.5, c));
  col *= exposure;
  col = 1.0 - exp(-col * 1.15);          // soft shoulder, keeps saturation
  col = toSRGB(clamp(col, 0.0, 1.0));
  float l = dot(col, vec3(0.299, 0.587, 0.114));
  col = mix(vec3(l), col, saturation);
  col = (col - 0.5) * contrast + 0.5;
  l = clamp(dot(col, vec3(0.299, 0.587, 0.114)), 0.0, 1.0);
  col += shadowTint * pow(1.0 - l, 2.0) + highTint * l * l;
  col = lift + col * (1.0 - lift);
  vec2 q = vUv - 0.5; col *= 1.0 - vignette * dot(q, q) * 1.6;
  col = mix(col, fadeColor, fade);
  col += (hash(vUv * res) - 0.5) / 255.0;
  outColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}`;

function quad(fs, uniforms) {
  const m = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: fs, uniforms, glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m);
  mesh.frustumCulled = false;
  const sc = new THREE.Scene(); sc.add(mesh);
  return { m, sc };
}

export class Pipeline {
  constructor(renderer, W, H) {
    this.r = renderer; this.W = W; this.H = H;
    const mk = (w, h, depth, type = THREE.HalfFloatType) => {
      const rt = new THREE.WebGLRenderTarget(w, h, { type, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
      if (depth) { rt.depthTexture = new THREE.DepthTexture(w, h); rt.depthTexture.type = THREE.UnsignedIntType; }
      return rt;
    };
    this.rtMain = mk(W, H, true);
    this.rtNorm = mk(W, H, true, THREE.UnsignedByteType);
    this.rtInk = mk(W, H, false);
    this.rtBlur = mk(W >> 1, H >> 1, false);
    this.normalMat = new THREE.MeshNormalMaterial();
    const camU = () => ({ near: { value: 0.1 }, far: { value: 1000 } });
    this.ink = quad(INK_FS, Object.assign(camU(), {
      tColor: { value: this.rtMain.texture }, tDepthMain: { value: this.rtMain.depthTexture },
      tNormal: { value: this.rtNorm.texture }, tDepthWorld: { value: this.rtNorm.depthTexture },
      res: { value: new THREE.Vector2(W, H) }, lineW: { value: 3.0 }, inkColor: { value: new THREE.Color('#2a1a33') },
      fogColor: { value: new THREE.Color('#ffffff') }, fogNear: { value: 30 }, fogFar: { value: 200 }, inkStrength: { value: 1 },
      depthThresh: { value: 0.035 }, normalThresh: { value: 0.3 },
    }));
    const dofU = () => ({ focus: { value: 5 }, aperture: { value: 12 }, maxCoc: { value: 14 }, nearBlur: { value: 0.0 } });
    this.dof = quad(DOF_FS, Object.assign(camU(), dofU(), {
      tColor: { value: this.rtInk.texture }, tDepth: { value: this.rtMain.depthTexture }, res: { value: new THREE.Vector2(W >> 1, H >> 1) },
    }));
    this.fin = quad(FINAL_FS, Object.assign(camU(), dofU(), {
      tSharp: { value: this.rtInk.texture }, tBlur: { value: this.rtBlur.texture }, tDepth: { value: this.rtMain.depthTexture },
      res: { value: new THREE.Vector2(W, H) }, exposure: { value: 1 }, contrast: { value: 1.08 }, saturation: { value: 1.25 },
      lift: { value: new THREE.Color(0.05, 0.035, 0.08) }, shadowTint: { value: new THREE.Vector3(-0.02, -0.005, 0.05) },
      highTint: { value: new THREE.Vector3(0.03, 0.015, -0.02) }, time: { value: 0 }, fade: { value: 0 }, fadeColor: { value: new THREE.Color(0, 0, 0) },
      vignette: { value: 0 },
    }));
    this.orthoCam = new THREE.Camera();
  }

  // look: { focus, aperture, maxCoc, nearBlur, exposure, contrast, saturation, lift, shadowTint, highTint, ink: {...} }
  render(scene, camera, look, t) {
    const r = this.r;
    const cam = camera;
    for (const q of [this.ink, this.dof, this.fin]) { q.m.uniforms.near.value = cam.near; q.m.uniforms.far.value = cam.far; }
    // 1. beauty
    r.setRenderTarget(this.rtMain); r.setClearColor(look.clear || 0x000000, 1); r.clear(); r.render(scene, cam);
    // 2. world-only normals + depth (hide cards, sky, particles)
    const hidden = [];
    scene.traverse(o => { if (o.visible && (o.userData.isCard || o.userData.noInk)) { o.visible = false; hidden.push(o); } });
    const bg = scene.background; scene.background = null;
    const fog = scene.fog; scene.fog = null;
    scene.overrideMaterial = this.normalMat;
    const sm = r.shadowMap.enabled; r.shadowMap.enabled = false;
    r.setRenderTarget(this.rtNorm); r.setClearColor(0x8080ff, 1); r.clear(); r.render(scene, cam);
    r.shadowMap.enabled = sm;
    scene.overrideMaterial = null; scene.background = bg; scene.fog = fog;
    for (const o of hidden) o.visible = true;
    // 3. ink
    const iu = this.ink.m.uniforms, L = look.ink || {};
    iu.lineW.value = (L.width ?? 3.2) * this.W / 1080;
    iu.inkColor.value.set(L.color || '#2a1a33');
    iu.fogColor.value.copy(fog ? fog.color : new THREE.Color(1, 1, 1));
    iu.fogNear.value = fog && fog.near != null ? fog.near : 60; iu.fogFar.value = fog && fog.far != null ? fog.far : 400;
    iu.inkStrength.value = L.strength ?? 0.92;
    iu.depthThresh.value = L.depthThresh ?? 0.03; iu.normalThresh.value = L.normalThresh ?? 0.28;
    r.setRenderTarget(this.rtInk); r.render(this.ink.sc, this.orthoCam);
    // 4. dof (half res)
    for (const q of [this.dof, this.fin]) {
      const u = q.m.uniforms;
      u.focus.value = look.focus ?? 6; u.aperture.value = (look.aperture ?? 10) * (q === this.dof ? 0.5 : 1) * this.W / 1080;
      u.maxCoc.value = (look.maxCoc ?? 16) * (q === this.dof ? 0.5 : 1) * this.W / 1080; u.nearBlur.value = look.nearBlur ?? 0.0;
    }
    r.setRenderTarget(this.rtBlur); r.render(this.dof.sc, this.orthoCam);
    // 5. grade to screen
    const f = this.fin.m.uniforms;
    f.exposure.value = look.exposure ?? 1; f.contrast.value = look.contrast ?? 1.08; f.saturation.value = look.saturation ?? 1.28;
    f.lift.value.set(...(look.lift || [0.05, 0.035, 0.08]));
    f.shadowTint.value.set(...(look.shadowTint || [-0.02, -0.005, 0.05]));
    f.highTint.value.set(...(look.highTint || [0.03, 0.015, -0.02]));
    f.time.value = t; f.fade.value = look.fade || 0; f.fadeColor.value.set(look.fadeColor || '#000000'); f.vignette.value = look.vignette || 0;
    r.setRenderTarget(null); r.render(this.fin.sc, this.orthoCam);
  }
}
