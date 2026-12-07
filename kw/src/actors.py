"""Countryball actors: gold sprite + code-drawn face, gloves, hats, held props and effects.

Actor definition (dict): name, ball (sprite key), hat (kind or (kind, opts)), x, y (ball centre, world units),
size (diameter), facing (+1 right / -1 left), layer, voice (speaker key whose lines animate the mouth).
State comes from compile.actor_state(); this module only draws.
"""
import math
import skia
from .draw import (fill, stroke, rgb, lerp, clamp, smooth, ease_out_back, hash01, noise1, path_from,
                   smooth_path, rad_grad, lin_grad, blur, load_image, draw_image_rect, mix, with_alpha,
                   ROOT, draw_text, star_path, rrect)

INK = rgb("#1b1b22")
GLOVE = rgb("#fbfbf7")
GLOVE_SH = rgb("#d9d6cc")

# ------------------------------------------------------------------ poses (hand positions in r units, facing right)
# each: (front_hand(x,y,shape,rot), back_hand(x,y,shape,rot)); shapes: open, fist, point, thumb, flat
POSES = {
    "idle":     ((0.98, 0.42, "open", 0.3), (-0.98, 0.42, "open", -0.3)),
    "point":    ((1.32, -0.10, "point", 0.0), (-0.96, 0.44, "open", -0.3)),
    "point_up": ((1.05, -0.75, "point", -1.2), (-0.96, 0.44, "open", -0.3)),
    "wave":     ((1.05, -0.62, "open", -0.4), (-0.96, 0.44, "open", -0.3)),
    "shrug":    ((1.22, -0.18, "open", -1.4), (-1.22, -0.18, "open", 1.4)),
    "fist":     ((1.05, -0.05, "fist", 0.0), (-0.96, 0.44, "open", -0.3)),
    "fists":    ((1.08, 0.05, "fist", 0.0), (-1.08, 0.05, "fist", 0.0)),
    "facepalm": ((0.18, -0.08, "open", -0.2), (-0.96, 0.46, "open", -0.3)),
    "salute":   ((0.55, -0.82, "flat", -0.5), (-0.96, 0.44, "open", -0.3)),
    "cross":    ((-0.22, 0.80, "fist", 0.0), (0.26, 0.74, "fist", 0.0)),
    "cheer":    ((0.92, -1.02, "fist", 0.0), (-0.92, -1.02, "fist", 0.0)),
    "hold":     ((0.95, 0.22, "fist", 0.0), (-0.96, 0.44, "open", -0.3)),
    "hold2":    ((0.80, 0.30, "fist", 0.0), (0.30, 0.42, "fist", 0.0)),
    "stop":     ((1.25, -0.02, "open", -1.57), (-1.25, -0.02, "open", 1.57)),
    "holdback": ((1.30, -0.18, "open", -1.57), (1.10, 0.38, "open", -1.57)),
    "think":    ((0.42, 0.62, "fist", 0.0), (-0.96, 0.44, "open", -0.3)),
    "binoc":    ((0.62, -0.10, "fist", 0.0), (0.05, -0.08, "fist", 0.0)),
    "throw":    ((1.15, -0.55, "open", -0.8), (-0.90, 0.30, "open", -0.3)),
    "rifle":    ((0.70, 0.40, "fist", 0.0), (-0.40, 0.10, "fist", 0.0)),
    "presenting": ((1.15, 0.05, "open", -1.3), (-0.96, 0.44, "open", -0.3)),
    "mic":      ((0.75, 0.30, "open", -0.6), (-0.96, 0.44, "open", -0.3)),
    "hands_up": ((1.0, -0.95, "open", -1.57), (-1.0, -0.95, "open", 1.57)),
    "offer":    ((1.10, 0.10, "fist", 0.0), (-0.96, 0.44, "open", -0.3)),
    "belly":    ((0.55, 0.62, "open", 0.2), (-0.55, 0.62, "open", -0.2)),
    "phone":    ((0.80, -0.08, "fist", 0.0), (-0.96, 0.44, "open", -0.3)),
    "accuse":   ((1.42, -0.12, "point", 0.05), (-0.92, 0.30, "fist", 0.0)),
    "arms_wide": ((1.32, -0.42, "open", -2.1), (-1.32, -0.42, "open", 2.1)),
    "head_hold": ((0.93, -0.60, "open", -2.2), (-0.93, -0.60, "open", 2.2)),
    "cover_mouth": ((0.12, 0.40, "open", -0.25), (-0.96, 0.46, "open", -0.3)),
    "akimbo":   ((0.96, 0.50, "fist", 0.0), (-0.96, 0.50, "fist", 0.0)),
    "fists_up": ((0.95, -0.88, "fist", 0.0), (-0.95, -0.88, "fist", 0.0)),
    "slam":     ((1.08, 0.84, "fist", 0.0), (-0.70, 0.84, "fist", 0.0)),
    "wag":      ((1.00, -0.72, "point", -1.3), (-0.96, 0.44, "open", -0.3)),
    "telegraph": ((0.92, 0.64, "fist", 0.0), (-0.96, 0.44, "open", -0.3)),
    "grieve":   ((0.30, 0.78, "open", 0.4), (-0.30, 0.80, "open", -0.4)),
}
FRONT_POSES = {"cross", "facepalm", "binoc", "belly", "cover_mouth", "grieve"}   # hands drawn over the face


