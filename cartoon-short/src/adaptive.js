// Adaptive motion blur for the cine pipeline.
//
// Sub-frame averaging (K renders spread over the shutter) is exact but only smooth while neighbouring copies sit a few pixels
// apart. A still frame needs 2-3 samples (anti-aliasing), a whip-pan, a push-in or a flung arm needs 10+. Instead of tuning K by
// hand per shot, measure how far the picture really moves across the shutter and choose K from that.
//
// Every visible mesh contributes up to 40 of its own vertices plus a lattice on its bounding box, projected at the start, middle and end of the shutter:
//   D_obj  screen distance moved by the object alone (camera frozen)    -> needs real sub-frames
//   D_cam  screen distance moved by the camera alone (object frozen)    -> the gap-fill blur (cine.js) can weld the copies
//   D_tot  both together
// A sample counts only if it is on screen and not right at the lens, and each mesh's samples share the mesh's screen area as
// weight, so a bus or a face counts for what it covers and a spark does not. D is the speed that only the fastest 3% of the
// covered picture exceeds. Camera-dominated frames (whip-pans, push-ins) use the gap-fill blur, everything else needs
// sub-frames: K = D / gap (gap = 4 px). If K would pass kmax the shutter is shortened instead (down to minShutter), so the
// picture never shows stepped copies.
//
// Instanced meshes (paper scraps, confetti, leaves) count too: each instance is measured like a mesh of its own (at most MAXI per
// InstancedMesh), and the instanced picture gets its own 3% rule, so a burst of fast scraps is not drowned by a big static room.

const BIG = 80, NEAR = 0.4;             // metres: ground, sky and sea meshes say nothing about what moves; points closer than NEAR to the lens are ignored
const NV = 40;                          // sampled vertices per mesh
const MAXI = 240;                       // instances measured per InstancedMesh

// Points that stand for the surface of a geometry, cached on it: up to NV of its vertices (spread evenly through the list) plus a 4x4
// lattice on each face of its bounding box. The lattice matters for big painted surfaces (a bus side, a wall): their few vertices sit
// at the far corners, off screen, and would hide a mesh that fills the whole frame.
function samplePoints(g, b) {
  if (g.userData._mbPts) return g.userData._mbPts;
  const pos = g.attributes && g.attributes.position, out = [];
  if (pos) { const n = Math.min(pos.count, NV), step = pos.count / n; for (let i = 0; i < n; i++) { const k = Math.floor(i * step); out.push(pos.getX(k), pos.getY(k), pos.getZ(k)); } }
  g.userData._mbNV = out.length / 3;                 // the first _mbNV samples are real vertices, the rest is the box lattice
  const lo = [b.min.x, b.min.y, b.min.z], hi = [b.max.x, b.max.y, b.max.z];
  for (let a = 0; a < 3; a++) for (const face of [lo[a], hi[a]]) for (let u = 0; u < 4; u++) for (let v = 0; v < 4; v++) {
    const p = [0, 0, 0], a1 = (a + 1) % 3, a2 = (a + 2) % 3;
    p[a] = face; p[a1] = lo[a1] + (hi[a1] - lo[a1]) * u / 3; p[a2] = lo[a2] + (hi[a2] - lo[a2]) * v / 3;
    out.push(p[0], p[1], p[2]);
  }
  return (g.userData._mbPts = new Float32Array(out));
}

const b0 = (g) => g.boundingBox;

// world matrix of one instance: the mesh's matrixWorld times that instance's own matrix (column-major, instance matrix read at an offset)
const IM = new Float64Array(16);
function mul(a, bArr, off) {
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++)
    IM[c * 4 + r] = a[r] * bArr[off + c * 4] + a[4 + r] * bArr[off + c * 4 + 1] + a[8 + r] * bArr[off + c * 4 + 2] + a[12 + r] * bArr[off + c * 4 + 3];
  return IM.slice();
}

