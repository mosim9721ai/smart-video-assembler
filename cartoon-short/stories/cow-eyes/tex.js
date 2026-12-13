// Painted textures for "Eyes on Their Butts": savanna grass, trampled kraal earth, mud walls,
// thorn brush, grass tufts, reeds, canvas, distant tree lines. All drawn with canvas 2D.
import * as THREE from 'three';
import { makeCanvas, rng, hsl, paintNoise, toTex } from '../../src/textures.js';
export { makeCanvas, rng, hsl, toTex };
export { thatchTex, plasterTex } from '../rat-bounty/tex.js';

const cache = new Map();
const cached = (k, f) => { if (!cache.has(k)) cache.set(k, f()); return cache.get(k); };
const INKC = '#3a2342';

// golden savanna ground: dry grass strokes over warm soil, a few greener patches
export function savannaTex(rx = 1, ry = 1, { l = 60 } = {}) {
  return toTex(cached('sav' + l, () => {
    const S = 512, c = makeCanvas(S, S), x = c.getContext('2d'), r = rng(301);
    x.fillStyle = hsl(42, 50, l); x.fillRect(0, 0, S, S);
    paintNoise(x, S, S, r, 40, 48, l - 4, 900, 26, 8, 0.16);
    for (let i = 0; i < 18; i++) { x.fillStyle = hsl(70 + r() * 20, 32, l - 14, 0.22); x.beginPath(); x.ellipse(r() * S, r() * S, 20 + r() * 50, 10 + r() * 20, r() * 3, 0, 7); x.fill(); }
    for (let i = 0; i < 2600; i++) {
      const xx = r() * S, yy = r() * S, len = 5 + r() * 11, a = -Math.PI / 2 + (r() - 0.5) * 0.9;
      x.strokeStyle = hsl(36 + r() * 16, 40 + r() * 20, l - 18 + r() * 34, 0.75); x.lineWidth = 1 + r() * 1.4;
      x.beginPath(); x.moveTo(xx, yy); x.lineTo(xx + Math.cos(a) * len, yy + Math.sin(a) * len); x.stroke();
    }
    return c;
  }), rx, ry);
}
// trampled earth inside the kraal, with dung and hoof marks
export function kraalDirtTex(rx = 1, ry = 1) {
  return toTex(cached('kdirt', () => {
    const S = 512, c = makeCanvas(S, S), x = c.getContext('2d'), r = rng(311);
    x.fillStyle = hsl(30, 34, 46); x.fillRect(0, 0, S, S);
    paintNoise(x, S, S, r, 28, 30, 44, 1200, 24, 8, 0.18);
    for (let i = 0; i < 60; i++) { x.fillStyle = hsl(25, 30, 28, 0.55); x.beginPath(); x.ellipse(r() * S, r() * S, 5 + r() * 9, 3 + r() * 5, r() * 3, 0, 7); x.fill(); }
    for (let i = 0; i < 160; i++) { const xx = r() * S, yy = r() * S; x.strokeStyle = 'rgba(70,45,30,0.35)'; x.lineWidth = 2; x.beginPath(); x.arc(xx, yy, 3, 0.3, 2.8); x.stroke(); x.beginPath(); x.arc(xx + 6, yy, 3, 0.3, 2.8); x.stroke(); }
    return c;
  }), rx, ry);
}
// smooth mud wall of a rondavel with a painted lower band (lelapa-style pattern)
export function mudWallTex(seed = 1, [h, s, l] = [30, 52, 64]) {
  return toTex(cached('mud' + seed + h, () => {
    const W = 1024, H = 256, c = makeCanvas(W, H), x = c.getContext('2d'), r = rng(320 + seed);
    x.fillStyle = hsl(h, s, l); x.fillRect(0, 0, W, H);
    paintNoise(x, W, H, r, h, s, l, 900, 26, 6, 0.14);
    x.fillStyle = hsl(h - 6, s, l - 26); x.fillRect(0, H * 0.78, W, H * 0.22);
    x.fillStyle = hsl(40, 30, 88); x.fillRect(0, H * 0.74, W, H * 0.04);
    // zig-zag band
    x.strokeStyle = hsl(h + 4, 40, 90); x.lineWidth = 7; x.beginPath();
    for (let i = 0; i <= 32; i++) { const xx = i * W / 32; x.lineTo(xx, H * (i % 2 ? 0.86 : 0.94)); } x.stroke();
    return c;
  }), 1, 1);
}
// acacia foliage: olive canopy with light dabs
export function foliageTex(seed = 1) {
  return toTex(cached('fol' + seed, () => {
    const S = 256, c = makeCanvas(S, S), x = c.getContext('2d'), r = rng(330 + seed);
    x.fillStyle = hsl(82, 38, 36); x.fillRect(0, 0, S, S);
    paintNoise(x, S, S, r, 85, 40, 38, 700, 14, 10, 0.25);
    for (let i = 0; i < 300; i++) { x.fillStyle = hsl(75 + r() * 25, 45, 46 + r() * 16, 0.6); x.beginPath(); x.arc(r() * S, r() * S, 2 + r() * 4, 0, 7); x.fill(); }
    return c;
  }), 1, 1);
}
// tent canvas
export function canvasTex(rx = 1, ry = 1) {
  return toTex(cached('canv', () => {
    const S = 256, c = makeCanvas(S, S), x = c.getContext('2d'), r = rng(340);
    x.fillStyle = hsl(44, 38, 68); x.fillRect(0, 0, S, S);
    paintNoise(x, S, S, r, 44, 36, 66, 500, 18, 6, 0.14);
    x.strokeStyle = 'rgba(90,70,40,0.35)'; x.lineWidth = 2; for (let i = 0; i < 4; i++) { x.beginPath(); x.moveTo(i * 64 + 2, 0); x.lineTo(i * 64 + 2, S); x.stroke(); }
    return c;
  }), rx, ry);
}
// a tuft of grass blades with ink edges (alpha). tone: 'gold' | 'green' | 'dry'
export function tuftCanvas(seed = 1, tone = 'gold', W = 256, H = 256, n = 22) {
  return cached('tuft' + seed + tone + W + H + n, () => {
    const c = makeCanvas(W, H), x = c.getContext('2d'), r = rng(350 + seed);
    const base = tone === 'green' ? [80, 40, 42] : tone === 'dry' ? [36, 32, 60] : [42, 52, 58];
    x.lineCap = 'round';
    for (let i = 0; i < n; i++) {
      const bx = W * (0.25 + r() * 0.5), lean = (r() - 0.5) * W * 0.55, hh = H * (0.45 + r() * 0.52), w = 4 + r() * 6;
      const col = hsl(base[0] + (r() - 0.5) * 12, base[1], base[2] - 10 + r() * 26);
      x.beginPath(); x.moveTo(bx - w, H); x.quadraticCurveTo(bx + lean * 0.3, H - hh * 0.6, bx + lean, H - hh); x.quadraticCurveTo(bx + lean * 0.3 + w * 0.4, H - hh * 0.55, bx + w, H); x.closePath();
      x.fillStyle = col; x.fill(); x.strokeStyle = INKC; x.globalAlpha = 0.55; x.lineWidth = 2; x.stroke(); x.globalAlpha = 1;
      if (r() < 0.35) { x.fillStyle = hsl(base[0] - 6, 40, base[2] + 18); x.beginPath(); x.ellipse(bx + lean, H - hh, 4, 9, lean * 0.004, 0, 7); x.fill(); }
    }
    return c;
  });
}
export function tuftTex(seed = 1, tone = 'gold') { const t = new THREE.CanvasTexture(tuftCanvas(seed, tone)); t.colorSpace = THREE.SRGBColorSpace; return t; }
// a dense wall of tall grass for foreground cards (alpha)
export function tallGrassTex(seed = 1, tone = 'gold') {
  return cached('tall' + seed + tone, () => {
    const c = makeCanvas(1024, 512), x = c.getContext('2d'), r = rng(360 + seed);
    for (let k = 0; k < 9; k++) { const sub = tuftCanvas(seed * 10 + k, tone, 256, 256, 26); x.drawImage(sub, k * 100 + (r() - 0.5) * 40, 512 - 470 - r() * 30, 300, 480); }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  });
}
// dried thorn branches for the kraal fence (alpha)
export function thornTex(seed = 1) {
  return cached('thorn' + seed, () => {
    const W = 512, H = 256, c = makeCanvas(W, H), x = c.getContext('2d'), r = rng(370 + seed);
    x.lineCap = 'round';
    const branch = (x0, y0, a, len, w, d) => {
      if (d > 4 || len < 8) return;
      const x1 = x0 + Math.cos(a) * len, y1 = y0 + Math.sin(a) * len;
      x.strokeStyle = INKC; x.lineWidth = w + 2.5; x.beginPath(); x.moveTo(x0, y0); x.lineTo(x1, y1); x.stroke();
      x.strokeStyle = hsl(28, 25, 34 + d * 6); x.lineWidth = w; x.stroke();
      for (let k = 0; k < 3; k++) { const u = r(), tx = x0 + (x1 - x0) * u, ty = y0 + (y1 - y0) * u, ta = a + (r() < 0.5 ? 1.2 : -1.2); x.strokeStyle = hsl(40, 20, 70); x.lineWidth = 1.5; x.beginPath(); x.moveTo(tx, ty); x.lineTo(tx + Math.cos(ta) * 7, ty + Math.sin(ta) * 7); x.stroke(); }
      const n = 2 + Math.floor(r() * 2);
      for (let k = 0; k < n; k++) branch(x1, y1, a + (r() - 0.5) * 1.6, len * (0.55 + r() * 0.2), w * 0.65, d + 1);
    };
    for (let i = 0; i < 9; i++) branch(W * (0.05 + r() * 0.9), H, -Math.PI / 2 + (r() - 0.5) * 1.6, 60 + r() * 50, 7, 0);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  });
}
// papyrus clump: stems with umbrella heads (alpha)
export function papyrusTex(seed = 1) {
  return cached('pap' + seed, () => {
    const W = 512, H = 512, c = makeCanvas(W, H), x = c.getContext('2d'), r = rng(380 + seed);
    x.lineCap = 'round';
    for (let i = 0; i < 14; i++) {
      const bx = W * (0.2 + r() * 0.6), tx = bx + (r() - 0.5) * 140, ty = H * (0.08 + r() * 0.35);
      x.strokeStyle = INKC; x.lineWidth = 6; x.beginPath(); x.moveTo(bx, H); x.quadraticCurveTo(bx, (H + ty) / 2, tx, ty); x.stroke();
      x.strokeStyle = hsl(95, 45, 40 + r() * 12); x.lineWidth = 3.5; x.stroke();
      for (let k = 0; k < 16; k++) { const a = -Math.PI + k / 15 * Math.PI + (r() - 0.5) * 0.2; x.strokeStyle = hsl(90 + r() * 15, 50, 45 + r() * 15); x.lineWidth = 2; x.beginPath(); x.moveTo(tx, ty); x.lineTo(tx + Math.cos(a) * (26 + r() * 14), ty + Math.sin(a) * (18 + r() * 10) + 8); x.stroke(); }
    }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  });
}
// distant tree line: riverine forest + fan palms, two tones (alpha)
export function treelineTex(seed = 1, col = '#5d7a3e', col2 = '#48663a') {
  return cached('tl' + seed + col, () => {
    const W = 1024, H = 256, c = makeCanvas(W, H), x = c.getContext('2d'), r = rng(390 + seed);
    for (const [cc, off] of [[col2, 0], [col, 22]]) {
      x.fillStyle = cc; x.beginPath(); x.moveTo(0, H);
      for (let i = 0; i <= 64; i++) { const xx = i * W / 64; x.lineTo(xx, 120 + off - r() * 60 - Math.sin(i * 0.4) * 18); }
      x.lineTo(W, H); x.closePath(); x.fill();
    }
    // a few palm silhouettes poking above
    for (let i = 0; i < 6; i++) {
      const px = 60 + r() * (W - 120), py = 40 + r() * 30;
      x.strokeStyle = col2; x.lineWidth = 4; x.beginPath(); x.moveTo(px, 150); x.quadraticCurveTo(px + 6, 100, px, py); x.stroke();
      x.fillStyle = col2; for (let k = 0; k < 9; k++) { const a = -Math.PI + k / 8 * Math.PI; x.beginPath(); x.moveTo(px, py); x.lineTo(px + Math.cos(a - 0.12) * 30, py + Math.sin(a - 0.12) * 18); x.lineTo(px + Math.cos(a + 0.12) * 30, py + Math.sin(a + 0.12) * 18); x.closePath(); x.fill(); }
    }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  });
}
// fan palm leaf (alpha)
export function fanLeafTex() {
  return cached('fan', () => {
    const W = 256, H = 256, c = makeCanvas(W, H), x = c.getContext('2d');
    for (let k = 0; k < 15; k++) {
      const a = -Math.PI * 0.95 + k / 14 * Math.PI * 0.9;
      x.fillStyle = k % 2 ? '#6c9a44' : '#5a8a3a'; x.strokeStyle = INKC; x.lineWidth = 2;
      x.beginPath(); x.moveTo(128, 240); x.lineTo(128 + Math.cos(a - 0.08) * 120, 240 + Math.sin(a - 0.08) * 120); x.lineTo(128 + Math.cos(a + 0.08) * 115, 240 + Math.sin(a + 0.08) * 115); x.closePath(); x.fill(); x.stroke();
    }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  });
}
