// Pickles film, part A: shots 1-9 (hook, the theft, the search, the ransom, the stake-out)
import * as THREE from 'three';
import * as C from './common.js';
import * as B from './build.js';
import * as P from './props.js';
import * as SO from './sets_out.js';
import * as SI from './sets_in.js';
const { V, ss, lerp, mix, easeOut, easeInOut, win, pulse, bump, blinks, walkPhase, spring, aim, hand, LOOK, shot, toon, place, loc, handW, headW, arm, shrug, faceYaw, Dog } = C;

const stage = (ctx) => ctx.getEnv('stage', () => SI.buildStageFx(ctx));
const london = (ctx) => ctx.getEnv('london', () => SO.buildLondon(ctx));
const hall = (ctx) => ctx.getEnv('hall', () => SI.buildHall(ctx));
const hallNight = (ctx) => ctx.getEnv('hallnight', () => SI.buildHall(ctx, { night: true }));
const office = (ctx) => ctx.getEnv('office', () => SI.buildOffice(ctx));
const park = (ctx) => ctx.getEnv('park', () => SO.buildPark(ctx));

export function shotsA() {
  const out = [];

  // ---------------------------------------------------------------- 01 the trophy in its spotlight, then it is gone
  out.push(shot('hero', 0, 2.72, LOOK({ focus: 2.4, aperture: 7, maxCoc: 22, bloom: { strength: 0.26, threshold: 1.0 }, vignette: 0.45, subframes: 3, exposure: 0.1 }), {
    init(ctx) {
      this.env = ctx.env = stage(ctx); const e = this.env;
      this.tro = this.add(P.makeTrophy(1.35)); this.tro.position.set(0, 0.745, 0);
      this.sp = B.makeSparkles(80, { color: '#ffe2a0', size: 0.1, life: 0.9, speed: [0.3, 1.3], gravity: 0.5 }); this.add(this.sp.points);
      e.pedestal.visible = true;
    },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, k = lt / 2.72;
      this.tro.rotation.y = 0.5 + lt * 1.1; this.tro.position.y = 0.745 + 0.012 * Math.sin(lt * 3);
      const fl = lt > 1.15 && lt < 1.4 ? 0.55 + 0.45 * Math.sin(lt * 75) : 1;            // anticipation flicker
      const black = ss(1.4, 1.43, lt) * (1 - ss(1.58, 1.72, lt));
      this.tro.visible = lt < 1.47; e.spot.intensity = 520 * fl * (1 - black); e.kick.intensity = 9 * (1 - black); e.cone.material.uniforms.uGain.value = 0.3 * fl * (1 - black);
      this.sp.at(lt - 1.46, V(0, 1.12, 0), ctx.H, 28);
      const a = lerp(-0.55, 0.42, easeInOut(k)), r = lerp(2.75, 2.15, k);
      aim(c, V(Math.sin(a) * r, lerp(1.4, 1.2, k), Math.cos(a) * r).add(hand(lt, 0.005)), V(0, 0.93, 0), 28);
      this.look.focus = c.position.distanceTo(V(0, 1.05, 0));
    },
  }));

  // ---------------------------------------------------------------- 02 "A dog found it."
  out.push(shot('dog_hook', 2.72, 4.45, LOOK({ focus: 2.5, aperture: 8, maxCoc: 24, bloom: { strength: 0.2, threshold: 1.1 }, vignette: 0.42, subframes: 3 }), {
    init(ctx) {
      this.env = ctx.env = stage(ctx); const e = this.env; e.pedestal.visible = true;
      this.dog = new Dog(); this.add(this.dog.group); this.dog.group.position.set(-0.4, 0, 0.9); this.dog.group.rotation.y = 0.2;
      this.tro = this.add(P.makeTrophy(1.35)); this.tro.position.set(0, 0.745, 0); this.tro.visible = false;
      this.sp = B.makeSparkles(150, { color: '#ffe2a0', size: 0.1, life: 1.0, speed: [0.8, 3], gravity: 0.5 }); this.add(this.sp.points);
      this.glow = this.add(new THREE.PointLight('#ffd68a', 0, 6, 2)); this.glow.position.set(0, 1.2, 0.8);
    },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, k = lt / 1.73, tPop = 1.31, a = lt - tPop;
      e.spot.intensity = 320; e.kick.intensity = 9; e.cone.material.uniforms.uGain.value = 0.3;
      const pop = a < 0 ? 0 : spring(Math.min(a, 1.4), 10, 0.5);
      this.tro.visible = a >= 0; this.tro.scale.setScalar(1.35 * Math.max(0.001, pop)); this.tro.rotation.y = 0.5 + lt * 1.1;
      this.glow.intensity = 60 * pulse(a, 0.12, 0.55); this.sp.at(a, V(0, 1.15, 0), ctx.H, 34);
      const camP = V(lerp(0.15, 0.0, k), lerp(0.85, 0.8, k), lerp(4.3, 3.9, k)).add(hand(lt, 0.005));
      const toCam = camP.clone().add(V(0, -0.05, 0)), tro = V(0, 1.1, 0), ped = V(0, 0.95, 0);
      const glance = a < 0 ? 0 : bump(a, 0.12, 0.7);
      const look = mix(mix(ped, toCam, ss(0.5, 0.95, lt)), tro, glance * 0.9);
      this.dog.pose({ t: lt, sit: ss(-0.05, 0.25, lt), ears: 0.55 + 0.2 * pulse(a, 0.1, 0.3), mouth: 0.25 + 0.4 * ss(1.0, 1.5, lt), tongue: ss(1.0, 1.5, lt), tilt: 0.25 * win(lt, 0.7, 1.7, 0.2), brow: ss(0.7, 0.95, lt), blink: blinks(lt, 0.45, 1.55), wag: 0.4 + 0.6 * ss(1.2, 1.5, lt), tailUp: 0.4, look });
      aim(c, camP, V(-0.1, lerp(0.72, 0.78, k), 0.3), 32);
      this.look.focus = c.position.distanceTo(V(-0.4, 0.5, 0.9));
    },
  }));

  // ---------------------------------------------------------------- 03 London, March 1966
  out.push(shot('london', 4.45, 7.92, LOOK({ focus: 6.5, aperture: 3, maxCoc: 18, nearBlur: 0.6, subframes: 2, bloom: { strength: 0.14, threshold: 1.3 }, rays: { strength: 0.12, color: '#ffc98a' } }), {
    init(ctx) {
      this.env = ctx.env = london(ctx); const e = this.env; e.bus.visible = e.cab.visible = e.car.visible = e.banner.visible = true;
      e.car.position.set(60, 0, 0.1); e.bin.position.set(-3.4, 0, -4.6); e.bin.userData.lid.rotation.set(0, 0, 0); e.cab.rotation.y = Math.PI / 2;
    },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, k = lt / 3.47;
      const bx = -4.6 + 9 * lt; e.bus.position.set(bx, 0, 6.1); e.cab.position.set(-19 + 9.5 * lt, 0, 6.1);
      const tilt = easeInOut(ss(1.55, 3.25, lt)), camP = V(-2.4 + 0.3 * k, 1.2, 12.5).add(hand(lt, 0.008));
      aim(c, camP, mix(V(-2.2, 2.9, -3), V(18, 74, -150), tilt), lerp(40, 35, k));
      this.look.focus = lt < 0.5 ? 6.6 : lerp(15.5, 165, ss(0.5, 1, tilt) * ss(0.2, 0.9, tilt)) * ss(0.5, 0.9, lt) + 6.6 * (1 - ss(0.5, 0.9, lt)); this.look.aperture = lerp(4, 1.2, ss(0.5, 1, tilt));
    },
    overlay(o, W, H, lt) { C.typedTag(o, W, H, 'LONDON \u00b7 MARCH 1966', lt, 0.5, { y: 0.1, hold: 2.9 }); },
  }));

  // ---------------------------------------------------------------- 04 the glass case at the stamp show
  out.push(shot('hall', 7.92, 11.12, LOOK({ focus: 6, aperture: 6, maxCoc: 22, subframes: 3, exposure: 0.08, bloom: { strength: 0.16, threshold: 1.2 }, vignette: 0.34 }), {
    init(ctx) {
      this.env = ctx.env = hall(ctx); const e = this.env; e.case.userData.glass.visible = true; e.trophy.visible = true; e.trophy.position.y = e.case.userData.floorY;
      this.T = [toon('visitor1'), toon('visitor2', { hat: '#8a3a4a', hatType: 'cap' }), toon('visitor1', { hat: '#5a4a3a', coatColor: '#5b6a8a', shirt: '#5b6a8a' })]; this.T.forEach(t => this.add(t.group));
      this.sp = B.makeSparkles(6, { color: '#fff4d0', size: 0.5, life: 0.55, speed: [0.0, 0.04], gravity: 0, gain: 4 }); this.add(this.sp.points);
    },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, k = easeInOut(lt / 3.2), [t1, t2, t3] = this.T;
      // one visitor peers at the case with his hands behind his back, one points, one strolls through the background
      place(t1, -1.3, 0, -3.5, faceYaw(-1.3, -3.5, 0, -5)); t1.pose({ t: lt, lean: 0.28 + 0.05 * Math.sin(lt * 1.5), look: V(0, 1.2, -5), headPitch: 0.12, blink: blinks(lt, 0.7, 2.3), smile: 0.25, handR: { pos: V(-0.1, 0.85, -0.22) }, handRk: 1, handL: { pos: V(0.1, 0.85, -0.22) }, handLk: 1 });
      place(t2, 1.35, 0, -3.8, faceYaw(1.35, -3.8, 0, -5)); const pt = ss(0.4, 0.9, lt);
      t2.pose({ t: lt, look: mix(V(0, 1.2, -5), V(0.5, 1.5, 1), ss(2.0, 2.5, lt)), handR: arm(t2, mix(V(1.35, 0.9, -3.4), V(0.45, 1.2, -4.9), pt), V(-0.5, -0.6, 0.3)), handRk: pt * (1 - ss(2.3, 2.7, lt)), smile: 0.4, open: 0.3 * pt, blink: blinks(lt, 1.4) });
      const s = 2.6 - 1.15 * lt; place(t3, s, 0, -7.6, -Math.PI / 2); t3.pose({ t: lt, walk: 1, phase: walkPhase(1.15 * lt, 0.2), stride: 0.2, look: V(s - 3, 1.5, -7.6) });
      this.sp.at(lt - 1.43, V(-0.35, 1.55, -4.62), ctx.H, 36);
      aim(c, V(lerp(0.85, 0.2, k), lerp(1.55, 1.4, k), lerp(3.6, -1.35, k)).add(hand(lt, 0.007)), V(0, lerp(1.28, 1.36, k), -5), lerp(42, 30, k));
      this.look.focus = c.position.distanceTo(V(0, 1.3, -5)); this.look.aperture = lerp(4, 8, k);
    },
  }));

  // ---------------------------------------------------------------- 05 the theft: the thief is lit from below by the trophy's glow
  out.push(shot('theft', 11.12, 13.31, LOOK({ focus: 2.6, aperture: 7, maxCoc: 22, subframes: 2, exposure: 0.18, vignette: 0.5, bloom: { strength: 0.22, threshold: 1.0 } }), {
    init(ctx) {
      this.env = ctx.env = hallNight(ctx); const e = this.env; e.case.userData.glass.visible = true; e.trophy.visible = true;
      this.s0 = e.trophy.scale.x; this.th = toon('thief'); this.add(this.th.group);
      this.glow = this.add(new THREE.PointLight('#ffd27a', 0, 4, 2)); this.rim = this.add(new THREE.PointLight('#7f9cff', 9, 9, 2)); this.rim.position.set(0.9, 2.3, -3.0); this.sp = B.makeSparkles(45, { color: '#ffe8b8', size: 0.07, life: 0.6, speed: [0.2, 1.0], gravity: 0.3 }); this.add(this.sp.points);
    },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, T = this.th, fy = e.case.userData.floorY, pl = e.plinth.position;
      const lift = 0.78 * ss(0.15, 0.6, lt) * (1 - ss(1.3, 1.65, lt)); e.case.userData.lid.position.y = lift; const gy = 1.18 + lift;
      // he sneaks in facing the case, works, smirks at us, turns and walks off into the dark
      const inD = 0.85 * (1 - ss(0, 0.45, lt)), outD = Math.max(0, lt - 1.95) * 1.1, turn = ss(1.72, 2.0, lt), free = ss(1.5, 1.75, lt);
      place(T, 0, 0, -4.15 + inD + outD, Math.PI * (1 - turn));
      const walk = ss(0, 0.08, lt) * (1 - ss(0.38, 0.45, lt)) + ss(1.95, 2.05, lt);
      // the trophy (origin at its base, a child of the plinth): grabbed, pulled inside the coat, hidden
      const grab = ss(0.62, 0.95, lt), pull = ss(0.95, 1.25, lt), rest = V(0, fy, -5), lifted = V(0.05, fy + 0.05, -4.82), inCoat = V(0.02, 0.62, -4.38);
      const tp = mix(mix(rest, lifted, grab), inCoat, pull), tc = tp.clone().add(V(0, 0.3, 0));
      e.trophy.position.set(tp.x - pl.x, tp.y - pl.y, tp.z - pl.z); e.trophy.rotation.z = 0.5 * pull; e.trophy.visible = lt < 1.26;
      this.glow.position.set(tc.x, tc.y + 0.1, tc.z + 0.45); this.glow.intensity = 5 * (1 - ss(1.2, 1.3, lt)) * ss(0, 0.2, lt);
      this.sp.at(lt - 1.24, V(0.02, 1.05, -4.45), ctx.H, 34);
      const holdGlass = ss(0.12, 0.35, lt) * (1 - ss(1.62, 1.75, lt));
      const rT = mix(V(0.37, gy - 0.05, -5), tc.clone().add(V(0.13, 0, 0.04)), grab);
      T.pose({ t: lt, walk, phase: walkPhase(0.85 - inD + outD, 0.2), stride: 0.2, lean: 0.1 * grab * (1 - pull), look: lt < 1.35 ? mix(V(0, 1.3, -5), V(0, 1.0, -4.5), grab) : mix(c.position, V(0, 1.3, 5), turn),
        handL: arm(T, V(-0.37, gy - 0.05, -5), V(0.8, -0.3, 0)), handLk: holdGlass, handR: arm(T, rT, V(-0.8, -0.3, 0)), handRk: Math.max(ss(0.12, 0.35, lt) * (1 - grab), grab * (1 - ss(1.25, 1.5, lt))) * (1 - free),
        brow: -0.35 * (1 - free) + 0.4 * free * (1 - turn), smile: 0.15 + 0.7 * ss(1.35, 1.6, lt) * (1 - turn), winkL: pulse(lt, 1.58, 0.1), blink: blinks(lt, 0.3), crouch: 0.1 * walk });
      const k = lt / 2.19; aim(c, V(lerp(0.6, 0.4, k), lerp(1.95, 1.8, k), lerp(-6.75, -6.3, k)).add(hand(lt, 0.005)), V(0.0, 1.38, -4.5), 34);
      this.look.focus = c.position.distanceTo(V(0, 1.5, -4.3));
    },
    teardown() { const e = this.env; e.case.userData.lid.position.y = 0; e.case.userData.glass.visible = true; e.trophy.visible = true; e.trophy.rotation.z = 0; e.trophy.scale.setScalar(this.s0); e.trophy.position.set(0, e.case.userData.floorY, 0); },
    overlay(o, W, H, lt) { C.typedTag(o, W, H, 'SUNDAY \u00b7 20 MARCH 1966', lt, 0.25, { y: 0.1, hold: 1.9 }); },
  }));

  // ---------------------------------------------------------------- 06 the police search: a whip-pan from the bin to the post box
  out.push(shot('police', 13.31, 15.95, LOOK({ focus: 7, aperture: 7, maxCoc: 20, subframes: 3, motionBlur: 1.3, mbFill: 1 }), {
    init(ctx) {
      this.env = ctx.env = london(ctx); const e = this.env; e.bus.position.set(-300, 0, 6); e.cab.position.set(-300, 0, 9); e.car.position.set(-300, 0, 0); e.banner.visible = false;
      this.lampX = e.lamps[2].position.x; e.lamps[2].position.x = 9;
      e.bin.position.set(-1.6, 0, -4.2); e.postbox.position.set(1.9, 0, -4.1); this.bA = toon('bobby'); this.bB = toon('bobby', { skin: '#d9a47e', stache: true }); this.add(this.bA.group); this.add(this.bB.group);
      const bm = new THREE.MeshStandardMaterial({ color: '#4a2e1d', roughness: 0.6 }); this.boot = this.add(new THREE.Group());
      const b1 = new THREE.Mesh(new THREE.CapsuleGeometry(0.07, 0.24, 4, 10), bm); b1.rotation.z = Math.PI / 2; const b2 = new THREE.Mesh(new THREE.SphereGeometry(0.085, 12, 8), bm); b2.position.set(0.17, -0.01, 0); const b3 = new THREE.Mesh(new THREE.CapsuleGeometry(0.06, 0.18, 4, 10), bm); b3.position.set(-0.1, 0.13, 0); this.boot.add(b1, b2, b3); this.boot.visible = false;
    },
    teardown() { const e = this.env; e.bin.userData.lid.position.set(0, 0.76, 0); e.bin.userData.lid.rotation.set(0, 0, 0); e.lamps[2].position.x = this.lampX; e.banner.visible = true; },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, A = this.bA, Bb = this.bB, pan = easeInOut(ss(1.12, 1.55, lt));
      // A: lifts the lid, peers in, pulls out a boot, holds it up in disgust, tosses it
      const lid = ss(0.12, 0.4, lt) * (1 - ss(1.55, 1.7, lt)), peer = ss(0.35, 0.65, lt) * (1 - ss(0.85, 1.0, lt)), pull = ss(0.85, 1.15, lt), toss = ss(1.2, 1.5, lt);
      place(A, -2.35, 0, -4.1, faceYaw(-2.35, -4.1, -1.6, -4.2)); e.bin.userData.lid.position.set(0.15 * lid, 0.76 + 0.34 * lid, 0.12 * lid); e.bin.userData.lid.rotation.set(0, 0, -0.9 * lid);
      const bootP = mix(V(-1.6, 0.55, -4.2), V(-1.95, 1.4, -3.95), pull);
      A.pose({ t: lt, lean: 0.38 * peer + 0.08 * lid, crouch: 0.15 * peer, headPitch: 0.3 * peer, look: peer > 0.1 ? V(-1.6, 0.6, -4.2) : (pull > 0.2 ? bootP : V(0, 1.5, 4)), handR: arm(A, mix(V(-1.55, 1.0, -4.2), bootP, pull), V(0, -0.6, 0.2)), handRk: Math.max(lid, pull) * (1 - toss), handL: arm(A, V(-1.45, 1.05, -4.05), V(0.5, -0.5, 0.2)), handLk: lid * (1 - ss(0.9, 1.1, lt)), blink: blinks(lt, 0.2, 1.05), smile: -0.35 * pull, brow: 0.5 * pull, open: 0.3 * pull });
      this.boot.visible = pull > 0.01 && toss < 0.98; const tossP = mix(bootP, V(-4.2, 0.3, -2.8), toss).add(V(0, 1.4 * Math.sin(Math.PI * toss), 0)); this.boot.position.copy(tossP); this.boot.rotation.set(0.4 * toss, 0.5, 6 * toss * toss);
      // B: peers into the post box slot, straightens, shrugs on "Nothing."
      const bend = ss(1.35, 1.65, lt) * (1 - ss(1.88, 2.02, lt)), sh = ss(1.88, 2.12, lt), sg = shrug(Bb, sh);
      place(Bb, 1.9 + 0.95, 0, -4.1, faceYaw(2.85, -4.1, 1.9, -4.1));
      Bb.pose({ t: lt, lean: 0.32 * bend, headPitch: 0.25 * bend, look: bend > 0.1 ? V(1.9, 1.3, -3.9) : V(0, 1.6, 3), handR: sh > 0.02 ? sg.R : arm(Bb, V(1.9, 1.15, -3.7)), handRk: Math.max(sh, 0.8 * bend), handL: sg.L, handLk: sh, smile: -0.4 * sh, brow: 0.7 * sh, squash: 0.1 * sh, headTilt: 0.25 * sh, lean: -0.05 * sh, blink: blinks(lt, 1.8, 2.3) });
      // camera: fixed position, whips from the bin to the post box
      const yaw = lerp(-0.23, 0.27, pan), fast = ss(1.0, 1.15, lt) * (1 - ss(1.55, 1.7, lt)); this.look.subframes = fast > 0.01 ? 8 : 3; this.look.shutter = lerp(0.5, 0.85, fast); const  camP = V(0.1, 1.25, 4.6).add(hand(lt, 0.006)), push = 0.05 * lt;
      const dirv = V(Math.sin(yaw), -0.02, -Math.cos(yaw)); aim(c, camP.clone().addScaledVector(dirv, push), camP.clone().add(dirv.multiplyScalar(10)), 30);
      this.look.focus = lt < 1.25 ? 7.0 : 6.6;
    },
  }));

  // ---------------------------------------------------------------- 07 the ransom letter arrives
  out.push(shot('ransom', 15.95, 18.40, LOOK({ focus: 2.6, aperture: 6, maxCoc: 20, subframes: 3, exposure: -0.05, bloom: { strength: 0.15, threshold: 1.2 }, rays: { strength: 0.16, color: '#ffc27a' } }), {
    init(ctx) {
      this.env = ctx.env = office(ctx); const e = this.env; this.fa = toon('official'); this.add(this.fa.group); e.deskLamp.intensity = 12;
      this.envl = this.add(P.makePaper(0.3, 0.2, (x, W, H) => { x.fillStyle = '#7a1f2a'; x.fillRect(W - 90, 14, 70, 60); x.fillStyle = '#1a1a1a'; x.font = 'bold 30px serif'; x.fillText('FOOTBALL ASSOCIATION', 24, H * 0.55); }, { px: 512, tint: '#e9dcb8' }));
      this.letter = this.add(SI.ransomLetter(0.42, 0.3));
    },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, T = this.fa, k = lt / 2.45;
      place(T, 0, 0, -4.15, 0);
      const showEnv = 1 - ss(0.7, 0.95, lt), pull = ss(0.75, 1.15, lt), read = ss(1.15, 1.5, lt), shock = ss(1.58, 1.82, lt), settle = ss(2.0, 2.4, lt);
      // hands hold the envelope low, then the letter low and tilted toward him so the camera sees both his face and the text
      const hp = mix(V(0, 1.0, -3.72), V(0, 0.98 + 0.04 * shock, -3.7), read), lh = V(0.2, hp.y - 0.02, hp.z), rh = V(-0.2, hp.y - 0.02, hp.z);
      T.pose({ t: lt, sit: 1, lean: 0.05 - 0.1 * shock + 0.05 * settle, look: shock > 0.2 ? V(0.4, 1.4, -1.2) : V(0, 1.0, -3.7), headPitch: 0.12 * (1 - shock), blink: blinks(lt, 0.4, 1.3, 2.2), brow: 0.15 + 0.95 * shock - 0.6 * settle, open: 0.9 * shock * (1 - settle * 0.5), smile: -0.2 * shock, squash: -0.14 * pulse(lt, 1.7, 0.2),
        handL: arm(T, lh, V(0.8, -0.3, 0.1)), handLk: 1, handR: arm(T, rh, V(-0.8, -0.3, 0.1)), handRk: 1 });
      this.envl.visible = showEnv > 0.02; this.envl.position.set(0, 1.0, -3.72); this.envl.rotation.set(-0.6, 0, 0.08); this.envl.scale.setScalar(0.5 + 0.5 * showEnv);
      this.letter.visible = pull > 0.02; this.letter.position.set(0, hp.y + 0.085, hp.z + 0.02); this.letter.rotation.set(-0.7 - 0.1 * shock, 0, 0.02 * Math.sin(lt * 9) * shock); this.letter.scale.setScalar(lerp(0.4, 1, easeOut(pull)));
      aim(c, V(lerp(0.5, 0.1, k), lerp(1.5, 1.42, k), lerp(-1.1, -1.9, k)).add(hand(lt, 0.005)), V(0, 1.06, -4.0), lerp(36, 30, k));
      this.look.focus = c.position.distanceTo(V(0, 1.3, -4.1));
    },
    teardown() { this.env.deskLamp.intensity = 20; },
  }));

  // ---------------------------------------------------------------- 08 fifteen thousand pounds
  out.push(shot('money', 18.40, 20.365, LOOK({ focus: 2.3, aperture: 7, maxCoc: 22, subframes: 3, exposure: -0.12, bloom: { strength: 0.2, threshold: 1.1 }, vignette: 0.36 }), {
    init(ctx) {
      this.env = ctx.env = office(ctx); const e = this.env; e.deskLamp.intensity = 5; e.chair.visible = false; this.letter = this.add(SI.ransomLetter(0.46, 0.33)); this.letter.rotation.set(-Math.PI / 2, 0, 0.1); this.letter.position.set(-0.14, 0.815, -3.42);
      this.bag = this.add(P.makeMoneyBag()); this.coins = []; const gm = new THREE.MeshStandardMaterial({ color: '#e8b53a', metalness: 1, roughness: 0.25 });
      for (let i = 0; i < 18; i++) { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.006, 14), gm); m.castShadow = true; this.add(m); this.coins.push({ m, a: i * 2.4, sp: 0.5 + (i % 5) * 0.16, up: 1.2 + (i % 4) * 0.5, spin: 5 + i }); }
      this.sp = B.makeSparkles(60, { color: '#ffd56a', size: 0.08, life: 0.8, speed: [0.5, 1.8], gravity: 1.5 }); this.add(this.sp.points);
      this.cx = 0.22; this.cz = -3.42;
    },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, k = lt / 1.965, hit = 1.41, tf = 0.62, a = lt - (hit - tf);     // falls for 0.62 s and lands on "pounds"
      const dropped = a >= 0, tt = Math.min(a, tf) / tf, since = lt - hit;
      let y; if (!dropped) y = 3.2; else if (since < 0) y = 0.81 + 0.15 + 2.3 * (1 - tt * tt); else { const b = since; y = 0.81 + 0.15 + Math.abs(Math.sin(b * 12)) * 0.13 * Math.exp(-b * 5); }
      const sq = since > 0 ? 0.2 * Math.exp(-since * 11) * Math.cos(since * 26) : 0;
      this.bag.visible = dropped; this.bag.scale.set(0.75 * (1 + sq), 0.75 * (1 - sq), 0.75 * (1 + sq)); this.bag.position.set(this.cx, y - 0.15, this.cz); this.bag.rotation.set(0, 0.5, 0.12 * Math.sin(a * 9) * (since < 0 ? 1 : 0));
      this.sp.at(since, V(this.cx, 0.9, this.cz), ctx.H, 30);
      this.coins.forEach((q) => { const t2 = since; q.m.visible = t2 > 0; if (t2 > 0) { const d = q.sp * t2; q.m.position.set(this.cx + Math.cos(q.a) * d * 0.5, 0.82 + Math.max(0, q.up * t2 - 4.9 * t2 * t2), this.cz + Math.sin(q.a) * d * 0.4); q.m.rotation.set(q.spin * t2, 0, q.spin * t2 * 0.5); } });
      const shake = since > 0 ? 0.012 * Math.exp(-since * 14) * Math.sin(since * 70) : 0;
      aim(c, V(lerp(0.2, 0.05, k), lerp(2.3, 2.15, k), lerp(-1.1, -1.35, k)).add(hand(lt, 0.004)).add(V(shake, shake, 0)), V(0.08, 0.9, -3.45), 36);
      this.look.focus = c.position.distanceTo(V(0.08, 0.9, -3.45));
    },
    teardown() { this.env.deskLamp.intensity = 20; this.env.chair.visible = true; },
  }));

  // ---------------------------------------------------------------- 09 the stake-out
  out.push(shot('stakeout', 20.365, 21.84, LOOK({ focus: 11, aperture: 4, maxCoc: 20, nearBlur: 0.8, subframes: 2, exposure: 0.04 }), {
    init(ctx) {
      this.env = ctx.env = park(ctx); const e = this.env; e.bench.position.set(-0.6, 0, -2.4); e.bench.rotation.y = 0; e.bin.position.set(2.7, 0, -2.5); e.hedge.scale.y = 0.78; this.lampX = e.lamp.position.x; e.lamp.position.x = 4.2;
      this.tree = this.add(B.makeTree(21, { h: 5.5, leaf: '#4f8a38' })); this.tree.position.set(-1.9, 0, -6.1);
      this.dA = toon('detective'); this.dB = toon('detective2'); this.gb = toon('gobetween'); [this.dA, this.dB, this.gb].forEach(t => this.add(t.group));
      this.news = this.add(P.makePaper(0.5, 0.36, P.headlineDraw('RACE RESULTS'), { px: 512 })); this.sack = this.add(P.makeMoneyBag()); this.sack.scale.setScalar(0.45);
    },
    teardown() { this.env.hedge.scale.y = 1; this.env.lamp.position.x = this.lampX; },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, k = lt / 1.475, A = this.dA, Bd = this.dB, G = this.gb;
      // A: pressed against the trunk, eyes peeking over a newspaper; B: only a hat and eyes above the hedge
      const gx = 2.5 - 1.5 * lt;
      place(A, -1.4, 0, -6.0, faceYaw(-1.4, -6, 0, 3)); A.pose({ t: lt, lean: 0.08, look: V(gx, 1.5, -1.4), brow: 0.5, blink: blinks(lt, 0.7), smile: -0.1, handL: arm(A, V(-1.26, 1.2, -5.7), V(0.8, -0.2, 0.1)), handLk: 1, handR: arm(A, V(-1.54, 1.2, -5.7), V(-0.8, -0.2, 0.1)), handRk: 1 });
      this.news.position.set(-1.4, 1.3, -5.7); this.news.rotation.set(-0.12, faceYaw(-1.4, -6, 0, 3), 0);
      place(Bd, 2.4, 0, -7.2, faceYaw(2.4, -7.2, 0, 3)); Bd.pose({ t: lt, lean: 0.05, look: V(gx, 1.4, -1.4), headPitch: -0.05, brow: 0.5, blink: blinks(lt, 0.4, 1.2), smile: -0.2 });
      const s = 1.5 * lt; place(G, gx, 0, -1.4, -Math.PI / 2 + 0.1); const lk = V(gx + 1.5 * Math.sin(lt * 5), 1.5, -1.4 + 4 * Math.cos(lt * 4));
      G.pose({ t: lt, walk: 1, phase: walkPhase(s, 0.22), stride: 0.22, look: lk, brow: 0.5, smile: -0.2, blink: blinks(lt, 0.5), lean: 0.05 });
      this.sack.position.copy(handW(G, 1)).add(V(0.0, -0.2, 0.0)); this.sack.rotation.z = 0.1 * Math.sin(lt * 6);
      aim(c, V(lerp(0.0, 0.5, k), lerp(1.3, 1.2, k), lerp(8.0, 6.6, k)).add(hand(lt, 0.006)), V(lerp(-0.4, 0.2, k), 1.25, -3.5), 42);
      this.look.focus = c.position.distanceTo(V(gx, 1.2, -1.4)) + 0.5 * ss(0.6, 1.2, lt);
    },
  }));
  return out;
}
