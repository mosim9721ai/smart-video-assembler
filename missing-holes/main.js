// main.js — the page: ?mode=sheet renders the model sheet; default = the film. Page contract: window.DUR / render / READY / EV / TEXTS.
import * as T from './toon.js';
import { P } from './chars.js';
const Q = new URLSearchParams(location.search), MODE = Q.get('mode') || 'film';
const cv = document.getElementById('c');
cv.width = 1080; cv.height = 1920;
await document.fonts.ready;
for (const f of ['54px "IM Fell English SC"', '64px Limelight', '120px Shrikhand']) await document.fonts.load(f);
const { makeFilm, post } = await import('./film.js');
const F = makeFilm(cv);
let draw = null;
if (MODE === 'sheet') {
  const { modelSheet } = await import('./sheet.js'); T.init(F.scene);
  draw = t => { modelSheet(F.sg, t); post(F, t, { clean: Q.get('clean') === '1' }); };
} else {
  const B = await import('./bg.js'), S = await import('./scenes.js'), ST = await import('./story.js'), UI = await import('./ui.js'), EVM = await import('./events.js');
  T.init(F.scene);
  // backgrounds are painted on first use (a still of one shot paints only its set), then cached
  const painters = { hangar: B.paintHangar, sky: B.paintSky, apron: B.paintApron, ball: B.paintBallroom, street: B.paintStreet }, cache = {}, bgs = {};
  for (const k of Object.keys(painters)) Object.defineProperty(bgs, k, { get: () => { if (!cache[k]) { const keep = T.g; cache[k] = painters[k](); T.init(keep.canvas); } return cache[k]; } });
  if (Q.get('preload') !== '0') for (const k of Object.keys(painters)) void bgs[k];
  T.init(F.scene); S.initScenes(bgs, F.sg);
  const CH = ST.chunks(window.WORDS || {}, window.VDUR || {});
  CH.forEach(c => { c.L = UI.layoutRows(F.sg, c.words); });
  const FN = { engineX: S.shotEngineX, jawDrop: S.shotJawDrop, stage: S.shotStage, skyTilt: S.shotSkyTilt, landing: S.shotLanding, insWing: S.shotInsWing, insTail: S.shotInsTail, insBody: S.shotInsBody,
    board: S.shotBoard, heavy: S.shotHeavy, waldWalk: S.shotWaldWalk, glasses: S.shotGlasses, circles: S.shotCircles, laugh: S.shotLaugh, rap: S.shotRap, question: S.shotQuestion,
    apron: S.shotApron, transform: S.shotTransform, ballroom: S.shotBallroom, yes: S.shotYes, queue: S.shotQueue, title: S.shotTitle, ending: S.shotEnding };
  const cutF = ST.SHOTS.map(s => Math.round(s[0] * 24));
  let texts = [];
  draw = t => {
    t = Math.min(t, ST.DUR - 1e-4); texts = [];
    const sg = F.sg; sg.setTransform(1, 0, 0, 1, 0, 0); sg.fillStyle = '#000'; sg.fillRect(0, 0, 1080, 1920);
    const sh = ST.shotAt(t);
    FN[sh[2]](t);
    if (sh[2] === 'skyTilt') { const r = S.tag1943(t); if (r) texts.push(r); }
    const bd = S.backdrop(t); if (bd) texts.push(...bd);
    if (Q.get('nosub') !== '1') { const c = CH.find(c => t >= c.t0 && t < c.t1); if (c) UI.capCard(sg, c.L, sh[3] === 't' ? 330 : 1470, t); }
    const f = Math.round(t * 24), jump = cutF.some(c => c > 0 && c === f) ? 3 : 0;
    post(F, t, { jump });
  };
  window.DUR = ST.DUR;
  window.CHUNKS = CH.map(c => ({ t0: c.t0, t1: c.t1, se: c.speechEnd, text: c.text }));
  window.EV = EVM.buildEvents(CH);
  window.TEXTS = t => { draw(t); return texts; };
}
window.DUR = window.DUR || 10;
window.render = t => draw(t);
window.READY = true;
