// Shot list for "The Great Stink". Every shot is a pure function of its local time.
import * as THREE from 'three';
import * as E from './envs.js';
import * as P from './props.js';
import { Actor, SpriteCard, INK } from './chars.js';
import { CAST, mpSpec } from './cast.js';

// ---------------------------------------------------------------- helpers
export const clamp01 = x => Math.max(0, Math.min(1, x));
export const smooth = x => { x = clamp01(x); return x * x * (3 - 2 * x); };
export const smoother = x => { x = clamp01(x); return x * x * x * (x * (x * 6 - 15) + 10); };
const lerp = (a, b, t) => a + (b - a) * t;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
// keyframes [[t, value]] with smootherstep segments (values: number or array)
function kf(t, keys, ease = smoother) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 0; i < keys.length - 1; i++) {
    const [t0, v0] = keys[i], [t1, v1] = keys[i + 1];
    if (t <= t1) {
      const u = ease((t - t0) / (t1 - t0));
      return Array.isArray(v0) ? v0.map((v, k) => lerp(v, v1[k], u)) : lerp(v0, v1, u);
    }
  }
  return keys[keys.length - 1][1];
}
// a "glide" of ~23 frames between camera states, with a slow push the rest of the time
function setCam(cam, pos, look, fov) {
  cam.position.set(...pos); cam.fov = fov; cam.updateProjectionMatrix(); cam.lookAt(...look);
}
function camKeys(cam, t, keys) {
  // keys: [[t, pos[3], look[3], fov]]
  const pos = kf(t, keys.map(k => [k[0], k[1]]));
  const look = kf(t, keys.map(k => [k[0], k[2]]));
  const fov = kf(t, keys.map(k => [k[0], k[3]]));
  setCam(cam, pos, look, fov);
}
const step = (t, a) => t >= a;
function pulse(t, a, d) { return smooth((t - a) / d); }

// Drawable cartoon stink lines (wavy green lines rising)
function stinkLinesCard(w = 1.2, h = 1.6) {
  return new SpriteCard(w, h, (ctx, W, H, s) => {
    const t = s.t || 0, a = s.alpha ?? 1;
    ctx.lineCap = 'round';
    for (let k = 0; k < 3; k++) {
      const x0 = W * (0.25 + k * 0.25), ph = t * 3 + k * 1.7;
      const rise = ((t * 0.6 + k * 0.33) % 1);
      ctx.globalAlpha = a * Math.sin(rise * Math.PI);
      for (const [col, lw] of [[INK, 0.075], ['#a8d04a', 0.045]]) {
        ctx.strokeStyle = col; ctx.lineWidth = W * lw;
        ctx.beginPath();
        for (let i = 0; i <= 20; i++) {
          const y = H * (0.95 - i / 20 * 0.7) - rise * H * 0.15;
          const x = x0 + Math.sin(i * 0.6 + ph) * W * 0.06;
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
    }
    ctx.globalAlpha = 1;
  }, { pxW: 256, pxH: 320 });
}

// Flies: little buzzing dots
function fliesCard(w = 2, h = 2, n = 6, seed = 1) {
  return new SpriteCard(w, h, (ctx, W, H, s) => {
    const t = s.t || 0;
    for (let i = 0; i < n; i++) {
      const ph = i * 2.1 + seed;
      const x = W * (0.5 + 0.35 * Math.sin(t * (2.2 + i * 0.3) + ph) * Math.cos(t * 0.7 + i));
      const y = H * (0.5 + 0.3 * Math.sin(t * (3.1 + i * 0.2) + ph * 1.3));
      const wf = Math.sin(t * 60 + i) * 0.5 + 0.5;
      ctx.strokeStyle = 'rgba(40,30,45,0.35)'; ctx.lineWidth = W * 0.004;
      const vx = Math.cos(t * (2.2 + i * 0.3) + ph), vy = Math.cos(t * (3.1 + i * 0.2) + ph * 1.3);
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - vx * W * 0.05, y - vy * H * 0.04); ctx.stroke();
      ctx.fillStyle = 'rgba(200,215,235,0.55)';
      ctx.beginPath(); ctx.ellipse(x - W * 0.007, y - H * 0.008, W * 0.007, H * 0.004 * (0.5 + wf), -0.6, 0, 7); ctx.fill();
      ctx.beginPath(); ctx.ellipse(x + W * 0.007, y - H * 0.008, W * 0.007, H * 0.004 * (0.5 + wf), 0.6, 0, 7); ctx.fill();
      ctx.fillStyle = '#1e1620'; ctx.beginPath(); ctx.ellipse(x, y, W * 0.009, H * 0.007, 0, 0, 7); ctx.fill();
    }
  }, { pxW: 256, pxH: 256 });
}

// The personified "bad air": a green cloud with a face
export function miasmaCard(w = 3, h = 2.2) {
  return new SpriteCard(w, h, (ctx, W, H, s) => {
    const t = s.t || 0, mood = s.mood || 'grumpy';
    ctx.save(); ctx.translate(W / 2, H / 2); const S = W / 4; ctx.scale(S, S);
    const puffs = [[-1.1, 0.25, 0.75], [-0.45, -0.25, 0.95], [0.4, -0.3, 0.9], [1.1, 0.2, 0.75], [0, 0.35, 0.9], [-0.7, 0.55, 0.6], [0.75, 0.55, 0.6]];
    const wob = (i) => 1 + Math.sin(t * 2.4 + i * 1.3) * 0.04;
    const shape = () => { ctx.beginPath(); puffs.forEach(([x, y, r], i) => { ctx.moveTo(x + r * wob(i), y); ctx.arc(x, y, r * wob(i), 0, 7); }); };
    ctx.save(); ctx.translate(0.03, 0.08); shape(); ctx.fillStyle = INK; ctx.fill(); ctx.restore();
    shape(); ctx.lineWidth = 0.09; ctx.strokeStyle = INK; ctx.stroke();
    shape(); ctx.fillStyle = s.color || '#b6cf5a'; ctx.fill();
    ctx.save(); shape(); ctx.clip(); ctx.fillStyle = 'rgba(70,90,40,0.25)'; ctx.beginPath(); ctx.ellipse(0.3, 1.1, 2.2, 0.8, 0, 0, 7); ctx.fill();
    ctx.fillStyle = 'rgba(255,255,220,0.25)'; ctx.beginPath(); ctx.ellipse(-0.4, -0.75, 0.9, 0.35, 0, 0, 7); ctx.fill(); ctx.restore();
    // face
    ctx.fillStyle = '#2a1f33'; ctx.strokeStyle = '#2a1f33'; ctx.lineCap = 'round';
    const lx = (s.look || 0) * 0.12;
    if (mood === 'grumpy') {
      ctx.lineWidth = 0.09;
      ctx.beginPath(); ctx.moveTo(-0.55 + lx, -0.32); ctx.lineTo(-0.2 + lx, -0.18); ctx.moveTo(0.55 + lx, -0.32); ctx.lineTo(0.2 + lx, -0.18); ctx.stroke();
      ctx.beginPath(); ctx.ellipse(-0.35 + lx, -0.02, 0.08, 0.12, 0, 0, 7); ctx.ellipse(0.35 + lx, -0.02, 0.08, 0.12, 0, 0, 7); ctx.fill();
      ctx.beginPath(); ctx.moveTo(-0.3 + lx, 0.38); ctx.quadraticCurveTo(lx, 0.22, 0.3 + lx, 0.38); ctx.lineWidth = 0.08; ctx.stroke();
    } else if (mood === 'evil') {
      ctx.lineWidth = 0.09;
      ctx.beginPath(); ctx.moveTo(-0.6 + lx, -0.38); ctx.lineTo(-0.18 + lx, -0.16); ctx.moveTo(0.6 + lx, -0.38); ctx.lineTo(0.18 + lx, -0.16); ctx.stroke();
      ctx.beginPath(); ctx.ellipse(-0.35 + lx, 0.0, 0.08, 0.1, 0, 0, 7); ctx.ellipse(0.35 + lx, 0.0, 0.08, 0.1, 0, 0, 7); ctx.fill();
      ctx.fillStyle = '#5a2236'; ctx.beginPath(); ctx.moveTo(-0.42 + lx, 0.25); ctx.quadraticCurveTo(lx, 0.7, 0.42 + lx, 0.25); ctx.quadraticCurveTo(lx, 0.38, -0.42 + lx, 0.25); ctx.fill(); ctx.stroke();
    } else if (mood === 'scared') {
      ctx.fillStyle = '#fbf7ef'; ctx.lineWidth = 0.06;
      ctx.beginPath(); ctx.ellipse(-0.35 + lx, -0.02, 0.17, 0.2, 0, 0, 7); ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.ellipse(0.35 + lx, -0.02, 0.17, 0.2, 0, 0, 7); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#2a1f33'; ctx.beginPath(); ctx.arc(-0.33 + lx * 2, 0.0, 0.06, 0, 7); ctx.arc(0.37 + lx * 2, 0.0, 0.06, 0, 7); ctx.fill();
      ctx.lineWidth = 0.08; ctx.beginPath(); ctx.moveTo(-0.55, -0.42); ctx.lineTo(-0.2, -0.36); ctx.moveTo(0.55, -0.42); ctx.lineTo(0.2, -0.36); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-0.25, 0.42); for (let i = 1; i <= 6; i++) ctx.lineTo(-0.25 + i * 0.5 / 6, 0.42 + (i % 2 ? -0.06 : 0.06)); ctx.stroke();
    } else { // innocent: closed happy eyes, small smile, whistling
      ctx.lineWidth = 0.08;
      ctx.beginPath(); ctx.arc(-0.35, 0.0, 0.11, Math.PI * 1.1, Math.PI * 1.9); ctx.moveTo(0.46, 0.0); ctx.arc(0.35, 0.0, 0.11, Math.PI * 1.1, Math.PI * 1.9); ctx.stroke();
      ctx.beginPath(); ctx.ellipse(0.02, 0.33, 0.07, 0.09, 0, 0, 7); ctx.fillStyle = '#5a2236'; ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-0.45, -0.32); ctx.quadraticCurveTo(-0.33, -0.42, -0.2, -0.34); ctx.moveTo(0.2, -0.34); ctx.quadraticCurveTo(0.33, -0.42, 0.45, -0.32); ctx.stroke();
      // halo
      ctx.strokeStyle = '#ffe27a'; ctx.lineWidth = 0.1; ctx.beginPath(); ctx.ellipse(0, -1.35 + Math.sin(t * 3) * 0.04, 0.6, 0.15, 0, 0, 7); ctx.stroke();
    }
    ctx.restore();
  }, { pxW: 512, pxH: 380 });
}

// Base shot factory -----------------------------------------------------------------
function shot(name, start, end, def) {
  return Object.assign({
    name, start, end, look: {},
    init(ctx) {
      ctx.env = def.env(ctx);
      ctx.extra = [];
      ctx.add = (o) => { ctx.env.scene.add(o); ctx.extra.push(o); return o; };
      ctx.actor = (spec, opts, pos) => { const a = new Actor(typeof spec === 'string' ? CAST[spec] : spec, opts); a.set(...pos); ctx.add(a.group); return a; };
      E.applyLight(ctx.env, def.light, def.focus ? V(...def.focus) : V(0, 0, 0), def.shadow || 20);
      ctx.st = def.setup ? def.setup(ctx) : {};
    },
    update(lt, ctx) { def.update(lt, ctx, ctx.st); },
    teardown() { for (const o of this.ctx.extra) this.ctx.env.scene.remove(o); },
  }, def.props || {}, { look: def.look || {} });
}

