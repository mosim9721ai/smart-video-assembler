// Painted textures for colonial Hanoi: ochre villas, terracotta roofs, encaustic tiles,
// dusty roads, rice paddies, bamboo and thatch. All canvas 2D, deterministic.
import * as THREE from 'three';
import { rng, makeCanvas, toTex, paintNoise, hsl } from '../../src/textures.js';

const cache = new Map();
const cached = (k, f) => { if (!cache.has(k)) cache.set(k, f()); return cache.get(k); };

export const WALLS = [[42, 75, 62], [38, 70, 66], [28, 68, 64], [45, 60, 74], [50, 55, 60], [18, 55, 66]]; // h s l
export const SHUTTERS = ['#3f7a5a', '#4a7a8a', '#3a6a4a', '#5a8a6a', '#2f6a6a'];

function louver(x, x0, y0, w, h, col) {
  x.fillStyle = col; x.fillRect(x0, y0, w, h);
  x.strokeStyle = 'rgba(20,40,30,0.55)'; x.lineWidth = 2;
  for (let yy = y0 + 6; yy < y0 + h - 3; yy += 7) { x.beginPath(); x.moveTo(x0 + 3, yy); x.lineTo(x0 + w - 3, yy); x.stroke(); }
  x.strokeStyle = '#2a1e2e'; x.lineWidth = 3; x.strokeRect(x0, y0, w, h);
}