# ------------------------------------------------------------------ hats
def draw_hat(c, kind, r, facing, opts=None):
    """Draw hat in actor-local coords (origin = ball centre, +x = facing direction already applied)."""
    o = opts or {}
    if kind is None:
        return
    if kind == "peaked":                       # military / police peaked cap
        crown = rgb(o.get("crown", "#2b3a55"))
        band = rgb(o.get("band", "#151b2a"))
        badge = rgb(o.get("badge", "#e8c45a"))
        top = smooth_path([(-0.70 * r, -0.70 * r), (-0.82 * r, -1.02 * r), (-0.30 * r, -1.20 * r),
                           (0.42 * r, -1.22 * r), (0.86 * r, -1.04 * r), (0.70 * r, -0.70 * r)], close=True)
        c.drawPath(top, lin_grad((0, -1.2 * r), (0, -0.7 * r), [mix(crown, rgb("#ffffff"), 0.12), crown]))
        c.drawPath(top, stroke(INK, 0.05 * r))
        c.drawRect(skia.Rect.MakeLTRB(-0.70 * r, -0.83 * r, 0.71 * r, -0.66 * r), fill(band))
        c.drawRect(skia.Rect.MakeLTRB(-0.70 * r, -0.83 * r, 0.71 * r, -0.66 * r), stroke(INK, 0.04 * r))
        visor = smooth_path([(0.05 * r, -0.70 * r), (0.55 * r, -0.70 * r), (1.02 * r, -0.60 * r),
                             (0.95 * r, -0.53 * r), (0.40 * r, -0.58 * r), (0.05 * r, -0.62 * r)], close=True)
        c.drawPath(visor, fill(rgb("#0e0e12")))
        c.drawPath(visor, stroke(INK, 0.035 * r))
        if o.get("braid"):                     # admiral: gold oak-leaf braid on the visor and band
            c.drawRect(skia.Rect.MakeLTRB(-0.70 * r, -0.80 * r, 0.71 * r, -0.70 * r), fill(rgb("#d9b14a")))
            for i in range(9):
                xx = 0.12 * r + i * 0.095 * r
                c.drawLine(xx, -0.66 * r, xx + 0.05 * r, -0.60 * r, stroke(rgb("#e8c45a"), 0.03 * r))
        c.drawOval(skia.Rect.MakeXYWH(0.30 * r, -0.98 * r, 0.22 * r, 0.24 * r), fill(badge))
        if o.get("cockade"):                   # Russian oval cockade: orange / black rings
            c.drawOval(skia.Rect.MakeXYWH(0.335 * r, -0.94 * r, 0.15 * r, 0.16 * r), fill(rgb("#1a1a1e")))
            c.drawOval(skia.Rect.MakeXYWH(0.37 * r, -0.905 * r, 0.08 * r, 0.09 * r), fill(rgb("#e3892b")))
        c.drawOval(skia.Rect.MakeXYWH(0.30 * r, -0.98 * r, 0.22 * r, 0.24 * r), stroke(INK, 0.03 * r))
    elif kind == "bowler":
        col = rgb(o.get("color", "#17171b"))
        c.drawOval(skia.Rect.MakeLTRB(-0.82 * r, -0.86 * r, 0.82 * r, -0.62 * r), fill(col))
        dome = skia.Path()
        dome.addArc(skia.Rect.MakeLTRB(-0.52 * r, -1.36 * r, 0.52 * r, -0.36 * r), 180, 180)
        dome.close()
        c.drawPath(dome, lin_grad((-0.5 * r, -1.3 * r), (0.5 * r, -0.8 * r), [rgb("#3a3a44"), col]))
        c.drawRect(skia.Rect.MakeLTRB(-0.52 * r, -0.92 * r, 0.52 * r, -0.80 * r), fill(rgb("#2b2b33")))
        c.drawPath(dome, stroke(INK, 0.04 * r))
        c.drawOval(skia.Rect.MakeLTRB(-0.82 * r, -0.86 * r, 0.82 * r, -0.62 * r), stroke(INK, 0.04 * r))
    elif kind in ("homburg", "fedora"):
        col = rgb(o.get("color", "#3b3d45" if kind == "homburg" else "#5a4a3a"))
        ribbon = rgb(o.get("ribbon", "#1a1a1e"))
        brim = smooth_path([(-0.95 * r, -0.72 * r), (-0.60 * r, -0.80 * r), (0.60 * r, -0.80 * r),
                            (0.98 * r, -0.70 * r), (0.60 * r, -0.62 * r), (-0.60 * r, -0.62 * r)], close=True)
        c.drawPath(brim, fill(mix(col, rgb("#000000"), 0.15)))
        c.drawPath(brim, stroke(INK, 0.04 * r))
        crown = smooth_path([(-0.55 * r, -0.76 * r), (-0.58 * r, -1.12 * r), (-0.22 * r, -1.26 * r),
                             (0.0, -1.16 * r), (0.24 * r, -1.27 * r), (0.58 * r, -1.12 * r), (0.55 * r, -0.76 * r)], close=True)
        c.drawPath(crown, lin_grad((0, -1.27 * r), (0, -0.76 * r), [mix(col, rgb("#ffffff"), 0.15), col]))
        c.drawRect(skia.Rect.MakeLTRB(-0.56 * r, -0.92 * r, 0.56 * r, -0.79 * r), fill(ribbon))
        c.drawPath(crown, stroke(INK, 0.04 * r))
    elif kind in ("brodie", "m1917"):
        col = rgb(o.get("color", "#6b6a45" if kind == "brodie" else "#5d6040"))
        brim = skia.Rect.MakeLTRB(-1.02 * r, -0.86 * r, 1.02 * r, -0.60 * r)
        dome = skia.Path()
        dome.addArc(skia.Rect.MakeLTRB(-0.62 * r, -1.22 * r, 0.62 * r, -0.30 * r), 180, 180)
        dome.close()
        c.drawOval(brim, fill(mix(col, rgb("#000000"), 0.12)))
        c.drawPath(dome, lin_grad((-0.6 * r, -1.2 * r), (0.6 * r, -0.7 * r), [mix(col, rgb("#ffffff"), 0.22), col]))
        c.drawPath(dome, stroke(INK, 0.045 * r))
        c.drawOval(brim, stroke(INK, 0.045 * r))
        c.drawLine(-0.72 * r, -0.66 * r, -0.62 * r, 0.10 * r, stroke(rgb("#4a3a22"), 0.05 * r))   # chin strap hint
    elif kind == "stahlhelm":         # WW2 German steel helmet (plain, no decals)
        col = rgb(o.get("color", "#5b6152"))
        shell = smooth_path([(-0.92 * r, -0.50 * r), (-0.86 * r, -0.86 * r), (-0.55 * r, -1.22 * r), (0.0, -1.32 * r),
                             (0.55 * r, -1.22 * r), (0.86 * r, -0.86 * r), (0.98 * r, -0.62 * r), (1.04 * r, -0.50 * r),
                             (0.70 * r, -0.62 * r), (-0.60 * r, -0.62 * r)], close=True)
        c.drawPath(shell, lin_grad((-0.8 * r, -1.3 * r), (0.8 * r, -0.5 * r), [mix(col, rgb("#ffffff"), 0.25), col, mix(col, rgb("#000000"), 0.2)]))
        c.drawPath(shell, stroke(INK, 0.05 * r))
        c.drawLine(-0.86 * r, -0.74 * r, 0.92 * r, -0.70 * r, stroke(mix(col, rgb("#000000"), 0.35), 0.035 * r))
        c.drawLine(-0.80 * r, -0.62 * r, -0.70 * r, 0.12 * r, stroke(rgb("#3a3324"), 0.05 * r))
    elif kind == "m1":                # WW2 US M1 steel helmet
        col = rgb(o.get("color", "#5e6440"))
        dome = skia.Path()
        dome.addArc(skia.Rect.MakeLTRB(-0.82 * r, -1.34 * r, 0.82 * r, -0.20 * r), 180, 180)
        dome.lineTo(0.86 * r, -0.70 * r); dome.lineTo(-0.86 * r, -0.70 * r); dome.close()
        c.drawPath(dome, lin_grad((-0.8 * r, -1.3 * r), (0.8 * r, -0.7 * r), [mix(col, rgb("#ffffff"), 0.22), col]))
        c.drawPath(dome, stroke(INK, 0.05 * r))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-0.96 * r, -0.78 * r, 0.96 * r, -0.64 * r), 0.07 * r, 0.07 * r), fill(mix(col, rgb("#000000"), 0.2)))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-0.96 * r, -0.78 * r, 0.96 * r, -0.64 * r), 0.07 * r, 0.07 * r), stroke(INK, 0.04 * r))
        for i in range(7):                     # netting
            xx = -0.6 * r + i * 0.2 * r
            c.drawLine(xx, -1.18 * r + abs(xx) * 0.35, xx + 0.12 * r, -0.80 * r, stroke(with_alpha(rgb("#2f321f"), 0.6), 0.025 * r))
    elif kind == "sidecap":           # British field-service side cap (Home Guard)
        col = rgb(o.get("color", "#6e6a3e"))
        cap = smooth_path([(-0.70 * r, -0.70 * r), (-0.62 * r, -0.96 * r), (-0.10 * r, -1.10 * r),
                           (0.55 * r, -1.02 * r), (0.72 * r, -0.70 * r)], close=True)
        c.drawPath(cap, lin_grad((0, -1.1 * r), (0, -0.7 * r), [mix(col, rgb("#ffffff"), 0.18), col]))
        c.drawPath(cap, stroke(INK, 0.045 * r))
        c.drawLine(-0.64 * r, -0.80 * r, 0.68 * r, -0.80 * r, stroke(mix(col, rgb("#000000"), 0.35), 0.03 * r))
        c.drawCircle(0.36 * r, -0.88 * r, 0.07 * r, fill(rgb("#c9a548"))); c.drawCircle(0.36 * r, -0.88 * r, 0.07 * r, stroke(INK, 0.02 * r))
    elif kind == "gandhi":            # white cotton side cap (worn by many in India's freedom movement)
        col = rgb(o.get("color", "#f7f5ee"))
        cap = smooth_path([(-0.66 * r, -0.70 * r), (-0.58 * r, -0.98 * r), (0.0, -1.06 * r),
                           (0.60 * r, -0.98 * r), (0.68 * r, -0.70 * r)], close=True)
        c.drawPath(cap, lin_grad((0, -1.06 * r), (0, -0.70 * r), [rgb("#ffffff"), mix(col, rgb("#c9c3b3"), 0.35)]))
        c.drawPath(cap, stroke(INK, 0.045 * r))
        c.drawLine(-0.6 * r, -0.80 * r, 0.62 * r, -0.80 * r, stroke(mix(col, rgb("#8f8a7c"), 0.6), 0.03 * r))
    elif kind == "kepi":              # French-style kepi
        crown = rgb(o.get("crown", "#1f2c55")); band = rgb(o.get("band", "#c8102e"))
        body = path_from([(-0.62 * r, -0.70 * r), (-0.52 * r, -1.25 * r), (0.52 * r, -1.25 * r), (0.62 * r, -0.70 * r)])
        c.drawPath(body, fill(band)); c.drawPath(body, stroke(INK, 0.045 * r))
        c.drawRect(skia.Rect.MakeLTRB(-0.55 * r, -1.25 * r, 0.55 * r, -0.98 * r), fill(crown))
        visor = smooth_path([(0.10 * r, -0.72 * r), (0.62 * r, -0.72 * r), (0.98 * r, -0.62 * r), (0.40 * r, -0.60 * r)], close=True)
        c.drawPath(visor, fill(rgb("#0e0e12")))
    elif kind == "flatcap":
        col = rgb(o.get("color", "#6d6658"))
        cap = smooth_path([(-0.72 * r, -0.70 * r), (-0.66 * r, -1.00 * r), (0.10 * r, -1.12 * r),
                           (0.80 * r, -0.92 * r), (1.00 * r, -0.70 * r), (0.40 * r, -0.66 * r)], close=True)
        c.drawPath(cap, lin_grad((0, -1.1 * r), (0, -0.66 * r), [mix(col, rgb("#ffffff"), 0.15), col]))
        c.drawPath(cap, stroke(INK, 0.04 * r))
        c.drawLine(0.25 * r, -0.74 * r, 0.95 * r, -0.72 * r, stroke(mix(col, rgb("#000000"), 0.35), 0.035 * r))
    elif kind == "beret":
        col = rgb(o.get("color", "#3d3248"))
        p = smooth_path([(-0.78 * r, -0.72 * r), (-0.70 * r, -1.02 * r), (0.10 * r, -1.14 * r), (0.85 * r, -0.95 * r), (0.70 * r, -0.70 * r)])
        c.drawPath(p, fill(col)); c.drawPath(p, stroke(INK, 0.04 * r))
    elif kind == "helmet":            # modern combat helmet with goggles
        col = rgb(o.get("color", "#7d7154"))
        dome = skia.Path()
        dome.addArc(skia.Rect.MakeLTRB(-0.86 * r, -1.30 * r, 0.86 * r, -0.10 * r), 180, 180)
        dome.lineTo(0.86 * r, -0.62 * r); dome.lineTo(-0.86 * r, -0.62 * r); dome.close()
        c.drawPath(dome, lin_grad((-0.8 * r, -1.3 * r), (0.8 * r, -0.6 * r), [mix(col, rgb("#ffffff"), 0.22), col]))
        c.drawPath(dome, stroke(INK, 0.05 * r))
        c.drawRect(skia.Rect.MakeLTRB(-0.88 * r, -0.80 * r, 0.88 * r, -0.66 * r), fill(mix(col, rgb("#000000"), 0.25)))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-0.20 * r, -1.30 * r, 0.20 * r, -1.10 * r), 0.05 * r, 0.05 * r), fill(rgb("#2a2a2e")))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-0.62 * r, -1.08 * r, 0.62 * r, -0.86 * r), 0.1 * r, 0.1 * r), fill(rgb("#1d2b33")))
        for gx in (-0.31, 0.31):
            c.drawOval(skia.Rect.MakeXYWH((gx - 0.2) * r, -1.08 * r, 0.4 * r, 0.22 * r), fill(rgb("#6fb3d2")))
            c.drawOval(skia.Rect.MakeXYWH((gx - 0.2) * r, -1.08 * r, 0.4 * r, 0.22 * r), stroke(INK, 0.04 * r))
    elif kind == "tie":               # suit collar + necktie (civilian politicians)
        col = rgb(o.get("color", "#8b1e2d"))
        suit = rgb(o.get("suit", "#20242c"))
        lap = skia.Path()
        lap.moveTo(-0.62 * r, 0.62 * r); lap.lineTo(0, 0.98 * r); lap.lineTo(0.62 * r, 0.62 * r)
        lap.quadTo(0.4 * r, 0.95 * r, 0, 1.0 * r); lap.quadTo(-0.4 * r, 0.95 * r, -0.62 * r, 0.62 * r); lap.close()
        c.drawPath(lap, fill(suit)); c.drawPath(lap, stroke(INK, 0.03 * r))
        col_l = path_from([(-0.30 * r, 0.70 * r), (0, 0.80 * r), (-0.08 * r, 0.92 * r)])
        col_r = path_from([(0.30 * r, 0.70 * r), (0, 0.80 * r), (0.08 * r, 0.92 * r)])
        for cp in (col_l, col_r):
            c.drawPath(cp, fill(rgb("#ffffff"))); c.drawPath(cp, stroke(INK, 0.025 * r))
        tie = path_from([(-0.07 * r, 0.80 * r), (0.07 * r, 0.80 * r), (0.11 * r, 1.08 * r), (0, 1.18 * r), (-0.11 * r, 1.08 * r)])
        c.drawPath(tie, fill(col)); c.drawPath(tie, stroke(INK, 0.03 * r))
    elif kind == "beanie":
        col = rgb(o.get("color", "#1f3a5f"))
        cap = skia.Path(); cap.addArc(skia.Rect.MakeLTRB(-0.80 * r, -1.30 * r, 0.80 * r, -0.30 * r), 180, 180); cap.close()
        c.drawPath(cap, lin_grad((0, -1.3 * r), (0, -0.8 * r), [mix(col, rgb("#ffffff"), 0.15), col]))
        for i in range(9):
            c.drawLine(-0.7 * r + i * 0.175 * r, -1.15 * r, -0.72 * r + i * 0.175 * r, -0.82 * r, stroke(with_alpha(INK, 0.25), 0.03 * r))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-0.84 * r, -0.86 * r, 0.84 * r, -0.62 * r), 0.1 * r, 0.1 * r), fill(mix(col, rgb("#000000"), 0.2)))
        c.drawPath(cap, stroke(INK, 0.04 * r))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-0.84 * r, -0.86 * r, 0.84 * r, -0.62 * r), 0.1 * r, 0.1 * r), stroke(INK, 0.04 * r))
        c.drawCircle(0, -1.36 * r, 0.12 * r, fill(rgb(o.get("pom", "#c0392b")))); c.drawCircle(0, -1.36 * r, 0.12 * r, stroke(INK, 0.03 * r))
    elif kind == "tophat":
        col = rgb(o.get("color", "#1a1a1e"))
        c.drawOval(skia.Rect.MakeLTRB(-0.86 * r, -0.84 * r, 0.86 * r, -0.60 * r), fill(col))
        tube = path_from([(-0.50 * r, -0.74 * r), (-0.56 * r, -1.62 * r), (0.56 * r, -1.62 * r), (0.50 * r, -0.74 * r)])
        c.drawPath(tube, lin_grad((-0.5 * r, 0), (0.5 * r, 0), [rgb("#3a3a44"), col, rgb("#2a2a30")]))
        c.drawRect(skia.Rect.MakeLTRB(-0.52 * r, -0.98 * r, 0.52 * r, -0.84 * r), fill(rgb(o.get("band", "#5a3a22"))))
        c.drawPath(tube, stroke(INK, 0.04 * r))
        c.drawOval(skia.Rect.MakeLTRB(-0.56 * r, -1.70 * r, 0.56 * r, -1.54 * r), fill(rgb("#2a2a32")))
        c.drawOval(skia.Rect.MakeLTRB(-0.56 * r, -1.70 * r, 0.56 * r, -1.54 * r), stroke(INK, 0.04 * r))
        c.drawOval(skia.Rect.MakeLTRB(-0.86 * r, -0.84 * r, 0.86 * r, -0.60 * r), stroke(INK, 0.04 * r))
    elif kind == "frontier":           # wide-brim frontier hat, optional tin star
        col = rgb(o.get("color", "#6b4a2b"))
        brim = smooth_path([(-1.10 * r, -0.66 * r), (-0.70 * r, -0.78 * r), (0.70 * r, -0.78 * r), (1.12 * r, -0.64 * r),
                            (0.70 * r, -0.56 * r), (-0.70 * r, -0.56 * r)], close=True)
        c.drawPath(brim, fill(mix(col, rgb("#000000"), 0.15))); c.drawPath(brim, stroke(INK, 0.045 * r))
        crown = smooth_path([(-0.56 * r, -0.72 * r), (-0.54 * r, -1.20 * r), (-0.20 * r, -1.30 * r), (0.0, -1.20 * r),
                             (0.22 * r, -1.30 * r), (0.56 * r, -1.20 * r), (0.56 * r, -0.72 * r)], close=True)
        c.drawPath(crown, lin_grad((0, -1.3 * r), (0, -0.72 * r), [mix(col, rgb("#ffffff"), 0.18), col]))
        c.drawRect(skia.Rect.MakeLTRB(-0.56 * r, -0.90 * r, 0.56 * r, -0.78 * r), fill(rgb(o.get("band", "#2a1d12"))))
        c.drawPath(crown, stroke(INK, 0.045 * r))
        if o.get("star"):
            c.drawPath(star_path(0.18 * r, -1.02 * r, 0.16 * r, 0.07 * r), fill(rgb("#d9dde2")))
            c.drawPath(star_path(0.18 * r, -1.02 * r, 0.16 * r, 0.07 * r), stroke(INK, 0.025 * r))
    elif kind == "straw":
        col = rgb(o.get("color", "#e3c27a"))
        brim = skia.Rect.MakeLTRB(-1.0 * r, -0.80 * r, 1.0 * r, -0.58 * r)
        c.drawOval(brim, fill(col)); c.drawOval(brim, stroke(INK, 0.04 * r))
        dome = skia.Path(); dome.addArc(skia.Rect.MakeLTRB(-0.55 * r, -1.20 * r, 0.55 * r, -0.40 * r), 180, 180); dome.close()
        c.drawPath(dome, fill(mix(col, rgb("#000000"), 0.08))); c.drawPath(dome, stroke(INK, 0.04 * r))
        c.drawRect(skia.Rect.MakeLTRB(-0.55 * r, -0.86 * r, 0.55 * r, -0.76 * r), fill(rgb(o.get("band", "#b8443c"))))
        for i in range(6):
            c.drawLine(-0.9 * r + i * 0.36 * r, -0.70 * r, -0.8 * r + i * 0.36 * r, -0.66 * r, stroke(with_alpha(INK, 0.4), 0.02 * r))
    elif kind == "bicorne":            # fore-and-aft cocked hat (1850s admirals / generals), gold lace, cockade
        col = rgb(o.get("color", "#15161c"))
        lace = rgb(o.get("lace", "#e3b23c"))
        body = skia.Path()
        body.moveTo(-1.02 * r, -0.70 * r)
        body.cubicTo(-0.80 * r, -1.10 * r, -0.40 * r, -1.40 * r, 0.0, -1.42 * r)
        body.cubicTo(0.40 * r, -1.40 * r, 0.80 * r, -1.10 * r, 1.02 * r, -0.70 * r)
        body.quadTo(0.0, -0.82 * r, -1.02 * r, -0.70 * r)
        body.close()
        c.drawPath(body, lin_grad((0, -1.42 * r), (0, -0.7 * r), [mix(col, rgb("#ffffff"), 0.18), col]))
        edge = skia.Path()
        edge.moveTo(-1.02 * r, -0.70 * r)
        edge.cubicTo(-0.80 * r, -1.10 * r, -0.40 * r, -1.40 * r, 0.0, -1.42 * r)
        edge.cubicTo(0.40 * r, -1.40 * r, 0.80 * r, -1.10 * r, 1.02 * r, -0.70 * r)
        c.drawPath(edge, stroke(lace, 0.07 * r))
        c.drawPath(body, stroke(INK, 0.045 * r))
        c.drawLine(0.18 * r, -1.30 * r, 0.30 * r, -0.86 * r, stroke(lace, 0.06 * r))
        c.drawCircle(0.24 * r, -1.06 * r, 0.12 * r, fill(rgb(o.get("cockade", "#1a1a20"))))
        c.drawCircle(0.24 * r, -1.06 * r, 0.12 * r, stroke(lace, 0.03 * r))
        if o.get("plume"):
            pl = smooth_path([(0.0, -1.40 * r), (-0.30 * r, -1.62 * r), (0.10 * r, -1.72 * r), (0.38 * r, -1.52 * r)], close=True)
            c.drawPath(pl, fill(rgb(o.get("plume_col", "#f4f1ea")))); c.drawPath(pl, stroke(INK, 0.03 * r))
    elif kind == "ranger":             # park ranger's flat-brim campaign hat (pinched "Montana peak")
        col = rgb(o.get("color", "#8a6f45"))
        brim = skia.Rect.MakeLTRB(-1.12 * r, -0.78 * r, 1.12 * r, -0.56 * r)
        c.drawOval(brim, fill(mix(col, rgb("#000000"), 0.12))); c.drawOval(brim, stroke(INK, 0.045 * r))
        crown = path_from([(-0.52 * r, -0.70 * r), (-0.34 * r, -1.32 * r), (0.0, -1.48 * r), (0.34 * r, -1.32 * r), (0.52 * r, -0.70 * r)])
        c.drawPath(crown, lin_grad((0, -1.48 * r), (0, -0.7 * r), [mix(col, rgb("#ffffff"), 0.2), col]))
        c.drawPath(crown, stroke(INK, 0.045 * r))
        for dx in (-0.17, 0.17):
            c.drawLine(dx * r, -1.36 * r, dx * 1.7 * r, -0.86 * r, stroke(with_alpha(INK, 0.45), 0.03 * r))
        c.drawRect(skia.Rect.MakeLTRB(-0.53 * r, -0.86 * r, 0.53 * r, -0.74 * r), fill(rgb(o.get("band", "#3b2a18"))))
    elif kind == "coonskin":
        col = rgb("#7a5634")
        cap = skia.Path(); cap.addArc(skia.Rect.MakeLTRB(-0.72 * r, -1.30 * r, 0.72 * r, -0.30 * r), 180, 180); cap.close()
        c.drawPath(cap, fill(col)); c.drawPath(cap, stroke(INK, 0.04 * r))
        for i in range(8):
            c.drawLine(-0.6 * r + i * 0.17 * r, -1.1 * r, -0.62 * r + i * 0.17 * r, -0.86 * r, stroke(with_alpha(rgb("#3a2614"), 0.6), 0.02 * r))
        tail = skia.Path(); tail.moveTo(-0.6 * r, -0.86 * r); tail.cubicTo(-1.0 * r, -0.7 * r, -1.0 * r, -0.2 * r, -0.78 * r, 0.0)
        c.drawPath(tail, stroke(col, 0.18 * r)); c.drawPath(tail, stroke(with_alpha(INK, 0.6), 0.02 * r))
        for k in range(3):
            u = 0.3 + k * 0.25
            c.drawCircle(-0.6 * r - 0.38 * r * u, -0.86 * r + 0.86 * r * u * u, 0.09 * r, fill(rgb("#2a1d12")))
    elif kind == "souwester":          # fisherman's oilskin rain hat
        col = rgb(o.get("color", "#e9b824"))
        brim = smooth_path([(-1.00 * r, -0.50 * r), (-0.70 * r, -0.74 * r), (0.70 * r, -0.74 * r), (1.02 * r, -0.48 * r),
                            (0.75 * r, -0.40 * r), (-0.75 * r, -0.40 * r)], close=True)
        c.drawPath(brim, fill(mix(col, rgb("#000000"), 0.12))); c.drawPath(brim, stroke(INK, 0.045 * r))
        dome = skia.Path(); dome.addArc(skia.Rect.MakeLTRB(-0.62 * r, -1.22 * r, 0.62 * r, -0.30 * r), 180, 180); dome.close()
        c.drawPath(dome, lin_grad((-0.6 * r, -1.2 * r), (0.6 * r, -0.7 * r), [mix(col, rgb("#ffffff"), 0.3), col]))
        c.drawPath(dome, stroke(INK, 0.045 * r))
        c.drawLine(-0.55 * r, -0.86 * r, 0.55 * r, -0.86 * r, stroke(mix(col, rgb("#000000"), 0.25), 0.03 * r))
    elif kind == "sailor":             # Russian sailor's peakless cap with ribbons
        top = rgb(o.get("top", "#f4f4f0")); band = rgb(o.get("band", "#16161a"))
        for sgn in (-1, 1):
            rib = path_from([(-0.50 * r, -0.74 * r), (-0.62 * r + sgn * 0.04 * r, -0.10 * r), (-0.52 * r + sgn * 0.04 * r, -0.12 * r), (-0.42 * r, -0.74 * r)])
            c.drawPath(rib, fill(band)); c.drawPath(rib, stroke(INK, 0.025 * r))
        c.drawOval(skia.Rect.MakeLTRB(-0.80 * r, -1.10 * r, 0.80 * r, -0.80 * r), fill(top))
        c.drawOval(skia.Rect.MakeLTRB(-0.80 * r, -1.10 * r, 0.80 * r, -0.80 * r), stroke(INK, 0.04 * r))
        c.drawRect(skia.Rect.MakeLTRB(-0.62 * r, -0.92 * r, 0.62 * r, -0.70 * r), fill(band))
        c.drawRect(skia.Rect.MakeLTRB(-0.62 * r, -0.92 * r, 0.62 * r, -0.70 * r), stroke(INK, 0.035 * r))
        for i in range(4):
            c.drawCircle(-0.30 * r + i * 0.2 * r, -0.81 * r, 0.025 * r, fill(rgb("#d9b14a")))
    elif kind == "bandage":            # head bandage (wounded)
        c.save()
        clip = skia.Path(); clip.addCircle(0, 0, r * 0.99)
        c.clipPath(clip, doAntiAlias=True)
        band = skia.Path()
        band.moveTo(-r, -0.78 * r); band.quadTo(0, -0.92 * r, r, -0.70 * r); band.lineTo(r, -0.44 * r)
        band.quadTo(0, -0.64 * r, -r, -0.50 * r); band.close()
        c.drawPath(band, fill(rgb("#f6f3ea"))); c.drawPath(band, stroke(INK, 0.035 * r))
        for i in range(5):
            xx = -0.8 * r + i * 0.4 * r
            c.drawLine(xx, -0.80 * r, xx + 0.12 * r, -0.50 * r, stroke(rgb("#d8d2c2"), 0.02 * r))
        c.drawCircle(-0.45 * r, -0.66 * r, 0.06 * r, fill(rgb("#c9403a")))
        c.restore()
        c.drawLine(0.80 * r, -0.62 * r, 1.05 * r, -0.50 * r, stroke(rgb("#f6f3ea"), 0.08 * r))
        c.drawLine(0.80 * r, -0.60 * r, 1.00 * r, -0.36 * r, stroke(rgb("#f6f3ea"), 0.08 * r))
    elif kind == "kerchief":
        col = rgb(o.get("color", "#b8443c"))
        p = smooth_path([(-0.86 * r, -0.40 * r), (-0.70 * r, -0.98 * r), (0.0, -1.10 * r), (0.70 * r, -0.98 * r), (0.86 * r, -0.40 * r), (0.0, -0.70 * r)])
        c.drawPath(p, fill(col)); c.drawPath(p, stroke(INK, 0.04 * r))
        for i in range(5):
            c.drawCircle(-0.4 * r + i * 0.2 * r, -0.86 * r, 0.04 * r, fill(rgb("#f4e8d0")))


