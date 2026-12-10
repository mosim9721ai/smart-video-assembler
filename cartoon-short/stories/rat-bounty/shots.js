// Shot list for "The Rat Tail Bounty" (Hanoi, 1902). Every shot is a pure function of its local time.
import * as THREE from 'three';
import * as K from '../../src/kit.js';
import { SpriteCard, INK } from '../../src/chars.js';
import * as P from '../../src/props.js';
import * as E from './envs.js';
import * as R from './props.js';
import * as C from './cards.js';
import { CAST, localSpec } from './cast.js';

const { kf, camKeys, smooth, smoother, ramp, springIn, bump, clamp01, lerp, shake } = K;
const S = (name, a, b, def) => K.makeShot(CAST, name, a, b, def);

// ---------------------------------------------------------------- shared looks
const DAY = { aperture: 24, maxCoc: 16, exposure: 1.02, saturation: 1.3, contrast: 1.1, push: 0.012 };
const DUSK = { aperture: 22, maxCoc: 16, exposure: 1.2, saturation: 1.28, contrast: 1.1, highTint: [0.06, 0.02, -0.03], shadowTint: [0.0, -0.01, 0.05], push: 0.012 };
const NIGHT = { aperture: 22, maxCoc: 16, exposure: 1.2, saturation: 1.2, contrast: 1.1, shadowTint: [-0.01, 0.0, 0.07], push: 0.01 };
const SEWER = { aperture: 26, maxCoc: 16, exposure: 1.25, saturation: 1.15, contrast: 1.12, shadowTint: [-0.02, 0.02, 0.04], highTint: [0.05, 0.03, -0.02], push: 0.012 };
const INSIDE = { aperture: 22, maxCoc: 14, exposure: 1.12, saturation: 1.28, contrast: 1.1, highTint: [0.05, 0.02, -0.02], push: 0.012 };

const env = (key, f) => ctx => ctx.getEnv(key, f);
const blvd = env('blvd', () => E.buildBoulevard({}));
const blvdDusk = env('blvdD', () => E.buildBoulevard({ mode: 'dusk' }));
const blvdNight = env('blvdN', () => E.buildBoulevard({ mode: 'night' }));
const cutaway = env('cut', () => E.buildCutaway());
const sewer = env('sewer', () => E.buildSewer());
const bath = env('bath', () => E.buildBathroom());
const office = env('office', () => E.buildOffice());
const farm = env('farm', () => E.buildFarm());

// ---------------------------------------------------------------- small helpers
const U = 1.75 / 3.55;                       // metres per head unit of an adult actor
// world point of a hand target given in body units (x right, y negative up)
const hand = (a, bx, by, toward = 0.12) => [a.group.position.x + bx * U, a.group.position.y - by * U, a.group.position.z + toward];
function rat(ctx, size, pos) { const c = C.ratCard(size); c.mesh.position.set(...pos); ctx.add(c.mesh); c.size = size; return c; }
const ratY = size => size * 0.8 * 0.36;     // lift so the rat's feet touch the ground
function placeRat(c, x, y, z) { c.mesh.position.set(x, y + ratY(c.size), z); }
function emo(ctx, size, pos) { const c = C.emoteCard(size); c.mesh.position.set(...pos); ctx.add(c.mesh); return c; }
function spark(ctx, size, pos) { const c = C.sparkleCard(size); c.mesh.position.set(...pos); ctx.add(c.mesh); return c; }
function resetLid(ctx) { const m = ctx.env.refs.manhole; if (m) { m.lid.position.set(0, 0.03, 0); m.lid.rotation.set(0, 0, 0); m.lid.visible = true; } }
function plane(ctx, w, h, map, pos, ry = 0, opts = {}) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshLambertMaterial(Object.assign({ map, side: THREE.DoubleSide }, opts)));
  m.position.set(...pos); m.rotation.y = ry; m.castShadow = true; m.receiveShadow = true; ctx.add(m); return m;
}
const walkPh = (t, speed = 1) => t * 8.5 * speed;
// pop-in scale for emotes: springs in at a, fades out after a+hold
const popK = (t, a, hold = 0.9) => (t < a ? 0 : springIn(t, a, 0.28, 0.2)) * (1 - ramp(t, a + hold, 0.2));

// bold title tag drawn over the frame
function tag(o, W, H, text, sub, k, y = 0.2) {
  if (k <= 0.01) return;
  o.save(); o.translate(W / 2, H * y); const s = W / 1080; o.scale(s * (0.6 + 0.4 * k), s * (0.6 + 0.4 * k)); o.rotate(-0.03);
  o.globalAlpha = Math.min(1, k * 1.5);
  o.font = '700 104px Fredoka'; o.textAlign = 'center'; o.textBaseline = 'middle';
  const w = o.measureText(text).width + 90;
  o.fillStyle = '#3a2342'; o.beginPath(); o.roundRect(-w / 2 + 8, -78 + 10, w, 156, 30); o.fill();
  o.fillStyle = '#fff4dc'; o.beginPath(); o.roundRect(-w / 2, -78, w, 156, 30); o.fill();
  o.lineWidth = 10; o.strokeStyle = '#3a2342'; o.stroke();
  o.fillStyle = '#c0302f'; o.fillText(text, 0, 4);
  if (sub) { o.font = '700 46px Fredoka'; o.fillStyle = '#fff4dc'; o.strokeStyle = '#3a2342'; o.lineWidth = 12; o.strokeText(sub, 0, 128); o.fillText(sub, 0, 128); }
  o.restore();
}

// heap of comic dead rats (X eyes); n = how many are visible
function ratPileCard(w = 1.6) {
  const spots = []; let sd = 77; const rnd = () => { sd = (sd * 16807) % 2147483647; return sd / 2147483647; };
  for (let i = 0; i < 26; i++) { const row = Math.floor(Math.sqrt(i * 1.6)); spots.push({ x: (rnd() - 0.5) * (1 - row * 0.16) * 0.9, y: row * 0.11 + rnd() * 0.03, r: (rnd() - 0.5) * 1.4, f: rnd() < 0.5 }); }
  return new SpriteCard(w, w * 0.7, (c, W, H, st) => {
    const n = Math.min(spots.length, st.n || 0);
    for (let i = 0; i < n; i++) {
      const s = spots[i], land = i === n - 1 ? (st.landK ?? 1) : 1;
      c.save(); c.translate(W * (0.5 + s.x), H * (0.92 - s.y * 1.25) - (1 - land) * H * 0.4); c.rotate(s.r * land);
      const k = W / 9; c.scale(k * (s.f ? -1 : 1), k);
      C.drawRat(c, { t: 0, pose: 'dead', face: 'neutral', tail: 1, seed: i }); c.restore();
    }
  }, { pxW: 640, pxH: 448 });
}
// pink tails bunched inside the jar; fill 0..1.3 (over 1 spills)
function jarTailsCard(w = 0.44) {
  return new SpriteCard(w, w * 1.6, (c, W, H, st) => {
    const fill = st.fill || 0, t = st.t || 0; const n = Math.round(fill * 34);
    for (let i = 0; i < n; i++) {
      const u = i / 34, y = H * (0.97 - u * 0.6), x = W * (0.2 + ((i * 37) % 60) / 100);
      const sw = Math.sin(i * 1.7 + t * 2) * 0.2;
      c.strokeStyle = INK; c.lineWidth = W * 0.035; c.lineCap = 'round';
      c.beginPath(); c.moveTo(x, y); c.bezierCurveTo(x + W * (0.15 + sw * 0.2), y - H * 0.05, x - W * 0.1, y - H * 0.1, x + W * (0.1 + sw * 0.3), y - H * 0.16); c.stroke();
      c.strokeStyle = '#e3a1aa'; c.lineWidth = W * 0.02; c.stroke();
    }
    if (fill > 1) { // spilling over the rim
      const k = clamp01((fill - 1) / 0.3);
      for (let i = 0; i < 6; i++) {
        const x0 = W * (0.25 + i * 0.1), y0 = H * 0.36, dir = i < 3 ? -1 : 1, L = H * 0.22 * k * (0.7 + (i % 3) * 0.2);
        c.strokeStyle = INK; c.lineWidth = W * 0.035; c.beginPath(); c.moveTo(x0, y0); c.quadraticCurveTo(x0 + dir * W * 0.2, y0 - H * 0.08, x0 + dir * W * 0.32, y0 - H * 0.02 + L * 0.3); c.stroke();
        c.strokeStyle = '#e3a1aa'; c.lineWidth = W * 0.02; c.stroke();
      }
    }
  }, { pxW: 256, pxH: 410 });
}
// big text sprite (e.g. "×1", "+1¢")
function textCard(w, h) {
  return new SpriteCard(w, h, (c, W, H, st) => {
    const k = st.k ?? 1; if (k <= 0.01) return;
    c.save(); c.translate(W / 2, H / 2); c.scale(k, k); c.rotate(st.rot || 0);
    c.font = `700 ${Math.round(H * 0.62)}px Fredoka`; c.textAlign = 'center'; c.textBaseline = 'middle';
    c.lineJoin = 'round'; c.lineWidth = H * 0.12; c.strokeStyle = INK; c.strokeText(st.text, 0, 0); c.fillStyle = st.color || '#ffd23f'; c.fillText(st.text, 0, 0);
    c.restore();
  }, { pxW: 512, pxH: Math.round(512 * h / w) });
}
// bright gold coin that always faces the camera (spin squashes it)
function coinCard(size = 0.22) {
  return new SpriteCard(size, size, (c, W, H, st) => {
    const k = st.k ?? 1; if (k <= 0.01) return;
    const sq = Math.max(0.12, Math.abs(Math.cos(st.spin || 0)));
    c.save(); c.translate(W / 2, H / 2); c.scale(k * sq, k); const r = W * 0.42;
    c.fillStyle = '#b8860b'; c.beginPath(); c.arc(W * 0.02, H * 0.02, r, 0, 7); c.fill();
    c.fillStyle = '#f5c842'; c.strokeStyle = INK; c.lineWidth = W * 0.05; c.beginPath(); c.arc(0, 0, r, 0, 7); c.fill(); c.stroke();
    c.strokeStyle = '#c9971f'; c.lineWidth = W * 0.03; c.beginPath(); c.arc(0, 0, r * 0.78, 0, 7); c.stroke();
    if (sq > 0.5) { c.fillStyle = '#8a5a10'; c.font = `700 ${Math.round(W * 0.42)}px Fredoka`; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('1¢', 0, W * 0.02); }
    c.fillStyle = 'rgba(255,255,230,0.75)'; c.beginPath(); c.ellipse(-r * 0.35, -r * 0.4, r * 0.25, r * 0.12, -0.6, 0, 7); c.fill();
    c.restore();
  }, { pxW: 256, pxH: 256 });
}
// newspaper with live map blots
function newspaperCard(w = 0.64) {
  const base = C.plagueNewsTex();
  return new SpriteCard(w, w * 860 / 640, (c, W, H, st) => {
    c.drawImage(base.image, 0, 0, W, H);
    const s = st.spread || 0, sx = W / 640, sy = H / 860;
    c.fillStyle = 'rgba(176,40,42,0.85)';
    for (const [px, py, d] of [[455, 515, 0], [430, 500, 0.1], [240, 560, 0.25], [470, 470, 0.05], [330, 470, 0.4], [180, 470, 0.55], [520, 410, 0.3], [380, 560, 0.6], [140, 420, 0.75], [300, 400, 0.8]]) {
      const k = clamp01((s - d) / 0.35); if (k <= 0) continue;
      c.beginPath(); c.arc(px * sx, py * sy, (10 + 26 * k) * sx, 0, 7); c.fill();
    }
  }, { pxW: 640, pxH: 860 });
}
// portrait chalkboard on an easel (fits a vertical frame); draw(c, W, H, st)
function easel(ctx, pos, draw, w = 1.25, h = 1.7) {
  const g = new THREE.Group(); const wood = P.lam('#7a5030');
  for (const sd of [-1, 1]) { const leg = P.box(0.06, 2.6, 0.06, wood, sd * 0.55, 0, 0.05); leg.rotation.z = sd * 0.08; g.add(leg); }
  const back = P.box(0.06, 2.4, 0.06, wood, 0, 0, -0.5); back.rotation.x = -0.25; g.add(back);
  g.add(P.box(w + 0.1, 0.06, 0.18, wood, 0, 0.68, 0.06));
  g.position.set(...pos); ctx.add(g);
  const card = C.chalkboardCard(w, h, draw); card.mesh.position.set(pos[0], pos[1] + 0.72 + h / 2, pos[2] + 0.1); card.mesh.material.depthWrite = true; ctx.add(card.mesh);
  return card;
}
function chalkText(c, text, x, y, size, k = 1, color = '#f2efe6') { // reveal letters left to right
  if (k <= 0) return; c.save(); c.font = `700 ${size}px Fredoka`; c.textAlign = 'center'; c.textBaseline = 'middle';
  const n = Math.ceil(text.length * clamp01(k)); const s = text.slice(0, n);
  const full = c.measureText(text).width; c.textAlign = 'left';
  c.fillStyle = color; c.globalAlpha = 0.92; c.fillText(s, x - full / 2, y); c.restore();
}

