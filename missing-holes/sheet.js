// sheet.js — the model sheet (?mode=sheet): the cast in key poses and expressions, the plane's moods, the grey ramp
import * as T from './toon.js';
import { P, person, plane } from './chars.js';
export function modelSheet(g, t) {
  g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#8E9499'; g.fillRect(0, 0, 1080, 1920);
  T.BASE.splice(0, 6, 1, 0, 0, 1, 0, 0); T.frame(t);
  const row = (y, h) => { g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#A7ACB0'; g.fillRect(0, y, 1080, h); };
  row(470, 30); row(1000, 30); row(1440, 30);
  // row 1: Wald — calm, thinking (glances), pointing, delighted
  const W = (x, o) => person({ kind: 'wald', x, y: 470, k: .95, dir: 1, ...o });
  W(130, { eyes: { lx: .3 }, mouth: { type: 'smile' } });
  W(370, { eyes: { lx: .9, ly: -.5 }, brows: 'flat', mouth: { type: 'pucker', w: 40 }, armR: { x: 60, y: -150, hand: 'grab', front: true } });
  W(610, { dir: -1, eyes: { lx: 0, ly: 0 }, brows: 'up', mouth: { type: 'open', open: .35, w: 44 }, armL: { x: -175, y: -300, hand: 'point', rot: -Math.PI / 2, front: true } });
  W(860, { eyes: { type: 'happy' }, mouth: { type: 'grin', w: 50 }, armL: { x: -110, y: -260, hand: 'open' }, armR: { x: 110, y: -260, hand: 'open' } });
  // row 2: the General and the Major — calm, jaw drop, angry, laughing
  person({ kind: 'general', x: 150, y: 1000, k: .9, dir: 1, mouth: { type: 'flat' } });
  person({ kind: 'major', x: 360, y: 1000, k: .9, dir: -1, jaw: 1, eyes: { type: 'wide' }, brows: 'up', mouth: { type: 'o' } });
  person({ kind: 'general', x: 600, y: 1000, k: .9, dir: 1, brows: 'angry', mouth: { type: 'frown' }, armR: { x: 100, y: -200, hand: 'fist' } });
  person({ kind: 'general', x: 870, y: 1000, k: .9, dir: -1, headTilt: .25, eyes: { type: 'happy' }, mouth: { type: 'beam', open: 1 }, armL: { x: 30, y: -150, hand: 'open', front: true, rot: Math.PI }, armR: { x: -30, y: -150, hand: 'open', front: true } });
  // row 3: crew, winner, lady, loser
  person({ kind: 'crew', x: 150, y: 1440, k: .95, dir: 1, eyes: { lx: .5 }, mouth: { type: 'grin' } });
  person({ kind: 'tux', x: 400, y: 1440, k: .95, dir: 1, eyes: { type: 'happy' }, mouth: { type: 'beam' }, armR: { x: 110, y: -330, hand: 'open' } });
  person({ kind: 'lady', x: 650, y: 1440, k: .95, dir: -1, eyes: { lx: -.5 }, mouth: { type: 'o' }, brows: 'up' });
  person({ kind: 'coat', x: 900, y: 1440, k: .95, dir: -1, eyes: { lid: .5, ly: .4 }, brows: 'sad', mouth: { type: 'frown' } });
  // row 4: the plane — content, wincing, shot-up and tired, armoured
  plane({ x: 300, y: 1700, k: .42, t, holes: {}, face: { eyes: { lx: .3 }, mouth: { type: 'smile' } } });
  plane({ x: 790, y: 1700, k: .42, t, holes: { body: 12, wing: 10, fin: 4, tail: 3 }, face: { eyes: { type: 'squeeze', side: -1 }, brows: 'sad', mouth: { type: 'wavy', w: 48 } } });
  plane({ x: 300, y: 1880, k: .42, t, prop: 1, holes: { body: 12, wing: 10, fin: 4, tail: 3 }, face: { eyes: { lid: .45 }, mouth: { type: 'wavy', w: 46 } } });
  plane({ x: 790, y: 1880, k: .42, t, plate: 1, xMark: [1, 1], holes: { body: 12, wing: 10, fin: 4, tail: 3 }, face: { eyes: { type: 'happy' }, mouth: { type: 'grin', w: 50 } } });
  // grey ramp
  const ramp = [P.white, P.paper, P.pale, P.light, P.mid, P.dmid, P.dark, P.ink];
  ramp.forEach((c, i) => { g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = c; g.fillRect(60 + i * 120, 40, 110, 50); });
}
