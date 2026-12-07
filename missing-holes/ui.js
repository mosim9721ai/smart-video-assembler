// ui.js — title lettering and the period title-card captions, drawn in screen coordinates on the scene layer (so they weave and flicker with the print).
// fatTitle is adapted from the Lemo-Opuscar rubber-hose demo (MIT, see CREDITS); the word-by-word card is this film's.
import { P } from './chars.js';

// Fat-letter title: ink drop shadow down-right, heavy ink outline, white face; letters can hop (bounce(i) → px)
export function fatTitle(g, text, cx, cy, size, { font = 'Shrikhand', bounce = null, face = P.white, shadow = P.ink, track = 0 } = {}) {
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0);
  g.font = `${size}px ${font}`; g.textBaseline = 'alphabetic'; g.textAlign = 'left'; g.lineJoin = 'round';
  const ws = [...text].map(c => g.measureText(c).width + track), total = ws.reduce((a, b) => a + b, 0) - track;
  let x = cx - total / 2;
  const glyphs = [...text].map((c, i) => { const o = { c, x, dy: bounce ? bounce(i) : 0 }; x += ws[i]; return o; });
  const base = cy + size * .35;
  for (const L of glyphs) { g.fillStyle = shadow; g.strokeStyle = shadow; g.lineWidth = size * .16; g.strokeText(L.c, L.x + size * .06, base + L.dy + size * .07); g.fillText(L.c, L.x + size * .06, base + L.dy + size * .07); }
  for (const L of glyphs) { g.strokeStyle = P.ink; g.lineWidth = size * .14; g.strokeText(L.c, L.x, base + L.dy); }
  for (const L of glyphs) { g.fillStyle = face; g.fillText(L.c, L.x, base + L.dy); }
  g.restore();
  return total;
}

// The plate: near-black, a white double rule, dot-and-ring corner ornaments
export function plate(g, x0, y0, w, h, size) {
  g.fillStyle = 'rgba(11,12,13,.93)'; g.beginPath(); g.roundRect(x0, y0, w, h, size * .22); g.fill();
  g.strokeStyle = P.paper; g.lineWidth = 2.6; g.beginPath(); g.roundRect(x0 + 8, y0 + 8, w - 16, h - 16, size * .16); g.stroke();
  g.lineWidth = 1.2; g.beginPath(); g.roundRect(x0 + 14, y0 + 14, w - 28, h - 28, size * .12); g.stroke();
  for (const [sx, sy] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) {
    const ax = sx > 0 ? x0 + 14 : x0 + w - 14, ay = sy > 0 ? y0 + 14 : y0 + h - 14;
    g.fillStyle = P.paper; g.beginPath(); g.arc(ax + sx * 8, ay + sy * 8, 3.6, 0, 7); g.fill();
    g.lineWidth = 1.5; g.beginPath(); g.arc(ax + sx * 8, ay + sy * 8, 8.5, 0, 7); g.stroke();
  }
}

// Word-by-word caption card. rows = [[{w, x, ww, t}]] laid out once per phrase; words pop in at their spoken time (no fades).
export const CAPSTYLE = { size: 54, maxW: 860, lh: 66 };
export function layoutRows(g, words) {
  g.save(); g.font = `${CAPSTYLE.size}px "IM Fell English SC"`; const sp = g.measureText(' ').width;
  const rows = [[]]; let w = 0;
  for (const wd of words) { const ww = g.measureText(wd.w).width; if (w > 0 && w + ww > CAPSTYLE.maxW) { rows.push([]); w = 0; } wd.x = w; wd.ww = ww; rows[rows.length - 1].push(wd); w += ww + sp; }
  const widths = rows.map(r => r.length ? r[r.length - 1].x + r[r.length - 1].ww : 0);
  g.restore(); return { rows, widths };
}
export function capCard(g, L, cy, T) {
  const { size, lh } = CAPSTYLE, n = L.rows.length, wMax = Math.max(...L.widths);
  const w = wMax + size * 1.6, h = size * .9 + (n - 1) * lh + size * 1.05, x0 = 540 - w / 2, y0 = cy - h / 2;
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0);
  plate(g, x0, y0, w, h, size);
  g.font = `${size}px "IM Fell English SC"`; g.textBaseline = 'alphabetic'; g.textAlign = 'left'; g.fillStyle = P.paper;
  L.rows.forEach((r, i) => { const rx = 540 - L.widths[i] / 2, ry = y0 + size * .52 + size * .62 + i * lh; for (const wd of r) if (T >= wd.t) g.fillText(wd.w, rx + wd.x, ry); });
  g.restore();
  return { x0, y0, w, h };
}
