// Entry: deterministic frame renderer driven by Playwright.
import * as THREE from 'three';
import { Pipeline } from './post.js';
import { CinePipeline } from './cine.js';
import { adaptMotion } from './adaptive.js';
import { drawCaption, buildCaptionGroups, setCaptionStyle } from './captions.js';

const params = new URLSearchParams(location.search);
const OV = params.get('ov') ? Object.fromEntries(params.get('ov').split(',').map(s => { const [k, v] = s.split(':'); return [k, +v]; })) : null;
// which film to play: the original lives in src/ + assets/, later ones in stories/<name>/
const STORY = params.get('story') || 'great-stink';
const STORY_SHOTS = STORY === 'great-stink' ? './shots.js' : `/stories/${STORY}/shots.js`;
const STORY_TIMING = STORY === 'great-stink' ? '/assets/timing.json' : `/stories/${STORY}/assets/timing.json`;
const W = +(params.get('w') || 1080), H = +(params.get('h') || 1920);
export const FPS = 30;

const canvas = document.createElement('canvas'); canvas.width = W; canvas.height = H;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
renderer.toneMapping = THREE.NoToneMapping;
let pipe = null;   // chosen per story in setup(): the ink pipeline (post.js) or the cinematic one (cine.js)
const out = document.createElement('canvas'); out.width = W; out.height = H;
const octx = out.getContext('2d');
document.body.appendChild(out);
out.style.width = (W / 3) + 'px';

const camera = new THREE.PerspectiveCamera(45, W / H, 0.1, 1500);
let shots = [], timing = null, groups = [], current = null, envCache = new Map();

async function loadFonts() {
  const faces = [
    new FontFace('Fredoka', 'url(/node_modules/@fontsource/fredoka/files/fredoka-latin-700-normal.woff2)', { weight: '700' }),
    new FontFace('Abril Fatface', 'url(/node_modules/@fontsource/abril-fatface/files/abril-fatface-latin-400-normal.woff2)'),
    new FontFace('Unifraktur', 'url(/node_modules/@fontsource/unifrakturmaguntia/files/unifrakturmaguntia-latin-400-normal.woff2)'),
  ];
  for (const f of faces) { await f.load(); document.fonts.add(f); }
}

function getEnv(key, builder) {
  if (!envCache.has(key)) envCache.set(key, builder());
  return envCache.get(key);
}

window.setup = async () => {
  await loadFonts();
  timing = await (await fetch(STORY_TIMING)).json();
  const mod = await import(STORY_SHOTS);
  const { buildShots, FONTS, CAPTIONS } = mod;
  if (mod.PIPELINE === 'cine') {
    renderer.shadowMap.type = mod.SHADOW === 'vsm' ? THREE.VSMShadowMap : THREE.PCFShadowMap;
    pipe = new CinePipeline(renderer, W, H, Object.assign({ profile: params.get('profile') === '1' }, mod.CINE_OPTIONS || {}));
  } else pipe = new Pipeline(renderer, W, H);
  if (mod.preload) await mod.preload({ renderer, W, H });   // async assets (HDR environments...)
  if (CAPTIONS) setCaptionStyle(CAPTIONS);
  if (FONTS) for (const [fam, url, desc] of FONTS) { const f = new FontFace(fam, `url(${url})`, desc || {}); await f.load(); document.fonts.add(f); }
  shots = buildShots(timing);
  groups = buildCaptionGroups(timing.words);
  return { duration: timing.duration, frames: Math.ceil(timing.duration * FPS), shots: shots.map(s => [s.name, s.start.toFixed(2), s.end.toFixed(2)]) };
};

function shotAt(t) {
  for (const s of shots) if (t >= s.start && t < s.end) return s;
  return shots[shots.length - 1];
}