# ------------------------------------------------------------------ gloves
def draw_glove(c, x, y, r, shape, rot, facing):
    s = r * 0.24
    c.save()
    c.translate(x, y)
    c.rotate(math.degrees(rot))
    sh = fill(GLOVE)
    ol = stroke(INK, s * 0.22)
    if shape == "fist":
        c.drawCircle(0, 0, s, sh)
        c.drawCircle(0, 0, s, ol)
        for i in range(3):
            c.drawLine(s * 0.25, -s * 0.55 + i * s * 0.45, s * 0.85, -s * 0.5 + i * s * 0.45, stroke(GLOVE_SH, s * 0.16))
    elif shape == "point":
        c.drawCircle(0, 0, s * 0.95, sh)
        finger = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(s * 0.3, -s * 0.32, s * 1.75, s * 0.18), s * 0.25, s * 0.25)
        c.drawRRect(finger, sh); c.drawRRect(finger, ol)
        c.drawCircle(0, 0, s * 0.95, sh); c.drawCircle(0, 0, s * 0.95, ol)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(s * 0.4, -s * 0.30, s * 1.73, s * 0.16), s * 0.22, s * 0.22), sh)
    elif shape == "flat":
        p = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-s * 0.9, -s * 0.55, s * 1.5, s * 0.55), s * 0.5, s * 0.5)
        c.drawRRect(p, sh); c.drawRRect(p, ol)
    else:  # open palm with fingers
        for i, a in enumerate([-0.75, -0.25, 0.25, 0.7]):
            fx, fy = math.cos(a) * s * 1.05, math.sin(a) * s * 1.05
            c.drawCircle(fx, fy, s * 0.38, sh); c.drawCircle(fx, fy, s * 0.38, ol)
        c.drawCircle(-s * 0.2, s * 0.95, s * 0.36, sh); c.drawCircle(-s * 0.2, s * 0.95, s * 0.36, ol)
        c.drawCircle(0, 0, s * 0.95, sh)
        c.drawCircle(0, 0, s * 0.95, ol)
        c.drawCircle(0, 0, s * 0.80, sh)
    # cuff
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-s * 1.45, -s * 0.62, -s * 0.85, s * 0.62), s * 0.2, s * 0.2), fill(GLOVE_SH))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-s * 1.45, -s * 0.62, -s * 0.85, s * 0.62), s * 0.2, s * 0.2), ol)
    c.restore()


