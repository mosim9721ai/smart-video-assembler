// Pickles film, part C: shots 21-28 (the strange part, stolen again, Brazil 1970, kept forever, Rio 1983, the break-in, no dog, the end)
import * as THREE from 'three';
import * as C from './common.js';
import * as B from './build.js';
import * as P from './props.js';
import * as SO from './sets_out.js';
import * as SI from './sets_in.js';
const { V, clamp01, ss, lerp, mix, easeOut, easeInOut, win, pulse, bump, blinks, walkPhase, dogPhase, trap, spring, aim, hand, LOOK, shot, toon, place, loc, handW, headW, arm, shrug, faceYaw, Dog } = C;

const stage = (ctx) => ctx.getEnv('stage', () => SI.buildStageFx(ctx));
const azteca = (ctx) => ctx.getEnv('azteca', () => SO.buildStadium(ctx, { kind: 'azteca' }));
const cabinet = (ctx) => ctx.getEnv('cabinet', () => SI.buildCabinetRoom(ctx));
const cabinetNight = (ctx) => ctx.getEnv('cabinet_night', () => SI.buildCabinetRoom(ctx, { night: true }));
const rio = (ctx) => ctx.getEnv('rio', () => SO.buildRio(ctx));

// ---- small props local to this part
const brass = () => new THREE.MeshPhysicalMaterial({ color: '#d9a640', metalness: 1, roughness: 0.3, clearcoat: 0.5 });
const steel = () => new THREE.MeshPhysicalMaterial({ color: '#9aa0aa', metalness: 1, roughness: 0.35 });

/** a brass padlock hanging from its shackle; userData.set(open 0..1) */
function makePadlock(s = 1) {
  const g = new THREE.Group(), body = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.085, 0.04), brass()); body.position.y = -0.0425; g.add(body);
  const plate = new THREE.Mesh(new THREE.BoxGeometry(0.082, 0.066, 0.006), new THREE.MeshPhysicalMaterial({ color: '#6a4a14', metalness: 1, roughness: 0.45 })); plate.position.set(0, -0.0425, 0.0205); g.add(plate);
  const dark = new THREE.MeshBasicMaterial({ color: '#0b0805' }); const hole = new THREE.Mesh(new THREE.CircleGeometry(0.0085, 14), dark); hole.position.set(0, -0.036, 0.0238); g.add(hole);
  const slot = new THREE.Mesh(new THREE.BoxGeometry(0.0045, 0.022, 0.001), dark); slot.position.set(0, -0.049, 0.0238); g.add(slot);
  const sh = new THREE.Group(); sh.position.set(-0.03, 0, 0); g.add(sh);
  const arc = new THREE.Mesh(new THREE.TorusGeometry(0.03, 0.0075, 8, 20, Math.PI), steel()); arc.position.x = 0.03; sh.add(arc);
  for (const x of [0, 0.06]) { const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.0075, 0.0075, 0.03, 8), steel()); leg.position.set(x, -0.015, 0); sh.add(leg); }
  g.userData.set = (open) => { sh.position.y = 0.032 * open; sh.rotation.z = -0.95 * open; };
  g.scale.setScalar(s); g.traverse(o => { if (o.isMesh) o.castShadow = true; }); return g;
}
/** a chain of oval links along a sagging line; userData.set(a, b, sag) */
function makeChain(n = 34) {
  const g = new THREE.Group(), geo = new THREE.TorusGeometry(0.024, 0.0065, 6, 12), m = steel(), links = [];
  for (let i = 0; i < n; i++) { const l = new THREE.Mesh(geo, m); l.scale.set(1.4, 1, 1); l.castShadow = true; g.add(l); links.push(l); }
  const at = (a, b, sag, u) => { const p = a.clone().lerp(b, u); p.y -= 4 * sag * u * (1 - u); return p; };
  g.userData.set = (a, b, sag) => { for (let i = 0; i < n; i++) { const u = (i + 0.5) / n, p = at(a, b, sag, u), q = at(a, b, sag, Math.min(1, u + 0.01)); links[i].position.copy(p); links[i].quaternion.setFromUnitVectors(V(1, 0, 0), q.sub(p).normalize()); if (i % 2) links[i].rotateX(Math.PI / 2); } };
  return g;
}
/** a crowbar, origin at the grip end, pointing along +y: red-painted shaft, grey claw and tip */
function makeCrowbar() {
  const g = new THREE.Group(), paint = new THREE.MeshStandardMaterial({ color: '#c8402e', roughness: 0.5, metalness: 0.1 }), grey = new THREE.MeshStandardMaterial({ color: '#b4bac4', roughness: 0.45, metalness: 0.3 });
  const sh = new THREE.Mesh(new THREE.CylinderGeometry(0.021, 0.021, 0.62, 10), paint); sh.position.y = 0.31; g.add(sh);
  const claw = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.15, 0.022), grey); claw.position.set(0.04, 0.66, 0); claw.rotation.z = -0.7; g.add(claw);
  const tip = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.07, 0.022), grey); tip.position.y = -0.02; g.add(tip); g.traverse(o => { if (o.isMesh) o.castShadow = true; }); return g;
}
/** a torch: dark barrel and a hot lens at the +z end */
function makeTorch() {
  const g = new THREE.Group(), body = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.026, 0.2, 12), new THREE.MeshStandardMaterial({ color: '#2a2c34', roughness: 0.5, metalness: 0.6 })); body.rotation.x = Math.PI / 2; g.add(body);
  const lens = new THREE.Mesh(new THREE.CircleGeometry(0.028, 16), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.3, 1.2, 1.0), toneMapped: false })); lens.position.z = 0.101; g.add(lens); return g;
}
/** a leash with nothing on the end: a red strap from the hand to an empty collar (gold buckle + tag); userData.set(handPos, endPos, hang 0..1) */
function makeLeash() {
  const g = new THREE.Group(), red = new THREE.MeshStandardMaterial({ color: '#d23a2e', roughness: 0.55 }), gold = brass(); let tube = null;
  const ring = new THREE.Group(); g.add(ring);
  ring.add(new THREE.Mesh(new THREE.TorusGeometry(0.1, 0.018, 10, 28), red));
  const buckle = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.034, 0.045), gold); buckle.position.y = 0.1; ring.add(buckle);
  const tag = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 0.008, 20), gold); tag.rotation.x = Math.PI / 2; tag.position.set(0, -0.122, 0.012); ring.add(tag);
  g.traverse(o => { if (o.isMesh) o.castShadow = true; });
  g.userData.set = (a, b, hang) => {
    if (tube) { g.remove(tube); tube.geometry.dispose(); }
    const mid = a.clone().lerp(b, 0.5); mid.y -= 0.05 + 0.1 * (1 - hang);
    tube = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([a, mid, b]), 24, 0.013, 6, false), red); tube.castShadow = true; g.add(tube);
    ring.position.set(b.x, b.y + lerp(0.012, -0.1, hang), b.z + lerp(0.1, 0, hang)); ring.rotation.set(-Math.PI / 2 * (1 - hang), 0, 0);
  };
  return g;
}

