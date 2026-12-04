"""Render one frame: map layer | scene back -> scene FX -> back props -> actors -> front props -> scene front
-> HUD/captions -> post.

Camera energy (v2): beat-synced zoom pulses (tl["bpm"]), accent punches (tl["punches"]), handheld micro-motion.
Transitions: cut, whip (motion-blurred), zoom, zoompunch, iris, stripes, glitch, fade, flash.
"""
import importlib, math, pickle, sys
from pathlib import Path
import numpy as np
import skia
from .draw import (W, H, ROOT, fill, stroke, rgb, with_alpha, clamp, lerp, ease, smooth, rad_grad, lin_grad,
                   hash01, noise1, draw_text, mix, path_from, SAMPLING)
from .scenery import Cam
from .mapview import MapView
from .mapbake import merc_y, merc_lat
from .anim import actor_state, resolve_looks
from .actors import draw_actor
from . import hud, mg, mapfx


class Stage:
    def __init__(self, tl, scale=2.0):
        self.tl = tl
        self.S = scale
        self.w, self.h = int(round(W * scale)), int(round(H * scale))
        self.surface = skia.Surface(self.w, self.h)
        self._off = []
        self.props = importlib.import_module(f"src.props_{tl['id']}")
        try:
            mcfg = importlib.import_module(f"episode.{tl['id']}_map").MAP
        except Exception:
            mcfg = {}
        self.mapv = MapView(tl["id"], scale, lon_center=mcfg.get("lon_center", -15.0), countries=mcfg.get("countries"), sea=mcfg.get("sea"))
        self.shots = tl["shots"]
        self.bpm = tl.get("bpm")

    def off(self, i):
        while len(self._off) <= i:
            self._off.append(skia.Surface(self.w, self.h))
        return self._off[i]

    # ------------------------------------------------------------ energy
    def beat_pulse(self, t):
        if not self.bpm:
            return 0.0
        beat = 60.0 / self.bpm
        f = ((t - self.tl.get("beat0", 0.0)) / beat) % 1.0
        return math.exp(-f * beat * 10)

    def punch(self, t):
        s = 0.0
        for p in self.tl.get("punches", []):
            d = t - p["t"]
            if -0.06 <= d < 0:
                s -= p["amt"] * 0.25 * (1 + d / 0.06)          # tiny anticipation pull-back
            elif 0 <= d < 0.7:
                s += p["amt"] * math.exp(-d * 9)
        return s

    # ------------------------------------------------------------ camera
    def cam_at(self, shot, t):
        is_map = shot["kind"] == "map"
        keys = sorted(shot["cams"], key=lambda k: k["t"])
        P = shot["params"]
        v = list(P.get("cam", (-15.0, 62.0, 30.0) if is_map else (540.0, 960.0, 1.1))) + [0.0]
        if keys and keys[0]["t"] <= shot["t0"] + 0.02:
            k0 = keys[0]
            v = [k0["x"] if k0["x"] is not None else v[0], k0["y"] if k0["y"] is not None else v[1],
                 k0["z"] if k0["z"] is not None else v[2], k0["rot"] if k0["rot"] is not None else v[3]]
            keys = keys[1:]
        for k in keys:
            if k["t"] > t:
                break
            tgt = [k["x"] if k["x"] is not None else v[0], k["y"] if k["y"] is not None else v[1],
                   k["z"] if k["z"] is not None else v[2], k["rot"] if k["rot"] is not None else v[3]]
            u = 1.0 if k["dur"] <= 0 else ease(k["ease"], (t - k["t"]) / k["dur"])
            if is_map:
                y0, y1 = float(merc_y(v[1])), float(merc_y(tgt[1]))
                lz0, lz1 = math.log(v[2]), math.log(tgt[2])
                v = [lerp(v[0], tgt[0], u), float(merc_lat(lerp(y0, y1, u))), math.exp(lerp(lz0, lz1, u)), lerp(v[3], tgt[3], u)]
            else:
                lz0, lz1 = math.log(v[2]), math.log(tgt[2])
                v = [lerp(v[0], tgt[0], u), lerp(v[1], tgt[1], u), math.exp(lerp(lz0, lz1, u)), lerp(v[3], tgt[3], u)]
        drift = P.get("drift", 1.0)
        beat_amt = P.get("beat", 0.014 if self.bpm else 0.0)
        energy = 1 + beat_amt * self.beat_pulse(t) + self.punch(t)
        if is_map:
            v[2] *= 1 - 0.006 * drift * math.sin((t - shot["t0"]) * 0.7)
            v[2] /= energy
        else:
            hh = self.tl.get("handheld", 0.0)
            v[0] += 4 * drift * math.sin((t - shot["t0"]) * 0.55) + hh * noise1(t * 1.7, 11)
            v[1] += 3 * drift * math.sin((t - shot["t0"]) * 0.43 + 1) + hh * noise1(t * 1.5, 12)
            v[3] += hh * 0.06 * noise1(t * 1.1, 13)
            v[2] = max(v[2], 1.05) * energy
            if shot["kind"] == "deck":
                v[3] += 2.2 * math.sin(t * 1.3)
            if P.get("rock"):
                v[3] += P["rock"] * math.sin(t * 1.2)
        return v

    def shake_at(self, t):
        sx = sy = 0.0
        for s in self.tl["shakes"]:
            u = (t - s["t"]) / s["dur"]
            if 0 <= u <= 1:
                a = s["amp"] * (1 - u) ** 2
                sx += a * noise1(t * 38, 1)
                sy += a * noise1(t * 41, 2)
        return sx, sy

    # ------------------------------------------------------------ shot rendering
    def _scene_fx(self, c, active, t, layer):
        for pr in active:
            if pr["kind"] in mg.SCENE_FX and pr["p"].get("layer", "back") == layer:
                mg.scene_fx(c, pr, t)

    def render_shot(self, c, shot, t, shake=(0, 0)):
        P = shot["params"]
        cv = self.cam_at(shot, t)
        active = [pr for pr in shot["props"] if pr["t0"] <= t <= pr["t1"]]
        if shot["kind"] == "map":
            c.save()
            c.translate(shake[0], shake[1])
            cam = (cv[0], cv[1], cv[2])
            alts = [st for st in (mapfx.alt_state(pr, t) for pr in active if pr["kind"] == "alt") if st]
            self.mapv.draw_base(c, cam, alts)
            ovs = sorted([pr for pr in active if pr["kind"] not in mg.SCENE_FX], key=lambda p: p["p"].get("z", 0))
            for pr in ovs:
                if pr["p"].get("z", 0) < 5:
                    self.mapv.draw_overlay(c, pr, t, cam)
            if shot["actors"]:
                ms = self._map_actor_states(shot, t, cam)
                for name, (a2, st) in sorted(ms.items(), key=lambda kv: (kv[1][0]["layer"], kv[1][1]["y"])):
                    draw_actor(c, a2, st, t)
                for pr in ovs:
                    if pr["p"].get("z", 0) >= 5:
                        self.mapv.draw_overlay(c, pr, t, cam)
                self._bubbles(c, t, list(ms.values()))
            else:
                for pr in ovs:
                    if pr["p"].get("z", 0) >= 5:
                        self.mapv.draw_overlay(c, pr, t, cam)
            c.restore()
            self._scene_fx(c, active, t, "front")
            return
        scene = self.props.SCENES[shot["kind"]]
        cam = Cam(cv[0], cv[1], cv[2], cv[3], shake, base=getattr(scene, "BASE", (540, 960)))
        scene.back(c, cam, t, P)
        self._scene_fx(c, active, t, "back")
        c.save()
        cam.apply(c, 1.0)
        for pr in active:
            if pr["kind"] not in mg.SCENE_FX and pr["p"].get("layer", "back") == "back":
                self.props.draw_cam_prop(c, pr, t, cam)
        states = {}
        for name, ent in shot["actors"].items():
            states[name] = actor_state(ent, t, self.tl)
        resolve_looks(states, shot["actors"])
        order = sorted(shot["actors"].items(), key=lambda kv: (kv[1]["a"]["layer"], states[kv[0]]["y"]))
        for name, ent in order:
            draw_actor(c, ent["a"], states[name], t)
            for pr in active:
                if pr["p"].get("layer") == "over:" + name:
                    self.props.draw_cam_prop(c, pr, t, cam)
        for pr in active:
            if pr["kind"] not in mg.SCENE_FX and pr["p"].get("layer") == "front":
                self.props.draw_cam_prop(c, pr, t, cam)
        c.restore()
        scene.front(c, cam, t, P)
        self._scene_fx(c, active, t, "front")
        if any(ent["a"].get("bubble") for ent in shot["actors"].values()):
            # bubbles in screen space: map actor positions through the scene camera
            items = []
            for name, ent in shot["actors"].items():
                if ent["a"].get("bubble"):
                    st = dict(states[name])
                    sx, sy = cam.to_screen(st["x"], st["y"]) if hasattr(cam, "to_screen") else (st["x"], st["y"])
                    st["x"], st["y"] = sx, sy
                    a2 = dict(ent["a"]); a2["size"] = ent["a"]["size"] * getattr(cam, "z", 1.0)
                    items.append((a2, st))
            self._bubbles(c, t, items)

    # ------------------------------------------------------------ map actors + speech bubbles
    def _map_actor_states(self, shot, t, cam):
        """Actors in map shots are placed by (lon, lat) = (x, y); converted to screen space every frame,
        sitting on their point. zref scales them with the camera zoom."""
        out = {}
        z = cam[2]
        for name, ent in shot["actors"].items():
            a = ent["a"]
            sc = 1.0
            if a.get("zref"):
                sc = clamp((a["zref"] / z) ** a.get("zpow", 0.5), a.get("zmin", 0.55), a.get("zmax", 1.8))
            a2 = dict(a)
            a2["size"] = a["size"] * sc
            lift = a2["size"] * 0.5 * a.get("lift", 1.0)
            x, y = self.mapv.proj(cam, a["x"], a["y"])
            a2["x"], a2["y"] = x, y - lift
            a2["ground"] = y
            ev2 = []
            for e in ent["ev"]:
                if e["action"] in ("move", "walk") and ("x" in e or "y" in e):
                    e2 = dict(e)
                    ex, ey = self.mapv.proj(cam, e.get("x", a["x"]), e.get("y", a["y"]))
                    e2["x"], e2["y"] = ex, ey - lift
                    ev2.append(e2)
                else:
                    ev2.append(e)
            st = actor_state(dict(a=a2, ev=ev2), t, self.tl)
            out[name] = (a2, st)
        return out

    def _bubble_words(self, lid):
        if not hasattr(self, "_bw"):
            self._bw = {}
        if lid not in self._bw:
            ws = []
            for ch in self.tl["captions"]:
                if ch["line"] == lid:
                    ws.extend(ch["words"])
            self._bw[lid] = ws
        return self._bw[lid]

    def _bubbles(self, c, t, items):
        for a, st in items:
            if not a.get("bubble") or st["alpha"] <= 0.05:
                continue
            for cue in self.tl["cues"]:
                if cue["speaker"] != a.get("voice"):
                    continue
                if not (cue["start"] - 0.12 <= t <= cue["end"] + 0.45):
                    continue
                hud.speech_bubble(c, t, cue, self._bubble_words(cue["id"]), st["x"], st["y"], a["size"] / 2 * st["scale"],
                                  a.get("bubble_name") or self.tl["speaker_names"].get(cue["speaker"], ""),
                                  a.get("bubble_color", "#FFD45A"), a.get("bubble_side", "auto"))
                break

    def shot_index(self, t):
        for i in range(len(self.shots) - 1, -1, -1):
            if t >= self.shots[i]["t0"] - 1e-9:
                return i
        return 0

    def _render_to(self, k, fn):
        """Render fn(canvas) into offscreen surface k (design units) and return a snapshot."""
        s = self.off(k)
        c = s.getCanvas()
        c.save(); c.clear(rgb("#000000")); c.scale(self.S, self.S)
        fn(c)
        c.restore()
        return s.makeImageSnapshot()

    def _draw_img(self, c, img, dx=0.0, dy=0.0, alpha=1.0, scale=1.0, cx=W / 2, cy=H / 2, cf=None):
        p = skia.Paint(AntiAlias=True)
        if alpha < 1:
            p.setAlphaf(alpha)
        if cf is not None:
            p.setColorFilter(cf)
        c.save()
        c.translate(cx + dx, cy + dy); c.scale(scale, scale); c.translate(-cx, -cy)
        c.drawImageRect(img, skia.Rect.MakeWH(W, H), SAMPLING, p)
        c.restore()

    # ------------------------------------------------------------ frame
    def render(self, t):
        c = self.surface.getCanvas()
        c.restoreToCount(1)
        c.save()
        c.scale(self.S, self.S)
        c.clear(rgb("#000000"))
        shake = self.shake_at(t)
        i = self.shot_index(t)
        shot = self.shots[i]
        dt = t - shot["t0"]
        td = shot["tdur"]
        trans = shot["trans"] if i > 0 else "cut"
        if trans not in ("cut", "none") and td > 0 and dt < td:
            self._transition(c, trans, self.shots[i - 1], shot, t, clamp(dt / td), shake)
        else:
            self.render_shot(c, shot, t, shake)
        self._post(c, t)
        for pr in self.tl["hud"]:
            if pr["t0"] <= t <= pr["t1"]:
                fn = mg.HUD.get(pr["kind"])
                if fn:
                    fn(c, pr, t, pr["p"])
                else:
                    hud.draw_hud_prop(c, pr, t, self.tl)
        hud.draw_captions(c, self.tl, t)
        hud.draw_speaker(c, self.tl, t)
        for f in self.tl["fx"]:
            if f["fx"] == "flash" and f["t"] <= t <= f["t"] + f["dur"]:
                u = (t - f["t"]) / f["dur"]
                c.drawColor(with_alpha(rgb(f["p"].get("color", "#ffffff")), (1 - u) ** 2 * f["p"].get("a", 0.9)))
        c.restore()
        return self.surface

    def _transition(self, c, trans, prev, shot, t, u, shake):
        P = shot["params"]
        if trans == "whip":
            d = P.get("whip_dir", 1)
            k = ease("io", u)
            def both(cc):
                cc.save(); cc.translate(-d * W * k, 0); self.render_shot(cc, prev, t, shake); cc.restore()
                cc.save(); cc.translate(d * W * (1 - k), 0); self.render_shot(cc, shot, t, shake); cc.restore()
            img = self._render_to(0, both)
            blur = 260 * math.sin(math.pi * u)
            n = 7
            for j in range(n):
                off = (j / (n - 1) - 0.5) * blur * d
                self._draw_img(c, img, dx=off, alpha=1.0 / (j + 1))
            self._speed_lines(c, t, math.sin(math.pi * u))
        elif trans == "zoom":
            k = ease("inq", u)
            self.render_shot(c, shot, t, shake)
            c.save()
            zc = P.get("zoom_to", (W / 2, H / 2))
            c.translate(zc[0], zc[1]); s = 1 + 5 * k; c.scale(s, s); c.translate(-zc[0], -zc[1])
            c.saveLayerAlpha(None, int(255 * (1 - smooth(clamp((u - 0.35) / 0.65)))))
            self.render_shot(c, prev, t, shake)
            c.restore(); c.restore()
        elif trans == "zoompunch":
            if u < 0.5:
                k = ease("inq", u / 0.5)
                img = self._render_to(0, lambda cc: self.render_shot(cc, prev, t, shake))
                for j in range(4):
                    self._draw_img(c, img, scale=1 + 0.6 * k * (1 + j * 0.06), alpha=1.0 / (j + 1))
            else:
                k = ease("out", (u - 0.5) / 0.5)
                img = self._render_to(0, lambda cc: self.render_shot(cc, shot, t, shake))
                for j in range(4):
                    self._draw_img(c, img, scale=1.25 - 0.25 * k + j * 0.03 * (1 - k), alpha=1.0 / (j + 1))
            c.drawColor(with_alpha(rgb("#ffffff"), 0.8 * math.exp(-abs(u - 0.5) * 9)))
        elif trans == "iris":
            self.render_shot(c, prev, t, shake)
            r = ease("io", u) * 1250
            cx, cy = P.get("iris_at", (W / 2, H * 0.45))
            c.save()
            clip = skia.Path(); clip.addCircle(cx, cy, r)
            c.clipPath(clip, doAntiAlias=True)
            self.render_shot(c, shot, t, shake)
            c.restore()
            c.drawCircle(cx, cy, r, stroke(rgb(P.get("iris_color", "#FFE135")), 26))
            c.drawCircle(cx, cy, r + 16, stroke(rgb("#0d0f14"), 8))
        elif trans == "stripes":
            self.render_shot(c, prev if u < 0.5 else shot, t, shake)
            cols = P.get("stripe_colors", ["#FFE135", "#FF4F79", "#4FC3FF", "#0d0f14"])
            n = len(cols)
            for j, col in enumerate(cols):
                ku = clamp((u - j * 0.05) / (1 - 0.05 * (n - 1)))
                x = lerp(-W * 1.6, W * 1.6, ease("io", ku))
                band = H / n * 1.35
                y0 = j * H / n - 60
                pth = path_from([(x - 900, y0), (x + 900, y0 - 260), (x + 900, y0 - 260 + band), (x - 900, y0 + band)])
                c.drawPath(pth, fill(rgb(col)))
        elif trans == "glitch":
            src = prev if u < 0.5 else shot
            img = self._render_to(0, lambda cc: self.render_shot(cc, src, t, shake))
            amt = math.sin(math.pi * u)
            self._draw_img(c, img)
            red = skia.ColorFilters.Matrix([1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.6, 0])
            cyan = skia.ColorFilters.Matrix([0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0.6, 0])
            self._draw_img(c, img, dx=26 * amt, alpha=0.55 * amt, cf=red)
            self._draw_img(c, img, dx=-26 * amt, alpha=0.55 * amt, cf=cyan)
            fr = int(t * 60)
            for j in range(10):
                y = hash01(fr, j) * H
                hgt = 20 + 90 * hash01(fr, j, "h")
                dx = (hash01(fr, j, "x") - 0.5) * 180 * amt
                c.save(); c.clipRect(skia.Rect.MakeXYWH(0, y, W, hgt))
                self._draw_img(c, img, dx=dx)
                c.restore()
        elif trans == "fade":
            self.render_shot(c, prev, t, shake)
            c.saveLayerAlpha(None, int(255 * smooth(u)))
            self.render_shot(c, shot, t, shake)
            c.restore()
        elif trans == "flash":
            self.render_shot(c, shot, t, shake)
            c.drawColor(with_alpha(rgb("#ffffff"), (1 - u) ** 2))
        else:
            self.render_shot(c, shot, t, shake)

    def _speed_lines(self, c, t, a, horizontal=True):
        if a <= 0:
            return
        for i in range(36):
            y = hash01(i, int(t * 30)) * H
            x = hash01(i, "x", int(t * 30)) * W
            L = 200 + 500 * hash01(i, "l")
            c.drawLine(x, y, x + L, y, stroke(with_alpha(rgb("#ffffff"), 0.35 * a), 3 + 6 * hash01(i, "w")))

    def _post(self, c, t):
        for f in self.tl["fx"]:
            if not (f["t"] <= t <= f["t"] + f["dur"]):
                continue
            u = (t - f["t"]) / f["dur"]
            env = clamp(u / 0.15) * clamp((1 - u) / 0.2)
            if f["fx"] == "dim":
                c.drawColor(with_alpha(rgb("#0b1020"), f["p"].get("a", 0.45) * env))
            elif f["fx"] == "serious":
                c.drawColor(with_alpha(rgb("#1a2233"), 0.28 * env))
            elif f["fx"] == "rewind":
                for k in range(14):
                    y = (hash01(k, int(t * 20)) * H)
                    c.drawRect(skia.Rect.MakeXYWH(0, y, W, 6 + 10 * hash01(k)), fill(with_alpha(rgb("#ffffff"), 0.18 * env)))
            elif f["fx"] == "chroma":
                pass
        c.drawRect(skia.Rect.MakeWH(W, H), rad_grad((W / 2, H * 0.46), H * 0.72,
                   [with_alpha(rgb("#000000"), 0.0), with_alpha(rgb("#000000"), 0.0), with_alpha(rgb("#000000"), 0.30)], [0, 0.62, 1]))

    def frame_bytes(self, t):
        self.render(t)
        return self.surface.makeImageSnapshot().tobytes()

    def save_png(self, t, path):
        self.render(t)
        self.surface.makeImageSnapshot().save(str(path), skia.kPNG)


def load_timeline(ep):
    return pickle.load(open(ROOT / f"build/{ep}_timeline.pkl", "rb"))
