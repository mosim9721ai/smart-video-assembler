"""Render one frame: map layer | scene back -> back props -> actors -> front props -> scene front -> HUD/captions."""
import importlib, math, pickle, sys
from pathlib import Path
import numpy as np
import skia
from .draw import (W, H, ROOT, fill, stroke, rgb, with_alpha, clamp, lerp, ease, smooth, rad_grad, lin_grad,
                   hash01, noise1, draw_text, mix)
from .scenery import Cam
from .mapview import MapView
from .mapbake import merc_y, merc_lat
from .anim import actor_state, resolve_looks
from .actors import draw_actor
from . import hud


class Stage:
    def __init__(self, tl, scale=2.0):
        self.tl = tl
        self.S = scale
        self.w, self.h = int(round(W * scale)), int(round(H * scale))
        self.surface = skia.Surface(self.w, self.h)
        self.props = importlib.import_module(f"src.props_{tl['id']}")
        self.mapv = MapView(tl["id"], scale)
        self.shots = tl["shots"]

    # ------------------------------------------------------------ camera
    def cam_at(self, shot, t):
        is_map = shot["kind"] == "map"
        keys = sorted(shot["cams"], key=lambda k: k["t"])
        P = shot["params"]
        if is_map:
            v = list(P.get("cam", (-15.0, 62.0, 30.0))) + [0.0]
        else:
            v = list(P.get("cam", (540.0, 960.0, 1.1))) + [0.0]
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
        # gentle drift so nothing is ever perfectly static
        drift = P.get("drift", 1.0)
        if is_map:
            v[2] *= 1 - 0.006 * drift * math.sin((t - shot["t0"]) * 0.7)
        else:
            v[0] += 4 * drift * math.sin((t - shot["t0"]) * 0.55)
            v[1] += 3 * drift * math.sin((t - shot["t0"]) * 0.43 + 1)
            v[2] = max(v[2], 1.05)
            if shot["kind"] == "deck":
                v[3] += 2.2 * math.sin(t * 1.3)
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
    def render_shot(self, c, shot, t, shake=(0, 0)):
        P = shot["params"]
        cv = self.cam_at(shot, t)
        if shot["kind"] == "map":
            c.save()
            c.translate(shake[0], shake[1])
            cam = (cv[0], cv[1], cv[2])
            self.mapv.draw_base(c, cam)
            for pr in sorted(shot["props"], key=lambda p: p["p"].get("z", 0)):
                if pr["t0"] <= t <= pr["t1"]:
                    self.mapv.draw_overlay(c, pr, t, cam)
            c.restore()
            return
        scene = self.props.SCENES[shot["kind"]]
        cam = Cam(cv[0], cv[1], cv[2], cv[3], shake, base=getattr(scene, "BASE", (540, 960)))
        scene.back(c, cam, t, P)
        c.save()
        cam.apply(c, 1.0)
        active = [pr for pr in shot["props"] if pr["t0"] <= t <= pr["t1"]]
        for pr in active:
            if pr["p"].get("layer", "back") == "back":
                self.props.draw_cam_prop(c, pr, t, cam)
        states = {}
        for name, ent in shot["actors"].items():
            states[name] = actor_state(ent, t, self.tl)
        resolve_looks(states, shot["actors"])
        order = sorted(shot["actors"].items(), key=lambda kv: (kv[1]["a"]["layer"], states[kv[0]]["y"]))
        for name, ent in order:
            a = ent["a"]
            draw_actor(c, a, states[name], t)
            for pr in active:
                if pr["p"].get("layer") == "over:" + name:
                    self.props.draw_cam_prop(c, pr, t, cam)
        for pr in active:
            if pr["p"].get("layer") == "front":
                self.props.draw_cam_prop(c, pr, t, cam)
        c.restore()
        scene.front(c, cam, t, P)

    def shot_index(self, t):
        for i in range(len(self.shots) - 1, -1, -1):
            if t >= self.shots[i]["t0"] - 1e-9:
                return i
        return 0

    # ------------------------------------------------------------ frame
    def render(self, t):
        c = self.surface.getCanvas()
        c.save()
        c.scale(self.S, self.S)
        c.clear(rgb("#000000"))
        shake = self.shake_at(t)
        i = self.shot_index(t)
        shot = self.shots[i]
        dt = t - shot["t0"]
        td = shot["tdur"]
        trans = shot["trans"] if i > 0 else "cut"
        if trans != "cut" and td > 0 and dt < td:
            prev = self.shots[i - 1]
            u = clamp(dt / td)
            if trans == "whip":
                d = shot["params"].get("whip_dir", 1)
                k = ease("io", u)
                c.save(); c.translate(-d * W * k, 0); self.render_shot(c, prev, t, shake); c.restore()
                c.save(); c.translate(d * W * (1 - k), 0); self.render_shot(c, shot, t, shake); c.restore()
                self._speed_lines(c, t, min(k, 1 - k) * 2, horizontal=True)
            elif trans == "zoom":
                k = ease("inq", u)
                self.render_shot(c, shot, t, shake)
                c.save()
                zc = shot["params"].get("zoom_to", (W / 2, H / 2))
                c.translate(zc[0], zc[1]); s = 1 + 5 * k; c.scale(s, s); c.translate(-zc[0], -zc[1])
                c.saveLayerAlpha(None, int(255 * (1 - smooth(clamp((u - 0.35) / 0.65)))))
                self.render_shot(c, prev, t, shake)
                c.restore(); c.restore()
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
        else:
            self.render_shot(c, shot, t, shake)
        self._post(c, t)
        # HUD
        for pr in self.tl["hud"]:
            if pr["t0"] <= t <= pr["t1"]:
                hud.draw_hud_prop(c, pr, t, self.tl)
        hud.draw_captions(c, self.tl, t)
        hud.draw_speaker(c, self.tl, t)
        for f in self.tl["fx"]:
            if f["fx"] == "flash" and f["t"] <= t <= f["t"] + f["dur"]:
                u = (t - f["t"]) / f["dur"]
                c.drawColor(with_alpha(rgb(f["p"].get("color", "#ffffff")), (1 - u) ** 2 * f["p"].get("a", 0.9)))
        c.restore()
        return self.surface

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
                # desaturated, cool, darker edges for serious beats
                c.drawColor(with_alpha(rgb("#1a2233"), 0.28 * env))
            elif f["fx"] == "rewind":
                for k in range(14):
                    y = (hash01(k, int(t * 20)) * H)
                    c.drawRect(skia.Rect.MakeXYWH(0, y, W, 6 + 10 * hash01(k)), fill(with_alpha(rgb("#ffffff"), 0.18 * env)))
        # vignette
        c.drawRect(skia.Rect.MakeWH(W, H), rad_grad((W / 2, H * 0.46), H * 0.72,
                   [with_alpha(rgb("#000000"), 0.0), with_alpha(rgb("#000000"), 0.0), with_alpha(rgb("#000000"), 0.32)], [0, 0.62, 1]))

    def frame_bytes(self, t):
        self.render(t)
        return self.surface.makeImageSnapshot().tobytes()

    def save_png(self, t, path):
        self.render(t)
        self.surface.makeImageSnapshot().save(str(path), skia.kPNG)


def load_timeline(ep):
    return pickle.load(open(ROOT / f"build/{ep}_timeline.pkl", "rb"))
