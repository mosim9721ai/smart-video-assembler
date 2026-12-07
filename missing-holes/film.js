// film.js — the projected print: rounded gate, weave, flicker, scratches, dust, hairs, vignette, blur and contrast.
// Adapted from the Lemo-Opuscar rubber-hose demo (MIT, see CREDITS): the 4:3 gate becomes the vertical frame, inset 22 px.
// The scene is drawn to an offscreen 1080×1920 canvas, then composited onto the page canvas every frame.
import { hash, vnoise } from '/core/lib.js';
export const FW = 1080, FH = 1920;
export const GATE = { x: 22, y: 22, w: FW - 44, h: FH - 44, r: 34 };

export function makeFilm(main) {
  const g = main.getContext('2d');
  const scene = document.createElement('canvas'); scene.width = FW; scene.height = FH;
  return { g, scene, sg: scene.getContext('2d') };
}

// t = seconds; o.jump = extra vertical jump on a cut; o.clean = gate only (style frames)
export function post(F, t, o = {}) {
  const g = F.g, f = Math.floor(t * 24 + 1e-6);
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
  g.fillStyle = '#000'; g.fillRect(0, 0, FW, FH);
  // gate weave: slow drift plus a rare small jump
  const wx = (vnoise(t * 1.3) - .5) * 2.4 + (hash(f * 7.1) > .985 ? (hash(f) - .5) * 5 : 0);
  const wy = (vnoise(t * 1.1 + 40) - .5) * 2.6 + (hash(f * 3.3) > .985 ? (hash(f + 9) - .5) * 6 : 0) + (o.jump || 0);
  const { x, y, w, h, r } = GATE;
  g.save();
  g.beginPath(); g.roundRect(x, y, w, h, r); g.clip();
  g.filter = 'blur(0.55px) contrast(1.14)';
  g.drawImage(F.scene, wx, wy);
  g.filter = 'none';
  if (!o.clean) {
    // brightness flicker (cool silver print: the light leans blue-white, but no hue survives the greyscale grade below)
    const fl = (hash(f * 1.618) - .5) * .08 + (vnoise(t * 3) - .5) * .04;
    if (fl > 0) { g.fillStyle = `rgba(250,250,250,${fl})`; g.fillRect(x, y, w, h); } else { g.fillStyle = `rgba(0,0,0,${-fl})`; g.fillRect(x, y, w, h); }
    // vertical scratches, drifting over a few frames
    const sg = Math.floor(t * 2.3);
    for (let i = 0; i < 3; i++) {
      if (hash(sg * 13.7 + i * 3.1) < .45) continue;
      const sx = x + hash(sg * 5.3 + i) * w + Math.sin(t * 7 + i) * 6, light = hash(sg + i * 9) > .4;
      g.strokeStyle = light ? 'rgba(242,242,242,.5)' : 'rgba(10,10,10,.45)'; g.lineWidth = .8 + hash(sg * 2 + i) * 1.4;
      g.beginPath(); const y0 = hash(sg * 3 + i) * h * .5; g.moveTo(sx, y0); g.lineTo(sx + (hash(f + i) - .5) * 3, y0 + h * (.4 + hash(sg + i * 5) * .6)); g.stroke();
    }
    // dust specks, new every frame
    const nd = 3 + Math.floor(hash(f * 2.7) * 6);
    for (let i = 0; i < nd; i++) {
      const dx = x + hash(f * 11.1 + i * 1.7) * w, dy = y + hash(f * 17.3 + i * 2.9) * h, rr = .8 + hash(f + i * 4.4) * 2.8, dark = hash(f * 1.3 + i) > .35;
      g.fillStyle = dark ? 'rgba(12,12,12,.75)' : 'rgba(248,248,248,.7)';
      g.beginPath(); g.ellipse(dx, dy, rr * (1 + hash(i + f) * 1.5), rr, hash(i * 3 + f) * 3, 0, 7); g.fill();
    }
    // an occasional hair
    if (hash(Math.floor(t * 1.5) * 9.9) > .82) {
      const s0 = Math.floor(t * 1.5), hx = x + hash(s0 * 2.2) * w, hy = y + hash(s0 * 4.4) * h;
      g.strokeStyle = 'rgba(14,14,14,.6)'; g.lineWidth = 1.3; g.beginPath(); g.moveTo(hx, hy);
      for (let i = 1; i <= 8; i++) g.lineTo(hx + i * 7 + Math.sin(i * 1.3 + s0) * 8, hy + Math.sin(i * .9 + s0 * 2) * 10 + i * 3);
      g.stroke();
    }
  }
  // vignette, strong in the corners of the tall frame
  const vg = g.createRadialGradient(FW / 2, FH / 2, 420, FW / 2, FH / 2, 1160);
  vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(.62, 'rgba(0,0,0,.16)'); vg.addColorStop(1, 'rgba(0,0,0,.62)');
  g.fillStyle = vg; g.fillRect(x, y, w, h);
  // soft inner shadow on the gate edge
  g.strokeStyle = 'rgba(0,0,0,.55)'; g.lineWidth = 14; g.filter = 'blur(6px)'; g.beginPath(); g.roundRect(x, y, w, h, r); g.stroke(); g.filter = 'none';
  g.restore();
}
