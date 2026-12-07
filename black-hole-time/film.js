// How a Black Hole Bends Time — Farend · Stick-figure Explainer, 60 s, 1080×1920.
// One world under one camera. People are even-hose stick figures (one curve per limb, the head on the neck), their poses
// driven by damped springs. Every person lives on their OWN clock: their springs are simulated in their own time τ and sampled
// at τ(T), so near the black hole their claps, breathing and sway all slow down together, and freeze at the edge.
// Accent (#EB4A2A) means one thing: YOU and your time.
(function () {
const W = window.innerWidth || 1080, H = window.innerHeight || 1920;
const cv = document.getElementById('c'); cv.width = W; cv.height = H;
const g0 = cv.getContext('2d'); let g = g0;
const lay = document.createElement('canvas'); lay.width = W; lay.height = H; const gL = lay.getContext('2d');
const C = { paper: '#F3F0EA', ink: '#24242C', mute: '#9C978C', tint: '#E2DDD2', sig: '#EB4A2A' };
const { K, VO } = TL, DUR = TL.DUR;
const QS = new URLSearchParams(location.search);
const FROM = +(QS.get('from') ?? 0), TO = +(QS.get('to') ?? DUR);
const EN = 'Jost', M = 124;                                   // the type margin

// ---------------- math ----------------
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), lerp = (a, b, t) => a + (b - a) * t;
const seg = (t, a, b) => clamp((t - a) / (b - a)), ss = t => { t = clamp(t); return t * t * (3 - 2 * t); };
const eo = x => { x = clamp(x); return 1 - Math.pow(1 - x, 3); }, ei = x => { x = clamp(x); return x * x * x; };
const eio = x => { x = clamp(x); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
const bell = (t, a, b) => { const u = seg(t, a, b); return Math.sin(Math.PI * u) ** 2; };
const lerpZ = (a, b, u) => Math.exp(lerp(Math.log(a), Math.log(b), u));
const L2 = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t)];
const V = { add: (a, b) => [a[0] + b[0], a[1] + b[1]], sub: (a, b) => [a[0] - b[0], a[1] - b[1]], mul: (a, k) => [a[0] * k, a[1] * k],
  len: a => Math.hypot(a[0], a[1]), norm: a => { const l = Math.hypot(a[0], a[1]) || 1; return [a[0] / l, a[1] / l]; } };
