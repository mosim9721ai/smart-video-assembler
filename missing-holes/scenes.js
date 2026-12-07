// scenes.js — every shot: a camera (world point → frame centre, zoom), a cached background, living props and the cast's performance.
// Characters move on twos (tq = q(t)); the camera moves on ones (continuous t).
import * as T from './toon.js';
import { P, person, plane, glove, hose, ribbon, chalk, chalkCircle, chalkX, pr, ENG, holeScreen, headY, shoulder, pieEye } from './chars.js';
import { drawBG, camBase, HG, SKY, APRON, BALL, STREET } from './bg.js';
import { b, K, q, breath, beats, BEAT, VO } from './story.js';
import { clamp, lerp, seg, ss, eio, eo, ei, back, spring, TAU, hash, mulberry } from '/core/lib.js';
import { fatTitle } from './ui.js';
const { shape, stroke, ell, arc, spline, rr, rect, push, pop, translate, rotate, scale } = T;

let BG = {}, sg;
export function initScenes(bgs, sceneCtx) { BG = bgs; sg = sceneCtx; }

// —— helpers ——
const tw = (t, t0, t1, a, c, e = eio) => lerp(a, c, e(seg(t, t0, t1)));
const pulse = (t, t0, k = 6) => t < t0 ? 0 : Math.exp(-(t - t0) * k);
const hop = (u, h) => -4 * h * u * (1 - u);
const S = () => T.S.lw;
function setCam(t, bg, cam, squash = 0, pivot = 1700) { drawBG(sg, bg, cam, squash, pivot); T.BASE.splice(0, 6, ...camBase(cam)); T.frame(t); }
export const toScreen = (cam, x, y) => [540 + (x - cam.x) * cam.z, 960 + (y - cam.y) * cam.z];
function walk(p, { L = 50, lift = 20, bob = 9, swing = 24 } = {}) {
  const a = Math.PI * p, c = Math.cos(a), s = Math.sin(a);
  return { legL: { x: -6 + c * L / 2, y: -Math.max(0, s) * lift, dir: 1, bend: 6 }, legR: { x: 6 - c * L / 2, y: -Math.max(0, -s) * lift, dir: 1, bend: -6 }, bob: -(1 - Math.abs(c)) * bob, sw: c * swing };
}
function puff(x, y, r, col = P.light) { shape(ell(x, y, r, r * .8, 18), { fill: col, lw: S() * .6 }); }
function smokeTrail(x, y, t, n = 5, k = 1) {   // scattered, growing puffs (never in a neat row)
  for (let i = 0; i < n; i++) { const u = ((t * 1.3 + i / n) % 1), r = (10 + u * 34) * k, ox = -u * 220 * k + (hash(i * 3.7) - .5) * 40 * k, oy = -u * 60 * k + (hash(i * 5.1) - .5) * 50 * k; puff(x + ox, y + oy, r, u > .6 ? P.light : P.mid); }
}
function star(x, y, r, rot = 0) { const pts = []; for (let i = 0; i < 8; i++) { const a = rot + i / 8 * TAU, r_ = i % 2 ? r * .38 : r; pts.push([x + Math.cos(a) * r_, y + Math.sin(a) * r_]); } shape(pts, { fill: P.white, lw: S() * .6 }); }
function chalkDust(x, y, t0, t, n = 7) { const u = seg(t, t0, t0 + .5); if (u <= 0 || u >= 1) return; for (let i = 0; i < n; i++) { const a = hash(i * 2.3) * TAU; puff(x + Math.cos(a) * 60 * u, y + Math.sin(a) * 40 * u - 30 * u, 8 + 10 * u, P.paper); } }
// iris: black outside a circle (screen space, drawn in the scene layer so it weaves with the print)
function iris(cx, cy, r) { if (r > 2400) return; sg.save(); sg.setTransform(1, 0, 0, 1, 0, 0); sg.fillStyle = '#000'; sg.beginPath(); sg.rect(-10, -10, 1100, 1940); sg.arc(cx, cy, Math.max(0, r), 0, TAU, true); sg.fill('evenodd'); sg.restore(); }
// rain: slanted streaks in screen space, new every two frames
function rain(t, a = 1) { const f = Math.floor(t * 12), rnd = mulberry(f * 7 + 3); sg.save(); sg.setTransform(1, 0, 0, 1, 0, 0); sg.strokeStyle = `rgba(232,236,240,${.32 * a})`; sg.lineWidth = 2; sg.beginPath(); for (let i = 0; i < 90; i++) { const x = rnd() * 1200 - 60, y = rnd() * 2000 - 40, l = 40 + rnd() * 50; sg.moveTo(x, y); sg.lineTo(x - l * .25, y + l); } sg.stroke(); sg.restore(); }

// —— the hangar cast ——
const PX = HG.planeX, FY = HG.floor;
const PLANE_HOLES = { body: 12, wing: 10, fin: 4, tail: 3 };
function parkedPlane(tq, o = {}) { plane({ x: PX, y: FY, t: tq, holes: PLANE_HOLES, sy: 1 + breath(tq) * .012 * (o.amp ?? 1), face: o.face || { eyes: { lx: .2, ly: .1 }, mouth: { type: 'smile' } }, ...o }); }
const ENGW = [PX + ENG[0], FY + ENG[1]];               // the clean spot on the engine, in world coordinates
const EYEW = [PX + pr(302, 252, 64)[0], FY + pr(302, 252, 64)[1]];
// the chalkboard diagram: a plane seen from above, nose up, holes everywhere but the engine
const B = HG.board, DG = { x: B.x + 210, y: B.y + 285, s: .82 };
const DOTS = (() => { const r = mulberry(91), out = []; const zones = [[-250, -70, 230, 70, 9], [-250, -70, 230, 70, 9], [-22, -130, 44, 290, 7], [-95, 150, 190, 40, 4]];
  for (const [x0, y0, w, h, n] of zones) for (let i = 0; i < n; i++) { let x = x0 + r() * w, y = y0 + r() * h; if (zones.indexOf([x0, y0, w, h, n]) === 1) x = -x; out.push([x, y]); }
  for (let i = 0; i < 9; i++) out[i + 9] = [-out[i][0] + (r() - .5) * 20, out[i][1] + (r() - .5) * 14];   // the other wing
  return out; })();
