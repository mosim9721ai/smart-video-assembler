"""Goa 1961 ground scene: the UN Security Council (generic chamber drawn in code; no emblems, no murals)."""
import math
import skia
from .draw import (W, H, fill, stroke, rgb, with_alpha, clamp, lerp, ease, smooth, lin_grad, rad_grad, rrect, blur,
                   draw_text, text_width, path_from, hash01, mix)
from .scenery import layer

INK = rgb("#0f1117")


class Scene:
    BASE = (540, 960)

    def back(self, c, cam, t, P):
        pass

    def front(self, c, cam, t, P):
        pass


class UN(Scene):
    """Council chamber: navy walls, gold ring motif, horseshoe table at y≈1320 (actors sit behind it)."""
    BASE = (540, 1150)

    def back(self, c, cam, t, P):
        c.drawRect(skia.Rect.MakeWH(W, H), lin_grad((0, 0), (0, H), [rgb("#0b1530"), rgb("#16294d"), rgb("#0e1a33")], [0, 0.6, 1]))
        layer(c, cam, 0.35)
        for i in range(-6, 16):
            x = i * 110
            c.drawRect(skia.Rect.MakeXYWH(x, 200, 96, 1100), fill(with_alpha(rgb("#22406f"), 0.35)))
            c.drawRect(skia.Rect.MakeXYWH(x, 200, 4, 1100), fill(with_alpha(rgb("#3d5f93"), 0.4)))
        cx, cy = 540, 820
        for k, rr in enumerate([330, 270, 210]):
            c.drawCircle(cx, cy, rr, stroke(with_alpha(rgb("#d9b55a"), 0.22 + 0.08 * k), 6))
        for i in range(24):
            a = i * math.tau / 24 + t * 0.05
            c.drawLine(cx + math.cos(a) * 220, cy + math.sin(a) * 220, cx + math.cos(a) * 320, cy + math.sin(a) * 320,
                       stroke(with_alpha(rgb("#d9b55a"), 0.12), 3))
        c.restore()
        layer(c, cam, 0.6)
        draw_text(c, P.get("banner", "UN SECURITY COUNCIL"), 540, 560, "cap", 64, with_alpha(rgb("#f3e3b0"), 0.95), "center", spacing=4)
        draw_text(c, P.get("date", "18 DECEMBER 1961"), 540, 622, "bold", 36, with_alpha(rgb("#9fb3d6"), 0.95), "center", spacing=3)
        c.restore()
        # spot light
        c.drawRect(skia.Rect.MakeWH(W, H), rad_grad((540, 900), 900, [with_alpha(rgb("#ffe8b0"), 0.16), with_alpha(rgb("#ffe8b0"), 0)]))
        layer(c, cam, 1.0)
        floor = path_from([(-400, 1340), (1480, 1340), (1480, 2400), (-400, 2400)])
        c.drawPath(floor, lin_grad((0, 1340), (0, 2000), [rgb("#1f3a6b"), rgb("#0d1b36")]))
        for i in range(-10, 21):
            c.drawLine(540 + i * 40, 1340, 540 + i * 160, 2300, stroke(with_alpha(rgb("#000000"), 0.12), 3))
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.0)
        # horseshoe table: top surface band + front panel
        top = skia.Path()
        top.addOval(skia.Rect.MakeLTRB(-120, 1250, 1200, 1430))
        inner = skia.Path()
        inner.addOval(skia.Rect.MakeLTRB(80, 1290, 1000, 1400))
        c.save()
        c.clipRect(skia.Rect.MakeLTRB(-400, 1330, 1480, 2400))
        c.drawRect(skia.Rect.MakeLTRB(-200, 1330, 1280, 1520), lin_grad((0, 1330), (0, 1520), [rgb("#7a4a26"), rgb("#4a2a14")]))
        c.restore()
        band = skia.Path.MakeFromOp(top, inner, skia.PathOp.kDifference) if hasattr(skia.Path, "MakeFromOp") else top
        c.save(); c.clipRect(skia.Rect.MakeLTRB(-400, 1250, 1480, 1345))
        c.drawRect(skia.Rect.MakeLTRB(-200, 1300, 1280, 1345), lin_grad((0, 1300), (0, 1345), [rgb("#b47a46"), rgb("#8a5a32")]))
        c.restore()
        c.drawLine(-200, 1345, 1280, 1345, stroke(rgb("#e0b070"), 4))
        c.drawLine(-200, 1520, 1280, 1520, stroke(INK, 4))
        for x, name in P.get("plates", []):
            tw = text_width(name, "bold", 30) + 30
            c.drawRRect(rrect(x - tw / 2, 1300, tw, 44, 6), fill(rgb("#f6f1e4")))
            c.drawRRect(rrect(x - tw / 2, 1300, tw, 44, 6), stroke(INK, 2.5))
            draw_text(c, name, x, 1332, "bold", 30, INK, "center")
        c.restore()


SCENES = dict(un=UN())


def draw_cam_prop(c, pr, t, cam):
    k, p = pr["kind"], pr["p"]
    if k == "spot":
        x, y, r = p.get("x", 540), p.get("y", 1100), p.get("r", 260)
        a = clamp((t - pr["t0"]) / 0.25) * clamp((pr["t1"] - t) / 0.25)
        c.drawCircle(x, y, r, rad_grad((x, y), r, [with_alpha(rgb("#fff1c4"), 0.35 * a), with_alpha(rgb("#fff1c4"), 0)]))