export function shotsC() {
  const out = [];

  // ---------------------------------------------------------------- 21 "But here's the strange part."  (dolly zoom on the cup, red and blue light)
  out.push(shot('strange', 43.56, 45.50, LOOK({ focus: 2.2, aperture: 6, maxCoc: 22, subframes: 3, exposure: 0.0, bloom: { strength: 0.3, threshold: 1.0 }, vignette: 0.5 }), {
    init(ctx) {
      this.env = ctx.env = stage(ctx); this.env.pedestal.visible = true;
      this.tro = this.add(P.makeTrophy(1.6)); this.red = this.add(new THREE.PointLight('#ff2a3a', 0, 7, 2)); this.blue = this.add(new THREE.PointLight('#2a50ff', 0, 7, 2));
      this.red.position.set(-1.5, 1.3, 1.4); this.blue.position.set(1.5, 1.3, 1.4);
    },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, k = lt / 1.94;
      e.spot.intensity = 230; e.kick.intensity = 1.5; e.cone.material.uniforms.uGain.value = 0.22;
      this.tro.position.set(0, 0.745, 0.05); this.tro.rotation.y = 0.4 + lt * 0.9;
      const s = 0.5 + 0.5 * Math.sin(lt * 2 * Math.PI * 2.4), on = ss(0.05, 0.4, lt); this.red.intensity = 9 * s * on; this.blue.intensity = 9 * (1 - s) * on;
      // dolly zoom: the cup keeps its size while the room stretches behind it
      const d = lerp(2.15, 5.4, easeInOut(k)), fov = 2 * Math.atan(1.0 / d) * 180 / Math.PI;
      aim(c, V(0, 1.2, 0.05 + d).add(hand(lt, 0.003)), V(0, 1.2, 0.05), fov);
      this.look.focus = d;
    },
  }));

  // ---------------------------------------------------------------- 22 "That wasn't the last time the World Cup was stolen."  (newspapers spin in, the last one slams down)
  out.push(shot('again', 45.50, 48.34, LOOK({ focus: 2.45, aperture: 3, maxCoc: 14, subframes: 8, shutter: 0.4, exposure: 0.05, bloom: { strength: 0.18, threshold: 1.2 }, vignette: 0.5 }), {
    init(ctx) {
      this.env = ctx.env = stage(ctx); this.env.pedestal.visible = false;
      const defs = [['WORLD CUP STOLEN', '#ece0c2', '#1a1a1a'], ['WORLD CUP STOLEN', '#e4d6b6', '#1a1a1a'], ['CUP STOLEN', '#efe4c8', '#1a1a1a'], ['STOLEN AGAIN', '#f4ecd6', '#a01820']];
      this.pp = defs.map(([h, tint, col]) => this.add(P.makePaper(0.62, 0.84, P.headlineDraw(h, '', col), { tint, curl: 0.02 })));
      this.warm = this.add(new THREE.PointLight('#ffe2b0', 0, 8, 2)); this.warm.position.set(0.6, 1.8, 3.2);
    },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, k = lt / 2.84;
      e.spot.intensity = 300; e.kick.intensity = 2; e.cone.material.uniforms.uGain.value = 0.2; this.warm.intensity = 14;
      const ts = [0.08, 0.6, 1.1, 1.7], tilt = [0.12, -0.16, 0.2, -0.05], sx = [-0.05, 0.06, -0.08, 0.0];
      this.pp.forEach((p, i) => {
        const u = clamp01((lt - ts[i]) / 0.55), en = easeOut(u), dir = i % 2 ? -1 : 1;
        p.visible = lt >= ts[i];
        p.position.set(sx[i] + (1 - en) * 1.4 * dir, 1.25 + (1 - en) * 0.5 + 0.03 * i, lerp(-7, 0.55 + 0.05 * i, en));
        p.rotation.set((1 - en) * 0.6, (1 - en) * 0.8 * dir, tilt[i] + (1 - en) * 6.5 * dir);
        p.scale.setScalar(i === 3 ? 1 + 0.15 * pulse(lt, ts[i] + 0.55, 0.12) : 1);
      });
      aim(c, V(0, 1.25, 3.0).add(hand(lt, 0.004)), V(0, 1.25, 0), lerp(36, 34, k));
    },
  }));

  // ---------------------------------------------------------------- 23 "You see, in 1970, Brazil won their third World Cup..."  (Azteca: crane down to the captain, three stars on "third")
  out.push(shot('brazil70', 48.34, 51.60, LOOK({ focus: 7, aperture: 3.5, maxCoc: 18, subframes: 3, exposure: 0.06, bloom: { strength: 0.18, threshold: 1.2 }, rays: { strength: 0.12, color: '#ffe0b0' } }), {
    init(ctx) {
      this.env = ctx.env = azteca(ctx);
      this.cap = toon('brazil'); this.m1 = toon('brazil', { hair: '#2a1a12', skin: '#c28a62' }); this.m2 = toon('brazil', { hair: '#12100e', skin: '#6f4429' });
      [this.cap, this.m1, this.m2].forEach(t => this.add(t.group)); this.tro = this.add(P.makeTrophy(0.95)); this.sp = B.makeSparkles(110, { color: '#ffe2a0', size: 0.16, life: 1.0, speed: [1, 4.2], gravity: 0.5 }); this.add(this.sp.points);
    },
    update(lt, ctx) {
      const c = ctx.camera, k = lt / 3.26, ek = easeInOut(k), y0 = 1.2, z0 = -22.0, tThird = 2.22, raise = easeInOut(ss(0.35, 0.95, lt)), cheer = ss(0.7, 1.0, lt);
      place(this.cap, 0, y0 + 0.07 * cheer * Math.abs(Math.sin(lt * 9)), z0, 0.0);
      const hy = lerp(1.1, 2.02, raise);
      this.cap.pose({ t: lt, lean: -0.08 * raise, headPitch: 0.15 * (1 - raise) - 0.15 * raise, look: V(0, 3.1, z0 + 1), brow: 0.5 + 0.4 * raise, smile: 0.6, open: 0.2 + 0.8 * cheer, blink: blinks(lt, 0.3, 1.9),
        handL: { pos: V(0.13, hy, 0.12), pole: V(0.9, -0.2, -0.3) }, handLk: 1, handR: { pos: V(-0.13, hy, 0.12), pole: V(-0.9, -0.2, -0.3) }, handRk: 1 });
      const hp = handW(this.cap, 1).add(handW(this.cap, -1)).multiplyScalar(0.5); this.tro.position.copy(hp).add(V(0, -0.05, 0)); this.tro.rotation.y = 0.5 + lt * 1.4;
      for (const [T, x, ph] of [[this.m1, -1.25, 0], [this.m2, 1.25, 1.3]]) {
        place(T, x, y0 + 0.1 * cheer * Math.abs(Math.sin(lt * 8.5 + ph)), z0 + 0.1, x < 0 ? 0.35 : -0.35);
        T.pose({ t: lt, lean: -0.1 * cheer, look: V(0, 3.0, z0), brow: 0.6 * cheer, smile: 0.5, open: 0.9 * cheer, blink: blinks(lt, 0.6 + ph * 0.1),
          handL: { pos: V(0.4, 1.9 + 0.08 * Math.sin(lt * 12 + ph), 0.1), pole: V(0.9, -0.2, -0.3) }, handLk: cheer, handR: { pos: V(-0.4, 1.9 + 0.08 * Math.sin(lt * 12 + ph + 1), 0.1), pole: V(-0.9, -0.2, -0.3) }, handRk: cheer });
      }
      this.sp.at(lt - tThird, hp.clone().add(V(0, 0.25, 0)), ctx.H, 34);
      aim(c, V(lerp(0.9, 0.25, ek), lerp(5.2, 1.2, ek), lerp(-8.5, -16.2, ek)).add(hand(lt, 0.006)), V(0, lerp(2.0, 3.0, k), -22), lerp(46, 40, k));
      this.look.focus = c.position.distanceTo(V(0, 2.4, z0));
    },
    overlay(o, W, H, lt) { C.typedTag(o, W, H, 'MEXICO CITY \u00b7 1970', lt, 0.2, { y: 0.1, hold: 2.4 }); C.stars(o, W, H, lt, 2.22, 3, { x: 0.5, y: 0.2, size: 0.07, gap: 0.17 }); },
  }));

  // ---------------------------------------------------------------- 24 "...so they kept the trophy forever."  (a cleaner polishes the glass, a chain and padlock snap shut)
  out.push(shot('forever', 51.60, 54.09, LOOK({ focus: 3.2, aperture: 4, maxCoc: 18, subframes: 6, exposure: 0.0, bloom: { strength: 0.2, threshold: 1.1 }, vignette: 0.4 }), {
    init(ctx) {
      this.env = ctx.env = cabinet(ctx); this.env.trophy.visible = true; this.env.frontGlass.visible = true;
      this.cl = toon('cleaner'); this.add(this.cl.group); this.chain = this.add(makeChain(34)); this.lock = this.add(makePadlock(1.5));
      this.rag = this.add(new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.13, 0.02), new THREE.MeshStandardMaterial({ color: '#e8c840', roughness: 0.9 })));
      this.sp = B.makeSparkles(50, { color: '#fff0c0', size: 0.07, life: 0.7, speed: [0.5, 1.8], gravity: 0.2 }); this.add(this.sp.points);
    },
    update(lt, ctx) {
      const c = ctx.camera, cl = this.cl, tLock = 1.73, e = easeInOut(ss(0.9, 1.9, lt)), gz = -4.93;
      // the cleaner wipes big circles on the glass, then steps out of the way
      const wipe = 1 - ss(0.85, 1.1, lt), cx0 = 0.32, wx = cx0 + 0.24 * Math.sin(lt * 9) * wipe, wy = 1.5 + 0.16 * Math.cos(lt * 9) * wipe + 0.05 * (1 - wipe);
      place(cl, lerp(0.72, 1.45, ss(0.85, 1.65, lt)), 0, -4.55, Math.PI + 0.7);
      cl.pose({ t: lt, lean: 0.12, headPitch: 0.1, look: V(wx, wy, gz), brow: 0.2, smile: 0.35, blink: blinks(lt, 0.5, 1.4), handL: arm(cl, V(wx, wy, gz + 0.02 + 0.2 * (1 - wipe)), V(0.9, -0.5, 0.2)), handLk: wipe + 0.001 > 0.5 ? 1 : 0.4, handR: { pos: V(-0.2, 0.9, 0.12), pole: V(-0.9, -0.3, 0) }, handRk: 1 });
      const hw = handW(cl, 1); this.rag.visible = wipe > 0.05; this.rag.position.copy(hw).add(V(0, 0, 0.02)); this.rag.rotation.set(0, 0, lt * 3);
      // the chain drops across the front of the case, the open padlock hangs from it in the middle
      const drop = easeOut(clamp01((lt - 1.15) / 0.3)), bounce = Math.exp(-(lt - 1.3) * 5) * Math.sin((lt - 1.3) * 22) * 0.05 * (lt > 1.3 ? 1 : 0);
      this.chain.visible = this.lock.visible = lt > 1.15;
      const y = 1.5 + (1 - drop) * 1.0 + bounce; this.chain.userData.set(V(-1.2, y + 0.1, gz + 0.04), V(1.2, y + 0.1, gz + 0.04), 0.22);
      const snap = ss(tLock - 0.05, tLock + 0.04, lt); this.lock.position.set(0, y + 0.1 - 0.22 - 0.012, gz + 0.04); this.lock.userData.set(1 - snap); this.lock.rotation.z = 0.12 * Math.sin(lt * 9) * Math.exp(-Math.max(0, lt - 1.3) * 3);
      this.sp.at(lt - tLock, this.lock.position.clone().add(V(0, 0.02, 0.1)), ctx.H, 30);
      aim(c, V(lerp(-0.5, 0.25, e), lerp(1.5, 1.5, e), lerp(-2.2, -2.9, e)).add(hand(lt, 0.004)), V(lerp(0.25, 0.0, e), lerp(1.42, 1.38, e), -5.1), lerp(46, 32, e));
      this.look.focus = c.position.distanceTo(V(0, 1.4, gz));
    },
  }));

  // ---------------------------------------------------------------- 25 "Thirteen years later, thieves..."  (night in Rio: two thieves creep up to the headquarters)
  out.push(shot('rio', 54.09, 55.80, LOOK({ focus: 9, aperture: 5, maxCoc: 20, subframes: 3, exposure: 0.35, bloom: { strength: 0.35, threshold: 0.9 }, vignette: 0.5 }), {
    init(ctx) { this.env = ctx.env = rio(ctx); this.t1 = toon('thief'); this.t2 = toon('thief2'); this.add(this.t1.group); this.add(this.t2.group); },
    update(lt, ctx) {
      const c = ctx.camera, k = lt / 1.71, z = -1.2;
      // two thieves creep along the front of the building: one scouting ahead, one checking behind them
      const x1 = lerp(0.65, -0.55, k), x2 = x1 + 1.1, cx = x1 + 0.55, dist = 0.65 - x1;
      this.t1.group.visible = this.t2.group.visible = true;
      place(this.t1, x1, 0, z, -Math.PI / 2 + 0.35); place(this.t2, x2, 0, z + 0.2, -Math.PI / 2 + 0.2);
      this.t1.pose({ t: lt, walk: 1, phase: walkPhase(dist, 0.17), stride: 0.17, crouch: 0.35, lean: 0.28, headPitch: 0.1, look: V(x1 - 3, 1.2, z + 1), brow: 0.4, blink: blinks(lt, 0.6), handL: { pos: V(0.2, 0.75, 0.35), pole: V(0.9, -0.5, 0) }, handLk: 1 });
      this.t2.pose({ t: lt, walk: 1, phase: walkPhase(dist, 0.17) + 0.5, stride: 0.17, crouch: 0.35, lean: 0.28, look: V(x2 + 2, 1.3, z + 4), headYaw: 0.5 * Math.sin(lt * 4), brow: 0.4, blink: blinks(lt, 1.1) });
      aim(c, V(cx - 1.7, 0.85, 4.3 - 0.5 * k).add(hand(lt, 0.004)), V(cx - 0.22, 1.0, z), lerp(40, 36, k));
      this.look.focus = c.position.distanceTo(V(cx, 1.0, z));
    },
    overlay(o, W, H, lt) { C.typedTag(o, W, H, 'RIO DE JANEIRO \u00b7 1983', lt, 0.15, { y: 0.1, hold: 1.6 }); },
  }));

  // ---------------------------------------------------------------- 26 "...took it from their headquarters in Rio."  (inside: torch, crowbar, glass shatters, the cup is snatched out)
  out.push(shot('rio_in', 55.80, 57.58, LOOK({ focus: 3.0, aperture: 5, maxCoc: 22, subframes: 8, shutter: 0.3, exposure: 0.55, bloom: { strength: 0.3, threshold: 1.0 }, vignette: 0.55 }), {
    init(ctx) {
      this.env = ctx.env = cabinetNight(ctx); this.env.trophy.visible = true; this.env.frontGlass.visible = true; this.env.flash.angle = 0.14; this.env.flash.penumbra = 0.9;
      this.th = toon('thief'); this.add(this.th.group); this.bar = this.add(makeCrowbar()); this.torch = this.add(makeTorch());
      this.gl = B.makeSparkles(80, { color: '#d8ecff', size: 0.05, life: 1.3, speed: [1.2, 4.2], gravity: 4.5 }); this.add(this.gl.points);
    },
    teardown() { const e = this.env; e.trophy.position.set(0, 1.12, 0); e.trophy.visible = true; e.frontGlass.visible = true; e.flash.intensity = 0; },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, th = this.th, tBreak = 0.82, tGrab = 1.32, gz = -5.0, tx = -0.5, tz = -4.35;
      const swing = ss(0.25, 0.62, lt), strike = ss(0.62, tBreak, lt), reach = ss(1.0, tGrab, lt), pull = ss(tGrab + 0.05, 1.7, lt);
      place(th, tx, 0, tz, Math.PI - 0.2);
      const rest = V(tx + 0.4, 1.1, tz - 0.05), barUp = V(tx + 0.42, 1.95, tz + 0.12), barHit = V(tx + 0.42, 1.42, gz + 0.62), grab = V(tx + 0.5, 1.45, gz - 0.25), out_ = V(tx + 0.42, 1.3, tz - 0.35);
      let hr = mix(mix(rest, barUp, swing), barHit, strike); if (lt > tBreak + 0.1) hr = mix(mix(barHit.clone().add(V(0, 0, 0.1)), grab, reach), out_, pull);
      th.pose({ t: lt, lean: 0.1 + 0.1 * strike * (1 - reach), headPitch: 0.1, look: V(0.05, 1.5, -5.2), brow: 0.5, blink: blinks(lt, 0.2), handR: arm(th, hr, V(0.9, -0.2, -0.4)), handRk: 1, handL: arm(th, V(tx - 0.2, 1.25, tz - 0.12), V(-0.9, -0.4, -0.2)), handLk: 1 });
      const hRW = handW(th, -1), hLW = handW(th, 1);
      this.bar.visible = lt < tBreak + 0.3; this.bar.position.copy(hRW); this.bar.rotation.set(mix(V(0.15, 0, 0), V(0.45, 0, 0), swing).x * (1 - strike) - 1.2 * strike, 0, 0);
      this.torch.position.copy(hLW).add(V(0, 0.02, -0.04)); this.torch.lookAt(this.torch.position.x, this.torch.position.y - 0.04, -5.4);
      e.flash.target.position.set(0.0 + 0.05 * Math.sin(lt * 3), 1.4, -5.4); e.flash.intensity = 230; e.flash.angle = 0.14;
      e.frontGlass.visible = lt < tBreak; this.gl.at(lt - tBreak, V(tx + 0.42, 1.65, gz), ctx.H, 30);
      const tro = e.trophy; tro.visible = true; const gr = ss(tGrab - 0.12, tGrab + 0.2, lt), hold = hRW.clone().add(V(0, -0.36, 0.0));
      tro.position.set(lerp(0, hold.x, gr), lerp(1.12, hold.y, gr), lerp(0, hold.z + 5.4, gr));
      aim(c, V(lerp(0.75, 0.55, lt / 1.78), lerp(1.65, 1.5, lt / 1.78), lerp(-2.0, -2.5, lt / 1.78)).add(hand(lt, 0.006)), V(-0.15, 1.35, -5.0), lerp(42, 38, lt / 1.78));
      e.flash.position.copy(c.position).add(V(0.3, 0.12, 0));
      this.look.focus = c.position.distanceTo(V(-0.1, 1.4, -5.0));
    },
  }));

  // ---------------------------------------------------------------- 27 "This time, there was no dog. It has never been found."  (an empty case; a detective lifts a leash with an empty collar on it)
  out.push(shot('nodog', 57.58, 60.38, LOOK({ focus: 3.6, aperture: 4, maxCoc: 18, subframes: 4, exposure: 0.0, bloom: { strength: 0.2, threshold: 1.1 }, vignette: 0.45 }), {
    init(ctx) {
      this.env = ctx.env = cabinet(ctx); this.env.trophy.visible = false; this.env.frontGlass.visible = false; (this.env.smallTr || []).forEach(t => { t.visible = false; });
      this.dt = toon('detective'); this.add(this.dt.group); this.leash = this.add(makeLeash());
      const R = (n) => { const s = Math.sin(n * 71.3) * 43758.5453; return s - Math.floor(s); };
      this.shards = []; for (let i = 0; i < 16; i++) { const m = new THREE.Mesh(new THREE.CircleGeometry(0.04 + R(i) * 0.05, 3), new THREE.MeshPhysicalMaterial({ color: '#cfe6f0', roughness: 0.05, transparent: true, opacity: 0.55, side: THREE.DoubleSide })); m.rotation.set(-Math.PI / 2, 0, R(i + 5) * 6.28); m.position.set((R(i + 9) - 0.5) * 1.6, 0.012 + i * 0.0004, -4.7 + R(i + 3) * 0.9); this.add(m); this.shards.push(m); }
    },
    teardown() { const e = this.env; e.trophy.visible = true; e.frontGlass.visible = true; (e.smallTr || []).forEach(t => { t.visible = t.userData.vis; }); },
    update(lt, ctx) {
      const c = ctx.camera, dt = this.dt, k = lt / 2.8, z = -3.3, tLift = 1.0, tDog = 1.25;
      // camera first (the head looks at it later); the frame is set low so the captions sit over his legs and the collar stays above them
      aim(c, V(lerp(0.3, 0.6, k), lerp(1.1, 1.2, k), lerp(-0.1, -0.5, k)).add(hand(lt, 0.004)), V(lerp(-0.7, -0.3, k), lerp(0.66, 0.68, k), z), lerp(46, 43, k));
      // he walks in dragging a leash with nothing on the end, stops, turns to us, and lifts it: an empty collar swings
      const x = lerp(-2.5, -0.78, easeOut(clamp01(lt / 1.0))), mv = 1 - ss(0.85, 1.05, lt), lift = ss(tLift, tLift + 0.5, lt);
      place(dt, x, 0, z, lerp(Math.PI / 2, 0.5, ss(0.95, 1.35, lt)));
      const scratch = bump(lt, 1.55, 2.05), shr = bump(lt, 2.05, 2.75), headW_ = headW(dt);
      const ringAt = V(x - 0.4, 0.2, z + 0.15);
      dt.pose({ t: lt, walk: 0.45 * mv, phase: walkPhase(x + 2.5, 0.15), stride: 0.15, lean: 0.05,
        headPitch: 0.12 * (1 - ss(0.9, 1.2, lt)) + 0.22 * bump(lt, tDog - 0.1, 1.75) * 1,
        look: lt < tDog ? V(0, 1.3, -5.4) : lt < 1.85 ? V(x + 0.3, 0.5, z + 0.5) : c.position.clone(),
        brow: 0.5 + 0.4 * ss(tDog, tDog + 0.2, lt), open: 0.18 * bump(lt, tDog, 1.9), smile: -0.15 * ss(tDog, 1.9, lt), blink: blinks(lt, 0.6, 2.3),
        handR: scratch > 0.01 ? arm(dt, headW_.clone().add(V(0.02, 0.2, 0.12)), V(-0.9, 0.3, 0)) : (shr > 0.01 ? { pos: V(-0.56, 0.84 + 0.1 * shr, 0.2), pole: V(-1, -0.3, -0.2) } : null), handRk: Math.max(scratch, shr, 0.001),
        handL: shr > 0.01 ? { pos: V(lerp(0.3, 0.56, shr), lerp(1.1, 0.96, shr), 0.26), pole: V(1, -0.3, -0.2) } : { pos: V(0.28, lerp(0.72, 1.1, lift), lerp(0.1, 0.34, lift)), pole: V(0.9, -0.5, 0) }, handLk: 1 });
      const h = handW(dt, 1), tt = Math.max(0, lt - tLift - 0.2), th = (lt > tLift + 0.2 ? 0.55 : 0) * Math.exp(-1.5 * tt) * Math.cos(9 * tt) + 0.12 * Math.sin(lt * 7) * shr;
      const bHang = h.clone().add(V(0.36 * Math.sin(th), -0.36 * Math.cos(th), 0.03)), bFloor = V(x - 0.55 - 0.2 * (1 - mv), 0.0, z + 0.05);
      this.leash.userData.set(h, bFloor.lerp(bHang, lift), lift);
      this.look.focus = c.position.distanceTo(V(x, 1.0, z));
    },
  }));

  // ---------------------------------------------------------------- 28 "A dog found it in a week. Nobody has found it since."  (the cup dissolves, Pickles tilts his head)
  out.push(shot('end', 60.38, 64.56, LOOK({ focus: 3.6, aperture: 5, maxCoc: 20, subframes: 3, adaptive: { gap: 4, kmax: 12, camGap: 3.5 }, exposure: 0.0, bloom: { strength: 0.3, threshold: 1.0 }, vignette: 0.5 }), {
    init(ctx) {
      this.env = ctx.env = stage(ctx); this.env.pedestal.visible = true; this.D = new Dog(); this.add(this.D.group); this.tro = this.add(P.makeTrophy(1.4));
      this.sp = B.makeSparkles(130, { color: '#ffe2a0', size: 0.13, life: 1.4, speed: [0.5, 2.4], gravity: -0.35 }); this.add(this.sp.points);
    },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, D = this.D, k = lt / 4.18, tApp = 0.54, tVan = 2.0, tConf = 2.9;
      e.spot.intensity = 330; e.kick.intensity = 6; e.cone.material.uniforms.uGain.value = 0.28;
      const app = clamp01((lt - tApp) / 0.5), van = clamp01((lt - tVan) / 0.55), conf = ss(tVan + 0.5, tConf, lt);
      this.tro.visible = lt > tApp && van < 0.995; this.tro.position.set(0, 0.745 + 0.04 * Math.sin(lt * 2), 0.05); this.tro.rotation.y = 0.4 + lt * 0.8 + 6 * van * van;
      this.tro.scale.setScalar(1.4 * Math.max(0.001, spring(app * 0.55, 10, 0.45) * (1 - easeOut(van))));        // 1.4 is the cup's own size
      this.sp.at(lt - tVan, V(0, 1.15, 0.1), ctx.H, 32);
      place(D, 0.52, 0, 1.15, -0.45);
      D.pose({ t: lt, sit: 1, look: V(0, 1.2, 0.05).lerp(V(0.45, 1.1, 5), ss(tVan + 0.1, tVan + 1.0, lt)), ears: lerp(0.7, 0.3, conf), mouth: 0.5 * (1 - ss(tVan - 0.2, tVan + 0.4, lt)) * ss(0.3, 0.6, lt), tongue: 0.8, wag: lerp(1, 0.15, ss(tVan, tVan + 0.6, lt)), tailUp: lerp(0.55, 0.25, conf), brow: lerp(0.6, -0.3, conf), tilt: 0.38 * conf, blink: blinks(lt, 0.4, 1.6, 3.3, 3.8), medal: 0 });
      aim(c, V(lerp(0.15, 0.4, k) + 0.24 * conf, lerp(1.15, 0.98, k) - 0.2 * conf, lerp(4.3, 3.3, k)).add(hand(lt, 0.004)), V(lerp(0.25, 0.4, k) + 0.24 * conf, lerp(1.05, 0.95, k) - 0.2 * conf, 0.5), lerp(31, 27, k));
      this.look.focus = c.position.distanceTo(V(0.3, 1.0, 0.8));
    },
    overlay(o, W, H, lt) {
      const a = lt - 3.2; if (a < 0) return; const s = spring(Math.min(a, 1.2), 11, 0.4), sz = Math.round(H * 0.11 * s);
      o.save(); o.font = `700 ${sz}px Fredoka, sans-serif`; o.textAlign = 'center'; o.textBaseline = 'middle'; o.lineWidth = sz * 0.14; o.strokeStyle = '#241a08'; o.fillStyle = '#ffd870'; o.translate(W * 0.76, H * 0.27); o.rotate(0.12); o.strokeText('?', 0, 0); o.fillText('?', 0, 0); o.restore();
    },
  }));

  return out;
}
