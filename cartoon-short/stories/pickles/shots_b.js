// Pickles film, part B: shots 10-20 (the arrest, the empty-handed thief, a week of silence, Corbett and Pickles, the parcel, the reveal, England win, Pickles the star)
import * as THREE from 'three';
import * as C from './common.js';
import * as B from './build.js';
import * as P from './props.js';
import * as SO from './sets_out.js';
import * as SI from './sets_in.js';
const { V, clamp01, ss, lerp, mix, easeOut, easeInOut, win, pulse, bump, blinks, walkPhase, dogPhase, trap, spring, aim, hand, LOOK, shot, toon, place, loc, handW, headW, arm, shrug, faceYaw, Dog } = C;

const stage = (ctx) => ctx.getEnv('stage', () => SI.buildStageFx(ctx));
const office = (ctx) => ctx.getEnv('office', () => SI.buildOffice(ctx));
const park = (ctx) => ctx.getEnv('park', () => SO.buildPark(ctx));
const suburb = (ctx) => ctx.getEnv('suburb', () => SO.buildSuburb(ctx));
const wembley = (ctx) => ctx.getEnv('wembley', () => SO.buildStadium(ctx, { kind: 'wembley' }));

// the stake-out park, set up exactly as in shot 09 so the arrest is the same place a heartbeat later
function parkSetup(sh, ctx) {
  const e = sh.env = ctx.env = park(ctx);
  e.bench.position.set(-0.6, 0, -2.4); e.bench.rotation.y = 0; e.bin.position.set(2.7, 0, -2.5); e.hedge.scale.y = 0.78; sh.lampX = e.lamp.position.x; e.lamp.position.x = 4.2;
  sh.tree = sh.add(B.makeTree(21, { h: 5.5, leaf: '#4f8a38' })); sh.tree.position.set(-1.9, 0, -6.1);
}
const parkTear = (sh) => { sh.env.hedge.scale.y = 1; sh.env.lamp.position.x = sh.lampX; };

const DAYS = [['20', 'SUNDAY'], ['21', 'MONDAY'], ['22', 'TUESDAY'], ['23', 'WEDNESDAY'], ['24', 'THURSDAY'], ['25', 'FRIDAY'], ['26', 'SATURDAY'], ['27', 'SUNDAY']].map(([day, wd]) => ({ head: 'MARCH 1966', day, wd }));
const XP = -2.6, ZP = -3.2;                       // where the parcel lies: against the foot of the garden wall