// facade of a two-storey colonial villa / shophouse (front face of a box w x h metres)
export function villaFacadeCanvas({ seed = 1, night = false, floors = 2, bays = 3 } = {}) {
  const S = 512, c = makeCanvas(S, S), x = c.getContext('2d'), r = rng(seed);
  const [hh, ss, ll] = WALLS[seed % WALLS.length];
  const shutter = SHUTTERS[seed % SHUTTERS.length];
  x.fillStyle = hsl(hh, ss, ll); x.fillRect(0, 0, S, S);
  paintNoise(x, S, S, r, hh, ss, ll, 900, 26, 6, 0.14);
  // weathering streaks below the cornices and damp at the base
  for (let i = 0; i < 40; i++) { const xx = r() * S; const g = x.createLinearGradient(0, 0, 0, 120); g.addColorStop(0, hsl(hh, ss - 20, ll - 22, 0.22)); g.addColorStop(1, hsl(hh, ss, ll, 0)); x.fillStyle = g; x.fillRect(xx, 30 + (i % 2) * 230, 6 + r() * 10, 90 + r() * 60); }
  const gb = x.createLinearGradient(0, S - 90, 0, S); gb.addColorStop(0, 'rgba(70,80,50,0)'); gb.addColorStop(1, 'rgba(70,80,50,0.35)'); x.fillStyle = gb; x.fillRect(0, S - 90, S, 90);
  const fh = S / floors;
  const bw = S / bays;
  const cream = hsl(hh, 30, 88);
  for (let f = 0; f < floors; f++) {
    const y0 = f * fh; // f=0 top floor
    // cornice band
    x.fillStyle = cream; x.fillRect(0, y0, S, 16); x.fillStyle = 'rgba(60,40,70,0.3)'; x.fillRect(0, y0 + 16, S, 6);
    for (let b = 0; b < bays; b++) {
      const cx = b * bw + bw / 2, ww = bw * 0.42, top = y0 + 50, bot = y0 + fh - (f === floors - 1 ? 18 : 30);
      const isDoor = f === floors - 1 && b === Math.floor(bays / 2);
      // opening with arched top
      x.fillStyle = night ? (r() < 0.75 ? '#ffd27a' : '#3a3550') : '#2c2436';
      x.beginPath(); x.moveTo(cx - ww / 2, bot); x.lineTo(cx - ww / 2, top + ww / 2); x.arc(cx, top + ww / 2, ww / 2, Math.PI, 0); x.lineTo(cx + ww / 2, bot); x.closePath(); x.fill();
      if (night) { x.fillStyle = 'rgba(255,200,110,0.25)'; x.fillRect(cx - ww / 2 - 6, top, ww + 12, bot - top); }
      // surround
      x.strokeStyle = cream; x.lineWidth = 9; x.stroke(); x.strokeStyle = '#2a1e2e'; x.lineWidth = 2.5; x.stroke();
      // keystone
      x.fillStyle = cream; x.beginPath(); x.moveTo(cx - 9, top - 4); x.lineTo(cx + 9, top - 4); x.lineTo(cx + 6, top + 16); x.lineTo(cx - 6, top + 16); x.closePath(); x.fill(); x.strokeStyle = '#2a1e2e'; x.lineWidth = 2; x.stroke();
      if (isDoor) {
        x.fillStyle = '#6a4a32'; x.fillRect(cx - ww / 2 + 6, top + ww / 2, ww - 12, bot - top - ww / 2);
        x.strokeStyle = '#2a1e2e'; x.lineWidth = 3; x.strokeRect(cx - ww / 2 + 6, top + ww / 2, ww - 12, bot - top - ww / 2);
        x.beginPath(); x.moveTo(cx, top + ww / 2); x.lineTo(cx, bot); x.stroke();
        for (const sd of [-1, 1]) x.strokeRect(cx + sd * ww * 0.22 - ww * 0.14, top + ww / 2 + 20, ww * 0.28, (bot - top - ww / 2) * 0.35);
      } else {
        // open louvered shutters folded back beside the window (some closed)
        const closed = r() < 0.3;
        if (closed) { louver(x, cx - ww / 2 + 3, top + ww / 2, ww / 2 - 3, bot - top - ww / 2, shutter); louver(x, cx, top + ww / 2, ww / 2 - 3, bot - top - ww / 2, shutter); }
        else { louver(x, cx - ww / 2 - ww * 0.48, top + ww / 2, ww * 0.44, bot - top - ww / 2, shutter); louver(x, cx + ww / 2 + ww * 0.04, top + ww / 2, ww * 0.44, bot - top - ww / 2, shutter);
          x.strokeStyle = 'rgba(255,255,255,0.5)'; x.lineWidth = 2; x.beginPath(); x.moveTo(cx, top + 6); x.lineTo(cx, bot); x.moveTo(cx - ww / 2, top + ww / 2 + 30); x.lineTo(cx + ww / 2, top + ww / 2 + 30); x.stroke(); }
      }
    }
    // balcony railing on upper floors
    if (f < floors - 1) {
      const by = y0 + fh - 30; x.fillStyle = cream; x.fillRect(bw * 0.7, by, S - bw * 1.4, 10); x.fillStyle = 'rgba(60,40,70,0.35)'; x.fillRect(bw * 0.7, by + 10, S - bw * 1.4, 10);
      x.strokeStyle = '#2a2430'; x.lineWidth = 3; x.beginPath(); x.moveTo(bw * 0.7, by - 46); x.lineTo(S - bw * 0.7, by - 46); x.stroke();
      for (let xx = bw * 0.7; xx <= S - bw * 0.7; xx += 12) { x.beginPath(); x.moveTo(xx, by - 46); x.lineTo(xx, by); x.stroke(); }
      x.lineWidth = 2; for (let xx = bw * 0.7 + 24; xx < S - bw * 0.7; xx += 48) { x.beginPath(); x.arc(xx, by - 23, 10, 0, 7); x.stroke(); }
    }
  }
  // plinth
  x.fillStyle = '#8a7e70'; x.fillRect(0, S - 16, S, 16);
  return c;
}

export function roofTileTex(rx = 1, ry = 1, seed = 5) {
  return toTex(cached('roof' + seed, () => {
    const S = 256, c = makeCanvas(S, S), x = c.getContext('2d'), r = rng(seed);
    x.fillStyle = '#b8573a'; x.fillRect(0, 0, S, S);
    for (let row = 0; row < 8; row++) for (let i = 0; i < 9; i++) {
      const xx = i * 32 + (row % 2) * 16 - 16, yy = row * 32;
      const l = 40 + r() * 12; x.fillStyle = hsl(14 + r() * 8, 58, l); x.beginPath(); x.moveTo(xx, yy); x.lineTo(xx + 30, yy); x.quadraticCurveTo(xx + 32, yy + 30, xx + 15, yy + 34); x.quadraticCurveTo(xx - 2, yy + 30, xx, yy); x.fill();
      x.strokeStyle = 'rgba(60,20,20,0.5)'; x.lineWidth = 2; x.stroke();
      x.fillStyle = 'rgba(255,220,180,0.18)'; x.fillRect(xx + 6, yy + 3, 5, 22);
    }
    paintNoise(x, S, S, r, 18, 40, 30, 120, 18, 6, 0.12);
    return c;
  }), rx, ry);
}

