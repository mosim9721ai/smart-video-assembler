// Word-by-word captions: 1–2 words at a time, bold rounded font, thick outline, pop-in.
let HILITE = new Set(['1858', 'toilet', 'parliament', 'hide', 'bleach', 'disraeli', 'great', 'stink', 'eighteen', 'days', 'air', 'bazalgette',
  'thousand', 'miles', 'water', 'john', 'snow', 'wrong', 'reason', 'cholera']);

// a story can bring its own highlight words and a colour for a second speaker's lines
let SPEAKER_COL = '#9ff0ff';
export function setCaptionStyle({ hilite, speaker } = {}) { if (hilite) HILITE = new Set(hilite); if (speaker) SPEAKER_COL = speaker; }

export function buildCaptionGroups(words) {
  const groups = [];
  let i = 0;
  while (i < words.length) {
    const w = words[i];
    const g = { words: [w], s: w.s, e: w.e };
    const ends = /[.,!?]$/.test(w.w);
    const nx = words[i + 1];
    if (!ends && nx && nx.line === w.line && (nx.spk || 'n') === (w.spk || 'n') && (w.w.length + nx.w.length) <= 11 && w.w.length <= 6) {
      g.words.push(nx); g.e = nx.e; i += 2;
    } else i += 1;
    groups.push(g);
  }
  // hold each group until the next one starts (unless there is a long pause)
  for (let k = 0; k < groups.length; k++) {
    const nx = groups[k + 1];
    const endHold = groups[k].e + 0.35;
    groups[k].until = nx ? Math.min(nx.s, Math.max(groups[k].e, endHold)) : groups[k].e + 0.6;
  }
  return groups;
}

export function drawCaption(ctx, W, H, groups, t) {
  const g = groups.find(x => t >= x.s - 0.02 && t < x.until);
  if (!g) return;
  const age = t - g.s;
  const pop = age < 0.1 ? 0.82 + (age / 0.1) * 0.26 : age < 0.18 ? 1.08 - ((age - 0.1) / 0.08) * 0.08 : 1.0;
  const size = Math.round(W * 0.088);
  ctx.save();
  ctx.translate(W / 2, H * 0.70);
  ctx.scale(pop, pop);
  ctx.font = `700 ${size}px Fredoka`;
  ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round'; ctx.miterLimit = 2;
  const parts = g.words.map(w => w.w);
  const space = size * 0.28;
  const widths = parts.map(p => ctx.measureText(p).width);
  const total = widths.reduce((a, b) => a + b, 0) + space * (parts.length - 1);
  let x = -total / 2;
  for (let k = 0; k < parts.length; k++) {
    const p = parts[k];
    const key = p.toLowerCase().replace(/[^a-z0-9]/g, '');
    // drop shadow
    ctx.fillStyle = 'rgba(20,10,30,0.55)'; ctx.fillText(p, x + size * 0.03, size * 0.07);
    ctx.strokeStyle = '#1d1226'; ctx.lineWidth = size * 0.2; ctx.strokeText(p, x, 0);
    const spk = g.words[k].spk && g.words[k].spk !== 'n';
    ctx.fillStyle = HILITE.has(key) ? '#ffd84a' : spk ? SPEAKER_COL : '#ffffff';
    ctx.fillText(p, x, 0);
    x += widths[k] + space;
  }
  ctx.restore();
}