function popS(tau, w = 17, z = .45) { if (tau <= 0) return 0; const wd = w * Math.sqrt(1 - z * z); return 1 - Math.exp(-z * w * tau) * (Math.cos(wd * tau) + z * w / wd * Math.sin(wd * tau)); }
function mulberry(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const hexv = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const mix = (a, b, t) => { const A = hexv(a), B = hexv(b); return 'rgb(' + A.map((v, i) => Math.round(lerp(v, B[i], clamp(t)))).join(',') + ')'; };

// ---------------- paper: one flat warm tone with a ±3-level matte grain, drawn once ----------------
let paperC = null;
function paper() {
  if (!paperC) {
    paperC = document.createElement('canvas'); paperC.width = W; paperC.height = H;
    const x = paperC.getContext('2d'); x.fillStyle = C.paper; x.fillRect(0, 0, W, H);
    const id = x.getImageData(0, 0, W, H), d = id.data, r = mulberry(11);
    for (let i = 0; i < d.length; i += 4) { const n = (r() + r() - 1) * 3; d[i] += n; d[i + 1] += n; d[i + 2] += n; }
    x.putImageData(id, 0, 0);
  }
  g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(paperC, 0, 0);
}

// ---------------- the well: the ground line itself, bent into terraces that plunge at the edge ----------------
// u = distance from the centre line; y grows downward. Footholds (gentle shelves) where people stand, steep drops between.
const RIM = 770, THROAT = 125, HORIZON = 1140, DEEP = 7000;
const ST = { you: 190, f4: 310, f3: 445, f2: 610 };
const KN = [[163, 1035.4, -.2], [217, 1024.6, -.2], [282, 687, -.25], [338, 673, -.25], [417, 395.6, -.2], [473, 384.4, -.2],
  [582, 164.2, -.15], [638, 155.8, -.15], [770, 0, 0]];
const LIP = { u0: 163, y0: 1035.4, u1: THROAT, y1: 1120 };
function profY(u) {                                           // full-depth profile (amt = 1)
  if (u >= RIM) return 0;
  if (u <= KN[0][0]) {                                        // the lip: a quarter ellipse into the vertical wall
    const s = clamp((LIP.u0 - u) / (LIP.u0 - LIP.u1), 0, 1), th = Math.asin(s);
    return LIP.y1 - (LIP.y1 - LIP.y0) * Math.cos(th);
  }
  let i = 0; while (i < KN.length - 2 && u > KN[i + 1][0]) i++;
  const [u0, y0, m0] = KN[i], [u1, y1, m1] = KN[i + 1], h = u1 - u0, t = (u - u0) / h, t2 = t * t, t3 = t2 * t;
  return (2 * t3 - 3 * t2 + 1) * y0 + (t3 - 2 * t2 + t) * h * m0 + (-2 * t3 + 3 * t2) * y1 + (t3 - t2) * h * m1;
}
const profSlope = u => (profY(u + .5) - profY(u - .5));       // dy/du (negative on the walls)
// how open the well is at film second T (0 flat → 1 full)
function amtAt(T) {
  if (T < K.flat0) return eio(seg(T, K.sag, 1.05));
  if (T < K.drop0) return 1 - eio(seg(T, K.flat0, K.flat1));
  return eio(seg(T, K.drop0, K.drop1));
}
const groundY = (x, T) => amtAt(T) * profY(Math.abs(x));
function wallPts(T) {                                         // right wall polyline from far out to the deep throat
  const a = amtAt(T), P = [[2600, 0], [RIM, 0]];
  for (let u = RIM; u > KN[0][0]; u -= 2) P.push([u, a * profY(u)]);
  for (let i = 0; i <= 24; i++) { const th = Math.PI / 2 * i / 24;
    P.push([LIP.u0 - (LIP.u0 - LIP.u1) * Math.sin(th), a * (LIP.y1 - (LIP.y1 - LIP.y0) * Math.cos(th))]); }
  P.push([THROAT, a * LIP.y1 + DEEP * a * a * a]);
  return P;
}
// arc-length table along the right wall (amt = 1) for the slide in the hook
const SLIDE = (() => { const P = []; for (let u = 755; u >= ST.you; u -= 1) P.push([u, profY(u)]);
  const Ls = [0]; for (let i = 1; i < P.length; i++) Ls.push(Ls[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
  return { P, Ls, len: Ls[Ls.length - 1] }; })();
function slideU(f) { const L = f * SLIDE.len; let lo = 0, hi = SLIDE.Ls.length - 1;
  while (hi - lo > 1) { const m = (lo + hi) >> 1; if (SLIDE.Ls[m] < L) lo = m; else hi = m; }
  const k = (L - SLIDE.Ls[lo]) / Math.max(1e-6, SLIDE.Ls[hi] - SLIDE.Ls[lo]); return lerp(SLIDE.P[lo][0], SLIDE.P[hi][0], k); }

// ---------------- skeleton (figure height = 1; angle a → direction (sin a, cos a), 0 = down) ----------------
const GEO = { thigh: .215, shin: .215, hipH: .42, spine: .285, sh: .065, upper: .18, fore: .155, headR: .112, stance: .09 };
const S0 = 280;
const rest = () => ({ hx: 0, hy: 0, lean: 0, bend: 0, head: 0, la: -.56, lb: .24, ra: .56, rb: -.24, lfx: 0, lfy: 0, rfx: 0, rfy: 0, cw: 0, hdx: 0, hdy: 0 });
const KEYS = Object.keys(rest());
const dirv = a => [Math.sin(a), Math.cos(a)];
function ik(Hp, F, L1, L2, side) {
  let dx = F[0] - Hp[0], dy = F[1] - Hp[1], d = Math.hypot(dx, dy); const m = (L1 + L2) * .9995;
  if (d > m) { F = [Hp[0] + dx / d * m, Hp[1] + dy / d * m]; dx = F[0] - Hp[0]; dy = F[1] - Hp[1]; d = m; }
  const a = (L1 * L1 - L2 * L2 + d * d) / (2 * d), h = Math.sqrt(Math.max(0, L1 * L1 - a * a));
  const px = Hp[0] + a * dx / d, py = Hp[1] + a * dy / d; let nx = -dy / d, ny = dx / d;
  if (nx * side < 0) { nx = -nx; ny = -ny; }
  return [[px + nx * h, py + ny * h], F];
}
function elbowD(Sh, Hn, L1, L2, out) {                        // two-bone arm, elbow bent towards `out`
  let dx = Hn[0] - Sh[0], dy = Hn[1] - Sh[1], d = Math.hypot(dx, dy) || 1e-6;
  if (d >= L1 + L2) return [Sh[0] + dx * L1 / (L1 + L2), Sh[1] + dy * L1 / (L1 + L2)];
  const a = (L1 * L1 - L2 * L2 + d * d) / (2 * d), h = Math.sqrt(Math.max(0, L1 * L1 - a * a));
  let nx = -dy / d, ny = dx / d; if (nx * out[0] + ny * out[1] < 0) { nx = -nx; ny = -ny; }
  return [Sh[0] + a * dx / d + nx * h, Sh[1] + a * dy / d + ny * h];
}
function ctrl(A, B, E, k) { const m = [(A[0] + E[0]) / 2, (A[1] + E[1]) / 2]; return [B[0] + (B[0] - m[0]) * k, B[1] + (B[1] - m[1]) * k]; }
const qpt = (A, Q, E, t) => { const s = 1 - t; return [s * s * A[0] + 2 * s * t * Q[0] + t * t * E[0], s * s * A[1] + 2 * s * t * Q[1] + t * t * E[1]]; };
// joints in the figure's own frame (feet base at the origin, y down); sep = clap opening (1 open … 0 hands together)
function localJ(p, S, sep, stance) {
  const Hp = [p.hx * S, -(GEO.hipH - p.hy) * S];
  const sd = [Math.sin(p.lean), -Math.cos(p.lean)];
  const N = [Hp[0] + sd[0] * GEO.spine * S, Hp[1] + sd[1] * GEO.spine * S];
  const mid = [(Hp[0] + N[0]) / 2, (Hp[1] + N[1]) / 2], perp = [-sd[1], sd[0]];
  const Cc = [mid[0] + perp[0] * p.bend * S, mid[1] + perp[1] * p.bend * S];
  const u = 1 - GEO.sh / GEO.spine;
  const Sh = [(1 - u) * (1 - u) * Hp[0] + 2 * (1 - u) * u * Cc[0] + u * u * N[0], (1 - u) * (1 - u) * Hp[1] + 2 * (1 - u) * u * Cc[1] + u * u * N[1]];
  const lag = clamp(p.hdx / GEO.headR * .9, -.35, .35);
  const ha = p.lean + p.head + lag, Hd = [N[0] + Math.sin(ha) * GEO.headR * S, N[1] - Math.cos(ha) * GEO.headR * S];
  const arm = (a, b, side) => {
    const E0 = [Sh[0] + Math.sin(a) * GEO.upper * S, Sh[1] + Math.cos(a) * GEO.upper * S];
    const sH = [E0[0] + Math.sin(a + b) * GEO.fore * S, E0[1] + Math.cos(a + b) * GEO.fore * S];
    const cH = [Sh[0] + side * (.012 + .19 * sep) * S, Sh[1] + (.13 - .1 * sep) * S];
    const Hn = L2(sH, cH, p.cw);
    return [elbowD(Sh, Hn, GEO.upper * S, GEO.fore * S, [side, .45]), Hn];
  };
  const st = stance ?? GEO.stance;
  const fL = [(-st + p.lfx) * S, -p.lfy * S], fR = [(st + p.rfx) * S, -p.rfy * S];
  return { Hp, N, Cc, Sh, Hd, aL: arm(p.la, p.lb, -1), aR: arm(p.ra, p.rb, 1),
    lL: ik(Hp, fL, GEO.thigh * S, GEO.shin * S, -1), lR: ik(Hp, fR, GEO.thigh * S, GEO.shin * S, 1), clapPt: [Sh[0], Sh[1] + .095 * S] };
}

// ---------------- the cast ----------------
// x: where they stand (world); rot from the slope under them. appear: pop-up time. Child grows during the fast-forward.
const CAST = ['you', 'f4', 'f3', 'f2', 'friend', 'child', 'adult2'];
const P = {
  you:    { seed: 1, col: C.sig, fill: C.sig },
  f4:     { seed: 2, x: ST.f4, appear: K.pops[0] },
  f3:     { seed: 3, x: ST.f3, appear: K.pops[1] },
  f2:     { seed: 4, x: ST.f2, appear: K.pops[2] },
  friend: { seed: 5, x: 895 },
  child:  { seed: 7, x: 995, appear: K.child },
  adult2: { seed: 6, x: 1105, appear: K.adult2 },
};
const RATE = { f2: .8, f3: .6, f4: .42, you: .33 };          // clock rates seen from far away, on each shelf
const YOU_HOOK_X = 755, YOU_LAND_X = 755;

// ---------------- clocks: τ_i(T), each person's own time ----------------
// Outside view until the dive; from the dive to the landing, "your view": you run at 1, everyone outside runs fast.
let YOU_SLOW = { s0: K.slow0, p: 1.5 };
function boost(T) { return 1 + 3.2 * ss(seg(T, K.ff0, K.ff0 + 3.2)); }
function rate(id, T) {
  const pov = T >= K.diveHit && T < K.land;
  const dropK = ss(seg(T, K.drop0, K.drop1));
  if (id === 'you') {
    if (pov || T >= K.land) return 1;
    if (T < K.drop0) return 1;
    let r = lerp(1, RATE.you, dropK);
    if (T >= YOU_SLOW.s0) r = RATE.you * Math.pow(1 - eio(seg(T, YOU_SLOW.s0, K.freeze)), YOU_SLOW.p);
    return Math.max(0, r);
  }
  if (id in RATE) {                                           // the three on the shelves
    if (pov) return Math.min(14, RATE[id] / RATE.you * boost(T));
    return T < K.drop0 ? 1 : lerp(1, RATE[id], dropK);
  }
  if (pov) return Math.min(14, 1 / RATE.you * boost(T));      // friend, child, adult2 on the flat
  return 1;
}
const CLK = {};
const T0S = -1.5, T1S = 61.5, CDT = 1 / 480;
function buildClocks() {
  const n = Math.ceil((T1S - T0S) / CDT) + 1;
  for (const id of CAST) {
    const a = new Float64Array(n); let tau = T0S;
    for (let k = 0; k < n; k++) { a[k] = tau; const T = T0S + k * CDT; tau += rate(id, T + CDT / 2) * CDT; }
    // anchor so that τ(11.0) = 11.0 exactly (the first unison clap)
    const k11 = Math.round((K.clap0 - T0S) / CDT), off = K.clap0 - a[k11];
    for (let k = 0; k < n; k++) a[k] += off;
    CLK[id] = a;
  }
}
function tauAt(id, T) { const a = CLK[id], f = (T - T0S) / CDT, k = clamp(Math.floor(f), 0, a.length - 2); return lerp(a[k], a[k + 1], f - k); }
function Tof(id, tau) {                                       // film time when id's clock reads tau (first time)
  const a = CLK[id]; let lo = 0, hi = a.length - 1;
  if (tau <= a[0]) return T0S; if (tau >= a[hi]) return T1S;
  while (hi - lo > 1) { const m = (lo + hi) >> 1; if (a[m] < tau) lo = m; else hi = m; }
  return T0S + (lo + (tau - a[lo]) / Math.max(1e-12, a[hi] - a[lo])) * CDT;
}
// tune your slow-down so that you freeze mid-swing, hands closing in on a clap (phase FREEZE_PH)
const FREEZE_PH = -.09;
function tuneFreeze() {
  let best = null;
  for (let s0 = 25.8; s0 <= 27.4; s0 += .02) for (let p = .9; p <= 2.6; p += .05) {
    YOU_SLOW = { s0, p }; let tau = K.clap0;
    for (let T = K.clap0; T < K.freeze + 1; T += 1 / 240) tau += rate('you', T + 1 / 480) / 240;
    const ph = tau - Math.round(tau), e = Math.abs(ph - FREEZE_PH) * 10 + Math.abs(s0 - K.slow0) * .2 + Math.abs(p - 1.5) * .05;
    if (!best || e < best.e) best = { s0, p, ph, e };
  }
  return best;
}
function clapPhase(tau) { let ph = tau - Math.round(tau); return ph; }   // −.5 … .5, 0 = hands meet
function sepOf(ph) {
  if (ph < 0) { if (ph < -.2) return 1 + .12 * bell(ph, -.36, -.2); return ss(-ph / .2); }
  return ph < .24 ? eo(ph / .24) * (1 + .05 * Math.sin(ph / .24 * Math.PI)) : 1;
}

// ---------------- springs, simulated in each person's own time ----------------
const SPR = { hx: [20, .8], hy: [24, .62], lean: [13, .6], bend: [12, .55], head: [9, .42], la: [13, .58], ra: [13, .58], lb: [9.5, .46], rb: [9.5, .46],
  lfx: [30, .85], lfy: [30, .85], rfx: [30, .85], rfy: [30, .85], cw: [11, .95] };
const HEADSPR = [16, .38];
function idle(seed, t, p = rest()) {
  const ph = seed * 1.93 + .4;
  p.hx += .004 * Math.sin(t * 1.25 + ph); p.lean += .012 * Math.sin(t * 1.05 + ph * 1.3);
  p.hy += .004 * (.5 + .5 * Math.sin(t * 2.1 + ph)); p.la -= .03 * Math.sin(t * 1.5 + ph); p.ra += .03 * Math.sin(t * 1.5 + ph + .7);
  p.head += .04 * Math.sin(t * .7 + ph * 2.1);
  return p;
}
const UP = { la: -2.3, lb: -.45, ra: 2.3, rb: .45 };
// target pose of person id at own time tau (film time Tf = Tof(id, tau) for scheduled moments)
function target(id, tau) {
  const T = Tof(id, tau), p = idle(P[id].seed, tau);
  const clapping = (on, off) => { p.cw = (T >= on && T < off) ? 1 : 0; };
  if (id === 'you') {
    clapping(K.ready, K.crouch - .45);
    if (T < K.letgo + .1) { p.lean += .02; p.head += .06; }
    // let go: startle as the ground tips, then the slide (arms up, knees soft, leaning back uphill)
    const tip = ss(seg(T, K.sag + .1, K.letgo));
    p.lean += .10 * tip * (1 - seg(T, K.slide0, K.slide0 + .2)); p.head += .12 * tip;
    if (T >= K.slide0 - .08 && T < K.slide1) { Object.assign(p, UP); p.hy += .035; p.lean += .16; p.head += .1; p.lfx = .03; p.rfx = .05; }
    // landing on the shelf: knees take it, arms out, then stand and look up at the friend
    const ld = bell(T, K.slide1 - .02, K.slide1 + .38); p.hy += .03 * ld; p.la -= .5 * ld; p.ra += .5 * ld;
    if (T >= K.slide1 + .3 && T < K.flat0) { p.head += .16 * ss(seg(T, K.slide1 + .3, K.slide1 + .8)); p.lean += .04; }
    // ride up as the well flattens: a little wobble
    p.lean += .05 * bell(T, K.flat0, K.flat1) * Math.sin(T * 9);
    // climb out: crouch (anticipation), launch with arms up, tuck in the air, land soft
    const cr = bell(T, K.crouch, K.launch + .02); p.hy += .045 * cr; p.la += .35 * cr; p.ra -= .35 * cr; p.lb += .2 * cr; p.rb -= .2 * cr;
    if (T >= K.launch && T < K.land) { Object.assign(p, UP); const air = seg(T, K.launch, K.land); p.hy -= .02; p.lfy = .12 * bell(air, .2, 1); p.rfy = .12 * bell(air, .25, 1); p.lfx = .05; p.rfx = -.02; p.lean = -.08 * Math.sin(Math.PI * air); }
    const lnd = bell(T, K.land - .02, K.land + .42); p.hy += .028 * lnd; p.la -= .55 * lnd; p.ra += .55 * lnd;
    // the ending: look at the friend, reach with the right hand (the link takes over from the clasp)
    if (T >= K.land + .3) { p.head += .12 * ss(seg(T, K.land + .3, K.land + .8)); p.lean += .03 * ss(seg(T, K.land + .3, K.land + .8)); }
    p.lean -= .03 * bell(T, K.reach - .1, K.clasp - .15);
    return p;
  }
  if (id === 'friend') {
    clapping(K.ready, K.claspKid - .35);
    if (T < K.letgo + .1) { p.lean -= .02; p.head -= .06; }
    // watches you slide away: lean and look down-left
    const watch = ss(seg(T, K.letgo, K.letgo + .5)) * (1 - ss(seg(T, K.flat0, K.flat1)));
    p.lean -= .06 * watch; p.head -= .22 * watch; p.la -= .15 * watch;
    // ten years: a slight stoop, knees a bit softer, head lower (grows through the fast-forward)
    const age = ss(seg(T, K.ff0 + .5, K.ff1 - .4)); p.hy += .02 * age; p.bend -= .03 * age; p.head += .08 * age; p.lean -= .02 * age;
    // everyone turns to face you
    const tn = ss(seg(T, K.turn0, K.turn0 + .55)); p.lean -= .07 * tn; p.head -= .18 * tn; p.hx -= .01 * tn;
    return p;
  }
  if (id === 'child' || id === 'adult2') {
    const k = id === 'child' ? 1 : 2, tn = ss(seg(T, K.turn0 + .12 * k, K.turn0 + .12 * k + .55));
    p.lean -= .1 * tn; p.head -= .22 * tn; p.hx -= .015 * tn;
    if (id === 'child') { p.head -= .1 * ss(seg(T, K.child + .3, K.child + .7)) * (1 - ss(seg(T, K.claspKid, K.claspKid + .5))); }
    return p;
  }
  // f2 f3 f4: pop up between you and the friend, look towards you, clap
  clapping(K.ready + .05 * (id === 'f3') + .1 * (id === 'f2'), K.land + .3);
  { const tn = ss(seg(T, K.turn0 + .3, K.turn0 + .85)); p.head -= .16 * tn; p.lean -= .04 * tn; }
  const ap = P[id].appear, L = ss(seg(T, ap + .1, ap + .35)) * (1 - ss(seg(T, K.ready - .3, K.ready)));
  p.head -= .16 * L; p.lean -= .03 * L;
  // ride down as the well opens: arms out for balance, a small crouch
  const dr = bell(T, K.drop0 - .05, K.drop1 + .3); p.hy += .02 * dr; p.lean += .06 * dr * (id === 'f4' ? 1.2 : 1);
  return p;
}
const SIM = {};
function simulate(id) {
  const a = CLK[id], tau0 = a[0], tau1 = a[a.length - 1], dt = 1 / 1200, every = 5;
  const p = target(id, tau0), v = {}; for (const k in p) v[k] = 0;
  const rigidHead = q => { const hy = GEO.hipH - q.hy; return [q.hx + Math.sin(q.lean) * GEO.spine + Math.sin(q.lean + q.head) * GEO.headR, hy + Math.cos(q.lean) * GEO.spine]; };
  let hp = null, hv = [0, 0]; const out = [];
  let step = 0, Tc = T0S;
  for (let t = tau0; t <= tau1 + 1e-9; t += dt, step++) {
    if (step % every === 0) out.push({ ...p });
    const tg = target(id, t);
    for (const k in SPR) { const [w, z] = SPR[k]; const acc = w * w * (tg[k] - p[k]) - 2 * z * w * v[k]; v[k] += acc * dt; p[k] += v[k] * dt; }
    const R = rigidHead(p); if (!hp) hp = [...R];
    const [w, z] = HEADSPR;
    for (let q = 0; q < 2; q++) { const acc = w * w * (R[q] - hp[q]) - 2 * z * w * hv[q]; hv[q] += acc * dt; hp[q] += hv[q] * dt; }
    p.hdx = clamp(hp[0] - R[0], -.03, .03); p.hdy = clamp(hp[1] - R[1], -.03, .03);
  }
  SIM[id] = { tau0, rate: 240, frames: out };
}
function poseAt(id, T) {
  const s = SIM[id], tau = tauAt(id, T), f = (tau - s.tau0) * s.rate, i = clamp(Math.floor(f), 0, s.frames.length - 2), u = clamp(f - i);
  const A = s.frames[i], B = s.frames[i + 1], q = {};
  for (const k of KEYS) q[k] = lerp(A[k], B[k], u);
  return q;
}

// ---------------- where people are ----------------
function placeOf(id, T) {
  const e = P[id];
  if (id === 'you') {
    if (T < K.slide0) return { x: YOU_HOOK_X, y: groundY(YOU_HOOK_X, T), rotK: .6 };
    if (T < K.slide1) { const f = seg(T, K.slide0, K.slide1), e2 = Math.pow(ss(f), 1.25);
      const u = slideU(clamp(e2)), x = u; return { x, y: groundY(x, T), rotK: .45 }; }
    if (T < K.launch) return { x: ST.you, y: groundY(ST.you, T), rotK: .6 };
    if (T < K.land) {                                       // the leap: one big arc out of the well
      const f = seg(T, K.launch, K.land), x0 = ST.you, y0 = groundY(ST.you, T), x1 = YOU_LAND_X, y1 = groundY(YOU_LAND_X, T);
      const ex = lerp(f, eio(f), .35), x = lerp(x0, x1, ex), apex = Math.min(y0, y1) - 120, y = lerp(y0, y1, f) - (lerp(y0, y1, f) - apex) * Math.sin(Math.PI * Math.pow(f, .82));
      return { x, y: Math.min(y, groundY(x, T) - 0), rotK: .6 * (1 - ss(f * 1.4)), air: true };
    }
    return { x: YOU_LAND_X, y: groundY(YOU_LAND_X, T), rotK: .6 };
  }
  return { x: e.x, y: groundY(e.x, T), rotK: .6 };
}
function sizeOf(id, T) {
  if (id === 'child') return S0 * lerp(.34, .6, ss(seg(T, K.child, K.ff1 - .3)));
  if (id === 'adult2') return S0 * .97;
  return S0;
}

// ---------------- camera ----------------
// Frames are authored as "this world point sits at this screen point at this zoom". The subjects always sit above the
// caption band (y ≈ 1320), text blocks in the open upper-left of the frame.
const frameAt = (wp, sp, z) => [wp[0] - (sp[0] - W / 2) / z, wp[1] - (sp[1] - H / 2) / z, z];
const YOU_ST = [ST.you, profY(ST.you)];
const CAM = {
  open:  frameAt([827, 0], [540, 1180], 1.9),                // the pair, holding hands
  wide:  frameAt(YOU_ST, [235, 1250], .8),                   // the whole well: you at the bottom, the friend on the rim
  row:   frameAt([545, 0], [540, 1180], 1.05),               // flat ground, everyone in a row
  head:  frameAt([895, 0], [760, 1210], 1.9),                // the friend, head to feet
  low:   frameAt(YOU_ST, [640, 1060], 1.8),                  // you, at the edge
  povUp: frameAt(YOU_ST, [250, 1245], .79),
  end:   frameAt([930, 0], [540, 1050], 1.3),                // back on the rim, hand in hand
  card:  frameAt([930, 0], [540, 1075], 1.24),
};
CAM.pov = CAM.wide;
function camMix(a, b, u) { return [lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerpZ(a[2], b[2], u)]; }
function headWorld(T) { const J = personJ('you', T); return J ? J.head : [0, 0]; }
function camAt(T) {
  if (T < K.camWide0) return CAM.open;
  if (T < K.camWide1) {                                      // follow you down the slide while pulling out to the whole well
    const u = eio(seg(T, K.camWide0, K.camWide1)), z = lerpZ(CAM.open[2], CAM.wide[2], u);
    const pl = placeOf('you', T), s0 = toScreen(CAM.open, [YOU_HOOK_X, 0]), sp = L2(s0, [235, 1250], u);
    return frameAt([pl.x, pl.y], sp, z);
  }
  if (T < K.flat0) return CAM.wide;
  if (T < 7.7) return camMix(CAM.wide, CAM.row, eio(seg(T, K.flat0, 7.7)));
  if (T < K.camPit0) return camMix(CAM.row, frameAt([545, 0], [540, 1185], 1.06), seg(T, 7.7, K.camPit0));
  if (T < K.camPit1) return camMix(frameAt([545, 0], [540, 1185], 1.06), CAM.wide, eio(seg(T, K.camPit0, K.camPit1)));
  if (T < K.camHead0) return camMix(CAM.wide, frameAt(YOU_ST, [238, 1250], .805), seg(T, K.camPit1, K.camHead0));
  if (T < K.camHead1) return camMix(frameAt(YOU_ST, [238, 1250], .805), CAM.head, eio(seg(T, K.camHead0, K.camHead1)));
  if (T < K.camDown0) return camMix(CAM.head, frameAt([895, 0], [760, 1205], 1.95), seg(T, K.camHead1, K.camDown0));
  if (T < K.camDown1) {                                      // the crane: out to the whole well (no caption up), then in on you
    const m = K.camDown0 + 1.25;
    if (T < m) return camMix(frameAt([895, 0], [760, 1205], 1.95), CAM.wide, eio(seg(T, K.camDown0, m)));
    const u = eio(seg(T, m, K.camDown1));
    return frameAt(YOU_ST, L2([235, 1250], [640, 1060], u), lerpZ(CAM.wide[2], CAM.low[2], u));
  }
  if (T < K.dive0) return camMix(CAM.low, frameAt(YOU_ST, [640, 1062], 1.86), seg(T, K.camDown1, K.dive0));
  if (T < K.dive1) return diveCam(T);
  if (T < K.camUp0) return camMix(CAM.pov, CAM.povUp, eio(seg(T, K.ff0, K.ff1)));
  if (T < K.camUp1) {                                       // the leap: keep you off the left edge (a soft follow)
    const c = camMix(CAM.povUp, CAM.end, eio(seg(T, K.camUp0, K.camUp1)));
    const w = ss(seg(T, K.launch - .1, K.launch + .45)) * (1 - ss(seg(T, K.land - .35, K.land + .2)));
    if (w > 0) { const pl = placeOf('you', T), sx = toScreen(c, [pl.x, pl.y])[0], want = 320, k = 70;
      const sm = want + k * Math.log1p(Math.exp((sx - want) / k));      // smooth max(sx, want)
      c[0] -= w * (sm - sx) / c[2]; }
    return c;
  }
  if (T < K.clasp) return camMix(CAM.end, frameAt([930, 0], [540, 1052], 1.33), seg(T, K.camUp1, K.clasp));
  if (T < K.endText + .45) return frameAt([930, 0], [540, 1052], 1.33);
  return camMix(frameAt([930, 0], [540, 1052], 1.33), CAM.card, eio(seg(T, K.endText + .45, K.endText + 3.5)));
}
// the dive: your head keeps its place on screen while the zoom grows, then glides to the centre
function diveCam(T) {
  const u = seg(T, K.dive0, K.dive1), [cx, cy, z0] = frameAt(YOU_ST, [640, 1062], 1.86), Hc = headWorld(K.dive0);
  const s0 = [W / 2 + (Hc[0] - cx) * z0, H / 2 + (Hc[1] - cy) * z0], sc = L2(s0, [W / 2, H / 2], eio(seg(u, .1, .7)));
  const z = lerpZ(z0, 70, ei(u) * .85 + .15 * u);
  return [Hc[0] - (sc[0] - W / 2) / z, Hc[1] - (sc[1] - H / 2) / z, z];
}
const toScreen = (cam, p) => [W / 2 + (p[0] - cam[0]) * cam[2], H / 2 + (p[1] - cam[1]) * cam[2]];

// ---------------- people in world space ----------------
function personJ(id, T) {
  const e = P[id]; const sc = e.appear != null ? popS(T - e.appear) : 1; if (sc <= .01) return null;
  const S = sizeOf(id, T) * sc, pl = placeOf(id, T), p = poseAt(id, T);
  const u = Math.abs(pl.x), slope = pl.air ? 0 : amtAt(T) * profSlope(u);
  const rot = -Math.sign(pl.x) * pl.rotK * Math.atan(-slope);                  // lean into the well
  // feet on the ground: narrow the stance on a slope and let each foot find the ground
  let stance = GEO.stance;
  if (!pl.air) {
    const c = Math.cos(rot), d = stance * S * c;
    const yl = groundY(pl.x - d, T) - pl.y, yr = groundY(pl.x + d, T) - pl.y;    // + = lower than the base
    const tilt = Math.tan(rot) * d;                                             // what the lean already accounts for
    p.lfy -= (yl + tilt) / S * .9; p.rfy -= (yr - tilt) / S * .9;
    p.hy += Math.max(0, -Math.min(p.lfy, p.rfy)) * .8;
  }
  const tau = tauAt(id, T), ph = clapPhase(tau), r = rate(id, T), smear = r > 6 && p.cw > .5;
  const sep = smear ? 1 : sepOf(ph);
  const j = localJ(p, S, sep, stance);
  const c = Math.cos(rot), s = Math.sin(rot), Mw = q => [pl.x + c * q[0] - s * q[1], pl.y + s * q[0] + c * q[1]];
  const mapArm = a => [Mw(a[0]), Mw(a[1])];
  let ghost = null;
  if (smear) { const j2 = localJ(p, S, 0, stance); ghost = { aL: mapArm(j2.aL), aR: mapArm(j2.aR) }; }
  return { id, S, sc, p, rot, x: pl.x, y: pl.y, Hp: Mw(j.Hp), N: Mw(j.N), Cc: Mw(j.Cc), Sh: Mw(j.Sh), head: Mw(j.Hd),
    aL: mapArm(j.aL), aR: mapArm(j.aR), lL: [Mw(j.lL[0]), Mw(j.lL[1])], lR: [Mw(j.lR[0]), Mw(j.lR[1])],
    down: [-s, c], clapPt: Mw(j.clapPt), ph, cw: p.cw, smear, ghost, col: e.col || C.ink, fill: e.fill || C.paper };
}

// ---------------- hand-holding (one continuous curve through the clasp) ----------------
// {a, b, c: clasp time, rel?: release time, sag}
const LINKS = [
  { a: 'you', b: 'friend', c: -10, rel: K.letgo },                // the opening: holding hands, then let go
  { a: 'friend', b: 'child', c: K.claspKid },
  { a: 'child', b: 'adult2', c: K.claspAdult },
  { a: 'you', b: 'friend', c: K.clasp, reach: K.clasp - K.reach }, // the ending: reach out and take hold again
];
function linkGeo(L, T, A, B) {
  const c = L.c;
  const rd = L.reach || .3; let r = seg(T, c - rd, c); r = r < .3 ? -.10 * Math.sin(Math.PI * r / .3) : ss((r - .3) / .7);
  if (L.rel != null) r = Math.min(r, 1 - ss(seg(T, L.rel, L.rel + .32)));
  const joined = T >= c && (L.rel == null || T < L.rel);
  const down = V.norm(V.add(A.down, B.down)), S = (A.S + B.S) / 2;
  const tc = T - c, bounce = tc > 0 && joined ? .045 * Math.exp(-tc * 6) * Math.sin(tc * 21) : 0;
  const mid = V.mul(V.add(A.Sh, B.Sh), .5), Pc = V.add(mid, V.mul(down, (.17 + bounce) * S));
  const hi = L2(A.aR[1], Pc, r), hj = L2(B.aL[1], Pc, r);
  const Ei = elbowD(A.Sh, hi, GEO.upper * A.S, GEO.fore * A.S, down), Ej = elbowD(B.Sh, hj, GEO.upper * B.S, GEO.fore * B.S, down);
  let Qi = ctrl(A.Sh, Ei, hi, .8), Qj = ctrl(B.Sh, Ej, hj, .8);
  const jw = joined ? ss(seg(T, c, c + .14)) : 0;
  if (jw > 0) { const d = V.norm(V.sub(Qj, Qi)), li = V.len(V.sub(Pc, Qi)), lj = V.len(V.sub(Qj, Pc));
    Qi = L2(Qi, V.sub(Pc, V.mul(d, li)), jw); Qj = L2(Qj, V.add(Pc, V.mul(d, lj)), jw); }
  return { Si: A.Sh, Qi, hi, Sj: B.Sh, Qj, hj, Pc, joined };
}
const engaged = (L, T) => T >= L.c - (L.reach || .3) && (L.rel == null || T < L.rel + .32);

// ---------------- drawing ----------------
let CAMZ = 1;
const lwFig = J => { const scr = J.S * CAMZ; return 8 * clamp(Math.sqrt(scr / 380), .6, 1.05) * clamp(J.sc * 1.6) / CAMZ; };
function drawFigure(J, o = {}) {
  const lw = lwFig(J), hw = 7.5 / 8 * lw;
  g.save(); g.strokeStyle = J.col; g.lineCap = 'round'; g.lineJoin = 'round'; g.lineWidth = lw;
  g.beginPath();
  for (const [Kn, F] of [J.lL, J.lR]) { const Q = ctrl(J.Hp, Kn, F, .8); g.moveTo(J.Hp[0], J.Hp[1]); g.quadraticCurveTo(Q[0], Q[1], F[0], F[1]); }
  g.moveTo(J.Hp[0], J.Hp[1]); g.quadraticCurveTo(J.Cc[0], J.Cc[1], J.N[0], J.N[1]);
  const arms = [[J.aL, o.noL], [J.aR, o.noR]];
  if (J.ghost) { arms.push([J.ghost.aL, o.noL], [J.ghost.aR, o.noR]); }
  for (const [[E, Hn], skip] of arms) { if (skip) continue; const Q = ctrl(J.Sh, E, Hn, .8); g.moveTo(J.Sh[0], J.Sh[1]); g.quadraticCurveTo(Q[0], Q[1], Hn[0], Hn[1]); }
  g.stroke();
  // clap ticks: three short strokes from the meeting hands, for a moment after each clap (your ticks are accent)
  const tk = J.smear ? .6 : (J.cw > .6 && J.ph >= 0 && J.ph < .16 ? 1 - J.ph / .16 : 0);
  if (tk > 0 && !o.noL && !o.noR) {
    const up = [-J.down[0], -J.down[1]], side = [J.down[1], -J.down[0]], P0 = J.clapPt, s = J.S;
    g.strokeStyle = J.id === 'you' ? C.sig : C.ink; g.lineWidth = lw * .62; g.globalAlpha = clamp(tk * 1.4);
    g.beginPath();
    for (const k of [-1, 0, 1]) {
      const d = V.norm(V.add(V.mul(up, 1), V.mul(side, .95 * k))), r0 = (.05 + .04 * (1 - tk)) * s, r1 = r0 + .055 * s;
      // ticks sit outside the arms: start beyond the hands, to the sides and above
      const base = V.add(P0, V.mul(up, .02 * s));
      g.moveTo(base[0] + d[0] * r0 + side[0] * k * .07 * s, base[1] + d[1] * r0 + side[1] * k * .07 * s);
      g.lineTo(base[0] + d[0] * r1 + side[0] * k * .07 * s, base[1] + d[1] * r1 + side[1] * k * .07 * s);
    }
    g.stroke(); g.globalAlpha = 1;
  }
  // head: a paper disc with an ink ring (yours solid accent); in the dive it becomes a window
  const R = GEO.headR * J.S;
  g.beginPath(); g.arc(J.head[0], J.head[1], R, 0, Math.PI * 2); g.fillStyle = J.fill; g.fill();
  g.lineWidth = hw; g.strokeStyle = J.col; g.beginPath(); g.arc(J.head[0], J.head[1], R, 0, Math.PI * 2); g.stroke();
  g.restore();
}
function drawLink(L, G, A, B) {
  g.save(); g.lineCap = 'round'; g.lineJoin = 'round';
  g.strokeStyle = A.col; g.lineWidth = lwFig(A); g.beginPath(); g.moveTo(G.Si[0], G.Si[1]); g.quadraticCurveTo(G.Qi[0], G.Qi[1], G.hi[0], G.hi[1]); g.stroke();
  g.strokeStyle = B.col; g.lineWidth = lwFig(B); g.beginPath(); g.moveTo(G.hj[0], G.hj[1]); g.quadraticCurveTo(G.Qj[0], G.Qj[1], G.Sj[0], G.Sj[1]); g.stroke();
  g.restore();
}
function drawWellFill(T) {
  // below the event horizon: the one pale fill (the black hole itself)
  const a = amtAt(T);
  if (a > .02) {
    const yh = a * HORIZON;
    g.save(); g.fillStyle = C.tint; g.globalAlpha = ss(seg(a, .6, 1));
    g.fillRect(-THROAT, yh, 2 * THROAT, DEEP * a * a * a + 200); g.restore();
  }
}
function drawWell(T, cam) {
  const a = amtAt(T), Pw = wallPts(T), z = cam[2];
  g.save(); g.strokeStyle = C.mute; g.lineCap = 'round'; g.lineJoin = 'round'; g.lineWidth = 6 * clamp(Math.sqrt(z), .8, 1.25) / z;
  for (const sx of [1, -1]) { g.beginPath(); Pw.forEach((p, i) => i ? g.lineTo(sx * p[0], p[1]) : g.moveTo(sx * p[0], p[1])); g.stroke(); }
  g.restore();
  // the event horizon: a dashed line across the throat
  if (a > .9) {
    const yh = a * HORIZON, al = ss(seg(a, .9, 1));
    g.save(); g.strokeStyle = C.ink; g.globalAlpha = al; g.lineWidth = 3 / z; g.setLineDash([2 / z, 12 / z]); g.lineCap = 'round';
    g.beginPath(); g.moveTo(-THROAT, yh); g.lineTo(THROAT, yh); g.stroke(); g.restore();
  }
}
function drawPeople(T, list) {
  const J = {}; for (const id of list) J[id] = personJ(id, T);
  const hold = {}; const geos = [];
  for (const L of LINKS) { const A = J[L.a], B = J[L.b]; if (!A || !B || !engaged(L, T)) continue;
    geos.push([L, linkGeo(L, T, A, B), A, B]); hold[L.a + 'R'] = 1; hold[L.b + 'L'] = 1; }
  for (const [L, G, A, B] of geos) drawLink(L, G, A, B);
  for (const id of list) if (J[id]) drawFigure(J[id], { noL: hold[id + 'L'], noR: hold[id + 'R'] });
  return J;
}
function drawWorld(T, cam, opt = {}) {
  CAMZ = cam[2];
  const tr = () => g.setTransform(cam[2], 0, 0, cam[2], W / 2 - cam[0] * cam[2], H / 2 - cam[1] * cam[2]);
  tr(); drawWellFill(T);                                      // the pale fill goes straight onto the page
  const gm = g; g = gL; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); tr();
  drawWell(T, cam);
  const focus = opt.focus;                                    // push-in + focus shift: the others fade back to paper
  const list = CAST.filter(id => id !== 'you');
  let J = {};
  if (focus && focus.k > 0) {
    J = drawPeople(T, list.filter(id => id !== focus.id));
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'destination-out'; g.globalAlpha = .94 * focus.k;
    g.fillRect(0, 0, W, H); g.restore(); tr();
    Object.assign(J, drawPeople(T, [focus.id, 'you'].filter((v, i, a) => a.indexOf(v) === i)));
  } else J = drawPeople(T, [...list, 'you']);
  g.setTransform(1, 0, 0, 1, 0, 0);
  if (opt.knock) opt.knock(g);                                // lines give way around the caption's letters
  g = gm; g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(lay, 0, 0);
  return J;
}

// ---------------- type ----------------
let TXT = null;
function text(s, x, y, { size = 28, w = 500, col = C.ink, align = 'left', track = 0, a = 1, pass = false, id } = {}) {
  if (a <= 0) return 0;
  g.save(); g.globalAlpha = clamp(a); g.font = `${w} ${size}px ${EN}`; g.fillStyle = col; g.textAlign = align; g.textBaseline = 'alphabetic';
  g.letterSpacing = track + 'px'; g.fillText(s, x, y); const m = g.measureText(s);
  if (TXT) { const x0 = align === 'left' ? x : align === 'right' ? x - m.width : x - m.width / 2;
    TXT.push({ id: id || s, text: s, x0, y0: y - size * .8, x1: x0 + m.width, y1: y + size * .25, ...(pass ? { pass: true } : {}) }); }
  g.restore(); return m.width;
}
let T_NOW = 0;
function hud(s, x, y, o, tin, tout = 1e9, dy = 18) {
  const a = eo(seg(T_NOW, tin, tin + .4)) * (1 - seg(T_NOW, tout, tout + .3));
  if (a <= 0) return 0;
  return text(s, x, y + dy * (1 - eo(seg(T_NOW, tin, tin + .45))), { ...o, a });
}
const BIG = { size: 100, w: 600, track: -2 }, LABEL = { size: 40, w: 600, col: C.ink, track: 3 }, STMT = { size: 92, w: 600, track: -2 }, CAPS = { size: 22, w: 500, col: C.mute, track: 3 };
const LINE = { size: 36, w: 500, col: C.mute };
function leader(x0, y0, x1, y1, a) {
  if (a <= 0) return; g.save(); g.globalAlpha = a; g.strokeStyle = C.mute; g.lineWidth = 3; g.lineCap = 'round';
  g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke(); g.restore();
}
function arrowDown(x, y0, y1, a) {
  if (a <= 0) return; g.save(); g.globalAlpha = a; g.strokeStyle = C.mute; g.lineWidth = 3; g.lineCap = 'round'; g.lineJoin = 'round';
  g.beginPath(); g.moveTo(x, y0); g.lineTo(x, y1); g.moveTo(x - 11, y1 - 14); g.lineTo(x, y1); g.lineTo(x + 11, y1 - 14); g.stroke(); g.restore();
}
const YEARS = T => Math.min(10, Math.floor(10 * Math.pow(seg(T, K.ff0 + .2, K.ff1 - 1.15), 1.35) + 1e-9));
function drawHud(T, J, cam) {
  // header
  hud('FAREND  ·  HOW A BLACK HOLE BENDS TIME', M, 150, CAPS, .1, 5.8, 10);
  // the hook: two numbers, stacked in the open sky of the well (yours in accent)
  hud('1 HOUR', M - 5, 300, { ...BIG, col: C.sig }, K.hour, K.block1Out);
  hud('FOR YOU, NEAR THE EDGE', M, 346, CAPS, K.hour + .15, K.block1Out);
  hud('10 YEARS', M - 5, 470, { ...BIG, col: C.ink }, K.years, K.block1Out);
  hud('BACK HOME', M, 516, CAPS, K.years + .15, K.block1Out);
  // the rule
  hud('Gravity', M - 4, 420, STMT, K.statement, K.statementOut);
  hud('bends time.', M - 4, 522, STMT, K.statement + .12, K.statementOut);
  hud('1 clap', M - 4, 420, STMT, K.rule, K.ruleOut);
  hud('= 1 second', M - 4, 522, STMT, K.rule + .12, K.ruleOut);
  // the gradient: fast up on the rim, slow down by the edge
  hud('FAST', M, 330, LABEL, K.fastSlow, K.fastSlowOut);
  arrowDown(M + 26, 370, 880, eo(seg(T, K.fastSlow + .2, K.fastSlow + .7)) * (1 - seg(T, K.fastSlowOut, K.fastSlowOut + .3)));
  hud('SLOW', M, 950, { ...LABEL, col: C.sig }, K.fastSlow + .5, K.fastSlowOut);
  // head and feet (close-up on the friend)
  hud('+400 ns', M - 4, 330, { size: 110, w: 600, track: -2 }, K.headLab, K.headLabOut);
  hud('head vs. feet, over 80 years', M, 392, LINE, K.headLab + .15, K.headLabOut);
  hud('SEEN BY NIST CLOCKS, 2010', M, 436, { ...CAPS, size: 20 }, K.headLab + .3, K.headLabOut);
  if (J.friend && T > K.headLab - .5 && T < K.headLabOut + .4) {
    const h = toScreen(cam, J.friend.head), f = toScreen(cam, L2(J.friend.lL[1], J.friend.lR[1], .5)), a = eo(seg(T, K.headLab + .45, K.headLab + .85)) * (1 - seg(T, K.headLabOut, K.headLabOut + .3));
    const w1 = hud('HEAD', M, h[1] + 8, { ...CAPS, col: C.ink }, K.headLab + .45, K.headLabOut);
    leader(M + w1 + 18, h[1], h[0] - GEO.headR * J.friend.S * cam[2] - 18, h[1], a);
    const w2 = hud('FEET', M, f[1] - 4, { ...CAPS, col: C.ink }, K.headLab + .6, K.headLabOut);
    leader(M + w2 + 18, f[1] - 12, f[0] - 70, f[1] - 12, a);
  }
  // the edge, labelled inside the throat (moves with the world)
  if (T > K.horizonLab - .2 && T < K.dive0 + .4) {
    const p = toScreen(cam, [0, amtAt(T) * HORIZON]), a = eo(seg(T, K.horizonLab, K.horizonLab + .4)) * (1 - seg(T, K.dive0, K.dive0 + .25));
    text('EVENT HORIZON', p[0], p[1] - 22, { ...CAPS, col: C.ink, align: 'center', a });
  }
  // your view: home's count against your clock
  hud('YOUR VIEW', M, 150, { ...CAPS, col: C.sig }, K.yourView, K.camUp0);
  if (T >= K.ff0 - .1 && T < K.camUp1) {
    const y = YEARS(T), a = eo(seg(T, K.ff0, K.ff0 + .4)) * (1 - seg(T, K.camUp0 + .55, K.camUp0 + .8));
    const s = y === 0 ? '+0 YEARS' : y === 1 ? '+1 YEAR' : `+${y} YEARS`;
    text(s, M - 5, 300, { ...BIG, a, id: 'yearsCount', pass: y < 10 });
    text('BACK HOME', M, 346, { ...CAPS, a, id: 'backhome2' });
  }
  hud('YOUR CLOCK: NORMAL', M, 430, { ...CAPS, col: C.sig }, K.yourView + .5, K.crouch - .4);
  // the return: the same two numbers again
  hud('1 HOUR', M - 5, 300, { ...BIG, col: C.sig }, K.block2, K.endText - .3);
  hud('FOR YOU', M, 346, CAPS, K.block2 + .15, K.endText - .3);
  hud('10 YEARS', M - 5, 470, { ...BIG, col: C.ink }, K.block2 + .45, K.endText - .3);
  hud('FOR EVERYONE BACK HOME', M, 516, CAPS, K.block2 + .6, K.endText - .3);
  // end card
  hud('Black holes are', M - 4, 360, STMT, K.endText, 1e9);
  hud('time machines.', M - 4, 462, STMT, K.endText + .12, 1e9);
  hud('They only go forward.', M, 540, LINE, K.endText + .35, 1e9);
  hud('FAREND', M, 640, { size: 30, w: 600, col: C.ink, track: 6 }, K.endMark, 1e9);
}

// ---------------- captions: bold, word by word, in the style's place (bottom-left, accent bar, no box) ----------------
const CAP = { x: 150, base: 1458, lh: 74, size: 62, maxW: 760 };
const SPLIT = { v04: [6] };                                   // break v04 after "clapping,"
const CHUNKS = (() => {
  const out = [];
  for (const id of Object.keys(VO)) {
    const ws = (window.WORDS || {})[id] || [], t0 = VO[id], end = t0 + ((window.VDUR || {})[id] || 1.5);
    const cuts = [0, ...(SPLIT[id] || []), ws.length];
    for (let i = 0; i < cuts.length - 1; i++) {
      const W_ = ws.slice(cuts[i], cuts[i + 1]); if (!W_.length) continue;
      const a = t0 + W_[0].t0 - .04, speechEnd = i === cuts.length - 2 ? end : t0 + (W_[W_.length - 1].t1 ?? ws[cuts[i + 1]].t0);
      const prev = i ? out[out.length - 1] : null;               // a continuation takes over exactly when the first part's speech ends
      out.push({ id: id + (i ? '_' + i : ''), t0: prev ? Math.max(a, prev.speechEnd) : a, cont: !!prev, speechEnd, words: W_.map(w => ({ w: w.w, t: t0 + w.t0 - .03 })) });
    }
  }
  out.sort((a, b) => a.t0 - b.t0);
  out.forEach((c, i) => { const nx = out[i + 1] ? out[i + 1].t0 - (out[i + 1].cont ? 0 : .02) : 1e9;
    c.t1 = Math.min(nx, Math.max(c.t0 + 1.8, c.speechEnd + .6, c.speechEnd + .9)); c.text = c.words.map(w => w.w).join(' '); });
  return out;
})();
window.CHUNKS = CHUNKS;
function wrapWords(words) {
  g.save(); g.font = `700 ${CAP.size}px ${EN}`; const sp = g.measureText(' ').width;
  const lines = [[]]; let w = 0;
  for (const wd of words) { const ww = g.measureText(wd.w).width;
    if (w > 0 && w + sp + ww > CAP.maxW) { lines.push([]); w = 0; }
    wd.x = w; wd.ww = ww; lines[lines.length - 1].push(wd); w += (w > 0 ? 0 : 0) + ww + sp; }
  g.restore(); return lines;
}
CHUNKS.forEach(c => { c.lines = wrapWords(c.words); });
// what the caption shows at T: the chunk, its fade, and each word's reveal
function capState(T) {
  const c = CHUNKS.find(c => T >= c.t0 && T < c.t1); if (!c) return null;
  const out = 1 - seg(T, c.t1 - .1, c.t1), n = c.lines.length, top = CAP.base - (n - 1) * CAP.lh;
  const words = [];
  c.lines.forEach((ln, li) => ln.forEach(wd => { const k = eo(seg(T, wd.t, wd.t + .12)); if (k > 0) words.push({ w: wd.w, x: CAP.x + wd.x, y: top + li * CAP.lh + 14 * (1 - k), a: k * out }); }));
  return { c, out, n, top, words, barA: out * eo(seg(T, c.t0, c.t0 + .1)) };
}
// the world's lines stop short of the caption's letters (a knockout, not a box)
function capKnock(st) {
  return gx => {
    gx.save(); gx.globalCompositeOperation = 'destination-out'; gx.font = `700 ${CAP.size}px ${EN}`; gx.letterSpacing = '0px';
    gx.textBaseline = 'alphabetic'; gx.lineJoin = 'round'; gx.lineWidth = 30; gx.strokeStyle = '#000'; gx.fillStyle = '#000';
    for (const w of st.words) { gx.globalAlpha = clamp(w.a * 1.5); gx.strokeText(w.w, w.x, w.y); gx.fillText(w.w, w.x, w.y); }
    gx.globalAlpha = st.barA; gx.fillRect(M - 14, st.top - CAP.size * .78 - 14, 34, (st.n - 1) * CAP.lh + CAP.size * .98 + 28);
    gx.restore();
  };
}
function drawCaptions(st) {
  if (!st) return;
  const keep = TXT; TXT = null;
  g.save(); g.globalAlpha = st.barA; g.fillStyle = C.sig;
  g.fillRect(M, st.top - CAP.size * .78, 6, (st.n - 1) * CAP.lh + CAP.size * .98); g.restore();
  for (const w of st.words) text(w.w, w.x, w.y, { size: CAP.size, w: 700, col: C.ink, a: w.a });
  TXT = keep;
}

// ---------------- render ----------------
function povWorld(T, R, center) {
  // the inside of your head: your view, drawn into a round window
  const k = clamp(R / Math.hypot(W / 2, H / 2)), z = CAM.pov[2] * Math.max(.06, k);
  const cam = [CAM.pov[0] - (center[0] - W / 2) / z, CAM.pov[1] - (center[1] - H / 2) / z, z];
  g.save(); g.beginPath(); g.arc(center[0], center[1], R, 0, Math.PI * 2); g.clip();
  g.drawImage(paperC, 0, 0);
  const Tin = Math.max(T, K.diveHit + .001);
  drawWorld(Tin, cam);
  g.restore();
}
function render(T) {
  T_NOW = T;
  paper();
  const cam = camAt(T), cap = capState(T), knock = cap ? capKnock(cap) : null;
  const focusK = T >= K.camHead0 && T < K.camDown0 + 1.6 ? ss(seg(T, K.camHead0, K.camHead1)) * (1 - ss(seg(T, K.camDown0, K.camDown0 + 1.4))) : 0;
  let J;
  if (T >= K.dive0 && T < K.dive1) {
    // the dive: the world, with your head opening into your view
    const Tw = Math.min(T, K.diveHit - .001);
    J = drawWorld(Tw, cam, { knock });
    const Jy = J.you, hc = toScreen(cam, Jy.head), R = GEO.headR * Jy.S * cam[2];
    povWorld(T, Math.max(0, R - 3), hc);
    g.save(); g.strokeStyle = C.sig; g.lineWidth = Math.min(10, 7.5 * cam[2] * .4); g.beginPath(); g.arc(hc[0], hc[1], R, 0, Math.PI * 2); g.stroke(); g.restore();
  } else J = drawWorld(T, cam, focusK > 0 ? { focus: { id: 'friend', k: focusK }, knock } : { knock });
  drawHud(T, J, cam);
  drawCaptions(cap);
  // the last second: everything fades to paper
  const fo = seg(T, K.fadeOut, DUR); if (fo > 0) { g.save(); g.globalAlpha = fo; g.fillStyle = C.paper; g.fillRect(0, 0, W, H); g.restore(); }
}

// ---------------- sound events (film seconds) ----------------
function events() {
  const E = [];
  for (const id of Object.keys(VO)) E.push({ t: VO[id], type: 'vo', id });
  for (const c of CHUNKS) E.push({ t: +c.t0.toFixed(3), type: 'cap', t1: +c.t1.toFixed(3), se: +c.speechEnd.toFixed(3), text: c.text });
  // claps: integer crossings of each clock while clapping; their pitch and pan follow where they stand
  const clappers = ['you', 'f4', 'f3', 'f2', 'friend'];
  for (const id of clappers) {
    let last = Math.floor(tauAt(id, 10));
    for (let T = 10; T < DUR; T += 1 / 240) {
      const tau = tauAt(id, T), n = Math.floor(tau);
      if (n > last) { last = n;
        const J = personJ(id, T); if (!J || J.cw < .5) continue;
        const r = rate(id, T); if (r > 6) continue;
        const cam = camAt(T), s = toScreen(cam, J.clapPt), vis = s[0] > -60 && s[0] < W + 60 && s[1] > -60 && s[1] < H + 60;
        E.push({ t: +T.toFixed(4), type: 'clap', who: id, rate: +r.toFixed(3), vis: vis ? 1 : 0, pan: +clamp((s[0] - W / 2) / (W / 2), -1, 1).toFixed(2), depth: +(J.y / HORIZON).toFixed(3) });
      }
    }
  }
  E.push({ t: K.diveHit + .05, type: 'chatter', d: K.camUp0 + .3 - K.diveHit, cue: 'outside on fast-forward' });
  E.push({ t: K.sag, type: 'sag', d: .75 }, { t: K.openHit, type: 'openhit' }, { t: K.letgo, type: 'letgo' });
  E.push({ t: K.slide0, type: 'slide', d: K.slide1 - K.slide0 }, { t: K.slide1, type: 'landshelf' });
  E.push({ t: K.hour, type: 'num', n: 'hour' }, { t: K.years, type: 'num', n: 'years' });
  E.push({ t: K.flat0, type: 'flatten', d: K.flat1 - K.flat0 }, { t: K.statement, type: 'statement' });
  K.pops.forEach((t, i) => E.push({ t, type: 'pop', i }));
  E.push({ t: K.ready, type: 'ready' }, { t: K.rule, type: 'label' });
  E.push({ t: K.drop0, type: 'drop', d: K.drop1 - K.drop0 }, { t: K.fastSlow, type: 'label' });
  E.push({ t: K.camHead0, type: 'pushin', d: K.camHead1 - K.camHead0 }, { t: K.headLab, type: 'label' });
  E.push({ t: K.camDown0, type: 'crane', d: K.camDown1 - K.camDown0 }, { t: K.slow0, type: 'slow' }, { t: K.freeze, type: 'freeze' });
  E.push({ t: K.silence0, type: 'silence', d: K.silence1 - K.silence0 });
  E.push({ t: YOU_SLOW.s0, type: 'slowcurve', s0: +YOU_SLOW.s0.toFixed(3), p: +YOU_SLOW.p.toFixed(3), t1: K.freeze });
  E.push({ t: K.dive0, type: 'dive', d: K.dive1 - K.dive0 }, { t: K.diveHit, type: 'divehit' });
  for (let y = 1; y <= 10; y++) { let t = K.ff1; for (let T = K.ff0; T < K.ff1 + .5; T += 1 / 240) if (YEARS(T) >= y) { t = T; break; } E.push({ t: +t.toFixed(4), type: 'year', y }); }
  E.push({ t: K.adult2, type: 'pop2', who: 'adult2' }, { t: K.child, type: 'pop2', who: 'child' });
  E.push({ t: K.claspKid, type: 'clasp', soft: 1 }, { t: K.claspAdult, type: 'clasp', soft: 1 });
  E.push({ t: K.crouch, type: 'crouch' }, { t: K.launch, type: 'launch', d: K.land - K.launch }, { t: K.land, type: 'land' });
  E.push({ t: K.block2, type: 'num', n: 'hour2' });
  [0, .12, .24].forEach((d, i) => E.push({ t: K.turn0 + d, type: 'turn', i }));
  E.push({ t: K.reach - .3, type: 'reach' }, { t: K.clasp, type: 'clasp', final: 1 });
  E.push({ t: K.quiet0, type: 'quiet', d: K.quiet1 - K.quiet0 });
  E.push({ t: K.endText, type: 'endtext' }, { t: K.endMark, type: 'endmark' });
  // the score's grid (cue map)
  for (const [n, t] of Object.entries({ hook: 0, rule: K.flat0, claps: 10.0, well: K.drop0, head: K.camHead0, descent: K.slow0, freeze: K.freeze, pov: K.diveHit, ff: K.ff0, leap: K.launch, land: K.land, clasp: K.clasp, end: K.endText }))
    E.push({ t, type: 'cue', name: n });
  return E.sort((a, b) => a.t - b.t);
}

// ---------------- build ----------------
buildClocks();
// pick the slow-down that freezes you a hair before a clap
{ const best = tuneFreeze(); YOU_SLOW = { s0: best.s0, p: best.p }; buildClocks(); window.FREEZE = { ...best, tau: tauAt('you', K.freeze + 1) }; }
for (const id of CAST) simulate(id);

window.DUR = TO - FROM;
window.render = t => render(FROM + t);
window.EV = events().filter(e => e.t >= FROM - 1e-6 && e.t <= TO + 1e-6).map(e => ({ ...e, t: +(e.t - FROM).toFixed(4) }));
window.TEXTS = t => { TXT = []; window.render(t); const o = TXT; TXT = null; return o.filter(o => o.x1 > 0 && o.x0 < W); };
window.DEBUG = { tauAt, rate, CLK, personJ, camAt, CHUNKS };
Promise.all([document.fonts.load(`600 40px ${EN}`), document.fonts.load(`500 40px ${EN}`), document.fonts.load(`700 40px ${EN}`)])
  .then(() => { CHUNKS.forEach(c => { c.lines = wrapWords(c.words); }); window.render(0); window.READY = true; });
})();
