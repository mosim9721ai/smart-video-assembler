// Adaptive motion blur for the cine pipeline.
//
// Sub-frame averaging (K renders spread over the shutter) is exact but only smooth while neighbouring copies sit a few pixels
// apart. A still frame needs 2-3 samples (anti-aliasing), a whip-pan, a push-in or a flung arm needs 10+. Instead of tuning K by
// hand per shot, measure how far the picture really moves across the shutter and choose K from that.
//
// Every visible mesh contributes up to 40 of its own vertices, projected at the start, middle and end of the shutter:
//   D_obj  screen distance moved by the object alone (camera frozen)    -> needs real sub-frames
//   D_cam  screen distance moved by the camera alone (object frozen)    -> the gap-fill blur (cine.js) can weld the copies
//   D_tot  both together
// A sample counts only if it is on screen and not right at the lens, and each mesh's samples share the mesh's screen area as
// weight, so a bus or a face counts for what it covers and a spark does not. D is the speed that only the fastest 3% of the
// covered picture exceeds. Camera-dominated frames (whip-pans, push-ins) use the gap-fill blur, everything else needs
// sub-frames: K = D / gap (gap = 4 px). If K would pass kmax the shutter is shortened instead (down to minShutter), so the
// picture never shows stepped copies.

const BIG = 80, NEAR = 0.4;             // metres: ground, sky and sea meshes say nothing about what moves; points closer than NEAR to the lens are ignored
const NV = 40;                          // sampled vertices per mesh

// up to NV vertices of a geometry, spread evenly through its vertex list, cached on the geometry
function samplePoints(g) {
  if (g.userData._mbPts) return g.userData._mbPts;
  const pos = g.attributes && g.attributes.position, out = [];
  if (pos) { const n = Math.min(pos.count, NV), step = pos.count / n; for (let i = 0; i < n; i++) { const k = Math.floor(i * step); out.push(pos.getX(k), pos.getY(k), pos.getZ(k)); } }
  return (g.userData._mbPts = new Float32Array(out));
}

function collect(scene) {
  const list = [];
  const walk = (o) => {
    if (!o.visible) return;
    if (o.isMesh && !o.isInstancedMesh && !o.isSkinnedMesh && o.geometry) {
      const g = o.geometry; if (!g.boundingBox) g.computeBoundingBox();
      const b = g.boundingBox, pts = samplePoints(g);
      if (b && Number.isFinite(b.min.x) && Number.isFinite(b.max.x) && pts.length) list.push({ o, b, pts });
    }
    for (const c of o.children) walk(c);
  };
  walk(scene);
  return list;
}