function diagramPts() {
  const fus = spline([[0, -205], [26, -150], [24, 120], [12, 200], [-12, 200], [-24, 120], [-26, -150]], true, 6);
  const wing = [[-28, -80], [-265, -40], [-262, 0], [-28, 18], [28, 18], [262, 0], [265, -40], [28, -80]];
  const tail = [[-14, 150], [-105, 172], [-102, 196], [-12, 190], [12, 190], [102, 196], [105, 172], [14, 150]];
  return { fus, wing, tail, eng: [0, -190] };
}
function drawDiagram(cx, cy, s, u = 1, o = {}) {
  const D = diagramPts(), M = (pts) => pts.map(p => [cx + p[0] * s, cy + p[1] * s]);
  const draw = (pts, closed, seed, k) => { const pp = M(closed ? [...pts, pts[0]] : pts); if (o.dashed) { for (let i = 0; i < pp.length - 1; i += 2) chalk([pp[i], pp[i + 1]], u, 5, 'rgba(240,242,244,.75)', seed + i); } else chalk(pp, k ?? u, 6, undefined, seed); };
  draw(D.fus, true, 11); draw(D.wing, true, 12); draw(D.tail, true, 13);
  chalkCircle([cx, cy + D.eng[1] * s], 30 * s, 24 * s, u, 14, 5);   // the engine
  return D;
}
function dot(x, y, r = 6.5) { shape(ell(x, y, r, r, 12), { fill: 'rgba(246,247,248,.95)', stroke: false, boil: .3 }); }
function boardContent(tq, o = {}) {
  if (o.flip !== undefined && o.flip >= .5) return;
  const sx = o.flip !== undefined ? Math.cos(o.flip * Math.PI) : 1;
  push(); translate(DG.x, DG.y); scale(sx, 1); translate(-DG.x, -DG.y);
  drawDiagram(DG.x, DG.y, DG.s, 1);
  const nd = o.dots ?? DOTS.length;
  for (let i = 0; i < nd; i++) { const d = DOTS[i]; dot(DG.x + d[0] * DG.s, DG.y + d[1] * DG.s); }
  pop();
}
const officerArms = (kind, s, pose) => {
  const sh = shoulder(kind, s);
  if (pose === 'fist') return { x: sh[0] + s * 30, y: sh[1] + 70, hand: 'fist', bend: s * 10 };
  if (pose === 'hip') return { x: sh[0] + s * 34, y: sh[1] + 96, hand: 'fist', bend: s * -30, rot: s > 0 ? Math.PI * .1 : Math.PI * .9 };
  if (pose === 'belly') return { x: s * 30, y: sh[1] + 110, hand: 'open', bend: s * -20, front: true, rot: s > 0 ? Math.PI : 0 };
  return { x: sh[0] + s * 18, y: sh[1] + 118, hand: 'open', bend: s * 8 };
};