function collect(scene) {
  const list = [];
  const walk = (o) => {
    if (!o.visible) return;
    if (o.isMesh && !o.isSkinnedMesh && o.geometry) {
      const g = o.geometry; if (!g.boundingBox) g.computeBoundingBox();
      const b = g.boundingBox, pts = samplePoints(g, b0(g));
      if (b && Number.isFinite(b.min.x) && Number.isFinite(b.max.x) && pts.length) {
        if (o.isInstancedMesh) {
          const n = Math.min(o.count | 0, MAXI), step = (o.count | 0) / Math.max(1, n);
          for (let j = 0; j < n; j++) list.push({ o, b, pts, nv: g.userData._mbNV | 0, inst: Math.floor(j * step) });
        } else list.push({ o, b, pts, nv: g.userData._mbNV | 0 });
      }
    }
    for (const c of o.children) walk(c);
  };
  walk(scene);
  return list;
}

export function adaptMotion({ scene, camera, stateAt, lt, t, K0, shutter0, W, H, FPS, opts = {} }) {
  const o = opts === true ? {} : opts;
  const gapT = o.gap ?? 4, camGap = o.camGap ?? 70, kmax = o.kmax ?? 12, minShutter = o.minShutter ?? 0.15, camMin = o.camMin ?? 8, minArea = o.minArea ?? 0.001, pct = o.pct ?? 0.03;
  const half = (shutter0 / FPS) / 2;
  const RX = 540, RY = 540 * H / W;                   // NDC -> pixels of a 1080-wide frame, so the thresholds do not depend on the preview size

  stateAt(lt, t); scene.updateMatrixWorld(true); camera.updateMatrixWorld(true);
  const list = collect(scene);
  // world positions of every mesh's 8 box corners and its sampled vertices at lt+dt
  const snap = (dt) => {
    stateAt(lt + dt, t + dt); scene.updateMatrixWorld(true); camera.updateMatrixWorld(true);
    const vp = camera.projectionMatrix.clone().multiply(camera.matrixWorld.clone().invert()).elements.slice();
    const pts = list.map(({ o: m, b, pts: sp, inst }) => {
      let e = m.matrixWorld.elements; const n = sp.length / 3, a = new Float64Array(24 + sp.length); let i = 0;
      if (inst !== undefined) e = mul(e, m.instanceMatrix.array, inst * 16);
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
  const samples = [];                                 // vertices + lattice: [weight, dObj, dCam, dTot]
  const vsamples = [];                                // vertices of whole-in-front meshes only (what the first version measured); the larger estimate wins
  const isamples = [];                                // instanced meshes: judged among themselves
  const dbg = typeof window !== 'undefined' && window.__mbDebug ? [] : null;   // debugging aid: why each mesh was kept or dropped
  for (let m = 0; m < list.length; m++) {
    const pm = M.pts[m], pa = A.pts[m], pb = B.pts[m], np = pm.length / 3;
    if (Math.hypot(pm[21] - pm[0], pm[22] - pm[1], pm[23] - pm[2]) > BIG) continue;
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, ok = 0;
    for (let c = 0; c < 8; c++) if (proj(M.vp, pm, c * 3, P)) { ok++; x0 = Math.min(x0, P[0]); x1 = Math.max(x1, P[0]); y0 = Math.min(y0, P[1]); y1 = Math.max(y1, P[1]); }
    if (ok === 0) { if (dbg) dbg.push([list[m].o.name || list[m].o.parent?.name || '?', 'behind-lens', 0]); continue; }   // wholly behind the lens
    // A mesh with some corners behind the lens (a page flying at the camera, a wall the camera stands next to) has no finite
    // screen rectangle: its area is taken from the sample points that do land on screen instead.
    const partial = ok < 8;
    let area = 0;
    if (!partial) {
      const cw = Math.max(0, Math.min(x1, RX) - Math.max(x0, -RX)), ch = Math.max(0, Math.min(y1, RY) - Math.max(y0, -RY));
      area = Math.min(1, cw * ch / (4 * RX * RY));
      if (area < minArea) continue;                                             // off screen or a speck
    }
    const mine = [], nv = list[m].nv;
    let sx0 = 1e9, sx1 = -1e9, sy0 = 1e9, sy1 = -1e9;
    for (let c = 8; c < np; c++) {
      const i = c * 3;
      if (!proj(M.vp, pm, i, P) || Math.abs(P[0]) > RX * 1.05 || Math.abs(P[1]) > RY * 1.05) continue;
      if (partial) { sx0 = Math.min(sx0, P[0]); sx1 = Math.max(sx1, P[0]); sy0 = Math.min(sy0, P[1]); sy1 = Math.max(sy1, P[1]); }
      if (!(proj(A.vp, pa, i, P) && proj(B.vp, pb, i, Q))) continue;
      const dT = dist(P, Q);
      let dO = 0, dC = 0;
      if (proj(M.vp, pa, i, P) && proj(M.vp, pb, i, Q)) dO = dist(P, Q);
      if (proj(A.vp, pm, i, P) && proj(B.vp, pm, i, Q)) dC = dist(P, Q);
      mine.push([dO, dC, dT, c - 8 < nv]);
    }
    if (partial) {
      if (!mine.length) { if (dbg) dbg.push([list[m].o.name || list[m].o.parent?.name || '?', 'partial-offscreen', ok]); continue; }
      area = Math.min(1, Math.max(0, sx1 - sx0) * Math.max(0, sy1 - sy0) / (4 * RX * RY));
      if (area < minArea) continue;
    }
    if (dbg) dbg.push([list[m].o.name || list[m].o.parent?.name || '?', partial ? 'partial' : 'kept', +area.toFixed(3)]);
    if (list[m].inst !== undefined) { for (const s of mine) isamples.push([area / mine.length, s[0], s[1], s[2]]); continue; }
    for (const s of mine) samples.push([area / mine.length, s[0], s[1], s[2]]);
    if (!partial) { const mv = mine.filter(s => s[3]); for (const s of mv) vsamples.push([area / mv.length, s[0], s[1], s[2]]); }   // exactly what the first version measured
  }
  // the speed that only the fastest `pct` of the covered picture exceeds (specks and slivers may still ghost a little)
  const topPct = (k, src) => {
    if (!src.length) return 0;
    const arr = src.slice().sort((a, b) => b[k] - a[k]);
    const total = arr.reduce((s, x) => s + x[0], 0); let acc = 0;
    for (const x of arr) { acc += x[0]; if (acc >= total * pct) return x[k]; }
    return arr[arr.length - 1][k];
  };
  // The lattice exists to catch big surfaces whose few vertices are all off screen (a bus filling the frame). It dilutes the weight of
  // the real vertices, though, so it may only ever ADD motion: each figure is the larger of the vertex-only and the lattice estimate.
  const D = (k) => Math.max(topPct(k, samples), topPct(k, vsamples), topPct(k, isamples));
  const Dobj = D(1), Dcam = D(2), Dtot = D(3);
  const camDom = Dcam > camMin && Dobj < 0.3 * Dcam;
  const need = camDom ? Math.max(Dobj / gapT, Dcam / camGap) : Dtot / gapT;
  const K = Math.min(kmax, Math.max(K0, Math.ceil(need - 1e-6)));
  let shutter = shutter0;
  if (need > kmax) shutter = Math.max(Math.min(shutter0, minShutter), shutter0 * kmax / need);
  return { K, shutter: +shutter.toFixed(3), fill: camDom ? 1 : 0, Dobj: +Dobj.toFixed(1), Dcam: +Dcam.toFixed(1), Dtot: +Dtot.toFixed(1), need: +need.toFixed(2), seen: samples.length + isamples.length, ...(dbg ? { dbg } : {}) };
}