// ---------------------------------------------------------------- the film
export function buildShots(timing) {
  const L = timing.lines, Wd = timing.words;
  const Ls = L.map(l => l.s);
  const words = L.map((_, i) => Wd.filter(w => w.line === i));
  const wd = (i, k) => words[i][k].s;           // absolute start of word k in line i
  const cut = i => Ls[i] - 0.08;
  const END = timing.duration;
  const B = [0, cut(1), cut(2), wd(2, 10) - 0.1, cut(3), cut(4), cut(5), cut(6), cut(7), wd(7, 5) - 0.06, cut(8), wd(8, 6) - 0.06, wd(8, 10) - 0.1, cut(9), cut(10),
    wd(10, 5) - 0.08, cut(11), wd(11, 5) - 0.08, cut(12), cut(13), cut(14), wd(14, 8) - 0.08, cut(15), cut(16), cut(17), cut(18), cut(19), cut(20), cut(21), END];
  let si = 0;
  const shot = (name, def) => { const a = B[si], b = B[si + 1]; si++; return S(name, a, b, Object.assign({}, def, { update: (t, ctx, st) => def.update(t, ctx, st, t + a, a) })); };
  const shots = [];

  // 0 HOOK: a tail for a coin at the counter, a long queue of tails, and a smug farmer with a cage of rats
  shots.push(shot('hook', {
    env: office, light: 'office', focus: [-0.5, 0, 1], shadow: 9, look: { ...INSIDE, focus: 2.5, aperture: 24 },
    setup(ctx) {
      const st = { q: [] };
      st.off = ctx.actor('official', {}, [-0.35, 0, -0.8]);
      st.hun = ctx.actor('hunter', {}, [-0.62, 0, 0.78]);
      for (let k = 1; k <= 4; k++) st.q.push(ctx.actor(localSpec(k + 2), {}, [-0.3 - k * 0.6, 0, 0.95 + (k % 2) * 0.22]));
      st.farmer = ctx.actor('farmer', {}, [-3.15, 0, 1.0]);
      // a bamboo cage of rats held out in front of the farmer
      const bc = document.createElement('canvas'); bc.width = bc.height = 128; const bx = bc.getContext('2d'); bx.strokeStyle = '#c9a85a'; bx.lineWidth = 5; for (let i = 6; i < 128; i += 25) { bx.beginPath(); bx.moveTo(i, 0); bx.lineTo(i, 128); bx.stroke(); } bx.lineWidth = 10; bx.strokeRect(4, 4, 120, 120);
      const bt = new THREE.CanvasTexture(bc); bt.colorSpace = THREE.SRGBColorSpace;
      st.cage = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.42, 0.4), new THREE.MeshLambertMaterial({ map: bt, transparent: true, alphaTest: 0.4, side: THREE.DoubleSide })); st.cage.castShadow = true; ctx.add(st.cage);
      st.cageFloor = P.box(0.62, 0.03, 0.4, P.lam('#a07a4a')); ctx.add(st.cageFloor);
      st.cr = [rat(ctx, 0.5, [0, 0, 0]), rat(ctx, 0.5, [0, 0, 0])];
      st.sp = spark(ctx, 0.3, [0, 0, 0]);
      st.ex = emo(ctx, 0.36, [0, 0, 0]);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera;
      const tPay = wd(0, 4), tPeople = wd(0, 5), tSo = wd(0, 9) - 0.06, tFarm = wd(0, 12);
      if (T < tSo) camKeys(cam, T, [
        [0, [-0.12, 1.6, 2.35], [-0.42, 1.38, -0.8], 38],
        [tPay + 0.25, [-0.1, 1.6, 2.5], [-0.42, 1.36, -0.8], 40],
        [tPeople + 0.7, [-0.7, 2.35, 4.35], [-1.35, 1.15, 0.4], 50],
        [tSo, [-0.75, 2.38, 4.45], [-1.4, 1.15, 0.4], 50],
      ]);
      else camKeys(cam, T, [[tSo, [-2.7, 1.35, 3.8], [-3.15, 1.12, 1.0], 42], [tFarm + 0.2, [-2.75, 1.32, 4.0], [-3.15, 1.1, 1.0], 39], [END, [-2.77, 1.3, 4.1], [-3.15, 1.08, 1.0], 37]]);
      // hunter dangles a tail, official takes it with tongs, drops it in the jar, pays a coin
      const take = 0.7, drop = 1.25;
      const hunHasTail = T < take + 0.15;
      st.hun.update({ t: T, expr: T > tPay + 0.2 ? 'happy' : 'smug', seed: 2, back: T < tSo,
        armR: hunHasTail ? { to: [0.45, -2.6] } : { a1: 0.2, a2: 0.2 },
        armL: T > tPay ? { to: [0.3, -2.1], stiff: 18 } : undefined,
        props: [T > tPay + 0.18 ? { type: 'coin', spin: T * 9 } : null, hunHasTail ? { type: 'tail' } : null] }, cam);
      st.off.update({ t: T, expr: T < drop ? 'determined' : (T < tPay + 0.3 ? 'neutral' : 'happy'), seed: 1, look: -0.6,
        armL: T < drop ? { to: [-0.62, T < take ? -2.4 : -2.65], stiff: 20 } : (T < tPay + 0.2 ? { to: [-0.62, -2.05], stiff: 20 } : undefined),
        props: [T < drop ? { type: 'tongs', angle: -0.6, tail: T > take } : (T < tPay + 0.18 ? { type: 'coin', spin: T * 7 } : null), null] }, cam);
      st.sp.mesh.position.set(-0.5, 1.12, 0.45); st.sp.update({ k: popK(T, tPay + 0.15, 0.25), rot: T * 3 }, cam);
      st.q.forEach((a, k) => a.update({ t: T, seed: k * 3 + 4, expr: ['happy', 'neutral', 'happy', 'smug'][k], look: 0.6,
        armR: { to: [0.25, -2.45 - (k % 2) * 0.15] }, props: [null, { type: 'tails', n: 1 + (k % 3) * 2, swing: Math.sin(T * 3 + k) * 0.1 }] }, cam));
      // the farmer at the end of the queue, very pleased with himself
      st.farmer.update({ t: T, seed: 9, expr: T > tFarm - 0.1 ? 'smug' : 'happy', look: -0.2,
        armL: { to: [-0.62, -2.05] }, armR: { to: [0.62, -2.05] } }, cam);
      const fp = st.farmer.group.position, cy = 0.98;
      st.cage.position.set(fp.x, cy, fp.z + 0.32); st.cageFloor.position.set(fp.x, cy - 0.22, fp.z + 0.32);
      st.cr.forEach((r, i) => { placeRat(r, fp.x - 0.14 + i * 0.29, cy - 0.205, fp.z + 0.4); r.update({ t: T + i, pose: i ? 'stand' : 'sit', face: i && T > tFarm + 0.2 ? 'wink' : 'happy', wave: i && T > tFarm + 0.25 ? 1 : 0, flip: i === 0 }, cam); });
      st.ex.mesh.position.set(fp.x + 0.35, 2.0, fp.z); st.ex.update({ t: T, type: 'coins', k: popK(T, tFarm + 0.05, 2) }, cam);
    },
  }));

  // 1 ESTABLISHING: Hanoi boulevard, flame trees, cathedral, a rickshaw and a street vendor
  shots.push(shot('hanoi', {
    env: blvd, light: 'hanoi', focus: [0, 0, -12], shadow: 40, look: { ...DAY, focus: 14, aperture: 12, maxCoc: 10 },
    setup(ctx) {
      const st = {}; resetLid(ctx);
      st.rick = R.rickshaw(); ctx.add(st.rick);
      st.puller = ctx.actor('puller', {}, [0, 0, 0]);
      st.lady = ctx.actor('lady', {}, [0, 0, 0]);
      st.vendor = ctx.actor('vendor', {}, [0, 0, 0]);
      st.scholar = ctx.actor('scholar', {}, [0, 0, 0]);
      st.madame = ctx.actor('madame', {}, [0, 0, 0]);
      st.off = ctx.actor('official', {}, [0, 0, 0]);
      return st;
    },
    update(t, ctx, st, T, a) {
      const cam = ctx.camera;
      camKeys(cam, t, [[0, [2.6, 9.5, 16], [0, 4, -40], 50], [2.5, [1.4, 2.1, 5.5], [-0.2, 2.6, -40], 47]], smooth);
      // rickshaw coming toward camera on the left of the road
      const rz = -13.5 + t * 2.0;
      st.rick.position.set(-1.8, 0, rz);
      st.puller.set(-1.8, 0, rz + 2.35); st.puller.update({ t, walk: walkPh(t, 1.4), run: true, expr: 'determined', seed: 3, armL: { to: [-0.42, -1.65] }, armR: { to: [0.42, -1.65] } }, cam);
      st.lady.set(-1.8, 0.33, rz - 0.18); st.lady.update({ t, expr: 'happy', seed: 5, armR: { to: [0.3, -2.6] }, props: [null, { type: 'fan', angle: Math.sin(t * 6) * 0.3 }] }, cam);
      // vendor with a shoulder pole walking away on the right pavement
      st.vendor.set(5.4, 0.18, -3 - t * 1.1); st.vendor.update({ t, walk: walkPh(t), expr: 'neutral', seed: 7, armR: { to: [0.45, -2.25] }, props: [null, { type: 'yoke', len: 0.75, goods: ['#7fbf4a', '#f2a83a'] }] }, cam);
      st.scholar.set(-6.2, 0.18, -12 + t * 0.9); st.scholar.update({ t, walk: walkPh(t, 0.9), expr: 'neutral', seed: 11, flip: true }, cam);
      st.madame.set(6.6, 0.18, -15 + t * 0.8); st.madame.update({ t, walk: walkPh(t, 0.8), expr: 'happy', seed: 13 }, cam);
      st.off.set(6.0, 0.18, -14 + t * 0.8); st.off.update({ t, walk: walkPh(t, 0.8), expr: 'happy', seed: 15, armL: { to: [-0.4, -1.9] } }, cam);
    },
    overlay(o, W, H, lt) { tag(o, W, H, 'HANOI', '1902 · French Indochina', springIn(lt, 0.25, 0.4, 0.25) * (1 - ramp(lt, 2.1, 0.3)), 0.16); },
  }));

  // 2 PROUD: ribbon cutting over the brand-new manhole
  shots.push(shot('proud', {
    env: blvd, light: 'hanoi', focus: [1.4, 0, -4], shadow: 14, look: { ...DAY, focus: 4.4, aperture: 26 },
    setup(ctx) { resetLid(ctx);
      const st = { conf: [] };
      const mh = ctx.env.refs.manhole; st.mh = mh;
      st.boss = ctx.actor('boss', {}, [1.42, 0, -4.6]);
      st.off = ctx.actor('official', {}, [2.3, 0, -5.05]);
      st.lady = ctx.actor('lady', {}, [2.85, 0, -5.9]);
      st.clerk = ctx.actor('clerk', {}, [0.5, 0, -5.15]);
      st.kid = ctx.actor('kid', { height: 1.15 }, [0.05, 0, -4.7]);
      const post = () => { const g = new THREE.Group(); g.add(P.box(0.06, 0.9, 0.06, P.lam('#c9a24a'))); g.add(P.mesh(new THREE.SphereGeometry(0.06, 8, 6), P.lam('#c9a24a'), 0, 0.92, 0)); return g; };
      st.p1 = post(); st.p1.position.set(0.95, 0, -3.95); ctx.add(st.p1); st.p2 = post(); st.p2.position.set(1.85, 0, -3.95); ctx.add(st.p2);
      const rib = () => { const m = P.box(0.45, 0.08, 0.01, P.lam({ color: '#d0303a', emissive: '#300808' })); return m; };
      st.rL = new THREE.Group(); st.rL.position.set(0.98, 0.82, -3.95); const r1 = rib(); r1.position.x = 0.225; st.rL.add(r1); ctx.add(st.rL);
      st.rR = new THREE.Group(); st.rR.position.set(1.82, 0.82, -3.95); const r2 = rib(); r2.position.x = -0.225; st.rR.add(r2); ctx.add(st.rR);
      const bow = P.mesh(new THREE.SphereGeometry(0.07, 8, 6), P.lam('#d0303a'), 0, 0, 0); bow.scale.set(1.6, 1, 0.5); st.bow = bow; ctx.add(bow);
      for (let i = 0; i < 9; i++) st.conf.push(spark(ctx, 0.22, [0, 0, 0]));
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tCut = wd(2, 8) + 0.02;
      camKeys(cam, T, [[B[2], [1.5, 1.4, 0.2], [1.45, 1.05, -4.5], 44], [B[3], [1.48, 1.35, -0.45], [1.45, 1.02, -4.5], 42]]);
      st.mh.lid.position.set(0, 0.03, 0); st.mh.lid.visible = true;
      const cutK = ramp(T, tCut, 0.5);
      st.rL.rotation.z = -cutK * 1.25; st.rR.rotation.z = cutK * 1.25;
      st.bow.visible = T < tCut; st.bow.position.set(1.4, 0.82, -3.93);
      // boss with giant scissors: wind up then snip
      const open = T < tCut - 0.35 ? 0.4 + Math.sin(T * 6) * 0.1 : T < tCut ? 1 : 0;
      st.boss.update({ t: T, expr: T < tCut ? 'determined' : 'proud', seed: 1, look: 0,
        armR: { to: [0.05, -1.72 + (T > tCut - 0.35 && T < tCut ? -0.1 : 0)], stiff: 22 }, props: [null, { type: 'scissors', angle: -0.35, open }] }, cam);
      st.off.update({ t: T, expr: 'proud', seed: 2, look: -0.4, armL: T > tCut ? { to: [-0.35, -2.9 + Math.sin(T * 18) * 0.05], stiff: 25 } : undefined, armR: T > tCut ? { to: [0.35, -2.9 + Math.cos(T * 18) * 0.05], stiff: 25 } : undefined }, cam);
      const clap = T > tCut ? Math.abs(Math.sin(T * 14)) : 0;
      for (const [a, sd] of [[st.lady, 4], [st.clerk, 6], [st.kid, 8]]) a.update({ t: T, seed: sd, expr: T > tCut ? 'happy' : 'neutral', look: sd === 6 ? 0.6 : -0.6,
        armL: T > tCut ? { to: [-0.05 - clap * 0.12, -2.0], stiff: 30 } : undefined, armR: T > tCut ? { to: [0.05 + clap * 0.12, -2.0], stiff: 30 } : undefined }, cam);
      st.conf.forEach((c, i) => {
        const k = T - tCut - i * 0.03; const a = i * 0.7;
        c.mesh.position.set(1.4 + Math.cos(a) * k * 1.2, 0.9 + k * 2.2 - k * k * 2.4, -3.9 + Math.sin(a) * 0.2);
        c.update({ k: k > 0 && k < 1.2 ? 1 - k / 1.2 : 0, rot: k * 6, color: ['#fff6c8', '#ff8aa0', '#9ae0ff'][i % 3] }, cam);
      });
    },
  }));

  // 3 CUTAWAY: crane down from the street into the sewer under the villas
  shots.push(shot('cutaway', {
    env: cutaway, light: 'hanoi', focus: [0, -2, -6], shadow: 30, look: { ...DAY, focus: 10, aperture: 10, maxCoc: 8 },
    setup(ctx) {
      const st = {};
      st.off = ctx.actor('official', {}, [0, 0, 0]); st.lady = ctx.actor('lady', {}, [0, 0, 0]);
      st.eyes = [0, 1].map(() => { const g = P.glowSprite('#fff2a0', 0.5, 0.95); ctx.add(g); return g; });
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tUnder = wd(2, 15);
      camKeys(cam, T, [[B[3], [0, 1.7, 4.5], [0, 1.6, -14], 46], [tUnder - 0.25, [0, 1.3, 8.5], [0, -0.6, -6], 48], [tUnder + 0.9, [0, 1.6, 12.4], [0, -1.7, 0], 52], [B[4], [0, 1.5, 11.8], [0, -1.75, 0], 52]], smoother);
      st.off.set(-2.2 + t * 0.9, 0.18, -8.4); st.off.update({ t, walk: walkPh(t), expr: 'proud', seed: 2 }, cam);
      st.lady.set(2.6 - t * 0.8, 0.18, -8.9); st.lady.update({ t, walk: walkPh(t, 0.9), expr: 'happy', seed: 4, flip: true }, cam);
      // two little eyes blink on in the dark pipe: somebody is moving in
      const on = ramp(T, B[4] - 0.75, 0.2) * (bump(T, B[4] - 0.3, 0.05) > 0.5 ? 0 : 1);
      st.eyes.forEach((g, i) => { g.position.set(-0.6 + i * 0.24, -3.05, -1.05); g.material.opacity = on * 0.95; });
    },
  }));

  // 4 PROUDER: a rat strikes a pose in the shaft of light
  shots.push(shot('prouder', {
    env: sewer, light: 'sewer', focus: [1.2, 0, -6], shadow: 8, look: { ...SEWER, focus: 1.6, aperture: 30 },
    setup(ctx) {
      const st = {};
      st.hero = rat(ctx, 0.95, [0, 0, 0]); st.b1 = rat(ctx, 0.7, [0, 0, 0]); st.b2 = rat(ctx, 0.7, [0, 0, 0]);
      st.sp = [0, 1, 2].map(() => spark(ctx, 0.25, [0, 0, 0]));
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tP = wd(3, 4);
      camKeys(cam, T, [[B[4], [0.5, 0.42, -3.7], [1.2, 0.45, -6.0], 38], [B[5], [0.58, 0.36, -3.95], [1.22, 0.47, -6.0], 36]]);
      placeRat(st.hero, 1.2, 0.02, -6.0);
      st.hero.update({ t: T, pose: T > B[4] + 0.25 ? 'proud' : 'sit', face: T > B[4] + 0.25 ? 'smug' : 'neutral', chest: ramp(T, tP, 0.25) * 0.25 + bump(T, tP + 0.1, 0.08) * 0.1, look: 0.4 }, cam);
      placeRat(st.b1, 1.45, 0.02, -6.7); st.b1.update({ t: T + 1, pose: T > B[4] + 0.45 ? 'proud' : 'sit', face: 'smug', flip: true }, cam);
      placeRat(st.b2, 0.95, 0.02, -6.9); st.b2.update({ t: T + 2, pose: T > B[4] + 0.6 ? 'proud' : 'sit', face: 'smug' }, cam);
      st.sp.forEach((s, i) => { s.mesh.position.set(1.0 + i * 0.25, 0.55 + (i % 2) * 0.2, -5.95); s.update({ k: popK(T, tP + i * 0.08, 0.5) * (0.8 + 0.2 * Math.sin(T * 9 + i)), rot: T * 2 + i }, cam); });
    },
  }));

  // 5 BUFFET: dark (glowing eyes) / warm (a steamy nap) / food (a baguette ambush)
  shots.push(shot('buffet', {
    env: sewer, light: 'sewer', focus: [1.2, 0, -8], shadow: 10, look: { ...SEWER, focus: 1.8, aperture: 28 },
    setup(ctx) {
      const st = {};
      st.dark = rat(ctx, 0.8, [0, 0, 0]); st.dark.mesh.material.color.set('#2c2c3c');
      st.darkEyes = rat(ctx, 0.8, [0, 0, 0]);
      st.steam = C.steamCard(0.55, 0.8); st.steam.mesh.position.set(1.72, 0.85, -12.25); ctx.add(st.steam.mesh);
      st.warmGlow = P.glowSprite('#ff9a4a', 2.4, 0.4); st.warmGlow.position.set(1.4, 0.8, -12); ctx.add(st.warmGlow);
      st.sleeper = rat(ctx, 0.8, [0, 0, 0]); st.zzz = emo(ctx, 0.35, [1.05, 0.62, -11.9]);
      st.eaters = [0, 1, 2].map(i => rat(ctx, 0.62, [0, 0, 0]));
      st.crumbs = [0, 1, 2, 3].map(() => spark(ctx, 0.12, [0, 0, 0]));
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tWarm = wd(4, 2) - 0.12, tFood = wd(4, 5) - 0.12;
      const beat = T < tWarm ? 0 : T < tFood ? 1 : 2;
      if (beat === 0) {
        camKeys(cam, T, [[B[5], [0.0, 0.5, -17.0], [1.2, 0.35, -19.0], 42], [tWarm, [0.1, 0.45, -17.4], [1.2, 0.33, -19.0], 38]]);
        ctx.lookOverride = { exposure: 0.5, focus: 2.2 };
      } else if (beat === 1) {
        camKeys(cam, T, [[tWarm, [0.2, 0.75, -10.4], [1.3, 0.55, -12.0], 44], [tFood, [0.3, 0.7, -10.75], [1.3, 0.52, -12.0], 40]]);
        ctx.lookOverride = { exposure: 1.3, focus: 1.9, highTint: [0.09, 0.03, -0.04] };
      } else {
        camKeys(cam, T, [[tFood, [0.15, 0.68, -1.2], [1.2, 0.25, -3.25], 46], [B[6], [0.25, 0.62, -1.5], [1.22, 0.24, -3.25], 42]]);
        ctx.lookOverride = { focus: 1.7 };
      }
      placeRat(st.dark, 1.25, 0.02, -19.0); st.dark.mesh.visible = beat === 0;
      st.dark.update({ t: T, pose: 'sit', face: 'smug', look: -0.5 }, cam);
      placeRat(st.darkEyes, 1.25, 0.02, -18.98); st.darkEyes.mesh.visible = beat === 0;
      st.darkEyes.update({ t: T, pose: 'sit', face: 'smug', look: -0.5, onlyEyes: true, glow: true }, cam);
      st.steam.mesh.visible = st.warmGlow.visible = beat === 1; st.steam.update({ t: T, alpha: 0.7 }, cam);
      placeRat(st.sleeper, 1.3, 0.02, -12.0); st.sleeper.mesh.visible = beat === 1; st.sleeper.update({ t: T, pose: 'sit', face: 'sleep' }, cam);
      st.zzz.mesh.visible = beat === 1; st.zzz.update({ t: T, type: 'zzz', k: 1 }, cam);
      // food: three rats leap onto the baguette
      st.eaters.forEach((r, i) => {
        r.mesh.visible = beat === 2;
        const land = tFood + 0.12 + i * 0.1, k = clamp01((T - land + 0.3) / 0.3);
        const x0 = [0.6, 1.8, 1.2][i], z0 = [-2.4, -3.9, -4.6][i], x1 = [1.05, 1.5, 1.3][i], z1 = [-2.85, -3.35, -3.75][i];
        placeRat(r, lerp(x0, x1, k), 0.02 + Math.sin(k * Math.PI) * 0.35, lerp(z0, z1, k));
        r.update({ t: T + i, pose: k < 1 ? 'run' : 'eat', face: k < 1 ? 'happy' : 'eat', flip: x1 < x0, held: k >= 1 }, cam);
      });
      st.crumbs.forEach((c, i) => { const k = (T * 2.2 + i * 0.25) % 1; c.mesh.position.set(1.1 + i * 0.1, 0.25 + k * 0.25, -3.15); c.update({ k: beat === 2 && T > tFood + 0.5 ? (1 - k) * 0.8 : 0, color: '#f2d9a0' }, cam); });
    },
  }));

  // 6 TOILET: the lid rattles, a rat pops out, madame screams onto a chair
  shots.push(shot('toilet', {
    env: bath, light: 'bath', focus: [1, 0, -2], shadow: 6, look: { ...INSIDE, focus: 2.5, aperture: 24 },
    setup(ctx) {
      const st = {};
      st.toilet = ctx.env.refs.toilet; ctx.env.refs.chair.position.set(-0.45, 0, -1.0); ctx.env.refs.chair.rotation.y = 0.35;
      st.rat = rat(ctx, 0.62, [0, 0, 0]);
      st.mad = ctx.actor('madame', {}, [0, 0, 0]);
      st.ex = emo(ctx, 0.5, [0, 0, 0]); st.lines = emo(ctx, 0.9, [0, 0, 0]);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tPop = wd(5, 3), tWide = wd(5, 8) - 0.05, tSee = wd(5, 9) + 0.12, tJump = wd(5, 10) + 0.05;
      if (T < tWide) camKeys(cam, T, [[B[6], [0.3, 0.95, -0.7], [1.4, 0.68, -2.5], 44], [tWide, [0.42, 0.92, -1.0], [1.4, 0.7, -2.5], 41]]);
      else camKeys(cam, T, [[tWide, [0.2, 1.75, 2.85], [0.25, 1.3, -2.0], 60], [B[7], [0.2, 1.74, 2.7], [0.24, 1.3, -2.0], 59]]);
      // lid rattles, then flies open
      const rattle = T < tPop ? Math.abs(Math.sin(T * 38)) * 0.14 * ramp(T, B[6] + 0.1, 0.2) : 0;
      st.toilet.lid.rotation.x = T < tPop ? -rattle : -springIn(T, tPop, 0.3, 0.3) * 1.75;
      const up = springIn(T, tPop + 0.02, 0.35, 0.25);
      const tp = st.toilet.group.position;
      placeRat(st.rat, tp.x, 0.2 + up * 0.32, tp.z + 0.02);
      st.rat.mesh.visible = T > tPop;
      st.rat.update({ t: T, pose: 'stand', face: T > tSee + 0.3 ? 'happy' : (T > tPop + 0.4 ? 'smug' : 'shock'), look: Math.sin(T * 3) * 0.8, wave: T > tSee + 0.35 ? 1 : 0, flip: T > tWide }, cam);
      // madame at the mirror, turns, screams, jumps on the chair
      const jumpK = clamp01((T - tJump) / 0.35);
      const mx = lerp(0.15, -0.45, smooth(jumpK)), mz = lerp(-2.2, -1.0, smooth(jumpK)), my = jumpK > 0 ? Math.sin(jumpK * Math.PI) * 0.5 + smooth(jumpK) * 0.52 : 0;
      st.mad.set(mx, my, mz);
      const scared = T > tSee;
      st.mad.update({ t: T, seed: 3, expr: scared ? 'scream' : 'happy', look: scared ? 0.9 : 0.8, back: !scared, flip: false,
        armL: scared ? { to: [-0.45, -3.0 + Math.sin(T * 30) * 0.05], stiff: 28 } : { to: [-0.15, -0.25], rel: 'head' },
        armR: scared ? { to: [0.45, -3.0 + Math.cos(T * 30) * 0.05], stiff: 28 } : undefined,
        props: [scared ? null : { type: 'hanky' }, null], stretch: jumpK > 0 && jumpK < 1 ? 0.06 : 0 }, cam);
      st.ex.mesh.position.set(mx, my + 2.05, mz); st.ex.update({ t: T, type: '!', k: popK(T, tSee, 1.6) }, cam);
      st.lines.mesh.position.set(mx, my + 1.6, mz + 0.05); st.lines.update({ t: T, type: 'lines', k: popK(T, tSee + 0.05, 1.4) }, cam);
    },
  }));

  // 7 PLAGUE: headline close-up, map spreads, a rat peeks over the newspaper
  shots.push(shot('plague', {
    env: office, light: 'office', focus: [2.8, 1, -4.6], shadow: 8, look: { ...INSIDE, focus: 1.0, aperture: 18 },
    setup(ctx) {
      const st = {};
      st.boss = ctx.actor('boss', {}, [2.8, 0, -5.05]);
      st.paper = newspaperCard(0.64); ctx.add(st.paper.mesh);
      st.rat = rat(ctx, 0.48, [0, 0, 0]);
      st.ex = emo(ctx, 0.5, [2.8, 2.05, -4.95]); st.sw = emo(ctx, 0.45, [3.05, 1.75, -4.9]);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tSpread = wd(6, 3), tTerr = wd(6, 6) - 0.05;
      camKeys(cam, T, [[B[7], [2.79, 1.52, -3.3], [2.8, 1.5, -4.6], 50], [tSpread - 0.1, [2.79, 1.5, -3.4], [2.8, 1.45, -4.6], 48], [tTerr, [2.35, 1.55, -2.3], [2.8, 1.35, -4.75], 44], [B[8], [2.3, 1.55, -2.15], [2.8, 1.4, -4.75], 42]]);
      ctx.lookOverride = { focus: T < tSpread ? 0.9 : lerp(0.9, 2.5, ramp(T, tSpread, 1.2)) };
      const lower = ramp(T, tTerr + 0.1, 0.3);
      st.paper.mesh.position.set(2.8, 1.52 - lower * 0.62, -4.62 + lower * 0.15);
      st.paper.update({ spread: ramp(T, tSpread, 1.4) }, cam);
      st.paper.mesh.rotation.x -= lower * 0.9;
      const scared = T > tTerr + 0.15;
      st.boss.update({ t: T, seed: 1, expr: scared ? 'terrified' : 'worried', look: scared ? 0.3 : 0, lookY: scared ? 0.6 : 0,
        armL: { to: [-0.62, -2.62 + lower * 1.1], stiff: 20 }, armR: { to: [0.62, -2.62 + lower * 1.1], stiff: 20 }, stretch: scared ? 0.04 : 0 }, cam);
      // the rat climbs up over the top edge, then rides the paper down
      const peek = springIn(T, tTerr - 0.35, 0.3, 0.2);
      const pp = st.paper.mesh.position;
      const jk = ramp(T, tTerr + 0.05, 0.3);
      placeRat(st.rat, lerp(2.8, 3.02, jk), lerp(1.52 + 0.33 + (peek - 1) * 0.25, 1.0, jk) + Math.sin(jk * Math.PI) * 0.15, lerp(-4.59, -4.42, jk));
      st.rat.mesh.visible = T > tTerr - 0.35;
      st.rat.update({ t: T, pose: 'stand', face: scared ? 'happy' : 'smug', wave: scared ? 1 : 0, look: 0.2 }, cam);
      st.ex.update({ t: T, type: '!', k: popK(T, tTerr + 0.2, 1) }, cam);
      st.sw.update({ t: T, type: 'sweat', k: popK(T, tTerr + 0.35, 1.2) }, cam);
    },
  }));

  // 8 WAR: the boss slams the desk; GUERRE AUX RATS! slaps onto the wall
  shots.push(shot('war', {
    env: office, light: 'office', focus: [2.8, 1, -5], shadow: 8, look: { ...INSIDE, focus: 3, aperture: 18 },
    setup(ctx) {
      const st = {};
      st.boss = ctx.actor('boss', {}, [2.6, 0, -5.05]);
      st.off = ctx.actor('official', {}, [1.6, 0, -5.5]);
      st.poster = plane(ctx, 1.05, 1.48, C.warPosterTex(), [2.35, 2.5, -6.9]);
      st.ang = emo(ctx, 0.5, [3.15, 2.15, -4.95]);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tSlam = wd(7, 3), tWar = wd(7, 4);
      const [sx, sy] = shake(T, tSlam, 0.06, 0.4); const [wx, wy] = shake(T, tWar, 0.05, 0.35);
      camKeys(cam, T, [[B[8], [2.45, 1.3, -2.4], [2.45, 1.9, -6.0], 52], [B[9], [2.47, 1.26, -2.7], [2.45, 1.95, -6.0], 50]]);
      cam.position.x += sx + wx; cam.position.y += sy + wy; cam.updateMatrixWorld();
      const raise = T < tSlam - 0.05;
      st.boss.update({ t: T, seed: 1, expr: T < tSlam ? 'angry' : 'shout', look: 0.1,
        armR: raise ? { to: [0.55, -3.2], stiff: 20 } : { to: [0.6, -1.95], stiff: 40 }, props: [null, { type: 'fist' }], squash: T > tSlam && T < tSlam + 0.15 ? 0.04 : 0 }, cam);
      st.off.update({ t: T, seed: 2, expr: 'determined', look: 0.6, armR: T > tWar ? { to: [0.3, 0.05], rel: 'head', stiff: 22 } : undefined }, cam);
      const k = springIn(T, tWar, 0.3, 0.3);
      st.poster.scale.set(Math.max(0.001, k), Math.max(0.001, k), 1); st.poster.rotation.z = (1 - k) * 0.4;
      st.ang.update({ t: T, type: 'anger', k: popK(T, tSlam, 1.2) }, cam);
      ctx.lookOverride = { exposure: 1.12 + bump(T, tWar + 0.03, 0.05) * 0.35 };
    },
  }));

  // 9 ON RATS: one tiny confused rat
  shots.push(shot('onrats', {
    env: office, light: 'office', focus: [0.6, 0, -2.4], shadow: 6, look: { ...INSIDE, focus: 1.3, aperture: 34, noCamLife: true },
    setup(ctx) { const st = {}; st.rat = rat(ctx, 0.62, [0, 0, 0]); st.q = emo(ctx, 0.32, [0.68, 0.62, -2.4]); return st; },
    update(t, ctx, st, T) {
      const cam = ctx.camera;
      camKeys(cam, t, [[0, [0.45, 0.32, -1.15], [0.62, 0.28, -2.4], 42], [0.7, [0.47, 0.31, -1.25], [0.62, 0.28, -2.4], 40]]);
      placeRat(st.rat, 0.6, 0, -2.4);
      st.rat.update({ t: T, pose: 'sit', face: t > 0.15 ? 'shock' : 'neutral', look: 0.3, headAng: -0.25 }, cam);
      st.q.update({ t: T, type: '?', k: popK(t, 0.12, 2) }, cam);
    },
  }));

  // 10 DESCEND: rat catchers march to the manhole and climb down
  shots.push(shot('descend', {
    env: blvd, light: 'hanoi', focus: [1.4, 0, -4], shadow: 14, look: { ...DAY, focus: 4.6, aperture: 22 },
    setup(ctx) { resetLid(ctx);
      const st = {};
      st.mh = ctx.env.refs.manhole;
      st.off = ctx.actor('official', {}, [2.15, 0, -4.85]);
      st.c = ['catcher', 'catcher2', 'catcher3'].map(k => ctx.actor(k, {}, [0, 0, 0]));
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tSend = wd(8, 1), tDown = wd(8, 5);
      camKeys(cam, T, [[B[10], [1.35, 1.6, 0.6], [1.0, 0.95, -4.3], 46], [B[11], [1.4, 1.5, -0.1], [1.1, 0.9, -4.3], 44]]);
      st.mh.lid.position.set(0.85, 0.03, 0.25); st.mh.lid.visible = true;
      st.off.update({ t: T, seed: 2, expr: 'determined', look: -0.8, armL: T > tSend ? { to: [-0.85, -2.05], stiff: 22 } : undefined }, cam);
      const props = [[{ type: 'lantern' }, { type: 'net', angle: -0.25, len: 1.2 }], [{ type: 'trap', scale: 1.3 }, { type: 'net', angle: -0.3, len: 1.2 }], [null, { type: 'net', angle: -0.2, len: 1.3 }]];
      st.c.forEach((a, i) => {
        // walk in from the left in a line, then each steps into the hole and sinks
        const arrive = tDown - 0.6 + i * 0.45;
        const x = Math.min(1.4, -1.4 + (T - B[10]) * 1.25 - i * 0.75 + 0.3);
        const atHole = x >= 1.4 - 1e-6;
        const sink = atHole ? clamp01((T - arrive) / 0.6) : 0;
        a.set(x, -sink * 1.9, -4.0 - (atHole ? 0 : 0.1 * i));
        a.group.visible = sink < 0.98;
        a.update({ t: T, seed: 4 + i, walk: atHole ? undefined : walkPh(T), expr: i === 1 ? 'determined' : 'neutral', look: 0.3, props: props[i],
          armL: props[i][0] ? { to: [-0.4, -1.5] } : undefined, armR: { to: [0.35, -2.1] } }, cam);
      });
    },
  }));

  // 11 HUNT: down in the sewer, a net swoops over fleeing rats
  shots.push(shot('hunt', {
    env: sewer, light: 'sewer', focus: [0.6, 0, -5.4], shadow: 8, look: { ...SEWER, focus: 2.4, aperture: 24 },
    setup(ctx) {
      const st = {};
      st.a = ctx.actor('catcher2', {}, [0.5, -0.32, -5.6]);
      st.b = ctx.actor('catcher', {}, [-0.35, -0.32, -7.6]);
      st.swarm = C.ratSwarmCard(3.0, 0.8, 12, 4); st.swarm.mesh.position.set(1.25, 0.38, -5.8); ctx.add(st.swarm.mesh);
      st.lan = new THREE.PointLight('#ffc070', 5, 6, 1.6); ctx.add(st.lan);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera;
      camKeys(cam, t, [[0, [-1.2, 1.15, -3.0], [0.95, 0.65, -6.0], 50], [1.2, [-1.1, 1.1, -3.25], [0.95, 0.62, -6.0], 47]]);
      const sw = Math.sin(clamp01(t / 0.55) * Math.PI) * 1.6;
      st.a.update({ t: T, seed: 5, expr: 'determined', look: 0.7, armR: { to: [0.45 + sw * 0.15, -2.4 + sw * 0.25], stiff: 30 }, armL: { to: [0.15, -2.0] },
        props: [null, { type: 'net', angle: 0.6 - sw * 0.75, len: 1.5, full: t > 0.5 }] }, cam);
      st.b.update({ t: T, seed: 6, expr: 'neutral', look: 0.6, armR: { to: [0.4, -2.3] }, props: [null, { type: 'lantern' }] }, cam);
      st.lan.position.set(-0.15, 1.3, -7.4);
      st.swarm.update({ t: T, dir: -1, density: 1, speed: 0.55, face: 'scared' }, cam);
    },
  }));

  // 12 PILE: catchers toss rats onto a growing heap; the clerk counts, holding his nose
  shots.push(shot('pile', {
    env: blvd, light: 'hanoi', focus: [2.4, 0, -4.4], shadow: 14, look: { ...DAY, focus: 3.6, aperture: 24 },
    setup(ctx) { resetLid(ctx);
      const st = {};
      st.mh = ctx.env.refs.manhole;
      st.pile = ratPileCard(1.7); ctx.add(st.pile.mesh);
      st.c = ctx.actor('catcher3', {}, [1.4, -1.05, -4.0]);
      st.clerk = ctx.actor('clerk', {}, [2.8, 0, -4.95]);
      st.fly = rat(ctx, 0.5, [0, 0, 0]);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tStart = wd(8, 12);
      camKeys(cam, T, [[B[12], [2.0, 1.3, -0.2], [1.95, 0.72, -4.4], 44], [B[13], [2.05, 1.38, -0.6], [1.98, 0.78, -4.4], 46]]);
      st.mh.lid.position.set(0.85, 0.03, 0.25);
      const rate = 7.5, n = Math.max(3, Math.floor(3 + Math.max(0, T - B[12]) * rate * ramp(T, tStart - 0.4, 0.6) + Math.max(0, T - tStart) * 6));
      const landK = ((T - B[12]) * rate) % 1;
      st.pile.mesh.position.set(2.05, 0.6 * 1.7 * 0.5 - 0.02, -4.6);
      st.pile.update({ n, landK }, cam);
      const throwK = ((T - B[12]) * 2.4) % 1;
      st.c.update({ t: T, seed: 7, expr: 'determined', look: 0.8, armR: { to: [0.5 + throwK * 0.3, -2.7 + throwK * 0.6], stiff: 30 }, props: [null, throwK < 0.4 ? { type: 'deadrat' } : null] }, cam);
      const fk = clamp01((throwK - 0.4) / 0.6);
      st.fly.mesh.position.set(lerp(1.6, 2.05, fk), 1.1 + Math.sin(fk * Math.PI) * 0.5 - fk * 0.4, -4.3);
      st.fly.mesh.visible = throwK > 0.4; st.fly.update({ t: T, pose: 'dead', tail: 1 }, cam); st.fly.mesh.rotation.z = fk * 5;
      st.clerk.update({ t: T, seed: 8, expr: 'disgust', look: -0.7, armL: { to: [0.05, 0.1], rel: 'head' }, armR: { to: [0.4, -1.95] }, props: [{ type: 'hanky' }, { type: 'stamp' }] }, cam);
    },
  }));

  // 13 TALLY: "12 JUIN 1902", the counter rolls to 20 114
  shots.push(shot('tally', {
    env: office, light: 'office', focus: [-2.6, 1.5, -4.5], shadow: 8, look: { ...INSIDE, focus: 2.6, aperture: 20 },
    setup(ctx) {
      const st = {};
      st.clerk = ctx.actor('clerk', {}, [-1.6, 0, -4.35]);
      st.boss = ctx.actor('boss', {}, [-3.75, 0, -4.1]);
      const tDate = wd(9, 4), tCount = wd(9, 5), tLand = wd(9, 9) + 0.15;
      st.board = easel(ctx, [-2.6, 0, -4.6], (c, W, H, s) => {
        const T = s.T;
        chalkText(c, '12 JUIN 1902', W / 2, H * 0.12, 120, ramp(T, tDate - 0.5, 0.6));
        c.strokeStyle = 'rgba(242,239,230,0.8)'; c.lineWidth = 8; c.beginPath(); c.moveTo(W * 0.12, H * 0.2); c.lineTo(W * 0.12 + W * 0.76 * ramp(T, tDate + 0.1, 0.3), H * 0.2); c.stroke();
        chalkText(c, 'RATS', W / 2, H * 0.32, 96, ramp(T, tDate + 0.2, 0.3));
        const v = Math.round(20114 * smoother(clamp01((T - tCount) / (tLand - tCount))) ** 0.6);
        const txt = v >= 1000 ? `${Math.floor(v / 1000)} ${String(v % 1000).padStart(3, '0')}` : String(v);
        if (T > tCount - 0.05) { c.save(); const pop = 1 + bump(T, tLand, 0.12) * 0.18; c.translate(W / 2, H * 0.5); c.scale(pop, pop); c.font = '700 230px Fredoka'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = T > tLand ? '#ffe36a' : '#f2efe6'; c.fillText(txt, 0, 0); c.restore(); }
        if (T > tLand) { c.strokeStyle = '#ffe36a'; c.lineWidth = 10; c.beginPath(); c.ellipse(W / 2, H * 0.5, W * 0.46, H * 0.11, -0.04, 0, Math.PI * 2 * ramp(T, tLand, 0.35)); c.stroke(); }
        // tally marks filling the bottom of the board
        const marks = Math.floor(clamp01((T - tCount) / (tLand - tCount + 0.4)) * 40);
        c.strokeStyle = 'rgba(242,239,230,0.85)'; c.lineWidth = 7; c.lineCap = 'round';
        for (let m = 0; m < marks; m++) { const g = Math.floor(m / 5), j = m % 5, gx = W * 0.1 + (g % 4) * W * 0.21, gy = H * 0.66 + Math.floor(g / 4) * H * 0.14;
          c.beginPath(); if (j < 4) { c.moveTo(gx + j * 26, gy); c.lineTo(gx + j * 26 + 4, gy + H * 0.09); } else { c.moveTo(gx - 10, gy + H * 0.07); c.lineTo(gx + 110, gy + H * 0.02); } c.stroke(); }
      });
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tLand = wd(9, 9) + 0.15;
      camKeys(cam, T, [[B[13], [-2.05, 1.5, -0.9], [-2.45, 1.3, -4.6], 46], [tLand, [-2.5, 1.55, -1.85], [-2.6, 1.32, -4.6], 46], [B[14], [-2.52, 1.55, -1.95], [-2.6, 1.33, -4.6], 45]]);
      st.board.update({ T }, cam, false);
      const writing = T < tLand;
      st.clerk.update({ t: T, seed: 3, expr: writing ? 'determined' : 'happy', flip: true, look: -0.8, armL: writing ? { to: [-0.85 + Math.sin(T * 9) * 0.08, -3.0 + Math.cos(T * 11) * 0.12], stiff: 30 } : { to: [-0.5, -3.1] }, props: [{ type: 'chalk' }, null] }, cam);
      st.boss.update({ t: T, seed: 1, expr: T > tLand ? 'laugh' : 'proud', look: 0.6, armL: { to: [0.2, -1.78] }, armR: { to: [-0.2, -1.85] } }, cam);
    },
  }));

  // 14 SWARM: the manhole lid pops and a river of rats floods the boulevard
  shots.push(shot('swarm', {
    env: blvd, light: 'hanoi', focus: [1.4, 0, -4], shadow: 14, look: { ...DAY, focus: 3.6, aperture: 24 },
    setup(ctx) { resetLid(ctx);
      const st = {};
      st.mh = ctx.env.refs.manhole;
      st.off = ctx.actor('official', {}, [2.6, 0, -3.1]);
      st.s1 = C.ratSwarmCard(5, 0.9, 20, 7); ctx.add(st.s1.mesh);
      st.s2 = C.ratSwarmCard(5, 0.9, 20, 9); ctx.add(st.s2.mesh);
      st.ex = emo(ctx, 0.5, [2.6, 2.1, -3.05]);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tPop = B[14] + 0.25;
      camKeys(cam, T, [[B[14], [3.9, 1.1, 0.4], [1.5, 0.65, -4.0], 46], [B[15], [3.6, 1.15, -0.1], [1.6, 0.7, -4.0], 44]]);
      const fly = clamp01((T - tPop) / 0.7);
      st.mh.lid.position.set(fly * 0.9, 0.03 + Math.sin(fly * Math.PI) * 1.2, fly * 0.4); st.mh.lid.rotation.x = fly * 6;
      const d = ramp(T, tPop, 0.3);
      st.s1.mesh.position.set(0.6, 0.42, -3.7); st.s1.update({ t: T, dir: -1, density: d, speed: 0.5, face: 'happy' }, cam);
      st.s2.mesh.position.set(1.8, 0.42, -2.6); st.s2.update({ t: T + 3, dir: 1, density: d * 0.8, speed: 0.55, face: 'happy' }, cam);
      const jump = Math.max(0, Math.sin(clamp01((T - tPop - 0.15) / 0.4) * Math.PI)) * 0.35;
      st.off.set(2.6, jump, -3.1);
      st.off.update({ t: T, seed: 2, expr: T > tPop + 0.1 ? 'terrified' : 'neutral', look: -0.6, lookY: 0.8,
        armL: T > tPop ? { to: [-0.55, -2.9], stiff: 28 } : undefined, armR: T > tPop ? { to: [0.55, -2.9], stiff: 28 } : undefined, stretch: jump > 0.05 ? 0.06 : 0 }, cam);
      st.ex.mesh.position.set(2.6, jump + 2.05, -3.05); st.ex.update({ t: T, type: '!', k: popK(T, tPop + 0.1, 1.2) }, cam);
    },
  }));

  // 15 CLEVER: hand on chin... ding! an idea
  shots.push(shot('clever', {
    env: office, light: 'office', focus: [-0.35, 1.3, -0.8], shadow: 6, look: { ...INSIDE, focus: 2.1, aperture: 26 },
    setup(ctx) { const st = {}; st.off = ctx.actor('official', {}, [-0.35, 0, -0.8]); st.idea = emo(ctx, 0.62, [-0.3, 2.25, -0.75]); st.sp = spark(ctx, 0.3, [0.05, 2.35, -0.7]); return st; },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tIdea = wd(10, 9) - 0.05;
      camKeys(cam, T, [[B[15], [0.25, 1.5, 1.7], [-0.35, 1.5, -0.8], 44], [B[16], [0.2, 1.55, 1.35], [-0.35, 1.58, -0.8], 42]]);
      const idea = T > tIdea;
      st.off.update({ t: T, seed: 2, expr: idea ? 'smug' : 'thinking', look: idea ? 0.4 : -0.3, lookY: idea ? 0 : -1,
        armR: idea ? { to: [0.32, -3.05], stiff: 26 } : { to: [0.1, 0.66], rel: 'head' }, armL: { to: [-0.15, -1.82] }, tilt: idea ? 0 : 0.08 }, cam);
      st.idea.update({ t: T, type: 'idea', k: springIn(T, tIdea, 0.3, 0.3) }, cam);
      st.sp.update({ k: popK(T, tIdea + 0.05, 0.4), rot: T * 3 }, cam);
    },
  }));

  // 16 POSTER: the bounty notice goes up; the whole street comes running
  shots.push(shot('poster', {
    env: blvd, light: 'hanoi', focus: [-7.2, 0, -2.6], shadow: 14, look: { ...DAY, focus: 3.4, aperture: 20 },
    setup(ctx) { resetLid(ctx);
      const st = { crowd: [] };
      const g = new THREE.Group(); const wood = P.lam('#6a4428');
      for (const dz of [-0.85, 0.85]) g.add(P.box(0.1, 2.3, 0.1, wood, 0, 0, dz));
      for (const dz of [-0.85, 0.85]) g.add(P.box(0.1, 0.5, 0.1, wood, 0, 2.3, dz));
      g.add(P.box(0.06, 1.25, 1.85, P.lam('#8a5a34'), 0, 1.4, 0));
      g.add(P.box(0.14, 0.12, 2.0, wood, 0, 2.7, 0));
      g.position.set(-7.6, 0.18, -2.6); ctx.add(g);
      st.poster = plane(ctx, 0.8, 1.12, C.bountyPosterTex(), [-7.55, 2.2, -2.6], Math.PI / 2);
      st.off = ctx.actor('official', {}, [-7.0, 0.18, -1.55]);
      const specs = ['kid', 'vendor', 'hunter', 'farmer', localSpec(1), localSpec(2), 'scholar', localSpec(4)];
      specs.forEach((s, i) => st.crowd.push(ctx.actor(s, s === 'kid' ? { height: 1.15 } : {}, [0, 0, 0])));
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tSlap = B[16] + 0.18;
      camKeys(cam, T, [[B[16], [-3.3, 2.35, -2.35], [-7.5, 1.55, -2.55], 46], [B[17], [-3.45, 2.3, -2.4], [-7.5, 1.5, -2.55], 48]]);
      const k = springIn(T, tSlap, 0.22, 0.3);
      st.poster.scale.set(Math.max(0.001, k), Math.max(0.001, k), 1);
      st.off.update({ t: T, seed: 2, expr: T > tSlap + 0.2 ? 'proud' : 'determined', look: -0.8, flip: true, armL: T < tSlap + 0.3 ? { to: [-0.85, -2.6], stiff: 30 } : { to: [-0.3, -1.9] } }, cam);
      // crowd runs in from both sides and gathers in a ring before the board
      const spots = [[-6.6, -3.2], [-6.25, -2.75], [-6.5, -2.2], [-5.85, -3.35], [-5.75, -2.4], [-6.3, -1.75], [-5.5, -2.9], [-5.4, -1.95]];
      st.crowd.forEach((a, i) => {
        const [tx, tz] = spots[i]; const from = i % 2 ? [-2.5, tz + 4] : [-2.8, tz - 5];
        const k2 = smooth(clamp01((T - B[16] - 0.15 - i * 0.07) / 0.85));
        a.set(lerp(from[0], tx, k2), 0.18, lerp(from[1], tz, k2));
        a.update({ t: T, seed: 10 + i, walk: k2 < 1 ? walkPh(T, 1.4) : undefined, run: true, expr: ['happy', 'happy', 'smug', 'happy', 'shocked', 'happy', 'thinking', 'happy'][i], flip: from[1] < tz ? false : true, look: -0.8,
          armR: k2 >= 1 && i % 3 === 0 ? { to: [0.35, -3.0 + Math.sin(T * 12 + i) * 0.1], stiff: 25 } : undefined, props: i === 1 ? [null, { type: 'yoke', len: 0.6 }] : null }, cam);
      });
    },
  }));

  // 17 COIN: one cent spins through the air into a waiting palm
  shots.push(shot('coin', {
    env: blvd, light: 'hanoi', focus: [-6.3, 1.4, -2.2], shadow: 10, look: { ...DAY, focus: 1.3, aperture: 30 },
    setup(ctx) { resetLid(ctx);
      const st = {};
      st.hun = ctx.actor('hunter', {}, [-6.3, 0.18, -2.25]);
      st.coin = coinCard(0.2); ctx.add(st.coin.mesh);
      st.sp = spark(ctx, 0.3, [0, 0, 0]);
      st.txt = textCard(0.5, 0.25); ctx.add(st.txt.mesh);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tLand = wd(11, 9);
      camKeys(cam, T, [[B[17], [-4.75, 1.5, 0.35], [-6.15, 1.2, -2.2], 42], [B[18], [-4.85, 1.48, 0.1], [-6.15, 1.22, -2.2], 40]]);
      const p = hand(st.hun, 0.42, -2.1, 0.12);
      const k = clamp01((T - B[17] - 0.1) / (tLand - B[17] - 0.1));
      st.coin.mesh.position.set(lerp(p[0] + 0.9, p[0], k), p[1] + Math.sin(k * Math.PI) * 0.55 + (1 - k) * 0.2 + 0.06, p[2] + 0.02);
      st.coin.update({ k: T > B[17] + 0.08 ? 1 : 0, spin: k < 1 ? T * 14 : 0 }, cam);
      st.hun.update({ t: T, seed: 4, expr: T > tLand ? 'greedy' : 'happy', look: 0.6, armR: { to: [0.42, -2.0], stiff: 20 }, armL: { to: [-0.66, -1.9] }, props: [{ type: 'deadrat' }, null] }, cam);
      st.sp.mesh.position.set(p[0], p[1] + 0.12, p[2] + 0.05); st.sp.update({ k: popK(T, tLand, 0.3), rot: T * 4 }, cam);
      st.txt.mesh.position.set(p[0] + 0.32, p[1] + 0.3, p[2] + 0.05); st.txt.update({ text: '+1¢', k: springIn(T, tLand + 0.05, 0.3, 0.3) }, cam);
    },
  }));

  // 18 COUNTER: a whole rat is refused; tails only, please
  shots.push(shot('counter', {
    env: office, light: 'office', focus: [-0.4, 1, 0], shadow: 7, look: { ...INSIDE, focus: 2.9, aperture: 20 },
    setup(ctx) {
      const st = {};
      st.off = ctx.actor('official', {}, [-0.3, 0, -0.75]);
      st.hun = ctx.actor('hunter', {}, [-0.62, 0, 0.92]);
      st.dead = rat(ctx, 0.62, [0, 0, 0]);
      st.sign = plane(ctx, 0.62, 0.24, C.tailsOnlyTex(), [0.18, 2.12, 0.02]);
      st.ex = emo(ctx, 0.4, [-0.3, 2.1, -0.7]);
      st.coin = R.coin(); st.coin.scale.setScalar(1.3); ctx.add(st.coin);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tSlap = B[18] + 0.25, tPush = wd(12, 3), tSign = wd(12, 8) - 0.1, tTail = wd(12, 10), tDrop = wd(12, 11) + 0.1;
      camKeys(cam, T, [[B[18], [0.1, 1.5, 2.3], [-0.22, 1.3, -0.3], 44], [tSign - 0.1, [0.15, 1.58, 2.2], [0.02, 1.52, -0.3], 42], [B[19], [0.1, 1.55, 2.05], [-0.1, 1.45, -0.3], 42]]);
      // the whole dead rat slapped on the counter, then pushed back with a stick
      const onCtr = T > tSlap && T < tSign + 0.2;
      const slide = ramp(T, tPush + 0.25, 0.5);
      placeRat(st.dead, -0.45, 1.09, 0.12 + slide * 0.22); st.dead.mesh.visible = onCtr;
      st.dead.update({ t: T, pose: 'dead', tail: 1 }, cam);
      st.hun.update({ t: T, seed: 4, back: true, expr: T < tPush ? 'proud' : (T < tTail ? 'worried' : 'happy'), look: -0.5,
        armR: T < tSlap ? { to: [0.2, -2.7] } : T < tTail - 0.25 ? { a1: 0.2, a2: 0.2 } : { to: [0.15, -2.55] },
        props: [null, T < tSlap ? { type: 'deadrat' } : (T > tTail - 0.25 && T < tDrop - 0.25 ? { type: 'tail' } : null)] }, cam);
      const pushing = T > tPush && T < tSign;
      st.off.update({ t: T, seed: 2, flip: true, expr: T < tPush ? 'neutral' : T < tTail ? 'disgust' : 'happy', look: 0.6,
        armL: pushing ? { to: [-0.55, 0.12], rel: 'head' } : undefined, props: [pushing ? { type: 'hanky' } : null, pushing ? { type: 'stick', angle: -1.25, len: 0.9 } : (T > tSign && T < tTail ? null : (T > tTail - 0.3 && T < tDrop ? { type: 'tongs', angle: -1.05, tail: T > tTail + 0.05 } : null))],
        armR: pushing ? { to: [-0.5 - slide * 0.25, -2.15], stiff: 20 } : (T > tSign && T < tTail - 0.3 ? { to: [-0.95, -3.0], stiff: 22 } : (T < tDrop ? { to: [-0.35, -2.55] } : undefined)) }, cam);
      const k = springIn(T, tSign, 0.3, 0.3);
      st.sign.scale.set(Math.max(0.001, k), Math.max(0.001, k), 1); st.sign.rotation.z = Math.sin(T * 6) * 0.06 * (1 - ramp(T, tSign + 0.6, 0.4));
      st.ex.update({ t: T, type: 'anger', k: popK(T, tPush, 0.8) }, cam);
      st.coin.visible = false;
    },
  }));

  // 19 STRANGE: dusk; whistling on the way home... stop.
  shots.push(shot('strange', {
    env: blvdDusk, light: 'hanoiDusk', focus: [-6, 0, -12], shadow: 18, look: { ...DUSK, focus: 3.6, aperture: 22 },
    setup(ctx) { resetLid(ctx); const st = {}; st.off = ctx.actor('official', {}, [0, 0, 0]); st.q = emo(ctx, 0.42, [0, 0, 0]); return st; },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tStop = wd(13, 3);
      const walkEnd = Math.min(T, tStop) - B[19];
      const z = -14.5 + walkEnd * 1.15;
      camKeys(cam, T, [[B[19], [-4.9, 1.55, -10.6], [-6.0, 1.35, -14.0], 42], [tStop, [-5.0, 1.55, -10.0], [-6.0, 1.4, -13.2], 40], [B[20], [-5.1, 1.55, -10.55], [-6.0, 1.45, -13.15], 34]]);
      st.off.set(-6.0, 0.18, z);
      const stopped = T > tStop;
      st.off.update({ t: T, seed: 2, walk: stopped ? undefined : walkPh(T), expr: stopped ? 'shocked' : 'whistle', look: stopped ? Math.sin((T - tStop) * 5) * 0.9 : 0, stretch: stopped ? bump(T, tStop + 0.05, 0.08) * 0.06 : 0 }, cam);
      st.q.mesh.position.set(-6.0, 2.1, z + 0.05); st.q.update({ t: T, type: '?', k: popK(T, tStop + 0.15, 2) }, cam);
    },
  }));

  // 20 SPOTTING: rats everywhere, strolling, sitting, on the wall... unbothered
  shots.push(shot('spotting', {
    env: blvdDusk, light: 'hanoiDusk', focus: [-4, 0, -15], shadow: 22, look: { ...DUSK, focus: 6, aperture: 18 },
    setup(ctx) { resetLid(ctx);
      const st = {};
      st.off = ctx.actor('official', {}, [-5.95, 0.18, -12.6]);
      st.clerk = ctx.actor('clerk', {}, [-5.05, 0.18, -12.95]);
      st.rats = [0, 1, 2, 3, 4].map(i => rat(ctx, [0.8, 0.85, 0.8, 0.85, 0.75][i], [0, 0, 0]));
      st.ex = emo(ctx, 0.4, [-5.95, 2.05, -12.55]);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tAll = wd(14, 4);
      camKeys(cam, T, [[B[20], [-5.35, 1.3, -8.4], [-5.5, 1.0, -12.8], 46], [B[21], [-5.4, 1.28, -8.9], [-5.5, 1.0, -12.8], 44]]);
      const look = T < tAll ? -0.8 : (T < B[21] - 0.9 ? 0.9 : -0.6);
      st.off.update({ t: T, seed: 2, expr: 'worried', look, lookY: 0.6 }, cam);
      st.clerk.update({ t: T, seed: 3, expr: T > tAll + 0.5 ? 'terrified' : 'worried', look: -look, lookY: 0.6 }, cam);
      const R6 = st.rats;
      placeRat(R6[0], -6.4 + t * 0.5, 0.18, -10.0); R6[0].update({ t: T, pose: 'walk', face: 'happy', tail: 0, stump: true }, cam);
      placeRat(R6[1], -4.3, 0.18, -11.6); R6[1].update({ t: T + 1, pose: 'sit', face: 'smug', tail: 0, stump: true, flip: true, wave: T > tAll ? 1 : 0 }, cam);
      placeRat(R6[2], -6.65, 0.18, -12.2); R6[2].update({ t: T + 2, pose: 'eat', face: 'eat', tail: 0, stump: true, held: true }, cam);
      placeRat(R6[3], -4.6 - t * 0.4, 0.0, -14.4); R6[3].update({ t: T + 4, pose: 'walk', face: 'neutral', tail: 0, stump: true, flip: true }, cam);
      placeRat(R6[4], -5.5, 0.18, -11.4); R6[4].update({ t: T + 5, pose: 'sit', face: 'happy', tail: 0, stump: true }, cam);
      st.ex.update({ t: T, type: 'sweat', k: popK(T, tAll, 2) }, cam);
    },
  }));

  // 21 NO TAIL: "Alive." a wave... "with no tails." the bandaged stump
  shots.push(shot('notail', {
    env: blvdDusk, light: 'hanoiDusk', focus: [-6.3, 0.4, -12.5], shadow: 8, look: { ...DUSK, focus: 1.2, aperture: 34, noCamLife: true },
    setup(ctx) { resetLid(ctx); const st = {}; st.rat = rat(ctx, 0.9, [0, 0, 0]); st.sp = spark(ctx, 0.2, [0, 0, 0]); return st; },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tNo = wd(14, 9);
      camKeys(cam, T, [[B[21], [-5.75, 0.5, -10.75], [-6.25, 0.45, -12.5], 36], [tNo, [-5.8, 0.49, -10.85], [-6.27, 0.45, -12.5], 34], [tNo + 0.35, [-6.15, 0.44, -11.05], [-6.42, 0.32, -12.5], 33], [B[22], [-6.17, 0.43, -11.1], [-6.42, 0.32, -12.5], 32]]);
      placeRat(st.rat, -6.3, 0.18, -12.5);
      ctx.lookOverride = { focus: cam.position.distanceTo(st.rat.mesh.position) - 0.05, aperture: 26 };
      st.rat.update({ t: T, pose: 'stand', face: T > tNo + 0.3 ? 'smug' : 'happy', wave: T < tNo ? 1 : 0, tail: 0, stump: true, look: T > tNo + 0.3 ? -1 : 0.3 }, cam);
      st.sp.mesh.position.set(-6.6, 0.38, -12.45); st.sp.update({ k: popK(T, tNo + 0.45, 0.6), rot: T * 3 }, cam);
    },
  }));

  // 22 ONCE: night; a dead rat pays exactly one coin
  shots.push(shot('once', {
    env: blvdNight, light: 'hanoiNight', focus: [1.2, 0, -4.2], shadow: 12, look: { ...NIGHT, focus: 2.6, aperture: 22 },
    setup(ctx) { resetLid(ctx);
      const st = {};
      st.hun = ctx.actor('hunter', {}, [0.5, 0, -4.3]);
      st.lan = P.glowSprite('#ffc070', 1.4, 0.7); ctx.add(st.lan);
      st.lamp = new THREE.PointLight('#ffb35a', 6, 7, 1.6); ctx.add(st.lamp);
      st.coin = textCard(0.6, 0.3); ctx.add(st.coin.mesh);
      st.c1 = coinCard(0.26); ctx.add(st.c1.mesh);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tOnce = wd(15, 7);
      camKeys(cam, T, [[B[22], [1.3, 1.35, -1.2], [0.65, 1.2, -4.3], 44], [B[23], [1.25, 1.35, -1.55], [0.65, 1.2, -4.3], 42]]);
      st.lan.position.set(1.15, 0.25, -4.1); st.lamp.position.set(1.15, 0.6, -3.8);
      const p = hand(st.hun, 0.66, -1.9, 0.12);
      st.hun.update({ t: T, seed: 4, expr: T > tOnce + 0.3 ? 'sad' : 'neutral', look: 0.4, armR: { to: [0.66, -1.9] }, props: [null, { type: 'deadrat' }],
        armL: T > tOnce + 0.3 ? { to: [-0.55, -2.2], stiff: 20 } : undefined }, cam);
      const k = springIn(T, tOnce - 0.05, 0.3, 0.3);
      st.c1.mesh.position.set(p[0], p[1] + 0.55 + Math.sin(T * 3) * 0.02, p[2]); st.c1.update({ k, spin: T * 3 }, cam);
      st.coin.mesh.position.set(p[0] + 0.28, p[1] + 0.82, p[2]); st.coin.update({ text: '×1', k }, cam);
    },
  }));

  // 23 BABIES: a living (tailless) mother, babies pop in, each sprouts a brand-new tail,
  // then the camera tilts up to the hunter, whose eyes turn into coins
  shots.push(shot('babies', {
    env: blvdNight, light: 'hanoiNight', focus: [0.5, 0, -3.4], shadow: 12, look: { ...NIGHT, focus: 2.2, aperture: 24 },
    setup(ctx) { resetLid(ctx);
      const st = {};
      st.hun = ctx.actor('hunter', {}, [0.62, 0, -4.75]);
      st.mom = rat(ctx, 0.62, [0, 0, 0]);
      st.kids = [0, 1, 2, 3].map(() => rat(ctx, 0.34, [0, 0, 0]));
      st.coins = [0, 1, 2, 3].map(() => emo(ctx, 0.22, [0, 0, 0]));
      st.lan = P.glowSprite('#ffc070', 1.4, 0.7); ctx.add(st.lan);
      st.lamp = new THREE.PointLight('#ffb35a', 6, 7, 1.6); ctx.add(st.lamp);
      st.sp = [0, 1, 2, 3].map(() => spark(ctx, 0.16, [0, 0, 0]));
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tMom = wd(16, 2) - 0.05, tBab = wd(16, 5) - 0.1, tTail = wd(16, 9), tNew = wd(16, 12);
      camKeys(cam, T, [[B[23], [0.62, 1.15, -1.05], [0.58, 0.85, -4.2], 54], [tBab, [0.58, 0.82, -1.25], [0.52, 0.18, -3.5], 46],
        [tNew - 0.12, [0.56, 0.8, -1.35], [0.52, 0.17, -3.5], 45], [B[24], [0.6, 0.95, -1.55], [0.62, 1.12, -4.4], 46]], smoother);
      st.lan.position.set(1.05, 0.25, -3.9); st.lamp.position.set(1.0, 0.8, -2.6);
      const momK = springIn(T, tMom, 0.3, 0.25);
      placeRat(st.mom, 0.3, 0.0, -3.62); st.mom.mesh.scale.setScalar(Math.max(0.001, momK));
      st.mom.update({ t: T, pose: 'sit', face: T > tBab ? 'happy' : 'smug', tail: 0, stump: true, look: 0.3 }, cam);
      const spots = [[0.62, -3.3], [0.88, -3.5], [0.1, -3.28], [0.5, -3.08]];
      st.kids.forEach((r, i) => {
        const k = springIn(T, tBab + i * 0.12, 0.28, 0.3), tk = springIn(T, tTail + i * 0.22, 0.25, 0.35);
        placeRat(r, spots[i][0], 0.0, spots[i][1]); r.mesh.scale.setScalar(Math.max(0.001, k));
        r.update({ t: T + i * 0.7, pose: 'sit', face: T > tTail + i * 0.22 + 0.1 ? 'happy' : 'neutral', tail: tk, seed: i + 5, look: [0.4, -0.3, 0.5, 0][i] }, cam);
        st.coins[i].mesh.position.set(spots[i][0], 0.42, spots[i][1] + 0.02);
        st.coins[i].update({ t: T + i, type: 'coins', k: popK(T, tTail + i * 0.22 + 0.12, 9) * 0.9 }, cam);
        st.sp[i].mesh.position.set(spots[i][0] - 0.1, 0.1, spots[i][1] + 0.03); st.sp[i].update({ k: popK(T, tTail + i * 0.22, 0.3), rot: T * 4 }, cam);
      });
      st.hun.update({ t: T, seed: 4, expr: T > tNew ? 'greedy' : (T > tBab ? 'shocked' : 'thinking'), look: 0, lookY: 0.7,
        armR: T > tNew ? { to: [0.85, -3.25], stiff: 24 } : { to: [0.05, 0.42], rel: 'head' }, props: [null, T > tNew ? { type: 'fist' } : null] }, cam);
    },
  }));

  // 24 SNIP: snip the tail (bandage on), let the rat go home
  shots.push(shot('snip', {
    env: blvdNight, light: 'hanoiNight', focus: [0.9, 1, -4.2], shadow: 12, look: { ...NIGHT, focus: 1.4, aperture: 26 },
    setup(ctx) { resetLid(ctx);
      const st = {};
      st.mh = ctx.env.refs.manhole;
      st.hun = ctx.actor('hunter', {}, [0.55, 0, -4.35]);
      st.rat = rat(ctx, 0.6, [0, 0, 0]);
      st.basket = new THREE.Group(); const bk = P.mesh(new THREE.CylinderGeometry(0.25, 0.2, 0.3, 14, 1, true), new THREE.MeshLambertMaterial({ color: '#c99a50', side: THREE.DoubleSide }), 0, 0.15, 0); st.basket.add(bk);
      st.basket.add(P.mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.02, 14), P.lam('#a07a40'), 0, 0.01, 0)); st.basket.position.set(-0.15, 0, -4.0); ctx.add(st.basket);
      st.tails = jarTailsCard(0.42); st.tails.mesh.position.set(-0.15, 0.25, -4.0); ctx.add(st.tails.mesh);
      st.sp = spark(ctx, 0.25, [0, 0, 0]);
      st.lan = P.glowSprite('#ffc070', 1.4, 0.7); ctx.add(st.lan); st.lamp = new THREE.PointLight('#ffb35a', 6, 7, 1.6); ctx.add(st.lamp);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tSnip = wd(17, 3), tLet = wd(17, 7), tGo = wd(17, 10);
      if (T < tLet) camKeys(cam, T, [[B[24], [1.25, 1.4, -1.75], [0.7, 1.15, -4.3], 42], [tLet, [1.2, 1.38, -2.0], [0.7, 1.12, -4.3], 40]]);
      else camKeys(cam, T, [[tLet, [2.15, 1.05, -1.7], [1.05, 0.38, -4.1], 44], [B[25], [2.1, 1.0, -1.9], [1.1, 0.35, -4.1], 42]]);
      st.lan.position.set(1.1, 0.25, -3.5); st.lamp.position.set(1.2, 0.9, -3.0); st.lamp.intensity = 9;
      st.mh.lid.position.set(0.85, 0.03, 0.25); st.mh.lid.rotation.x = 0;
      const snipped = T > tSnip;
      const holding = T < tLet + 0.25;
      const hp = hand(st.hun, 0.3, -1.95, 0.14);
      // let go: rat runs to the manhole, waves, hops in
      const run = clamp01((T - tLet - 0.3) / 0.7);
      if (holding) placeRat(st.rat, hp[0] + 0.05, hp[1] - 0.18, hp[2]);
      else { const x = lerp(hp[0] + 0.2, 1.4, run), z = lerp(-4.2, -4.0, run); placeRat(st.rat, x, run >= 1 ? -ramp(T, tGo + 0.2, 0.25) * 0.4 : 0, z); }
      st.rat.update({ t: T, pose: holding ? 'stand' : (run < 1 ? 'run' : 'stand'), face: !snipped ? 'scared' : (holding ? 'shock' : 'happy'), tail: snipped ? 0 : 1, stump: snipped, wave: run >= 1 ? 1 : 0 }, cam);
      const open = T < tSnip - 0.25 ? 0.2 : T < tSnip ? 1 : 0;
      st.hun.update({ t: T, seed: 4, expr: snipped ? 'smug' : 'determined', look: 0.3,
        armR: holding ? { to: [0.3, -1.95] } : { to: [0.55, -1.5], stiff: 18 },
        armL: T < tLet ? { to: [0.05, -2.05], stiff: 26 } : undefined,
        props: [T < tLet ? { type: 'scissors', angle: 1.9, open } : null, null] }, cam);
      st.sp.mesh.position.set(hp[0] - 0.15, hp[1] - 0.1, hp[2] + 0.04); st.sp.update({ k: popK(T, tSnip, 0.25), rot: T * 5 }, cam);
      st.tails.update({ t: T, fill: 0.35 + (snipped ? 0.05 : 0) }, cam);
    },
  }));

  // 25 FARM: no hunting needed; crane up over racks of rat cages and the paddies
  shots.push(shot('farm', {
    env: farm, light: 'farm', focus: [1.5, 0, -5], shadow: 18, look: { ...DAY, focus: 3, aperture: 22 },
    setup(ctx) {
      const st = { caged: [] };
      st.f = ctx.actor('farmer', {}, [1.15, 0, -2.4]);
      st.net = new THREE.Group(); ctx.add(st.net);
      const pole = P.mesh(new THREE.CylinderGeometry(0.02, 0.02, 1.5, 5), P.lam('#c9a85a'), 0, 0.75, 0); st.net.add(pole);
      const hoop = P.mesh(new THREE.TorusGeometry(0.2, 0.015, 5, 16), P.lam('#3a2a2a'), 0, 1.65, 0); st.net.add(hoop);
      const racks = ctx.env.refs.racks;
      racks.forEach((rk, ri) => {
        for (let j = 0; j < 3; j++) for (let i = 0; i < 4; i++) {
          const x = rk.position.x - 4 * 0.7 / 2 + 0.35 + i * 0.7, y = 0.35 + j * 0.62 + 0.25;
          const r = rat(ctx, 0.46, [x, y - 0.25 + ratY(0.46), rk.position.z + 0.05]); r.k = ri * 12 + j * 4 + i; st.caged.push(r);
        }
      });
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tSkip = wd(18, 1), tFarm = wd(18, 7) - 0.1;
      camKeys(cam, T, [[B[25], [1.75, 1.5, 0.15], [1.15, 1.3, -2.4], 38], [tFarm, [1.9, 1.6, -0.1], [1.4, 1.3, -3.5], 40], [B[26], [3.9, 3.2, 2.4], [1.9, 1.0, -6.6], 48]]);
      ctx.lookOverride = { focus: lerp(2.6, 12, ramp(T, tFarm, 1.4)), aperture: lerp(22, 10, ramp(T, tFarm, 1.4)) };
      // the farmer tosses his net over his shoulder: no more hunting
      const toss = clamp01((T - tSkip) / 0.8);
      st.net.position.set(1.4 + toss * 1.6, Math.sin(toss * Math.PI) * 1.4 + 0.1 * (1 - toss), -2.5 - toss * 2.2);
      st.net.rotation.set(toss * 3.5, 0, toss * 4 - 0.3);
      st.net.visible = T > tSkip;
      st.f.update({ t: T, seed: 9, expr: T > tSkip + 0.3 ? 'smug' : 'neutral', look: 0.5, armR: T < tSkip ? { to: [0.35, -2.1] } : (T < tSkip + 0.45 ? { to: [0.55, -2.9], stiff: 22 } : { to: [0.42, -1.3], stiff: 14 }),
        props: [null, T < tSkip ? { type: 'net', angle: -0.2, len: 1.2 } : null], armL: T > tSkip + 0.6 ? { to: [-0.42, -1.3], stiff: 14 } : undefined }, cam);
      st.caged.forEach((r, i) => r.update({ t: T + i * 0.7, pose: i % 4 === 1 ? 'eat' : 'sit', face: ['happy', 'eat', 'smug', 'happy', 'sleep'][i % 5], held: i % 4 === 1, tail: 1, flip: i % 3 === 0 }, cam));
    },
  }));

  // 26 CANCEL: the boss rips the bounty poster in two
  shots.push(shot('cancel', {
    env: blvd, light: 'hanoi', focus: [-7.4, 1.4, -2.6], shadow: 12, look: { ...DAY, focus: 2.6, aperture: 22 },
    setup(ctx) { resetLid(ctx);
      const st = {};
      const g = new THREE.Group(); const wood = P.lam('#6a4428');
      for (const dz of [-0.85, 0.85]) g.add(P.box(0.1, 2.3, 0.1, wood, 0, 0, dz));
      g.add(P.box(0.06, 1.25, 1.85, P.lam('#8a5a34'), 0, 0.95, 0)); g.add(P.box(0.14, 0.12, 2.0, wood, 0, 2.2, 0));
      g.position.set(-7.6, 0.18, -2.6); ctx.add(g);
      const tex = C.bountyPosterTex();
      const half = (off) => { const t2 = tex.clone(); t2.needsUpdate = true; t2.repeat.set(0.5, 1); t2.offset.set(off, 0); const m = new THREE.Mesh(new THREE.PlaneGeometry(0.4, 1.12), new THREE.MeshLambertMaterial({ map: t2, side: THREE.DoubleSide })); m.castShadow = true; return m; };
      st.hl = new THREE.Group(); const ml = half(0); ml.position.set(0, 0, 0.2); st.hl.add(ml); ctx.add(st.hl);
      st.hr = new THREE.Group(); const mr = half(0.5); mr.position.set(0, 0, -0.2); st.hr.add(mr); ctx.add(st.hr);
      // the halves: planes rotated to face +x; pivot at the tear line
      ml.rotation.y = Math.PI / 2; mr.rotation.y = Math.PI / 2;
      st.boss = ctx.actor('boss', {}, [-6.75, 0.18, -2.05]);
      st.ang = emo(ctx, 0.45, [-6.55, 2.2, -2.0]);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tRip = wd(19, 2) + 0.05;
      const [sx, sy] = shake(T, tRip, 0.03, 0.3);
      camKeys(cam, T, [[B[26], [-4.3, 1.55, -0.9], [-7.3, 1.45, -2.45], 42], [B[27], [-4.6, 1.55, -1.25], [-7.3, 1.45, -2.45], 40]]);
      cam.position.x += sx; cam.position.y += sy; cam.updateMatrixWorld();
      const rip = clamp01((T - tRip) / 0.9);
      // left half (toward +z on the board) swings out with the boss's hand, right half falls
      st.hl.position.set(-7.55 + rip * 0.6, 1.75 - rip * 0.2, -2.6 + rip * 0.35); st.hl.rotation.set(0, -rip * 0.6, -rip * 0.5);
      st.hr.position.set(-7.55 + rip * 0.25, 1.75 - rip * rip * 1.45, -2.6 - rip * 0.15); st.hr.rotation.set(rip * 0.8, 0, rip * 1.2);
      st.boss.update({ t: T, seed: 1, expr: T < tRip ? 'angry' : 'shout', look: -0.7, flip: true,
        armL: T < tRip ? { to: [-0.9, -2.75], stiff: 25 } : { to: [-0.95, -2.85], stiff: 30 }, armR: T < tRip ? { to: [-0.8, -2.55], stiff: 25 } : { to: [0.95, -2.75], stiff: 30 } }, cam);
      st.ang.update({ t: T, type: 'anger', k: popK(T, tRip, 1) }, cam);
    },
  }));

  // 27 COBRA: chalkboard: "THE COBRA EFFECT"
  shots.push(shot('cobra', {
    env: office, light: 'office', focus: [-2.6, 1.6, -4.5], shadow: 8, look: { ...INSIDE, focus: 2.0, aperture: 22 },
    setup(ctx) {
      const st = {};
      const tCall = wd(20, 2), tCobra = wd(20, 5);
      st.board = easel(ctx, [-2.6, 0, -4.6], (c, W, H, s) => {
        const T = s.T;
        // a rat with a coin → more rats (doodles)
        const doodleRat = (x, y, sc, k) => { if (k <= 0) return; c.save(); c.globalAlpha = 0.9 * clamp01(k * 2); c.translate(x, y); c.scale(sc, sc); c.strokeStyle = '#f2efe6'; c.lineWidth = 5 / sc; c.lineCap = 'round';
          c.beginPath(); c.ellipse(0, 0, 60, 36, 0, 0, 7); c.moveTo(60, -10); c.quadraticCurveTo(110, -6, 100, 10); c.moveTo(-60, 6); c.bezierCurveTo(-110, 30, -130, -40, -170, -10); c.moveTo(40, -36); c.arc(40, -44, 12, 0, 7); c.stroke(); c.restore(); };
        doodleRat(W * 0.3, H * 0.1, 0.9, ramp(T, B[27] + 0.1, 0.4));
        chalkText(c, '1¢', W * 0.72, H * 0.09, 110, ramp(T, B[27] + 0.35, 0.3), '#ffe36a');
        c.strokeStyle = '#f2efe6'; c.lineWidth = 7; const ak = ramp(T, tCall - 0.2, 0.35);
        if (ak > 0) { c.beginPath(); c.moveTo(W / 2, H * 0.16); c.lineTo(W / 2, H * 0.16 + H * 0.09 * ak); c.moveTo(W / 2 - 22, H * 0.22); c.lineTo(W / 2, H * 0.25); c.lineTo(W / 2 + 22, H * 0.22); c.stroke(); }
        for (let i = 0; i < 6; i++) doodleRat(W * (0.18 + (i % 3) * 0.32), H * (0.31 + Math.floor(i / 3) * 0.08), 0.5, ramp(T, tCall + i * 0.08, 0.3));
        chalkText(c, 'THE COBRA', W / 2, H * 0.56, 128, ramp(T, tCobra - 0.12, 0.35), '#ffe36a');
        chalkText(c, 'EFFECT', W / 2, H * 0.68, 128, ramp(T, tCobra + 0.28, 0.3), '#ffe36a');
        // chalk cobra drawing itself along the bottom
        const ck = ramp(T, tCobra, 0.8);
        if (ck > 0) { c.strokeStyle = '#9ae07a'; c.lineWidth = 16; c.lineCap = 'round'; c.beginPath(); const n = Math.floor(60 * ck);
          for (let i = 0; i <= n; i++) { const u = i / 60, x = W * (0.12 + u * 0.7), y = H * 0.82 + Math.sin(u * 14) * H * 0.025 * (1 - u * 0.4); i ? c.lineTo(x, y) : c.moveTo(x, y); } c.stroke();
          if (ck > 0.95) { c.fillStyle = '#9ae07a'; c.beginPath(); c.ellipse(W * 0.84, H * 0.795, 40, 28, -0.3, 0, 7); c.fill(); c.fillStyle = '#2d3f36'; c.beginPath(); c.arc(W * 0.85, H * 0.785, 6, 0, 7); c.fill(); } }
      });
      st.scholar = ctx.actor('scholar', {}, [-1.45, 0, -4.2]);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tCobra = wd(20, 5);
      camKeys(cam, T, [[B[27], [-2.45, 1.45, -1.6], [-2.6, 1.42, -4.6], 46], [tCobra, [-2.55, 1.42, -2.0], [-2.6, 1.4, -4.6], 46], [B[28], [-2.57, 1.42, -2.1], [-2.6, 1.4, -4.6], 45]]);
      st.board.update({ T }, cam, false);
      st.scholar.update({ t: T, seed: 6, expr: T > tCobra ? 'smug' : 'neutral', look: -0.8, flip: true, armL: { to: [-0.9, -2.85 + Math.sin(T * 2) * 0.05], stiff: 18 }, props: [{ type: 'stick', angle: 0.9, len: 0.8 }, null] }, cam);
    },
  }));

  // 28 ENDING: the jar overflows with tails... pull back: the office is crawling with tailless rats
  shots.push(shot('ending', {
    env: office, light: 'office', focus: [-1.05, 1.2, -0.1], shadow: 9, look: { ...INSIDE, focus: 1.0, aperture: 26 },
    setup(ctx) {
      const st = { rats: [] };
      st.tails = jarTailsCard(0.42); st.tails.mesh.position.set(-1.05, 1.09 + 0.34, -0.12); ctx.add(st.tails.mesh);
      st.off = ctx.actor('official', {}, [-0.3, 0, -0.85]);
      st.chair = R.chair(); st.chair.position.set(0.9, 0, -1.6); ctx.add(st.chair);
      st.s1 = C.ratSwarmCard(4, 0.8, 22, 11); st.s1.mesh.position.set(-0.4, 0.38, 0.55); ctx.add(st.s1.mesh);
      st.s2 = C.ratSwarmCard(4, 0.8, 22, 13); st.s2.mesh.position.set(0.2, 0.3, 1.05); ctx.add(st.s2.mesh);
      st.s3 = C.ratSwarmCard(5, 0.8, 22, 17); st.s3.mesh.position.set(0.0, 0.38, -2.4); ctx.add(st.s3.mesh);
      for (let i = 0; i < 4; i++) st.rats.push(rat(ctx, 0.62, [0, 0, 0]));
      st.winker = rat(ctx, 0.85, [0, 0, 0]);
      st.ex = emo(ctx, 0.5, [0, 0, 0]);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tTails = wd(21, 4), tGet = wd(21, 8), tNot = wd(21, 10), tWink = wd(21, 12) + 0.15;
      camKeys(cam, T, [[B[28], [-0.85, 1.55, 1.3], [-1.02, 1.3, -0.12], 40], [tNot - 0.05, [-0.8, 1.6, 1.55], [-1.02, 1.34, -0.12], 40], [tNot + 0.5, [0.1, 1.62, 3.55], [-0.25, 1.5, -0.2], 62], [END, [0.12, 1.63, 3.72], [-0.25, 1.5, -0.2], 62]], smoother);
      ctx.lookOverride = { focus: lerp(0.95, 4.6, ramp(T, tNot - 0.05, 0.5)), aperture: lerp(26, 16, ramp(T, tNot, 0.5)) };
      const fill = 0.25 + ramp(T, tTails - 0.4, 1.0) * 0.55 + ramp(T, tGet, 0.45) * 0.5;
      st.tails.update({ t: T, fill }, cam);
      const onChair = T > tNot + 0.15;
      const k = clamp01((T - tNot - 0.15) / 0.3);
      st.off.set(lerp(-0.3, -0.25, k), onChair ? Math.sin(k * Math.PI) * 0.5 + k * 1.13 : 0, lerp(-0.85, 0.0, k));
      st.off.update({ t: T, seed: 2, expr: onChair ? 'terrified' : (T > tGet ? 'shocked' : 'happy'), look: onChair ? 0 : -0.7, lookY: onChair ? 0.7 : 0,
        armL: onChair ? { to: [-0.5, -3.0 + Math.sin(T * 25) * 0.05], stiff: 28 } : undefined, armR: onChair ? { to: [0.5, -3.0], stiff: 28 } : { to: [-0.55, -2.35] },
        props: [null, onChair ? null : { type: 'tongs', angle: -1.0, tail: true }] }, cam);
      const dens = ramp(T, tNot, 0.35);
      st.s1.update({ t: T, dir: 1, density: dens, speed: 0.3, tails: false, face: 'happy' }, cam);
      st.s2.update({ t: T + 2, dir: -1, density: dens, speed: 0.28, tails: false, face: 'smug' }, cam);
      st.s3.update({ t: T + 4, dir: 1, density: dens, speed: 0.25, tails: false, face: 'happy' }, cam);
      const spots = [[-1.2, 0.85], [0.75, 0.6], [-0.85, 0.45], [0.85, 1.0]];
      st.rats.forEach((r, i) => { placeRat(r, spots[i][0], 0, spots[i][1]); r.mesh.visible = T > tNot; r.update({ t: T + i, pose: ['sit', 'stand', 'eat', 'sit'][i], face: ['happy', 'smug', 'eat', 'happy'][i], tail: 0, stump: true, held: i === 2, wave: i === 1 ? 1 : 0 }, cam); });
      placeRat(st.winker, 0.2, 0, 0.8); st.winker.mesh.visible = T > tNot + 0.2;
      st.winker.update({ t: T, pose: 'stand', face: T > tWink ? 'wink' : 'smug', tail: 0, stump: true, look: 0.4 }, cam);
      st.ex.mesh.position.set(st.off.group.position.x, st.off.group.position.y + 2.1, st.off.group.position.z + 0.05); st.ex.update({ t: T, type: '!', k: popK(T, tNot + 0.25, 3) }, cam);
    },
  }));

  return shots;
}
