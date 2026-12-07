// How a Black Hole Bends Time — the one timeline (film seconds). The picture, the captions, the sound events (and
// through events.json the score and the mix) all read these numbers. 120 BPM, 4/4: beat .5 s, bar 2 s, one clap = 1 s.
window.TL = (function () {
  const BPM = 120, BEAT = 60 / BPM, BAR = 4 * BEAT;
  // voice-over: id → start (s). Durations come from voice/dur.json (window.VDUR).
  const VO = {
    v01: 0.20,  v02: 2.50,                // hook
    v03: 6.80,  v04: 9.30,                // gravity bends time · the clapping rule
    v05: 13.60, v06: 15.80,               // drop in a black hole · the closer, the slower
    v07: 20.60,                           // head and feet
    v08: 26.20, v09: 29.20,               // descent · frozen
    v10: 32.60, v11: 35.80,               // your view · fast-forward
    v12: 41.40, v13: 44.60,               // climb out · ten years
    v14: 49.00, v15: 51.30,               // the punchline
  };
  const K = {
    // hook
    sag: 0.30, letgo: 0.55, slide0: 0.70, slide1: 2.00, openHit: 1.00,
    camWide0: 0.55, camWide1: 2.40,
    hour: 0.60, years: 2.62, block1Out: 6.30,
    // flatten + statement + clapping rule
    flat0: 6.30, flat1: 7.25, statement: 6.90, statementOut: 10.60,
    pops: [9.50, 9.65, 9.80],             // F4, F3, F2 pop up between you and your friend
    ready: 10.55, clap0: 11.0,            // arms up to clap, first unison clap
    rule: 11.0, ruleOut: 13.50,           // "1 CLAP = 1 SECOND"
    // the black hole
    drop0: 14.0, drop1: 15.1, camPit0: 13.6, camPit1: 15.2,
    fastSlow: 16.6, fastSlowOut: 19.9,
    // head and feet
    camHead0: 19.9, camHead1: 21.1, headLab: 21.45, headLabOut: 24.8,
    // descent → freeze → silence
    camDown0: 24.8, camDown1: 28.7, slow0: 26.5, freeze: 30.70,
    horizonLab: 29.25, silence0: 31.25, silence1: 32.0,
    // dive through your head → your view
    dive0: 31.55, diveHit: 32.0, dive1: 32.45,
    yourView: 32.6, ff0: 35.6, ff1: 41.6,
    adult2: 36.6, child: 37.2, claspKid: 38.6, claspAdult: 39.1,
    // climb out
    crouch: 42.15, launch: 42.55, land: 44.00, camUp0: 42.0, camUp1: 44.3,
    block2: 44.6, turn0: 45.8, reach: 47.25, clasp: 48.0, quiet0: 48.05, quiet1: 48.9,
    // end
    endText: 52.70, endMark: 53.50, fadeOut: 59.2,
  };
  return { BPM, BEAT, BAR, VO, K, DUR: 60.0 };
})();
