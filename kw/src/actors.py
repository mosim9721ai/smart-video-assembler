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
}
FRONT_POSES = {"cross", "facepalm", "binoc", "belly"}   # hands drawn over the face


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
        c.drawOval(skia.Rect.MakeXYWH(0.30 * r, -0.98 * r, 0.22 * r, 0.24 * r), fill(badge))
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
    elif kind == "pitchfork_free":
        pass
    elif kind == "flag_uk_small":
        c.drawLine(0, 0, 0, -4 * k, stroke(rgb("#6b4a2b"), 0.2 * k))
        c.drawRect(skia.Rect.MakeXYWH(0, -4 * k, 2.4 * k, 1.5 * k), fill(rgb("#012169")))


# ------------------------------------------------------------------ face
def eye_shapes(expr):
    """Returns (upper_lid_tilt, lower_lid, eye_scale, pupil_scale) per expression."""
    return {
        "neutral":   (0.0, 0.0, 1.0, 1.0),
        "happy":     (0.0, 0.42, 1.0, 1.0),
        "angry":     (0.34, 0.0, 0.95, 1.0),
        "sad":       (-0.30, 0.0, 1.0, 1.05),
        "worried":   (-0.22, 0.0, 1.05, 0.9),
        "scared":    (-0.15, 0.0, 1.18, 0.62),
        "surprised": (0.0, 0.0, 1.22, 0.70),
        "smug":      (0.10, 0.15, 0.95, 1.0),
        "sick":      (0.0, 0.0, 1.0, 1.0),
        "determined": (0.20, 0.08, 1.0, 1.0),
        "proud":     (0.05, 0.25, 0.98, 1.0),
        "calm":      (0.0, 0.18, 1.0, 1.0),
        "shock":     (0.0, 0.0, 1.30, 0.55),
    }.get(expr, (0.0, 0.0, 1.0, 1.0))