# ------------------------------------------------------------------ held props (drawn in hand-local coords)
def draw_held(c, kind, s, t):
    """s = glove scale unit (~0.24 r)."""
    k = s
    if kind == "rifle":
        c.save(); c.rotate(-35)
        stock = path_from([(-4.2 * k, -0.3 * k), (-2.2 * k, -0.45 * k), (-2.0 * k, 0.55 * k), (-4.0 * k, 0.75 * k)])
        c.drawPath(stock, fill(rgb("#7a4b26"))); c.drawPath(stock, stroke(INK, 0.15 * k))
        body = skia.Rect.MakeLTRB(-2.2 * k, -0.35 * k, 2.6 * k, 0.25 * k)
        c.drawRect(body, fill(rgb("#8a5a2e"))); c.drawRect(body, stroke(INK, 0.15 * k))
        c.drawRect(skia.Rect.MakeLTRB(2.4 * k, -0.22 * k, 5.6 * k, 0.02 * k), fill(rgb("#3b3d42")))
        c.drawRect(skia.Rect.MakeLTRB(2.4 * k, -0.22 * k, 5.6 * k, 0.02 * k), stroke(INK, 0.12 * k))
        c.restore()
    elif kind in ("papers", "scroll", "letter"):
        c.save(); c.rotate(-10)
        for i in range(3 if kind == "papers" else 1):
            rr = skia.Rect.MakeXYWH(-0.4 * k + i * 0.15 * k, -2.0 * k - i * 0.1 * k, 2.2 * k, 2.8 * k)
            c.drawRect(rr, fill(rgb("#f6f0de"))); c.drawRect(rr, stroke(INK, 0.12 * k))
        for j in range(5):
            c.drawLine(0.0, -1.6 * k + j * 0.45 * k, 1.6 * k, -1.6 * k + j * 0.45 * k, stroke(rgb("#9a9180"), 0.1 * k))
        if kind == "letter":
            c.drawCircle(0.9 * k, 0.3 * k, 0.38 * k, fill(rgb("#b3202a")))
        c.restore()
    elif kind == "cigar":
        c.save(); c.rotate(-20)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-0.3 * k, -0.28 * k, 2.6 * k, 0.56 * k), 0.26 * k, 0.26 * k), fill(rgb("#6b3f1f")))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-0.3 * k, -0.28 * k, 2.6 * k, 0.56 * k), 0.26 * k, 0.26 * k), stroke(INK, 0.12 * k))
        c.drawRect(skia.Rect.MakeXYWH(0.5 * k, -0.29 * k, 0.4 * k, 0.58 * k), fill(rgb("#c9a548")))
        c.drawCircle(2.3 * k, 0, 0.24 * k, fill(rgb("#ff7a2a")))
        for i in range(3):
            ph = (t * 0.6 + i / 3) % 1
            c.drawCircle(2.5 * k + ph * 0.8 * k, -0.5 * k - ph * 3.0 * k, (0.25 + 0.5 * ph) * k, fill(with_alpha(rgb("#d8d8dc"), 0.5 * (1 - ph))))
        c.restore()
    elif kind == "broom":
        c.save(); c.rotate(-60)
        c.drawRect(skia.Rect.MakeLTRB(-5.0 * k, -0.14 * k, 3.0 * k, 0.14 * k), fill(rgb("#a7773f"))); c.drawRect(skia.Rect.MakeLTRB(-5.0 * k, -0.14 * k, 3.0 * k, 0.14 * k), stroke(INK, 0.1 * k))
        head = path_from([(-5.0 * k, -0.4 * k), (-5.0 * k, 0.4 * k), (-6.6 * k, 1.1 * k), (-6.6 * k, -1.1 * k)])
        c.drawPath(head, fill(rgb("#d8b25c"))); c.drawPath(head, stroke(INK, 0.12 * k))
        c.restore()
    elif kind == "binoculars":
        for dx in (-0.55 * k, 0.55 * k):
            tube = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(dx - 0.5 * k, -0.6 * k, 1.0 * k, 1.9 * k), 0.3 * k, 0.3 * k)
            c.drawRRect(tube, fill(rgb("#2a2a30"))); c.drawRRect(tube, stroke(INK, 0.12 * k))
            c.drawCircle(dx, 1.35 * k, 0.45 * k, fill(rgb("#7fb4d6")))
    elif kind == "cup":
        cup = path_from([(-0.8 * k, -0.9 * k), (0.8 * k, -0.9 * k), (0.6 * k, 0.8 * k), (-0.6 * k, 0.8 * k)])
        c.drawPath(cup, fill(rgb("#f4f1ea"))); c.drawPath(cup, stroke(INK, 0.14 * k))
        c.drawCircle(1.0 * k, -0.1 * k, 0.4 * k, stroke(INK, 0.16 * k))
        for i in range(2):
            ph = (t * 1.3 + i * 0.5) % 1.0
            sp = smooth_path([(-0.3 * k + i * 0.5 * k, -1.1 * k), (-0.6 * k + i * 0.5 * k, -1.7 * k - ph * k), (-0.2 * k + i * 0.5 * k, -2.4 * k - ph * k)], close=False)
            c.drawPath(sp, stroke(with_alpha(rgb("#ffffff"), 0.7 * (1 - ph)), 0.14 * k))
    elif kind == "match":
        c.drawLine(0, 0, 1.6 * k, -1.2 * k, stroke(rgb("#d9b77c"), 0.18 * k))
        fl = 0.6 + 0.2 * math.sin(t * 40)
        c.drawCircle(1.7 * k, -1.35 * k, 0.32 * k * fl, fill(rgb("#ffb21c")))
        c.drawCircle(1.7 * k, -1.35 * k, 0.16 * k * fl, fill(rgb("#fff3a0")))
    elif kind == "plank":
        c.save(); c.rotate(-4)
        pr = skia.Rect.MakeLTRB(-7 * k, -0.9 * k, 6 * k, 0.5 * k)
        c.drawRect(pr, fill(rgb("#c49a5c"))); c.drawRect(pr, stroke(INK, 0.16 * k))
        for j in range(4):
            c.drawLine(-6 * k + j * 3.2 * k, -0.6 * k, -4.5 * k + j * 3.2 * k, -0.6 * k, stroke(rgb("#9c7442"), 0.12 * k))
        c.restore()
    elif kind == "phone":
        hs = skia.Path()
        hs.moveTo(-0.6 * k, -2.0 * k); hs.quadTo(-1.4 * k, -1.6 * k, -1.2 * k, -0.9 * k); hs.lineTo(-0.4 * k, 1.0 * k)
        hs.quadTo(0.0, 1.8 * k, 0.8 * k, 1.6 * k); hs.lineTo(0.6 * k, 0.9 * k); hs.quadTo(0.0, 0.8 * k, -0.2 * k, 0.0)
        hs.quadTo(-0.4 * k, -0.9 * k, 0.0, -1.3 * k); hs.close()
        c.drawPath(hs, fill(rgb("#2b2b33"))); c.drawPath(hs, stroke(INK, 0.15 * k))
        cord = skia.Path(); cord.moveTo(0.6 * k, 1.5 * k)
        for i in range(10):
            cord.lineTo(0.8 * k + (0.3 * k if i % 2 else -0.1 * k), 1.8 * k + i * 0.35 * k)
        c.drawPath(cord, stroke(rgb("#2b2b33"), 0.12 * k))
    elif kind == "walkie":
        c.drawRRect(rrect(-0.6 * k, -1.6 * k, 1.2 * k, 2.6 * k, 0.3 * k), fill(rgb("#2d3436")))
        c.drawRRect(rrect(-0.6 * k, -1.6 * k, 1.2 * k, 2.6 * k, 0.3 * k), stroke(INK, 0.14 * k))
        c.drawLine(0.3 * k, -1.6 * k, 0.3 * k, -3.0 * k, stroke(rgb("#2d3436"), 0.25 * k))
        c.drawCircle(0, -0.8 * k, 0.3 * k, fill(rgb("#59c36a")))
    elif kind == "flag_ma":
        c.drawLine(0, 0.6 * k, 0, -4.2 * k, stroke(rgb("#6b4a2b"), 0.22 * k))
        wv = [(x * k, -4.2 * k + 0.25 * k * math.sin(t * 8 + x)) for x in range(0, 4)]
        fp = path_from(wv + [(x, y + 2.2 * k) for x, y in reversed(wv)])
        c.drawPath(fp, fill(rgb("#C1272D"))); c.drawPath(fp, stroke(INK, 0.1 * k))
        c.drawPath(star_path(1.5 * k, -3.1 * k, 0.6 * k, 0.24 * k), stroke(rgb("#006233"), 0.12 * k))
    elif kind == "whiteflag":
        c.drawLine(0, 1.0 * k, 0, -5.2 * k, stroke(rgb("#8a643c"), 0.24 * k))
        wv = [(x * 0.9 * k, -5.2 * k + 0.25 * k * math.sin(t * 7 + x)) for x in range(0, 5)]
        fp = path_from(wv + [(x, y + 2.4 * k) for x, y in reversed(wv)])
        c.drawPath(fp, fill(rgb("#fbfbf7"))); c.drawPath(fp, stroke(INK, 0.12 * k))
    elif kind == "moneybag":
        bag = skia.Path()
        bag.moveTo(-0.5 * k, -1.6 * k); bag.lineTo(0.5 * k, -1.6 * k); bag.lineTo(0.3 * k, -1.2 * k)
        bag.cubicTo(1.9 * k, -0.6 * k, 1.7 * k, 1.3 * k, 0, 1.3 * k); bag.cubicTo(-1.7 * k, 1.3 * k, -1.9 * k, -0.6 * k, -0.3 * k, -1.2 * k)
        bag.close()
        c.drawPath(bag, lin_grad((0, -1.6 * k), (0, 1.3 * k), [rgb("#d8b98a"), rgb("#a07a46")])); c.drawPath(bag, stroke(INK, 0.15 * k))
        c.drawLine(-0.4 * k, -1.25 * k, 0.4 * k, -1.25 * k, stroke(rgb("#6b4a2b"), 0.22 * k))
        draw_text(c, "£", 0, 0.75 * k, "cap", 1.5 * k, rgb("#5a3d1c"), "center")
    elif kind == "handcuffs":
        for dx in (-0.9 * k, 0.9 * k):
            c.drawCircle(dx, 0.6 * k, 0.75 * k, stroke(rgb("#9aa3ad"), 0.32 * k))
            c.drawCircle(dx, 0.6 * k, 0.75 * k, stroke(INK, 0.08 * k))
        sw = 0.3 * math.sin(t * 9)
        c.drawLine(-0.2 * k, 0.0 + sw, 0.2 * k, 0.0 - sw, stroke(rgb("#c3cad2"), 0.25 * k))
    elif kind == "telescope":
        c.save(); c.rotate(-20)
        for i, (x0, x1, w) in enumerate(((-3.2, -0.8, 0.55), (-0.9, 1.4, 0.68), (1.3, 3.4, 0.82))):
            rr = skia.Rect.MakeLTRB(x0 * k, -w * k, x1 * k, w * k)
            c.drawRect(rr, lin_grad((0, -w * k), (0, w * k), [rgb("#e9c46a"), rgb("#9c6f1f")]))
            c.drawRect(rr, stroke(INK, 0.12 * k))
        c.drawRect(skia.Rect.MakeLTRB(-0.6 * k, -0.72 * k, 0.4 * k, 0.72 * k), fill(rgb("#3a2414")))
        c.drawOval(skia.Rect.MakeLTRB(3.2 * k, -0.82 * k, 3.6 * k, 0.82 * k), fill(rgb("#9fd0ea")))
        c.restore()
    elif kind == "gavel":
        c.save(); c.rotate(-30 + 25 * max(0.0, math.sin(t * 6)) * 0)
        c.drawRect(skia.Rect.MakeLTRB(-0.25 * k, -0.5 * k, 0.25 * k, 3.6 * k), fill(rgb("#7a4b26")))
        c.drawRect(skia.Rect.MakeLTRB(-0.25 * k, -0.5 * k, 0.25 * k, 3.6 * k), stroke(INK, 0.12 * k))
        hd = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-1.5 * k, -1.6 * k, 1.5 * k, -0.4 * k), 0.3 * k, 0.3 * k)
        c.drawRRect(hd, lin_grad((0, -1.6 * k), (0, -0.4 * k), [rgb("#a26a36"), rgb("#5e3818")]))
        c.drawRRect(hd, stroke(INK, 0.14 * k))
        c.restore()
    elif kind == "potato":
        pp = smooth_path([(-1.0 * k, 0.1 * k), (-0.5 * k, -0.7 * k), (0.6 * k, -0.6 * k), (1.1 * k, 0.1 * k), (0.4 * k, 0.75 * k), (-0.6 * k, 0.6 * k)], close=True)
        c.drawPath(pp, lin_grad((0, -0.7 * k), (0, 0.75 * k), [rgb("#d9b47a"), rgb("#a77b45")])); c.drawPath(pp, stroke(INK, 0.12 * k))
        for i in range(4):
            c.drawCircle((-0.5 + i * 0.35) * k, (-0.1 + 0.25 * (i % 2)) * k, 0.07 * k, fill(rgb("#7a5530")))
    elif kind == "flag_usa_small":
        c.drawLine(0, 0.6 * k, 0, -4.4 * k, stroke(rgb("#6b4a2b"), 0.22 * k))
        for i in range(7):
            yy = -4.4 * k + i * 0.32 * k
            c.drawRect(skia.Rect.MakeXYWH(0, yy, 3.2 * k, 0.32 * k), fill(rgb("#B22234" if i % 2 == 0 else "#FFFFFF")))
        c.drawRect(skia.Rect.MakeXYWH(0, -4.4 * k, 1.4 * k, 1.28 * k), fill(rgb("#3C3B6E")))
        c.drawRect(skia.Rect.MakeXYWH(0, -4.4 * k, 3.2 * k, 2.24 * k), stroke(INK, 0.1 * k))
    elif kind == "pitchfork_free":
        pass
    elif kind == "flag_uk_small":
        c.drawLine(0, 0, 0, -4 * k, stroke(rgb("#6b4a2b"), 0.2 * k))
        c.drawRect(skia.Rect.MakeXYWH(0, -4 * k, 2.4 * k, 1.5 * k), fill(rgb("#012169")))