const riverDay = ctx => ctx.getEnv('river', () => E.buildRiver({}));
const riverNight = ctx => ctx.getEnv('riverN', () => E.buildRiver({ night: true }));
const chamber = ctx => ctx.getEnv('chamber', () => E.buildChamber());
const streetDusk = ctx => ctx.getEnv('streetD', () => E.buildStreet({}));
const streetClean = ctx => ctx.getEnv('streetC', () => E.buildStreet({ clean: true }));
const streetNight = ctx => ctx.getEnv('streetN', () => E.buildStreet({ night: true }));
const tunnel = ctx => ctx.getEnv('tunnel', () => E.buildTunnel());
const section = ctx => ctx.getEnv('section', () => E.buildSection());

const DAY_LOOK = { focus: 3, aperture: 26, maxCoc: 18, exposure: 1.0, saturation: 1.32, contrast: 1.1 };

// ---------------------------------------------------------------- extra drawables
function textCanvas(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return { c, t }; }

function fishCard() {
  return new SpriteCard(0.9, 0.5, (ctx, W, H, s) => {
    ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(W / 2.2, W / 2.2); ctx.rotate(Math.PI + (s.tilt || 0)); // belly up
    ctx.lineWidth = 0.06; ctx.strokeStyle = INK; ctx.lineJoin = 'round';
    ctx.fillStyle = '#9ab0a0';
    ctx.beginPath(); ctx.moveTo(0.95, 0); ctx.lineTo(1.35, -0.3); ctx.lineTo(1.35, 0.3); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.ellipse(0, 0, 1.0, 0.45, 0, 0, 7); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#d8e2c8'; ctx.beginPath(); ctx.ellipse(0, -0.18, 0.8, 0.2, 0, 0, 7); ctx.fill();
    ctx.strokeStyle = '#2a1f33'; ctx.lineWidth = 0.07;
    ctx.beginPath(); ctx.moveTo(-0.62, 0.02); ctx.lineTo(-0.42, 0.22); ctx.moveTo(-0.42, 0.02); ctx.lineTo(-0.62, 0.22); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-0.95, 0.12); ctx.quadraticCurveTo(-0.85, 0.2, -0.95, 0.27); ctx.stroke();
    ctx.restore();
  }, { pxW: 256, pxH: 144 });
}

function birdsCard(w = 3, h = 1.2) {
  return new SpriteCard(w, h, (ctx, W, H, s) => {
    const t = s.t || 0;
    for (let i = 0; i < 3; i++) {
      const x = ((t * 0.12 + i * 0.31) % 1.2 - 0.1) * W, y = H * (0.3 + 0.2 * Math.sin(t * 1.5 + i * 2));
      const f = Math.sin(t * 14 + i * 2);
      ctx.strokeStyle = INK; ctx.lineWidth = W * 0.012; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(x - W * 0.04, y - f * H * 0.06); ctx.quadraticCurveTo(x - W * 0.015, y - H * 0.02, x, y);
      ctx.quadraticCurveTo(x + W * 0.015, y - H * 0.02, x + W * 0.04, y - f * H * 0.06); ctx.stroke();
    }
  }, { pxW: 512, pxH: 200 });
}

function splashCard() {
  return new SpriteCard(1.6, 2.2, (ctx, W, H, s) => {
    const t = s.t || 0; if (t <= 0) return;
    ctx.save(); ctx.scale(W, H);
    const k = Math.min(1, t * 2.2);
    ctx.globalAlpha = Math.max(0, 1 - (t - 0.6) * 1.6);
    ctx.fillStyle = '#cfeef0'; ctx.strokeStyle = INK; ctx.lineWidth = 0.012;
    // a sheet of liquid arcing out of the bucket and running down
    ctx.beginPath(); ctx.moveTo(0.2, 0.15); ctx.quadraticCurveTo(0.55 * k + 0.2, 0.05, 0.25 + 0.55 * k, 0.15 + 0.7 * k);
    ctx.lineTo(0.15 + 0.55 * k, 0.2 + 0.7 * k); ctx.quadraticCurveTo(0.4 * k + 0.2, 0.15, 0.15, 0.22); ctx.closePath(); ctx.fill(); ctx.stroke();
    for (let i = 0; i < 9; i++) {
      const dt = t - i * 0.05; if (dt < 0) continue;
      const x = 0.3 + (i % 3) * 0.18 + dt * 0.1, y = 0.25 + dt * dt * 2.5 + i * 0.03;
      if (y > 1) continue;
      ctx.beginPath(); ctx.ellipse(x, y, 0.02, 0.03, 0, 0, 7); ctx.fill(); ctx.stroke();
    }
    ctx.restore();
  }, { pxW: 256, pxH: 352 });
}

function fogPlane(w, d, color = '#b6cf5a', opacity = 0.45, seed = 1) {
  const { t } = textCanvas(512, 512, (x, W, H) => {
    const r = Math.sin; for (let i = 0; i < 70; i++) {
      const cx = ((i * 97 + seed * 31) % 512), cy = ((i * 53 + seed * 17) % 512), rr = 50 + (i * 37) % 90;
      const g = x.createRadialGradient(cx, cy, 0, cx, cy, rr); g.addColorStop(0, 'rgba(255,255,255,0.35)'); g.addColorStop(1, 'rgba(255,255,255,0)');
      x.fillStyle = g; x.fillRect(0, 0, W, H);
    }
  });
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshBasicMaterial({ map: t, color, transparent: true, opacity, depthWrite: false }));
  m.rotation.x = -Math.PI / 2; m.userData.noInk = true; m.userData.tex = t;
  return m;
}

function ladder(h = 5) {
  const g = new THREE.Group(); const wood = P.lam('#a07850');
  for (const sx of [-0.25, 0.25]) g.add(P.box(0.07, h, 0.07, wood, sx, 0, 0));
  for (let y = 0.3; y < h; y += 0.35) g.add(P.box(0.5, 0.05, 0.06, wood, 0, y, 0));
  return g;
}

function placard() {
  const g = new THREE.Group();
  const { t } = textCanvas(512, 720, (x, W, H) => {
    x.fillStyle = '#f2e8cc'; x.fillRect(0, 0, W, H);
    x.strokeStyle = '#b8323f'; x.lineWidth = 18; x.strokeRect(20, 20, W - 40, H - 40);
    x.fillStyle = '#2a1d26'; x.textAlign = 'center';
    x.font = '56px Unifraktur'; x.fillText('The Penny Herald', W / 2, 105);
    x.fillRect(50, 130, W - 100, 5);
    x.font = '150px "Abril Fatface"'; x.fillText('THE', W / 2, 300); x.fillText('GREAT', W / 2, 450);
    x.fillStyle = '#b8323f'; x.fillText('STINK!', W / 2, 600);
    x.fillStyle = '#2a1d26'; x.font = '34px "Abril Fatface"'; x.fillText('JUNE 1858 · ONE PENNY', W / 2, 668);
  });
  const mat = new THREE.MeshLambertMaterial({ map: t });
  const wood = P.lam('#6a4a30');
  for (const sd of [-1, 1]) {
    const b = new THREE.Group();
    b.add(P.box(1.12, 1.52, 0.06, wood, 0, -1.52, 0));
    const face = new THREE.Mesh(new THREE.PlaneGeometry(1.0, 1.4), mat); face.position.set(0, -0.76, 0.035); b.add(face);
    b.position.set(0, 1.55, 0); b.rotation.y = sd > 0 ? 0 : Math.PI; b.rotation.x = -0.22;
    g.add(b);
  }
  return g;
}

function blueprint() {
  const { t } = textCanvas(768, 512, (x, W, H) => {
    x.fillStyle = '#2f5fa8'; x.fillRect(0, 0, W, H);
    x.strokeStyle = 'rgba(255,255,255,0.18)'; x.lineWidth = 1;
    for (let i = 0; i < W; i += 32) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, H); x.stroke(); }
    for (let i = 0; i < H; i += 32) { x.beginPath(); x.moveTo(0, i); x.lineTo(W, i); x.stroke(); }
    x.strokeStyle = '#f2f6ff'; x.lineWidth = 6; x.lineCap = 'round';
    x.beginPath(); x.moveTo(40, 300); x.bezierCurveTo(250, 220, 450, 360, 730, 260); x.stroke(); // main sewer
    x.lineWidth = 3; for (let i = 0; i < 9; i++) { const xx = 80 + i * 75; x.beginPath(); x.moveTo(xx, 120 + (i % 3) * 30); x.lineTo(xx + 10, 285 + Math.sin(i) * 20); x.stroke(); }
    x.beginPath(); x.arc(600, 120, 60, 0, 7); x.stroke(); x.beginPath(); x.arc(600, 120, 40, 0, 7); x.stroke();
    x.fillStyle = '#f2f6ff'; x.font = '40px "Abril Fatface"'; x.fillText('MAIN DRAINAGE', 40, 470);
    x.font = '22px "Abril Fatface"'; x.fillText('J.W.B.  1856', 600, 470);
  });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 1.0), new THREE.MeshLambertMaterial({ map: t }));
  m.rotation.x = -Math.PI / 2; return m;
}

function billDoc() {
  const res = textCanvas(512, 680, (x, W, H) => drawBill(x, W, H, 0));
  const m = new THREE.Mesh(new THREE.PlaneGeometry(0.75, 1.0), new THREE.MeshLambertMaterial({ map: res.t }));
  m.rotation.x = -Math.PI / 2; m.userData.res = res; return m;
}
function drawBill(x, W, H, stamped) {
  x.fillStyle = '#f3ead2'; x.fillRect(0, 0, W, H);
  x.fillStyle = '#2a1d26'; x.textAlign = 'center';
  x.font = '64px "Abril Fatface"'; x.fillText('A BILL', W / 2, 110);
  x.font = '30px "Abril Fatface"'; x.fillText('for the better Drainage', W / 2, 165); x.fillText('of the Metropolis', W / 2, 205);
  x.fillRect(60, 235, W - 120, 4);
  x.fillStyle = 'rgba(42,29,38,0.55)'; for (let i = 0; i < 12; i++) x.fillRect(60, 270 + i * 30, W - 120 - (i % 3) * 40, 9);
  if (stamped > 0) {
    x.save(); x.translate(W / 2, 470); x.rotate(-0.22); x.globalAlpha = Math.min(1, stamped);
    x.strokeStyle = '#c42d36'; x.lineWidth = 12; x.strokeRect(-200, -70, 400, 140);
    x.fillStyle = '#c42d36'; x.font = '104px "Abril Fatface"'; x.fillText('PASSED', 0, 36);
    x.restore();
  }
}

function calendarBlock() {
  const res = textCanvas(256, 300, (x, W, H) => drawCal(x, W, H, 1));
  const g = new THREE.Group();
  g.add(P.box(0.42, 0.5, 0.12, P.lam('#7a3a2a'), 0, 0, 0));
  const face = new THREE.Mesh(new THREE.PlaneGeometry(0.38, 0.44), new THREE.MeshLambertMaterial({ map: res.t })); face.position.set(0, 0.25, 0.065); g.add(face);
  g.userData.res = res;
  const fres = textCanvas(256, 300, (x, W, H) => drawCal(x, W, H, 0));
  const flip = new THREE.Mesh(new THREE.PlaneGeometry(0.38, 0.44), new THREE.MeshLambertMaterial({ map: fres.t, side: THREE.FrontSide }));
  flip.geometry.translate(0, -0.22, 0); g.add(flip); g.userData.flip = flip; g.userData.fres = fres;
  flip.add(new THREE.Mesh(flip.geometry, new THREE.MeshLambertMaterial({ color: '#efe6d2', side: THREE.BackSide }))); // blank back of the page
  return g;
}
function drawCal(x, W, H, n) {
  x.fillStyle = '#f6f0e0'; x.fillRect(0, 0, W, H);
  x.fillStyle = '#c42d36'; x.fillRect(0, 0, W, 64);
  // day n of the 18-day passage: 15 July 1858 + n
  const d = 15 + n, aug = d > 31;
  x.fillStyle = '#fff'; x.textAlign = 'center'; x.font = '40px "Abril Fatface"'; x.fillText(aug ? 'AUGUST' : 'JULY', W / 2, 48);
  x.fillStyle = '#2a1d26'; x.font = '170px "Abril Fatface"'; x.fillText(String(aug ? d - 31 : d), W / 2, 240);
  x.font = '26px "Abril Fatface"'; x.fillText('DAY ' + n, W / 2, 285);
}