export function dirtRoadTex(rx = 1, ry = 1, { l = 66 } = {}) {
  return toTex(cached('road' + l, () => {
    const S = 512, c = makeCanvas(S, S), x = c.getContext('2d'), r = rng(31);
    x.fillStyle = hsl(36, 38, l); x.fillRect(0, 0, S, S);
    paintNoise(x, S, S, r, 34, 35, l, 1600, 22, 8, 0.16);
    for (let i = 0; i < 260; i++) { x.fillStyle = hsl(30, 20, l - 20 + r() * 30, 0.7); x.beginPath(); x.ellipse(r() * S, r() * S, 1.5 + r() * 4, 1 + r() * 3, r() * 3, 0, 7); x.fill(); }
    x.strokeStyle = hsl(32, 30, l - 14, 0.35); x.lineWidth = 10; for (const xx of [150, 190, 330, 370]) { x.beginPath(); x.moveTo(xx, 0); x.lineTo(xx + 6, S); x.stroke(); }
    return c;
  }), rx, ry);
}

export function brickPaveTex(rx = 1, ry = 1) {
  return toTex(cached('pave', () => {
    const S = 256, c = makeCanvas(S, S), x = c.getContext('2d'), r = rng(41);
    x.fillStyle = '#8e6a56'; x.fillRect(0, 0, S, S);
    for (let row = 0; row < 16; row++) for (let i = 0; i < 5; i++) {
      const xx = i * 64 + (row % 2) * 32 - 32, yy = row * 16; x.fillStyle = hsl(14 + r() * 10, 40, 48 + r() * 12); x.fillRect(xx + 2, yy + 2, 60, 12);
    }
    paintNoise(x, S, S, r, 20, 30, 50, 200, 14, 6, 0.12);
    return c;
  }), rx, ry);
}

// encaustic cement tiles (the patterned floors of colonial Hanoi)
export function cementTileTex(rx = 1, ry = 1, { a = '#2f5f7a', b = '#c9a04a', bg = '#efe6d2', d = '#b5523a' } = {}) {
  return toTex(cached('tile' + a + b + bg, () => {
    const S = 256, c = makeCanvas(S, S), x = c.getContext('2d');
    for (let j = 0; j < 2; j++) for (let i = 0; i < 2; i++) {
      x.save(); x.translate(i * 128, j * 128);
      x.fillStyle = bg; x.fillRect(0, 0, 128, 128);
      x.fillStyle = a; for (const [cx, cy] of [[0, 0], [128, 0], [0, 128], [128, 128]]) { x.beginPath(); x.arc(cx, cy, 44, 0, 7); x.fill(); }
      x.fillStyle = b; x.beginPath(); x.moveTo(64, 18); x.lineTo(110, 64); x.lineTo(64, 110); x.lineTo(18, 64); x.closePath(); x.fill();
      x.fillStyle = d; x.beginPath(); x.arc(64, 64, 16, 0, 7); x.fill();
      x.fillStyle = bg; for (let k = 0; k < 4; k++) { const ang = k * Math.PI / 2; x.beginPath(); x.ellipse(64 + Math.cos(ang) * 30, 64 + Math.sin(ang) * 30, 8, 14, ang, 0, 7); x.fill(); }
      x.strokeStyle = 'rgba(40,30,40,0.35)'; x.lineWidth = 2; x.strokeRect(0, 0, 128, 128);
      x.restore();
    }
    const r = rng(9); paintNoise(x, S, S, r, 40, 20, 70, 160, 20, 6, 0.06);
    return c;
  }), rx, ry);
}