# ------------------------------------------------------------------ face
# Expression table.
#   eyes : tilt (upper-lid slant, + = angry V), up (upper-lid closure), low (lower lid), esc (eye size),
#          psc (pupil size), easym (front eye larger), eye ("open" | "arc" | "spiral")
#   brows: ang (+ = angry V), dy (+ = lower), basym (front brow raised), arch (curved up), bw (thickness)
#   mouth: smile (-1..1), mouth (shape), mmin (minimum openness), mw (width)
#   look : None | "side" | "down";  auto: effects switched on with the expression
_E = dict(tilt=0.0, up=0.0, low=0.0, esc=1.0, psc=1.0, easym=0.0, eye="open", ang=0.0, dy=0.0, basym=0.0, arch=0.0,
          bw=1.0, smile=0.15, mouth="std", mmin=0.0, mw=1.0, look=None, auto=())
EXPR = {
    "neutral": {},
    "happy": dict(low=0.42, eye="arc", ang=-0.08, dy=-0.06, arch=0.3, smile=0.9),
    "laugh": dict(eye="arc", ang=-0.15, dy=-0.10, arch=0.4, smile=1.0, mouth="D", mmin=0.55, mw=1.2),
    "angry": dict(tilt=0.34, esc=0.95, ang=0.55, dy=0.08, smile=-0.55, bw=1.15),
    "furious": dict(tilt=0.50, up=0.08, esc=0.92, psc=0.78, ang=0.85, dy=0.13, smile=-0.75, mouth="shout", mmin=0.42,
                    mw=1.35, bw=1.3, auto=("vein", "steam", "flush")),
    "shout": dict(tilt=0.30, psc=0.85, ang=0.60, dy=0.06, smile=-0.4, mouth="shout", mmin=0.30, mw=1.25, bw=1.2,
                  auto=("vein",)),
    "sad": dict(tilt=-0.30, psc=1.05, ang=-0.45, arch=0.1, smile=-0.7),
    "worried": dict(tilt=-0.22, esc=1.05, psc=0.9, ang=-0.50, dy=-0.06, smile=-0.45, mouth="wobble"),
    "scared": dict(tilt=-0.15, esc=1.18, psc=0.62, ang=-0.42, dy=-0.12, smile=-0.4, mmin=0.18),
    "panic": dict(tilt=-0.18, esc=1.32, psc=0.42, easym=0.08, ang=-0.65, dy=-0.17, smile=-0.5, mouth="panic",
                  mmin=0.22, mw=1.15, auto=("sweat", "gloom")),
    "surprised": dict(esc=1.22, psc=0.70, dy=-0.16, arch=0.3, smile=0.0, mouth="O", mmin=0.35),
    "shock": dict(esc=1.30, psc=0.55, dy=-0.20, arch=0.35, smile=0.0, mouth="O", mmin=0.40, auto=("gloom",)),
    "disbelief": dict(esc=1.02, psc=0.72, easym=0.22, ang=0.30, dy=0.02, basym=0.26, smile=-0.25, mouth="flat"),
    "smug": dict(tilt=0.06, up=0.40, low=0.12, esc=0.97, ang=0.10, dy=0.02, basym=0.14, smile=0.45, mouth="smirk"),
    "suspicious": dict(up=0.45, low=0.28, psc=0.9, ang=0.30, dy=0.07, basym=0.10, smile=-0.12, mouth="small", look="side"),
    "cry": dict(tilt=-0.35, esc=1.05, psc=1.1, ang=-0.62, arch=0.15, smile=-0.85, mouth="wobble", auto=("tears",)),
    "embarrassed": dict(tilt=-0.12, low=0.25, ang=-0.30, smile=0.2, mouth="wavy", look="down", auto=("blush",)),
    "solemn": dict(tilt=-0.10, up=0.32, ang=-0.25, dy=0.03, smile=-0.15, mouth="small", look="down"),
    "sick": dict(eye="spiral", ang=-0.3, smile=-0.5),
    "determined": dict(tilt=0.20, low=0.08, ang=0.38, dy=0.05, smile=0.0, bw=1.1),
    "defiant": dict(tilt=0.26, low=0.12, ang=0.48, dy=0.05, basym=0.06, smile=-0.25, mouth="small", bw=1.15),
    "proud": dict(low=0.25, esc=0.98, ang=-0.05, dy=-0.08, smile=0.7),
    "calm": dict(low=0.18, smile=0.3),
    "grit": dict(tilt=0.28, ang=0.50, dy=0.06, smile=-0.2, mouth="grimace", bw=1.2),
    "nervous": dict(tilt=-0.20, esc=1.08, psc=0.70, ang=-0.42, dy=-0.06, smile=0.1, mouth="grimace", auto=("sweat",)),
}
_NUM = ("tilt", "up", "low", "esc", "psc", "easym", "ang", "dy", "basym", "arch", "bw", "smile", "mmin", "mw")
LOUD = {"furious", "shout", "panic", "angry"}