function stampProp() {
  const g = new THREE.Group();
  g.add(P.mesh(new THREE.CylinderGeometry(0.06, 0.08, 0.32, 10), P.lam('#6a3a22'), 0, 0.3, 0));
  g.add(P.mesh(new THREE.SphereGeometry(0.1, 12, 8), P.lam('#6a3a22'), 0, 0.48, 0));
  g.add(P.box(0.36, 0.1, 0.22, P.lam('#3a2a2a'), 0, 0.05, 0));
  g.add(P.box(0.34, 0.03, 0.2, P.lam('#c42d36'), 0, 0.0, 0));
  return g;
}

// MPs seated in the tiered benches (legs hidden behind the bench fronts)
function seatMPs(ctx, sd, list) {
  return list.map(([row, z, i, res = 0.75]) => {
    const x = sd * (3.2 + row * 1.45) - sd * 0.2, y = row * 0.55 - 0.3;
    const a = ctx.actor(mpSpec(i), { height: 1.75, res }, [x, y, z]);
    return { a, x, y, z, row, i };
  });
}

// gaussian bump: a short impulse centred on c (for gags, hiccups, impacts)
const bump = (t, c, w) => Math.exp(-(((t - c) / w) ** 2));

// a four-point cartoon sparkle (for "shiny")
function sparkleCard(size = 2) {
  return new SpriteCard(size, size, (ctx, W, H, s) => {
    const k = s.k ?? 1; if (k <= 0.01) return;
    ctx.save(); ctx.translate(W / 2, H / 2); ctx.rotate(s.rot || 0); ctx.scale(k * W / 2.4, k * W / 2.4);
    ctx.beginPath(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, r = i % 2 ? 0.22 : 1; ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r); } ctx.closePath();
    ctx.fillStyle = '#fff6c8'; ctx.strokeStyle = INK; ctx.lineWidth = 0.08; ctx.fill(); ctx.stroke();
    ctx.restore();
  }, { pxW: 128, pxH: 128 });
}

// a sewer rat sitting on the pipe, clothes peg on its nose
function ratCard(w = 0.7) {
  return new SpriteCard(w, w * 0.8, (c, W, H, st) => {
    const t = st.t || 0;
    c.save(); c.translate(W * 0.5, H * 0.62); c.scale(W / 2.6, W / 2.6); c.lineWidth = 0.07; c.strokeStyle = INK; c.lineJoin = 'round';
    c.beginPath(); c.moveTo(0.5, 0.45); c.bezierCurveTo(1.2, 0.5, 1.2, -0.1 + Math.sin(t * 3) * 0.15, 0.95, -0.3 + Math.sin(t * 3) * 0.2); c.lineWidth = 0.09; c.strokeStyle = INK; c.stroke(); c.lineWidth = 0.05; c.strokeStyle = '#d99aa4'; c.stroke();
    c.strokeStyle = INK; c.lineWidth = 0.07; c.fillStyle = '#8d8a9a';
    c.beginPath(); c.ellipse(0, 0.2, 0.55, 0.42, 0, 0, 7); c.fill(); c.stroke();
    c.fillStyle = '#b9b5c4'; c.beginPath(); c.ellipse(0, 0.3, 0.3, 0.25, 0, 0, 7); c.fill();
    const hx = Math.sin(t * 2.2) * 0.04, hy = -0.42;
    c.fillStyle = '#8d8a9a';
    for (const sd of [-1, 1]) { c.beginPath(); c.arc(hx + sd * 0.3, hy - 0.28, 0.17, 0, 7); c.fill(); c.stroke(); c.fillStyle = '#e8a0a8'; c.beginPath(); c.arc(hx + sd * 0.3, hy - 0.28, 0.09, 0, 7); c.fill(); c.fillStyle = '#8d8a9a'; }
    c.beginPath(); c.ellipse(hx, hy, 0.36, 0.3, 0, 0, 7); c.fill(); c.stroke();
    c.beginPath(); c.ellipse(hx, hy + 0.14, 0.14, 0.12, 0, 0, 7); c.fill(); c.stroke();
    c.fillStyle = '#e8a0a8'; c.beginPath(); c.arc(hx, hy + 0.1, 0.06, 0, 7); c.fill(); c.stroke();
    c.strokeStyle = '#2a1f33'; c.lineWidth = 0.06;
    for (const sd of [-1, 1]) { c.beginPath(); c.moveTo(hx + sd * 0.2, hy - 0.08); c.lineTo(hx + sd * 0.1, hy - 0.03); c.lineTo(hx + sd * 0.2, hy + 0.02); c.stroke(); }
    c.save(); c.translate(hx + 0.02, hy + 0.04); c.rotate(-0.6); c.fillStyle = '#d9b27a'; c.strokeStyle = INK; c.lineWidth = 0.04;
    for (const sd of [-1, 1]) { c.beginPath(); c.roundRect(-0.05 + sd * 0.045, -0.3, 0.09, 0.42, 0.03); c.fill(); c.stroke(); }
    c.restore();
    c.strokeStyle = INK; c.lineWidth = 0.05; c.beginPath(); c.moveTo(hx - 0.1, hy + 0.27); c.quadraticCurveTo(hx, hy + 0.22, hx + 0.1, hy + 0.27); c.stroke();
    c.restore();
  }, { pxW: 256, pxH: 205 });
}

