// Shot list for "Eyes on Their Butts" (Okavango Delta, Botswana). Every shot is a pure function of its local time.
import * as THREE from 'three';
import * as K from '../../src/kit.js';
import * as P from '../../src/props.js';
import * as E from './envs.js';
import * as R from './props.js';
import * as C from './cards.js';
import * as F from './fx.js';
import { CAST } from './cast.js';

const { kf, camKeys, smooth, smoother, ramp, springIn, bump, clamp01, lerp, shake } = K;
const S = (name, a, b, def) => K.makeShot(CAST, name, a, b, def);

export const CAPTIONS = {
  hilite: ['botswana', 'eyes', 'butts', 'butt', 'okavango', 'delta', 'cattle', 'shot', 'poisoned', 'disappear', 'neil', 'jordan', 'impala',
    'ambush', 'surprise', 'spotted', 'four', 'years', 'fourteen', 'herds', 'cross', 'fifteen', 'zero', 'twist', 'save'],
  speaker: '#9ff0ff',
};

// ---------------------------------------------------------------- looks
const DAY = { aperture: 22, maxCoc: 14, exposure: 1.02, saturation: 1.28, contrast: 1.1, push: 0.012 };
const GOLD = { aperture: 22, maxCoc: 14, exposure: 1.04, saturation: 1.3, contrast: 1.1, highTint: [0.07, 0.03, -0.03], push: 0.012 };
const DUSK = { aperture: 20, maxCoc: 14, exposure: 1.12, saturation: 1.25, contrast: 1.12, highTint: [0.07, 0.02, -0.02], shadowTint: [0.0, -0.01, 0.06], push: 0.01 };
const NIGHT = { aperture: 20, maxCoc: 14, exposure: 1.3, saturation: 1.15, contrast: 1.1, shadowTint: [-0.01, 0.0, 0.08], push: 0.01 };
const DAWN = { aperture: 22, maxCoc: 14, exposure: 1.08, saturation: 1.25, contrast: 1.1, highTint: [0.06, 0.02, 0.0], push: 0.012 };
const ok = mode => ctx => ctx.getEnv('ok_' + mode, () => E.buildOkavango({ mode }));
const LT = E.LIGHT_OF;
const NIGHT_TINT = '#a9b6e6', DUSK_TINT = '#f2c4b4', FIRE_TINT = '#ffd9b0';

// ---------------------------------------------------------------- helpers
const gy = (x, z) => E.groundY(x, z);
const ST = E.STALK, CR = E.CRUSH;
const walkPh = (t, speed = 1) => t * 8.5 * speed;
const popK = (t, a, hold = 0.9) => (t < a ? 0 : springIn(t, a, 0.28, 0.2)) * (1 - ramp(t, a + hold, 0.2));
function emo(ctx, size) { const c = C.emoteCard(size); ctx.add(c.mesh); return c; }
function spark(ctx, size) { const c = C.sparkleCard(size); ctx.add(c.mesh); return c; }
function dust(ctx, size, tone) { const c = F.dustCard(size, tone); ctx.add(c.mesh); return c; }
function animal(ctx, card, sw, sd) {
  const sh = C.shadowBlob(sw, sd, 0.5); ctx.add(sh); ctx.add(card.mesh);
  const o = {
    card, sh, mesh: card.mesh,
    at(x, z, y) { card.mesh.position.set(x, y ?? gy(x, z), z); sh.position.set(x, gy(x, z) + 0.02, z); return o; },
    upd(st, cam) { card.update(st, cam); return o; },
    show(v) { card.mesh.visible = v; sh.visible = v; return o; },
    tint(col) { card.mat.color.set(col); return o; },
  };
  return o;
}
const cow = (ctx, w = 2.5) => animal(ctx, C.cowCard(w), w * 0.75, w * 0.3);
const rear = (ctx, w = 1.6) => animal(ctx, C.cowRearCard(w), w * 0.85, w * 0.42);
const lion = (ctx, w = 2.5) => animal(ctx, C.lionCard(w), w * 0.7, w * 0.26);
const impala = (ctx, w = 1.8) => animal(ctx, C.impalaCard(w), w * 0.6, w * 0.22);
function lionFace(ctx, w = 1.3) { const c = C.lionFaceCard(w); ctx.add(c.mesh); return c; }
const tintActor = (a, col) => { a.mat.color.set(col); return a; };
// painting motion: small brush circles around a target (body units)
const brushAt = (t, x, y, on = 1) => ({ to: [x + Math.sin(t * 9) * 0.05 * on, y + Math.cos(t * 9) * 0.045 * on], stiff: 26 });