def expr_params(name):
    p = dict(_E)
    p.update(EXPR.get(name, {}))
    return p


def blend_expr(prev, cur, u):
    """Expression parameters part-way from prev to cur (u 0..1); a small overshoot keeps it snappy."""
    b = expr_params(cur)
    if prev == cur or u >= 1:
        return b
    a = expr_params(prev)
    out = dict(b if u >= 0.5 else a)
    k = u + 0.12 * math.sin(u * math.pi)                 # overshoot on brows / lids
    for n in _NUM:
        out[n] = lerp(a[n], b[n], k if n in ("ang", "dy", "tilt", "basym") else u)
    out["auto"], out["look"] = b["auto"], b["look"]
    return out


def eye_shapes(expr):
    p = expr_params(expr)
    return (p["tilt"], p["low"], p["esc"], p["psc"])


def _brow(c, x_in, y_in, x_out, y_out, arch, r, bw):
    """Tapered brow: thick at the inner end, thin at the outer end, curved."""
    mx, my = (x_in + x_out) / 2, (y_in + y_out) / 2 - (0.015 + 0.06 * arch) * r
    top, bot = [], []
    n = 9
    for i in range(n + 1):
        u = i / n
        x = (1 - u) ** 2 * x_in + 2 * (1 - u) * u * mx + u * u * x_out
        y = (1 - u) ** 2 * y_in + 2 * (1 - u) * u * my + u * u * y_out
        dx = 2 * (1 - u) * (mx - x_in) + 2 * u * (x_out - mx)
        dy = 2 * (1 - u) * (my - y_in) + 2 * u * (y_out - my)
        L = math.hypot(dx, dy) + 1e-6
        nx, ny = -dy / L, dx / L
        th = (0.090 * (1 - u) + 0.042 * u) * r * bw / 2
        top.append((x + nx * th, y + ny * th)); bot.append((x - nx * th, y - ny * th))
    pth = path_from(top + bot[::-1])
    c.drawPath(pth, fill(INK))
    c.drawPath(pth, stroke(INK, 0.012 * r))


def _wave_line(c, x0, x1, y, amp, waves, phase, r, w=0.06, tilt=0.0, curve=0.0):
    pts = []
    for i in range(17):
        u = i / 16
        x = lerp(x0, x1, u)
        yy = y + amp * math.sin(u * waves * 2 * math.pi + phase) + tilt * (u - 0.5) + curve * (4 * (u - 0.5) ** 2 - 1)
        pts.append((x, yy))
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    c.drawPath(p, stroke(INK, w * r))


def _mouth_cavity(c, p, mx, top, w, h, r, teeth_top=True, teeth_bot=False, tongue=True):
    c.drawPath(p, fill(rgb("#5c1420")))
    c.save(); c.clipPath(p, doAntiAlias=True)
    if tongue:
        c.drawOval(skia.Rect.MakeLTRB(mx - w * 0.62, top + h * 0.72, mx + w * 0.62, top + h * 1.75), fill(rgb("#e0606e")))
    if teeth_top:
        c.drawRect(skia.Rect.MakeLTRB(mx - w * 1.1, top - 0.06 * r, mx + w * 1.1, top + max(0.035 * r, h * 0.20)), fill(rgb("#ffffff")))
    if teeth_bot:
        c.drawRect(skia.Rect.MakeLTRB(mx - w * 1.1, top + h * 0.86, mx + w * 1.1, top + h * 1.6), fill(rgb("#f4f1ea")))
    c.restore()
    c.drawPath(p, stroke(INK, 0.055 * r))