export function subwayTileTex(rx = 1, ry = 1) {
  return toTex(cached('subway', () => {
    const S = 256, c = makeCanvas(S, S), x = c.getContext('2d'), r = rng(51);
    x.fillStyle = '#cfd6d4'; x.fillRect(0, 0, S, S);
    for (let row = 0; row < 8; row++) for (let i = 0; i < 5; i++) { const xx = i * 64 + (row % 2) * 32 - 32, yy = row * 32; x.fillStyle = hsl(170, 12, 90 + r() * 5); x.fillRect(xx + 2, yy + 2, 60, 28); x.fillStyle = 'rgba(255,255,255,0.5)'; x.fillRect(xx + 6, yy + 5, 20, 4); }
    return c;
  }), rx, ry);
}

export function bambooWeaveTex(rx = 1, ry = 1) {
  return toTex(cached('weave', () => {
    const S = 256, c = makeCanvas(S, S), x = c.getContext('2d'), r = rng(61);
    x.fillStyle = '#b89a62'; x.fillRect(0, 0, S, S);
    for (let j = 0; j < 16; j++) for (let i = 0; i < 16; i++) {
      const hor = (i + j) % 2 === 0; x.fillStyle = hsl(40, 40, 52 + r() * 14);
      if (hor) x.fillRect(i * 16 + 1, j * 16 + 4, 14, 8); else x.fillRect(i * 16 + 4, j * 16 + 1, 8, 14);
    }
    return c;
  }), rx, ry);
}

export function thatchTex(rx = 1, ry = 1) {
  return toTex(cached('thatch', () => {
    const S = 256, c = makeCanvas(S, S), x = c.getContext('2d'), r = rng(71);
    x.fillStyle = '#a8864a'; x.fillRect(0, 0, S, S);
    for (let i = 0; i < 1400; i++) { const xx = r() * S, yy = r() * S; x.strokeStyle = hsl(38 + r() * 10, 45, 40 + r() * 25, 0.8); x.lineWidth = 1 + r() * 1.5; x.beginPath(); x.moveTo(xx, yy); x.lineTo(xx + (r() - 0.5) * 4, yy + 10 + r() * 14); x.stroke(); }
    for (let row = 0; row < 6; row++) { x.fillStyle = 'rgba(60,40,20,0.25)'; x.fillRect(0, row * 43 + 38, S, 5); }
    return c;
  }), rx, ry);
}

export function paddyTex(rx = 1, ry = 1) {
  return toTex(cached('paddy', () => {
    const S = 512, c = makeCanvas(S, S), x = c.getContext('2d'), r = rng(81);
    const g = x.createLinearGradient(0, 0, 0, S); g.addColorStop(0, '#9fc9c4'); g.addColorStop(1, '#7fb2a8'); x.fillStyle = g; x.fillRect(0, 0, S, S);
    paintNoise(x, S, S, r, 170, 30, 66, 300, 30, 6, 0.12);
    for (let row = 0; row < 20; row++) for (let i = 0; i < 24; i++) {
      const xx = i * 21.3 + (row % 2) * 10 + (r() - 0.5) * 4, yy = row * 25.6 + 10;
      x.strokeStyle = hsl(95 + r() * 15, 60, 36 + r() * 12); x.lineWidth = 2.5;
      for (let k = -1; k <= 1; k++) { x.beginPath(); x.moveTo(xx, yy + 8); x.quadraticCurveTo(xx + k * 3, yy, xx + k * 6, yy - 6); x.stroke(); }
    }
    return c;
  }), rx, ry);
}

export function plasterTex(rx = 1, ry = 1, [h, s, l] = [45, 50, 80], seed = 3) {
  return toTex(cached('plaster' + h + s + l + seed, () => {
    const S = 256, c = makeCanvas(S, S), x = c.getContext('2d'), r = rng(seed);
    x.fillStyle = hsl(h, s, l); x.fillRect(0, 0, S, S); paintNoise(x, S, S, r, h, s, l, 500, 22, 5, 0.12);
    return c;
  }), rx, ry);
}