// ═══════════════ shots ═══════════════
// 1 — the chalk X on a spotless engine (iris opens from the chalk tip)
export function shotEngineX(t) {
  const tq = q(t), cam = { x: ENGW[0] + 20, y: ENGW[1] + 50, z: 3.2 };
  setCam(t, BG.hangar, cam);
  const a = seg(tq, K.x1 - .08, K.x1 + .16), c = seg(tq, K.x2 - .08, K.x2 + .16);
  const fear = clamp(a * 2);
  parkedPlane(tq, { holes: PLANE_HOLES, xMark: [a, c], face: { eyes: { lx: -.5, ly: .9, type: c > 0 ? 'wide' : 'open' }, brows: fear > .3 ? 'sad' : 'up', mouth: { type: fear > .3 ? 'wavy' : 'o', w: 46 } } });
  // Wald's glove with the chalk, from the lower left
  const r = 40, cx = ENGW[0], cy = ENGW[1];
  let gp;
  if (tq < K.x1 - .08) gp = [cx - r - 30, cy - r - 40];
  else if (tq < K.x1 + .16) gp = [lerp(cx - r, cx + r, a), lerp(cy - r, cy + r, a)];
  else if (tq < K.x2 - .08) gp = [lerp(cx + r, cx + r + 10, seg(tq, K.x1 + .16, K.x2 - .08)), lerp(cy + r, cy - r * 1.05, eio(seg(tq, K.x1 + .16, K.x2 - .08)))];
  else if (tq < K.x2 + .16) gp = [lerp(cx + r, cx - r * .95, c), lerp(cy - r * 1.05, cy + r, c)];
  else gp = [cx - r * .95 - tw(tq, K.x2 + .16, b(3), 0, 60), cy + r + tw(tq, K.x2 + .16, b(3), 0, 50)];
  const sh = [cx - 260, cy + 340];
  hose(sh, [gp[0] - 30, gp[1] + 18], -20, 14);
  push(); translate(gp[0], gp[1]); rotate(-.7); shape(rr(-6, -4, 44, 12, 5), { fill: P.white, lw: S() * .7 }); pop();   // the chalk stick
  glove(gp[0] - 26, gp[1] + 16, -.75, 'grab', 1.05, {});
  iris(...toScreen(cam, cx, cy), tw(t, 0, .45, 0, 1500, ei));
}
// 2 — the officers' jaws drop
function officers(tq, o = {}) {
  const jaw = o.jaw || 0, hatHop = o.hatHop || 0, mood = o.mood || 'calm';
  const G = { x: o.gx ?? 560, y: o.gy ?? 2000, k: o.k ?? 1.15 }, M = { x: o.mx ?? 770, y: o.my ?? 1990, k: o.k ?? 1.15 };
  const angry = mood === 'angry', laugh = mood === 'laugh', br = breath(tq);
  const shake = angry ? Math.sin(tq * 60) * 3 : 0;
  const laughBob = laugh ? -Math.abs(Math.sin(beats(tq) * Math.PI * 2)) * 14 : 0;
  person({ kind: 'major', x: M.x + shake, y: M.y, k: M.k, dir: -1, sy: 1 + br * .015, bob: laughBob, headTilt: laugh ? .22 : 0, jaw,
    eyes: { type: jaw > .3 ? 'wide' : laugh ? 'happy' : 'open', lx: o.mlx ?? -.5, ly: o.mly ?? 0 }, brows: angry ? 'angry' : jaw > .3 ? 'up' : null,
    mouth: { type: laugh ? 'grin' : jaw > .3 ? 'o' : angry ? 'frown' : 'flat', open: laugh ? .9 : .6 },
    armL: officerArms('major', -1, laugh ? 'belly' : angry ? 'fist' : 'hang'), armR: officerArms('major', 1, laugh ? 'belly' : angry ? 'hip' : 'hang'), noHat: hatHop > .02 });
  if (hatHop > .02) { push(); translate(M.x, M.y - 390 * M.k - hatHop * 120); scale(M.k); pop(); }
  person({ kind: 'general', x: G.x - shake, y: G.y, k: G.k, dir: 1, sy: 1 + br * .02, bob: laughBob * 1.3, headTilt: laugh ? -.25 : 0, jaw,
    eyes: { type: jaw > .3 ? 'wide' : laugh ? 'happy' : 'open', lx: o.glx ?? .6, ly: o.gly ?? 0 }, brows: angry ? 'angry' : jaw > .3 ? 'up' : null,
    mouth: { type: laugh ? 'beam' : jaw > .3 ? 'o' : angry ? 'frown' : 'flat', open: laugh ? 1 : .6 },
    armL: officerArms('general', -1, laugh ? 'belly' : angry ? 'hip' : 'hang'), armR: o.gArmR || officerArms('general', 1, laugh ? 'belly' : angry ? 'fist' : 'hang') });
  if (angry) for (const [x, y, s] of [[G.x - 80 * G.k, G.y - 330 * G.k, -1], [M.x + 66 * M.k, M.y - 420 * M.k, 1]]) smokeTrail(x, y, tq, 3, .5 * s);
}
export function shotJawDrop(t) {
  const tq = q(t), cam = { x: 660, y: 1690, z: 1.9 };
  setCam(t, BG.hangar, cam);
  parkedPlane(tq);
  const jaw = clamp(spring(tq - K.jaw, 9, .3)) * (tq >= K.jaw ? 1 : 0);
  officers(tq, { jaw, glx: .7, gly: .2, mlx: .7, mly: .2 });
}
// 3 — the whole plane, Wald pointing at the X, the officers fuming in the foreground
const WALD_STAGE = { x: 1395, y: 1745 };
export function shotStage(t) {
  const tq = q(t), cam = { x: 920, y: 1560, z: .78 };
  setCam(t, BG.hangar, cam);
  parkedPlane(tq, { xMark: [1, 1], face: { eyes: { lx: -.4, ly: .8 }, brows: 'sad', mouth: { type: 'wavy', w: 46 } } });
  const wb = breath(tq);
  person({ kind: 'wald', x: WALD_STAGE.x, y: WALD_STAGE.y, k: 1, dir: -1, sy: 1 + wb * .02, eyes: { lx: -.6, ly: .3 }, mouth: { type: 'smile' },
    armR: { x: 30, y: -250, hand: 'open', bend: 10 }, armL: { x: -150, y: -190, hand: 'point', bend: -10, rot: Math.PI * 1.08 } });
  officers(tq, { mood: 'angry', gx: 470, gy: 2020, mx: 680, my: 2000, k: 1.08, glx: .8, mlx: .8 });
}
// 4 — planes limp home through flak; tilt down with the lead plane; the year rolls down at the top
function lead4(t) { const u = seg(t, b(10), b(17)); return { x: lerp(-250, 980, u), y: lerp(-1000, 900, eio(u) * .8 + u * .2), pitch: .12 }; }
export function shotSkyTilt(t) {
  const tq = q(t), L = lead4(t), u = seg(t, b(10), b(17));
  const cam = { x: L.x + 120, y: lerp(L.y - 260, L.y - 120, u), z: .74 };
  setCam(t, BG.sky, cam);
  for (const [x, y, r, s] of [[-500, -1500, 60, 1], [300, -1700, 80, 2], [900, -1200, 50, 3], [1500, -1600, 70, 4], [100, -800, 40, 5], [1300, -500, 46, 6]]) { const k = 1 + .08 * Math.sin(tq * 3 + s); puff(x, y, r * k, P.dmid); puff(x + r * .6, y - r * .3, r * .7 * k, P.dark); }
  const tired = { eyes: { lid: .45, lx: .2, ly: .3 }, mouth: { type: 'wavy', w: 46 } };
  for (const [dx, dy, k, ph] of [[-620, -480, .55, 1.3], [-380, -760, .45, 2.1]]) {
    const bob = Math.sin(tq * 5 + ph) * 12;
    plane({ x: L.x + dx, y: L.y + dy + bob, k, t: tq, pitch: .1, prop: .8, holes: PLANE_HOLES, face: tired });
    smokeTrail(L.x + dx - 300 * k, L.y + dy - 160 * k + bob, tq + ph, 4, k);
  }
  const sp = Math.sin(tq * 9) > .7 ? .3 : .9;   // the engine sputters
  plane({ x: L.x, y: L.y + Math.sin(tq * 4) * 14, k: .85, t: tq, pitch: L.pitch, prop: sp, holes: PLANE_HOLES, face: tired });
  smokeTrail(L.x - 280, L.y - 200, tq, 5, .85);
}
export function tag1943(t) {   // a small printed card rolling down at the top, Limelight
  if (t < K.tag1943) return null;
  const u = eo(seg(t, K.tag1943, K.tag1943 + .25)), h = 104 * u, w = 300, x0 = 540 - w / 2, y0 = 120;
  sg.save(); sg.setTransform(1, 0, 0, 1, 0, 0);
  sg.fillStyle = 'rgba(11,12,13,.93)'; sg.beginPath(); sg.roundRect(x0, y0, w, h, 12); sg.fill();
  sg.strokeStyle = P.paper; sg.lineWidth = 2.6; sg.beginPath(); sg.roundRect(x0 + 8, y0 + 8, w - 16, Math.max(0, h - 16), 8); sg.stroke();
  if (u > .7) { sg.font = '72px Limelight'; sg.textAlign = 'center'; sg.textBaseline = 'middle'; sg.fillStyle = P.paper; sg.fillText('1943', 540, y0 + 56); }
  sg.restore();
  return { id: '1943', text: '1943', x0, y0, x1: x0 + w, y1: y0 + 104 };
}
// 5 — trucking beside the bouncing landing
function landX(t) { return lerp(500, 2300, eo(seg(t, b(16.6), b(21)))); }
export function shotLanding(t) {
  const tq = q(t), x = landX(tq), cam = { x: landX(t) + 60, y: SKY.runway - 300, z: .9 };
  setCam(t, BG.sky, cam, 0, SKY.runway);
  const bt = K.bounce; let y = 0, sq = 0;
  if (tq < bt[0]) y = -lerp(120, 0, ei(seg(tq, b(17), bt[0])));
  else if (tq < bt[1]) { const u = seg(tq, bt[0], bt[1]); y = hop(u, 90); sq = pulse(tq, bt[0], 14); }
  else if (tq < bt[2]) { const u = seg(tq, bt[1], bt[2]); y = hop(u, 40); sq = pulse(tq, bt[1], 14); }
  else if (tq < bt[3]) { const u = seg(tq, bt[2], bt[3]); y = hop(u, 14); sq = pulse(tq, bt[2], 14); }
  else sq = pulse(tq, bt[3], 14) * .5;
  const ouch = sq > .3;
  plane({ x, y: SKY.runway + y, k: .95, t: tq, prop: .9, pitch: -y * .0006, holes: PLANE_HOLES, gear: { squash: sq }, sy: 1 - sq * .06, sx: 1 + sq * .04,
    face: { eyes: ouch ? { type: 'squeeze', side: -1 } : { lid: .3, lx: .4 }, mouth: { type: ouch ? 'wavy' : tq > bt[3] + .1 ? 'smile' : 'flat', w: 48 } } });
  if (sq > .2) for (const s of [-1, 1]) puff(x + 40 + s * 70, SKY.runway - 10, 26 * sq, P.light);
  smokeTrail(x - 280, SKY.runway - 210 + y, tq, 4, .9);
}
// 6, 7, 8 — inserts: wings, tail, body
export function shotInsWing(t) {
  const tq = q(t), c = [PX + holeScreen('wing', 3)[0], FY + holeScreen('wing', 3)[1]];
  setCam(t, BG.hangar, { x: c[0] + 40, y: c[1] - 60, z: 2.5 });
  parkedPlane(tq);
  // a mechanic's finger pokes up through a hole and wiggles
  const u = seg(tq, K.poke, K.poke + .15); if (u > 0) {
    const h = 54 * eo(u), wig = Math.sin(tq * 30) * .25;
    push(); translate(c[0], c[1]); rotate(wig);
    shape(rr(-9, -h, 18, h + 4, 9), { fill: P.white, lw: S() * .8 }); stroke([[-5, -h + 16], [5, -h + 16]], S() * .5);
    pop(); shape(ell(c[0], c[1], 12, 7.2, 14), { fill: P.ink, stroke: false });
  }
}
export function shotInsTail(t) {
  const tq = q(t), c = [PX - 500, FY - 300];
  setCam(t, BG.hangar, { x: c[0] + 30, y: c[1] + 30, z: 2.3 });
  // light beams through the holes (behind the fin they fall onto the wall)
  const k = eo(seg(tq, K.beams - .1, K.beams + .1));
  if (k > 0) for (let i = 0; i < 4; i++) { const h = holeScreen('fin', i), x = PX + h[0], y = FY + h[1]; shape([[x - 7, y], [x + 7, y], [x + 120 * k + 30, y + 260 * k], [x + 120 * k - 30, y + 260 * k]], { fill: 'rgba(250,251,252,.55)', stroke: false, boil: .2 }); }
  parkedPlane(tq);
}
export function shotInsBody(t) {
  const tq = q(t);
  setCam(t, BG.hangar, { x: PX + 50, y: FY - 250, z: 1.3 });
  const w = tq > K.wince;
  parkedPlane(tq, { face: { eyes: w ? { type: 'squeeze', side: -1 } : { lx: -.8, ly: .4 }, brows: 'sad', mouth: { type: w ? 'wavy' : 'o', w: 48 } }, sx: w ? 1.02 : 1, sy: w ? .97 : 1 });
}
// 9 — the board: "Easy! Armor the holes!"
const GEN_BOARD = { x: 1600, y: 1725 };
export function shotBoard(t) {
  const tq = q(t), push_ = tw(t, b(30), b(32), 0, 1);
  const cam = { x: lerp(1985, 2060, push_), y: lerp(1250, 1180, push_), z: lerp(.96, 1.16, push_) };
  setCam(t, BG.hangar, cam);
  const shk = pulse(tq, K.slapBoard, 10) * Math.sin(tq * 80) * 6;
  push(); translate(shk, 0); boardContent(tq); pop();
  chalkDust(B.x + 110, B.y + 380, K.slapBoard, tq);
  const slap = tq >= K.slapBoard - .17 && tq < K.slapBoard + .4;
  const sh = shoulder('general', 1), k = 1.15;
  const handTarget = slap ? [(B.x + 90 - GEN_BOARD.x) / k, (B.y + 380 - GEN_BOARD.y) / k] : [sh[0] + 40, sh[1] + 40];
  person({ kind: 'general', x: GEN_BOARD.x, y: GEN_BOARD.y, k, dir: 1, sy: 1 + breath(tq) * .02,
    eyes: { lx: .9, ly: -.3, type: tq > K.slapBoard ? 'open' : 'open' }, brows: 'angry', mouth: { type: tq > K.slapBoard - .1 && tq < b(33) ? 'open' : 'flat', open: .7 },
    armR: { x: handTarget[0], y: handTarget[1], hand: slap ? 'open' : 'point', bend: -20, front: true, rot: slap ? -.2 : -.5 }, armL: officerArms('general', -1, 'hip') });
  // workers run across the foreground with armour plates, legs like windmills
  for (let i = 0; i < 2; i++) {
    const t0 = K.workers + i * .45, u = seg(tq, t0, t0 + 1.7); if (u <= 0 || u >= 1) continue;
    const x = lerp(2700, 1250, u), ph = (tq - t0) * 7, a = Math.PI * ph;
    const legs = { legL: { x: Math.cos(a) * 40 + 8, y: Math.min(0, -Math.sin(a) * 36), dir: -1, bend: 10 }, legR: { x: Math.cos(a + Math.PI) * 40 + 8, y: Math.min(0, -Math.sin(a + Math.PI) * 36), dir: -1, bend: 10 } };
    person({ kind: 'crew', x, y: 2030 + i * 40, k: 1.25, dir: -1, lean: -.18, bob: -Math.abs(Math.sin(a)) * 12, ...legs, eyes: { lx: -.9, type: 'wide' }, mouth: { type: 'grin' },
      armL: { x: -70, y: -230, hand: 'grab' }, armR: { x: 10, y: -235, hand: 'grab', front: true, prop: ([hx, hy]) => { shape(rr(hx - 110, hy - 70, 150, 100, 8), { fill: P.dmid }); for (const [rx, ry] of [[-95, -55], [25, -55], [-95, 15], [25, 15]]) shape(ell(hx + rx, hy + ry, 5, 5), { fill: P.light, lw: S() * .4 }); }, propFront: true } });
  }
}
// 10 — the overloaded plane sags, hops and thunks down
export function shotHeavy(t) {
  const tq = q(t), cam = { x: 990, y: 1430, z: .86 };
  const thunk = pulse(t, K.thunk, 9);
  setCam(t, BG.hangar, { ...cam, y: cam.y + Math.sin(t * 70) * thunk * 8 });
  const armor = clamp(seg(tq, b(34.2), b(36)) * 1.0001);
  const buckle = tw(tq, K.sag, K.sag + .7, 0, .55, back) + (tq > K.thunk ? .1 * (1 - thunk) : 0);
  let y = 0; if (tq >= K.hop && tq < K.thunk) y = hop(seg(tq, K.hop, K.thunk), 26);
  const rev = tq >= K.hop - .3 && tq < K.thunk + .2;
  plane({ x: PX, y: FY + y, t: tq, holes: PLANE_HOLES, armor, gear: { buckle, squash: thunk }, prop: rev ? 1 : 0, sy: 1 - thunk * .05,
    face: { eyes: tq > K.sag ? { type: tq > K.thunk ? 'shut' : 'squeeze', side: -1 } : { lx: -.3, ly: -.6 }, brows: 'sad', mouth: { type: tq > K.thunk ? 'frown' : tq > K.sag ? 'wavy' : 'o', w: 48 } } });
  if (thunk > .2) for (const s of [-1, 1]) puff(PX + 50 + s * 140, FY - 10, 40 * thunk, P.light);
}
// 11 — Wald walks in: one step, one note
function waldWalkX(t) { return lerp(1180, 1620, seg(t, b(41), K.stopWalk)); }
export function shotWaldWalk(t) {
  const tq = q(t), x = waldWalkX(tq), cam = { x: waldWalkX(t) + 40, y: 1480, z: 1.4 };
  setCam(t, BG.hangar, cam);
  parkedPlane(tq, { face: { eyes: { lx: .9, ly: .2 }, mouth: { type: 'smile' } } });
  const walking = tq < K.stopWalk, ph = walking ? (tq - b(41.5)) / BEAT : 0, W = walk(ph, { L: 44, lift: 18, bob: 9 });
  person({ kind: 'wald', x, y: 1760, k: 1.3, dir: 1, ...(walking ? { legL: W.legL, legR: W.legR, bob: W.bob } : {}), sy: 1 + breath(tq) * .02,
    eyes: { lx: walking ? .4 : .9, ly: walking ? 0 : -.3 }, mouth: { type: 'smile' }, brows: walking ? null : 'up',
    armL: { x: -64 - (walking ? W.sw : 0), y: -110, hand: 'open', bend: -8 }, armR: { x: 60 + (walking ? W.sw : 0), y: -112, hand: 'grab', bend: 8, front: true, prop: ([hx, hy]) => { push(); translate(hx + 10, hy - 6); rotate(-.6); shape(rr(-4, -4, 34, 10, 4), { fill: P.white, lw: S() * .6 }); pop(); } } });
}
// 12–13 — his glasses: held glances on eighth notes, then the band stops and everything freezes
export function shotGlasses(t) {
  const frozen = t >= K.stop1, tq = frozen ? q(K.stop1) : q(t);
  const z = tw(t, b(47), K.stop1, 3.0, 3.7, ss), hx = 1620, hy = 1760 + headY('wald') * 1.3;
  setCam(frozen ? K.stop1 : t, BG.hangar, { x: hx + 20, y: hy + 40, z: frozen ? 3.7 : z });
  const gl = K.glances, look = [[.9, -.3], [.6, .4], [.95, .1], [.3, -.5], [.9, .5], [.7, -.2], [.95, 0]];
  let k = 0; for (let i = 0; i < gl.length; i++) if (tq >= gl[i]) k = i;
  const [lx, ly] = tq < gl[0] ? [.9, -.3] : look[k];
  person({ kind: 'wald', x: 1620, y: 1760, k: 1.3, dir: 1, eyes: { lx, ly }, brows: k >= 5 ? 'flat' : 'up', mouth: { type: k >= 5 ? 'pucker' : 'flat', w: 40 },
    armR: { x: 66, y: -150, hand: 'grab', bend: 8, front: true } });
  // the diagram reflected in his lenses: a pale square with specks
  const E = [1620 + (70 * .16 + 70 * .3) * 1.3, hy - 70 * .14 * 1.3];
  for (const dx of [-70 * .6 * 1.3, 0]) { const cx = E[0] + dx; shape(rr(cx - 26, E[1] - 30, 22, 18, 3), { fill: 'rgba(240,243,246,.55)', stroke: false, boil: .2 }); }
}
// 14 — "No. The armor goes where the holes aren't." Wald circles the engine on the diagram
export function shotCircles(t) {
  const tq = q(t), cam = { x: 2010, y: 1240, z: 1.12 };
  setCam(t, BG.hangar, cam);
  boardContent(tq);
  const eng = [DG.x, DG.y - 190 * DG.s];
  chalkCircle(eng, 58, 50, seg(tq, K.circle1, K.circle1 + .45), 21, 8);
  chalkCircle(eng, 72, 62, seg(tq, K.circle2, K.circle2 + .4), 22, 6);
  const drawing = tq >= K.circle1 - .3 && tq < K.circle2 + .5, k = 1.3, wx = 1640;
  const u = (tq < K.circle2 ? seg(tq, K.circle1, K.circle1 + .45) : seg(tq, K.circle2, K.circle2 + .4)) * TAU;
  const r = tq < K.circle2 ? 58 : 72, hand = drawing ? [(eng[0] + Math.cos(u - 1.9) * r - wx) / k, (eng[1] + Math.sin(u - 1.9) * r * .86 - 1760) / k] : [70, -180];
  person({ kind: 'wald', x: wx, y: 1760, k, dir: 1, eyes: { lx: .9, ly: -.5 }, brows: 'flat', mouth: { type: tq < b(57) ? 'open' : 'smile', open: .4, w: 44 },
    armR: { x: hand[0] - 30, y: hand[1] + 14, hand: 'grab', bend: -18, front: true, rot: -.5 }, armL: { x: -40, y: -110, hand: 'open' } });
}
// 15 — the General guffaws; pull back: all of them laugh, and the hangar laughs too
export function shotLaugh(t) {
  const tq = q(t), u = tw(t, b(62.5), b(65.5), 0, 1);
  const cam = { x: lerp(560, 760, u), y: lerp(1680, 1620, u), z: lerp(2.2, .95, u) };
  setCam(t, BG.hangar, cam, breath(tq) * .02 * u, 1700);
  parkedPlane(tq, { amp: 3, face: { eyes: { lx: -.8, ly: .4 }, brows: 'sad', mouth: { type: 'frown', w: 46 } } });
  officers(tq, { mood: 'laugh' });
}
// 16 — the General raps the clean engine with a long rubber arm: barely a scratch
export function shotRap(t) {
  const tq = q(t), cam = { x: 1430, y: 1570, z: 1.32 };
  setCam(t, BG.hangar, cam);
  const hit = pulse(tq, K.clank, 8), wince = hit > .25;
  parkedPlane(tq, { face: { eyes: wince ? { type: 'squeeze', side: -1 } : { lx: .7, ly: .1 }, brows: 'sad', mouth: { type: wince ? 'wavy' : 'flat', w: 46 } }, sx: 1 - hit * .02 });
  const G = { x: 1690, y: 1990, k: 1.1 }, sh = shoulder('general', -1);
  const reach = tq < K.clank - .35 ? 0 : tq < K.clank + .25 ? 1 : 1 - seg(tq, K.clank + .25, K.clank + .55);
  const knock = tq >= K.clank - .35 && tq < K.clank ? Math.sin(seg(tq, K.clank - .35, K.clank) * Math.PI * 2) * 14 : 0;
  const tgt = [(ENGW[0] + 32 - G.x) / G.k + knock, (ENGW[1] - G.y) / G.k];
  const rest = [sh[0] - 40, sh[1] + 90];
  person({ kind: 'general', x: G.x, y: G.y, k: G.k, dir: -1, sy: 1 + breath(tq) * .02, eyes: { lx: -.9, ly: -.3, type: tq > K.clank + .2 ? 'happy' : 'open' }, mouth: { type: tq > K.clank + .2 ? 'beam' : 'grin' },
    armL: { x: lerp(rest[0], tgt[0], eo(reach)), y: lerp(rest[1], tgt[1], eo(reach)), hand: 'fist', bend: 30 * reach, front: true, rot: Math.PI }, armR: officerArms('general', 1, 'hip') });
  if (hit > .3) for (let i = 0; i < 3; i++) star(ENGW[0] + 40 + i * 26, ENGW[1] - 70 - i * 20, 14 * hit, tq * 5 + i);
}
// 17 — Wald turns to us: "So where are the planes that got hit in the engine?"
export function shotQuestion(t) {
  const tq = q(t), u = tw(t, b(71), b(79), 0, 1, ss);
  const hy = 1760 + headY('wald') * 1.3;
  const cam = { x: lerp(1690, 1625, u), y: lerp(1520, hy + 120, u), z: lerp(1.3, 2.2, u) };
  setCam(t, BG.hangar, cam);
  boardContent(tq);
  const eng = [DG.x, DG.y - 190 * DG.s]; chalkCircle(eng, 58, 50, 1, 21, 8); chalkCircle(eng, 72, 62, 1, 22, 6);
  const turned = tq >= K.turn, raise = seg(tq, b(74.5), b(75.5));
  person({ kind: 'wald', x: 1640, y: 1760, k: 1.3, dir: turned ? -1 : 1, sy: 1 + breath(tq) * .015, eyes: turned ? { lx: 0, ly: 0 } : { lx: .9, ly: -.4 }, brows: turned ? 'up' : 'flat', mouth: { type: tq < b(73.5) ? 'smile' : (Math.floor(tq * 8) % 2 ? 'open' : 'o'), open: .35, w: 44 },
    armL: { x: lerp(-60, -125, eo(raise)), y: lerp(-110, -305, eo(raise)), hand: raise > .5 ? 'point' : 'open', bend: -10, rot: raise > .5 ? -Math.PI / 2 : undefined, front: true }, armR: { x: 60, y: -112, hand: 'grab' } });
}
// 18 — the apron at dusk, in silence: empty spots, a crewman looking up at an empty sky
export function shotApron(t) {
  const tq = q(t), u = seg(t, b(80), b(88));
  const cam = { x: lerp(1300, 3150, eio(u) * .7 + u * .3), y: 1290, z: .95 };
  setCam(t, BG.apron, cam, 0, APRON.ground);
  const parked = { 200: 1, 900: 1, 2300: 1, 3700: 1 };
  for (const x of APRON.spots) {
    if (parked[x]) plane({ x: x - 40, y: APRON.ground, k: .8, t: tq, holes: PLANE_HOLES, sy: 1 + breath(tq) * .01, face: { eyes: { type: 'shut' }, mouth: { type: 'flat', w: 40 } } });
    else for (const s of [-1, 1]) shape([[x - 20 + s * 90, APRON.ground], [x + 20 + s * 90, APRON.ground], [x + 8 + s * 90, APRON.ground - 26]], { fill: P.dmid, lw: S() * .7 });
  }
  const look = tq > b(82);
  person({ kind: 'crew', x: 3020, y: APRON.ground + 40, k: 1.05, dir: -1, headTilt: look ? -.3 : 0, eyes: { lx: -.2, ly: look ? -1 : 0, lid: .2 }, brows: 'sad', mouth: { type: 'flat', w: 36 },
    armL: { x: -60, y: -60, hand: 'grab', prop: ([hx, hy]) => { stroke([[hx, hy], [hx, hy - 120]], S() * .8); shape([[hx, hy - 120], [hx - 60, hy - 100], [hx, hy - 80]], { fill: P.light }); } }, armR: { x: 60, y: -60, hand: 'grab' } });
}
// 19 — the signature transformation: dots tapped onto ghost planes' engines; the chalk survivor flips into a living plane and flies off
const GHOSTS = [[B.x + 500, B.y + 140], [B.x + 610, B.y + 290], [B.x + 500, B.y + 440]];
export function shotTransform(t) {
  const tq = q(t), push_ = tw(t, b(88), b(92), 0, 1), pullB = tw(t, b(96), b(99), 0, 1);
  const cam = { x: lerp(2040, 2110, push_) - pullB * 40, y: lerp(1180, 1120, push_) - pullB * 60, z: lerp(1.05, 1.22, push_) - pullB * .3 };
  setCam(t, BG.hangar, cam);
  // ghost planes: dashed outlines drawn one after another, then a hole tapped onto each engine on the eighth notes
  GHOSTS.forEach((g, i) => { const u = seg(tq, K.lift + i * .25, K.lift + i * .25 + .5); if (u > 0) drawDiagram(g[0], g[1], .36, u, { dashed: true }); });
  K.lands.forEach((tl, i) => { if (tq >= tl) { const g = GHOSTS[i % 3], j = Math.floor(i / 3); dot(g[0] + (j - 1) * 9, g[1] - 190 * .36 + (j % 2) * 7, 6); } });
  // the survivor diagram flips edge-on and becomes a real plane
  const flip = seg(tq, K.morph, K.morph + .45);
  boardContent(tq, { flip });
  if (flip >= .5) {
    const g = seg(tq, K.morph + .22, K.morph + .45), fly = seg(tq, K.flyOff, K.flyOff + 1.0);
    const px = DG.x + 60 + fly * 900, py = DG.y + 120 - ei(fly) * 900 + hop(seg(tq, K.morph + .3, K.flyOff), 30), k = .42 * eo(g) + fly * .3;
    const thumb = tq >= K.thumbs && tq < K.flyOff + .4;
    plane({ x: px, y: py, k: Math.max(.02, k), sx: Math.max(.05, eo(g)), t: tq, prop: tq > K.thumbs ? 1 : .3, pitch: -fly * .4, holes: PLANE_HOLES,
      face: { eyes: thumb ? { type: 'happy' } : { lx: .3, ly: 0 }, mouth: { type: 'grin', w: 54 } } });
    if (thumb) { const tip = pr(70, 150, 560); const wx = px + tip[0] * k, wy = py + tip[1] * k; hose([wx, wy], [wx + 30, wy - 110 * k * 2.4], -20, 13 * k * 2.2); glove(wx + 30, wy - 110 * k * 2.4, -Math.PI / 2, 'thumb', k * 2.2); }
  }
  // Wald taps the dots, in the left foreground
  let tapI = -1; K.lands.forEach((tl, i) => { if (tq >= tl - .1) tapI = i; });
  const tapping = tq >= K.lands[0] - .2 && tq < K.lands[K.lands.length - 1] + .2, k = 1.3, wx = 1650;
  let hand = [64, -150];
  if (tapping && tapI >= 0) { const g = GHOSTS[tapI % 3], j = Math.floor(tapI / 3), d = 1 - seg(tq, K.lands[tapI] - .1, K.lands[tapI]); hand = [(g[0] + (j - 1) * 9 - wx) / k - 24, (g[1] - 190 * .36 - 1760) / k + 8 - d * 10]; }
  person({ kind: 'wald', x: wx, y: 1760, k, dir: 1, eyes: flip > .5 ? { lx: .7, ly: -.6, type: tq > K.thumbs ? 'happy' : 'wide' } : { lx: .9, ly: -.5 }, brows: 'up', mouth: { type: tq > K.morph ? 'grin' : 'smile', w: 44 },
    armR: { x: hand[0], y: hand[1], hand: 'grab', bend: -24, front: true, rot: -.4 }, armL: { x: -50, y: -110, hand: 'open' } });
  iris(540, 820, tw(t, K.iris0, b(101), 1500, 0, ei));
}
// 20–21 — the lottery room: everyone says yes, and the whole world dances
const WIN = [[230, 1830, 'tux', 1.15, 1], [470, 1800, 'lady', 1.1, -1], [700, 1840, 'tux', 1.2, -1], [930, 1810, 'tux', 1.05, -1], [120, 2050, 'tux', 1.35, 1], [400, 2080, 'tux', 1.4, 1], [690, 2070, 'lady', 1.35, -1], [980, 2060, 'tux', 1.4, -1]];
function ballroomStage(t, cam, o = {}) {
  const tq = q(t), yes = tq >= K.yes, dance = yes ? 1 : 0, bt = beats(tq);
  setCam(t, BG.ball, cam, dance ? breath(tq) * .025 : 0, BALL.floor);
  // chandelier (alive: it swings and breathes)
  const sw = Math.sin(bt * Math.PI) * (dance ? .12 : .03);
  push(); translate(650, -300); rotate(sw); stroke([[0, 0], [0, 300]], S());
  shape(spline([[-170, 300], [170, 300], [120, 380], [-120, 380]], true, 4), { fill: P.light });
  for (let i = -3; i <= 3; i++) { const by = 400 + Math.abs(i) * -6 + breath(tq) * 6 * (1 + dance * 2); shape(ell(i * 46, by, 12, 18), { fill: P.white, lw: S() * .6 }); }
  pop();
  // the lottery drum on a little stand at the back
  push(); translate(650, 1120); const rot = tq * (dance ? 6 : 1.5);   // raised so it reads above the top hats
  shape(rect(-24, 40, 48, 560), { fill: P.dark }); shape(rect(-90, 120, 180, 26), { fill: P.dark });
  shape(ell(0, 0, 150, 120), { fill: P.pale, lw: S() * .9 }); shape(ell(0, 0, 128, 100), { fill: false, lw: S() * .45 });
  stroke([[150, 0], [196, 0], [196, 44]], S() * .8); shape(ell(196, 50, 12, 12), { fill: P.dark, lw: S() * .5 });   // the crank
  for (let i = 0; i < 6; i++) { const a = rot + i; stroke([[Math.cos(a) * 150, Math.sin(a) * 30 - 10], [Math.cos(a + Math.PI) * 150, Math.sin(a + Math.PI) * 30 - 10]], S() * .5, { line: P.mid }); }
  for (let i = 0; i < 7; i++) shape(ell(Math.cos(rot * 1.3 + i) * 80, 40 + Math.sin(rot * 2 + i * 2) * 30, 18, 18), { fill: i % 2 ? P.white : P.light, lw: S() * .5 });
  pop();
  // the winners
  WIN.forEach(([x, y, kind, k, dir], i) => {
    const lean = tq >= K.lean && !yes ? -.05 * dir : 0, ph = bt + i * .0;
    const jump = yes ? Math.abs(Math.sin(ph * Math.PI)) * 44 : 0, kick = yes && i % 2 === Math.floor(bt) % 2;
    const asked = tq >= K.ask;
    person({ kind, x, y: y - jump, k, dir, lean, sy: 1 + breath(tq) * .025 * (1 + dance * 2), eyes: yes ? { type: 'happy' } : { lx: asked ? (x < 900 ? .9 : -.9) * dir * dir : dir * .5, ly: asked ? .1 : 0 },
      brows: asked && !yes ? 'up' : null, mouth: { type: yes ? 'beam' : asked ? 'o' : 'smile', open: yes ? 1 : .5 },
      legL: kick ? { x: -60, y: -60, dir: -1 } : undefined,
      armL: yes ? { x: -110, y: -330, hand: 'open', bend: -20 } : { x: -70, y: -120, hand: 'grab', prop: i % 3 === 0 ? ([hx, hy]) => moneyBag(hx, hy + 50) : undefined },
      armR: yes ? { x: 110, y: -340, hand: i % 2 ? 'grab' : 'open', bend: 20, prop: i % 2 ? ([hx, hy]) => ticket(hx, hy - 40) : undefined, propFront: true } : { x: 70, y: -150, hand: 'grab', prop: ([hx, hy]) => ticket(hx, hy - 40), propFront: true } });
  });
  // the stand microphone in the foreground
  push(); translate(1140, 2360); shape(rect(-8, -520, 16, 520), { fill: P.dark }); shape(ell(0, 0, 70, 18), { fill: P.ink });
  shape(rr(-34, -640, 68, 110, 30), { fill: P.light, shade: () => { for (let i = 0; i < 4; i++) stroke([[-22, -620 + i * 24], [22, -620 + i * 24]], S() * .5); } }); pop();
}
function moneyBag(x, y) { shape(spline([[x - 10, y - 40], [x + 10, y - 40], [x + 48, y + 10], [x + 30, y + 52], [x - 30, y + 52], [x - 48, y + 10]], true, 6), { fill: P.light }); stroke([[x - 14, y - 34], [x + 14, y - 34]], S()); T.text('$', x, y + 14, { font: '700 44px Limelight', fill: P.ink }); }
function ticket(x, y) { push(); translate(x, y); rotate(-.15); shape(rr(-50, -32, 100, 64, 6), { fill: P.white, shade: () => { stroke([[-34, -12], [34, -12]], S() * .5); stroke([[-34, 8], [20, 8]], S() * .5); } }); star(36, 14, 9, 0); pop(); }
const ballCam = t => { const u = seg(t, b(101), b(112)); return { x: 620, y: lerp(1520, 1560, u), z: lerp(.82, .9, u) }; };
const yesCam = t => { const u = tw(t, b(112), b(116), 0, 1); return { x: 600, y: lerp(1560, 1520, u), z: lerp(.95, .8, u) }; };
export function shotBallroom(t) { const cam = ballCam(t); ballroomStage(t, cam); iris(540, 900, tw(t, b(101), b(102.2), 0, 1500, ei)); }
export function shotYes(t) { ballroomStage(t, yesCam(t)); }
// 22 — pull back out of the door: the losers queue in the rain; the door slams
const D = STREET.door, BS = D.w / 1300;   // the ballroom region x −30..1270 fills the doorway
export function shotQueue(t) {
  const tq = q(t), u = tw(t, b(116), b(121), 0, 1, eio);
  const c0 = yesCam(b(116) - 1e-4), z0 = c0.z / BS;
  const start = { x: D.x + (c0.x + 30) * BS, y: D.y + (c0.y - 300) * BS, z: z0 };
  const end = { x: 800, y: 1050, z: .62 };
  const cam = { x: lerp(start.x, end.x, u), y: lerp(start.y, end.y, u), z: Math.exp(lerp(Math.log(start.z), Math.log(end.z), u)) };
  setCam(t, BG.street, cam, 0, STREET.ground);
  // the ballroom, seen through the doorway (its own little world)
  const slam = seg(tq, K.slam - .15, K.slam);
  const g = sg; g.save(); const dp = [toScreen(cam, D.x, D.y), toScreen(cam, D.x + D.w, D.y + D.h)];
  g.setTransform(1, 0, 0, 1, 0, 0); g.beginPath(); g.rect(dp[0][0], dp[0][1], dp[1][0] - dp[0][0], dp[1][1] - dp[0][1]); g.clip();
  const inner = { x: (cam.x - D.x) / BS - 30, y: (cam.y - D.y) / BS + 300, z: cam.z * BS };
  const keepL = T.S.lwScale; T.S.lwScale = clamp(inner.z / .85, .3, 1);
  ballroomStage(Math.min(t, b(116)) + (t - b(116)) * .999, inner);
  T.S.lwScale = keepL; g.restore();
  T.BASE.splice(0, 6, ...camBase(cam)); T.frame(t);
  if (slam > 0) { const w = D.w / 2 * eo(slam); for (const s of [0, 1]) shape(rect(s ? D.x + D.w - w : D.x, D.y, w, D.h), { fill: P.dark, shade: () => stroke([[s ? D.x + D.w - w + 20 : D.x + w - 20, D.y + D.h * .5], [s ? D.x + D.w - w + 40 : D.x + w - 40, D.y + D.h * .5]], S() * 1.2, { line: P.light }) }); }
  // the queue of losers (glum, flat caps, umbrellas, torn tickets), into the distance
  const rnd = mulberry(5);
  const Q = []; for (let i = 0; i < 16; i++) { const side = i % 2 ? 1 : -1, n = Math.floor(i / 2); Q.push([D.x + D.w / 2 + side * (230 + n * 210), STREET.ground + 30 + n * 6, .95 - n * .04, side]); }
  Q.sort((a, c) => a[1] - c[1]).forEach(([x, y, k, side], i) => {
    const kind = rnd() > .3 ? 'coat' : 'crew';
    person({ kind, x, y, k: k * 1.2, dir: -side, sy: 1 + breath(tq) * .01, headTilt: .1 * side, eyes: { lid: .5, lx: -side * .5, ly: .4 }, brows: 'sad', mouth: { type: 'frown', w: 36 },
      armL: i % 3 === 0 ? { x: -40, y: -200, hand: 'grab', prop: ([hx, hy]) => { stroke([[hx, hy], [hx + 4, hy - 160]], S() * .8); shape(spline([[hx - 110, hy - 140], [hx + 4, hy - 220], [hx + 118, hy - 140]], true, 6), { fill: P.dark }); } } : { x: -60, y: -80, hand: 'open' },
      armR: { x: 50, y: -110, hand: 'grab', prop: ([hx, hy]) => { push(); translate(hx, hy - 20); rotate(.4); shape([[-20, -14], [16, -14], [10, 0], [18, 14], [-20, 14]], { fill: P.white, lw: S() * .5 }); pop(); }, front: true } });
  });
  rain(t, 1);
}
// 23 — SURVIVORSHIP BIAS drops in like a theatre backdrop
export function backdrop(t) {
  if (t < K.drop || t >= K.flyOut + .5) return null;
  const down = t < K.flyOut ? eo(seg(t, K.drop, K.land)) : 1 - ei(seg(t, K.flyOut, K.flyOut + .45));
  const bounce = t >= K.land && t < K.flyOut ? Math.sin((t - K.land) * 22) * Math.exp(-(t - K.land) * 6) * 26 : 0;
  const y = lerp(-1900, 0, down) + bounce, x0 = 70, w = 940, top = 190 + y, h = 1150;
  const g = sg; g.save(); g.setTransform(1, 0, 0, 1, 0, 0);
  g.strokeStyle = '#1A1C1E'; g.lineWidth = 6; for (const x of [x0 + 120, x0 + w - 120]) { g.beginPath(); g.moveTo(x, -20); g.lineTo(x, top); g.stroke(); }
  g.fillStyle = '#2C3034'; g.fillRect(x0 - 20, top - 30, w + 40, 46);
  g.fillStyle = '#C9CDD1'; g.beginPath(); g.roundRect(x0, top, w, h, 10); g.fill();
  const rg = g.createRadialGradient(540, top + h / 2, 100, 540, top + h / 2, 700); rg.addColorStop(0, 'rgba(255,255,255,.35)'); rg.addColorStop(1, 'rgba(0,0,0,.18)'); g.fillStyle = rg; g.fillRect(x0, top, w, h);
  g.strokeStyle = P.ink; g.lineWidth = 7; g.beginPath(); g.roundRect(x0 + 24, top + 24, w - 48, h - 48, 8); g.stroke(); g.lineWidth = 2.5; g.beginPath(); g.roundRect(x0 + 40, top + 40, w - 80, h - 80, 6); g.stroke();
  for (let i = 0; i < 24; i++) { const a = i / 24 * TAU; g.fillStyle = i % 2 ? 'rgba(255,255,255,.12)' : 'rgba(0,0,0,.05)'; g.beginPath(); g.moveTo(540, top + 520); g.arc(540, top + 520, 700, a, a + TAU / 24); g.closePath(); g.save(); g.clip(new Path2D(`M${x0 + 42} ${top + 42} h${w - 84} v${h - 84} h${-(w - 84)} Z`)); g.fill(); g.restore(); }
  g.restore();
  const bt = beats(q(t)), hopW = i => (t > K.land ? -Math.max(0, Math.sin((bt - i * .12) * Math.PI)) * 16 : 0);
  fatTitle(sg, 'Survivorship', 540, top + 420, 114, { bounce: hopW });
  fatTitle(sg, 'Bias', 540, top + 610, 180, { bounce: i => hopW(i + 6) });
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.font = '64px Limelight'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = P.ink; g.fillText('THE MISSING HOLES', 540, top + 840); g.restore();
  return [{ id: 'title', text: 'Survivorship', x0: 110, y0: top + 350, x1: 970, y1: top + 490 }, { id: 'title2', text: 'Bias', x0: 330, y0: top + 510, x1: 750, y1: top + 690 }, { id: 'sub', text: 'THE MISSING HOLES', x0: 200, y0: top + 800, x1: 880, y1: top + 880 }];
}
export function shotTitle(t) { shotQueue(Math.min(t, b(121.99))); }
// 24 — the armoured engine; a rivet winks; Wald chalks a circle on the glass, and it closes to one hole of light
export function shotEnding(t) {
  const tq = q(t), cam = { x: ENGW[0] + 20, y: ENGW[1] + 50, z: 3.2 };
  setCam(t, BG.hangar, cam);
  const wink = tq >= K.wink && tq < K.wink + .4;
  parkedPlane(tq, { plate: 1, xMark: [1, 1], face: { eyes: wink ? { type: 'happy' } : { lx: -.2, ly: .2 }, mouth: { type: 'grin', w: 50 } } });
  if (tq >= K.wink) { const u = seg(tq, K.wink, K.wink + .5); shape(ell(ENGW[0] + 38 + u * 30, ENGW[1] - 34 - hop(u, 24) * -1 - u * 10, 6.5, 6.5), { fill: P.light, lw: S() * .45 }); }
  // the chalk circle on the glass (screen space), then the iris closes on it
  const c = toScreen(cam, ENGW[0], ENGW[1]), R0 = 250, u = seg(t, K.chalk0, K.chalk1);
  const R = t < K.close0 ? R0 : lerp(R0, 0, ei(seg(t, K.close0, K.close1)));
  if (t >= K.close0) iris(c[0], c[1], t < K.dotOut ? Math.max(R, 9) : 0);
  if (u > 0) {
    const g = sg; g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.strokeStyle = 'rgba(248,249,250,.92)'; g.lineCap = 'round';
    for (let pass = 0; pass < 3; pass++) { g.lineWidth = pass ? 5 : 11; g.globalAlpha = pass ? .5 : .9; g.beginPath(); const a0 = -Math.PI * .7, a1 = a0 + TAU * 1.04 * u; for (let i = 0; i <= 60; i++) { const a = lerp(a0, a1, i / 60), j = (hash(i + pass * 9) - .5) * 4; const rr_ = (t < K.close0 ? R0 : Math.max(R, 9)) + j; i ? g.lineTo(c[0] + Math.cos(a) * rr_, c[1] + Math.sin(a) * rr_) : g.moveTo(c[0] + Math.cos(a) * rr_, c[1] + Math.sin(a) * rr_); } g.stroke(); }
    g.restore();
    if (t < K.chalk1 + .5) {   // Wald's glove drawing on the glass
      const a = -Math.PI * .7 + TAU * 1.04 * u, hx = c[0] + Math.cos(a) * R0 + 30, hy = c[1] + Math.sin(a) * R0 + 30, away = seg(t, K.chalk1, K.chalk1 + .5);
      T.BASE.splice(0, 6, 1, 0, 0, 1, 0, 0); T.frame(t);
      hose([hx + 380 + away * 300, hy + 900 + away * 300], [hx + 20 + away * 300, hy + 30 + away * 300], -30, 30);
      glove(hx + away * 300, hy + away * 300, -2.3, 'grab', 2.2, { flip: true });
    }
  }
}