def draw_face(c, r, st, t, facing):
    E = st.get("_E") or expr_params(st["expr"])
    blink = st["blink"]
    lx, ly = st["look"]
    if E["look"] == "side":
        lx, ly = math.copysign(0.92, lx if abs(lx) > 0.05 else 1.0), ly * 0.4
    elif E["look"] == "down":
        lx, ly = lx * 0.5, 0.75
    sx, sy = st.get("sacc", (0.0, 0.0))
    lx, ly = clamp(lx + sx, -1, 1), clamp(ly + sy, -1, 1)
    off = 0.10 * r              # eyes shifted toward facing (local coords: +x = facing)
    eyes = []
    for bx, side in ((-0.27, -1), (0.27, 1)):
        es = E["esc"] * (1 + 0.5 * E["easym"] * side)
        ew, eh = 0.165 * r * es, 0.215 * r * es
        if st.get("tremble", 0) > 0:
            eh *= 1.0 + 0.05 * math.sin(t * 50)
        eyes.append((bx * r + off, -0.10 * r, side, ew, eh))
    for ex, ey, side, ew, eh in eyes:
        inner = 1 if side < 0 else -1      # +x direction of this eye's inner corner
        if E["eye"] == "arc" and blink < 0.5:
            arc = skia.Path()
            arc.moveTo(ex - ew * 0.9, ey + eh * 0.15)
            arc.quadTo(ex, ey - eh * 1.0, ex + ew * 0.9, ey + eh * 0.15)
            c.drawPath(arc, stroke(INK, 0.078 * r))
            continue
        rect = skia.Rect.MakeLTRB(ex - ew, ey - eh, ex + ew, ey + eh)
        if blink > 0.55 and E["eye"] != "arc":              # closed eye: a lash line, not a dark disc
            yl = ey + eh * 0.25 + E["tilt"] * eh * 0.3
            lp = skia.Path()
            lp.moveTo(ex - ew * 1.0, yl - inner * E["tilt"] * eh * 0.4)
            lp.quadTo(ex, yl + eh * 0.45, ex + ew * 1.0, yl + inner * E["tilt"] * eh * 0.4)
            c.drawPath(lp, stroke(INK, 0.07 * r))
            continue
        if E["eye"] == "spiral" and blink < 0.5:
            c.drawOval(rect, fill(rgb("#ffffff")))
            sp = skia.Path()
            for i in range(40):
                a = i * 0.45 + t * 9 * (1 if side > 0 else -1)
                rr = ew * 0.85 * i / 40
                pt = (ex + rr * math.cos(a), ey + rr * math.sin(a) * eh / ew)
                (sp.moveTo if i == 0 else sp.lineTo)(*pt)
            c.drawPath(sp, stroke(INK, 0.035 * r))
            c.drawOval(rect, stroke(INK, 0.055 * r))
            continue
        c.save()
        clip = skia.Path(); clip.addOval(rect)
        c.clipPath(clip, doAntiAlias=True)
        c.drawOval(rect, lin_grad((0, ey - eh), (0, ey - eh * 0.1), [rgb("#d4d7e2"), rgb("#ffffff")]))
        # pupil + two catch-lights
        px = ex + lx * ew * 0.45
        py = ey + ly * eh * 0.38 + 0.02 * r
        pr = 0.085 * r * E["psc"] * (1 + 0.04 * math.sin(t * 3.1))
        c.drawCircle(px, py, pr, fill(INK))
        c.drawCircle(px - pr * 0.36, py - pr * 0.40, pr * 0.34, fill(rgb("#ffffff")))
        c.drawCircle(px + pr * 0.38, py + pr * 0.36, pr * 0.15, fill(with_alpha(rgb("#ffffff"), 0.85)))
        # upper lid (slanted), lower lid
        close = clamp(max(blink, E["up"]))
        lid_y = ey - eh + 2 * eh * close
        tdy = E["tilt"] * eh
        y_in, y_out = lid_y + tdy * 1.6, lid_y - tdy * 0.2
        lid = skia.Path()
        lid.moveTo(ex - ew * 1.2, ey - eh * 1.3); lid.lineTo(ex + ew * 1.2, ey - eh * 1.3)
        if inner > 0:
            lid.lineTo(ex + ew * 1.2, y_in); lid.lineTo(ex - ew * 1.2, y_out)
        else:
            lid.lineTo(ex + ew * 1.2, y_out); lid.lineTo(ex - ew * 1.2, y_in)
        lid.close()
        lidc = rgb("#2a2a33")
        if close > 0.02 or abs(E["tilt"]) > 0.01:
            c.drawPath(lid, fill(lidc))
        if E["low"] > 0.01:
            low = skia.Path()
            low.addOval(skia.Rect.MakeLTRB(ex - ew * 1.6, ey + eh * (1 - 2 * E["low"]), ex + ew * 1.6, ey + eh * (3 - 2 * E["low"])))
            c.drawPath(low, fill(lidc))
        c.restore()
        c.drawOval(rect, stroke(INK, 0.055 * r))
    # tears (streams from the outer corners)
    tears = st.get("tears", 0.0)
    if tears > 0.01:
        for ex, ey, side, ew, eh in eyes:
            outer = -1 if side < 0 else 1
            x0 = ex + outer * ew * 0.55
            y0 = ey + eh * 0.75
            strm = skia.Path()
            strm.moveTo(x0 - 0.035 * r, y0)
            strm.cubicTo(x0 - 0.05 * r, y0 + 0.25 * r, x0 + outer * 0.04 * r, y0 + 0.5 * r, x0 + outer * 0.03 * r, y0 + 0.72 * r)
            strm.lineTo(x0 + outer * 0.03 * r + 0.06 * r, y0 + 0.72 * r)
            strm.cubicTo(x0 + outer * 0.06 * r + 0.04 * r, y0 + 0.45 * r, x0 + 0.05 * r, y0 + 0.22 * r, x0 + 0.035 * r, y0)
            strm.close()
            c.drawPath(strm, lin_grad((0, y0), (0, y0 + 0.72 * r), [with_alpha(rgb("#9fdcff"), 0.95 * tears), with_alpha(rgb("#5fb8ef"), 0.75 * tears)]))
            for i in range(2):
                ph = (t * 1.7 + i * 0.5 + (0.3 if side > 0 else 0)) % 1.0
                dyy = y0 + 0.72 * r + ph * 0.45 * r
                c.drawCircle(x0 + outer * 0.06 * r, dyy, 0.035 * r * (1 - ph * 0.5), fill(with_alpha(rgb("#8fd3ff"), tears * (1 - ph))))
            c.drawOval(skia.Rect.MakeLTRB(ex - ew * 0.8, ey + eh * 0.55, ex + ew * 0.8, ey + eh * 1.05), fill(with_alpha(rgb("#bfe8ff"), 0.55 * tears)))
    # brows
    bk = st.get("brow_kick", 0)
    ang = E["ang"] - 0.2 * bk
    dyb = E["dy"] - 0.06 * bk
    for ex, ey, side, ew, eh in eyes:
        inner = 1 if side < 0 else -1
        by = ey - eh - 0.10 * r + dyb * r - (E["basym"] * r if side > 0 else -E["basym"] * 0.35 * r)
        a = ang * 0.12 * r
        x_in, x_out = ex + inner * ew * 1.05, ex - inner * ew * 1.05
        _brow(c, x_in, by + a, x_out, by - a * 0.4, E["arch"], r, E["bw"])
    # mouth
    mo = max(st["mouth"], E["mmin"])
    kind = E["mouth"]
    if kind in ("shout", "panic") and st["mouth"] > 0.05:
        mo = clamp(mo * 1.25)
    mx, my = off * 0.9, 0.36 * r
    mw = 0.22 * r * E["mw"]
    smile = E["smile"]
    if mo < 0.06:
        if kind == "smirk":
            p = skia.Path(); p.moveTo(mx - mw * 0.8, my + 0.02 * r); p.quadTo(mx + mw * 0.2, my + 0.08 * r, mx + mw, my - 0.08 * r)
            c.drawPath(p, stroke(INK, 0.06 * r))
        elif kind == "small":
            p = skia.Path(); p.moveTo(mx - mw * 0.5, my - smile * 0.04 * r); p.quadTo(mx, my + smile * 0.1 * r, mx + mw * 0.5, my - smile * 0.04 * r)
            c.drawPath(p, stroke(INK, 0.058 * r))
        elif kind == "flat":
            _wave_line(c, mx - mw * 0.75, mx + mw * 0.75, my, 0.0, 1, 0, r, tilt=-0.09 * r)
        elif kind == "wavy":
            _wave_line(c, mx - mw * 0.7, mx + mw * 0.7, my, 0.022 * r, 1.5, 0.0, r, curve=-0.02 * r)
        elif kind == "wobble":
            _wave_line(c, mx - mw * 0.8, mx + mw * 0.8, my + 0.02 * r, 0.018 * r, 2.0, t * 22, r, curve=-smile * 0.06 * r)
        elif kind == "grimace":
            mo = 0.06
        else:
            p = skia.Path()
            p.moveTo(mx - mw, my - smile * 0.06 * r)
            p.quadTo(mx, my + smile * 0.16 * r, mx + mw, my - smile * 0.06 * r)
            c.drawPath(p, stroke(INK, 0.06 * r))
        if kind != "grimace":
            return _blush(c, r, st, eyes)
    if kind == "grimace":
        gw, gh = mw * 1.05, (0.10 + 0.12 * mo) * r
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(mx - gw, my - gh / 2, mx + gw, my + gh / 2), gh * 0.35, gh * 0.35)
        c.drawRRect(rr, fill(rgb("#ffffff")))
        c.save(); c.clipRRect(rr, doAntiAlias=True)
        c.drawLine(mx - gw, my, mx + gw, my, stroke(with_alpha(INK, 0.7), 0.03 * r))
        for i in range(1, 6):
            xx = mx - gw + i * gw * 2 / 6
            c.drawLine(xx, my - gh / 2, xx, my + gh / 2, stroke(with_alpha(INK, 0.45), 0.022 * r))
        c.restore()
        c.drawRRect(rr, stroke(INK, 0.055 * r))
    elif kind == "O":
        w, h = mw * 0.55, (0.10 + 0.24 * mo) * r
        p = skia.Path(); p.addOval(skia.Rect.MakeLTRB(mx - w, my - h * 0.45, mx + w, my + h * 0.55))
        _mouth_cavity(c, p, mx, my - h * 0.45, w, h, r, teeth_top=False)
    elif kind in ("shout", "panic"):
        h = (0.12 + 0.30 * mo) * r
        w = mw * (1.0 - 0.08 * mo) * (0.85 if kind == "panic" else 1.0)
        top = my - h * 0.40
        bw2 = w * 0.62
        p = skia.Path()
        if kind == "panic":
            pts = [(mx - w + 2 * w * i / 10, top + 0.018 * r * math.sin(i * 2.2 + t * 30)) for i in range(11)]
            p.moveTo(*pts[0])
            for q in pts[1:]:
                p.lineTo(*q)
        else:
            p.moveTo(mx - w, top + 0.03 * r)
            p.quadTo(mx, top - 0.03 * r, mx + w, top + 0.03 * r)
        p.cubicTo(mx + w * 0.95, top + h * 0.7, mx + bw2, top + h * 1.05, mx, top + h * 1.08)
        p.cubicTo(mx - bw2, top + h * 1.05, mx - w * 0.95, top + h * 0.7, mx - w, top + 0.03 * r)
        p.close()
        _mouth_cavity(c, p, mx, top, w, h, r, teeth_top=True, teeth_bot=True)
    elif kind == "D":
        h = (0.10 + 0.26 * mo) * r
        w = mw
        top = my - h * 0.30
        p = skia.Path()
        p.moveTo(mx - w, top)
        p.lineTo(mx + w, top)
        p.cubicTo(mx + w * 0.95, top + h * 0.9, mx + w * 0.5, top + h * 1.2, mx, top + h * 1.2)
        p.cubicTo(mx - w * 0.5, top + h * 1.2, mx - w * 0.95, top + h * 0.9, mx - w, top)
        p.close()
        _mouth_cavity(c, p, mx, top, w, h, r, teeth_top=True)
    else:
        h = (0.06 + 0.26 * mo) * r
        w = mw * (1.0 - 0.25 * mo) * (0.6 if kind == "small" else 1.0)
        if kind == "smirk":
            mx += mw * 0.15
        p = skia.Path()
        top = my - h * 0.35 - smile * 0.04 * r
        p.moveTo(mx - w, top + smile * -0.02 * r)
        if kind == "wobble":
            for i in range(1, 9):
                p.lineTo(mx - w + 2 * w * i / 8, top - smile * 0.02 * r + 0.012 * r * math.sin(i * 2.4 + t * 26))
        else:
            p.quadTo(mx, top - smile * 0.05 * r + 0.02 * r, mx + w, top + smile * -0.02 * r)
        p.quadTo(mx + w * 0.9, top + h * 1.3 + smile * 0.06 * r, mx, top + h * 1.35 + smile * 0.08 * r)
        p.quadTo(mx - w * 0.9, top + h * 1.3 + smile * 0.06 * r, mx - w, top + smile * -0.02 * r)
        p.close()
        _mouth_cavity(c, p, mx, top, w, h, r, teeth_top=True)
    _blush(c, r, st, eyes)


def _blush(c, r, st, eyes):
    if st.get("blush", 0) > 0:
        for ex, ey, side, ew, eh in eyes:
            c.drawOval(skia.Rect.MakeXYWH(ex - 0.13 * r, ey + 0.17 * r, 0.26 * r, 0.10 * r),
                       blur(fill(with_alpha(rgb("#ff6b8a"), 0.6 * st["blush"])), 0.03 * r))
            for k in range(3):
                xx = ex - 0.08 * r + k * 0.07 * r
                c.drawLine(xx, ey + 0.19 * r, xx - 0.03 * r, ey + 0.25 * r, stroke(with_alpha(rgb("#d9465f"), 0.7 * st["blush"]), 0.018 * r))


