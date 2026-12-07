// story.js — the single source of truth: tempo grid, voice starts, shots, key moments, caption phrases.
// 144 BPM, 4/4: one beat = 10 frames at 24 fps (5/12 s), one bar = 5/3 s; the film is 36 bars = 60.0 s.
export const BPM = 144, BEAT = 60 / BPM, BAR = BEAT * 4;
export const b = n => n * BEAT;                       // beat n from the start (0-based, may be fractional)
export const DUR = b(144);                            // 60.0 s
export const q = t => Math.floor(t * 12 + 1e-6) / 12; // characters on twos
export const beats = t => t / BEAT;
export const breath = t => Math.cos(beats(q(t)) * Math.PI * 2);   // one extreme per beat, sampled on twos

// voice line starts (s), on beats of the grid (TREATMENT.md §6)
export const VO = { v01: .2, v02: b(10), v03: b(20), v04: b(26), v05: b(34), v06: b(42), v07: b(55), v08: b(62), v09: b(71), v10: b(83), v11: b(88), v12: b(102), v13: b(116), v14: b(122), v15: b(130) };

// shots: [start, end, name, caption position 'b' | 't']
export const SHOTS = [
  [0, b(3), 'engineX', 'b'],          // 1  the chalk X on a spotless engine
  [b(3), b(6), 'jawDrop', 'b'],       // 2  the officers' jaws drop
  [b(6), b(10), 'stage', 'b'],        // 3  the whole plane, Wald by the engine, officers fuming
  [b(10), b(17), 'skyTilt', 'b'],     // 4  planes limp home; tilt down with the lead plane
  [b(17), b(21), 'landing', 'b'],     // 5  trucking beside the bouncing landing
  [b(21), b(22.5), 'insWing', 'b'],   // 6  "wings"
  [b(22.5), b(24), 'insTail', 'b'],   // 7  "the tail"
  [b(24), b(26), 'insBody', 'b'],     // 8  "the body"
  [b(26), b(34), 'board', 'b'],       // 9  "Easy! Armor the holes!"
  [b(34), b(41), 'heavy', 't'],       // 10 the overloaded plane sags
  [b(41), b(47), 'waldWalk', 'b'],    // 11 Wald walks in
  [b(47), b(55), 'glasses', 'b'],     // 12–13 his glasses; the band stop freezes everything
  [b(55), b(61), 'circles', 'b'],     // 14 "No. The armor goes where the holes aren't."
  [b(61), b(66), 'laugh', 'b'],       // 15 the officers laugh
  [b(66), b(71), 'rap', 'b'],         // 16 the General raps the clean engine
  [b(71), b(80), 'question', 'b'],    // 17 Wald turns to us
  [b(80), b(88), 'apron', 'b'],       // 18 silence; the empty spots; "They never came home."
  [b(88), b(101), 'transform', 'b'],  // 19 the holes fly to the missing planes
  [b(101), b(112), 'ballroom', 'b'],  // 20 iris to the lottery winners
  [b(112), b(116), 'yes', 'b'],       // 21 "Everyone says yes!"
  [b(116), b(122), 'queue', 't'],     // 22 pull back out of the door to the queue in the rain
  [b(122), b(132), 'title', 'b'],     // 23 SURVIVORSHIP BIAS drops in
  [b(132), b(144), 'ending', 'b'],    // 24 the armoured engine, the chalk iris
];
export const shotAt = t => SHOTS.find(s => t >= s[0] && t < s[1]) || SHOTS[SHOTS.length - 1];

// key moments (s)
export const K = {
  x1: b(.5), x2: b(1.5),                       // chalk strokes of the X (each lands on a beat)
  jaw: b(3.5),
  tag1943: b(10.5),
  touch: b(19.5), bounce: [b(18), b(19), b(19.5), b(20)],
  poke: b(21.4), beams: b(22.8), wince: b(24.6),
  slapBoard: b(29), workers: b(30), hammer: [b(31), b(31.5), b(32), b(32.5), b(33), b(33.5)],
  sag: b(36), hop: b(38), thunk: b(39),
  steps: [b(41.5), b(42.5), b(43.5), b(44.5), b(45.5)], stopWalk: b(46),
  glances: [b(48), b(48.5), b(49.5), b(50), b(51), b(51.5), b(52)],
  stop1: b(53), go1: b(55),
  circle1: b(57.4), circle2: b(58.6),
  guffaw: b(61.3), clank: b(69),
  turn: b(72), stop2: b(80), go2: b(83),
  lift: b(88.4), lands: [b(90), b(90.5), b(91), b(91.5), b(92), b(92.5), b(93), b(93.5), b(94)], morph: b(94.5), thumbs: b(98.3), flyOff: b(99),
  iris0: b(100.3), iris1: b(101.5),
  ask: b(108), lean: b(112), yes: b(114.5),
  pullOut: b(116), slam: b(120),
  drop: b(121), land: b(122), flyOut: b(131.2),
  wink: b(137), chalk0: b(138), chalk1: b(140), close0: b(140), close1: b(143), dotOut: b(143.4),
};

// caption phrases: where each voice line splits (word index), and words shown differently from what is spoken
const SPLIT = { v01: [8], v02: [3], v04: [5], v05: [4], v06: [4], v08: [3], v09: [1], v11: [9], v12: [8, 13], v15: [5] };
const SHOWN = { v02: { 2: 'II.' } };
export function chunks(WORDS, VDUR) {
  const out = [];
  for (const id of Object.keys(VO)) {
    const ws = WORDS[id] || [], t0 = VO[id], end = t0 + (VDUR[id] || 1.5), cuts = [0, ...(SPLIT[id] || []), ws.length];
    for (let i = 0; i < cuts.length - 1; i++) {
      const W_ = ws.slice(cuts[i], cuts[i + 1]); if (!W_.length) continue;
      const a = t0 + W_[0].t0 - .04, speechEnd = i === cuts.length - 2 ? end : t0 + W_[W_.length - 1].t1;
      const prev = i ? out[out.length - 1] : null;   // a continuation takes over exactly when the previous part's speech ends
      out.push({ id: id + (i ? '_' + i : ''), line: id, t0: prev ? Math.max(a, prev.speechEnd) : a, cont: !!prev, speechEnd,
        words: W_.map((w, j) => ({ w: (SHOWN[id] || {})[cuts[i] + j] || w.w, t: t0 + w.t0 - .03 })) });
    }
  }
  out.sort((x, y) => x.t0 - y.t0);
  out.forEach((c, i) => { const nx = out[i + 1] ? out[i + 1].t0 - (out[i + 1].cont ? 0 : .02) : DUR;
    c.t1 = Math.min(nx, Math.max(c.t0 + 1.8, c.speechEnd + .6, c.speechEnd + .9)); c.text = c.words.map(w => w.w).join(' '); });
  return out;
}