window.renderFrame = (f, opts = {}) => {
  const s = opts.shot ? shots.find(x => x.name === opts.shot) : shotAt(f / FPS);
  const lt = opts.shot ? (opts.lt ?? 0) : f / FPS - s.start;
  const t = opts.shot ? s.start + lt : f / FPS;
  if (current !== s) {
    if (current && current.teardown) current.teardown();
    current = s;
    s.ctx = { camera, getEnv, W, H, renderer };
    s.init(s.ctx);
  }
  const env = s.ctx.env;
  // one state of the world at local time lt (a pure function of time, so it can be sampled at any sub-frame)
  const stateAt = (lt_, t_) => {
    s.update(lt_, s.ctx);
    if (window.__camOv) { const o = window.__camOv; camera.position.set(...o.p); camera.up.set(0, 1, 0); camera.lookAt(...o.t); camera.fov = o.fov; camera.updateProjectionMatrix(); camera.updateMatrixWorld(true); s.look.focus = o.focus ?? camera.position.distanceTo(new THREE.Vector3(...o.t)); }   // debug only: tools/camgrid.mjs
    env.tick(t_);
    const look = Object.assign({}, s.look, s.ctx.lookOverride || {});
    // camera life shared by every shot: a slow push-in, a soft settle right after each cut
    // and a faint drift, so the frame is never perfectly frozen
    if (!look.noCamLife) {
      const fwd = new THREE.Vector3(); camera.getWorldDirection(fwd);
      const fd = look.focus || 5;
      const settle = Math.pow(1 - Math.min(1, lt_ / 0.55), 3) * 0.06 * fd;
      const push = Math.min(Math.max(lt_, 0), 6) * (look.push ?? 0.02) * fd;
      camera.position.addScaledVector(fwd, push - settle);
      camera.position.x += Math.sin(t_ * 0.61) * 0.0025 * fd; camera.position.y += Math.sin(t_ * 0.83 + 1) * 0.0018 * fd;
      camera.updateMatrixWorld();
      look.focus = Math.max(0.3, fd - push + settle);
    }
    if (OV) Object.assign(look, OV);   // debug only: ?ov=subframes:1,maxCoc:0 overrides look values for stills
    return look;
  };
  let look = stateAt(lt, t);
  if (pipe.cine) {
    let K = Math.max(1, look.subframes | 0), shutF = look.shutter ?? 0.5, fill = look.mbFill ?? 0;
    if (look.adaptive) {    // look.adaptive: pick K and shutter for this frame from how far things really move (src/adaptive.js)
      const mb = adaptMotion({ scene: env.scene, camera, stateAt, lt, t, K0: K, shutter0: shutF, W, H, FPS, opts: look.adaptive });
      K = mb.K; shutF = mb.shutter; fill = mb.fill || fill; window.__mb = mb;
      look = stateAt(lt, t);   // the probes moved the world: back to the middle of the frame
      if (opts.adaptOnly) return JSON.stringify(mb);
    }
    const shutter = shutF / FPS;
    if (K > 1) {            // average K moments inside the shutter: real motion blur (objects too) and anti-aliasing
      let dtLast = 0;
      for (let k = 0; k < K; k++) {
        const dt = ((k + 0.5) / K - 0.5) * shutter; dtLast = dt;
        look = stateAt(lt + dt, t + dt);
        pipe.beauty(env.scene, camera, look, { k, K, jitter: true });
      }
      // gap fill (look.mbFill): when the camera moves farther between two sub-frames than a few pixels the K copies show as a
      // stepped ghost. A camera-reprojection blur as long as that gap, centred, welds them into one continuous streak.
      let gapPrev = null;
      if (fill > 0) {
        const gap = shutter / K;
        stateAt(lt + dtLast - gap, t + dtLast - gap); camera.updateMatrixWorld();
        gapPrev = camera.projectionMatrix.clone().multiply(camera.matrixWorld.clone().invert());
        look = stateAt(lt + dtLast, t + dtLast);
      }
      pipe.finish(env.scene, camera, look, t, { K, sunDir: env.sunDir, prevViewProj: gapPrev, fill: fill > 0 ? fill : null });
    } else {
      let prev = null;      // camera-only motion blur from the previous camera pose
      if ((look.motionBlur ?? 0) > 0) {
        stateAt(lt - shutter, t - shutter); camera.updateMatrixWorld();
        prev = camera.projectionMatrix.clone().multiply(camera.matrixWorld.clone().invert());
        look = stateAt(lt, t);
      }
      pipe.beauty(env.scene, camera, look);
      pipe.finish(env.scene, camera, look, t, { prevViewProj: prev, sunDir: env.sunDir });
    }
    if (pipe.profile && opts.shot) console.log('profile ms', JSON.stringify(Object.fromEntries(Object.entries(pipe.prof).map(([k, v]) => [k, Math.round(v)]))));
  } else pipe.render(env.scene, camera, look, t);
  octx.drawImage(canvas, 0, 0);
  if (s.overlay) s.overlay(octx, W, H, lt, s.ctx);
  if (!opts.noCaptions) drawCaption(octx, W, H, groups, opts.shot ? s.start + lt : t);
  if (opts.noReturn) return null;
  return out.toDataURL('image/jpeg', opts.q ?? 0.93).slice(23);
};
window.done = false;
// for probes run from Playwright: the shot list and the shot on screen (its camera and state)
window.__dbg = { get shots() { return shots; }, get current() { return current; } };