// ---------------------------------------------------------------- the film
export function buildShots(timing) {
  const L = timing.lines, Wd = timing.words;
  const Ls = L.map(l => l.s);
  const words = L.map((_, i) => Wd.filter(w => w.line === i));
  const wd = (i, k) => words[i][k].s;
  const cut = i => Ls[i] - 0.08;
  const END = timing.duration;
  const B = [0, cut(1), cut(2), wd(3, 4) - 0.08, cut(4), wd(4, 4) - 0.06, wd(4, 8) - 0.06, cut(5), cut(6), wd(6, 6) - 0.1, cut(7), cut(8), wd(8, 6) - 0.08, cut(9), cut(10),
    wd(11, 3) - 0.08, cut(12), cut(13), cut(14), wd(14, 4) - 0.06, wd(14, 9) - 0.08, wd(14, 16) - 0.06, cut(15), wd(16, 0) - 0.08, cut(17), wd(17, 6) - 0.15,
    cut(18), cut(19), wd(19, 8) - 0.08, cut(20), wd(20, 6) - 0.08, END];
  let si = 0;
  const shot = (name, def) => {
    const a = B[si], b = B[si + 1]; si++;
    return S(name, a, b, Object.assign({}, def, {
      setup: ctx => { ctx.env.refs.crush.visible = def.crush !== false; return def.setup ? def.setup(ctx) : {}; },
      update: (t, ctx, st) => def.update(t, ctx, st, t + a, a, b),
      overlay: def.overlay ? (o, W, H, lt, ctx, st) => def.overlay(o, W, H, lt, ctx, st, lt + a) : undefined,
    }));
  };
  const shots = [];

  // 0 HOOK: big cartoon eyes fill the frame... pull back: they're painted on a cow's backside
  shots.push(shot('hook', {
    env: ok('day'), light: LT.day, focus: [0, 1, 10], shadow: 9, look: { ...DAY, focus: 2.4, aperture: 26, noCamLife: true },
    setup(ctx) {
      const st = {};
      st.cow = rear(ctx, 1.6).at(CR.x, 10.3);
      st.neil = ctx.actor('neil', {}, [0.86, 0, 10.62]);
      st.bg = [cow(ctx, 2.4).at(-2.6, 2.4), cow(ctx, 2.4).at(2.3, 1.2)];
      st.q = emo(ctx, 0.32);
      return st;
    },
    update(t, ctx, st, T) {
      const cam = ctx.camera, tPaint = wd(0, 4), tBack = wd(0, 6) - 0.05, tButt = wd(0, 8);
      camKeys(cam, T, [
        [0, [0.05, 0.98, 12.75], [0.0, 0.96, 10.3], 34],
        [tBack, [0.07, 0.99, 12.5], [0.03, 0.96, 10.3], 33],
        [tButt + 0.2, [0.36, 1.25, 16.0], [0.3, 0.74, 10.3], 42],
        [B[1], [0.4, 1.26, 16.25], [0.3, 0.73, 10.3], 42],
      ]);
      ctx.lookOverride = { focus: lerp(2.4, 5.8, ramp(T, tBack, 0.6)), aperture: lerp(26, 20, ramp(T, tBack, 0.6)) };
      const mk = kf(T, [[0, 0.57], [0.6, 0.66], [1.2, 0.78], [tPaint, 0.88], [tBack - 0.15, 1]]);
      const peek = ramp(T, tBack + 0.05, 0.3);
      st.cow.upd({ t: T, coat: 'black', seed: 4, marks: 'eyes', markK: mk, gaze: 0, look: peek, face: peek > 0.5 ? 'confused' : 'chew' }, cam);
      const painting = T < tBack - 0.1;
      st.neil.update({ t: T, seed: 1, expr: painting ? 'determined' : 'proud', look: painting ? -0.7 : 0.2,
        armL: painting ? brushAt(T, -0.82, -1.62) : { to: [-0.55, -1.75] }, armR: { to: [0.5, -1.45] },
        props: [{ type: 'brush', angle: painting ? -0.9 : -0.3, paint: '#fbf8ef' }, { type: 'can', paint: '#fbf8ef' }] }, cam);
      st.bg[0].upd({ t: T, coat: 'red', seed: 7, pose: 'graze', headDown: 1 }, cam);
      st.bg[1].upd({ t: T + 1, coat: 'white', seed: 9, pose: 'stand', flip: true, face: 'chew' }, cam);
      st.q.mesh.position.set(0.72, 1.92, 10.35); st.q.update({ t: T, type: '?', k: popK(T, tButt + 0.05, 1.2) }, cam);
    },
  }));

  // 1 MOCKER: a farmer leans on the rail and laughs his head off; the scientist keeps painting
  shots.push(shot('mocker', {
    env: ok('day'), light: LT.day, focus: [0, 1, 10], shadow: 9, look: { ...DAY, focus: 4.4, aperture: 18 },
    setup(ctx) {
      const st = {};
      st.cow = rear(ctx, 1.6).at(CR.x, 10.3);
      st.neil = ctx.actor('neil', {}, [1.5, 0, 10.62]);
      st.farmer = ctx.actor('farmer', {}, [-1.2, 0, 10.85]);
      st.bg = [cow(ctx, 2.4).at(-2.6, 2.4), cow(ctx, 2.4).at(2.3, 1.2)];
      return st;
    },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tHa = wd(1, 0), tPoint = wd(1, 3), tScared = wd(1, 6), tButt = wd(1, 9);
      camKeys(cam, T, [[a, [-2.35, 1.3, 14.45], [-0.5, 1.05, 10.5], 46], [b, [-2.25, 1.3, 14.2], [-0.5, 1.06, 10.5], 45]]);
      const laugh = T > tHa - 0.05;
      const shrug = ramp(T, tButt - 0.1, 0.2);
      st.farmer.update({ t: T, seed: 3, expr: laugh ? 'laugh' : 'happy', look: 0.35, lean: 0.06 + bump(T, tHa + 0.15, 0.2) * 0.12,
        stretch: bump(T, tHa + 0.05, 0.08) * 0.08 + bump(T, tButt + 0.1, 0.08) * 0.06, popAmt: 0.12,
        armL: shrug > 0.5 ? { to: [-0.9, -2.55], stiff: 22 } : { to: [-0.25, -1.8], stiff: 20 },
        armR: T < tPoint ? { to: [0.62, -1.75 + bump(T, tHa + 0.12, 0.1) * 0.25], stiff: 24 } : shrug > 0.5 ? { to: [0.9, -2.55], stiff: 22 } : { to: [0.95, -2.05], stiff: 22 },
        props: [null, T > tPoint && shrug < 0.5 ? { type: 'fist' } : null] }, cam);
      const glance = T > tPoint && T < tScared + 0.4;
      st.neil.update({ t: T, seed: 1, expr: T > tButt ? 'smug' : 'neutral', look: glance ? -0.85 : -0.6,
        armL: brushAt(T, -0.82, -1.95, glance ? 0 : 1), armR: { to: [0.5, -1.45] },
        props: [{ type: 'brush', angle: -0.9, paint: '#fbf8ef' }, { type: 'can', paint: '#fbf8ef' }] }, cam);
      st.cow.upd({ t: T, coat: 'black', seed: 4, marks: 'eyes', markK: 1, look: -ramp(T, tPoint, 0.3), face: T > tScared ? 'smug' : 'confused', tail: 1.4 }, cam);
      st.bg[0].upd({ t: T, coat: 'red', seed: 7, pose: 'graze', headDown: 1 }, cam);
      st.bg[1].upd({ t: T + 1, coat: 'white', seed: 9, pose: 'stand', flip: true, face: 'chew', look: ramp(T, tHa, 0.3) }, cam);
    },
  }));

  // 2 DELTA: aerial over channels, palm islands and the village
  shots.push(shot('delta', {
    env: ok('day'), light: LT.day, focus: [-10, 0, -20], shadow: 60, look: { ...DAY, focus: 60, aperture: 4, maxCoc: 6, noCamLife: true },
    setup(ctx) {
      const st = { herd: [] };
      for (let i = 0; i < 6; i++) st.herd.push(cow(ctx, 2.4).at(-14 + i * 2.6, 14 + (i % 2) * 1.2));
      st.birds = F.birdsCard(16, 9, 9, 5); ctx.add(st.birds.mesh);
      return st;
    },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera;
      camKeys(cam, T, [[a, [-92, 64, 46], [-14, 0, -58], 50], [b, [-34, 17, 19], [2, 1, -9], 44]], smoother);
      st.herd.forEach((c, i) => { const x = -16 + i * 2.7 + t * 1.1, z = 15 + (i % 2) * 1.4; c.at(x, z).upd({ t: T + i, coat: ['red', 'black', 'tan', 'white', 'choc', 'brindle'][i], seed: i + 2, pose: 'walk', phase: T * 6.5 + i }, cam); });
      st.birds.mesh.position.set(-44 + t * 9, 30, -8 - t * 3); st.birds.update({ t: T, k: 0.35 + t * 0.12 }, cam);
    },
    overlay(o, W, H, lt, ctx, st, T) { const k = springIn(T, wd(3, 2) - 0.12, 0.4, 0.25); F.tag(o, W, H, 'OKAVANGO DELTA', 'Botswana', k, 0.17); },
  }));

  // 3 NIGHT: glowing eyes beyond the thorn fence... a lion vaults in: cartoon brawl cloud
  shots.push(shot('night', {
    env: ok('night'), light: LT.night, focus: [0, 0, -2], shadow: 14, look: { ...NIGHT, focus: 6.7, aperture: 18 },
    setup(ctx) {
      const st = {};
      st.cowA = cow(ctx, 2.25).at(-0.25, -2.1).tint(NIGHT_TINT);
      st.eyes = F.nightEyes(0.7); ctx.add(st.eyes);
      st.lion = lion(ctx, 2.4).tint(NIGHT_TINT);
      st.ex = emo(ctx, 0.42);
      st.brawl = F.brawlCard(2.2); st.brawl.mat.color.set(NIGHT_TINT); ctx.add(st.brawl.mesh);
      return st;
    },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tEat = wd(3, 6), tLeap = tEat - 0.2, tLand = tLeap + 0.42;
      const [sx, sy] = shake(T, tLand, 0.06, 0.45);
      camKeys(cam, T, [[a, [0.55 + sx, 0.9 + sy, 4.6], [0.35, 1.05, -6], 42], [b, [0.53 + sx, 0.89 + sy, 4.3], [0.35, 1.05, -6], 41]]);
      // two eyes open over the thorn fence, blink once, vanish as she jumps
      const eyesOn = ramp(T, a + 0.12, 0.2) * (T < tLeap + 0.03 ? 1 : 0), blink = bump(T, a + 0.36, 0.045);
      st.eyes.position.set(1.75 + Math.sin(T * 1.3) * 0.025, 1.36, -6.6); st.eyes.material.opacity = eyesOn;
      st.eyes.scale.set(0.7, 0.35 * Math.max(0.06, 1 - blink), 1);
      const fight = T > tLand - 0.03;
      st.cowA.show(!fight).upd({ t: T, coat: 'white', seed: 3, pose: T > tLeap + 0.05 ? 'scared' : 'stand', face: T > tLeap + 0.08 ? 'shock' : 'chew', bell: true,
        squash: -bump(T, tLeap + 0.12, 0.06) * 0.12 }, cam);
      const lk = clamp01((T - tLeap) / (tLand - tLeap));
      st.lion.show(T > tLeap && !fight).at(lerp(1.75, -0.1, lk), lerp(-7.4, -2.3, lk), Math.sin(lk * Math.PI) * 1.75 + lk * 0.1)
        .upd({ t: T, pose: 'leap', leapK: lk, face: 'roar', flip: true, seed: 2 }, cam);
      st.ex.mesh.position.set(0.55, 1.95, -2.0); st.ex.update({ t: T, type: '!', k: popK(T, tLeap + 0.04, 0.4) }, cam);
      st.brawl.mesh.position.set(-0.15, 1.12, -2.1); st.brawl.update({ t: T, k: clamp01((T - tLand + 0.03) / 1.6) }, cam);
    },
  }));

  // 4 DAWN: the farmer finds the empty bell. Now it's personal.
  shots.push(shot('dawn', {
    env: ok('dawn'), light: LT.dawn, focus: [1.4, 0, 7], shadow: 10, look: { ...DAWN, focus: 2.6, aperture: 26 },
    setup(ctx) { return { f: ctx.actor('farmer', {}, [1.4, 0, 6.9]), an: emo(ctx, 0.36) }; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tFought = wd(4, 2);
      camKeys(cam, T, [[a, [1.78, 1.0, 9.6], [1.38, 1.5, 6.9], 40], [b, [1.74, 1.02, 9.25], [1.38, 1.52, 6.9], 38]]);
      const mad = T > tFought - 0.05;
      st.f.update({ t: T, seed: 3, expr: mad ? 'angry' : 'sad', look: mad ? 0 : 0.4, lookY: mad ? 0 : 0.4, stretch: bump(T, tFought + 0.05, 0.08) * 0.08,
        armR: { to: [0.62, mad ? -2.78 : -2.25], stiff: 18 }, armL: mad ? { to: [-0.62, -2.7], stiff: 26 } : { to: [-0.5, -1.6] },
        props: [mad ? { type: 'fist' } : null, { type: 'bell', swing: mad ? 0.6 + Math.sin(T * 18) * 0.5 : 0.25 }] }, cam);
      st.an.mesh.position.set(1.95, 2.15, 6.95); st.an.update({ t: T, type: 'anger', k: popK(T, tFought + 0.05, 1) }, cam);
    },
  }));

  // 5 SHOOT: BANG into the acacia. Birds burst out, the lion by the kraal jumps and bolts.
  const SHX = -3.4, SHZ = 11.6;
  shots.push(shot('shoot', {
    env: ok('dawn'), light: LT.dawn, focus: [SHX, 0, SHZ], shadow: 22, look: { ...DAWN, focus: 3.7, aperture: 14 }, crush: false,
    setup(ctx) {
      const st = { f: ctx.actor('farmer', { wide: 1.8 }, [SHX, 0, SHZ]) };
      st.birds = F.birdsCard(12, 9, 16, 8); ctx.add(st.birds.mesh);
      st.lion = lion(ctx, 2.6);
      st.dust = dust(ctx, 1.1);
      return st;
    },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tBang = wd(4, 5);
      const [sx, sy] = shake(T, tBang, 0.07, 0.35);
      camKeys(cam, T, [[a, [-4.9 + sx, 1.0 + sy, 14.9], [0.8, 0.95, 5], 48], [b, [-4.82 + sx, 1.0 + sy, 14.75], [0.8, 0.95, 5], 47]]);
      const fl = T > tBang ? Math.max(0, 1 - (T - tBang) / 0.12) : 0, kick = bump(T, tBang + 0.03, 0.06);
      st.f.update({ t: T, seed: 3, expr: 'angry', look: 0.6, lookY: -0.2, stretch: -kick * 0.06, lean: -kick * 0.05,
        armR: { to: [0.3, -2.2 - kick * 0.12], stiff: 30 }, armL: { to: [0.75, -2.3 - kick * 0.18], stiff: 30 },
        props: [null, { type: 'rifle', angle: 1.3 - kick * 0.3, flash: fl }] }, cam);
      st.birds.mesh.position.set(12, 10.7, -7.5); st.birds.update({ t: T, k: clamp01((T - tBang - 0.05) / 0.9) }, cam);
      // the shot kicks up dirt by her paws: she leaps a metre and bolts off to the right
      const go = T > tBang + 0.18, run = clamp01((T - tBang - 0.18) / 0.55), r2 = run * run;
      const lx = lerp(-0.4, 4.6, r2), lz = lerp(8.6, 6.6, r2), hop = bump(T, tBang + 0.09, 0.09) * 0.8;
      st.lion.at(lx, lz, gy(lx, lz) + hop).upd({ t: T, pose: go ? 'run' : (T > tBang + 0.03 ? 'leap' : 'stalk'), leapK: 0.5, face: T > tBang + 0.03 ? 'scared' : 'sly', seed: 6, flip: false }, cam);
      st.dust.mesh.position.set(0.05, 0.42, 8.75); st.dust.update({ k: clamp01((T - tBang - 0.02) / 0.7) }, cam);
    },
    overlay(o, W, H, lt, ctx, st, T) { const tBang = wd(4, 5); F.flash(o, W, H, T > tBang ? 0.7 * Math.max(0, 1 - (T - tBang) / 0.1) : 0); },
  }));

  // 6 POISON: low angle, green poison glugs over a piece of meat
  shots.push(shot('poison', {
    env: ok('dusk'), light: LT.dusk, focus: [-15.4, 0, 20], shadow: 10, look: { ...DUSK, focus: 2.4, aperture: 22, saturation: 1.18 },
    setup(ctx) {
      const st = { f: ctx.actor('farmer', {}, [-15.45, gy(-15.45, 19.6), 19.6]) };
      tintActor(st.f, DUSK_TINT);
      st.meat = R.meat(); st.meat.position.set(-15.25, gy(-15.25, 20.35) + 0.02, 20.35); ctx.add(st.meat);
      st.glow = P.glowSprite('#9dff5a', 1.1, 0); st.glow.position.set(-15.25, gy(-15.25, 20.35) + 0.2, 20.36); ctx.add(st.glow);
      st.bub = [0, 1, 2].map(() => spark(ctx, 0.14));
      return st;
    },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tPois = wd(4, 9);
      camKeys(cam, T, [[a, [-15.0, 0.32, 22.3], [-15.4, 0.95, 19.6], 46], [b, [-15.05, 0.3, 22.0], [-15.4, 1.0, 19.6], 44]]);
      const pour = ramp(T, tPois - 0.15, 0.25);
      st.f.update({ t: T, seed: 3, expr: 'angry', lookY: 0.5, look: 0.2, armR: { to: [0.62, -1.85], stiff: 22 }, armL: { to: [-0.5, -1.55] },
        props: [null, { type: 'bottle', pour, angle: 0.1 }] }, cam);
      const g = ramp(T, tPois + 0.15, 0.4);
      st.glow.material.opacity = g * (0.75 + 0.15 * Math.sin(T * 9));
      st.bub.forEach((s, i) => { const u = ((T * 0.9 + i * 0.33) % 1); s.mesh.position.set(-15.25 + (i - 1) * 0.12, gy(-15.25, 20.35) + 0.15 + u * 0.6, 20.36); s.update({ k: g * Math.sin(u * Math.PI), rot: T * 2 + i, color: '#b8ff7a' }, cam); });
    },
  }));

  // 7 VANISH: a pride on the ridge at sunset; they poof away from the ends inward until only a cub is left
  shots.push(shot('vanish', {
    env: ok('dusk'), light: LT.dusk, focus: [-86, 5, 10], shadow: 40, look: { ...DUSK, focus: 26, aperture: 6, maxCoc: 8 },
    setup(ctx) {
      const st = { lions: [], poofs: [] };
      const spec = [[-86.0, 7.2, 2.6, true, false, 1], [-85.3, 8.6, 2.4, false, true, 2], [-84.4, 10.0, 1.4, false, false, 5], [-85.6, 11.4, 2.4, false, false, 3], [-86.5, 12.8, 2.5, true, true, 4]];
      for (const [x, z, w, male, flip, seed] of spec) {
        const l = lion(ctx, w * 1.1).tint('#4a2c48'); l.spec = { x, z, male, flip, seed, cub: w < 2 }; l.card.mat.transparent = true; st.lions.push(l);
        st.poofs.push(dust(ctx, 2.2, '#c8a0b0'));
      }
      return st;
    },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera;
      camKeys(cam, T, [[a, [-60, 2.1, 10], [-86, 5.75, 10], 25], [b, [-60.3, 2.1, 10], [-86, 5.75, 10], 23.5]]);
      const order = [0, 4, 1, 3], when = [wd(5, 2) - 0.05, wd(5, 3), wd(5, 4) - 0.02, wd(5, 5) + 0.12], last = when[3];
      st.lions.forEach((l, i) => {
        const s = l.spec, y = gy(s.x, s.z), k = order.indexOf(i), g = k < 0 ? Infinity : when[k];
        const fade = 1 - clamp01((T - g) / 0.2);
        l.card.mat.opacity = fade; l.show(fade > 0.01);
        const lonely = s.cub && T > last + 0.15;
        l.at(s.x, s.z, y).upd({ t: T, seed: s.seed, male: s.male, cub: s.cub, pose: s.cub ? (T > last + 0.35 ? 'sit' : 'stand') : 'stand',
          face: lonely ? 'sad' : 'neutral', flip: s.cub ? (T > when[1] + 0.1 && T < last + 0.3 ? !s.flip : s.flip) : s.flip }, cam);
        if (k >= 0) { st.poofs[i].mesh.position.set(s.x + 0.5, y + 1.15, s.z); st.poofs[i].update({ k: clamp01((T - g + 0.05) / 0.7) }, cam); }
      });
    },
  }));

  // 8 NEIL: the biologist at his research camp
  shots.push(shot('neil', {
    env: ok('gold'), light: LT.gold, focus: [16, 0, 6], shadow: 14, look: { ...GOLD, focus: 5.0, aperture: 18 },
    setup(ctx) {
      const st = { n: ctx.actor('neil', {}, [16.3, 0, 6.6]), aide: ctx.actor('aide', {}, [21.0, 0, 3.0]) };
      return st;
    },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tNeil = wd(6, 4);
      camKeys(cam, T, [[a, [13.3, 1.45, 10.7], [16.4, 1.2, 6.6], 40], [b, [13.75, 1.45, 10.2], [16.4, 1.22, 6.6], 37]]);
      const up = T > tNeil - 0.1;
      st.n.update({ t: T, seed: 1, expr: up ? 'happy' : 'thinking', look: up ? 0 : -0.3, lookY: up ? 0 : 0.5,
        armL: { to: [-0.32, -2.0], stiff: 20 }, armR: up ? { to: [0.6, -2.9 + Math.sin(T * 14) * 0.08], stiff: 24 } : brushAt(T, 0.1, -2.05, 0.6),
        props: [{ type: 'notebook', angle: 0.15 }, { type: 'pencil', angle: up ? -0.2 : -0.8 }] }, cam);
      st.aide.set(21.0 - t * 0.45, 0, 3.0); st.aide.update({ t: T, seed: 6, walk: walkPh(T, 0.6), expr: 'neutral', flip: true, props: [null, { type: 'can', paint: '#3f63a8' }] }, cam);
    },
    overlay(o, W, H, lt, ctx, st, T) { F.tag(o, W, H, 'NEIL JORDAN', 'biologist', springIn(T, wd(6, 4) - 0.1, 0.4, 0.25), 0.16, '#3f63a8'); },
  }));

  // 9 NOTICED: binoculars up... something strange out there
  shots.push(shot('noticed', {
    env: ok('gold'), light: LT.gold, focus: [16, 0, 6], shadow: 12, look: { ...GOLD, focus: 2.2, aperture: 24 },
    setup(ctx) { return { n: ctx.actor('neil', {}, [16.3, 0, 6.6]), q: emo(ctx, 0.3) }; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tNot = wd(6, 6), tStrange = wd(6, 8);
      camKeys(cam, T, [[a, [15.85, 1.45, 8.85], [16.3, 1.3, 6.6], 40], [b, [15.95, 1.45, 8.45], [16.3, 1.31, 6.6], 36]]);
      const up = ramp(T, a + 0.05, 0.22), lower = ramp(T, tStrange - 0.25, 0.25);
      const hy = lerp(-2.0, -2.86, up) + lower * 0.32;
      st.n.update({ t: T, seed: 1, expr: lower > 0.5 ? 'thinking' : 'determined', look: 0.15, brow: lower > 0.5 ? 'raised' : undefined,
        armL: { to: [-0.24, hy], stiff: 24 }, armR: { to: [0.24, hy], stiff: 24 },
        props: [null, up > 0.3 ? { type: 'binoculars', dy: -0.04 } : null] }, cam);
      st.q.mesh.position.set(16.62, 2.05, 6.65); st.q.update({ t: T, type: '?', k: popK(T, tStrange, 1.2) }, cam);
    },
  }));

  // 10 BINOCULAR POV: a lioness creeping... pan across... to a grazing impala
  shots.push(shot('bino', {
    env: ok('gold'), light: LT.gold, focus: [ST.x, 0, ST.z], shadow: 12, look: { ...GOLD, focus: 30, aperture: 6, maxCoc: 8, noCamLife: true },
    setup(ctx) { return { lion: lion(ctx, 2.4), imp: impala(ctx, 1.8) }; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, sw = Math.sin(T * 1.7) * 0.05 + Math.sin(T * 3.1) * 0.025, tPan = wd(7, 4) - 0.1, tImp = wd(7, 6);
      const P0 = [ST.x - 0.5, 1.6, ST.z + 30], lk = (x, y) => [ST.x + x + sw, y + sw * 0.4, ST.z];
      camKeys(cam, T, [[a, P0, lk(-1.9, 0.15), 12], [tPan, P0, lk(-1.55, 0.15), 12], [tImp, P0, lk(1.9, 0.25), 12], [b, P0, lk(2.05, 0.25), 11.5]]);
      st.lion.at(ST.x - 2.5 + t * 0.4, ST.z + 0.6).upd({ t: T, pose: 'stalk', face: 'sly', seed: 2 }, cam);
      st.imp.at(ST.x + 2.0, ST.z - 0.4).upd({ t: T, pose: 'graze', seed: 3, male: false }, cam);
    },
    overlay(o, W, H, lt) { F.binoMask(o, W, H, 1, Math.sin(lt * 1.3) * W * 0.004, Math.cos(lt * 1.1) * H * 0.003); },
  }));

  // 11 TURN: low behind the lioness. Out in the grass, the impala lifts its head... and turns around.
  shots.push(shot('turn', {
    env: ok('gold'), light: LT.gold, focus: [ST.x, 0, ST.z], shadow: 10, look: { ...GOLD, focus: 7.0, aperture: 18 },
    setup(ctx) { return { lion: lion(ctx, 2.5), imp: impala(ctx, 1.8) }; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tTurn = wd(8, 3), tAround = wd(8, 4);
      camKeys(cam, T, [[a, [ST.x - 0.9, 0.55, ST.z + 4.6], [ST.x + 1.2, 0.66, ST.z - 1.0], 38], [b, [ST.x - 0.75, 0.58, ST.z + 4.25], [ST.x + 1.35, 0.7, ST.z - 1.0], 34]]);
      const step = Math.min(T, tTurn) - a;
      st.lion.at(ST.x - 1.12 + step * 0.16, ST.z + 1.4).upd({ t: T, seed: 2, pose: T < tTurn ? 'stalk' : 'freeze', pawLift: ramp(T, tTurn, 0.2),
        face: T < tAround + 0.2 ? 'sly' : 'busted', phase: T * 6 }, cam);
      const up = ramp(T, tTurn - 0.05, 0.25), lk = ramp(T, tAround, 0.4);
      st.imp.at(ST.x + 2.0, ST.z - 2.8).upd({ t: T, pose: up > 0.5 ? 'alert' : 'graze', look: lk, face: 'stare', seed: 3, male: false }, cam);
    },
  }));

  // 11b STARE: crash zoom into the impala's flat stare
  shots.push(shot('stare', {
    env: ok('gold'), light: LT.gold, focus: [ST.x + 2, 1, ST.z - 2.8], shadow: 10, look: { ...GOLD, focus: 2.9, aperture: 24, noCamLife: true },
    setup(ctx) { return { imp: impala(ctx, 1.8) }; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tRight = wd(8, 7);
      const Pc = [ST.x + 1.15, 1.2, ST.z - 0.2], Lc = [ST.x + 2.55, 1.23, ST.z - 2.8];
      camKeys(cam, T, [[a, Pc, Lc, 25], [tRight - 0.02, Pc, Lc, 23.5], [tRight + 0.1, Pc, [Lc[0], Lc[1] + 0.03, Lc[2]], 17], [b, Pc, [Lc[0], Lc[1] + 0.03, Lc[2]], 16.4]]);
      st.imp.at(ST.x + 2.0, ST.z - 2.8).upd({ t: T, pose: 'alert', look: 1, face: 'stare', seed: 3, male: false }, cam);
    },
  }));

  // 12 BUSTED: the lioness freezes mid-step... sweats... then strolls off whistling as if nothing happened
  shots.push(shot('busted', {
    env: ok('gold'), light: LT.gold, focus: [ST.x, 0, ST.z], shadow: 10, look: { ...GOLD, focus: 3.7, aperture: 20 },
    setup(ctx) { return { lion: lion(ctx, 2.5), sw: emo(ctx, 0.34) }; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tJust = wd(9, 3), tGave = wd(9, 4);
      camKeys(cam, T, [[a, [ST.x + 0.85, 0.8, ST.z + 4.6], [ST.x + 1.05, 0.58, ST.z + 0.9], 36], [tGave, [ST.x + 0.85, 0.8, ST.z + 4.35], [ST.x + 1.05, 0.58, ST.z + 0.9], 34],
        [b, [ST.x + 0.75, 0.8, ST.z + 4.5], [ST.x + 0.85, 0.58, ST.z + 0.9], 37]]);
      const go = T > tGave + 0.12, wk = Math.max(0, T - tGave - 0.12);
      st.lion.at(ST.x + 0.3 - wk * 1.1, ST.z + 0.9).upd({ t: T, seed: 2, pose: go ? 'walk' : (T > tGave ? 'stand' : 'freeze'), pawLift: 1, flip: go,
        face: go ? 'whistle' : (T > tJust ? 'embarrassed' : 'busted') }, cam);
      st.sw.mesh.position.set(ST.x + 1.36, 0.74, ST.z + 1.0); st.sw.update({ t: T, type: 'sweat', k: popK(T, a + 0.12, tGave - a - 0.2) }, cam);
    },
  }));

  // 13 AMBUSH: tracking a lioness tiptoeing through the grass
  shots.push(shot('ambush', {
    env: ok('gold'), light: LT.gold, focus: [ST.x, 0, ST.z], shadow: 12, look: { ...GOLD, focus: 3.6, aperture: 22 },
    setup(ctx) {
      const st = { lion: lion(ctx, 2.5), grass: [] };
      for (let i = 0; i < 6; i++) { const g = F.grassWall(3.2, 0.55, 20 + i, i % 2 ? 'gold' : 'dry'); g.position.set(ST.x - 7 + i * 2.6, gy(ST.x, ST.z), ST.z + 1.7 + (i % 2) * 0.2); ctx.add(g); st.grass.push(g); }
      return st;
    },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tSur = wd(11, 2);
      const lx = ST.x - 4.2 + Math.min(T - a, tSur - a) * 0.75, hx = lx + 1.0;
      camKeys(cam, T, [[a, [hx - 0.5, 0.8, ST.z + 4.0], [hx - 0.2, 0.58, ST.z + 0.3], 36], [b, [hx - 0.45, 0.76, ST.z + 3.6], [hx - 0.2, 0.56, ST.z + 0.3], 33]], smooth);
      const low = ramp(T, tSur - 0.1, 0.25);
      st.lion.at(lx, ST.z + 0.3).upd({ t: T, seed: 2, pose: low > 0.5 ? 'stalk' : 'sneak', crouch: lerp(0.5, 1.15, low), face: 'sly', phase: T < tSur ? T * 7 : tSur * 7 + Math.sin(T * 14) * 0.3 }, cam);
      for (const g of st.grass) g.lookAt(cam.position.x, g.position.y, cam.position.z);
    },
  }));

  // 14 SPOTTED: she peeks through the grass... straight into our spotlight. Busted. She quits.
  shots.push(shot('spotted', {
    env: ok('gold'), light: LT.gold, focus: [ST.x, 0, ST.z], shadow: 10, look: { ...GOLD, focus: 2.6, aperture: 26 },
    setup(ctx) {
      const st = { face: lionFace(ctx, 1.25), ex: emo(ctx, 0.4), sw: emo(ctx, 0.3) };
      st.g1 = F.grassWall(3.0, 0.85, 31, 'gold'); st.g1.position.set(ST.x + 1, gy(ST.x, ST.z), ST.z + 0.95); ctx.add(st.g1);
      st.g2 = F.grassWall(4.0, 1.3, 33, 'dry'); st.g2.position.set(ST.x + 1, gy(ST.x, ST.z), ST.z - 0.6); ctx.add(st.g2);
      return st;
    },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tSpot = wd(11, 6), tUs = wd(11, 8), tQuit = wd(11, 9);
      camKeys(cam, T, [[a, [ST.x + 1, 0.95, ST.z + 3.4], [ST.x + 1, 0.82, ST.z + 0.3], 32], [tSpot, [ST.x + 1, 0.95, ST.z + 3.1], [ST.x + 1, 0.82, ST.z + 0.3], 30],
        [tSpot + 0.15, [ST.x + 1, 0.95, ST.z + 2.6], [ST.x + 1, 0.86, ST.z + 0.3], 28], [b, [ST.x + 1, 0.95, ST.z + 2.55], [ST.x + 1, 0.86, ST.z + 0.3], 28]]);
      const rise = ramp(T, a, 0.35), sink = ramp(T, tQuit, 0.3);
      st.face.mesh.position.set(ST.x + 1 + Math.sin(T * 1.3) * 0.02, lerp(0.35, 0.82, rise) - sink * 1.1, ST.z + 0.3);
      st.face.update({ t: T, face: T < tSpot ? 'sly' : T < tUs ? 'busted' : 'embarrassed', seed: 2, look: T < tSpot ? 0.4 * Math.sin(T * 2) : 0 }, cam);
      st.ex.mesh.position.set(ST.x + 1.55, 1.55 - sink, ST.z + 0.35); st.ex.update({ t: T, type: '!', k: popK(T, tSpot + 0.02, 0.6) }, cam);
      st.sw.mesh.position.set(ST.x + 1.42, 1.15 - sink, ST.z + 0.4); st.sw.update({ t: T, type: 'sweat', k: popK(T, tSpot + 0.3, 0.9) }, cam);
      for (const g of [st.g1, st.g2]) g.lookAt(cam.position.x, g.position.y, cam.position.z);
    },
    overlay(o, W, H, lt, ctx, st, T) { const tSpot = wd(11, 6); F.spotlight(o, W, H, 0.5, 0.38, 0.3, ramp(T, tSpot, 0.08) * (1 - ramp(T, wd(11, 9), 0.25))); },
  }));

  // 15 IDEA: night, campfire. Neil sketches... what if the cow could look back? The page fills the screen.
  const NX = 11.0, NZ = 6.4;
  shots.push(shot('idea', {
    env: ok('night'), light: LT.night, focus: [NX, 0, NZ], shadow: 10, look: { ...NIGHT, focus: 4.6, aperture: 20, exposure: 1.22 },
    setup(ctx) { return { n: tintActor(ctx.actor('neil', {}, [NX, 0, NZ]), FIRE_TINT), idea: emo(ctx, 0.4) }; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tLook = wd(12, 6);
      camKeys(cam, T, [[a, [11.85, 1.25, 10.9], [11.05, 1.12, 6.3], 40], [b, [11.7, 1.25, 9.9], [11.05, 1.16, 6.3], 38]]);
      const happy = T > tLook - 0.05;
      st.n.update({ t: T, seed: 1, expr: happy ? 'happy' : 'thinking', lookY: happy ? 0 : 0.45, look: happy ? 0.1 : -0.25,
        armL: { to: [-0.3, -1.95], stiff: 22 }, armR: happy ? { to: [0.55, -2.75], stiff: 22 } : brushAt(T, -0.05, -2.0, 0.8),
        props: [{ type: 'notebook', angle: 0.15 }, { type: 'pencil', angle: happy ? -0.2 : -0.8 }] }, cam);
      st.idea.mesh.position.set(NX + 0.08, 1.98, NZ); st.idea.update({ t: T, type: 'idea', k: popK(T, tLook - 0.1, 1.2) }, cam);
    },
    overlay(o, W, H, lt, ctx, st, T) { const t0 = wd(12, 7) - 0.05; F.sketchInsert(o, W, H, ramp(T, t0, 0.35), kf(T, [[t0 + 0.15, 0.05], [wd(12, 10), 0.75], [wd(12, 10) + 0.4, 1]])); },
  }));

  // 16 TEST: four years, fourteen herds: cows in painted rows file out past the crew
  shots.push(shot('test', {
    env: ok('day'), light: LT.day, focus: [0, 0, 9], shadow: 26, look: { ...DAY, focus: 10, aperture: 10 },
    setup(ctx) {
      const st = { cows: [], back: [] };
      for (let i = 0; i < 7; i++) st.cows.push(cow(ctx, 2.4));
      for (let i = 0; i < 6; i++) st.back.push(cow(ctx, 2.4));
      st.n = ctx.actor('neil', {}, [-1.25, 0, 9.4]); st.aide = ctx.actor('aide', {}, [1.35, 0, 9.0]);
      return st;
    },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera;
      camKeys(cam, T, [[a, [6.5, 2.4, 19.5], [0.5, 1.0, 9.5], 46], [b, [8.5, 6.2, 23.5], [0.2, 0.6, 7.0], 46]], smoother);
      const marks = ['eyes', 'cross', 'eyes', 'none', 'eyes', 'cross', 'none'], coats = ['tan', 'white', 'black', 'red', 'choc', 'white', 'brindle'];
      st.cows.forEach((c, i) => { const x = -9 + i * 3.1 + t * 1.3; c.at(x, 13.2 + (i % 2) * 0.5).upd({ t: T + i, coat: coats[i], marks: marks[i], seed: i + 11, pose: 'walk', phase: T * 6.5 + i * 1.7 }, cam); });
      st.back.forEach((c, i) => { const x = -4 + i * 1.8; c.at(x, -1 + (i % 3) * 1.2).upd({ t: T + i * 2, coat: coats[(i + 3) % 7], marks: marks[(i + 2) % 7], seed: i + 21, pose: i % 2 ? 'graze' : 'stand', headDown: i % 2, flip: i % 3 === 0 }, cam); });
      st.n.update({ t: T, seed: 1, expr: 'happy', armL: { to: [-0.5, -2.3 + Math.sin(T * 6) * 0.1] }, props: [{ type: 'brush', angle: -0.5, paint: '#fbf8ef' }, null] }, cam);
      st.aide.update({ t: T, seed: 6, expr: 'happy', armR: { to: [0.5, -2.2 + Math.cos(T * 6) * 0.1] }, props: [null, { type: 'brush', angle: 0.5, paint: '#1d1626' }] }, cam);
    },
    overlay(o, W, H, lt, ctx, st, T) {
      F.tag(o, W, H, '4 YEARS', null, springIn(T, wd(13, 4) - 0.08, 0.4, 0.25), 0.14);
      F.tag(o, W, H, '14 HERDS', null, springIn(T, wd(13, 7) - 0.08, 0.4, 0.25), 0.27, '#3f63a8');
    },
  }));

  // 17–20 THE LINE-UP: eyes / cross / nothing, seen from behind
  const LINE = [[-1.75, 'tan', 'eyes'], [0, 'red', 'cross'], [1.75, 'white', 'none']];
  const lineup = (ctx) => LINE.map(([x]) => rear(ctx, 1.6).at(x, 9.8));
  const lineCam = (cam, T, keys) => camKeys(cam, T, keys);
  shots.push(shot('eyesCow', {
    env: ok('day'), light: LT.day, focus: [0, 0, 9.8], shadow: 9, look: { ...DAY, focus: 5.9, aperture: 20 }, crush: false,
    setup(ctx) { return { r: lineup(ctx), sp: [0, 1, 2].map(() => spark(ctx, 0.2)) }; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera;
      lineCam(cam, T, [[a, [-1.6, 1.15, 16.0], [-1.72, 0.82, 9.8], 34], [b, [-1.58, 1.15, 15.6], [-1.7, 0.82, 9.8], 33]]);
      st.r.forEach((r, i) => r.upd({ t: T + i, coat: LINE[i][1], marks: LINE[i][2], markK: 1, seed: 30 + i, look: i === 0 ? ramp(T, a + 0.2, 0.3) : 0, face: 'proud' }, cam));
      st.sp.forEach((s, i) => { s.mesh.position.set(-1.75 + (i - 1) * 0.32, 1.25 + (i % 2) * 0.22, 10.0); s.update({ k: popK(T, a + 0.15 + i * 0.1, 0.5), rot: T * 3 + i }, cam); });
    },
  }));
  shots.push(shot('crossCow', {
    env: ok('day'), light: LT.day, focus: [0, 0, 9.8], shadow: 9, look: { ...DAY, focus: 5.9, aperture: 20 }, crush: false,
    setup(ctx) { return { r: lineup(ctx), n: ctx.actor('neil', {}, [0.86, 0, 10.2]) }; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera;
      lineCam(cam, T, [[a, [-0.75, 1.15, 15.7], [-0.7, 0.85, 9.8], 34], [a + 0.45, [0.3, 1.15, 15.7], [0.3, 0.85, 9.8], 34], [b, [0.32, 1.15, 15.4], [0.3, 0.85, 9.8], 33]]);
      const mk = kf(T, [[a, 0.6], [b - 0.25, 1]]), painting = T < b - 0.2;
      st.r.forEach((r, i) => r.upd({ t: T + i, coat: LINE[i][1], marks: LINE[i][2], markK: i === 1 ? mk : 1, seed: 30 + i, look: i === 1 ? -ramp(T, a + 0.5, 0.3) : 0, face: i === 1 ? 'confused' : 'chew' }, cam));
      st.n.update({ t: T, seed: 1, expr: 'determined', look: -0.7, armL: painting ? brushAt(T, -0.84, -1.92) : { to: [-0.5, -1.7] }, armR: { to: [0.5, -1.45] },
        props: [{ type: 'brush', angle: -0.9, paint: '#1d1626' }, { type: 'can', paint: '#1d1626', label: '#3f63a8' }] }, cam);
    },
  }));
  shots.push(shot('check', {
    env: ok('day'), light: LT.day, focus: [0, 0, 9.8], shadow: 9, look: { ...DAY, focus: 4.7, aperture: 20 }, crush: false,
    setup(ctx) { return { r: lineup(ctx), n: ctx.actor('neil', {}, [0.78, 0, 10.45]), q: emo(ctx, 0.3), ok: emo(ctx, 0.3) }; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tCheck = wd(14, 11), tPaint = wd(14, 15);
      camKeys(cam, T, [[a, [0.45, 1.3, 15.2], [0.42, 1.0, 10.1], 34], [b, [0.48, 1.3, 14.8], [0.44, 1.02, 10.1], 32]]);
      st.r.forEach((r, i) => r.upd({ t: T + i, coat: LINE[i][1], marks: LINE[i][2], markK: 1, seed: 30 + i, look: i === 1 ? -1 : 0, face: i === 1 ? 'confused' : 'chew' }, cam));
      const tap = T > tCheck - 0.1 && T < tPaint + 0.3;
      st.n.update({ t: T, seed: 1, expr: T > tPaint ? 'smug' : 'thinking', look: 0,
        armR: { to: [0.4, -2.45], stiff: 22 }, armL: tap ? { to: [0.05, -2.55 + Math.abs(Math.sin(T * 10)) * 0.08], stiff: 30 } : { to: [-0.55, -1.7] },
        props: [{ type: 'brush', angle: tap ? 0.9 : -0.3, paint: '#1d1626' }, { type: 'can', paint: '#1d1626', label: '#3f63a8' }] }, cam);
      st.q.mesh.position.set(1.0, 1.98, 10.5); st.q.update({ t: T, type: '?', k: popK(T, tCheck, 0.9) }, cam);
      st.ok.mesh.position.set(1.0, 1.98, 10.5); st.ok.update({ t: T, type: '!', k: popK(T, tPaint, 0.8) }, cam);
    },
  }));
  shots.push(shot('plainCow', {
    env: ok('day'), light: LT.day, focus: [0, 0, 9.8], shadow: 9, look: { ...DAY, focus: 5.9, aperture: 20 }, crush: false,
    setup(ctx) { return { r: lineup(ctx), dots: emo(ctx, 0.3) }; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tNothing = wd(14, 20);
      lineCam(cam, T, [[a, [0.95, 1.15, 15.7], [0.9, 0.85, 9.8], 34], [a + 0.4, [1.85, 1.15, 15.7], [1.75, 0.85, 9.8], 34], [b, [1.87, 1.15, 15.4], [1.75, 0.85, 9.8], 33]]);
      const lk = T < tNothing ? ramp(T, a + 0.35, 0.3) : 1 - 2 * ramp(T, tNothing + 0.05, 0.35);
      st.r.forEach((r, i) => r.upd({ t: T + i, coat: LINE[i][1], marks: LINE[i][2], markK: 1, seed: 30 + i, look: i === 2 ? lk : 0, face: i === 2 ? (T > tNothing ? 'confused' : 'chew') : 'chew', tail: i === 2 ? 1.8 : 1 }, cam));
      st.dots.mesh.position.set(2.15, 1.95, 9.9); st.dots.update({ t: T, type: '?', k: popK(T, tNothing + 0.1, 0.9) }, cam);
    },
  }));

  // 21–22 THE RESULTS on the whiteboard at camp
  const BX = E.CAMP.easel[0], BZ = E.CAMP.easel[2];
  const boardSetup = ctx => {
    const st = {};
    const ez = R.easel(); ez.position.set(BX, 0, BZ); ctx.add(ez);
    st.board = F.boardCard(1.3, 1.72, (c, W, H, s) => {
      c.textAlign = 'center'; c.textBaseline = 'middle';
      c.fillStyle = '#c0302f'; c.font = `700 ${Math.round(W * 0.11)}px Fredoka`; c.fillText('KILLED BY LIONS', W / 2, H * 0.09);
      const cols = [['none', 0.2], ['cross', 0.5], ['eyes', 0.8]];
      for (const [m, fx] of cols) F.cowIcon(c, W * fx, H * 0.24, W * 0.1, m);
      c.strokeStyle = '#2a2a3a'; c.lineWidth = W * 0.008; c.beginPath(); c.moveTo(W * 0.06, H * 0.36); c.lineTo(W * 0.94, H * 0.36); c.stroke();
      const tally = (n, fx, y0) => { c.strokeStyle = '#2a2a3a'; c.lineWidth = W * 0.011; c.lineCap = 'round';
        for (let i = 0; i < n; i++) { const g = Math.floor(i / 5), k = i % 5, x = W * (fx - 0.09) + k * W * 0.032, y = H * (y0 + g * 0.075);
          if (k < 4) { c.beginPath(); c.moveTo(x, y - H * 0.028); c.lineTo(x, y + H * 0.028); c.stroke(); } else { c.beginPath(); c.moveTo(x - W * 0.135, y + H * 0.02); c.lineTo(x + W * 0.01, y - H * 0.02); c.stroke(); } } };
      tally(s.n1 || 0, 0.2, 0.43); tally(s.n2 || 0, 0.5, 0.43);
      const num = (txt, fx, k, col) => { if (k <= 0.01) return; c.save(); c.translate(W * fx, H * 0.74); c.scale(k, k); c.font = `700 ${Math.round(W * 0.15)}px Fredoka`; c.fillStyle = col; c.fillText(txt, 0, 0); c.restore(); };
      num('15', 0.2, s.k1 || 0, '#c0302f'); num('4', 0.5, s.k2 || 0, '#c0302f');
      if ((s.k3 || 0) > 0.01) { c.save(); c.translate(W * 0.8, H * 0.66); const k = s.k3; c.scale(k, k); c.rotate(-0.08);
        c.font = `700 ${Math.round(W * 0.34)}px Fredoka`; c.lineWidth = W * 0.03; c.strokeStyle = '#3a2342'; c.strokeText('0', 0, 0); c.fillStyle = '#f2b52a'; c.fillText('0', 0, 0); c.restore(); }
      else if (s.q3) { c.font = `700 ${Math.round(W * 0.12)}px Fredoka`; c.fillStyle = 'rgba(42,42,58,0.35)'; c.fillText('?', W * 0.8, H * 0.6); }
    });
    st.board.mesh.position.set(BX, 0.72 + 0.86, BZ + 0.08); st.board.mat.depthWrite = true; ctx.add(st.board.mesh);
    st.n = ctx.actor('neil', {}, [BX + 0.95, 0, BZ + 0.4]);
    return st;
  };
  shots.push(shot('tally', {
    env: ok('day'), light: LT.day, focus: [BX, 0, BZ], shadow: 8, look: { ...DAY, focus: 3.3, aperture: 20 },
    setup: boardSetup,
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, t15 = wd(15, 0), t4 = wd(15, 5);
      camKeys(cam, T, [[a, [BX + 0.4, 1.45, BZ + 4.5], [BX + 0.35, 1.38, BZ], 47], [b, [BX + 0.38, 1.45, BZ + 4.2], [BX + 0.33, 1.4, BZ], 46]]);
      const n1 = Math.round(clamp01((T - t15) / 0.75) * 15), n2 = Math.round(clamp01((T - t4) / 0.3) * 4);
      st.board.update({ n1, n2, k1: springIn(T, t15 + 0.75, 0.3, 0.2), k2: springIn(T, t4 + 0.3, 0.3, 0.2), q3: T > t4 + 0.4 }, cam, false);
      const pt = T > t4 - 0.1 ? 1 : 0;
      st.n.update({ t: T, seed: 1, expr: T > t4 ? 'thinking' : 'determined', look: -0.8, brow: T > t4 + 0.3 ? 'raised' : undefined,
        armL: { to: [-0.95 + pt * 0.12, -2.35 + pt * 0.12 + bump(T, t15 + 0.1, 0.1) * 0.1 + bump(T, t4 + 0.05, 0.1) * 0.1], stiff: 22 }, props: [{ type: 'marker', angle: -1.0 }, null] }, cam);
    },
  }));
  shots.push(shot('zero', {
    env: ok('day'), light: LT.day, focus: [BX, 0, BZ], shadow: 8, look: { ...DAY, focus: 2.1, aperture: 22 },
    setup(ctx) { const st = boardSetup(ctx); st.sp = [0, 1, 2, 3, 4].map(() => spark(ctx, 0.22)); return st; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tZero = wd(16, 2);
      const [sx, sy] = shake(T, tZero + 0.05, 0.02, 0.3);
      camKeys(cam, T, [[a, [BX + 0.3 + sx, 1.45 + sy, BZ + 3.2], [BX + 0.25, 1.32, BZ], 40], [tZero, [BX + 0.4 + sx, 1.32 + sy, BZ + 2.0], [BX + 0.39, 1.24, BZ], 36], [b, [BX + 0.4 + sx, 1.32 + sy, BZ + 1.9], [BX + 0.39, 1.24, BZ], 36]]);
      const k3 = springIn(T, tZero, 0.32, 0.3);
      st.board.update({ n1: 15, n2: 4, k1: 1, k2: 1, k3, q3: true }, cam, false);
      st.n.update({ t: T, seed: 1, expr: T > tZero ? 'proud' : 'thinking', look: -0.6,
        armL: T < tZero ? { to: [-1.0, -2.1 + Math.abs(Math.sin(T * 8)) * 0.06], stiff: 26 } : { to: [-0.55, -1.7] },
        armR: T > tZero + 0.1 ? { to: [0.5, -3.0], stiff: 26 } : { to: [0.5, -1.5] }, props: [{ type: 'marker', angle: -1.1 }, T > tZero + 0.1 ? { type: 'fist' } : null] }, cam);
      st.sp.forEach((s, i) => { const ang = i / 5 * Math.PI * 2; s.mesh.position.set(BX + 0.39 + Math.cos(ang) * 0.3, 1.72 + Math.sin(ang) * 0.32, BZ + 0.15); s.update({ k: popK(T, tZero + 0.05 + i * 0.04, 0.7), rot: T * 4 + i, color: '#ffe680' }, cam); });
    },
    overlay(o, W, H, lt, ctx, st, T) { const tZero = wd(16, 2); F.flash(o, W, H, T > tZero ? 0.45 * Math.max(0, 1 - (T - tZero) / 0.15) : 0, '255,240,190'); },
  }));

  // 23–24 SCARED OF A BUTT: night, a lioness stalks a painted cow... and loses her nerve
  shots.push(shot('butt1', {
    env: ok('night'), light: LT.night, focus: [-9, 0, 16], shadow: 12, look: { ...NIGHT, focus: 5.8, aperture: 18 },
    setup(ctx) { return { cow: rear(ctx, 1.6).tint(NIGHT_TINT), lion: lion(ctx, 2.5).tint(NIGHT_TINT) }; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tStop = b - 0.45;
      camKeys(cam, T, [[a, [-10.9, 0.95, 24.2], [-8.9, 0.8, 15.4], 38], [b, [-10.8, 0.95, 23.9], [-8.85, 0.8, 15.4], 37]]);
      const k = Math.min(T, tStop) - a;
      st.lion.at(-10.5 + k * 0.3, 18.6 - k * 0.15).upd({ t: T, seed: 2, pose: T < tStop ? 'stalk' : 'freeze', pawLift: ramp(T, tStop, 0.15), face: T < tStop ? 'hungry' : 'busted' }, cam);
      st.cow.at(-7.7, 15.2).upd({ t: T, coat: 'black', seed: 4, marks: 'eyes', markK: 1, face: 'chew' }, cam);
    },
  }));
  shots.push(shot('butt2', {
    env: ok('night'), light: LT.night, focus: [-9, 0, 17], shadow: 10, look: { ...NIGHT, focus: 2.4, aperture: 24 },
    setup(ctx) { const st = { face: lionFace(ctx, 1.25), sw: emo(ctx, 0.3), sw2: emo(ctx, 0.26) }; st.face.mat.color.set(NIGHT_TINT); return st; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tButt = wd(17, 9);
      camKeys(cam, T, [[a, [-9.0, 0.95, 19.4], [-9.0, 0.88, 17.0], 30], [tButt - 0.03, [-9.0, 0.95, 19.35], [-9.0, 0.88, 17.0], 30],
        [tButt + 0.11, [-9.0, 0.94, 19.2], [-9.0, 0.87, 17.0], 25.5], [b, [-9.0, 0.94, 19.15], [-9.0, 0.87, 17.0], 25]]);
      const tremble = T < tButt ? Math.sin(T * 60) * 0.008 : Math.sin(T * 41) * 0.004, gulp = bump(T, tButt + 0.33, 0.06);
      st.face.mesh.position.set(-9.0 + tremble, 0.88, 17.0); st.face.mesh.scale.set(1 + gulp * 0.05, 1 - gulp * 0.07, 1);
      st.face.update({ t: T, face: T < tButt - 0.1 ? 'busted' : 'embarrassed', seed: 2 }, cam);
      st.sw.mesh.position.set(-8.79, 1.12, 17.12); st.sw.update({ t: T, type: 'sweat', k: popK(T, a + 0.1, 1.2) }, cam);
      st.sw2.mesh.position.set(-9.21, 1.06, 17.12); st.sw2.update({ t: T, type: 'sweat', k: popK(T, tButt + 0.31, 1.0) }, cam);
    },
  }));

  // 25 TWIST: the farmer who laughed, rifle on his shoulder. Push in.
  const FX = -3.0, FZ = -10.6;
  shots.push(shot('twist', {
    env: ok('day'), light: LT.day, focus: [FX, 0, FZ], shadow: 10, look: { ...DAY, focus: 3.6, aperture: 22 },
    setup(ctx) { return { f: ctx.actor('farmer', { wide: 1.3 }, [FX, 0, FZ]) }; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera;
      camKeys(cam, T, [[a, [FX + 0.25, 1.4, FZ + 3.9], [FX + 0.05, 1.2, FZ], 40], [b, [FX + 0.12, 1.4, FZ + 2.6], [FX + 0.05, 1.28, FZ], 34]], smooth);
      st.f.update({ t: T, seed: 3, expr: T > a + 0.5 ? 'thinking' : 'neutral', look: 0.3, lookY: 0.15,
        armR: { to: [0.52, -2.2], stiff: 20 }, props: [null, { type: 'rifle', angle: 0.4 }] }, cam);
    },
    overlay(o, W, H, lt) { F.bars(o, W, H, ramp(lt, 0, 0.35)); },
  }));

  // 26 RIFLE DOWN: one less reason. He leans the rifle on the wall and pats his painted cow.
  shots.push(shot('rifle', {
    env: ok('day'), light: LT.day, focus: [FX, 0, FZ], shadow: 10, look: { ...DAY, focus: 3.4, aperture: 20 },
    setup(ctx) {
      const st = { f: ctx.actor('farmer', { wide: 1.3 }, [FX, 0, FZ]), cow: rear(ctx, 1.6).at(FX + 1.0, FZ - 0.45), heart: emo(ctx, 0.34) };
      st.gun = F.rifleMesh(); st.gun.position.set(FX - 0.45, 0, FZ - 0.2); st.gun.rotation.z = 0.24; ctx.add(st.gun);
      st.post = P.box(0.14, 1.3, 0.14, P.lam('#7a5f48'), FX - 0.75, 0, FZ - 0.25); ctx.add(st.post);
      return st;
    },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tDown = a + 0.55, tPat = wd(19, 5);
      camKeys(cam, T, [[a, [FX - 0.3, 1.35, FZ + 4.2], [FX - 0.35, 1.15, FZ], 40], [tDown + 0.3, [FX - 0.25, 1.35, FZ + 4.2], [FX - 0.3, 1.15, FZ], 40], [b, [FX + 0.55, 1.3, FZ + 4.4], [FX + 0.5, 1.05, FZ], 40]]);
      const holding = T < tDown;
      st.gun.visible = !holding;
      const pat = T > tPat - 0.2;
      st.f.update({ t: T, seed: 3, expr: pat ? 'happy' : 'neutral', look: holding ? -0.5 : 0.5,
        armL: holding ? { to: [-0.85, -2.2], stiff: 18 } : { to: [-0.5, -1.6] },
        armR: pat ? { to: [0.95, -2.0 + Math.abs(Math.sin(T * 7)) * 0.12], stiff: 24 } : { to: [0.5, -1.55] },
        props: [holding ? { type: 'rifle', angle: 0.05 } : null, null] }, cam);
      st.cow.upd({ t: T, coat: 'tan', seed: 31, marks: 'eyes', markK: 1, look: -ramp(T, tPat, 0.3), face: pat ? 'happy' : 'chew' }, cam);
      st.heart.mesh.position.set(FX + 0.95, 1.95, FZ - 0.3); st.heart.update({ t: T, type: 'heart', k: popK(T, tPat + 0.35, 1.2) }, cam);
    },
  }));

  // 27 CUBS: mum dozing upright in the golden grass; in front, one cub pounces on the other
  shots.push(shot('cubs', {
    env: ok('gold'), light: LT.gold, focus: [-34.5, 0, -11.5], shadow: 10, look: { ...GOLD, focus: 4.6, aperture: 20 },
    setup(ctx) { return { mom: lion(ctx, 2.6), c1: lion(ctx, 1.25), c2: lion(ctx, 1.25), zz: emo(ctx, 0.3) }; },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, LX = -34.5, LZ = -11.5;
      camKeys(cam, T, [[a, [LX + 0.1, 0.95, LZ + 4.6], [LX, 0.55, LZ - 0.8], 40], [b, [LX + 0.1, 0.93, LZ + 4.25], [LX, 0.55, LZ - 0.8], 38]]);
      st.mom.at(LX - 0.3, LZ - 2.6).upd({ t: T, seed: 4, pose: 'sit', face: 'sleep' }, cam);
      st.zz.mesh.position.set(LX + 0.25, 1.85, LZ - 2.5); st.zz.update({ t: T, type: 'zzz', k: 1 }, cam);
      const u = clamp01((T - a - 0.15) / 0.45), arc = Math.sin(u * Math.PI);
      st.c1.at(LX - 0.5 + u * 0.55, LZ + 0.2, gy(LX, LZ) + arc * 0.32).upd({ t: T, seed: 7, cub: true, pose: u > 0 && u < 1 ? 'leap' : (u >= 1 ? 'stand' : 'stalk'), leapK: u, face: 'happy' }, cam);
      const hit = u >= 0.95;
      st.c2.at(LX + 0.55, LZ + 0.1, gy(LX, LZ) + bump(T, a + 0.62, 0.08) * 0.06).upd({ t: T + 1, seed: 8, cub: true, pose: hit ? 'lie' : 'sit', face: hit ? 'happy' : 'neutral', flip: true, squash: bump(T, a + 0.62, 0.08) * 0.15 }, cam);
    },
  }));

  // 28 FINAL: sunset team photo: the farmer, the painted cow and Neil. The cow peeks back and winks.
  shots.push(shot('final', {
    env: ok('dusk'), light: LT.dusk, focus: [-56, 0, 11.2], shadow: 12, look: { ...DUSK, focus: 7.1, aperture: 16 },
    setup(ctx) {
      const st = { cow: rear(ctx, 1.6).tint(DUSK_TINT).at(-56.0, 11.2) };
      st.f = tintActor(ctx.actor('farmer', {}, [-56.0, gy(-56.0, 12.3), 12.3]), DUSK_TINT);
      st.n = tintActor(ctx.actor('neil', {}, [-56.15, gy(-56.15, 10.0), 10.0]), DUSK_TINT);
      return st;
    },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tCows = wd(20, 5), tWink = tCows + 0.12;
      camKeys(cam, T, [[a, [-48.9, 1.3, 11.25], [-56, 0.86, 11.2], 42], [b, [-49.5, 1.28, 11.25], [-56, 0.88, 11.2], 40]]);
      st.cow.upd({ t: T, coat: 'black', seed: 4, marks: 'eyes', markK: 1, look: ramp(T, tCows - 0.35, 0.3), face: T > tWink ? 'wink' : 'chew' }, cam);
      st.f.update({ t: T, seed: 3, expr: 'happy', look: 0.5, armR: { to: [0.75, -2.1], stiff: 18 } }, cam);
      st.n.update({ t: T, seed: 1, expr: T > tWink ? 'laugh' : 'happy', look: -0.5, armL: { to: [-0.75, -2.1], stiff: 18 }, props: [{ type: 'brush', angle: -0.6, paint: '#fbf8ef' }, null] }, cam);
    },
  }));

  // 29 SAVE: and on the ridge, the lion family sits safe in the last light
  shots.push(shot('save', {
    env: ok('dusk'), light: LT.dusk, focus: [-85.5, 5, 10], shadow: 30, look: { ...DUSK, focus: 13.6, aperture: 9, noCamLife: true },
    setup(ctx) {
      const st = { lions: [] };
      for (const [x, z, w, male, cub, flip, pose] of [[-85.7, 11.0, 2.8, true, false, false, 'sit'], [-85.2, 9.85, 2.6, false, false, false, 'sit'], [-84.5, 10.35, 1.35, false, true, false, 'sit'], [-84.6, 9.2, 1.3, false, true, false, 'stand']]) {
        const l = lion(ctx, w * 1.25).tint('#f0c8b4'); l.spec = { x, z, male, cub, flip, pose }; st.lions.push(l);
      }
      st.heart = emo(ctx, 0.42);
      return st;
    },
    update(t, ctx, st, T, a, b) {
      const cam = ctx.camera, tLions = wd(20, 12);
      camKeys(cam, T, [[a, [-72.0, 4.35, 10.15], [-85.5, 5.6, 10.0], 31], [b + 1.4, [-73.0, 4.45, 10.15], [-85.5, 5.65, 10.05], 29.5]], smoother);
      st.lions.forEach((l, i) => { const s = l.spec; l.at(s.x, s.z, gy(s.x, s.z)).upd({ t: T + i, seed: 40 + i, male: s.male, cub: s.cub, pose: s.pose,
        face: s.cub ? 'happy' : (T > tLions - 0.1 ? 'happy' : 'sleep'), flip: s.flip, squash: i === 2 ? bump(T, tLions, 0.1) * 0.1 : 0 }, cam); });
      st.heart.mesh.position.set(-85.0, 7.25, 10.2); st.heart.update({ t: T, type: 'heart', k: popK(T, tLions + 0.05, 4) }, cam);
    },
  }));

  return shots;
}