def draw_face(c, r, st, t, facing):
    expr = st["expr"]
    tilt, lower, esc, psc = eye_shapes(expr)
    blink = st["blink"]
    look = st["look"]           # (-1..1, -1..1)
    off = 0.10 * r              # eyes shifted toward facing (already in local coords: +x = facing)
    eyes = [(-0.27 * r + off, -0.10 * r, -1), (0.27 * r + off, -0.10 * r, 1)]
    ew, eh = 0.165 * r * esc, 0.215 * r * esc
    if st.get("tremble", 0) > 0:
        eh *= 1.0 + 0.05 * math.sin(t * 50)
    for ex, ey, side in eyes:
        # side: -1 = inner-left etc.  For tilt, inner corner is towards face centre
        inner = 1 if side < 0 else -1      # +x direction of inner corner for this eye
        c.save()
        rect = skia.Rect.MakeLTRB(ex - ew, ey - eh, ex + ew, ey + eh)
        clip = skia.Path(); clip.addOval(rect)
        # lids: build the visible region
        vis = skia.Path(); vis.addOval(rect)
        lid_close = blink
        if expr == "happy" and blink < 0.5:
            # ^ ^ closed happy arcs
            arc = skia.Path()
            arc.moveTo(ex - ew * 0.9, ey + eh * 0.15)
            arc.quadTo(ex, ey - eh * 1.0, ex + ew * 0.9, ey + eh * 0.15)
            c.drawPath(arc, stroke(INK, 0.075 * r))
            c.restore()
            continue
        if expr == "sick" and blink < 0.5:
            c.drawOval(rect, fill(rgb("#ffffff")))
            sp = skia.Path()
            for i in range(40):
                a = i * 0.45 + t * 9 * (1 if side > 0 else -1)
                rr = ew * 0.85 * i / 40
                pt = (ex + rr * math.cos(a), ey + rr * math.sin(a) * eh / ew)
                (sp.moveTo if i == 0 else sp.lineTo)(*pt)
            c.drawPath(sp, stroke(INK, 0.035 * r))
            c.drawOval(rect, stroke(INK, 0.055 * r))
            c.restore()
            continue
        c.clipPath(clip, doAntiAlias=True)
        c.drawOval(rect, fill(rgb("#ffffff")))
        # pupil
        px = ex + look[0] * ew * 0.42
        py = ey + look[1] * eh * 0.35 + 0.02 * r
        pr = 0.085 * r * psc
        c.drawCircle(px, py, pr, fill(INK))
        c.drawCircle(px - pr * 0.35, py - pr * 0.4, pr * 0.32, fill(rgb("#ffffff")))
        # upper lid (tilted) — skin-less: lids are dark ink band like classic countryball
        lid_y = ey - eh + 2 * eh * clamp(max(lid_close, 0.0))
        tilt_dy = tilt * eh
        lid = skia.Path()
        lid.moveTo(ex - ew * 1.2, ey - eh * 1.3)
        lid.lineTo(ex + ew * 1.2, ey - eh * 1.3)
        y_in = lid_y + tilt_dy * 1.6
        y_out = lid_y - tilt_dy * 0.2
        if inner > 0:
            lid.lineTo(ex + ew * 1.2, y_in); lid.lineTo(ex - ew * 1.2, y_out)
        else:
            lid.lineTo(ex + ew * 1.2, y_out); lid.lineTo(ex - ew * 1.2, y_in)
        lid.close()
        lidc = rgb("#2a2a33")
        if lid_close > 0.02 or abs(tilt) > 0.01:
            c.drawPath(lid, fill(lidc))
        if lower > 0.01:
            low = skia.Path()
            low.addOval(skia.Rect.MakeLTRB(ex - ew * 1.6, ey + eh * (1 - 2 * lower), ex + ew * 1.6, ey + eh * (3 - 2 * lower)))
            c.drawPath(low, fill(lidc))
        c.restore()
        c.drawOval(rect, stroke(INK, 0.055 * r))
    # brows
    bmap = {"angry": (0.55, 0.08), "sad": (-0.45, 0.0), "worried": (-0.50, -0.06), "scared": (-0.42, -0.12),
            "surprised": (0.0, -0.16), "shock": (0.0, -0.20), "smug": (0.15, 0.03), "determined": (0.38, 0.05),
            "happy": (-0.08, -0.06), "proud": (-0.05, -0.08), "sick": (-0.3, 0.0), "calm": (0.0, 0.0)}
    ang, dy = bmap.get(expr, (0.0, 0.0))
    ang += st.get("brow_kick", 0) * -0.2
    dy -= st.get("brow_kick", 0) * 0.06
    for ex, ey, side in eyes:
        inner = 1 if side < 0 else -1
        by = ey - eh - 0.10 * r + dy * r
        x0, x1 = ex - ew * 1.05, ex + ew * 1.05
        a = ang * 0.12 * r
        y0 = by + (a if inner < 0 else -a * 0.4)
        y1 = by + (a if inner > 0 else -a * 0.4)
        c.drawLine(x0, y0, x1, y1, stroke(INK, 0.065 * r))
    # mouth
    mo = st["mouth"]               # 0..1 openness
    mx, my = off * 0.9, 0.36 * r
    mw = 0.22 * r
    smile = {"happy": 0.9, "proud": 0.7, "smug": 0.45, "calm": 0.3, "neutral": 0.15, "determined": 0.0,
             "angry": -0.55, "sad": -0.7, "worried": -0.45, "scared": -0.4, "sick": -0.5, "surprised": 0.0,
             "shock": 0.0}.get(expr, 0.1)
    if expr in ("surprised", "shock", "scared") and mo < 0.25:
        mo = max(mo, 0.35 if expr != "scared" else 0.18)
    if mo < 0.06:
        p = skia.Path()
        p.moveTo(mx - mw, my - smile * 0.06 * r)
        p.quadTo(mx, my + smile * 0.16 * r, mx + mw, my - smile * 0.06 * r)
        if expr == "smug":
            p = skia.Path(); p.moveTo(mx - mw * 0.8, my + 0.02 * r); p.quadTo(mx + mw * 0.2, my + 0.08 * r, mx + mw, my - 0.08 * r)
        c.drawPath(p, stroke(INK, 0.06 * r))
    else:
        h = (0.06 + 0.26 * mo) * r
        w = mw * (1.0 - 0.25 * mo) if expr not in ("surprised", "shock") else mw * 0.6
        p = skia.Path()
        top = my - h * 0.35 - smile * 0.04 * r
        p.moveTo(mx - w, top + smile * -0.02 * r)
        p.quadTo(mx, top - smile * 0.05 * r + 0.02 * r, mx + w, top + smile * -0.02 * r)
        p.quadTo(mx + w * 0.9, top + h * 1.3 + smile * 0.06 * r, mx, top + h * 1.35 + smile * 0.08 * r)
        p.quadTo(mx - w * 0.9, top + h * 1.3 + smile * 0.06 * r, mx - w, top + smile * -0.02 * r)
        p.close()
        c.drawPath(p, fill(rgb("#5c1420")))
        c.save(); c.clipPath(p, doAntiAlias=True)
        c.drawOval(skia.Rect.MakeLTRB(mx - w * 0.6, top + h * 0.8, mx + w * 0.6, top + h * 1.8), fill(rgb("#e0606e")))
        c.drawRect(skia.Rect.MakeLTRB(mx - w, top - 0.05 * r, mx + w, top + h * 0.22), fill(rgb("#ffffff")))
        c.restore()
        c.drawPath(p, stroke(INK, 0.055 * r))
    if st.get("blush", 0) > 0:
        for ex, ey, side in eyes:
            c.drawOval(skia.Rect.MakeXYWH(ex - 0.13 * r, ey + 0.16 * r, 0.26 * r, 0.10 * r), blur(fill(with_alpha(rgb("#ff6b8a"), 0.55 * st["blush"])), 0.03 * r))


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
    c.rotate(st.get("rot", 0.0))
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
    hat = a.get("hat")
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