export function shotsB() {
  const out = [];

  // ---------------------------------------------------------------- 10 "...and arrested the man who came to collect."
  out.push(shot('arrest', 21.84, 24.02, LOOK({ focus: 6, aperture: 5, maxCoc: 20, subframes: 6, shutter: 0.4, exposure: 0.04 }), {
    init(ctx) {
      parkSetup(this, ctx);
      this.dA = toon('detective'); this.dB = toon('detective2'); this.gb = toon('gobetween'); [this.dA, this.dB, this.gb].forEach(t => this.add(t.group));
      this.sack = this.add(P.makeMoneyBag()); this.sack.scale.setScalar(0.45); this.cuffs = this.add(P.makeCuffs());
      this.news = this.add(P.makePaper(0.5, 0.36, P.headlineDraw('RACE RESULTS'), { px: 512 }));
    },
    teardown() { parkTear(this); },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, A = this.dA, Bd = this.dB, G = this.gb, k = lt / 2.18, gz = -1.4, tStop = 0.5, tDrop = 0.6;
      const gx = (t) => 0.29 - 1.1 * Math.min(t, tStop);
      // the go-between: strolls left with the sack, freezes (his hat jumps), drops it, hands up, then they cuff him
      const poseG = (t) => {
        const x = gx(t), turn = ss(0.5, 0.78, t), eng = ss(0.62, 0.8, t), down = ss(0.98, 1.12, t), walk = 1 - ss(tStop - 0.04, tStop + 0.06, t);
        place(G, x, 0, gz, lerp(-Math.PI / 2 + 0.1, -0.12, turn));
        G.pose({ t, walk, phase: walkPhase(1.1 * Math.min(t, tStop), 0.22), stride: 0.22, lean: 0.05,
          look: t < 0.5 ? V(x - 3, 1.5, gz + 3 * Math.sin(t * 4)) : mix(V(-1.0, 1.6, -1.2), V(1.0, 1.6, -1.2), ss(0.6, 0.84, t)),
          brow: 0.5 * ss(0.5, 0.6, t), open: 0.9 * ss(0.52, 0.62, t) * (1 - ss(1.1, 1.3, t)), smile: -0.2 - 0.4 * ss(1.1, 1.4, t), squash: -0.12 * pulse(t, 0.58, 0.14), blink: blinks(t, 0.3), headPitch: 0.35 * ss(1.25, 1.6, t),
          handL: { pos: mix(V(0.36, 1.55, 0.16), V(0.07, 0.98, 0.34), down), pole: V(0.9, -0.3, -0.1) }, handLk: eng,
          handR: { pos: mix(V(-0.36, 1.55, 0.16), V(-0.07, 0.98, 0.34), down), pole: V(-0.9, -0.3, -0.1) }, handRk: eng });
        C.hatPop(G, 0.16 * bump(t, 0.52, 0.8), 0.35 * bump(t, 0.52, 0.8));
      };
      poseG(tDrop); const h0 = handW(G, 1).add(V(0, -0.2, 0)); poseG(lt);
      // the sack: held, dropped on the fright, bounces, lies there, then detective A scoops it up and shows it off on "collect"
      const dd = lt - tDrop, ground = 0.0, hit = Math.sqrt(Math.max(0.0001, (h0.y - ground) / 4.9)), since = dd - hit;
      const bounce = since > 0 ? 0.08 * Math.abs(Math.sin(since * 11)) * Math.exp(-since * 7) : 0, sq = since > 0 ? 0.2 * Math.exp(-since * 12) * Math.cos(since * 28) : 0;
      const S0 = V(h0.x - 0.04, ground, h0.z + 0.02);
      const aE = V(-0.74, 0, -1.28), bE = V(0.36, 0, -1.52), showHand = V(aE.x - 0.27, 1.72, aE.z + 0.25), lift = ss(1.3, 1.58, lt);
      const sackHand = mix(S0.clone().add(V(0, 0.2, 0)), showHand, easeOut(lift));
      let sp; if (lt < tDrop) sp = handW(G, 1).add(V(0, -0.2, 0)); else if (lt < 1.02) sp = dd < hit ? V(S0.x, Math.max(ground, h0.y - 4.9 * dd * dd), S0.z) : V(S0.x, ground + bounce, S0.z); else sp = sackHand.clone().add(V(0, -0.2 * ss(1.0, 1.3, lt), 0)).lerp(S0, 1 - ss(1.0, 1.25, lt));
      this.sack.position.copy(sp); this.sack.scale.set(0.45 * (1 + sq), 0.45 * (1 - sq), 0.45 * (1 + sq)); this.sack.rotation.set(0, 0.5, lt > tDrop && lt < 1.1 ? 0.4 * ss(tDrop, tDrop + 0.3, lt) : 0);
      this.cuffs.visible = lt > 1.1; this.cuffs.userData.at(handW(G, 1), handW(G, -1));
      // the newspaper detective A was hiding behind is thrown away as he leaps out
      const nd = Math.max(0, lt - 0.1); this.news.position.set(-1.4 - 0.5 * nd, Math.max(0.03, lt < 0.1 ? 1.3 : 1.3 - 3.3 * nd * nd), -5.7 + 0.8 * nd); this.news.rotation.set(-0.12 - 3 * nd, faceYaw(-1.4, -6, 0, 3) + 2 * nd, 1.5 * nd);
      // A and B burst out of hiding, sprint at him and take an arm each (the grip is on the upper arm / forearm, not across his body)
      const rA = clamp01((lt - 0.08) / 0.92), rB = clamp01((lt - 0.0) / 0.96), fA = trap(rA, 0.15, 0.25), fB = trap(rB, 0.15, 0.25);
      const aS = V(-1.4, 0, -6.0), bS = V(2.2, 0, -6.9), aP = mix(aS, aE, fA), bP = mix(bS, bE, fB), LA = aS.distanceTo(aE), LB = bS.distanceTo(bE);
      const grab = ss(0.88, 1.0, lt), wA = ss(0, 0.04, rA) * (1 - ss(0.86, 1.0, rA)), wB = ss(0, 0.04, rB) * (1 - ss(0.86, 1.0, rB));
      const bend = ss(1.0, 1.2, lt) * (1 - ss(1.32, 1.5, lt)), wr = handW(G, -1), wl = handW(G, 1), shR = G.group.localToWorld(V(-0.22, 1.4, 0)), shL = G.group.localToWorld(V(0.22, 1.4, 0));
      const gripR = shR.clone().lerp(wr, 0.6).add(V(-0.07, 0, 0.05)), gripL = shL.clone().lerp(wl, 0.6).add(V(0.07, 0, 0.05));
      place(A, aP.x, 0, aP.z, lerp(0.117, Math.PI / 2, ss(0.72, 1.0, lt)) - 0.4 * bend);
      A.pose({ t: lt, walk: wA, phase: walkPhase(LA * fA, 0.36), stride: 0.36, lean: 0.3 * wA + 0.28 * bend, crouch: 0.35 * bend, look: lt < 1.0 ? V(gx(lt), 1.5, gz) : lt < 1.3 ? S0.clone().add(V(0, 0.2, 0)) : V(0.6, 1.5, 6), brow: -0.2 + 0.6 * pulse(lt, 0.9, 0.1), smile: 0.1 + 0.6 * ss(1.3, 1.5, lt), open: 0.3 * wA, blink: blinks(lt, 1.5),
        handR: arm(A, mix(gripR, sackHand, ss(1.0, 1.2, lt)), V(-0.4, -0.7, 0.2)), handRk: grab, handL: arm(A, gripR.clone().add(V(-0.03, 0.17, 0)), V(0.4, -0.7, 0.2)), handLk: grab * (1 - ss(0.98, 1.1, lt)) });
      place(Bd, bP.x, 0, bP.z, lerp(-0.36, -Math.PI / 2 + 0.2, ss(0.72, 1.0, lt)));
      Bd.pose({ t: lt, walk: wB, phase: walkPhase(LB * fB, 0.36), stride: 0.36, lean: 0.3 * wB, look: lt < 1.3 ? V(gx(lt), 1.5, gz) : V(-0.6, 1.5, 6), brow: -0.2 + 0.6 * pulse(lt, 0.92, 0.1), smile: 0.1 + 0.55 * ss(1.1, 1.4, lt), open: 0.3 * wB, blink: blinks(lt, 1.6),
        handR: arm(Bd, gripL, V(0.4, -0.7, 0.2)), handRk: grab, handL: arm(Bd, gripL.clone().add(V(0.03, 0.17, 0)), V(-0.4, -0.7, 0.2)), handLk: grab });
      const sh = lt > 0.88 ? 0.012 * Math.exp(-(lt - 0.88) * 14) * Math.sin((lt - 0.88) * 80) : 0;
      aim(c, V(lerp(-0.35, -0.12, k), lerp(1.12, 1.08, k), lerp(4.5, 3.7, k)).add(hand(lt, 0.005)).add(V(sh, sh * 0.6, 0)), V(lerp(0.25, -0.2, ss(0.2, 0.9, lt)), 1.1, -1.6), 40);
      this.look.focus = c.position.distanceTo(V(gx(lt), 1.2, gz));
    },
  }));

  // ---------------------------------------------------------------- 11 "But he didn't have the cup."  (pat-down, nothing; the detective's hat jumps and his face falls)
  out.push(shot('empty', 24.02, 25.72, LOOK({ focus: 5, aperture: 6, maxCoc: 20, subframes: 3, exposure: 0.04 }), {
    init(ctx) {
      parkSetup(this, ctx);
      this.dA = toon('detective'); this.dB = toon('detective2'); this.gb = toon('gobetween'); [this.dA, this.dB, this.gb].forEach(t => this.add(t.group));
      this.sack = this.add(P.makeMoneyBag()); this.sack.scale.setScalar(0.45); this.cuffs = this.add(P.makeCuffs());
    },
    teardown() { parkTear(this); },
    update(lt, ctx) {
      const c = ctx.camera, A = this.dA, Bd = this.dB, G = this.gb, k = lt / 1.7, gz = -1.8, tCup = 1.085;
      const pat = ss(0.0, 0.1, lt) * (1 - ss(0.62, 0.74, lt)), shake = ss(0.74, 0.8, lt) * (1 - ss(1.04, 1.1, lt)), shock = ss(tCup, tCup + 0.07, lt), slump = ss(1.15, 1.5, lt), pam = ss(1.22, 1.4, lt);
      // the go-between, cuffed in front, whistling at the sky
      place(G, 0, 0, gz, -0.05);
      G.pose({ t: lt, look: V(0.9, 3.0, 2), headTilt: 0.12 * Math.sin(lt * 3), blink: blinks(lt, 0.45), smile: 0.35, open: 0.12 + 0.1 * Math.sin(lt * 15), mouthW: 0.45, brow: 0.2, lean: -0.03,
        handL: { pos: V(0.08, 1.0, 0.34), pole: V(0.9, -0.3, -0.1) }, handLk: 1, handR: { pos: V(-0.08, 1.0, 0.34), pole: V(-0.9, -0.3, -0.1) }, handRk: 1 });
      this.cuffs.userData.at(handW(G, 1), handW(G, -1)); this.sack.position.set(0.34, 0, gz + 0.45); this.sack.rotation.set(0, 0.5, 0.4);
      // B (right, turned three-quarters) pats him down: hips, chest; finds nothing; shakes his head
      place(Bd, 0.72, 0, gz + 0.1, -0.95);
      const p1 = V(0.2, 0.92 + 0.1 * Math.sin(lt * 15), gz + 0.22), p2 = V(0.16, 1.22 + 0.08 * Math.sin(lt * 15 + 2), gz + 0.2);
      Bd.pose({ t: lt, lean: 0.12 * pat, headPitch: 0.2 * pat, look: pat > 0.3 ? V(0.1, 1.0, gz + 0.2) : V(-0.1, 1.5, gz + 0.5), headYaw: 0.5 * Math.sin(lt * 9) * shake, brow: 0.25 * shake, smile: -0.35 * shake + 0.1, blink: blinks(lt, 0.8),
        handR: arm(Bd, p1, V(0.4, -0.7, 0.2)), handRk: pat, handL: arm(Bd, p2, V(-0.4, -0.7, 0.2)), handLk: pat });
      // A (left, three-quarters) waits with folded arms and a smug smile; on "cup" his hat jumps, his jaw drops, he sags and puts his palm over his eyes
      place(A, -0.72, 0, gz + 0.1, 0.95);
      const fw = V(Math.sin(0.95), 0, Math.cos(0.95)), face = headW(A).add(fw.clone().multiplyScalar(0.17)).add(V(0, 0.01, 0));
      A.pose({ t: lt, lean: 0.03 - 0.12 * slump, headPitch: -0.12 * (1 - shock) + 0.32 * slump, look: V(0.0, 1.4, gz + 0.3), brow: -0.15 * (1 - shock) + 1.0 * shock * (1 - slump) - 0.4 * slump, open: 0.95 * shock * (1 - slump), smile: 0.5 * (1 - shock) - 0.5 * slump, squash: -0.2 * pulse(lt, tCup + 0.08, 0.16), blink: blinks(lt, 0.6),
        handL: { pos: mix(V(0.14, 0.95, -0.2), V(0.45, 0.85, 0.2), ss(tCup, tCup + 0.15, lt)), pole: V(0.9, -0.3, -0.5) }, handLk: 1,
        handR: pam > 0.01 ? arm(A, face, V(-0.7, -0.4, 0.2)) : { pos: V(-0.14, 0.95, -0.2), pole: V(-0.9, -0.3, -0.5) }, handRk: 1 });
      const hop = Math.max(0, lt - tCup), hh = hop > 0 ? 0.3 * Math.abs(Math.sin(hop * 9)) * Math.exp(-hop * 3.2) : 0;
      C.hatPop(A, hh, 0.5 * Math.min(1, hh * 8) * Math.exp(-hop * 2));
      const punch = bump(lt, tCup - 0.02, tCup + 0.3);
      aim(c, V(lerp(0.1, 0.0, k), 1.18, lerp(4.5, 4.0, k) - 0.28 * punch).add(hand(lt, 0.005)), V(lerp(0.0, -0.15, ss(0.9, 1.4, lt)), 1.28, gz), 38, 0.035 * punch);
      this.look.focus = c.position.distanceTo(V(0, 1.2, gz));
    },
  }));

  // ---------------------------------------------------------------- 12 "A week went by. Still nothing."  (calendar pages fly, then the silent phone)
  out.push(shot('calendar', 25.72, 27.83, LOOK({ focus: 1.0, aperture: 4.5, maxCoc: 22, subframes: 4, shutter: 0.6, mbFill: 1, exposure: -0.05, bloom: { strength: 0.16, threshold: 1.2 }, vignette: 0.38 }), {
    init(ctx) {
      this.env = ctx.env = office(ctx); const e = this.env; e.deskLamp.intensity = 14;
      this.T = toon('official'); this.add(this.T.group); this.cal = this.add(P.makeCalendar(DAYS)); this.cal.position.set(-0.12, 0.805, -3.3);
      this.fly = this.add(new THREE.Mesh(new THREE.SphereGeometry(0.008, 8, 6), new THREE.MeshStandardMaterial({ color: '#0c0c0c', roughness: 0.5 })));
    },
    teardown() { this.env.deskLamp.intensity = 20; },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, T = this.T, t0 = 0.22, dt = 0.125, fd = 0.11, phone = V(0.6, 0.88, -3.6);
      const idx = Math.max(0, Math.min(7, Math.floor((lt - t0) / dt))), fl = idx >= 7 ? 0 : clamp01(((lt - t0) - idx * dt) / fd);
      this.cal.userData.set(idx, fl);
      const slump = ss(1.2, 1.6, lt), chin = ss(1.25, 1.6, lt);
      place(T, 0, 0, -4.15, 0); T.group.visible = lt > 0.9;                       // out of frame (and hidden) while the camera is on the calendar
      T.pose({ t: lt, sit: 1, lean: 0.1 * slump, headPitch: 0.15 + 0.12 * slump, look: V(0.6, 0.95, -3.55), blink: blinks(lt, 1.7), lid: 0.4 * slump, brow: 0.15 - 0.5 * slump, smile: -0.3 * slump, squash: -0.05 * pulse(lt, 1.55, 0.2),
        handL: arm(T, V(0.07, 1.02, -3.92), V(0.5, -0.8, 0.3)), handLk: chin, handR: arm(T, V(-0.3, 0.86, -3.75), V(-0.5, -0.3, 0.2)), handRk: 1 });
      const a = easeInOut(ss(0.95, 1.5, lt)), camP = mix(V(0.02, 1.0, -2.35), V(1.05, 0.98, lerp(-2.7, -2.85, ss(1.5, 2.1, lt))), a).add(hand(lt, 0.004)), tgt = mix(V(-0.12, 0.93, -3.3), V(0.32, 1.08, -3.85), a);
      aim(c, camP, tgt, lerp(28, 38, a));
      const fast = ss(0.95, 1.1, lt) * (1 - ss(1.3, 1.5, lt)); this.look.subframes = fast > 0.01 ? 8 : 4; this.look.shutter = lerp(0.6, 0.85, fast);
      this.look.focus = c.position.distanceTo(mix(V(-0.12, 0.95, -3.3), phone, ss(1.0, 1.35, lt)));
      const w = lt * 16; this.fly.visible = lt > 1.25; this.fly.position.set(phone.x + 0.13 * Math.cos(w), phone.y + 0.15 + 0.03 * Math.sin(w * 2), phone.z + 0.13 * Math.sin(w));
    },
  }));

  // ---------------------------------------------------------------- 13 "Then a man named David Corbett took his dog for a walk."
  out.push(shot('walk', 27.83, 31.15, LOOK({ focus: 6, aperture: 4, maxCoc: 20, subframes: 3, shutter: 0.55, exposure: 0.05, rays: { strength: 0.12, color: '#ffc27a' }, bloom: { strength: 0.15, threshold: 1.25 } }), {
    init(ctx) {
      this.env = ctx.env = suburb(ctx); this.Cb = toon('corbett'); this.D = new Dog(); this.add(this.Cb.group); this.add(this.D.group);
    },
    update(lt, ctx) {
      const c = ctx.camera, Cb = this.Cb, D = this.D, k = lt / 3.32, v = 1.25, s = v * lt, x = 2.7 - s, cz = -2.25;
      // walking into the low sun: his face and the dog's are lit, the pavement glows
      place(Cb, x, 0, cz, -Math.PI / 2);
      const down = bump(lt, 1.7, 2.9);
      Cb.pose({ t: lt, walk: 1, phase: walkPhase(s, 0.21), stride: 0.21, lean: 0.03, look: mix(V(x - 3, 1.55, cz + 0.3), V(x - 1.0, 0.55, cz + 0.3), 0.55 * down), smile: 0.5, open: 0.14 * (0.5 + 0.5 * Math.sin(lt * 7)), mouthW: 0.5, blink: blinks(lt, 0.8, 2.1),
        handL: arm(Cb, V(x - 0.3, 0.9, cz + 0.3), V(0.5, -0.6, -0.5)), handLk: 1 });
      place(D, x - 1.0, 0, cz + 0.32 + 0.05 * Math.sin(lt * 2.3), -Math.PI / 2 + 0.07 * Math.sin(lt * 2.3 + 1));
      D.pose({ t: lt, walk: 1, run: 0.8, phase: dogPhase(s, 0.8), lead: loc(D, handW(Cb, 1)), look: mix(V(x - 4, 0.7, cz), headW(Cb), 0.8 * down), mouth: 0.38, tongue: 0.85, ears: 0.45, wag: 0.9, tailUp: 0.55, blink: blinks(lt, 1.3, 2.6), brow: 0.2 * down });
      const dx = lerp(3.2, 2.7, k), dz = lerp(5.7, 5.0, k);
      aim(c, V(x - 0.8 - dx, lerp(1.0, 0.9, k), cz + dz).add(hand(lt, 0.006)), V(x - 0.8, 0.84, cz), lerp(37, 34, k));
      this.look.focus = c.position.distanceTo(V(x - 0.6, 0.8, cz));
    },
    overlay(o, W, H, lt) { C.typedTag(o, W, H, 'UPPER NORWOOD \u00b7 27 MARCH 1966', lt, 0.1, { y: 0.1, size: 0.026, hold: 1.15 }); C.badge(o, W, H, 'DAVID CORBETT', lt, 1.25, { y: 0.19, size: 0.045 }); },
  }));

  // ---------------------------------------------------------------- 14 "The dog's name was Pickles."
  out.push(shot('pickles', 31.15, 32.94, LOOK({ focus: 2.6, aperture: 8, maxCoc: 24, subframes: 3, exposure: 0.06, bloom: { strength: 0.18, threshold: 1.2 }, rays: { strength: 0.1, color: '#ffc27a' } }), {
    init(ctx) { this.env = ctx.env = suburb(ctx); this.D = new Dog(); this.add(this.D.group); },
    update(lt, ctx) {
      const c = ctx.camera, D = this.D, k = lt / 1.79, run = 0.8, z0 = -3.1, z1 = -1.45;
      const f = trap(lt / 0.85, 0.2, 0.45), z = lerp(z0, z1, f), mv = ss(0, 0.04, lt) * (1 - ss(0.62, 0.84, lt)), sit = ss(0.78, 1.05, lt);
      place(D, 0.1, 0, z, 0.0);
      const camP = V(0.1, 0.62, lerp(0.9, 1.25, f)).add(hand(lt, 0.004)), a = lt - 1.0;
      D.pose({ t: lt, walk: mv, run, phase: dogPhase(z - z0, run), sit, ears: 0.45 + 0.25 * ss(0.95, 1.2, lt), mouth: 0.35, tongue: 0.85, tilt: 0.3 * win(lt, 1.05, 1.9, 0.25), brow: 0.6 * ss(1.0, 1.2, lt), blink: blinks(lt, 0.5, 1.45), wag: 0.6 + 0.4 * ss(1.0, 1.2, lt), tailUp: 0.5, look: camP.clone().add(V(0, 0.1, 0)), lead: V(0.12, 0.7, -1.3) });
      aim(c, camP, V(0.1, lerp(0.55, 0.8, sit), z), 30);
      this.look.focus = c.position.distanceTo(V(0.1, 0.6, z + 0.3));
    },
    overlay(o, W, H, lt) { C.badge(o, W, H, 'PICKLES', lt, 1.05, { y: 0.2, size: 0.062 }); },
  }));

  // ---------------------------------------------------------------- 15 "And Pickles started sniffing at a parcel..."  (the dash along the wall, the sudden stop, the nose goes down; pure profile so the pose reads)
  out.push(shot('sniff', 32.94, 34.70, LOOK({ focus: 4.4, aperture: 5, maxCoc: 22, subframes: 8, shutter: 0.4, exposure: 0.05 }), {
    init(ctx) {
      this.env = ctx.env = suburb(ctx); this.D = new Dog(); this.Cb = toon('corbett'); this.par = this.add(P.makeParcel()); this.add(this.D.group); this.add(this.Cb.group);
    },
    update(lt, ctx) {
      const c = ctx.camera, D = this.D, Cb = this.Cb, par = this.par, k = lt / 1.76, xs = XP + 2.6, xe = XP + 1.0, dz = -3.1;
      par.position.set(XP, 0, ZP); par.rotation.y = 0;
      const f = trap(lt / 0.8, 0.12, 0.5), xd = lerp(xs, xe, f), mv = ss(0, 0.03, lt) * (1 - ss(0.62, 0.82, lt)), sn = ss(0.8, 1.0, lt);
      // Corbett is towed behind by the lead, then catches up and leans in to see what the dog has found
      const gap = lerp(1.55, 1.1, ss(0.75, 1.45, lt)), xc = xd + gap, dc = (xs + 1.55) - xc, wc = ss(0, 0.03, lt) * (1 - ss(1.3, 1.5, lt));
      place(Cb, xc, 0, dz + 0.45, -Math.PI / 2);
      Cb.pose({ t: lt, walk: wc, phase: walkPhase(dc, 0.3), stride: 0.3, lean: 0.18 * (1 - ss(1.2, 1.4, lt)) + 0.22 * ss(1.3, 1.6, lt), headPitch: 0.35 * ss(1.35, 1.65, lt), look: lt < 1.2 ? V(xd, 0.5, dz) : V(XP, 0.25, ZP), brow: 0.3 + 0.5 * ss(1.3, 1.5, lt), smile: 0.1, open: 0.15 * ss(1.3, 1.5, lt), blink: blinks(lt, 0.9),
        handL: arm(Cb, V(xc - 0.35, 0.95, dz + 0.65), V(0.5, -0.6, -0.5)), handLk: 1 });
      place(D, xd, 0, dz, -Math.PI / 2);
      D.pose({ t: lt, walk: mv, run: 0.9, phase: dogPhase(xs - xd, 0.9), headDown: sn, sniff: sn, look: sn > 0.05 ? V(XP + 0.05, 0.1, ZP) : V(xd - 4, 0.6, dz), mouth: 0.05 + 0.3 * (1 - sn), tongue: 0.5 * (1 - sn), ears: 0.35, wag: 0.8 + 0.2 * sn, tailUp: 0.45, crouch: 0.15 * sn, lead: loc(D, handW(Cb, 1)) });
      aim(c, V(XP + 0.7 - 0.15 * k, 0.6, 1.2).add(hand(lt, 0.004)), V(XP + 0.65, 0.38, -3.1), 50);
      this.look.focus = c.position.distanceTo(V(xd - 0.3, 0.5, dz));
    },
  }));

  // ---------------------------------------------------------------- 16 "...a parcel wrapped in newspaper."  (profile close-up: he creeps up, nose bumps the parcel, a paw scratches, then he looks up at the lens and barks)
  out.push(shot('parcel', 34.70, 36.38, LOOK({ focus: 2.15, aperture: 4, maxCoc: 18, subframes: 8, shutter: 0.25, exposure: 0.05, bloom: { strength: 0.16, threshold: 1.2 } }), {
    init(ctx) { this.env = ctx.env = suburb(ctx); this.D = new Dog(); this.par = this.add(P.makeParcel()); this.add(this.D.group); },
    update(lt, ctx) {
      const c = ctx.camera, D = this.D, par = this.par, k = lt / 1.68, dz = -3.1;
      // beats: creep forward 0-0.35, nose bumps at 0.42 0.68 0.94, a paw scratch 1.0-1.3, the head lifts 1.1-1.42 (slow enough to blur cleanly), the bark at 1.52
      const nudge = Math.max(pulse(lt, 0.42, 0.09), pulse(lt, 0.68, 0.09), pulse(lt, 0.94, 0.09)), scratch = bump(lt, 1.0, 1.3) * Math.abs(Math.sin(lt * 20)), bark = pulse(lt, 1.52, 0.09), up = ss(1.0, 1.5, lt);
      const cr = ss(0, 0.35, lt), xd = lerp(XP + 0.97, XP + 0.78, cr) - 0.02 * nudge;
      par.position.set(XP - 0.035 * nudge, 0, ZP); par.rotation.set(0, 0.05 * nudge, 0.07 * nudge * (lt < 1.05 ? 1 : 0));
      place(D, xd, 0, dz, -Math.PI / 2 + 0.7 * up);
      D.pose({ t: lt, walk: bump(lt, 0, 0.4) * 0.6, phase: dogPhase(XP + 0.97 - xd, 0.1), headDown: 0.66 * (1 - up) + 0.1 * up, sniff: 1 - up, look: lt < 1.1 ? V(XP + 0.12, 0.05, ZP) : V(XP + 0.3, 0.3, -0.95),
        mouth: 0.9 * bark + 0.1 * up, ears: 0.4 + 0.3 * up, wag: 1, tailUp: 0.5, bounce: 0.15 * bark, paw: V(0.1, 0.1 + 0.08 * scratch, 0.5 + 0.05 * scratch), pawK: bump(lt, 0.95, 1.35) * (1 - up) * 0.0,
        blink: blinks(lt, 0.2, 0.7), lead: loc(D, V(xd + 1.0, 0.95, dz + 0.5)) });
      aim(c, V(XP + 0.3 + 0.05 * k, 0.2, -0.95).add(hand(lt, 0.003)), V(XP + 0.3 + 0.03 * k, 0.2 + 0.05 * up, -3.15), lerp(46, 43, k));
      this.look.focus = c.position.distanceTo(V(XP + 0.4, 0.15, dz));
    },
  }));

  // ---------------------------------------------------------------- 17 "Corbett tore it open... and there it was."  (waist-up: he rips the paper off, scraps burst, warm light blooms on his face, he gasps)
  out.push(shot('tear', 36.38, 38.30, LOOK({ focus: 2.1, aperture: 4.5, maxCoc: 20, subframes: 8, shutter: 0.4, exposure: 0.0, bloom: { strength: 0.2, threshold: 1.15 } }), {
    init(ctx) {
      this.env = ctx.env = suburb(ctx); this.Cb = toon('corbett'); this.D = new Dog(); this.add(this.Cb.group); this.add(this.D.group);
      this.par = this.add(P.makeParcel()); this.scr = B.makePaperScraps(34, 7); this.add(this.scr.mesh); this.glow = this.add(new THREE.PointLight('#ffc860', 0, 5, 2));
    },
    update(lt, ctx) {
      const c = ctx.camera, Cb = this.Cb, D = this.D, k = lt / 1.92, cx = XP + 0.35, cz = -2.8, tTear = 0.5, tThere = 1.47;
      const open = ss(0.6, 0.95, lt), awe = ss(0.65, 1.4, lt), gasp = ss(1.35, tThere, lt), rip = ss(tTear - 0.08, tTear + 0.04, lt);
      place(Cb, cx, 0, cz, 0.0);
      // hands at chest height hold the parcel; the left one yanks the paper off, then both open out
      const pull = mix(V(0.17, 0.98, 0.32), V(0.44, 1.22, 0.26), rip), lowL = mix(pull, V(0.4, 1.06, 0.3), open), lowR = mix(V(-0.17, 0.98, 0.32), V(-0.4, 1.02, 0.3), open);
      Cb.pose({ t: lt, lean: 0.12 - 0.12 * gasp, headPitch: 0.35 - 0.5 * gasp, look: lt < 1.1 ? V(cx, 1.15, cz + 0.4) : V(cx, 1.3, cz + 0.6), brow: -0.35 * (1 - rip) * (1 - awe) + 1.0 * awe, open: 0.25 * ss(0.8, 1.2, lt) + 0.75 * gasp, smile: -0.1, squash: -0.14 * pulse(lt, tThere + 0.05, 0.16), blink: blinks(lt, 0.3, 0.9),
        handL: { pos: lowL, pole: V(0.9, -0.5, 0.0) }, handLk: 1, handR: { pos: lowR, pole: V(-0.9, -0.5, 0.0) }, handRk: 1 });
      const mid = handW(Cb, 1).add(handW(Cb, -1)).multiplyScalar(0.5);
      this.par.visible = lt < tTear; this.par.position.copy(mid).add(V(0, -0.02, 0.02)); this.par.scale.setScalar(1.0); this.par.rotation.set(0.3, 0.95, 0.05);
      this.scr.at(lt - tTear, mid.clone().add(V(0, 0.05, 0.05)));
      this.glow.position.set(cx, 1.0, cz + 0.6); this.glow.intensity = 1.1 * ss(0.55, 1.3, lt) + 1.0 * pulse(lt, tThere + 0.03, 0.2);
      place(D, cx + 0.62, 0, cz + 0.2, -0.9);
      D.pose({ t: lt, sit: 1, look: V(cx, 1.3, cz + 0.1), ears: 0.65, mouth: 0.3 + 0.6 * pulse(lt, tThere + 0.1, 0.09), tongue: 0.7, wag: 1, tailUp: 0.5, blink: blinks(lt, 0.7), brow: 0.4 * awe });
      aim(c, V(cx + 0.6 - 0.1 * k, 1.25 + 0.03 * k, cz + 2.55 - 0.3 * k).add(hand(lt, 0.004)), V(cx - 0.02, 1.2 + 0.05 * k, cz), lerp(34, 31, k), 0.02 * Math.sin(lt * 1.5));
      this.look.focus = c.position.distanceTo(V(cx, 1.45, cz));
    },
  }));

  // ---------------------------------------------------------------- 18 "...The World Cup."  (low-angle hero: he stands and raises it into the sky)
  out.push(shot('reveal', 38.30, 39.90, LOOK({ focus: 3, aperture: 5, maxCoc: 22, subframes: 8, shutter: 0.25, exposure: 0.05, bloom: { strength: 0.3, threshold: 1.0 }, rays: { strength: 0.15, color: '#ffe2a0' }, vignette: 0.4 }), {
    init(ctx) {
      this.env = ctx.env = suburb(ctx); this.Cb = toon('corbett'); this.D = new Dog(); this.add(this.Cb.group); this.add(this.D.group);
      this.tro = this.add(P.makeTrophy(1.15)); this.sp = B.makeSparkles(150, { color: '#ffe2a0', size: 0.12, life: 1.0, speed: [0.8, 3.2], gravity: 0.4 }); this.add(this.sp.points); this.glow = this.add(new THREE.PointLight('#ffd68a', 0, 6, 2));
    },
    update(lt, ctx) {
      const c = ctx.camera, Cb = this.Cb, D = this.D, k = lt / 1.6, cx = XP + 0.3, cz = -2.6, tHit = 0.525;
      const e = ss(0.0, 0.52, lt), yh = lerp(0.85, 1.88, e);       // 1.88 is as high as his fists can really go; smoothstep: it lands on the flash (tHit)
      this.look.subframes = lt < 0.75 ? 8 : 3; this.look.shutter = lt < 0.75 ? 0.25 : 0.5;   // arms fly for the first 0.5 s: short shutter, many sub-frames
      place(Cb, cx, 0, cz, 0.0);
      Cb.pose({ t: lt, crouch: 0.6 * (1 - e), lean: -0.06 * e, headPitch: -0.3 * e, look: V(cx, 2.9, cz + 0.2), brow: 0.9, open: 0.35 + 0.4 * pulse(lt, tHit + 0.1, 0.2), smile: 0.5, blink: blinks(lt, 1.3),
        handL: { pos: V(0.14, yh, 0.12), pole: V(0.9, -0.2, -0.3) }, handLk: 1, handR: { pos: V(-0.14, yh, 0.12), pole: V(-0.9, -0.2, -0.3) }, handRk: 1 });
      const hp = handW(Cb, 1).add(handW(Cb, -1)).multiplyScalar(0.5);               // the cup rides on his real hands
      this.tro.position.copy(hp).add(V(0, -0.05, 0)); this.tro.rotation.y = 0.6 + lt * 1.6;
      this.sp.at(lt - tHit, hp.clone().add(V(0, 0.35, 0)), ctx.H, 38); this.glow.position.copy(hp).add(V(0, 0.4, 0.6)); this.glow.intensity = 2.4 * ss(0.2, 0.5, lt) * (0.7 + 0.3 * pulse(lt, tHit, 0.3));
      place(D, cx + 0.62, 0, cz + 0.3, -0.35);
      D.pose({ t: lt, sit: 1 - 0.0, look: hp, ears: 0.75, mouth: 0.6, tongue: 0.9, wag: 1, tailUp: 0.55, bounce: 0.3 * Math.abs(Math.sin(lt * 9)) * ss(0.4, 0.6, lt), blink: blinks(lt, 1.1), brow: 0.6 });
      this.look.bloom = { strength: 0.3 + 0.5 * pulse(lt, tHit, 0.16), threshold: 1.0 }; this.look.exposure = 0.05 + 0.25 * pulse(lt, tHit, 0.12); this.look.fade = 0.3 * pulse(lt, tHit, 0.06); this.look.fadeColor = '#fff4d8';
      aim(c, V(cx + 0.1 - 0.1 * k, lerp(0.25, 0.38, k), lerp(-0.3, -0.75, k)).add(hand(lt, 0.004)), V(cx, lerp(1.68, 1.85, k), cz), 44);
      this.look.focus = c.position.distanceTo(hp);
    },
  }));

  // ---------------------------------------------------------------- 19 "That July, England won it."  (Wembley: the captain lifts it, confetti, a packed stand behind)
  out.push(shot('england', 39.90, 41.43, LOOK({ focus: 6, aperture: 3.5, maxCoc: 18, subframes: 3, adaptive: { gap: 2.5, kmax: 16 }, exposure: 0.06, bloom: { strength: 0.18, threshold: 1.2 }, rays: { strength: 0.12, color: '#ffe0b0' } }), {
    init(ctx) {
      this.env = ctx.env = wembley(ctx); this.cap = toon('england', { hair: '#c8a050' }); this.m1 = toon('england', { hair: '#2a1a12', skin: '#d9a47e' }); this.m2 = toon('england', { hair: '#6a4a2a' });
      [this.cap, this.m1, this.m2].forEach(t => this.add(t.group)); this.tro = this.add(P.makeTrophy(1.3)); this.sp = B.makeSparkles(120, { color: '#ffe2a0', size: 0.18, life: 1.0, speed: [1, 4.5], gravity: 0.5 }); this.add(this.sp.points);
    },
    update(lt, ctx) {
      const c = ctx.camera, k = lt / 1.53, y0 = 1.2, z0 = -22.0, tWon = 1.14, raise = easeInOut(ss(0.75, 1.15, lt)), cheer = ss(1.0, 1.2, lt);
      // captain: holds it at his chest, then thrusts it overhead on "won"; team-mates erupt
      place(this.cap, 0, y0 + 0.06 * cheer * Math.abs(Math.sin(lt * 10)), z0, 0.0);
      const hy = lerp(1.15, 2.02, raise);
      this.cap.pose({ t: lt, lean: -0.08 * raise, headPitch: 0.25 * (1 - raise) - 0.15 * raise, look: lt < 0.8 ? V(0, 1.2, z0 + 0.4) : V(0, 3.2, z0 + 1), brow: 0.4 + 0.5 * raise, smile: 0.5, open: 0.2 + 0.8 * cheer, blink: blinks(lt, 0.4),
        handL: { pos: V(0.13, hy, 0.12), pole: V(0.9, -0.2, -0.3) }, handLk: 1, handR: { pos: V(-0.13, hy, 0.12), pole: V(-0.9, -0.2, -0.3) }, handRk: 1 });
      const hp = handW(this.cap, 1).add(handW(this.cap, -1)).multiplyScalar(0.5); this.tro.position.copy(hp).add(V(0, -0.05, 0)); this.tro.rotation.y = 0.5 + lt * 1.4;
      for (const [T, x, ph] of [[this.m1, -1.25, 0], [this.m2, 1.25, 1.3]]) {
        place(T, x, y0 + 0.1 * cheer * Math.abs(Math.sin(lt * 9 + ph)), z0 + 0.1, x < 0 ? 0.35 : -0.35);
        T.pose({ t: lt, lean: -0.1 * cheer, look: V(0, 3.0, z0), brow: 0.6 * cheer, smile: 0.5, open: 0.9 * cheer, blink: blinks(lt, 0.6 + ph * 0.1),
          handL: { pos: V(0.4, 1.9 + 0.08 * Math.sin(lt * 12 + ph), 0.1), pole: V(0.9, -0.2, -0.3) }, handLk: cheer, handR: { pos: V(-0.4, 1.9 + 0.08 * Math.sin(lt * 12 + ph + 1), 0.1), pole: V(-0.9, -0.2, -0.3) }, handRk: cheer });
      }
      this.sp.at(lt - tWon, hp.clone().add(V(0, 0.25, 0)), ctx.H, 34);
      aim(c, V(lerp(0.55, 0.25, k), lerp(1.45, 1.1, k), lerp(-15.8, -16.4, k)).add(hand(lt, 0.006)), V(0, lerp(2.7, 3.1, k), -22), lerp(44, 40, k));
      this.look.focus = c.position.distanceTo(V(0, 3.0, z0));
    },
    overlay(o, W, H, lt) { C.typedTag(o, W, H, 'WEMBLEY \u00b7 JULY 1966', lt, 0.2, { y: 0.1, hold: 1.25 }); },
  }));

  // ---------------------------------------------------------------- 20 "And Pickles became a star."  (medal, a waving paw, a storm of camera flashes)
  out.push(shot('star', 41.43, 43.56, LOOK({ focus: 3.2, aperture: 6, maxCoc: 22, subframes: 3, exposure: 0.0, bloom: { strength: 0.32, threshold: 1.0 }, vignette: 0.45 }), {
    init(ctx) {
      this.env = ctx.env = stage(ctx); const e = this.env; e.pedestal.visible = true; this.D = new Dog(); this.add(this.D.group);
      this.fl = []; const R = (n) => { const s = Math.sin(n * 91.7) * 43758.5453; return s - Math.floor(s); };
      for (let i = 0; i < 16; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(0.05, 10, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(7, 6.4, 5), toneMapped: false })); m.position.set((R(i + 1) - 0.5) * 7, 0.4 + R(i + 9) * 2.6, -2.2 - R(i + 17) * 3.6); this.add(m); this.fl.push({ m, t: 0.08 + R(i + 31) * 2.0, big: i % 3 === 0 }); }
      this.sp = B.makeSparkles(90, { color: '#ffe2a0', size: 0.12, life: 1.0, speed: [0.8, 3.0], gravity: 0.4 }); this.add(this.sp.points);
    },
    update(lt, ctx) {
      const e = this.env, c = ctx.camera, D = this.D, k = lt / 2.13, tStar = 1.394;
      e.spot.intensity = 380; e.kick.intensity = 9; e.cone.material.uniforms.uGain.value = 0.3;
      place(D, 0, 0.745, 0.05, 0.0);
      const wave = Math.sin(lt * 9);
      D.pose({ t: lt, sit: 1, medal: spring(Math.min(lt, 1.2), 9, 0.5), ears: 0.6, mouth: 0.55, tongue: 0.9, wag: 1, tailUp: 0.5, tilt: 0.12 * Math.sin(lt * 2.2), brow: 0.5, blink: blinks(lt, 0.7, 1.6), look: V(0.2 + 0.4 * Math.sin(lt * 1.4), 1.4, 3.4),
        paw: V(0.1 + 0.05 * wave, 0.62 + 0.04 * Math.cos(lt * 9), 0.4), pawK: ss(0.15, 0.4, lt) });
      let flash = 0;
      for (const f of this.fl) { const p = pulse(lt, f.t, 0.06); f.m.visible = p > 0.01; f.m.scale.setScalar(0.4 + 3.5 * p); if (f.big) flash = Math.max(flash, p); }
      this.look.fade = 0.38 * flash; this.look.fadeColor = '#fffaf0';
      this.sp.at(lt - tStar, V(0, 2.3, 0.4), ctx.H, 30);
      aim(c, V(lerp(0.0, 0.12, k), lerp(1.45, 1.4, k), lerp(3.7, 3.3, k)).add(hand(lt, 0.005)), V(0.05, 1.4, 0), lerp(32, 30, k));
      this.look.focus = c.position.distanceTo(V(0, 1.4, 0.2));
    },
    overlay(o, W, H, lt) { C.stars(o, W, H, lt, 1.394, 1, { x: 0.5, y: 0.2, size: 0.1 }); },
  }));

  return out;
}
