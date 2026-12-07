"""Actor animation state at time t (pure function of the compiled events)."""
import math
from .draw import clamp, lerp, ease, smooth, ease_out_back, hash01, noise1
from .actors import POSES

FPS = 60


def _mouth(a, t, tl):
    v = a.get("voice")
    if not v:
        return 0.0
    for cue in tl["cues"]:
        if cue["speaker"] == v and cue["start"] - 0.02 <= t <= cue["end"]:
            env = tl["env"][cue["id"]]
            x = (t - cue["start"]) * FPS
            i = int(x)
            if 0 <= i < len(env) - 1:
                f = x - i
                return float(env[i] * (1 - f) + env[i + 1] * f)
            return 0.0
    return 0.0


def actor_state(entry, t, tl):
    a = entry["a"]
    ev = sorted(entry["ev"], key=lambda e: e["t"])
    name = a["name"]
    st = dict(x=a["x"], y=a["y"], facing=a["facing"], expr=a["expr"], pose=a["pose"], hold=a["hold"],
              alpha=1.0, scale=1.0, squash=0.0, rot=0.0, look=(0.35, 0.0), tint=0.0, sweat=0.0, anger=0.0,
              bang=0.0, question=0.0, hearts=0.0, zz=0.0, blush=0.0, tremble=0.0, hat_rot=0.0, hat_lift=0.0,
              lean=0.0, steam=0.0, tears=0.0, flush=0.0, gloom=0.0)
    ground_y = a.get("ground")
    t_spawn = a["t_spawn"]
    # ---- entrance
    if t < t_spawn - 1e-6:
        st["alpha"] = 0.0
        return _finish(st, a, t, tl)
    enter = a.get("enter")
    if enter:
        u = (t - t_spawn) / 0.38
        if u < 1:
            if enter == "pop":
                st["scale"] = max(0.0, ease_out_back(u, 2.2))
            elif enter == "drop":
                st["y"] -= (1 - ease("out", u)) * 900
                if u > 0.85:
                    st["squash"] += 0.18 * (1 - (u - 0.85) / 0.15)
            elif enter in ("left", "right"):
                st["x"] += (-1 if enter == "left" else 1) * (1 - ease("out", u)) * 1200
            elif enter == "fade":
                st["alpha"] = clamp(u)
    prev_pose, pose_t = a["pose"], -10.0
    expr_t = -10.0
    prev_expr = a["expr"]
    hand_ovr = None
    revert = []
    look_target = None
    for e in ev:
        te = e["t"]
        if te > t + 1e-9:
            break
        act, d = e["action"], e.get("dur")
        u = (t - te) / d if d else 1.0
        if act in ("move", "walk"):
            d = d or 0.6
            u = clamp((t - te) / d)
            k = ease(e.get("ease", "io"), u)
            x0, y0 = st["x"], st["y"]
            st["x"] = lerp(x0, e.get("x", x0), k)
            st["y"] = lerp(y0, e.get("y", y0), k)
            if act == "walk" and u < 1:
                steps = e.get("steps", max(2, int(d * 3.2)))
                ph = (u * steps) % 1.0
                st["y"] -= abs(math.sin(ph * math.pi)) * a["size"] * 0.10
                st["squash"] += 0.06 * (1 - abs(math.sin(ph * math.pi)) * 2)
        elif act == "hop":
            d = d or 0.45
            n = e.get("n", 1)
            if t <= te + d:
                uu = clamp((t - te) / d)
                ph = (uu * n) % 1.0 if uu < 1 else 1.0
                h = e.get("h", a["size"] * 0.45)
                st["y"] -= h * 4 * ph * (1 - ph)
                if ph < 0.12:
                    st["squash"] += 0.16 * (1 - ph / 0.12)
                elif ph > 0.88:
                    st["squash"] += 0.16 * ((ph - 0.88) / 0.12)
                else:
                    st["squash"] -= 0.07
            elif t <= te + d + 0.12:
                st["squash"] += 0.12 * (1 - (t - te - d) / 0.12)
        elif act == "tremble":
            d = d or 0.8
            if t <= te + d:
                amp = e.get("amp", a["size"] * 0.02)
                st["x"] += math.sin(t * 70 + hash01(name) * 9) * amp
                st["tremble"] = 1.0
        elif act == "expr":
            if st["expr"] != e["e"]:
                prev_expr = st["expr"]
            st["expr"] = e["e"]; expr_t = te
            if d:
                revert.append((te + d, "expr", e.get("back", a["expr"])))
        elif act == "pose":
            if st["pose"] != e["p"]:
                prev_pose, pose_t = st["pose"], te
            st["pose"] = e["p"]
            if d:
                revert.append((te + d, "pose", e.get("back", "idle")))
        elif act == "hold":
            st["hold"] = e.get("prop")
        elif act == "face":
            if st["facing"] != e["dir"]:
                st["facing"] = e["dir"]
                if t - te < 0.12:
                    st["squash"] += 0.1
        elif act == "look":
            if "target" in e:
                look_target = e["target"]
            else:
                look_target = None
                st["look"] = (e.get("x", 0.35), e.get("y", 0.0))
        elif act == "fx":
            kind = e["k"]
            d = d or 1.2
            if kind == "bang":
                if t <= te + 0.9:
                    st["bang"] = clamp((te + 0.9 - t) / 0.2)
                    st["bang_t"] = t - te
            else:
                w = clamp((t - te) / 0.15) * clamp((te + d - t) / 0.25)
                st[kind] = max(st.get(kind, 0.0), w)
                if kind == "tint":
                    st["tint_color"] = e.get("color", "#7ac74f")
        elif act == "exit":
            d = d or 0.4
            uu = clamp((t - te) / d)
            style = e.get("style", "shrink")
            if style == "shrink":
                st["scale"] *= 1 - ease("inq", uu)
            elif style in ("left", "right"):
                st["x"] += (-1 if style == "left" else 1) * ease("inq", uu) * 1300
            elif style == "up":
                st["y"] -= ease("inq", uu) * 1500
            elif style == "fade":
                st["alpha"] *= 1 - uu
        elif act == "enter":
            d = d or 0.38
            uu = clamp((t - te) / d)
            style = e.get("style", "pop")
            if uu < 1:
                if style == "pop":
                    st["scale"] *= max(0.0, ease_out_back(uu, 2.2))
                elif style in ("left", "right"):
                    st["x"] += (-1 if style == "left" else 1) * (1 - ease("out", uu)) * 1300
                elif style == "drop":
                    st["y"] -= (1 - ease("out", uu)) * 1100
        elif act == "rot":
            d = d or 0.4
            uu = ease(e.get("ease", "io"), clamp((t - te) / d))
            st["rot"] = lerp(st["rot"], e.get("a", 0.0), uu)
        elif act == "spin":
            d = d or 0.6
            uu = ease("io", clamp((t - te) / d))
            if uu < 1:
                st["rot"] += 360 * uu * e.get("n", 1)
        elif act == "scale":
            d = d or 0.4
            uu = ease("back" if e.get("s", 1) > st["scale"] else "io", clamp((t - te) / d))
            st["scale"] = lerp(st["scale"], e.get("s", 1.0), uu)
        elif act == "mouth":
            d = d or 0.5
            if t <= te + d:
                st["mouth_force"] = e.get("open", 0.8)
        elif act == "hat":
            d = d or 0.5
            uu = clamp((t - te) / d)
            pop = math.sin(uu * math.pi)
            st["hat_lift"] = pop * e.get("lift", 0.5)
            st["hat_rot"] = pop * e.get("rot", -15)
            if e.get("swap") is not None and uu >= 0.5:      # hat changes at the top of the lift
                st["hat_swap"] = e["swap"]
        elif act == "take":
            d = d or 0.55
            if t <= te + d:
                uu = (t - te) / d
                st["scale"] *= 1 + 0.24 * math.sin(min(1.0, uu * 2.4) * math.pi) * (1 - uu * 0.5)
                st["expr"] = e.get("e", "shock")
                st["bang"] = clamp((te + d - t) / 0.15)
                st["bang_t"] = t - te
                st["squash"] -= 0.12 * math.sin(min(1.0, uu * 3) * math.pi)
        elif act == "squash":
            d = d or 0.3
            if t <= te + d:
                st["squash"] += e.get("v", 0.2) * (1 - (t - te) / d)
        elif act == "lean":                       # persistent body lean (deg, + = toward facing)
            d = d or 0.3
            uu = ease(e.get("ease", "out"), clamp((t - te) / d))
            st["lean"] = lerp(st["lean"], e.get("a", 0.0), uu)
        elif act == "recoil":                     # jolt back: lean away, stretch, settle
            d = d or 0.6
            if t <= te + d:
                uu = (t - te) / d
                k = math.sin(min(1.0, uu * 1.6) * math.pi) * (1 - uu) ** 0.5
                st["lean"] -= e.get("a", 16.0) * k
                st["squash"] -= 0.14 * math.sin(min(1.0, uu * 4) * math.pi) * (1 - uu)
                st["x"] -= st["facing"] * a["size"] * 0.10 * k
        elif act == "slam":                       # fists up, then crash down (shake the camera in the timeline)
            d = d or 0.42
            if t <= te + d + 0.25:
                uu = clamp((t - te) / d)
                up = ((0.95, -0.95, "fist", 0.0), (-0.95, -0.95, "fist", 0.0))
                dn = ((1.08, 0.86, "fist", 0.0), (-0.72, 0.86, "fist", 0.0))
                if uu < 0.6:
                    k = smooth(uu / 0.6); src = POSES.get(st["pose"], POSES["idle"])
                    hand_ovr = [(lerp(src[i][0], up[i][0], k), lerp(src[i][1], up[i][1], k), "fist", 0.0) for i in range(2)]
                    st["squash"] -= 0.10 * k
                    st["lean"] -= 5 * k
                else:
                    k = ease("inq", min(1.0, (uu - 0.6) / 0.4)) if uu < 1 else 1.0
                    hand_ovr = [(lerp(up[i][0], dn[i][0], k), lerp(up[i][1], dn[i][1], k), "fist", 0.0) for i in range(2)]
                    st["lean"] += 9 * k
                    if t > te + d:
                        st["squash"] += 0.22 * (1 - (t - te - d) / 0.25)
        elif act == "nod":
            d = d or 0.5
            if t <= te + d:
                uu = (t - te) / d
                st["y"] += a["size"] * 0.05 * math.sin(uu * math.pi * 2 * e.get("n", 2)) * (1 - uu)
                st["squash"] += 0.05 * math.sin(uu * math.pi * 2 * e.get("n", 2)) * (1 - uu)
        elif act == "headshake":
            d = d or 0.6
            if t <= te + d:
                uu = (t - te) / d
                w = math.sin(uu * math.pi * 2 * e.get("n", 2.5)) * (1 - uu)
                st["rot"] += 6 * w
                st["look_shake"] = 0.6 * w
        # apply reverts whose time has passed (in order)
        for rv in sorted([r for r in revert if r[0] <= t]):
            if rv[1] == "expr":
                if st["expr"] != rv[2]:
                    prev_expr = st["expr"]
                st["expr"] = rv[2]; expr_t = rv[0]
            else:
                if st["pose"] != rv[2]:
                    prev_pose, pose_t = st["pose"], rv[0]
                st["pose"] = rv[2]
            revert.remove(rv)
    for rv in sorted([r for r in revert if r[0] <= t]):
        if rv[1] == "expr":
            if st["expr"] != rv[2]:
                prev_expr = st["expr"]
            st["expr"] = rv[2]; expr_t = rv[0]
        else:
            if st["pose"] != rv[2]:
                prev_pose, pose_t = st["pose"], rv[0]
            st["pose"] = rv[2]
    st["_look_target"] = look_target
    st["_prev_pose"], st["_pose_t"], st["_expr_t"] = prev_pose, pose_t, expr_t
    st["_prev_expr"], st["_hand_ovr"] = prev_expr, hand_ovr
    return _finish(st, a, t, tl)