# ------------------------------------------------------------------ effects
def draw_effects(c, r, st, t):
    if st.get("sweat", 0) > 0:
        a = st["sweat"]
        for i, (sx, sy) in enumerate([(-0.85, -0.55), (0.9, -0.75)]):
            ph = (t * 1.4 + i * 0.4) % 1.0
            y = sy * r + ph * 0.35 * r
            drop = skia.Path()
            x0 = sx * r
            drop.moveTo(x0, y - 0.14 * r)
            drop.cubicTo(x0 + 0.09 * r, y, x0 + 0.08 * r, y + 0.1 * r, x0, y + 0.1 * r)
            drop.cubicTo(x0 - 0.08 * r, y + 0.1 * r, x0 - 0.09 * r, y, x0, y - 0.14 * r)
            c.drawPath(drop, fill(with_alpha(rgb("#8fd3ff"), a * (1 - ph * 0.6))))
            c.drawPath(drop, stroke(with_alpha(INK, a * 0.8 * (1 - ph * 0.6)), 0.025 * r))
    if st.get("anger", 0) > 0:
        a = st["anger"]
        sc = 1 + 0.12 * math.sin(t * 16)
        cx, cy = 0.72 * r, -0.85 * r
        c.save(); c.translate(cx, cy); c.scale(sc, sc)
        for k in range(4):
            c.save(); c.rotate(45 + 90 * k)
            p = skia.Path(); p.moveTo(0.06 * r, 0.06 * r); p.quadTo(0.10 * r, 0.20 * r, 0.24 * r, 0.22 * r)
            c.drawPath(p, stroke(with_alpha(rgb("#e0242c"), a), 0.06 * r))
            c.restore()
        c.restore()
    if st.get("steam", 0) > 0:
        a = st["steam"]
        for side in (-1, 1):
            for i in range(3):
                ph = (t * 1.5 + i / 3 + (0.17 if side > 0 else 0)) % 1.0
                x = side * (0.66 + 0.30 * ph) * r
                y = (-0.82 - 0.70 * ph) * r
                rad = (0.10 + 0.13 * ph) * r
                c.drawCircle(x, y, rad, fill(with_alpha(rgb("#ffffff"), a * 0.9 * (1 - ph))))
                c.drawCircle(x, y, rad, stroke(with_alpha(rgb("#b9c2cc"), a * 0.6 * (1 - ph)), 0.02 * r))
    if st.get("bang", 0) > 0:
        a = st["bang"]
        sc = ease_out_back(min(1, st.get("bang_t", 1) * 4))
        c.save(); c.translate(0.15 * r, -1.55 * r); c.scale(sc, sc)
        draw_text(c, "!", 0, 0.18 * r, "comic", 0.75 * r, with_alpha(rgb("#ffd23f"), a), "center",
                  outline=with_alpha(INK, a), outline_w=0.06 * r)
        c.restore()
    if st.get("question", 0) > 0:
        a = st["question"]
        draw_text(c, "?", 0.1 * r, -1.35 * r, "comic", 0.7 * r, with_alpha(rgb("#ffffff"), a), "center",
                  outline=with_alpha(INK, a), outline_w=0.06 * r)
    if st.get("hearts", 0) > 0:
        a = st["hearts"]
        for i in range(3):
            ph = (t * 0.8 + i / 3) % 1.0
            x = (-0.5 + i * 0.5) * r + math.sin(ph * 6 + i) * 0.1 * r
            y = -1.0 * r - ph * 0.9 * r
            s = 0.13 * r * (0.6 + 0.6 * ph)
            hp = skia.Path()
            hp.moveTo(x, y + s * 0.9)
            hp.cubicTo(x - s * 1.6, y - s * 0.2, x - s * 0.6, y - s * 1.4, x, y - s * 0.5)
            hp.cubicTo(x + s * 0.6, y - s * 1.4, x + s * 1.6, y - s * 0.2, x, y + s * 0.9)
            c.drawPath(hp, fill(with_alpha(rgb("#ff4f79"), a * (1 - ph))))
    if st.get("zz", 0) > 0:
        a = st["zz"]
        for i in range(3):
            ph = (t * 0.6 + i / 3) % 1.0
            draw_text(c, "z", 0.6 * r + ph * 0.5 * r, -0.9 * r - ph * 0.8 * r, "comic", (0.2 + 0.25 * ph) * r,
                      with_alpha(rgb("#ffffff"), a * (1 - ph)), "center", outline=with_alpha(INK, a * (1 - ph)), outline_w=0.02 * r)


# ------------------------------------------------------------------ actor
def sprite_path(ball):
    return ROOT / "assets/gold" / f"{ball}.png"


def draw_actor(c, a, st, t):
    if st["alpha"] <= 0.001 or st["scale"] <= 0.001:
        return
    r = a["size"] / 2 * st["scale"]
    x, y = st["x"], st["y"]
    facing = st["facing"]
    u = smooth(clamp((t - st.get("_expr_t", -10.0)) / 0.16))
    E = blend_expr(st.get("_prev_expr", st["expr"]), st["expr"], u)
    st["_E"] = E
    if a.get("auto_fx", True):
        for k in E["auto"]:
            key = {"vein": "anger"}.get(k, k)
            st[key] = max(st.get(key, 0.0), u)
    sq = st["squash"]               # +: squash (wide), -: stretch (tall)
    sx, sy = 1 + sq, 1 - sq
    ground = st.get("ground", y + r)
    # shadow
    if a.get("shadow", True):
        hgt = max(0.0, ground - (y + r))
        sh_s = clamp(1 - hgt / (3 * r), 0.3, 1)
        sp = fill(with_alpha(rgb("#000000"), 0.28 * st["alpha"] * sh_s))
        blur(sp, r * 0.08)
        c.drawOval(skia.Rect.MakeXYWH(x - r * 0.85 * sh_s, ground - r * 0.12, r * 1.7 * sh_s, r * 0.24), sp)
    c.save()
    c.translate(x, y + r)               # bottom anchor for squash
    c.rotate(st.get("rot", 0.0) + st.get("lean", 0.0) * facing)
    c.scale(sx, sy)
    c.translate(0, -r)
    if st["alpha"] < 0.999:
        c.saveLayerAlpha(None, int(255 * st["alpha"]))
    pose = st["pose"]
    hands = st["hands"]          # [(x,y,shape,rot) front, back] already blended, in r units (facing right)
    def hand(i):
        hx, hy, shape, rot = hands[i]
        wob = 0.03 * math.sin(t * 2.2 + i * 1.7)
        draw_glove(c, facing * hx * r, (hy + wob) * r, r, shape, rot if facing > 0 else math.pi - rot, facing)
    if pose not in FRONT_POSES and a.get("hands", True):
        hand(1)                                   # back hand behind body
    # body sprite
    img = load_image(sprite_path(a["ball"]))
    draw_image_rect(c, img, skia.Rect.MakeLTRB(-r, -r, r, r))
    if st.get("tint", 0) > 0:
        c.save()
        clip = skia.Path(); clip.addCircle(0, 0, r * 0.985)
        c.clipPath(clip, doAntiAlias=True)
        c.drawCircle(0, 0, r, fill(with_alpha(rgb(st.get("tint_color", "#7ac74f")), 0.45 * st["tint"])))
        c.restore()
    if st.get("flush", 0) > 0.01 or st.get("gloom", 0) > 0.01:
        c.save()
        clip = skia.Path(); clip.addCircle(0, 0, r * 0.97)
        c.clipPath(clip, doAntiAlias=True)
        f = st.get("flush", 0.0)
        if f > 0.01:
            pulse = 0.85 + 0.15 * math.sin(t * 9)
            c.drawRect(skia.Rect.MakeLTRB(-r, -r, r, r), lin_grad((0, -r), (0, 0.15 * r),
                       [with_alpha(rgb("#e3122a"), 0.62 * f * pulse), with_alpha(rgb("#e3122a"), 0.0)]))
        g = st.get("gloom", 0.0)
        if g > 0.01:
            c.drawRect(skia.Rect.MakeLTRB(-r, -r, r, r), lin_grad((0, -r), (0, 0.0),
                       [with_alpha(rgb("#2c2357"), 0.62 * g), with_alpha(rgb("#2c2357"), 0.0)]))
            for i in range(7):
                xx = (-0.55 + i * 0.18) * r
                ln = (0.35 + 0.18 * hash01("gl", i)) * r
                c.drawLine(xx, -0.98 * r, xx, -0.98 * r + ln, stroke(with_alpha(rgb("#3b2f73"), 0.75 * g), 0.035 * r))
        c.restore()
    scarf = a.get("scarf")
    if scarf:
        col = rgb(scarf)
        band = skia.Path()
        band.moveTo(-0.78 * r, 0.50 * r)
        band.quadTo(0, 0.86 * r, 0.78 * r, 0.50 * r)
        band.lineTo(0.70 * r, 0.70 * r)
        band.quadTo(0, 1.04 * r, -0.70 * r, 0.70 * r)
        band.close()
        c.save()
        clip = skia.Path(); clip.addCircle(0, 0, r * 0.985)
        c.clipPath(clip, doAntiAlias=True)
        c.drawPath(band, fill(col))
        for i in range(7):
            dx = -0.55 * r + i * 0.18 * r
            c.drawCircle(dx, 0.66 * r + 0.13 * r * (1 - (dx / (0.75 * r)) ** 2), 0.03 * r, fill(with_alpha(rgb("#ffffff"), 0.85)))
        c.restore()
        c.drawPath(band, stroke(INK, 0.035 * r))
        knot = skia.Path()
        kx = -0.35 * r * facing
        knot.moveTo(kx, 0.86 * r); knot.lineTo(kx - 0.16 * r, 1.12 * r); knot.lineTo(kx + 0.10 * r, 1.06 * r); knot.close()
        c.drawPath(knot, fill(col)); c.drawPath(knot, stroke(INK, 0.03 * r))
    # face (mirrored by facing)
    c.save()
    c.scale(facing, 1)
    draw_face(c, r, st, t, facing)
    hat = st.get("hat_swap") or a.get("hat")
    if hat == "none":
        hat = None
    if hat:
        kind, opts = (hat, None) if isinstance(hat, str) else hat
        c.save()
        c.rotate(st.get("hat_rot", 0.0))
        c.translate(0, -st.get("hat_lift", 0.0) * r)
        draw_hat(c, kind, r, 1, opts)
        c.restore()
    c.restore()
    if a.get("hands", True):
        if pose in FRONT_POSES:
            hand(1)
        # held prop with front hand
        hx, hy, shape, rot = hands[0]
        held = st.get("hold")
        if held:
            c.save()
            c.translate(facing * hx * r, hy * r)
            c.scale(facing, 1)
            draw_held(c, held, r * 0.24, t)
            c.restore()
        hand(0)
    draw_effects(c, r, st, t)
    if st["alpha"] < 0.999:
        c.restore()
    c.restore()
