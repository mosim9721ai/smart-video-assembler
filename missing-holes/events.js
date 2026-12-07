// events.js — every sound cue the mixer needs, from the same timeline as the picture (→ window.EV → events.json)
import { b, K, VO, SHOTS, BEAT } from './story.js';
export function buildEvents(CHUNKS) {
  const E = [], ev = (t, type, o = {}) => E.push({ t: +t.toFixed(4), type, ...o });
  for (const [id, t] of Object.entries(VO)) ev(t, 'vo', { id });
  for (const s of SHOTS) ev(s[0], 'shot', { name: s[2], t1: +s[1].toFixed(4) });
  for (const c of CHUNKS) ev(c.t0, 'cap', { t1: +c.t1.toFixed(3), se: +c.speechEnd.toFixed(3), text: c.text });
  // ambience beds [t0, t1, kind]
  for (const [a, z, kind] of [[0, b(10), 'hangar'], [b(10) - .4, b(21), 'airfield'], [b(21), b(80), 'hangar'], [b(83), b(88), 'evening'], [b(88), b(101), 'hangar'], [b(99.5), b(116), 'ballroom'], [b(115.4), b(132), 'rain'], [b(132), b(144), 'hangar']]) ev(a, 'bed', { t1: +z.toFixed(4), kind });
  ev(b(9), 'drone', { t1: +b(21).toFixed(4) });                      // J-cut: the engines arrive under shot 3
  // shot 1–3
  ev(K.x1 - .08, 'chalk', { d: .24, hard: 1 }); ev(K.x2 - .08, 'chalk', { d: .24, hard: 1 });
  ev(K.jaw, 'stretch', { d: .35 }); ev(K.jaw + .06, 'boing', { pitch: 1.4 }); ev(K.jaw + .1, 'boing', { pitch: 1.1 });
  // shot 4–5
  for (const t of [b(10.5), b(11.7), b(12.6), b(13.9), b(15.2)]) ev(t, 'flak');
  for (const t of [b(12.2), b(13.6), b(15.6)]) ev(t, 'sputter');
  K.bounce.forEach((t, i) => { ev(t, 'bounce', { g: [1, .7, .45, .3][i] }); ev(t + .02, 'squeak', { g: [1, .7, .45, .3][i] }); });
  // inserts
  ev(K.poke, 'poke'); ev(K.beams - .05, 'shimmer'); ev(K.wince - .05, 'creak');
  // the board, the workers, the plates
  ev(K.slapBoard, 'slap');
  for (let i = 0; i < 2; i++) for (let k = 0; k < 11; k++) ev(K.workers + i * .45 + k * (1 / 7), 'foot', { g: .5 });
  K.hammer.forEach(t => ev(t, 'hammer'));
  for (let i = 0; i < 12; i++) ev(b(34.2) + (b(36) - b(34.2)) * (i + 1) / 12 - .01, 'plate', { i });
  ev(K.sag, 'buckle'); ev(K.sag + .05, 'slide', { d: 1.0, dir: -1 }); ev(K.hop - .3, 'rev', { d: .9 }); ev(K.thunk, 'thunk');
  // Wald
  ev(b(47.2), 'glint'); K.glances.forEach(t => ev(t, 'tick'));
  ev(K.stop1, 'stop', { t1: +K.go1.toFixed(4) });
  ev(K.circle1, 'chalk', { d: .45 }); ev(K.circle2, 'chalk', { d: .4 });
  ev(K.clank - .35, 'knock'); ev(K.clank - .18, 'knock'); ev(K.clank, 'clank'); ev(K.clank + .05, 'twinkle');
  ev(K.stop2, 'stop', { t1: +K.go2.toFixed(4) });
  // the transformation
  for (let i = 0; i < 3; i++) ev(K.lift + i * .25, 'chalk', { d: .5, soft: 1 });
  K.lands.forEach((t, i) => ev(t, 'tap', { i }));
  ev(K.morph, 'flip'); ev(K.thumbs - .1, 'rev', { d: 1.4 }); ev(K.flyOff, 'slide', { d: .9, dir: 1 });
  ev(K.iris0, 'iris', { d: b(101) - K.iris0 });
  // the lottery room, the street
  ev(K.yes, 'yes'); ev(K.yes + .05, 'jingle');
  ev(K.slam, 'slam');
  ev(K.drop, 'whizz', { d: K.land - K.drop }); ev(K.land, 'thud'); ev(K.flyOut, 'whizz', { d: .45, up: 1 });
  // the ending
  ev(K.wink, 'pop'); ev(K.chalk0, 'chalk', { d: K.chalk1 - K.chalk0, glass: 1 }); ev(K.close0, 'iris', { d: K.close1 - K.close0 }); ev(K.dotOut, 'out');
  return E.sort((a, c) => a.t - c.t);
}