def _finish(st, a, t, tl):
    name = a["name"]
    ph = hash01(name, "ph") * 6.28
    # breathing + idle sway
    st["squash"] += 0.014 * math.sin(t * 2.5 + ph)
    bpm = tl.get("bpm")
    if bpm and a.get("bounce", True):
        beat = 60.0 / bpm
        f = ((t - tl.get("beat0", 0.0)) / beat + hash01(name, "bb") * 0.08) % 1.0
        st["squash"] += 0.045 * math.exp(-f * beat * 9) * a.get("bounce_amt", 1.0)
    if "mouth_force" in st:
        m = st["mouth_force"]; onset = 0.0
    else:
        m = _mouth(a, t, tl)
        onset = clamp((m - _mouth(a, t - 0.07, tl)) * 2.5)
    st["mouth"] = m
    loud = st["expr"] in ("furious", "shout", "panic", "angry")
    gain = (1.7 if loud else 1.0) * a.get("talk", 1.0)
    st["squash"] += 0.035 * m - 0.075 * onset * gain        # stretch up on each syllable: bouncy talking
    st["y"] -= a["size"] * 0.022 * onset * gain
    st["onset"] = onset
    st["brow_kick"] = clamp((m - 0.55) * 2.0 + onset * 0.6)
    # body language: lean into shouting, tremble in panic
    if a.get("body", True):
        if st["expr"] in ("furious", "shout", "angry", "defiant"):
            st["lean"] += (5.0 + 6.0 * m) * (1.0 if st["expr"] != "angry" else 0.6)
        elif st["expr"] in ("scared", "panic", "shock"):
            st["lean"] -= 4.0
        if st["expr"] == "panic":
            st["x"] += math.sin(t * 61 + ph) * a["size"] * 0.012
        if st["expr"] in ("solemn", "sad", "cry"):
            st["lean"] += 3.0
    # saccades: small eye darts every ~1 s (fast and wide in panic)
    panic = st["expr"] in ("panic", "scared")
    per = 0.22 if panic else 0.9 + 0.5 * hash01(name, "sp")
    k = math.floor((t + hash01(name, "so") * per) / per)
    fr = ((t + hash01(name, "so") * per) / per) % 1.0
    amp = 0.38 if panic else 0.12
    s0 = (hash01(name, k, "x") * 2 - 1, hash01(name, k, "y") * 2 - 1)
    s1 = (hash01(name, k - 1, "x") * 2 - 1, hash01(name, k - 1, "y") * 2 - 1)
    q = smooth(clamp(fr / (0.08 if not panic else 0.25)))
    st["sacc"] = (amp * lerp(s1[0], s0[0], q) + st.get("look_shake", 0.0), amp * 0.6 * lerp(s1[1], s0[1], q))
    # blinks
    period = 2.4 + 2.0 * hash01(name, "blink")
    bt = (t + hash01(name, "bph") * period) % period
    blink = 0.0
    if bt < 0.14:
        blink = 1 - abs(bt - 0.07) / 0.07
    et = t - st.get("_expr_t", -10)
    if 0 <= et < 0.14:
        blink = max(blink, 1 - abs(et - 0.07) / 0.07)
    st["blink"] = clamp(blink)
    # hands: blend from previous pose
    pose = st["pose"]
    cur = POSES.get(pose, POSES["idle"])
    prev = POSES.get(st.get("_prev_pose", pose), POSES["idle"])
    u = smooth(clamp((t - st.get("_pose_t", -10)) / 0.18))
    hands = []
    for i in range(2):
        cx, cy, cs, cr = cur[i]
        px, py, ps, pr = prev[i]
        x, y, rot = lerp(px, cx, u), lerp(py, cy, u), lerp(pr, cr, u)
        shape = cs if u > 0.5 else ps
        if pose == "wave" and i == 0:
            rot += 0.5 * math.sin(t * 12)
            x += 0.05 * math.sin(t * 12)
        elif pose in ("fist", "fists"):
            y += 0.06 * math.sin(t * 18 + i)
        elif pose == "cheer":
            y += 0.08 * math.sin(t * 10 + i * 3)
        elif pose == "stop":
            x += 0.05 * math.sin(t * 7) * (1 if i == 0 else -1)
        elif pose == "holdback":
            x += 0.06 * math.sin(t * 6 + i * 0.8)
        elif pose == "point" and i == 0:
            x += 0.05 * max(0, math.sin(t * 9))
        elif pose == "throw" and i == 0:
            rot += 0.6 * math.sin(t * 14)
            y += 0.12 * math.sin(t * 14)
        elif pose == "accuse" and i == 0:
            x += 0.16 * onset + 0.03 * math.sin(t * 9)
            y -= 0.05 * onset
        elif pose == "arms_wide":
            y += 0.05 * math.sin(t * 5 + i) - 0.06 * onset
        elif pose == "head_hold":
            x += 0.025 * math.sin(t * 31 + i * 2)
        elif pose == "wag" and i == 0:
            rot += 0.45 * math.sin(t * 14)
        elif pose == "telegraph" and i == 0:
            y += 0.07 * max(0.0, math.sin(t * 24))
        elif pose == "fists_up":
            y += 0.05 * math.sin(t * 20 + i * 2)
        elif pose == "fist" and i == 0:
            y += 0.10 * onset
        hands.append((x, y, shape, rot))
    if st.get("_hand_ovr"):
        hands = list(st["_hand_ovr"])
    st["hands"] = hands
    return st


def resolve_looks(states, actors):
    """Turn look-at targets into local pupil directions."""
    for name, st in states.items():
        tgt = st.get("_look_target")
        if tgt and tgt in states:
            o = states[tgt]
            dx = o["x"] - st["x"]
            dy = o["y"] - st["y"]
            n = math.hypot(dx, dy) + 1e-6
            st["look"] = (dx / n * st["facing"], dy / n * 0.6)