// grey neo-gothic stone with soot streaks (cathedral)
export function cathedralFacadeCanvas() {
  const W = 512, H = 768, c = makeCanvas(W, H), x = c.getContext('2d'), r = rng(91);
  x.fillStyle = '#8f8d98'; x.fillRect(0, 0, W, H); paintNoise(x, W, H, r, 240, 8, 58, 1200, 26, 8, 0.16);
  for (let i = 0; i < 60; i++) { x.fillStyle = 'rgba(40,40,50,0.18)'; x.fillRect(r() * W, r() * H * 0.8, 4 + r() * 8, 60 + r() * 140); }
  x.strokeStyle = 'rgba(40,36,50,0.35)'; x.lineWidth = 2; for (let y = 0; y < H; y += 24) { x.beginPath(); x.moveTo(0, y); x.lineTo(W, y); x.stroke(); }
  const arch = (cx, top, w, h, fill) => { x.fillStyle = fill; x.beginPath(); x.moveTo(cx - w / 2, top + h); x.lineTo(cx - w / 2, top + w * 0.6); x.quadraticCurveTo(cx - w / 2, top, cx, top - w * 0.25); x.quadraticCurveTo(cx + w / 2, top, cx + w / 2, top + w * 0.6); x.lineTo(cx + w / 2, top + h); x.closePath(); x.fill(); x.strokeStyle = '#2a2430'; x.lineWidth = 4; x.stroke(); };
  arch(W / 2, 470, 150, 290, '#3a2a30'); // main door
  x.fillStyle = '#5a3a2a'; x.fillRect(W / 2 - 66, 560, 132, 200);
  x.fillStyle = '#6a4a7a'; x.beginPath(); x.arc(W / 2, 330, 80, 0, 7); x.fill(); x.strokeStyle = '#2a2430'; x.lineWidth = 6; x.stroke(); // rose window
  for (let k = 0; k < 12; k++) { const a = k * Math.PI / 6; x.beginPath(); x.moveTo(W / 2, 330); x.lineTo(W / 2 + Math.cos(a) * 80, 330 + Math.sin(a) * 80); x.lineWidth = 3; x.stroke(); }
  x.fillStyle = '#e8b04a'; x.beginPath(); x.arc(W / 2, 330, 18, 0, 7); x.fill();
  return c;
}
export function towerFaceCanvas() {
  const W = 256, H = 768, c = makeCanvas(W, H), x = c.getContext('2d'), r = rng(92);
  x.fillStyle = '#8a8894'; x.fillRect(0, 0, W, H); paintNoise(x, W, H, r, 240, 8, 56, 700, 22, 8, 0.16);
  for (let i = 0; i < 30; i++) { x.fillStyle = 'rgba(40,40,50,0.2)'; x.fillRect(r() * W, r() * H * 0.7, 3 + r() * 6, 60 + r() * 140); }
  x.strokeStyle = 'rgba(40,36,50,0.35)'; x.lineWidth = 2; for (let y = 0; y < H; y += 24) { x.beginPath(); x.moveTo(0, y); x.lineTo(W, y); x.stroke(); }
  for (const [top, h] of [[90, 150], [330, 170]]) {
    for (const cx of [W * 0.33, W * 0.67]) { x.fillStyle = '#2c2436'; x.beginPath(); x.moveTo(cx - 24, top + h); x.lineTo(cx - 24, top + 20); x.quadraticCurveTo(cx - 24, top - 10, cx, top - 22); x.quadraticCurveTo(cx + 24, top - 10, cx + 24, top + 20); x.lineTo(cx + 24, top + h); x.closePath(); x.fill(); x.strokeStyle = '#d8d4dc'; x.lineWidth = 4; x.stroke(); }
  }
  x.fillStyle = '#efe9f0'; x.beginPath(); x.arc(W / 2, 600, 40, 0, 7); x.fill(); x.strokeStyle = '#2a2430'; x.lineWidth = 4; x.stroke(); // clock
  x.beginPath(); x.moveTo(W / 2, 600); x.lineTo(W / 2, 572); x.moveTo(W / 2, 600); x.lineTo(W / 2 + 18, 606); x.stroke();
  return c;
}
export { toTex, makeCanvas, rng, hsl, paintNoise };