// ===================================================================================
export function buildShots(timing) {
  const Ls = timing.lines.map(l => l.s);
  const lineWords = (line) => timing.words.filter(w => w.line === line);
  const wordAt = (line, k) => lineWords(line)[k].s;
  const D = timing.duration;
  const cut = (i) => i === 0 ? 0 : Ls[i] - 0.08;
  const S = [];
  const add = (name, a, b, def) => S.push(shot(name, a, b, def));
  // absolute time -> local time of a shot starting at a
  const at = (abs, a) => abs - a;

  // 1 — HOOK: a gent strolls in sniffing a flower; the stench hits him -----------------
  {
    const a = 0, b = cut(1);
    add('hook', a, b, {
      env: riverDay, light: 'hot', focus: [0, 0, 3], shadow: 14,
      look: { ...DAY_LOOK, focus: 4.4, aperture: 30, push: 0.01 },
      setup(ctx) {
        const gent = ctx.actor('gent', { height: 1.75, res: 1.3 }, [-0.2, 0, 1]);
        const lady = ctx.actor('lady2', { height: 1.62, res: 0.8 }, [-3.4, 0, 0.75]);
        const clouds = [0, 1, 2, 3].map(i => ctx.add(P.puffCloud(['#c3d65e', '#b5cc52', '#cbdc6e', '#b9cf58'][i], 7, 11 + i, 0.25)));
        const lines = stinkLinesCard(0.8, 1.0); ctx.add(lines.mesh);
        const flies = fliesCard(1.4, 1.2, 6, 3); ctx.add(flies.mesh);
        return { gent, lady, clouds, lines, flies };
      },
      update(t, ctx, s) {
        const hit = 1.25;
        // stroll in and ease to a stop, then a startled half-step back
        const wk = smooth(t / 1.15);
        const z = lerp(1.6, 2.75, wk) - 0.2 * smooth((t - hit) / 0.16) + 0.08 * smooth((t - hit - 0.2) / 0.5);
        s.gent.group.position.set(-0.2, 0, z);
        camKeys(ctx.camera, t, [[0, [0.8, 1.38, 7.1], [-0.2, 1.6, 1.8], 44], [1.15, [0.62, 1.32, 7.0], [-0.15, 1.65, 2.4], 44], [hit + 0.05, [0.62, 1.32, 7.0], [-0.15, 1.68, 2.4], 44],
          [hit + 0.4, [0.45, 1.45, 6.2], [-0.15, 1.8, 2.4], 41], [4.9, [0.38, 1.45, 5.9], [-0.15, 1.75, 2.4], 41]]);
        const wilt = smooth((t - 1.4) / 1.2);
        const wave = t > 1.55 && t < 2.55;
        const hanky = t >= 2.55;
        const gag = bump(t, 3.25, 0.09) + bump(t, 4.05, 0.09);
        const expr = t < hit ? 'happy' : t < 1.55 ? 'shocked' : hanky ? 'sick' : 'disgust';
        s.gent.update({
          t, expr, light: -0.7, seed: 1, popAmt: t < 1.6 ? 0.16 : 0.08, tintAmt: smooth((t - 1.5) / 1.2),
          walk: t < 1.15 ? wk * Math.PI * 2 : undefined,
          armR: t < hit + 0.1 ? { to: [0.1, 0.47], rel: 'head' } : { a1: 0.35 - wilt * 0.15, a2: 0.4 },
          armL: hanky ? { to: [0.0, 0.12], rel: 'head' } : wave ? { to: [0.5 + Math.sin(t * 16) * 0.16, 0.0 + Math.cos(t * 16) * 0.12], rel: 'head', stiff: 26 } : { a1: 0.2, a2: 0.2 },
          props: [hanky ? { type: 'hanky' } : null, { type: 'flower', wilt }],
          mouthType: wave ? 'tongue' : undefined, mouth: wave ? 0.8 : undefined,
          lean: t < hit ? 0 : -0.12 * bump(t, hit + 0.12, 0.14) + (hanky ? 0.04 : 0) + gag * 0.08,
          eyes: t < hit ? 'closed' : undefined, lookY: t < hit ? -0.4 : 0, headY: -0.06 * bump(t, hit + 0.08, 0.1) + gag * 0.05,
          stretch: 0.05 * bump(t, hit + 0.06, 0.07) - gag * 0.05, tilt: t < hit ? -0.08 : 0,
        }, ctx.camera);
        // background lady: strolling, then fanning herself and going green
        const lx = lerp(-3.4, -1.9, smooth(t / 1.6));
        s.lady.group.position.set(lx, 0, 0.75);
        const fan = t > 1.8;
        s.lady.update({ t, seed: 5, light: -0.7, walk: t < 1.6 ? t * 6 : undefined, expr: t < 1.5 ? 'happy' : fan ? 'sick' : 'shocked', tintAmt: smooth((t - 1.8) / 1.0),
          armR: fan ? { to: [0.42, 0.05 + Math.sin(t * 15) * 0.12], rel: 'head', stiff: 26 } : undefined, props: [null, fan ? { type: 'fan', angle: Math.sin(t * 15) * 0.35 } : null] }, ctx.camera);
        s.clouds.forEach((c, i) => {
          const ph = i * 0.35;
          const u = smooth((t - ph) / 2.4);
          c.position.set(lerp(-3.5 - i * 0.6, -0.9 + i * 0.5, u), lerp(-1.6, 1.3 + i * 0.25, u) + Math.sin(t * 1.3 + i) * 0.06, lerp(-1.5, 1.4 - i * 0.4, u));
          c.scale.setScalar(0.25 + u * 0.32); c.rotation.y = t * 0.2 + i;
        });
        s.lines.mesh.position.set(0.25, 2.2, z + 0.1); s.lines.update({ t, alpha: smooth((t - 1.1) / 0.4) }, ctx.camera);
        s.flies.mesh.position.set(-0.4, 1.9, z + 0.3); s.flies.update({ t }, ctx.camera); s.flies.mesh.visible = t > 1.2;
      },
    });
  }

  // 2 — THE THAMES: from the wharf, a waterman rows through the muck, peg on his nose ----
  {
    const a = cut(1), b = cut(2);
    const tToilet = at(wordAt(1, 13), a);
    add('thames', a, b, {
      env: riverDay, light: 'hot', focus: [1, -2.4, -7], shadow: 18,
      look: { ...DAY_LOOK, focus: 9.0, aperture: 24, saturation: 1.35, push: 0.012 },
      setup(ctx) {
        const boatman = ctx.actor('boatman', { height: 1.7, res: 1.1 }, [0, -2.15, -7]);
        const flies = fliesCard(2.0, 1.6, 8, 7); ctx.add(flies.mesh);
        const lines = stinkLinesCard(1.6, 2.0); ctx.add(lines.mesh);
        const lines2 = stinkLinesCard(1.6, 2.0); ctx.add(lines2.mesh);
        const fish = [0, 1].map(() => { const f = fishCard(); ctx.add(f.mesh); return f; });
        return { boatman, flies, lines, lines2, fish };
      },
      update(t, ctx, s) {
        const row = ctx.env.refs.rowboat;
        const st = t * 3.6;                         // stroke phase
        const yaw = Math.PI / 2 - 0.5;              // heading diagonally towards camera-right, so the bow reads
        const dx = Math.sin(yaw), dz = Math.cos(yaw);
        const sd = t * 0.95 + Math.sin(st) * 0.1;   // surges on each pull
        const bx = -2.6 + dx * sd, bz = -7.6 + dz * sd;
        row.position.set(bx, -2.45 + Math.sin(t * 1.7) * 0.035, bz); row.rotation.y = yaw; row.rotation.z = Math.sin(t * 1.7) * 0.035;
        camKeys(ctx.camera, t, [[0, [-1.9, 2.0, 1.05], [-1.6, -1.75, -7.4], 40], [4.2, [0.3, 2.0, 0.95], [0.7, -1.8, -5.6], 40]]);
        s.boatman.group.position.set(bx - dx * 0.55, -2.15 + Math.sin(t * 1.7) * 0.035, bz - dz * 0.55);
        const pull = Math.sin(st);
        const gag = bump(t, tToilet + 0.15, 0.14);
        s.boatman.update({ t, expr: 'disgust', light: 0.6, seed: 4, tintAmt: 0.5, peg: true, mouthType: gag > 0.2 ? 'tongue' : 'puff', mouth: 1,
          armR: { to: [0.62 + pull * 0.12, -1.85 + pull * 0.1] }, armL: { to: [0.32 + pull * 0.12, -2.2 + pull * 0.1] },
          props: [null, { type: 'oar', angle: -0.42 - pull * 0.12, len: 2.7 }],
          lean: pull * 0.1 + gag * 0.12, stretch: -gag * 0.06, headY: gag * 0.05 }, ctx.camera);
        s.flies.mesh.position.set(bx - dx * 0.4, -0.5, bz - dz * 0.4 + 0.4); s.flies.update({ t }, ctx.camera);
        s.lines.mesh.position.set(bx + 2.6, -1.6, -8.5); s.lines.update({ t: t + 0.3 }, ctx.camera);
        s.lines2.mesh.position.set(bx - 2.2, -1.6, -9.5); s.lines2.update({ t: t + 0.9 }, ctx.camera);
        s.fish.forEach((f, i) => { f.mesh.position.set([-0.6, 2.4][i] + t * 0.25, -2.42 + Math.sin(t * 2 + i) * 0.03, [-5.2, -8.4][i]); f.update({ tilt: Math.sin(t * 2 + i) * 0.1 }, ctx.camera); });
      },
    });
  }

  // 3 — SEWER OUTFALL: everything empties straight into the river ---------------------
  {
    const a = cut(2), b = cut(4);
    const tCook = at(Ls[3], a);
    add('outfall', a, b, {
      env: riverDay, light: 'hot', focus: [14, -2, -3], shadow: 10,
      look: { ...DAY_LOOK, focus: 7.0, aperture: 18 },
      setup(ctx) {
        const fish = fishCard(); ctx.add(fish.mesh);
        const bubbles = [];
        for (let i = 0; i < 12; i++) { const m = P.mesh(new THREE.SphereGeometry(0.07 + (i % 3) * 0.035, 10, 8), new THREE.MeshLambertMaterial({ color: '#b0a660', emissive: '#2a2408' }), 0, 0, 0); m.castShadow = false; ctx.add(m); bubbles.push(m); }
        const lines = stinkLinesCard(1.1, 1.4); ctx.add(lines.mesh);
        const lines2 = stinkLinesCard(1.1, 1.4); ctx.add(lines2.mesh);
        const flies = fliesCard(1.6, 1.4, 7, 11); ctx.add(flies.mesh);
        const rat = ratCard(1.0); ctx.add(rat.mesh);
        return { fish, bubbles, lines, lines2, flies, rat };
      },
      update(t, ctx, s) {
        camKeys(ctx.camera, t, [[0, [16.2, -0.85, -8.6], [14.1, -1.45, -1.8], 44], [tCook - 0.45, [15.9, -0.9, -8.1], [14.1, -1.5, -1.9], 44], [tCook + 0.35, [14.8, -1.3, -7.6], [13.6, -2.3, -3.6], 42], [3.4, [14.7, -1.35, -7.3], [13.6, -2.3, -3.6], 42]]);
        // the river starts to bubble and cook
        const cook = smooth((t - tCook + 0.4) / 0.6);
        s.bubbles.forEach((m, i) => {
          const ph = (t * (0.8 + (i % 4) * 0.15) + i * 0.37) % 1;
          m.position.set(12.6 + (i % 6) * 0.5 + Math.sin(i * 3) * 0.3, -2.42 + Math.sin(ph * Math.PI) * 0.05, -3.4 - (i % 3) * 0.6);
          m.scale.setScalar((ph < 0.85 ? 0.4 + ph : 1.25 * (1 - (ph - 0.85) / 0.15) + 0.01) * (i < 3 ? 1 : cook));
          m.visible = i < 3 || cook > 0.02;
        });
        const fu = smooth((t - tCook - 0.1) / 0.5);
        s.fish.mesh.position.set(13.2, -2.62 + fu * 0.34 + Math.sin(t * 2) * 0.02, -4.4);
        s.fish.update({ tilt: Math.sin(t * 2) * 0.1 }, ctx.camera);
        s.fish.mesh.visible = t > tCook;
        s.lines.mesh.position.set(13.0, -1.8, -4.4); s.lines.update({ t, alpha: 0.6 + cook * 0.4 }, ctx.camera);
        s.lines2.mesh.position.set(14.9, -1.8, -3.8); s.lines2.update({ t: t + 0.5, alpha: cook }, ctx.camera);
        s.flies.mesh.position.set(14.6, -0.8, -2.2); s.flies.update({ t }, ctx.camera);
        // the rat on the pipe: peg on its nose, shaking its head
        s.rat.mesh.position.set(14.6, -0.02 + Math.abs(Math.sin(t * 2.2)) * 0.03, -1.6); s.rat.update({ t }, ctx.camera);
      },
    });
  }

  // 4 — THE STENCH DRIFTS INTO THE SHINY NEW PARLIAMENT ---------------------------------
  {
    const a = cut(4), b = cut(5);
    const tShiny = at(wordAt(4, 6), a);
    add('drift', a, b, {
      env: riverDay, light: 'stink', focus: [0, 0, -60], shadow: 90,
      look: { ...DAY_LOOK, focus: 60, aperture: 6, maxCoc: 8, saturation: 1.3, push: 0.008 },
      setup(ctx) {
        const cloud = new THREE.Group();
        for (let i = 0; i < 6; i++) { const c = P.puffCloud(['#c3d65e', '#b5cc52', '#cbdc6e'][i % 3], 8, 40 + i, 0.3); c.position.set((i - 2.5) * 2.4, Math.sin(i * 1.7) * 1.2, Math.cos(i * 2.3) * 1.5); c.scale.setScalar(1.6 + (i % 3) * 0.4); cloud.add(c); }
        ctx.add(cloud);
        const face = miasmaCard(9, 6.6); ctx.add(face.mesh);
        const sparks = [[-17, 13], [-11, 19], [-6, 10], [-2, 16], [-14, 6.5]].map(([x, y]) => { const sp = sparkleCard(3.2); sp.mesh.position.set(x, y, -80.5); ctx.add(sp.mesh); return sp; });
        return { cloud, face, sparks };
      },
      update(t, ctx, s) {
        const u = smoother(t / 3.0);
        const p = V(lerp(-22, -6, u), lerp(2, 16, u), lerp(-20, -76, u));
        s.cloud.position.copy(p); s.cloud.scale.setScalar(lerp(0.9, 2.2, u)); s.cloud.rotation.y = t * 0.15;
        s.face.mesh.position.copy(p).add(V(0, 0.5, 4 * lerp(0.9, 2.2, u))); s.face.mesh.scale.setScalar(lerp(0.5, 1.6, u));
        s.face.update({ t, mood: 'evil', look: 0.6 }, ctx.camera);
        // "shiny": sparkles twinkle on the facade, then fizzle as the cloud arrives
        s.sparks.forEach((sp, i) => {
          const on = smooth((t - tShiny - i * 0.07) / 0.18), off = smooth((t - 2.25 - i * 0.05) / 0.25);
          sp.update({ k: on * (1 - off) * (0.85 + 0.25 * Math.sin(t * 9 + i * 2)), rot: t * 1.5 + i }, ctx.camera);
        });
        const look = [lerp(-14, -4, u * 0.9), lerp(5, 20, u), lerp(-30, -90, u)];
        camKeys(ctx.camera, t, [[0, [-6, 1.6, 9], look, 46], [3.0, [-5, 1.5, 7.5], look, 46]]);
        ctx.camera.lookAt(...look);
      },
    });
  }

  // 5 — "THE MOST POWERFUL MEN IN BRITAIN" ... THEY HIDE ------------------------------------
  {
    const a = cut(5), b = cut(7);
    const tHide = at(wordAt(6, 1), a);
    const tBest = at(wordAt(5, 8), a);
    add('hide', a, b, {
      env: chamber, light: 'interior', focus: [4, 0, -3], shadow: 16,
      look: { focus: 5.0, aperture: 22, maxCoc: 14, exposure: 1.15, saturation: 1.3, contrast: 1.1, shadowTint: [-0.01, 0.0, 0.06], highTint: [0.05, 0.02, -0.02] },
      setup(ctx) {
        ctx.env.refs.table.visible = true;
        const mps = seatMPs(ctx, 1, [[0, 1.2, 0, 0.9], [0, -0.6, 1, 0.9], [1, 0.4, 2, 0.8], [1, -1.6, 3], [2, -0.2, 4], [0, -2.6, 5], [2, -2.4, 6], [1, -3.8, 7], [0, -4.8, 8], [2, -4.9, 9], [3, -1.2, 10], [3, -3.6, 11], [1, 2.2, 12, 0.8], [2, 1.8, 3], [3, 0.9, 5]]);
        return { mps };
      },
      update(t, ctx, s) {
        camKeys(ctx.camera, t, [[0, [-0.9, 2.1, 3.9], [4.3, 1.55, -2.0], 40], [3.6, [-0.7, 2.05, 3.4], [4.3, 1.5, -2.0], 40]]);
        s.mps.forEach((m, k) => {
          const late = k === 0 ? 0.55 : k * 0.03;
          // anticipation: a tiny rise, then everyone drops out of sight
          const tk = t - tHide - late;
          const up = 0.1 * bump(tk, -0.06, 0.06);
          const d = smooth(tk / 0.13);
          const peek = k === 0 && t > tHide - 0.1 && t < tHide + 0.55;
          const orator = k === 1 && t < tHide;
          m.a.group.position.set(m.x, m.y + up - d * 1.05, m.z);
          const pompous = t < tBest - 0.1;
          m.a.update({ t, seed: k + 2, light: 0.7, tintAmt: 0.25,
            expr: peek ? 'worried' : t > tHide - 0.05 ? 'shocked' : orator ? 'shout' : pompous ? (k % 3 ? 'smug' : 'happy') : 'smug',
            mouth: orator ? 0.5 + Math.abs(Math.sin(t * 9)) * 0.5 : undefined,
            look: peek ? Math.sin(t * 9) : t > tBest - 0.1 && t < tHide ? -0.9 : -0.3 + Math.sin(t * 0.8 + k) * 0.2,
            lookY: pompous && !orator ? -0.6 : 0, stretch: pompous ? 0.04 : 0,
            headY: !orator && pompous ? Math.abs(Math.sin(t * 2.6 + k)) * -0.03 : 0,
            armR: orator ? { a1: 2.3 + Math.sin(t * 4) * 0.35, a2: 0.4 } : (k % 4 === 2 ? { to: [0.15, -1.75] } : undefined),
            armL: k % 4 === 2 ? { to: [-0.15, -1.82] } : undefined }, ctx.camera);
        });
      },
    });
  }

  // 6 — CURTAINS SOAKED IN BLEACH, THEN EVERY WAY OF NOT SMELLING ---------------------------
  {
    const a = cut(7), b = cut(9);
    const tHanky = at(Ls[8], a);
    add('curtains', a, b, {
      env: chamber, light: 'interior', focus: [7, 3, -4], shadow: 14,
      look: { focus: 5.5, aperture: 18, maxCoc: 12, exposure: 1.15, saturation: 1.3, contrast: 1.1, highTint: [0.05, 0.02, -0.02] },
      setup(ctx) {
        ctx.env.refs.table.visible = true;
        const ladG = new THREE.Group(); const lad = ladder(5.4); lad.rotation.y = Math.PI / 2; ladG.add(lad); ladG.position.set(8.45, 0, -3.3); ladG.rotation.z = -0.18; ctx.add(ladG);
        const worker = ctx.actor('worker', { height: 1.7, res: 1.1 }, [8.62, 2.75, -3.3]);
        const splash = splashCard(); ctx.add(splash.mesh);
        const mps = seatMPs(ctx, 1, [[0, -7.6, 3, 0.9], [1, -8.4, 5, 0.9], [0, -9.4, 7, 0.9], [2, -8.0, 1, 0.9], [1, -9.9, 9, 0.9], [2, -9.7, 11, 0.9], [0, -11.1, 4, 0.9]]);
        const cur = ctx.env.refs.curtains.filter(c => c.sd === 1);
        return { worker, splash, mps, cur, base: cur.map(c => c.m.material.color.clone()) };
      },
      update(t, ctx, s) {
        camKeys(ctx.camera, t, [[0, [4.6, 4.0, 0.4], [8.7, 4.4, -3.4], 42], [tHanky - 0.7, [4.8, 4.0, -0.1], [8.7, 4.3, -3.5], 42], [tHanky + 0.15, [1.6, 2.25, -5.0], [5.0, 1.5, -9.2], 40], [3.3, [1.75, 2.2, -5.4], [5.0, 1.5, -9.2], 40]]);
        // wind-up, throw, follow-through
        const wind = bump(t, 0.22, 0.12), pour = smooth((t - 0.33) / 0.16);
        s.worker.update({ t, expr: t < 0.5 ? 'determined' : 'disgust', light: -0.7, seed: 9, tintAmt: 0.4,
          armL: { to: [-0.55 + pour * 0.2 - wind * 0.2, -2.9 - pour * 0.3 + wind * 0.25], bend: 1, stiff: 22 }, armR: { to: [0.35 - wind * 0.15, -2.75 - pour * 0.4 + wind * 0.2], stiff: 22 },
          props: [{ type: 'bucket', front: true }, null], tilt: pour * 0.12 - wind * 0.08, lean: -wind * 0.08 + pour * 0.06 }, ctx.camera);
        s.splash.mesh.position.set(8.95, 4.7, -2.5); s.splash.update({ t: t - 0.42 }, ctx.camera);
        const wet = smooth((t - 0.6) / 1.2);
        s.cur.forEach((c, i) => { c.m.material.color.copy(s.base[i]).multiplyScalar(c.k === 1 ? 1 - wet * 0.35 : 1); });
        // every MP has his own way of not smelling it
        s.mps.forEach((m, k) => {
          const kind = ['hanky', 'peg', 'fan', 'puff', 'paper', 'tongue', 'hanky'][k];
          const P2 = { t, seed: k + 20, light: 0.6, tintAmt: 0.6, expr: 'disgust' };
          if (kind === 'hanky') Object.assign(P2, { armL: { to: [0.0, 0.13], rel: 'head' }, props: [{ type: 'hanky' }, null], expr: 'sick' });
          if (kind === 'peg') Object.assign(P2, { peg: true, expr: 'smug', armL: { to: [0.15, -1.75] }, armR: { to: [-0.15, -1.82] } });
          if (kind === 'fan') Object.assign(P2, { armR: { to: [0.42, 0.05 + Math.sin(t * 14 + k) * 0.12], rel: 'head', stiff: 26 }, props: [null, { type: 'fan', angle: Math.sin(t * 14 + k) * 0.35 }] });
          if (kind === 'puff') Object.assign(P2, { expr: 'worried', mouthType: 'puff', eyes: 'wide', stretch: 0.03 + Math.sin(t * 3) * 0.01 });
          if (kind === 'paper') Object.assign(P2, { armR: { to: [0.0, 0.12], rel: 'head' }, armL: { to: [-0.1, 0.18], rel: 'head' }, props: [null, { type: 'paper' }] });
          if (kind === 'tongue') Object.assign(P2, { expr: 'sick', mouthType: 'tongue', mouth: 1, headY: bump((t * 1.3) % 1.4, 0.5, 0.08) * 0.05, armR: { to: [0.05, -1.45] } });
          m.a.update(P2, ctx.camera);
        });
      },
    });
  }

  // 7 — DISRAELI RUNS OUT -------------------------------------------------------------
  {
    const a = cut(9), b = cut(10);
    add('disraeli', a, b, {
      env: chamber, light: 'interior', focus: [0, 0, 0], shadow: 18,
      look: { focus: 6, aperture: 22, maxCoc: 14, exposure: 1.15, saturation: 1.3, contrast: 1.1, highTint: [0.05, 0.02, -0.02] },
      setup(ctx) {
        ctx.env.refs.table.visible = false;
        const dis = ctx.actor('disraeli', { height: 1.72, res: 1.2 }, [0, 0, -12]);
        const mpsR = seatMPs(ctx, 1, [[0, -4, 1], [1, -6, 2], [0, -8.5, 3], [1, -1.5, 4], [2, -4, 5]]);
        const mpsL = seatMPs(ctx, -1, [[0, -5, 6], [1, -2.5, 7], [0, -9, 8], [1, -7, 9], [2, -3.5, 10]]);
        return { dis, mps: mpsR.concat(mpsL) };
      },
      update(t, ctx, s) {
        const dur = 4.7;
        const z = lerp(-9.0, 4.6, smooth(t / dur) * 0.5 + (t / dur) * 0.5);
        const x = Math.sin(t * 2.2) * 0.25;
        s.dis.group.position.set(x, 0, z);
        const camZ = Math.min(z + 4.4 - (t / dur) * 2.0, 9.0);
        camKeys(ctx.camera, t, [[0, [0.6, 1.45, camZ], [0.0, 1.35, z - 2], 44]]);
        ctx.camera.position.set(0.5 + Math.sin(t * 0.8) * 0.1, 1.7, camZ); ctx.camera.lookAt(x * 0.5, 1.3, z - 1.5);
        s.dis.update({ t, walk: t * 13, run: true, expr: 'sick', light: 0.5, seed: 30, armL: { to: [0.0, 0.13], rel: 'head' }, props: [{ type: 'hanky' }, { type: 'papers' }], armR: { a1: 1.2 + Math.sin(t * 13) * 0.4, a2: 0.6 }, lean: 0.06 }, ctx.camera);
        s.mps.forEach((m, k) => m.a.update({ t, seed: k + 40, light: 0.5, expr: k % 2 ? 'disgust' : 'shocked', tintAmt: 0.5, look: clamp01((z - m.z) / 6) * 0.8 * (m.x > 0 ? -1 : 1), armL: k % 2 ? { to: [0.0, 0.13], rel: 'head' } : null, props: [k % 2 ? { type: 'hanky' } : null, null] }, ctx.camera));
      },
    });
  }

  // 8 — NEWSPAPER PLACARD: THE GREAT STINK ---------------------------------------------
  {
    const a = cut(10), b = cut(11);
    add('newspaper', a, b, {
      env: streetClean, light: 'stink', focus: [3, 0, -2], shadow: 12,
      look: { ...DAY_LOOK, focus: 3.4, aperture: 26 },
      setup(ctx) {
        const pl = placard(); pl.position.set(3.3, 0.2, -2.0); pl.rotation.y = -0.35; ctx.add(pl);
        const boy = ctx.actor('newsboy', { height: 1.25, res: 1.0 }, [2.4, 0.2, -1.5]);
        const lady = ctx.actor('lady', { height: 1.65, res: 0.8 }, [-1.5, 0, -7]);
        return { boy, lady };
      },
      update(t, ctx, s) {
        camKeys(ctx.camera, t, [[0, [2.0, 1.25, 3.4], [2.75, 1.2, -1.8], 44], [1.95, [2.7, 1.05, 1.3], [3.3, 0.62, -2.0], 40]]);
        s.boy.update({ t, expr: 'shout', mouth: 0.6 + Math.abs(Math.sin(t * 8)) * 0.4, light: -0.6, seed: 50, armR: { a1: 2.7 + Math.sin(t * 6) * 0.15, a2: 0.2 }, props: [null, { type: 'paper' }], squash: -Math.abs(Math.sin(t * 6)) * 0.03 }, ctx.camera);
        s.lady.group.position.set(-1.5 + t * 0.3, 0, -7);
        s.lady.update({ t, walk: t * 7, expr: 'disgust', light: -0.6, seed: 51, armL: { to: [0.0, 0.13], rel: 'head' }, props: [{ type: 'hanky' }, null] }, ctx.camera);
      },
    });
  }

  // 9 — THE ENGINEER'S PLANS: "too expensive" ------------------------------------------
  {
    const a = cut(11), b = cut(14);
    const tBeg = at(Ls[12], a), tNo = at(Ls[13], a);
    add('plans', a, b, {
      env: chamber, light: 'interior', focus: [0, 0, -3], shadow: 10,
      look: { focus: 4.2, aperture: 20, maxCoc: 14, exposure: 1.15, saturation: 1.28, contrast: 1.1, highTint: [0.05, 0.02, -0.02] },
      setup(ctx) {
        ctx.env.refs.table.visible = true;
        const bp = blueprint(); bp.position.set(-0.25, 1.087, -2.75); bp.rotation.z = Math.PI / 2 + 0.08; ctx.add(bp);
        const baz = ctx.actor('bazalgette', { height: 1.78, res: 1.1 }, [-1.55, 0, -2.6]);
        const mp = ctx.actor(mpSpec(2), { height: 1.72, res: 1.1 }, [-1.65, 0, -3.5]);
        const crowd = seatMPs(ctx, -1, [[0, -1.7, 3, 0.7], [0, -4.4, 6, 0.7], [1, -3.1, 8, 0.7], [1, -1.4, 10, 0.7], [1, -4.9, 4, 0.7], [2, -2.3, 12, 0.7], [2, -4.0, 5, 0.7]]);
        return { baz, mp, crowd };
      },
      update(t, ctx, s) {
        camKeys(ctx.camera, t, [[0, [3.0, 2.25, -3.05], [-1.55, 1.25, -3.05], 42], [tBeg - 0.3, [2.8, 2.2, -3.05], [-1.55, 1.25, -3.05], 42], [tBeg + 0.5, [2.15, 1.9, -3.05], [-1.55, 1.38, -3.05], 44], [tNo - 0.3, [2.0, 1.88, -3.05], [-1.55, 1.38, -3.05], 44], [tNo + 0.3, [1.25, 1.78, -3.55], [-1.6, 1.5, -3.5], 40], [5.4, [1.12, 1.78, -3.55], [-1.6, 1.5, -3.5], 40]]);
        s.crowd.forEach((m, k) => m.a.update({ t, seed: k + 70, light: 0.4, expr: t > tNo ? ['laugh', 'smug', 'laugh', 'smug', 'happy', 'laugh', 'smug'][k] : ['thinking', 'neutral', 'smug', 'thinking', 'neutral', 'smug', 'thinking'][k], look: 0.5 }, ctx.camera));
        const plead = t > tBeg && t < tNo;
        s.baz.update({ t, seed: 60, light: 0.6, expr: t < tBeg ? 'determined' : t < tNo ? 'worried' : 'sad', look: -0.6,
          armR: plead ? { to: [0.35, -1.95 + Math.sin(t * 5) * 0.08] } : { to: [0.6, -1.4] }, armL: plead ? { to: [0.15, -1.9 + Math.sin(t * 5 + 1) * 0.08] } : { a1: 0.2, a2: 0.2 },
          props: [null, plead ? null : { type: 'scroll', angle: 0.3 }] }, ctx.camera);
        const no = t > tNo;
        const shake = no ? 0 : (t > tBeg ? Math.sin(t * 7) * 0.08 : 0);
        s.mp.update({ t, seed: 61, light: 0.6, expr: no ? 'smug' : (t > tBeg ? 'angry' : 'thinking'), look: no ? 0.3 : 0.6, tilt: shake,
          armL: { to: [0.2, -1.75] }, armR: no ? { a1: 2.0 + Math.sin((t - tNo) * 9) * 0.5, a2: 0.5 } : { to: [-0.2, -1.7] } }, ctx.camera);
      },
    });
  }

  // 10 — 18 DAYS: calendar flips, the stamp slams ---------------------------------------
  {
    const a = cut(14), b = cut(15);
    const tSlam = at(wordAt(14, 6), a) + 0.1;
    add('stamp', a, b, {
      env: chamber, light: 'interior', focus: [0, 1, -3], shadow: 4,
      look: { focus: 1.25, aperture: 14, maxCoc: 16, exposure: 1.2, saturation: 1.3, contrast: 1.1, highTint: [0.05, 0.02, -0.02] },
      setup(ctx) {
        ctx.env.refs.table.visible = true;
        const doc = billDoc(); doc.position.set(0.05, 1.087, -2.7); doc.rotation.z = -0.06; ctx.add(doc);
        const cal = calendarBlock(); cal.position.set(-0.6, 1.08, -3.1); cal.rotation.y = 0.3; ctx.add(cal);
        const st = stampProp(); ctx.add(st);
        return { doc, cal, st, lastN: 1, stamped: 0 };
      },
      update(t, ctx, s) {
        camKeys(ctx.camera, t, [[0, [-0.2, 1.6, -1.85], [-0.6, 1.34, -3.1], 40], [tSlam - 0.75, [-0.22, 1.58, -1.95], [-0.6, 1.34, -3.1], 40], [tSlam - 0.18, [0.15, 2.2, -1.75], [0.06, 1.15, -2.72], 44], [2.3, [0.14, 2.12, -1.85], [0.06, 1.15, -2.72], 44]]);
        const n = Math.min(18, 1 + Math.floor(clamp01(t / (tSlam - 0.15)) * 17.99));
        if (n !== s.lastN) { const r = s.cal.userData.res, fr = s.cal.userData.fres; drawCal(r.c.getContext('2d'), 256, 300, n); r.t.needsUpdate = true; drawCal(fr.c.getContext('2d'), 256, 300, n - 1); fr.t.needsUpdate = true; s.lastN = n; }
        const fp = (clamp01(t / (tSlam - 0.15)) * 17) % 1;
        const fl = s.cal.userData.flip; fl.position.set(0, 0.47, 0.07); fl.rotation.x = -fp * 2.6; fl.visible = n < 18;
        // stamp: rises, hangs, slams
        const down = t < tSlam ? 0.55 - smooth((t - (tSlam - 0.5)) / 0.4) * 0.15 + (t > tSlam - 0.1 ? -0.4 * ((t - (tSlam - 0.1)) / 0.1) : 0) : (t < tSlam + 0.35 ? 0 : smooth((t - tSlam - 0.35) / 0.3) * 0.5);
        s.st.position.set(0.12, 1.09 + Math.max(0, down), -2.62); s.st.rotation.y = -0.2;
        const stamped = t >= tSlam ? 1 : 0;
        if (stamped !== s.stamped) { const r = s.doc.userData.res; drawBill(r.c.getContext('2d'), 512, 680, stamped); r.t.needsUpdate = true; s.stamped = stamped; }
        ctx.lookOverride = { exposure: 1.2 + (t > tSlam && t < tSlam + 0.12 ? 0.35 : 0) };
        if (t > tSlam && t < tSlam + 0.15) { ctx.camera.position.y += Math.sin(t * 90) * 0.012; }
      },
    });
  }

  // 11 — MIASMA: "bad air" creeping down a dusky street ----------------------------------
  {
    const a = cut(15), b = cut(17);
    const tChol = at(Ls[16], a);
    add('miasma', a, b, {
      env: streetDusk, light: 'dusk', focus: [0, 0, -6], shadow: 18,
      look: { focus: 6, aperture: 18, maxCoc: 14, exposure: 1.1, saturation: 1.3, contrast: 1.12, shadowTint: [0.01, -0.01, 0.07], highTint: [0.05, 0.01, -0.02] },
      setup(ctx) {
        const face = miasmaCard(3.4, 2.5); ctx.add(face.mesh);
        const fogs = [0, 1].map(i => { const f = fogPlane(9, 30, '#d4dc98', 0.09, i + 1); f.position.set(0, 0.4 + i * 0.5, -22); ctx.add(f); return f; });
        const lady = ctx.actor('lady2', { height: 1.62, res: 0.9 }, [1.8, 0.2, -3]);
        const kid = ctx.actor('kidA', { height: 1.15, res: 0.9 }, [2.5, 0.2, -3.4]);
        const man = ctx.actor(mpSpec(5), { height: 1.75, res: 0.9 }, [-2.2, 0.2, -5]);
        const lines = stinkLinesCard(1.6, 2); ctx.add(lines.mesh);
        return { face, fogs, lady, kid, man, lines };
      },
      update(t, ctx, s) {
        const fz = lerp(-20, -6.5, smooth(t / 5.0));
        camKeys(ctx.camera, t, [[0, [0.4, 1.5, 6.0], [0, 2.0, -6], 44], [tChol - 0.4, [0.3, 1.55, 4.8], [0, 2.1, -7], 44], [tChol + 0.4, [0.1, 2.1, fz + 5.4], [0, 2.4, fz], 44], [6, [0.1, 2.15, fz + 4.8], [0, 2.4, fz], 44]]);
        s.face.mesh.position.set(Math.sin(t * 0.7) * 0.6, 2.5 + Math.sin(t * 1.4) * 0.15, fz); s.face.update({ t, mood: t > tChol ? 'evil' : 'grumpy', look: Math.sin(t * 0.9) * 0.8 }, ctx.camera);
        s.fogs.forEach((f, i) => { f.userData.tex.offset.set(t * 0.02 * (i + 1), -t * 0.04); });
        s.lady.group.position.set(1.8 - t * 0.45, 0.2, -3 + t * 0.5); s.kid.group.position.set(2.5 - t * 0.45, 0.2, -3.4 + t * 0.5);
        s.lady.update({ t, walk: t * 8, expr: 'worried', light: -0.8, seed: 70, armL: { to: [0.0, 0.18], rel: 'head' }, armR: { to: [0.75, -1.4] }, props: [{ type: 'hanky' }, null], look: 0.5 }, ctx.camera);
        s.kid.update({ t, walk: t * 9, expr: 'worried', light: -0.8, seed: 71, armR: { to: [0.0, 0.18], rel: 'head' }, look: 0.6 }, ctx.camera);
        s.man.update({ t, expr: 'shocked', light: -0.8, seed: 72, armL: { to: [-0.05, 0.25], rel: 'head' }, look: 0.7 }, ctx.camera);
        s.lines.mesh.position.set(0.8, 2.2, fz + 1); s.lines.update({ t }, ctx.camera);
      },
    });
  }

  // 12 — "THE STINK HAD TO GO": MPs on their feet, the cloud flees --------------------------
  {
    const a = cut(17), b = cut(18);
    add('mustgo', a, b, {
      env: chamber, light: 'interior', focus: [3, 0, -3], shadow: 16,
      look: { focus: 5, aperture: 18, maxCoc: 12, exposure: 1.15, saturation: 1.32, contrast: 1.12, highTint: [0.05, 0.02, -0.02] },
      setup(ctx) {
        ctx.env.refs.table.visible = true;
        const mps = seatMPs(ctx, 1, [[0, 0.5, 2, 0.9], [0, -1.4, 4, 0.9], [1, -0.4, 6], [1, -2.6, 8], [0, -3.4, 10], [2, -1.6, 1], [2, -3.8, 3]]);
        const face = miasmaCard(2.2, 1.6); ctx.add(face.mesh);
        return { mps, face };
      },
      update(t, ctx, s) {
        camKeys(ctx.camera, t, [[0, [-1.3, 1.95, 3.7], [4.0, 2.25, -1.4], 42], [2.4, [-1.1, 1.9, 3.2], [4.0, 2.3, -1.4], 42]]);
        s.mps.forEach((m, k) => {
          const up = smooth((t - 0.1 - k * 0.05) / 0.25);
          m.a.group.position.set(m.x, m.y + up * 0.65 + 0.06 * bump(t, 0.3 + k * 0.05, 0.08), m.z);
          const shake = Math.sin(t * 12 + k * 2) * 0.25;
          m.a.update({ t, seed: k + 80, light: 0.6, expr: k % 3 === 2 ? 'shout' : 'angry', mouth: 0.6 + Math.abs(Math.sin(t * 9 + k)) * 0.4, look: -0.8,
            armR: k % 2 ? { a1: 2.6 + shake * 0.4, a2: 0.2 } : { to: [-0.9, -2.7] }, armL: k % 2 ? null : { a1: 0.3, a2: 1.8 + shake } }, ctx.camera);
        });
        // the cloud hovers over the benches, gets shouted at, and bolts
        const flee = smooth((t - 1.0) / 1.1);
        const fx = lerp(2.4, -9, flee * flee);
        s.face.mesh.position.set(fx, 2.75 + Math.sin(t * 5) * 0.08 + flee * 0.8, lerp(-0.6, 1.5, flee));
        s.face.update({ t, mood: 'scared', look: -1 }, ctx.camera);
      },
    });
  }

  // 13 — BAZALGETTE'S TUNNELS ------------------------------------------------------------
  const tCarry = wordAt(18, 12) - 0.1;
  {
    const a = cut(18), b = tCarry;
    const tMiles = at(wordAt(18, 7), a);
    add('tunnel', a, b, {
      env: tunnel, light: 'tunnel', focus: [0, 0, -10], shadow: 12,
      look: { focus: 4.0, aperture: 18, maxCoc: 14, exposure: 1.35, saturation: 1.3, contrast: 1.12, lift: [0.06, 0.04, 0.07], shadowTint: [-0.01, 0.0, 0.06], highTint: [0.06, 0.02, -0.03] },
      setup(ctx) {
        const baz = ctx.actor('bazalgette', { height: 1.78, res: 1.1 }, [-1.45, 0.8, -12]);
        const d1 = ctx.actor('digger', { height: 1.72, res: 0.8 }, [1.0, 0.35, -19]);
        const d2 = ctx.actor('digger2', { height: 1.72, res: 0.8 }, [1.55, 0.8, -9]);
        const d3 = ctx.actor('worker', { height: 1.7, res: 0.8 }, [-1.6, 0.8, -22]);
        return { baz, d1, d2, d3 };
      },
      update(t, ctx, s) {
        const z = lerp(-12, -7.2, smooth(t / 3.9) * 0.4 + (t / 3.9) * 0.6);
        const walking = t < 3.5;
        s.baz.group.position.set(-1.4, 0.8, z);
        ctx.camera.position.set(-0.75, 1.95, z + 4.3); ctx.camera.lookAt(-1.25, 1.62, z - 2.5); ctx.camera.fov = 44; ctx.camera.updateProjectionMatrix();
        // he sweeps his arm down the tunnel on "a thousand miles"
        const sweep = smooth((t - tMiles + 0.2) / 0.35) * (1 - smooth((t - tMiles - 1.2) / 0.4));
        s.baz.update({ t, walk: walking ? t * 6.2 : undefined, expr: sweep > 0.5 ? 'happy' : 'determined', light: 0.8, seed: 90,
          armR: sweep > 0.05 ? { a1: 0.9 + sweep * 1.2, a2: 0.1 } : { a1: 0.9, a2: 0.4 }, props: [{ type: 'lantern' }, sweep > 0.05 ? null : { type: 'scroll', angle: -0.5 }], look: 0.4 }, ctx.camera);
        const sw = Math.sin(t * 5.5);
        s.d1.update({ t, expr: 'determined', light: 0.4, seed: 91, armR: { a1: 2.3 + sw * 0.9, a2: 0.3, stiff: 22 }, armL: { a1: 2.1 + sw * 0.9, a2: 0.4, stiff: 22 }, props: [null, { type: 'pick', angle: -0.2 + sw * 0.6 }], squash: Math.max(0, -sw) * 0.03, lean: sw * 0.06 }, ctx.camera);
        // a bricklayer passing bricks along
        const lay = (t * 1.1) % 1;
        s.d2.update({ t, expr: 'whistle', light: -0.6, seed: 92, armL: { a1: 0.6 + Math.sin(lay * Math.PI * 2) * 0.7, a2: 0.6, stiff: 18 }, armR: { a1: 0.5 + Math.sin(lay * Math.PI * 2) * 0.7, a2: 0.6, stiff: 18 }, props: [{ type: 'brick' }, null], look: -0.5, lean: Math.sin(lay * Math.PI * 2) * 0.07 }, ctx.camera);
        s.d3.group.position.set(-1.6, 0.8, -22 + t * 0.9);
        s.d3.update({ t, walk: t * 6, expr: 'happy', light: 0.6, seed: 93, armR: { a1: 0.6, a2: 1.2 }, props: [null, { type: 'bucket' }] }, ctx.camera);
      },
    });
  }

  // 14 — CROSS SECTION: under the street, the filth is carried far away -------------------------
  {
    const a = tCarry, b = cut(19);
    add('section', a, b, {
      env: section, light: 'bright', focus: [0, -6, -5], shadow: 40,
      look: { focus: 23, aperture: 4, maxCoc: 6, exposure: 1.05, saturation: 1.32, contrast: 1.1, push: 0.006 },
      setup(ctx) {
        // junk riding the current: boots, bottles, a happy rat on a plank
        const junk = [];
        const junkDraw = [
          (c) => { c.fillStyle = '#4a3a30'; c.beginPath(); c.moveTo(-0.5, -0.6); c.lineTo(0, -0.6); c.lineTo(0, 0.1); c.lineTo(0.7, 0.2); c.lineTo(0.7, 0.5); c.lineTo(-0.5, 0.5); c.closePath(); c.fill(); c.stroke(); },
          (c) => { c.fillStyle = '#5f8a5a'; c.beginPath(); c.roundRect(-0.7, -0.22, 1.1, 0.44, 0.15); c.fill(); c.stroke(); c.beginPath(); c.rect(0.4, -0.1, 0.35, 0.2); c.fill(); c.stroke(); },
          (c) => { c.fillStyle = '#c9b48a'; c.beginPath(); c.ellipse(0, 0, 0.6, 0.35, 0.3, 0, 7); c.fill(); c.stroke(); c.fillStyle = '#8a6a4a'; c.fillRect(-0.3, -0.05, 0.6, 0.1); },
        ];
        for (let i = 0; i < 7; i++) {
          const d = junkDraw[i % 3];
          const sp = new SpriteCard(0.9, 0.9, (c, W, H) => { c.save(); c.translate(W / 2, H / 2); c.scale(W / 2.2, W / 2.2); c.lineWidth = 0.07; c.strokeStyle = INK; c.lineJoin = 'round'; d(c); c.restore(); }, { pxW: 128, pxH: 128 });
          ctx.add(sp.mesh); junk.push(sp);
        }
        const rat = new SpriteCard(1.3, 0.95, (c, W, H, st) => { // a happy rat surfing on a plank
          c.save(); c.translate(W / 2, H / 2); c.scale(W / 3, W / 3); c.lineWidth = 0.07; c.strokeStyle = INK;
          c.fillStyle = '#a07850'; c.fillRect(-1.3, 0.55, 2.6, 0.25); c.strokeRect(-1.3, 0.55, 2.6, 0.25);
          c.fillStyle = '#8a8a96'; c.beginPath(); c.ellipse(0, 0.15, 0.7, 0.4, 0, 0, 7); c.fill(); c.stroke();
          c.beginPath(); c.ellipse(0.75, -0.05, 0.32, 0.26, 0, 0, 7); c.fill(); c.stroke();
          c.fillStyle = '#e8a0a8'; c.beginPath(); c.arc(0.62, -0.3, 0.13, 0, 7); c.fill(); c.stroke();
          c.fillStyle = '#2a1f33'; c.beginPath(); c.arc(0.85, -0.1, 0.05, 0, 7); c.fill();
          c.beginPath(); c.arc(0.88, 0.05, 0.1, 0.2, Math.PI - 0.2); c.stroke();
          c.beginPath(); c.moveTo(-0.7, 0.2); c.quadraticCurveTo(-1.2, 0.0, -1.3, -0.3 + Math.sin((st.t || 0) * 6) * 0.1); c.stroke();
          c.beginPath(); c.moveTo(0.2, -0.1); c.lineTo(0.5, -0.6 + Math.sin((st.t || 0) * 8) * 0.1); c.stroke();
          c.restore(); }, { pxW: 256, pxH: 186 });
        ctx.add(rat.mesh);
        // drips falling down each house drain into the main sewer
        const drops = [];
        for (let i = 0; i < 9; i++) { const m = P.mesh(new THREE.SphereGeometry(0.18, 8, 6), new THREE.MeshLambertMaterial({ color: '#7a6230', emissive: '#2a1e08' }), 0, 0, 0); m.castShadow = false; ctx.add(m); drops.push(m); }
        // people going about their day on the street above
        const walkers = [['lady', -6, 1], ['gent', 2, -1], ['kidA', -1, 1], ['newsboy', 7, -1]].map(([k, x, dir], i) => {
          const h = k === 'kidA' || k === 'newsboy' ? 1.15 : 1.7;
          const w = ctx.actor(k, { height: h, res: 0.6 }, [x, 0, -2.5 - i * 0.6]); return { w, x, dir, i };
        });
        return { junk, rat, drops, walkers };
      },
      update(t, ctx, s) {
        const cx = lerp(-12, 4, smooth(t / 2.6) * 0.4 + t / 2.6 * 0.6);
        ctx.camera.position.set(cx, -2.2, 22); ctx.camera.lookAt(cx + 1, -3.2, 0); ctx.camera.fov = 46; ctx.camera.updateProjectionMatrix();
        s.junk.forEach((sp, i) => { const x = cx - 9 + ((t * 2.6 + i * 3.1) % 21); sp.mesh.position.set(x, -8.25 + Math.sin(t * 4 + i) * 0.06, 1.0); sp.mesh.rotation.z = Math.sin(t * 3 + i) * 0.25; sp.update({}, ctx.camera, false); });
        s.rat.mesh.position.set(cx - 1.5 + t * 2.0, -8.15 + Math.sin(t * 5) * 0.06, 1.1); s.rat.update({ t }, ctx.camera, false);
        s.drops.forEach((m, i) => { const hx = -80 + (i * 2 + Math.floor((cx + 80) / 18) * 2) * 9 + 2; const ph = (t * 1.3 + i * 0.37) % 1; m.position.set(hx, -0.6 - ph * 5.4, 0.25); m.visible = Math.abs(hx - cx) < 9; });
        s.walkers.forEach(({ w, x, dir, i }) => { w.group.position.set(x + dir * t * 1.1, 0, -2.5 - i * 0.6); w.update({ t, walk: t * 7, seed: 140 + i, light: -0.6, expr: 'happy', flip: dir < 0 }, ctx.camera); });
      },
    });
  }

  // 15 — CLEAN STREET: cholera stops coming back --------------------------------------------
  {
    const a = cut(19), b = cut(20);
    add('clean', a, b, {
      env: streetClean, light: 'bright', focus: [0, 0, -3], shadow: 16,
      look: { ...DAY_LOOK, focus: 5.0, aperture: 20, exposure: 1.05, saturation: 1.38 },
      setup(ctx) {
        const k1 = ctx.actor('kidA', { height: 1.15, res: 1.0 }, [0.35, 0.0, 0.4]);
        const k2 = ctx.actor('kidB', { height: 1.1, res: 1.0 }, [-0.55, 0.0, -0.4]);
        const lady = ctx.actor('lady', { height: 1.65, res: 0.9 }, [-4.6, 0.2, -6.4]);
        const gent = ctx.actor('gent', { height: 1.75, res: 0.8 }, [2.6, 0.2, -9]);
        const birds = birdsCard(4, 1.6); ctx.add(birds.mesh);
        return { k1, k2, lady, gent, birds };
      },
      update(t, ctx, s) {
        camKeys(ctx.camera, t, [[0, [0.3, 1.3, 4.2], [-0.4, 1.6, -4], 46], [3.0, [0.2, 1.3, 3.5], [-0.4, 1.6, -4], 46]]);
        const hop1 = Math.abs(Math.sin(t * 5.5)), hop2 = Math.abs(Math.sin(t * 5.5 + 1.5));
        s.k1.group.position.set(0.35, hop1 * 0.35, 0.4); s.k2.group.position.set(-0.55, hop2 * 0.35, -0.4);
        s.k1.update({ t, expr: 'laugh', light: -0.6, seed: 100, armL: { a1: 2.4, a2: 0.3 }, armR: { a1: 2.4, a2: 0.3 }, squash: -hop1 * 0.02 }, ctx.camera);
        s.k2.update({ t, expr: 'happy', light: -0.6, seed: 101, armL: { a1: 1.6 + hop2, a2: 0.4 }, armR: { a1: 1.6 + hop2, a2: 0.4 } }, ctx.camera);
        s.lady.update({ t, expr: 'happy', light: -0.6, seed: 102, armL: { a1: 0.9, a2: 0.6 }, props: [{ type: 'bucket' }, null], look: 0.4 }, ctx.camera);
        s.gent.group.position.set(2.6 - t * 0.5, 0.2, -9 + t * 0.4);
        s.gent.update({ t, walk: t * 7, expr: 'whistle', light: -0.6, seed: 103, armR: { a1: 0.3, a2: 0.1 }, props: [null, { type: 'cane' }] }, ctx.camera);
        s.birds.mesh.position.set(-0.5, 4.2, -6); s.birds.update({ t }, ctx.camera);
      },
    });
  }

  // 16 — NIGHT: "there's just one problem" — the cloud is caught, then plays innocent -----------
  {
    const a = cut(20), b = cut(22);
    const tNever = at(Ls[21], a);
    add('problem', a, b, {
      env: streetNight, light: 'night', focus: [0, 0, -3], shadow: 14,
      look: { focus: 3.6, aperture: 22, maxCoc: 16, exposure: 1.25, saturation: 1.25, contrast: 1.12, lift: [0.05, 0.05, 0.11], shadowTint: [-0.02, 0.0, 0.08], highTint: [0.04, 0.02, -0.01] },
      setup(ctx) { const face = miasmaCard(1.9, 1.4); ctx.add(face.mesh); return { face, k: 1 }; },
      update(t, ctx, s) {
        camKeys(ctx.camera, t, [[0, [0.2, 1.8, 4.6], [0, 2.0, -1.5], 44], [2.9, [0.15, 1.85, 3.6], [0, 2.05, -1.5], 44]]);
        // sneaks in from the left, freezes on the record scratch, then puts its halo on
        const enter = smooth(t / 0.55);
        const freeze = bump(t, 0.6, 0.12);
        const x = lerp(-2.6, 0, enter) + Math.sin(t * 0.8) * 0.12 * smooth((t - 1) / 1);
        s.face.mesh.position.set(x, 2.15 + Math.sin(t * 2) * 0.08 + freeze * 0.12, -1.2);
        const sc = 1 + freeze * 0.12 - 0.08 * bump(t, tNever, 0.08);
        s.face.mesh.scale.set(sc, 2 - sc, 1);
        s.face.update({ t, mood: t < tNever - 0.05 ? 'scared' : 'innocent', look: t < tNever ? Math.sin(t * 7) * 0.8 : 0, color: '#a6c95a' }, ctx.camera);
      },
    });
  }

  // 17 — JOHN SNOW: germs in the glass, then the proof held high ------------------------------
  {
    const a = cut(22), b = cut(24);
    const tSnow = at(Ls[23], a);
    const tDirty = at(wordAt(22, 3), a);
    add('snow', a, b, {
      env: streetNight, light: 'night', focus: [-5, 0, -6], shadow: 10,
      look: { focus: 3.2, aperture: 22, maxCoc: 16, exposure: 1.3, saturation: 1.25, contrast: 1.12, lift: [0.05, 0.05, 0.11], shadowTint: [-0.02, 0.0, 0.08], highTint: [0.05, 0.02, -0.01] },
      setup(ctx) {
        const snow = ctx.actor('snow', { height: 1.74, res: 1.3 }, [-4.55, 0.2, -4.6]);
        const lamp = P.gasLamp(true, 3.4); lamp.position.set(-4.6, 0.2, -8.2); ctx.add(lamp);
        return { snow };
      },
      update(t, ctx, s) {
        // push in on the glass as the germs appear, pull back for "proved it"
        camKeys(ctx.camera, t, [[0, [-3.15, 1.25, -1.2], [-5.0, 1.55, -5.6], 44], [tDirty - 0.2, [-3.55, 1.65, -2.6], [-4.75, 1.75, -4.75], 42], [tSnow - 0.45, [-3.75, 1.75, -3.2], [-4.7, 1.8, -4.7], 40],
          [tSnow + 0.2, [-3.6, 1.5, -2.5], [-4.7, 1.55, -4.8], 44], [5.0, [-3.65, 1.5, -2.75], [-4.7, 1.55, -4.8], 44]]);
        const lift = t > tSnow;
        const germs = smooth((t - tDirty + 0.3) / 0.5);
        s.snow.update({ t, seed: 110, light: -0.5, expr: lift ? 'determined' : germs > 0.5 ? 'shocked' : 'thinking', look: lift ? 0.2 : 0.7, lookY: lift ? 0 : -0.3, popAmt: 0.1,
          armR: lift ? { to: [0.55, -3.25] } : { to: [0.42, -2.62] }, props: [null, { type: 'germglass', scale: 1.7, germs }], armL: lift ? { to: [-0.85, -2.3] } : null,
          stretch: lift ? 0.04 * bump(t, tSnow + 0.1, 0.12) : 0 }, ctx.camera);
        const h = ctx.env.refs.pump.userData.handle; h.rotation.x = 0.35 + Math.sin(t * 2.5) * 0.25 * (t < tDirty ? 1 : 0);
      },
    });
  }

  // 18 — HE DIED THAT SAME SUMMER: Snow walks off into the fog -------------------------------
  const tWhile = wordAt(24, 5) - 0.1;
  {
    const a = cut(24), b = tWhile;
    add('snowexit', a, b, {
      env: streetNight, light: 'night', focus: [0, 0, -10], shadow: 14,
      look: { focus: 9, aperture: 14, maxCoc: 12, exposure: 1.2, saturation: 1.15, contrast: 1.1, lift: [0.05, 0.05, 0.12], shadowTint: [-0.02, 0.0, 0.09], highTint: [0.03, 0.02, 0.0] },
      setup(ctx) {
        const snow = ctx.actor('snow', { height: 1.74, res: 1.0 }, [0.4, 0.0, -6]);
        const fogs = [0, 1].map(i => { const f = fogPlane(12, 60, '#8fa0d8', 0.4, i + 5); f.position.set(0, 0.4 + i * 0.4, -30); ctx.add(f); return f; });
        return { snow, fogs };
      },
      update(t, ctx, s) {
        camKeys(ctx.camera, t, [[0, [0.6, 1.6, 0.8], [0.3, 1.4, -10], 42], [2.0, [0.6, 1.6, 0.4], [0.3, 1.4, -10], 42]]);
        const z = -5.5 - t * 1.6;
        s.snow.group.position.set(0.4, 0, z);
        s.snow.update({ t, walk: t * 6, back: true, seed: 111, light: -0.4 }, ctx.camera);
        s.snow.mat.opacity = 1 - smooth((t - 0.5) / 1.4);
        s.snow.mat.alphaTest = 0.01;
        s.fogs.forEach((f, i) => f.userData.tex.offset.set(t * 0.03 * (i + 1), -t * 0.02));
      },
    });
  }

  // 19 — PARLIAMENT AT NIGHT, busy holding its nose -------------------------------------------
  {
    const a = tWhile, b = cut(25);
    add('parlnight', a, b, {
      env: riverNight, light: 'night', focus: [0, 0, -80], shadow: 25,
      look: { focus: 9.5, aperture: 14, maxCoc: 12, exposure: 1.3, saturation: 1.25, contrast: 1.1, lift: [0.05, 0.05, 0.11], shadowTint: [-0.02, 0.0, 0.08], highTint: [0.05, 0.02, -0.01] },
      setup(ctx) {
        const mps = [0, 1, 2, 3].map(i => ctx.actor(mpSpec(i * 2 + 1), { height: 1.75, res: 0.9 }, [-1.6 + i * 1.05, 0.1, -79.2 - (i % 2) * 0.5]));
        [-2.75, 2.7].forEach(x => { const l = P.gasLamp(true, 3.4); l.position.set(x, 0.1, -78.6); ctx.add(l); });
        return { mps };
      },
      update(t, ctx, s) {
        camKeys(ctx.camera, t, [[0, [0.6, 2.1, -69.0], [0, 1.45, -79.4], 46], [2.6, [0.45, 1.95, -71.2], [0, 1.4, -79.4], 44]]);
        const kinds = ['peg', 'fan', 'hanky', 'puff'];
        s.mps.forEach((m, k) => {
          const P2 = { t, seed: 120 + k, light: 0.6, tintAmt: 0.6, expr: 'disgust' };
          const kind = kinds[k];
          if (kind === 'peg') Object.assign(P2, { peg: true, expr: 'smug', armL: { to: [0.15, -1.75] }, armR: { to: [-0.15, -1.82] } });
          if (kind === 'fan') Object.assign(P2, { armR: { to: [0.42, 0.05 + Math.sin(t * 14) * 0.12], rel: 'head', stiff: 26 }, props: [null, { type: 'fan', angle: Math.sin(t * 14) * 0.35 }] });
          if (kind === 'hanky') Object.assign(P2, { expr: 'sick', armL: { to: [0.0, 0.13], rel: 'head' }, props: [{ type: 'hanky' }, null] });
          if (kind === 'puff') { const gasp = bump(t, 1.4, 0.12); Object.assign(P2, { expr: gasp > 0.3 ? 'shocked' : 'worried', mouthType: gasp > 0.3 ? 'open' : 'puff', eyes: 'wide', stretch: 0.04 - gasp * 0.08 }); }
          m.update(P2, ctx.camera);
        });
      },
    });
  }

  // 20 — FINALE: right answer, wrong reason ----------------------------------------------------
  {
    const a = cut(25), b = D + 0.5;
    const tWrong = at(Ls[26], a);
    add('finale', a, b, {
      env: riverNight, light: 'night', focus: [0, 0, 3], shadow: 12,
      look: { focus: 4.6, aperture: 26, maxCoc: 18, exposure: 1.3, saturation: 1.25, contrast: 1.12, lift: [0.05, 0.05, 0.11], shadowTint: [-0.02, 0.0, 0.08], highTint: [0.05, 0.02, -0.01] },
      setup(ctx) {
        const gent = ctx.actor('gent', { height: 1.75, res: 1.3 }, [-0.25, 0, 3]);
        const face = miasmaCard(1.6, 1.2); ctx.add(face.mesh);
        const lamp = P.gasLamp(true, 3.4); lamp.position.set(1.6, 0, 2.0); ctx.add(lamp);
        return { gent, face };
      },
      update(t, ctx, s) {
        camKeys(ctx.camera, t, [[0, [0.5, 1.3, 7.6], [-0.1, 1.75, 2], 44], [3.4, [0.4, 1.35, 6.9], [-0.1, 1.75, 2], 44]]);
        // "London got it right": hanky down, a deep proud breath, thumbs up
        const breath = smooth((t - 0.15) / 0.5);
        const shrug = t > tWrong;
        s.gent.update({ t, seed: 130, light: 0.6, popAmt: 0.12,
          expr: shrug ? 'smug' : breath > 0.5 ? 'happy' : 'sick', tintAmt: 1 - breath,
          armL: shrug ? { a1: 1.9, a2: -0.9 } : breath > 0.5 ? { a1: 0.25, a2: 0.2 } : { to: [0.0, 0.12], rel: 'head' }, props: [breath > 0.5 ? null : { type: 'hanky' }, null],
          armR: shrug ? { a1: 1.9, a2: -0.9 } : breath > 0.5 ? { a1: 2.5, a2: 0.4 } : { a1: 0.3, a2: 0.2 },
          eyes: breath > 0.4 && breath < 0.95 && !shrug ? 'closed' : undefined, stretch: 0.05 * bump(t, 0.6, 0.25) + (shrug ? 0.03 * bump(t, tWrong + 0.1, 0.1) : 0),
          brow: shrug ? [-0.3, 0.1] : undefined, tilt: shrug ? 0.12 : 0, headY: shrug ? 0.05 : 0 }, ctx.camera);
        const fu = smooth((t - tWrong - 0.3) / 0.9);
        s.face.mesh.position.set(lerp(-2.4, -0.95, fu), 2.75 + Math.sin(t * 2) * 0.06, 2.4); s.face.update({ t, mood: 'innocent' }, ctx.camera);
        s.face.mesh.visible = fu > 0.01;
        ctx.lookOverride = { fade: smooth((t - (b - a) + 0.45) / 0.4), fadeColor: '#0a0814' };
      },
    });
  }
  return S;
}
