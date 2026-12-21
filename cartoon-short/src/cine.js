// Cinematic renderer ("cine"): a story opts in with `export const PIPELINE = 'cine'`.
//
//   scene (HDR, 4x MSAA, optionally averaged over sub-frames for motion blur and anti-aliasing)
//     -> half-res ambient occlusion, bilaterally blurred
//     -> half-res god rays from the sun
//     -> pre pass: camera motion blur x AO + rays
//     -> half-res depth of field with highlight-weighted bokeh (far field, plus an optional near field)
//     -> bloom pyramid
//     -> final: filmic tone map, grade, chromatic aberration, vignette, grain
//
// Everything stays in linear HDR until the final pass, so bright highlights bloom and bokeh properly.
// The class mirrors post.js: render(scene, camera, look, t) draws one frame to the canvas.
import * as THREE from 'three';

const VS = /* glsl */`out vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
// The HDR buffers are half float (max 65504). A glossy highlight under a strong spot (gold trophy, glass) can
// overflow that to Inf, and a single Inf pixel turns into NaN in the bloom pyramid and then spreads into a big black
// block (frame 344 of the Pickles film, only visible at 1080p with K=12 sub-frames). So every read of an HDR buffer
// goes through safe(): NaN -> 0, anything beyond +-HDRMAX is limited. 1000 is far above anything the grade can show
// (the tonemap is white long before that, and the bloom's Karis average is flat beyond ~50), so nothing visible changes.
const HEAD = /* glsl */`precision highp float; in vec2 vUv; out vec4 outColor;
const float HDRMAX = 1000.0;
vec3 safe(vec3 c){
  bvec3 nan = greaterThan(floatBitsToUint(c) & uvec3(0x7FFFFFFFu), uvec3(0x7F800000u));
  return mix(clamp(c, vec3(-HDRMAX), vec3(HDRMAX)), vec3(0.0), nan);
}`;
const COMMON = /* glsl */`
uniform float near; uniform float far;
float linDepth(float d){ float z = d * 2.0 - 1.0; return 2.0 * near * far / (far + near - z * (far - near)); }
float luma(vec3 c){ return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
float hash12(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
`;

// ---------------------------------------------------------------- ambient occlusion (hemisphere samples in view space)
const AO_FS = HEAD + COMMON + /* glsl */`
uniform sampler2D tDepth; uniform vec2 res; uniform mat4 proj; uniform mat4 projInv; uniform float radius; uniform float intensity;
vec3 viewPos(vec2 uv){ float d = texture(tDepth, uv).r; vec4 p = projInv * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0); return p.xyz / p.w; }
void main(){
  float d0 = texture(tDepth, vUv).r;
  if (d0 >= 0.99999) { outColor = vec4(1.0); return; }
  vec3 P = viewPos(vUv);
  vec2 px = 1.0 / res;
  vec3 Pr = viewPos(vUv + vec2(px.x, 0.0)), Pl = viewPos(vUv - vec2(px.x, 0.0));
  vec3 Pu = viewPos(vUv + vec2(0.0, px.y)), Pd = viewPos(vUv - vec2(0.0, px.y));
  vec3 dx = abs(Pr.z - P.z) < abs(P.z - Pl.z) ? Pr - P : P - Pl;
  vec3 dy = abs(Pu.z - P.z) < abs(P.z - Pd.z) ? Pu - P : P - Pd;
  vec3 N = normalize(cross(dx, dy)); if (N.z < 0.0) N = -N;
  float rpx = clamp(radius / max(-P.z, 0.05) * proj[1][1] * 0.5 * res.y, 3.0, res.y * 0.2);
  float ang = 6.2831853 * ign(gl_FragCoord.xy);
  float occ = 0.0;
  const int S = 16;
  for (int i = 0; i < S; i++) {
    float fi = (float(i) + 0.5) / float(S);
    float a = ang + float(i) * 2.39996;
    vec2 uv = vUv + vec2(cos(a), sin(a)) * (fi * fi * rpx + 1.5) * px;
    if (texture(tDepth, uv).r >= 0.99999) continue;
    vec3 v = viewPos(uv) - P;
    float dist = length(v);
    occ += max(0.0, dot(N, v) / (dist + 1e-4) - 0.12) * (1.0 - smoothstep(radius * 0.5, radius * 1.3, dist));
  }
  outColor = vec4(vec3(1.0 - clamp(occ / float(S) * intensity, 0.0, 1.0)), 1.0);
}`;

const AOBLUR_FS = HEAD + COMMON + /* glsl */`
uniform sampler2D tAO; uniform sampler2D tDepth; uniform vec2 dir; // dir = texel step along the blur axis
void main(){
  float dc = linDepth(texture(tDepth, vUv).r);
  float sum = 0.0, ws = 0.0;
  for (int i = -4; i <= 4; i++) {
    vec2 uv = vUv + dir * float(i);
    float d = linDepth(texture(tDepth, uv).r);
    float w = exp(-float(i * i) / 10.0) * exp(-abs(d - dc) / (0.04 * dc + 0.02));
    sum += texture(tAO, uv).r * w; ws += w;
  }
  outColor = vec4(vec3(sum / ws), 1.0);
}`;

// ---------------------------------------------------------------- god rays: radial march toward the sun through the sky mask
const RAYS_FS = HEAD + COMMON + /* glsl */`
uniform sampler2D tScene; uniform sampler2D tDepth; uniform vec2 sunUV; uniform float density; uniform float decay; uniform float thresh;
void main(){
  vec2 dv = (sunUV - vUv) * density / 48.0;
  vec2 uv = vUv; float w = 1.0; vec3 acc = vec3(0.0);
  float j = ign(gl_FragCoord.xy);
  uv += dv * j;
  for (int i = 0; i < 48; i++) {
    uv += dv;
    if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) break;
    float sky = step(0.99999, texture(tDepth, uv).r);
    vec3 c = safe(texture(tScene, uv).rgb);
    acc += c * sky * max(0.0, luma(c) - thresh) / max(luma(c), 1e-3) * w;
    w *= decay;
  }
  outColor = vec4(acc / 48.0, 1.0);
}`;

// ---------------------------------------------------------------- pre pass: motion blur from camera movement x AO + rays
const PRE_FS = HEAD + COMMON + /* glsl */`
uniform sampler2D tScene; uniform sampler2D tDepth; uniform sampler2D tAO; uniform sampler2D tRays;
uniform mat4 invViewProj; uniform mat4 prevViewProj; uniform float mb; uniform vec2 res;
uniform float mbCenter; uniform float mbMax; uniform float mbTaps;
uniform float aoStrength; uniform vec3 rayColor; uniform float rayStrength;
void main(){
  float d = texture(tDepth, vUv).r;
  vec3 col = safe(texture(tScene, vUv).rgb);
  if (mb > 0.0) {
    vec4 w = invViewProj * vec4(vUv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0); w /= w.w;
    vec4 pc = prevViewProj * w;
    vec2 vel = (pc.xy / pc.w * 0.5 + 0.5 - vUv) * mb;
    float l = length(vel * res);
    if (l > 1.0) {
      float cap = mbMax * res.x / 1080.0;
      if (l > cap) { vel *= cap / l; l = cap; }
      int n = int(clamp(l * 0.5, 2.0, mbTaps));
      vec3 acc = vec3(0.0); float jit = ign(gl_FragCoord.xy);
      for (int i = 0; i < 24; i++) {
        if (i >= n) break;
        acc += safe(texture(tScene, vUv + vel * ((float(i) + jit) / float(n) - mbCenter)).rgb);
      }
      col = acc / float(n);
    }
  }
  col *= mix(1.0, texture(tAO, vUv).r, aoStrength);
  col += texture(tRays, vUv).rgb * rayColor * rayStrength;
  outColor = vec4(col, 1.0);
}`;

// ---------------------------------------------------------------- depth of field (half res)
const COC = /* glsl */`
uniform float focus; uniform float aperture; uniform float maxCoc; uniform float nearBlur; uniform float bokeh;
float coc(float d){
  float far_ = max(0.0, (d - focus) / d) * aperture;
  float near_ = max(0.0, (focus - d) / focus) * aperture * nearBlur;
  return min(maxCoc, far_ + near_);
}
float nearCoc(float d){ return min(maxCoc, max(0.0, (focus - d) / focus) * aperture * nearBlur); }`;

const DOF_FS = HEAD + COMMON + COC + /* glsl */`
uniform sampler2D tColor; uniform sampler2D tDepth; uniform vec2 res;
float bw(vec3 c){ return 1.0 + min(luma(c), 24.0) * bokeh; }   // bright points become bright discs
void main(){
  float c0 = coc(linDepth(texture(tDepth, vUv).r));
  vec3 s0 = texture(tColor, vUv).rgb;
  vec3 acc = s0 * bw(s0); float wsum = bw(s0);
  if (c0 > 0.5) {
    int n = int(clamp(c0 * 3.0, 8.0, 72.0));
    float rot = 6.2831853 * ign(gl_FragCoord.xy);
    for (int i = 0; i < 72; i++) {
      if (i >= n) break;
      float fi = float(i) + 0.5;
      float r = sqrt(fi / float(n)) * c0;
      float th = fi * 2.39996 + rot;
      vec2 uv = vUv + vec2(cos(th), sin(th)) * r / res;
      float cs = coc(linDepth(texture(tDepth, uv).r));
      vec3 c = texture(tColor, uv).rgb;
      float w = smoothstep(r - 1.5, r + 0.5, cs) * bw(c);   // a sample only counts if its own blur reaches this pixel
      acc += c * w; wsum += w;
    }
  }
  outColor = vec4(acc / wsum, c0);
}`;

// foreground blur: out-of-focus objects in front spread over what is behind them
const NEAR_FS = HEAD + COMMON + COC + /* glsl */`
uniform sampler2D tColor; uniform sampler2D tDepth; uniform vec2 res;
void main(){
  vec3 acc = vec3(0.0); float a = 0.0; float rot = 6.2831853 * ign(gl_FragCoord.xy);
  const int N = 48;
  for (int i = 0; i < N; i++) {
    float fi = float(i) + 0.5;
    float r = sqrt(fi / float(N)) * maxCoc;
    float th = fi * 2.39996 + rot;
    vec2 o = vec2(cos(th), sin(th)) * r;
    vec2 uv = vUv + o / res;
    float cs = nearCoc(linDepth(texture(tDepth, uv).r));
    float w = smoothstep(r - 1.5, r + 0.5, cs);
    acc += texture(tColor, uv).rgb * w; a += w;
  }
  outColor = vec4(acc / max(a, 1e-4), clamp(a / float(N) * 1.6, 0.0, 1.0));
}`;

// ---------------------------------------------------------------- bloom (13-tap down, tent up)
const BDOWN_FS = HEAD + /* glsl */`
uniform sampler2D tSrc; uniform vec2 texel; uniform float first; uniform float threshold; uniform float knee;
float lum(vec3 c){ return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
vec3 T(vec2 o){ return safe(texture(tSrc, vUv + o * texel).rgb); }
vec3 prefilter(vec3 c){
  float br = max(c.r, max(c.g, c.b));
  float rq = clamp(br - threshold + knee, 0.0, 2.0 * knee); rq = rq * rq / (4.0 * knee + 1e-4);
  return c * max(rq, br - threshold) / max(br, 1e-4);
}
void main(){
  vec3 A = T(vec2(-2,-2)), B = T(vec2(0,-2)), C = T(vec2(2,-2)), D = T(vec2(-1,-1)), E = T(vec2(1,-1));
  vec3 F = T(vec2(-2,0)), G = T(vec2(0,0)), H = T(vec2(2,0)), I = T(vec2(-1,1)), J = T(vec2(1,1));
  vec3 K = T(vec2(-2,2)), L = T(vec2(0,2)), M = T(vec2(2,2));
  vec3 g0 = (D + E + I + J) * 0.25, g1 = (A + B + F + G) * 0.25, g2 = (B + C + G + H) * 0.25, g3 = (F + G + K + L) * 0.25, g4 = (G + H + L + M) * 0.25;
  vec3 o;
  if (first > 0.5) {
    g0 = prefilter(g0); g1 = prefilter(g1); g2 = prefilter(g2); g3 = prefilter(g3); g4 = prefilter(g4);
    // Karis average: one blazing pixel must not flicker the whole bloom
    o = g0 * 0.5 / (1.0 + lum(g0)) + (g1 / (1.0 + lum(g1)) + g2 / (1.0 + lum(g2)) + g3 / (1.0 + lum(g3)) + g4 / (1.0 + lum(g4))) * 0.125;
    o *= 1.0 + lum(o);
  } else o = g0 * 0.5 + (g1 + g2 + g3 + g4) * 0.125;
  outColor = vec4(o, 1.0);
}`;
const BUP_FS = HEAD + /* glsl */`
uniform sampler2D tLow; uniform sampler2D tHigh; uniform vec2 texel; uniform float scatter;
vec3 T(vec2 o){ return texture(tLow, vUv + o * texel).rgb; }
void main(){
  vec3 t = T(vec2(-1,1)) + T(vec2(1,1)) + T(vec2(-1,-1)) + T(vec2(1,-1)) + (T(vec2(0,1)) + T(vec2(0,-1)) + T(vec2(-1,0)) + T(vec2(1,0))) * 2.0 + T(vec2(0,0)) * 4.0;
  outColor = vec4(texture(tHigh, vUv).rgb + t / 16.0 * scatter, 1.0);
}`;

// ---------------------------------------------------------------- final composite
const FINAL_FS = HEAD + COMMON + COC + /* glsl */`
uniform sampler2D tSharp; uniform sampler2D tBlur; uniform sampler2D tNear; uniform sampler2D tDepth; uniform sampler2D tBloom;
uniform vec2 res; uniform float useNear;
uniform float exposure; uniform float contrast; uniform float saturation; uniform float bloomK; uniform vec3 bloomTint;
uniform vec3 lift; uniform vec3 gammaC; uniform vec3 gain; uniform vec3 shadowTint; uniform vec3 highTint;
uniform float time; uniform float fade; uniform vec3 fadeColor; uniform float vignette; uniform float grain; uniform float ca; uniform float tonemap; uniform float dbg; uniform sampler2D tAO;
const mat3 ACESIn = mat3(vec3(0.59719, 0.07600, 0.02840), vec3(0.35458, 0.90834, 0.13383), vec3(0.04823, 0.01566, 0.83777));
const mat3 ACESOut = mat3(vec3(1.60475, -0.10208, -0.00327), vec3(-0.53108, 1.10813, -0.07276), vec3(-0.07367, -0.00605, 1.07602));
vec3 aces(vec3 c){
  c = ACESIn * c;
  vec3 a = c * (c + 0.0245786) - 0.000090537, b = c * (0.983729 * c + 0.4329510) + 0.238081;
  return clamp(ACESOut * (a / b), 0.0, 1.0);
}
vec3 neutral(vec3 color){
  const float startC = 0.76; const float desat = 0.15;
  float x = min(color.r, min(color.g, color.b));
  float offset = x < 0.08 ? x - 6.25 * x * x : 0.04;
  color -= offset;
  float peak = max(color.r, max(color.g, color.b));
  if (peak < startC) return color;
  const float d = 1.0 - startC;
  float np = 1.0 - d * d / (peak + d - startC);
  color *= np / peak;
  float g = 1.0 - 1.0 / (desat * (peak - np) + 1.0);
  return mix(color, vec3(np), g);
}
vec3 toSRGB(vec3 c){ return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
vec3 sceneAt(vec2 uv){
  vec3 sharp = texture(tSharp, uv).rgb;
  vec3 blur = texture(tBlur, uv).rgb;
  float c = coc(linDepth(texture(tDepth, uv).r));
  vec3 col = mix(sharp, blur, smoothstep(0.6, 2.5, c));
  if (useNear > 0.5) { vec4 n = texture(tNear, uv); col = mix(col, n.rgb, n.a); }
  return col;
}
void main(){
  vec2 q = vUv - 0.5;
  vec3 col;
  if (dbg > 5.5) {   // 6: circle of confusion in pixels, from the depth of the LAST sub-frame (what the DOF and the sharp/blur mix use). red = behind the focus plane, blue = in front, brightness = size
    float dd = linDepth(texture(tDepth, vUv).r);
    float far_ = max(0.0, (dd - focus) / dd) * aperture, near_ = max(0.0, (focus - dd) / focus) * aperture * max(nearBlur, 0.0);
    float cc = min(maxCoc, far_ + near_);
    float mixk = smoothstep(0.6, 2.5, coc(dd));
    outColor = vec4(far_ >= near_ ? vec3(cc / maxCoc * 4.0, 0.0, 0.0) + vec3(mixk * 0.0) : vec3(0.0, 0.0, cc / maxCoc * 4.0), 1.0); return;
  }
  if (dbg > 4.5) {   // 5: pre-pass output health. magenta = NaN/Inf, yellow = above 1000, cyan = above 60 (these three are what poisons the bloom chain)
    vec3 d = texture(tSharp, vUv).rgb;
    uvec3 b = floatBitsToUint(d) & uvec3(0x7F800000u);
    bool bad = any(equal(b, uvec3(0x7F800000u)));
    float m = max(d.r, max(d.g, d.b));
    outColor = vec4(bad ? vec3(1.0, 0.0, 1.0) : m > 1000.0 ? vec3(1.0, 1.0, 0.0) : m > 60.0 ? vec3(0.0, 1.0, 1.0) : toSRGB(d / (1.0 + d)) * 0.5, 1.0); return;
  }
  if (dbg > 0.5) {   // look-dev views: 1 scene, 2 AO, 3 depth, 4 bloom, 5 non-finite pixels
    vec3 d = dbg < 1.5 ? texture(tSharp, vUv).rgb : dbg < 2.5 ? texture(tAO, vUv).rgb : dbg < 3.5 ? vec3(pow(texture(tDepth, vUv).r, 40.0)) : texture(tBloom, vUv).rgb;
    outColor = vec4(toSRGB(d / (1.0 + d)), 1.0); return;
  }
  if (ca > 0.0) {
    vec2 o = normalize(q + 1e-5) * (dot(q, q) / 0.5) * ca / res;   // ca pixels at the corners, none in the middle
    col = vec3(sceneAt(vUv + o).r, sceneAt(vUv).g, sceneAt(vUv - o).b);
  } else col = sceneAt(vUv);
  col += texture(tBloom, vUv).rgb * bloomTint * bloomK;
  col *= exposure;
  col = tonemap < 0.5 ? aces(col) : neutral(col);
  col = toSRGB(col);
  float l = dot(col, vec3(0.2126, 0.7152, 0.0722));
  col = mix(vec3(l), col, saturation);
  col = (col - 0.5) * contrast + 0.5;
  l = clamp(dot(col, vec3(0.2126, 0.7152, 0.0722)), 0.0, 1.0);
  col += shadowTint * pow(1.0 - l, 2.0) + highTint * l * l;
  col = pow(max(col * gain + lift, 0.0), 1.0 / gammaC);
  col *= 1.0 - vignette * smoothstep(0.15, 0.95, length(q * vec2(1.0, 0.8)) * 1.6);
  float g = hash12(vUv * res + time * 61.0) + hash12(vUv * res * 1.37 + time * 17.0) - 1.0;
  col += g * grain * (0.55 + 0.45 * (1.0 - l)) + (hash12(vUv * res + 3.7) - 0.5) / 255.0;
  col = mix(col, fadeColor, fade);
  outColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}`;

const ACCUM_FS = HEAD + /* glsl */`uniform sampler2D tSrc; uniform float weight; void main(){ outColor = vec4(safe(texture(tSrc, vUv).rgb) * weight, 1.0); }`;

function quad(fs, uniforms, extra = {}) {
  const m = new THREE.ShaderMaterial(Object.assign({ vertexShader: VS, fragmentShader: fs, uniforms, glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false }, extra));
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m); mesh.frustumCulled = false;
  const sc = new THREE.Scene(); sc.add(mesh);
  return { m, sc, u: uniforms };
}
const U = v => ({ value: v });
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };

export class CinePipeline {
  constructor(renderer, W, H, opts = {}) {
    this.r = renderer; this.W = W; this.H = H; this.cine = true; this.profile = !!opts.profile; this.prof = {};
    const rt = (w, h, depth = false, samples = 0) => {
      const t = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, samples });
      if (depth) { t.depthTexture = new THREE.DepthTexture(w, h); t.depthTexture.type = THREE.UnsignedIntType; }
      return t;
    };
    const hw = W >> 1, hh = H >> 1;
    this.rtScene = rt(W, H, true, opts.msaa ?? 4);
    this.rtAccum = rt(W, H);
    this.rtPre = rt(W, H);
    this.rtAO = rt(hw, hh); this.rtAO2 = rt(hw, hh);
    this.rtRays = rt(hw, hh);
    this.rtDof = rt(hw, hh); this.rtNear = rt(hw, hh);
    this.down = []; this.up = [];
    for (let i = 1; i <= 5; i++) { const w = Math.max(2, W >> (i + 1)), h = Math.max(2, H >> (i + 1)); this.down.push(rt(w, h)); this.up.push(rt(w, h)); }
    const cam = () => ({ near: U(0.1), far: U(1000) });
    const half = new THREE.Vector2(hw, hh), full = new THREE.Vector2(W, H);
    const dofU = () => ({ focus: U(5), aperture: U(12), maxCoc: U(14), nearBlur: U(0), bokeh: U(0.6) });
    this.ao = quad(AO_FS, Object.assign(cam(), { tDepth: U(this.rtScene.depthTexture), res: U(half), proj: U(new THREE.Matrix4()), projInv: U(new THREE.Matrix4()), radius: U(0.7), intensity: U(1.6) }));
    this.aoBlur = quad(AOBLUR_FS, Object.assign(cam(), { tAO: U(null), tDepth: U(this.rtScene.depthTexture), dir: U(new THREE.Vector2()) }));
    this.rays = quad(RAYS_FS, { tScene: U(null), tDepth: U(this.rtScene.depthTexture), sunUV: U(new THREE.Vector2(0.5, 0.5)), density: U(0.95), decay: U(0.965), thresh: U(0.9) });
    this.pre = quad(PRE_FS, Object.assign(cam(), {
      tScene: U(null), tDepth: U(this.rtScene.depthTexture), tAO: U(this.rtAO.texture), tRays: U(this.rtRays.texture),
      invViewProj: U(new THREE.Matrix4()), prevViewProj: U(new THREE.Matrix4()), mb: U(0), mbCenter: U(0.35), mbMax: U(60), mbTaps: U(16), res: U(full), aoStrength: U(0.8), rayColor: U(new THREE.Color(1, 0.8, 0.5)), rayStrength: U(0),
    }));
    this.dof = quad(DOF_FS, Object.assign(cam(), dofU(), { tColor: U(this.rtPre.texture), tDepth: U(this.rtScene.depthTexture), res: U(half) }));
    this.near = quad(NEAR_FS, Object.assign(cam(), dofU(), { tColor: U(this.rtPre.texture), tDepth: U(this.rtScene.depthTexture), res: U(half) }));
    this.bdown = quad(BDOWN_FS, { tSrc: U(null), texel: U(new THREE.Vector2()), first: U(0), threshold: U(1.0), knee: U(0.5) });
    this.bup = quad(BUP_FS, { tLow: U(null), tHigh: U(null), texel: U(new THREE.Vector2()), scatter: U(0.7) });
    this.fin = quad(FINAL_FS, Object.assign(cam(), dofU(), {
      tSharp: U(this.rtPre.texture), tBlur: U(this.rtDof.texture), tNear: U(this.rtNear.texture), tDepth: U(this.rtScene.depthTexture), tBloom: U(this.up[0].texture),
      res: U(full), useNear: U(0), exposure: U(1), contrast: U(1.05), saturation: U(1.05), bloomK: U(0.12), bloomTint: U(new THREE.Color(1, 0.9, 0.78)),
      lift: U(new THREE.Color(0, 0, 0)), gammaC: U(new THREE.Color(1, 1, 1)), gain: U(new THREE.Color(1, 1, 1)),
      shadowTint: U(new THREE.Vector3()), highTint: U(new THREE.Vector3()),
      time: U(0), fade: U(0), fadeColor: U(new THREE.Color(0, 0, 0)), vignette: U(0.25), grain: U(0.018), ca: U(0.6), tonemap: U(0), dbg: U(0), tAO: U(this.rtAO.texture),
    }));
    this.accum = quad(ACCUM_FS, { tSrc: U(this.rtScene.texture), weight: U(1) }, { blending: THREE.AdditiveBlending, transparent: true });
    this.orthoCam = new THREE.Camera();
    this._mark = performance.now();
  }

  _t(name) {                       // profiling: wait for the GPU, then log the time since the last mark
    if (!this.profile) return;
    this.r.getContext().finish();
    const now = performance.now(); this.prof[name] = (this.prof[name] || 0) + now - this._mark; this._mark = now;
  }
  _pass(q, target) { this.r.setRenderTarget(target); this.r.render(q.sc, this.orthoCam); }

  // One sub-frame of the beauty pass. With K sub-frames they are averaged in HDR (motion blur and AA from real motion).
  beauty(scene, camera, look, { k = 0, K = 1, jitter = false } = {}) {
    const r = this.r;
    if (k === 0 && this.profile) { this.r.getContext().finish(); this._mark = performance.now(); this.prof = {}; }
    if (jitter) { const j = [halton(k + 1, 2) - 0.5, halton(k + 1, 3) - 0.5]; camera.setViewOffset(this.W, this.H, j[0], j[1], this.W, this.H); }
    r.setRenderTarget(this.rtScene); r.setClearColor(look.clear ?? 0x000000, 1); r.clear(); r.render(scene, camera);
    if (jitter) camera.clearViewOffset();
    this._t('scene');
    if (K > 1) {
      this.accum.u.weight.value = 1 / K;
      r.setRenderTarget(this.rtAccum);
      if (k === 0) { r.setClearColor(0x000000, 1); r.clear(); }
      const ac = r.autoClear; r.autoClear = false;     // additive: must not wipe what earlier sub-frames put there
      r.render(this.accum.sc, this.orthoCam); r.autoClear = ac;
      this._t('accum');
    }
  }

  // All post work after the last sub-frame; writes the finished frame to the canvas.
  finish(scene, camera, look, t, { K = 1, prevViewProj = null, sunDir = null, fill = null } = {}) {   // fill: sub-frame gap-fill blur (see main.js), a scale on the camera blur

    const r = this.r, W = this.W, H = this.H;
    camera.updateMatrixWorld();
    const proj = camera.projectionMatrix, projInv = proj.clone().invert();
    const view = camera.matrixWorld.clone().invert();
    const vp = proj.clone().multiply(view);
    const src = K > 1 ? this.rtAccum.texture : this.rtScene.texture;
    for (const q of [this.ao, this.aoBlur, this.pre, this.dof, this.near, this.fin]) { q.u.near.value = camera.near; q.u.far.value = camera.far; }
    // ambient occlusion
    const A = look.ao || {};
    this.ao.u.proj.value.copy(proj); this.ao.u.projInv.value.copy(projInv);
    this.ao.u.radius.value = A.radius ?? 0.7; this.ao.u.intensity.value = A.intensity ?? 1.6;
    this._pass(this.ao, this.rtAO); this._t('ao');
    this.aoBlur.u.tAO.value = this.rtAO.texture; this.aoBlur.u.dir.value.set(1 / (W >> 1), 0); this._pass(this.aoBlur, this.rtAO2);
    this.aoBlur.u.tAO.value = this.rtAO2.texture; this.aoBlur.u.dir.value.set(0, 1 / (H >> 1)); this._pass(this.aoBlur, this.rtAO);
    this._t('aoBlur');
    // god rays toward the sun
    const G = look.rays || {}; let rayOn = false;
    if (sunDir && (G.strength ?? 0) > 0) {
      const s = camera.position.clone().addScaledVector(sunDir, 1000).applyMatrix4(vp);
      const behind = new THREE.Vector4().copy(new THREE.Vector4(...camera.position.clone().addScaledVector(sunDir, 1000).toArray(), 1)).applyMatrix4(vp).w <= 0;
      if (!behind) {
        rayOn = true;
        this.rays.u.sunUV.value.set(s.x * 0.5 + 0.5, s.y * 0.5 + 0.5);
        this.rays.u.tScene.value = src; this.rays.u.density.value = G.density ?? 0.95; this.rays.u.decay.value = G.decay ?? 0.965; this.rays.u.thresh.value = G.thresh ?? 0.9;
        this._pass(this.rays, this.rtRays);
      }
    }
    if (!rayOn) { r.setRenderTarget(this.rtRays); r.setClearColor(0x000000, 1); r.clear(); }
    this._t('rays');
    // pre pass
    const P = this.pre.u;
    P.tScene.value = src; P.invViewProj.value.copy(vp).invert();
    P.prevViewProj.value.copy(prevViewProj || vp); P.mb.value = prevViewProj ? (fill ?? look.motionBlur ?? 1) : 0;
    P.mbCenter.value = fill != null ? 0.5 : 0.35; P.mbMax.value = fill != null ? 160 : 60; P.mbTaps.value = fill != null ? 24 : 16;
    P.aoStrength.value = A.strength ?? 0.85; P.rayStrength.value = rayOn ? G.strength : 0; P.rayColor.value.set(G.color || '#ffcf8a');
    this._pass(this.pre, this.rtPre); this._t('pre');
    // depth of field
    const sc = W / 1080;
    const set = (q, half) => {
      const u = q.u, k = half ? 0.5 : 1;
      u.focus.value = look.focus ?? 6; u.aperture.value = (look.aperture ?? 10) * k * sc; u.maxCoc.value = (look.maxCoc ?? 16) * k * sc;
      u.nearBlur.value = look.nearBlur ?? 0; u.bokeh.value = look.bokeh ?? 0.6;
    };
    set(this.dof, true); set(this.near, true); set(this.fin, false);
    this._pass(this.dof, this.rtDof); this._t('dof');
    const useNear = (look.nearBlur ?? 0) > 0;
    if (useNear) { this._pass(this.near, this.rtNear); this._t('near'); }
    // bloom
    const B = look.bloom || {};
    for (let i = 0; i < 5; i++) {
      const from = i === 0 ? this.rtPre : this.down[i - 1], to = this.down[i];
      const u = this.bdown.u; u.tSrc.value = from.texture; u.texel.value.set(1 / from.width, 1 / from.height); u.first.value = i === 0 ? 1 : 0;
      u.threshold.value = B.threshold ?? 1.0; u.knee.value = B.knee ?? 0.5;
      this._pass(this.bdown, to);
    }
    for (let i = 4; i >= 0; i--) {
      const low = i === 4 ? this.down[4] : this.up[i + 1], high = i === 0 ? this.rtPre : this.down[i - 1];
      const hi = i === 0 ? this.down[0] : this.down[i - 1];     // up[i] has the size of down[i]
      const u = this.bup.u; u.tLow.value = low.texture; u.tHigh.value = this.down[i].texture; u.texel.value.set(1 / low.width, 1 / low.height); u.scatter.value = B.scatter ?? 0.75;
      this._pass(this.bup, this.up[i]);
    }
    this._t('bloom');
    // final
    const f = this.fin.u;
    f.useNear.value = useNear ? 1 : 0;
    f.exposure.value = Math.pow(2, look.exposure ?? 0); f.contrast.value = look.contrast ?? 1.05; f.saturation.value = look.saturation ?? 1.05;
    f.bloomK.value = B.strength ?? 0.12; f.bloomTint.value.set(B.tint || '#ffe6c8');
    f.lift.value.set(...(look.lift || [0, 0, 0])); f.gammaC.value.set(...(look.gamma || [1, 1, 1])); f.gain.value.set(...(look.gain || [1, 1, 1]));
    f.shadowTint.value.set(...(look.shadowTint || [0, 0, 0])); f.highTint.value.set(...(look.highTint || [0, 0, 0]));
    f.time.value = t; f.fade.value = look.fade || 0; f.fadeColor.value.set(look.fadeColor || '#000000');
    f.vignette.value = look.vignette ?? 0.25; f.grain.value = look.grain ?? 0.018; f.ca.value = look.ca ?? 0.6; f.tonemap.value = look.tonemap === 'neutral' ? 1 : 0; f.dbg.value = look.debug || 0;
    r.setRenderTarget(null); r.render(this.fin.sc, this.orthoCam);
    this._t('final');
  }

  render(scene, camera, look, t) {
    this.beauty(scene, camera, look);
    this.finish(scene, camera, look, t, { sunDir: look.sunDir });
  }
}