export function adaptMotion({ scene, camera, stateAt, lt, t, K0, shutter0, W, H, FPS, opts = {} }) {
  const o = opts === true ? {} : opts;
  const gapT = o.gap ?? 4, camGap = o.camGap ?? 70, kmax = o.kmax ?? 12, minShutter = o.minShutter ?? 0.25, camMin = o.camMin ?? 8, minArea = o.minArea ?? 0.001, pct = o.pct ?? 0.03;
  const half = (shutter0 / FPS) / 2;
  const RX = 540, RY = 540 * H / W;                   // NDC -> pixels of a 1080-wide frame, so the thresholds do not depend on the preview size

  stateAt(lt, t); scene.updateMatrixWorld(true); camera.updateMatrixWorld(true);
  const list = collect(scene);
  // world positions of every mesh's 8 box corners and its sampled vertices at lt+dt
  const snap = (dt) => {
    stateAt(lt + dt, t + dt); scene.updateMatrixWorld(true); camera.updateMatrixWorld(true);
    const vp = camera.projectionMatrix.clone().multiply(camera.matrixWorld.clone().invert()).elements.slice();
    const pts = list.map(({ o: m, b, pts: sp }) => {
      const e = m.matrixWorld.elements, n = sp.length / 3, a = new Float64Array(24 + sp.length); let i = 0;
      for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) {
        a[i++] = e[0] * x + e[4] * y + e[8] * z + e[12]; a[i++] = e[1] * x + e[5] * y + e[9] * z + e[13]; a[i++] = e[2] * x + e[6] * y + e[10] * z + e[14];
      }
      for (let k = 0; k < n; k++) {
        const x = sp[k * 3], y = sp[k * 3 + 1], z = sp[k * 3 + 2];
        a[i++] = e[0] * x + e[4] * y + e[8] * z + e[12]; a[i++] = e[1] * x + e[5] * y + e[9] * z + e[13]; a[i++] = e[2] * x + e[6] * y + e[10] * z + e[14];
      }
      return a;
    });
    return { vp, pts };
  };
  const A = snap(-half), M = snap(0), B = snap(half);

  const P = [0, 0], Q = [0, 0];
  // screen position (pixels of a 1080-wide frame) of a world point under a view-projection matrix; false if it is behind the lens
  const proj = (e, a, i, out) => {
    const x = a[i], y = a[i + 1], z = a[i + 2], w = e[3] * x + e[7] * y + e[11] * z + e[15];
    if (w < NEAR) return false;
    out[0] = (e[0] * x + e[4] * y + e[8] * z + e[12]) / w * RX; out[1] = (e[1] * x + e[5] * y + e[9] * z + e[13]) / w * RY;
    return true;
  };
  const dist = (p, q) => Math.hypot(q[0] - p[0], q[1] - p[1]);
  const samples = [];                                 // [weight, dObj, dCam, dTot]
  for (let m = 0; m < list.length; m++) {
    const pm = M.pts[m], pa = A.pts[m], pb = B.pts[m], np = pm.length / 3;
    if (Math.hypot(pm[21] - pm[0], pm[22] - pm[1], pm[23] - pm[2]) > BIG) continue;
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, ok = 0;
    for (let c = 0; c < 8; c++) if (proj(M.vp, pm, c * 3, P)) { ok++; x0 = Math.min(x0, P[0]); x1 = Math.max(x1, P[0]); y0 = Math.min(y0, P[1]); y1 = Math.max(y1, P[1]); }
    if (ok < 8) continue;                                                       // partly behind the lens
    const cw = Math.max(0, Math.min(x1, RX) - Math.max(x0, -RX)), ch = Math.max(0, Math.min(y1, RY) - Math.max(y0, -RY));
    const area = Math.min(1, cw * ch / (4 * RX * RY));
    if (area < minArea) continue;                                               // off screen or a speck
    const mine = [];
    for (let c = 8; c < np; c++) {
      const i = c * 3;
      if (!proj(M.vp, pm, i, P) || Math.abs(P[0]) > RX * 1.05 || Math.abs(P[1]) > RY * 1.05) continue;
      if (!(proj(A.vp, pa, i, P) && proj(B.vp, pb, i, Q))) continue;
      const dT = dist(P, Q);
      let dO = 0, dC = 0;
      if (proj(M.vp, pa, i, P) && proj(M.vp, pb, i, Q)) dO = dist(P, Q);
      if (proj(A.vp, pm, i, P) && proj(B.vp, pm, i, Q)) dC = dist(P, Q);
      mine.push([dO, dC, dT]);
    }
    for (const s of mine) samples.push([area / mine.length, s[0], s[1], s[2]]);
  }
  // the speed that only the fastest `pct` of the covered picture exceeds (specks and slivers may still ghost a little)
  const topPct = (k) => {
    if (!samples.length) return 0;
    const arr = samples.slice().sort((a, b) => b[k] - a[k]);
    const total = arr.reduce((s, x) => s + x[0], 0); let acc = 0;
    for (const x of arr) { acc += x[0]; if (acc >= total * pct) return x[k]; }
    return arr[arr.length - 1][k];
  };
  const Dobj = topPct(1), Dcam = topPct(2), Dtot = topPct(3);
  const camDom = Dcam > camMin && Dobj < 0.3 * Dcam;
  const need = camDom ? Math.max(Dobj / gapT, Dcam / camGap) : Dtot / gapT;
  const K = Math.min(kmax, Math.max(K0, Math.ceil(need - 1e-6)));
  let shutter = shutter0;
  if (need > kmax) shutter = Math.max(Math.min(shutter0, minShutter), shutter0 * kmax / need);
  return { K, shutter: +shutter.toFixed(3), fill: camDom ? 1 : 0, Dobj: +Dobj.toFixed(1), Dcam: +Dcam.toFixed(1), Dtot: +Dtot.toFixed(1), need: +need.toFixed(2), seen: samples.length };
}
