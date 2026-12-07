"""Overlays for the flat political-map style (reference look): animated recolours, planted flags, top-down
jets and ships, explosions with smoke, marching helmet-ball troops, tracer fire, a radio mast, a runway, crowds.

All are map-anchored (lon, lat) and called as mapfx.ov_<kind>(mapview, canvas, prop, t, cam, params).
Sizes are in design pixels; pass zref=<cam width> to scale an overlay with the camera zoom.
"""
import math
import skia
from .draw import (W, H, ROOT, fill, stroke, rgb, with_alpha, clamp, lerp, ease, smooth, ease_out_back, draw_text,
                   text_width, rrect, blur, rad_grad, lin_grad, hash01, mix, path_from, load_image, draw_image_rect)
from .mapbake import merc_y
from . import actors as A

INK = rgb("#0f1117")


def _fade(pr, t, tin=0.3, tout=0.3):
    a_in = 1.0 if pr["instant"] else clamp((t - pr["t0"]) / tin)
    a_out = clamp((pr["t1"] - t) / tout)
    return a_in, a_out


def _zs(cam, p):
    if not p.get("zref"):
        return 1.0
    return clamp((p["zref"] / cam[2]) ** p.get("zpow", 0.6), p.get("zmin", 0.45), p.get("zmax", 2.2))


def _P(mv, cam, ll):
    return mv.proj(cam, ll[0], ll[1])


# ------------------------------------------------------------------ flags drawn in code
def draw_flag(c, key, w, h):
    """Flag in the rect (0, 0, w, h)."""
    R = skia.Rect.MakeXYWH
    if key == "india":
        for i, col in enumerate(["#FF9933", "#FFFFFF", "#138808"]):
            c.drawRect(R(0, i * h / 3, w, h / 3 + 0.5), fill(rgb(col)))
        c.drawCircle(w / 2, h / 2, h * 0.13, stroke(rgb("#000080"), max(1.0, h * 0.03)))
        c.drawCircle(w / 2, h / 2, h * 0.03, fill(rgb("#000080")))
    elif key == "portugal":
        c.drawRect(R(0, 0, w, h), fill(rgb("#DA291C")))
        c.drawRect(R(0, 0, w * 0.4, h), fill(rgb("#046A38")))
        c.drawCircle(w * 0.4, h / 2, h * 0.2, stroke(rgb("#FFE000"), max(1.0, h * 0.05)))
        c.drawRRect(rrect(w * 0.4 - h * 0.08, h / 2 - h * 0.1, h * 0.16, h * 0.2, h * 0.04), fill(rgb("#ffffff")))
    elif key == "france":
        for i, col in enumerate(["#0055A4", "#FFFFFF", "#EF4135"]):
            c.drawRect(R(i * w / 3, 0, w / 3 + 0.5, h), fill(rgb(col)))
    elif key == "uk":
        c.drawRect(R(0, 0, w, h), fill(rgb("#012169")))
        c.save(); c.clipRect(R(0, 0, w, h))
        c.drawLine(0, 0, w, h, stroke(rgb("#ffffff"), h * 0.2, cap="butt")); c.drawLine(w, 0, 0, h, stroke(rgb("#ffffff"), h * 0.2, cap="butt"))
        c.drawLine(0, 0, w, h, stroke(rgb("#C8102E"), h * 0.07, cap="butt")); c.drawLine(w, 0, 0, h, stroke(rgb("#C8102E"), h * 0.07, cap="butt"))
        c.restore()
        c.drawRect(R(w / 2 - h * 0.17, 0, h * 0.34, h), fill(rgb("#ffffff"))); c.drawRect(R(0, h / 2 - h * 0.17, w, h * 0.34), fill(rgb("#ffffff")))
        c.drawRect(R(w / 2 - h * 0.1, 0, h * 0.2, h), fill(rgb("#C8102E"))); c.drawRect(R(0, h / 2 - h * 0.1, w, h * 0.2), fill(rgb("#C8102E")))
    elif key == "white":
        c.drawRect(R(0, 0, w, h), fill(rgb("#fbfbf6")))
    elif key == "russia":                       # 1883-1917 national flag
        for i, col in enumerate(["#FFFFFF", "#0039A6", "#D52B1E"]):
            c.drawRect(R(0, i * h / 3, w, h / 3 + 0.5), fill(rgb(col)))
    elif key == "russia_navy":                  # St Andrew's ensign: blue saltire on white
        c.drawRect(R(0, 0, w, h), fill(rgb("#FFFFFF")))
        c.save(); c.clipRect(R(0, 0, w, h))
        c.drawLine(0, 0, w, h, stroke(rgb("#1d4fa8"), h * 0.2, cap="butt")); c.drawLine(w, 0, 0, h, stroke(rgb("#1d4fa8"), h * 0.2, cap="butt"))
        c.restore()
    elif key == "japan":                        # Hinomaru (national flag)
        c.drawRect(R(0, 0, w, h), fill(rgb("#FFFFFF")))
        c.drawCircle(w / 2, h / 2, h * 0.3, fill(rgb("#BC002D")))
    elif key in ("usa", "usa32", "usa33", "usa37", "usa50"):
        for i in range(13):
            c.drawRect(R(0, i * h / 13, w, h / 13 + 0.5), fill(rgb("#B22234" if i % 2 == 0 else "#FFFFFF")))
        cw, ch = w * 0.42, h * 7 / 13
        c.drawRect(R(0, 0, cw, ch), fill(rgb("#3C3B6E")))
        if h > 14:
            rows = [7, 8, 7, 8, 7] if key == "usa37" else [6, 5, 6, 5, 6, 5]
            mx = max(rows)
            for r_, n in enumerate(rows):
                for k_ in range(n):
                    c.drawCircle((k_ + 0.5 + (mx - n) / 2) / mx * cw, (r_ + 0.5) / len(rows) * ch, max(0.5, h * 0.022),
                                 fill(rgb("#ffffff")))
    elif key == "usa48":                        # 1912-1959: 48 stars in 6 rows of 8
        for i in range(13):
            c.drawRect(R(0, i * h / 13, w, h / 13 + 0.5), fill(rgb("#B22234" if i % 2 == 0 else "#FFFFFF")))
        cw, ch = w * 0.42, h * 7 / 13
        c.drawRect(R(0, 0, cw, ch), fill(rgb("#3C3B6E")))
        if h > 14:
            for r_ in range(6):
                for k_ in range(8):
                    c.drawCircle((k_ + 0.5) / 8 * cw, (r_ + 0.5) / 6 * ch, max(0.5, h * 0.02), fill(rgb("#ffffff")))
    elif key == "canada44":                     # Canadian Red Ensign (1921-57), simplified shield of arms
        c.drawRect(R(0, 0, w, h), fill(rgb("#D52B1E")))
        c.save(); c.translate(0, 0)
        draw_flag(c, "uk", w * 0.5, h * 0.5)
        c.restore()
        sx, sy, sw, sh = w * 0.66, h * 0.28, w * 0.2, h * 0.46
        shield = skia.Path()
        shield.moveTo(sx, sy); shield.lineTo(sx + sw, sy); shield.lineTo(sx + sw, sy + sh * 0.6)
        shield.quadTo(sx + sw, sy + sh, sx + sw / 2, sy + sh); shield.quadTo(sx, sy + sh, sx, sy + sh * 0.6); shield.close()
        c.drawPath(shield, fill(rgb("#f4f1e6")))
        c.save(); c.clipPath(shield, doAntiAlias=True)
        c.drawRect(R(sx, sy, sw / 2, sh * 0.32), fill(rgb("#C8102E"))); c.drawRect(R(sx + sw / 2, sy, sw / 2, sh * 0.32), fill(rgb("#E8B923")))
        c.drawRect(R(sx, sy + sh * 0.32, sw / 2, sh * 0.3), fill(rgb("#1d4fa8"))); c.drawRect(R(sx + sw / 2, sy + sh * 0.32, sw / 2, sh * 0.3), fill(rgb("#2a62c9")))
        for k_ in range(3):
            c.drawCircle(sx + sw * (0.25 + 0.25 * k_), sy + sh * 0.8, sw * 0.1, fill(rgb("#2f8a3a")))
        c.restore()
        c.drawPath(shield, stroke(rgb("#7a1a14"), max(0.6, h * 0.015)))
    else:
        c.drawRect(R(0, 0, w, h), fill(rgb("#999999")))


def waving_flag(c, key, x, y, w, h, t, amp=None, strips=14):
    """Flag attached at its left edge (x, y = top-left), waving."""
    amp = h * 0.09 if amp is None else amp
    sw = w / strips
    for i in range(strips):
        u = i / strips
        ph = t * 7 - u * 5
        dy = math.sin(ph) * amp * u
        shade = 0.82 + 0.18 * math.cos(ph)
        c.save()
        c.clipRect(skia.Rect.MakeXYWH(x + i * sw - 0.4, y + dy - 2, sw + 0.8, h + 4))
        c.translate(x, y + dy)
        draw_flag(c, key, w, h)
        if shade < 1:
            c.drawRect(skia.Rect.MakeXYWH(i * sw - 0.4, 0, sw + 0.8, h), fill(with_alpha(rgb("#000000"), (1 - shade) * 0.9)))
        c.restore()
    # outline of the waving edge
    top = [(x + i * sw, y + math.sin(t * 7 - i / strips * 5) * amp * i / strips) for i in range(strips + 1)]
    bot = [(px, py + h) for px, py in reversed(top)]
    c.drawPath(path_from(top + bot), stroke(with_alpha(INK, 0.8), max(1.2, h * 0.04)))


def ov_flagpin(mv, c, pr, t, cam, p):
    """Planted flag: drops in, thunks into the ground, waves. p: lon, lat, flag, size (pole px)."""
    a_in, a_out = _fade(pr, t, 0.2, 0.25)
    if a_out <= 0:
        return
    x, y = mv.proj(cam, p["lon"], p["lat"])
    s = p.get("size", 120) * _zs(cam, p)
    u = 1.0 if pr["instant"] else clamp((t - pr["t0"]) / 0.35)
    drop = (1 - ease("inq", u)) * -260
    land = clamp((t - pr["t0"] - 0.35) / 0.25)
    sq = 1 - 0.18 * math.sin(land * math.pi) if 0 < land < 1 else 1
    c.save(); c.translate(x, y); c.saveLayerAlpha(None, int(255 * a_out * clamp(u * 3)))
    sh = fill(with_alpha(rgb("#000000"), 0.3)); blur(sh, 4)
    c.drawOval(skia.Rect.MakeXYWH(-s * 0.18, -s * 0.04, s * 0.36, s * 0.08), sh)
    if 0 < land < 1:
        ring = land
        c.drawOval(skia.Rect.MakeXYWH(-s * 0.5 * ring, -s * 0.12 * ring, s * ring, s * 0.24 * ring), stroke(with_alpha(rgb("#ffffff"), 0.7 * (1 - ring)), 4))
    c.translate(0, drop); c.scale(1, sq)
    c.drawLine(0, 0, 0, -s, stroke(INK, s * 0.07)); c.drawLine(0, 0, 0, -s, stroke(rgb("#d9d9d9"), s * 0.035))
    c.drawCircle(0, -s, s * 0.05, fill(rgb("#f2c94c"))); c.drawCircle(0, -s, s * 0.05, stroke(INK, s * 0.02))
    fw, fh = s * 0.72, s * 0.46
    waving_flag(c, p.get("flag", "india"), 0, -s * 0.98, fw, fh, t + hash01(p.get("flag")) * 3)
    c.restore(); c.restore()
    if p.get("label"):
        mv._label_box(c, p["label"], x, y, p.get("side", "right"), a_out * clamp(u * 2), p.get("label_size", 36), rgb(p.get("color", "#FFD45A")))


# ------------------------------------------------------------------ animated recolour (baked alternates)
def alt_state(pr, t):
    """For Stage: (name, center, radius or None, mode) of a baked-alternate overlay, or None when hidden."""
    p = pr["p"]
    u = 1.0 if pr["instant"] and p.get("mode", "in") == "in" else clamp((t - pr["t0"] - p.get("delay", 0.0)) / p.get("reveal", 1.0))
    mode = p.get("mode", "in")
    R = p.get("radius", 30.0)
    k = ease(p.get("ease", "io"), u)
    if mode == "in":
        if u <= 0:
            return None
        return dict(name=p["name"], center=p.get("center", (0, 0)), r=None if u >= 1 else k * R, mode="in")
    if u >= 1:
        return None
    return dict(name=p["name"], center=p.get("center", (0, 0)), r=None if u <= 0 else k * R, mode="out")


def ov_alt(mv, c, pr, t, cam, p):
    """The recolour itself is drawn inside MapView.draw_base. Here: the bright front ring and a final flash."""
    u = clamp((t - pr["t0"] - p.get("delay", 0.0)) / p.get("reveal", 1.0))
    if pr["instant"] or not p.get("ring", True):
        return
    clon, clat = p.get("center", (0, 0))
    s = W / cam[2]
    col = rgb(p.get("ring_color", "#ffffff"))
    if 0 < u < 1:
        r = ease(p.get("ease", "io"), u) * p.get("radius", 30.0)
        c.save(); c.concat(mv.matrix(cam))
        if p.get("iso"):
            c.clipPath(mv.country_path(p["iso"]), doAntiAlias=True)
        for wpx, al in [(22, 0.12), (10, 0.3), (4, 0.8)]:
            c.drawCircle(clon, -float(merc_y(clat)), r, stroke(with_alpha(col, al * (1 - u * 0.6)), wpx / s))
        c.restore()
    fl = (t - pr["t0"] - p.get("delay", 0.0) - p.get("reveal", 1.0))
    if p.get("iso") and 0 <= fl < 0.5:
        c.save(); c.concat(mv.matrix(cam))
        c.drawPath(mv.country_path(p["iso"]), fill(with_alpha(col, 0.55 * (1 - fl / 0.5) ** 2)))
        c.restore()


def ov_outline(mv, c, pr, t, cam, p):
    """Pulsing outline (and optional soft fill) of a country / ADM1 region, drawn on in `draw` seconds."""
    a_in, a_out = _fade(pr, t, 0.3, 0.3)
    if a_out <= 0:
        return
    s = W / cam[2]
    col = rgb(p.get("color", "#ffffff"))
    path = mv.country_path(p["iso"])
    pulse = 1 + 0.25 * math.sin((t - pr["t0"]) * 6) if p.get("pulse", True) else 1
    c.save(); c.concat(mv.matrix(cam))
    if p.get("fill"):
        c.drawPath(path, fill(with_alpha(rgb(p["fill"]), p.get("fill_alpha", 0.25) * a_out * a_in)))
    pa = stroke(with_alpha(col, a_out * a_in), p.get("width", 5) * pulse / s)
    if p.get("dash"):
        pa.setPathEffect(skia.DashPathEffect.Make([18 / s, 12 / s], -(t * 40) / s))
    c.drawPath(path, stroke(with_alpha(INK, 0.5 * a_out * a_in), (p.get("width", 5) + 5) / s))
    c.drawPath(path, pa)
    c.restore()


# ------------------------------------------------------------------ aircraft (top-down)
def _jet_shape(kind):
    if kind == "bomber":       # straight-wing twin-jet bomber (Canberra-like silhouette)
        body = [(40, 0), (30, -4), (-30, -4), (-38, -2), (-38, 2), (-30, 4), (30, 4)]
        wing = [(10, -5), (6, -46), (-4, -46), (-8, -5), (-8, 5), (-4, 46), (6, 46), (10, 5)]
        tail = [(-26, -3), (-32, -16), (-38, -16), (-36, -3), (-36, 3), (-38, 16), (-32, 16), (-26, 3)]
        eng = [(-2, -17), (-2, 17)]
        return body, wing, tail, eng
    body = [(38, 0), (26, -4), (-28, -4), (-36, -2), (-36, 2), (-28, 4), (26, 4)]      # swept-wing fighter
    wing = [(10, -4), (-12, -30), (-20, -30), (-10, -4), (-10, 4), (-20, 30), (-12, 30), (10, 4)]
    tail = [(-24, -3), (-33, -13), (-38, -13), (-33, -3), (-33, 3), (-38, 13), (-33, 13), (-24, 3)]
    return body, wing, tail, []


def draw_jet(c, x, y, ang, s, kind="jet", t=0.0, col="#8a957f", roundel=True, shadow=True, alt=1.0):
    body, wing, tail, eng = _jet_shape(kind)
    base = rgb(col)
    if shadow:
        c.save(); c.translate(x + 26 * s * alt, y + 40 * s * alt); c.rotate(math.degrees(ang)); c.scale(s, s)
        sh = fill(with_alpha(rgb("#000000"), 0.22)); blur(sh, 3)
        for poly in (wing, tail, body):
            c.drawPath(path_from(poly), sh)
        c.restore()
    c.save(); c.translate(x, y); c.rotate(math.degrees(ang)); c.scale(s, s)
    # exhaust shimmer
    for i in range(3):
        ph = (t * 6 + i / 3) % 1
        c.drawCircle(-40 - ph * 30, (hash01(i, int(t * 6)) - 0.5) * 4, 3 + ph * 6, fill(with_alpha(rgb("#ffffff"), 0.35 * (1 - ph))))
    for poly, k in ((wing, 0.0), (tail, 0.05)):
        pth = path_from(poly)
        c.drawPath(pth, lin_grad((0, -40), (0, 40), [mix(base, rgb("#ffffff"), 0.15 + k), base, mix(base, rgb("#000000"), 0.15)]))
        c.drawPath(pth, stroke(INK, 1.6))
    for ex, ey in eng:
        c.drawOval(skia.Rect.MakeLTRB(ex - 14, ey - 4.5, ex + 14, ey + 4.5), fill(mix(base, rgb("#000000"), 0.25)))
        c.drawOval(skia.Rect.MakeLTRB(ex - 14, ey - 4.5, ex + 14, ey + 4.5), stroke(INK, 1.4))
    bp = path_from(body)
    c.drawPath(bp, lin_grad((0, -5), (0, 5), [mix(base, rgb("#ffffff"), 0.3), base]))
    c.drawPath(bp, stroke(INK, 1.6))
    c.drawOval(skia.Rect.MakeLTRB(14, -2.6, 26, 2.6), fill(rgb("#9fd3ee")))
    c.drawOval(skia.Rect.MakeLTRB(14, -2.6, 26, 2.6), stroke(INK, 1.0))
    if roundel:
        wy = 22 if kind == "jet" else 34
        wx = -10 if kind == "jet" else 0
        for sy in (-1, 1):
            for rr, cc in ((5, "#FF9933"), (3.4, "#ffffff"), (1.8, "#138808")):
                c.drawCircle(wx, sy * wy, rr, fill(rgb(cc)))
    c.restore()


def _path_pts(mv, cam, pts, curve=0.0, n=48):
    return mv._line_pts(cam, pts, curve, n)


def ov_jets(mv, c, pr, t, cam, p):
    """Formation fly-over along pts (lon/lat). p: pts, travel, n, kind jet|bomber, size, gap (s), spacing (px),
    delay, contrail, drop=[(frac, ...)] (bomb release fractions; draws falling bombs)."""
    a_in, a_out = _fade(pr, t, 0.05, 0.2)
    if a_out <= 0:
        return
    P = _path_pts(mv, cam, p["pts"], p.get("curve", 0.0))
    n = p.get("n", 2)
    s = p.get("size", 1.3) * _zs(cam, p)
    travel = p.get("travel", 2.0)
    for k in range(n):
        u = (t - pr["t0"] - p.get("delay", 0.0) - k * p.get("gap", 0.12)) / travel
        if u < 0 or u > 1.05:
            continue
        u = clamp(u)
        pts, pe, ang = mv._partial(P, ease(p.get("ease", "lin"), u))
        side = (k - (n - 1) / 2) * p.get("spacing", 70) * s
        ox, oy = -math.sin(ang) * side, math.cos(ang) * side
        back = abs(k - (n - 1) / 2) * 34 * s
        x, y = pe[0] + ox - math.cos(ang) * back, pe[1] + oy - math.sin(ang) * back
        if p.get("contrail", True):
            for j in range(10):
                d = (j + 1) * 16 * s
                c.drawCircle(x - math.cos(ang) * d, y - math.sin(ang) * d, (3 + j * 0.9) * s,
                             fill(with_alpha(rgb("#ffffff"), 0.32 * (1 - j / 10) * a_out)))
        draw_jet(c, x, y, ang, s, p.get("type", "jet"), t + k, p.get("color", "#8a957f" if p.get("type") != "bomber" else "#9aa3ab"))
    for dr in p.get("bombs", []):            # (lon, lat, t_rel) falling bomb dots shrinking onto a target
        lon, lat, tr = dr
        bu = (t - pr["t0"] - tr) / 0.5
        if 0 <= bu <= 1:
            bx, by = mv.proj(cam, lon, lat)
            r = lerp(9, 3, bu) * s
            c.drawCircle(bx - (1 - bu) * 30, by - (1 - bu) * 50, r, fill(INK))


# ------------------------------------------------------------------ explosions + smoke
def ov_boom(mv, c, pr, t, cam, p):
    """Explosion at (lon, lat) at t0+delay: flash, fireball, shockwave, debris; then smoke (+ fire) until t1."""
    a_in, a_out = _fade(pr, t, 0.01, 0.6)
    if a_out <= 0:
        return
    x, y = mv.proj(cam, p["lon"], p["lat"])
    x += p.get("dx", 0); y += p.get("dy", 0)
    s = p.get("size", 1.0) * _zs(cam, p)
    te = t - pr["t0"] - p.get("delay", 0.0)
    if te < 0:
        return
    wind = p.get("wind", (26, -60))
    # smoke column
    if p.get("smoke", True):
        dark = rgb(p.get("smoke_color", "#3b3b40"))
        for i in range(int(min(te, 30) / 0.12) + 1):
            tb = i * 0.12
            age = te - tb
            life = 2.6
            if age < 0 or age > life:
                continue
            k = age / life
            jx = (hash01(i, "sx", p["lon"]) - 0.5) * 30 * s
            px = x + jx + wind[0] * age * s
            py = y + wind[1] * age * s
            r = (14 + 46 * math.sqrt(k)) * s
            al = 0.55 * (1 - k) * min(1.0, age / 0.2) * a_out
            c.drawCircle(px, py, r, fill(with_alpha(mix(dark, rgb("#8d8d92"), k * 0.8), al)))
    if p.get("fire", True) and te > 0.15:
        for i in range(6):
            fl = 0.6 + 0.4 * math.sin(t * 17 + i * 1.7)
            fx = x + (hash01(i, "fx") - 0.5) * 26 * s
            fy = y + (hash01(i, "fy") - 0.5) * 12 * s
            r = (10 + 8 * hash01(i, "fr")) * s * fl
            c.drawCircle(fx, fy - r * 0.4, r, rad_grad((fx, fy - r * 0.4), r, [with_alpha(rgb("#fff3b0"), 0.95 * a_out), with_alpha(rgb("#ff8a1e"), 0.8 * a_out), with_alpha(rgb("#d1301a"), 0)], [0, 0.45, 1]))
    if te < 0.9:
        k = te / 0.9
        # shockwave
        c.drawCircle(x, y, (20 + 220 * ease("out", k)) * s, stroke(with_alpha(rgb("#ffffff"), 0.7 * (1 - k)), (10 * (1 - k) + 1) * s))
        # fireball
        fr = (30 + 70 * ease("out", min(1.0, k * 2))) * s * (1 - 0.4 * k)
        c.drawCircle(x, y, fr, rad_grad((x, y), fr, [with_alpha(rgb("#fffbe0"), 1 - k), with_alpha(rgb("#ffb43a"), 0.95 * (1 - k)),
                                                       with_alpha(rgb("#e2421b"), 0.8 * (1 - k)), with_alpha(rgb("#e2421b"), 0)], [0, 0.3, 0.7, 1]))
        for i in range(14):
            an = hash01(i, "d", p["lon"]) * math.tau
            rr = (40 + 160 * hash01(i, "dr")) * ease("out", k) * s
            c.drawCircle(x + math.cos(an) * rr, y + math.sin(an) * rr * 0.8, (5 * (1 - k) + 1) * s, fill(with_alpha(INK, 1 - k)))
        if te < 0.12:
            c.drawColor(with_alpha(rgb("#fff6dc"), 0.35 * (1 - te / 0.12) * p.get("flash", 1.0)))


# ------------------------------------------------------------------ ships (top-down)
def draw_ship_td(c, x, y, ang, s, kind="frigate", t=0.0, moving=True, fire=0.0, flag=None):
    L = {"frigate": 62, "pfrigate": 66, "liner": 74, "patrol": 34, "caravel": 40}.get(kind, 60)
    Wd = {"frigate": 13, "pfrigate": 14, "liner": 17, "patrol": 9, "caravel": 12}.get(kind, 13)
    c.save(); c.translate(x, y); c.rotate(math.degrees(ang)); c.scale(s, s)
    if moving:
        for i in range(5):
            ph = (t * 1.2 + i / 5) % 1
            d = L * 0.9 + ph * 70
            sp = Wd * 0.6 + ph * 26
            al = 0.75 * (1 - ph)
            c.drawLine(-d, -sp, -d + 10, -sp + 3, stroke(with_alpha(rgb("#ffffff"), al), 3))
            c.drawLine(-d, sp, -d + 10, sp - 3, stroke(with_alpha(rgb("#ffffff"), al), 3))
        c.drawPath(path_from([(L * 0.95, 0), (-L * 1.6, -Wd * 1.3), (-L * 1.6, Wd * 1.3)]), fill(with_alpha(rgb("#ffffff"), 0.18)))
    sh = fill(with_alpha(rgb("#000000"), 0.25)); blur(sh, 3)
    hull = skia.Path()
    hull.moveTo(L, 0); hull.quadTo(L * 0.55, -Wd, L * 0.1, -Wd); hull.lineTo(-L * 0.9, -Wd * 0.92)
    hull.quadTo(-L, -Wd * 0.8, -L, 0); hull.quadTo(-L, Wd * 0.8, -L * 0.9, Wd * 0.92); hull.lineTo(L * 0.1, Wd)
    hull.quadTo(L * 0.55, Wd, L, 0); hull.close()
    c.save(); c.translate(4, 6); c.drawPath(hull, sh); c.restore()
    if kind == "caravel":
        wood = rgb("#8a5a32")
        c.drawPath(hull, lin_grad((0, -Wd), (0, Wd), [mix(wood, rgb("#ffffff"), 0.15), wood])); c.drawPath(hull, stroke(INK, 2.2))
        for i in range(-3, 4):
            c.drawLine(-L * 0.85, i * Wd * 0.25, L * 0.7, i * Wd * 0.25, stroke(with_alpha(rgb("#000000"), 0.15), 1.2))
        for mx_, sw in ((L * 0.35, 1.0), (-L * 0.15, 1.25), (-L * 0.6, 0.8)):
            billow = 6 + 3 * math.sin(t * 2.2 + mx_)
            sail = skia.Path()
            sail.moveTo(mx_, -Wd * 1.6 * sw); sail.quadTo(mx_ + billow, 0, mx_, Wd * 1.6 * sw)
            sail.lineTo(mx_ - 6, Wd * 1.6 * sw); sail.quadTo(mx_ - 6 + billow, 0, mx_ - 6, -Wd * 1.6 * sw); sail.close()
            c.drawPath(sail, fill(rgb("#f6efdc"))); c.drawPath(sail, stroke(INK, 1.6))
            c.drawLine(mx_ - 1, -Wd * 0.5, mx_ - 1, Wd * 0.5, stroke(rgb("#c0392b"), 3))
            c.drawLine(mx_ - 4, -Wd * 0.15, mx_ + 2, -Wd * 0.15, stroke(rgb("#c0392b"), 2.4))
    elif kind == "liner":
        c.drawPath(hull, fill(rgb("#f4f1ea"))); c.drawPath(hull, stroke(INK, 2.2))
        c.drawRRect(rrect(-L * 0.6, -Wd * 0.6, L * 1.05, Wd * 1.2, 6), fill(rgb("#e6dfd2"))); c.drawRRect(rrect(-L * 0.6, -Wd * 0.6, L * 1.05, Wd * 1.2, 6), stroke(INK, 1.6))
        for i in range(6):
            bx = -L * 0.55 + i * L * 0.17
            for sy in (-1, 1):
                c.drawRRect(rrect(bx, sy * Wd * 0.78 - 2.5, L * 0.12, 5, 2.5), fill(rgb("#e85d3a")))
        for fx in (-L * 0.15, L * 0.12):
            c.drawOval(skia.Rect.MakeLTRB(fx - 7, -6, fx + 7, 6), fill(rgb("#d63a2f"))); c.drawOval(skia.Rect.MakeLTRB(fx - 7, -6, fx + 7, 6), stroke(INK, 1.6))
            c.drawOval(skia.Rect.MakeLTRB(fx - 4, -3.5, fx + 4, 3.5), fill(INK))
    else:
        dark = kind == "pfrigate"
        base = rgb("#7a8590" if not dark else "#5f6870")
        c.drawPath(hull, lin_grad((0, -Wd), (0, Wd), [mix(base, rgb("#ffffff"), 0.15), base])); c.drawPath(hull, stroke(INK, 2.2))
        c.drawRRect(rrect(-L * 0.45, -Wd * 0.55, L * 0.6, Wd * 1.1, 4), fill(mix(base, rgb("#ffffff"), 0.28)))
        c.drawRRect(rrect(-L * 0.45, -Wd * 0.55, L * 0.6, Wd * 1.1, 4), stroke(INK, 1.5))
        c.drawOval(skia.Rect.MakeLTRB(-L * 0.25, -5, -L * 0.05, 5), fill(rgb("#2d3238")))
        for gx in ((L * 0.45, 1), (-L * 0.7, -1)):
            c.drawCircle(gx[0], 0, Wd * 0.45, fill(mix(base, rgb("#000000"), 0.2))); c.drawCircle(gx[0], 0, Wd * 0.45, stroke(INK, 1.4))
            c.drawLine(gx[0], 0, gx[0] + gx[1] * Wd * 1.1, 0, stroke(INK, 3))
    if flag:
        waving_flag(c, flag, -L * 0.98, -Wd * 0.5 - 14, 22, 14, t, amp=2, strips=6)
    c.restore()
    if fire > 0:
        for i in range(5):
            fl = 0.6 + 0.4 * math.sin(t * 15 + i * 2.1)
            fx = x + (hash01(i, "sf") - 0.5) * L * s
            fy = y + (hash01(i, "sg") - 0.5) * Wd * s
            r = (8 + 6 * hash01(i, "sr")) * s * fl * fire
            c.drawCircle(fx, fy, r, rad_grad((fx, fy), r, [with_alpha(rgb("#fff3b0"), 0.95), with_alpha(rgb("#ff7a1a"), 0.85), with_alpha(rgb("#c62d17"), 0)], [0, 0.5, 1]))


def ov_ship(mv, c, pr, t, cam, p):
    """Top-down ship. p: kind frigate|pfrigate|liner|patrol, lon/lat or pts+travel (+delay, ease), size, flag,
    fire_at (s after t0), aground_at (s: drifts to a stop and lists), angle (deg, when static), smoke."""
    a_in, a_out = _fade(pr, t, 0.3, 0.3)
    if a_out <= 0:
        return
    s = p.get("size", 1.0) * _zs(cam, p)
    te = t - pr["t0"]
    if "pts" in p:
        P = _path_pts(mv, cam, p["pts"], p.get("curve", 0.0))
        ag = p.get("aground_at")
        tt = te - p.get("delay", 0.0)
        if ag is not None and tt > ag:
            stop = ag + 0.6
            u_ag = clamp(ag / p.get("travel", 3.0))
            extra = 0.05 * ease("out", clamp((tt - ag) / 0.6))
            u = clamp(u_ag + extra)
        else:
            u = clamp(tt / p.get("travel", 3.0))
        pts, pe, ang = mv._partial(P, ease(p.get("ease", "lin"), u))
        x, y = pe
        moving = 0 < u < 1 and not (ag is not None and tt > ag + 0.6)
    else:
        x, y = mv.proj(cam, p["lon"], p["lat"])
        ang = math.radians(p.get("angle", 0.0))
        moving = p.get("moving", False)
    if p.get("aground_at") is not None and te - p.get("delay", 0.0) > p["aground_at"]:
        k = ease("out", clamp((te - p.get("delay", 0.0) - p["aground_at"]) / 0.8))
        ang += math.radians(p.get("list_deg", 24)) * k
    fire = 0.0
    if p.get("fire_at") is not None and te > p["fire_at"]:
        fire = clamp((te - p["fire_at"]) / 0.3)
    c.save(); c.saveLayerAlpha(None, int(255 * a_out * a_in))
    if fire > 0 and p.get("smoke", True):
        for i in range(int(min(te - p["fire_at"], 20) / 0.14) + 1):
            age = te - p["fire_at"] - i * 0.14
            if age < 0 or age > 2.4:
                continue
            k = age / 2.4
            c.drawCircle(x + 24 * age * s + (hash01(i, "q") - 0.5) * 16 * s, y - 52 * age * s, (10 + 34 * math.sqrt(k)) * s,
                         fill(with_alpha(mix(rgb("#34343a"), rgb("#8d8d92"), k), 0.5 * (1 - k))))
    draw_ship_td(c, x, y, ang, s, p.get("type", "frigate"), t + hash01(p.get("type"), p.get("seed", 0)) * 5, moving, fire, p.get("flag"))
    c.restore(); c.restore()
    if p.get("label"):
        mv._label_box(c, p["label"], x, y, p.get("side", "right"), a_out * a_in, p.get("label_size", 34), rgb(p.get("color", "#FFD45A")))


# ------------------------------------------------------------------ small helmet balls (troops, police, crowds)
def draw_mini_ball(c, x, y, r, ball, hat=None, facing=1, t=0.0, expr="neutral", alpha=1.0, hat_opts=None):
    if alpha <= 0.01:
        return
    c.save(); c.translate(x, y)
    if alpha < 0.999:
        c.saveLayerAlpha(None, int(255 * alpha))
    sh = fill(with_alpha(rgb("#000000"), 0.28)); blur(sh, r * 0.12)
    c.drawOval(skia.Rect.MakeXYWH(-r * 0.8, r * 0.82, r * 1.6, r * 0.3), sh)
    img = load_image(ROOT / "assets/gold" / f"{ball}.png")
    draw_image_rect(c, img, skia.Rect.MakeLTRB(-r, -r, r, r))
    c.save(); c.scale(facing, 1)
    for ex in (-0.26, 0.30):
        rect = skia.Rect.MakeXYWH((ex + 0.08) * r - 0.15 * r, -0.30 * r, 0.30 * r, 0.38 * r)
        c.drawOval(rect, fill(rgb("#ffffff"))); c.drawOval(rect, stroke(INK, 0.06 * r))
        c.drawCircle((ex + 0.13) * r, -0.08 * r, 0.085 * r, fill(INK))
        if expr in ("angry", "determined"):
            c.drawLine((ex - 0.06) * r, -0.40 * r + (0.06 * r if ex < 0 else 0), (ex + 0.24) * r, -0.40 * r + (0 if ex < 0 else 0.06 * r), stroke(INK, 0.08 * r))
    if hat:
        A.draw_hat(c, hat, r, 1, hat_opts)
    c.restore()
    if alpha < 0.999:
        c.restore()
    c.restore()


def _formation(n, rows, spacing, seed):
    cols = max(1, math.ceil(n / rows))
    out = []
    for i in range(n):
        rI, cI = i % rows, i // rows
        jx = (hash01(i, "fx", seed) - 0.5) * spacing * 0.35
        jy = (hash01(i, "fy", seed) - 0.5) * spacing * 0.35
        out.append((-cI * spacing + jx, (rI - (rows - 1) / 2) * spacing * 0.85 + jy))
    return out


def ov_troops(mv, c, pr, t, cam, p):
    """Marching group of small helmet balls from src to dst (lon/lat). p: ball, n, rows, size (r px), travel,
    delay, hat, hat_opts, expr, spacing, fade_at (s: fade out, e.g. retreat/death handled off-screen), stagger."""
    a_in, a_out = _fade(pr, t, 0.2, 0.3)
    if a_out <= 0:
        return
    r = p.get("size", 20) * _zs(cam, p)
    x0, y0 = _P(mv, cam, p["src"])
    x1, y1 = _P(mv, cam, p.get("dst", p["src"]))
    tt = t - pr["t0"] - p.get("delay", 0.0)
    u = 1.0 if pr["instant"] else ease(p.get("ease", "io"), clamp(tt / p.get("travel", 2.0)))
    hx, hy = x1 - x0, y1 - y0
    d = math.hypot(hx, hy) or 1.0
    ang = math.atan2(hy, hx) if d > 1 else math.radians(p.get("angle", 0))
    facing = p.get("facing", 1 if math.cos(ang) >= 0 else -1)
    cx, cy = lerp(x0, x1, u), lerp(y0, y1, u)
    n = p.get("n", 9)
    form = _formation(n, p.get("rows", 3), p.get("spacing", 2.4) * r, p.get("seed", 0))
    moving = 0 < u < 1
    fade = 1.0
    if p.get("fade_at") is not None:
        fade = 1 - clamp((t - pr["t0"] - p["fade_at"]) / 0.8)
    ca, sa = math.cos(ang), math.sin(ang)
    items = []
    for i, (fx, fy) in enumerate(form):
        pop = 1.0 if pr["instant"] else ease_out_back(clamp((t - pr["t0"] - p.get("delay", 0.0) * 0 - i * p.get("stagger", 0.03)) / 0.3), 2.2)
        if pop <= 0:
            continue
        ox, oy = fx * ca - fy * sa, fx * sa + fy * ca
        ph = t * 9 + hash01(i, "ph") * 6
        hop = abs(math.sin(ph)) * r * 0.35 if moving else abs(math.sin(t * 2 + i)) * r * 0.05
        items.append((cy + oy, cx + ox, cy + oy - hop, pop, i))
    items.sort()
    for _, px, py, pop, i in items:
        draw_mini_ball(c, px, py, r * pop, p.get("ball", "india"), p.get("hat", "brodie"), facing, t,
                       p.get("expr", "determined"), a_out * fade * a_in, p.get("hat_opts"))
    if p.get("banner"):
        bx, by = cx + 8, cy - r * 3.2
        c.drawLine(bx, by, bx, by + r * 2.6, stroke(INK, 3))
        waving_flag(c, p["banner"], bx, by, r * 2.0, r * 1.3, t)


def ov_tracers(mv, c, pr, t, cam, p):
    """Gunfire: tracer streaks from around src toward dst with muzzle flashes. p: src, dst, rate (per s),
    spread (px), color, dur_each, both (fire back from dst too)."""
    a_in, a_out = _fade(pr, t, 0.1, 0.3)
    if a_out <= 0:
        return
    sx, sy = _P(mv, cam, p["src"]); dx, dy = _P(mv, cam, p["dst"])
    rate = p.get("rate", 10)
    spread = p.get("spread", 60) * _zs(cam, p)
    col = rgb(p.get("color", "#ffe066"))
    te = t - pr["t0"]
    dur = p.get("dur_each", 0.28)
    pairs = [((sx, sy), (dx, dy), 0)] + ([((dx, dy), (sx, sy), 1)] if p.get("both") else [])
    for (ax, ay), (bx, by), side in pairs:
        k0 = int(max(0.0, te - dur) * rate)
        k1 = int(te * rate) + 1
        for k in range(k0, k1):
            tb = k / rate + hash01(k, side, "j") / rate
            age = te - tb
            if age < 0 or age > dur:
                continue
            u = age / dur
            ox = (hash01(k, side, "ox") - 0.5) * spread; oy = (hash01(k, side, "oy") - 0.5) * spread * 0.7
            tx = (hash01(k, side, "tx") - 0.5) * spread; ty = (hash01(k, side, "ty") - 0.5) * spread * 0.7
            x0_, y0_ = ax + ox, ay + oy
            x1_, y1_ = bx + tx, by + ty
            hx, hy = lerp(x0_, x1_, u), lerp(y0_, y1_, u)
            tlx, tly = lerp(x0_, x1_, max(0, u - 0.18)), lerp(y0_, y1_, max(0, u - 0.18))
            c.drawLine(tlx, tly, hx, hy, stroke(with_alpha(col, 0.95 * a_out), 3.2))
            c.drawLine(tlx, tly, hx, hy, stroke(with_alpha(rgb("#ffffff"), 0.8 * a_out), 1.2))
            if u < 0.25:
                fr = 10 * (1 - u / 0.25)
                c.drawCircle(x0_, y0_, fr, rad_grad((x0_, y0_), fr, [with_alpha(rgb("#fffbe0"), a_out), with_alpha(rgb("#ffb43a"), 0)]))
            if u > 0.9:
                c.drawCircle(x1_, y1_, 6, fill(with_alpha(rgb("#ffd27a"), 0.8 * a_out)))


# ------------------------------------------------------------------ ground features
def ov_mast(mv, c, pr, t, cam, p):
    """Radio mast with signal arcs; at kill_at (s) it is hit, topples and smokes. p: lon, lat, size, label."""
    a_in, a_out = _fade(pr, t, 0.3, 0.3)
    if a_out <= 0:
        return
    x, y = mv.proj(cam, p["lon"], p["lat"])
    s = p.get("size", 1.0) * _zs(cam, p)
    te = t - pr["t0"]
    ka = p.get("kill_at")
    dead = ka is not None and te >= ka
    fall = ease("inq", clamp((te - ka) / 0.7)) if dead else 0.0
    c.save(); c.translate(x, y); c.scale(s, s); c.saveLayerAlpha(None, int(255 * a_out * a_in))
    sh = fill(with_alpha(rgb("#000000"), 0.3)); blur(sh, 3)
    c.drawOval(skia.Rect.MakeXYWH(-26, -6, 52, 12), sh)
    c.drawRRect(rrect(-24, -18, 30, 18, 3), fill(rgb("#d9d2c3"))); c.drawRRect(rrect(-24, -18, 30, 18, 3), stroke(INK, 2))
    c.save(); c.translate(14, 0); c.rotate(78 * fall)
    tower = path_from([(-9, 0), (0, -110), (9, 0)])
    c.drawPath(tower, stroke(INK, 5)); c.drawPath(tower, stroke(rgb("#c8402f"), 2.5))
    for i in range(1, 6):
        yy = -i * 18; w = 9 * (1 - i / 6.1)
        c.drawLine(-w, yy, w, yy, stroke(INK, 2))
    c.drawCircle(0, -112, 4, fill(rgb("#ff4d4d")))
    c.restore()
    if not dead:
        for k in range(3):
            ph = ((te * 1.2) + k / 3) % 1
            rr = 16 + ph * 60
            for sgn in (-1, 1):
                arc = skia.Path(); arc.addArc(skia.Rect.MakeLTRB(14 - rr, -112 - rr, 14 + rr, -112 + rr), -90 + sgn * 50 - 25, 50)
                c.drawPath(arc, stroke(with_alpha(rgb("#ffffff"), 0.85 * (1 - ph)), 3.5))
    c.restore(); c.restore()
    if p.get("label") and not dead:
        mv._label_box(c, p["label"], x, y, p.get("side", "right"), a_out * a_in, p.get("label_size", 34), rgb(p.get("color", "#FFD45A")))


def ov_runway(mv, c, pr, t, cam, p):
    """Airstrip between two lon/lat ends; craters appear at given times. p: a, b, width (px), craters=[(frac, t_rel)]."""
    a_in, a_out = _fade(pr, t, 0.4, 0.3)
    if a_out <= 0:
        return
    x0, y0 = _P(mv, cam, p["a"]); x1, y1 = _P(mv, cam, p["b"])
    wpx = p.get("width", 26) * _zs(cam, p)
    ang = math.atan2(y1 - y0, x1 - x0)
    L = math.hypot(x1 - x0, y1 - y0)
    c.save(); c.translate(x0, y0); c.rotate(math.degrees(ang)); c.saveLayerAlpha(None, int(255 * a_out * a_in))
    c.drawRRect(rrect(-6, -wpx / 2 - 4, L + 12, wpx + 8, 6), fill(with_alpha(rgb("#e8e2d0"), 0.9)))
    c.drawRRect(rrect(0, -wpx / 2, L, wpx, 4), fill(rgb("#4a4d52"))); c.drawRRect(rrect(0, -wpx / 2, L, wpx, 4), stroke(INK, 2))
    dash = stroke(rgb("#f4f4f0"), max(1.5, wpx * 0.08), cap="butt")
    dash.setPathEffect(skia.DashPathEffect.Make([wpx * 0.9, wpx * 0.7], 0))
    c.drawLine(wpx * 0.6, 0, L - wpx * 0.6, 0, dash)
    te = t - pr["t0"]
    for frac, tr in p.get("craters", []):
        if te >= tr:
            k = ease_out_back(clamp((te - tr) / 0.25), 2)
            cx = frac * L
            rr = wpx * 0.55 * k
            c.drawCircle(cx, 0, rr * 1.3, fill(with_alpha(rgb("#2a2420"), 0.5)))
            c.drawCircle(cx, 0, rr, fill(rgb("#1b1714")))
            c.drawCircle(cx, 0, rr, stroke(rgb("#6b5a48"), 2))
    c.restore(); c.restore()
    if p.get("label"):
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        mv._label_box(c, p["label"], mx, my, p.get("side", "below"), a_out * a_in, p.get("label_size", 34), rgb(p.get("color", "#FFD45A")))


def ov_house(mv, c, pr, t, cam, p):
    """Little houses / a town cluster. p: lon, lat, n, spread, size, seed, color."""
    a_in, a_out = _fade(pr, t, 0.3, 0.3)
    if a_out <= 0:
        return
    x0, y0 = mv.proj(cam, p["lon"], p["lat"])
    s = p.get("size", 1.0) * _zs(cam, p)
    for i in range(p.get("n", 5)):
        pop = 1.0 if pr["instant"] else ease_out_back(clamp((t - pr["t0"] - i * 0.06) / 0.3), 2.4)
        if pop <= 0:
            continue
        ang = hash01(i, "ha", p.get("seed", 0)) * math.tau
        rr = math.sqrt(hash01(i, "hr", p.get("seed", 0))) * p.get("spread", 40) * s
        x, y = x0 + math.cos(ang) * rr, y0 + math.sin(ang) * rr * 0.7
        k = 14 * s * pop
        c.save(); c.translate(x, y); c.saveLayerAlpha(None, int(255 * a_out))
        c.drawRect(skia.Rect.MakeLTRB(-k, -k * 1.2, k, 0), fill(rgb("#f2ead8"))); c.drawRect(skia.Rect.MakeLTRB(-k, -k * 1.2, k, 0), stroke(INK, 1.6))
        roof = path_from([(-k * 1.25, -k * 1.1), (0, -k * 2.1), (k * 1.25, -k * 1.1)])
        c.drawPath(roof, fill(rgb(p.get("color", "#c8553d")))); c.drawPath(roof, stroke(INK, 1.6))
        c.drawRect(skia.Rect.MakeLTRB(-k * 0.25, -k * 0.6, k * 0.25, 0), fill(rgb("#6b4529")))
        c.restore(); c.restore()


def ov_badge(mv, c, pr, t, cam, p):
    """Round map badge with a big emoji-like glyph/text (e.g. a crossed-swords battle marker). p: lon, lat, text, color."""
    a_in, a_out = _fade(pr, t, 0.3, 0.3)
    if a_out <= 0:
        return
    x, y = mv.proj(cam, p["lon"], p["lat"])
    r = p.get("r", 40) * ease_out_back(a_in, 2.4)
    col = rgb(p.get("color", "#d7263d"))
    c.save(); c.saveLayerAlpha(None, int(255 * a_out))
    ph = (t * 1.1) % 1
    c.drawCircle(x, y, r * (1 + ph * 1.2), stroke(with_alpha(col, 0.6 * (1 - ph)), 4))
    c.drawCircle(x, y, r, fill(col)); c.drawCircle(x, y, r, stroke(rgb("#ffffff"), 4)); c.drawCircle(x, y, r + 3, stroke(INK, 2))
    if p.get("swords", True):
        for sgn in (-1, 1):
            c.save(); c.translate(x, y); c.rotate(45 * sgn)
            c.drawLine(0, -r * 0.62, 0, r * 0.5, stroke(rgb("#ffffff"), r * 0.13))
            c.drawLine(-r * 0.22, r * 0.3, r * 0.22, r * 0.3, stroke(rgb("#ffffff"), r * 0.11))
            c.restore()
    if p.get("text"):
        draw_text(c, p["text"], x, y + r * 0.35, "cap", r * 0.9, rgb("#ffffff"), "center")
    c.restore(); c.restore()


def ov_flowers(mv, c, pr, t, cam, p):
    """Red carnations popping up around (lon, lat) (Lisbon, April 1974). p: n, spread, size."""
    a_in, a_out = _fade(pr, t, 0.3, 0.3)
    if a_out <= 0:
        return
    x0, y0 = mv.proj(cam, p["lon"], p["lat"])
    s = p.get("size", 1.0) * _zs(cam, p)
    for i in range(p.get("n", 14)):
        pop = ease_out_back(clamp((t - pr["t0"] - i * p.get("stagger", 0.05)) / 0.3), 2.6)
        if pop <= 0:
            continue
        ang = hash01(i, "fa") * math.tau
        rr = math.sqrt(hash01(i, "fr")) * p.get("spread", 120) * s
        x, y = x0 + math.cos(ang) * rr, y0 + math.sin(ang) * rr * 0.75
        k = 16 * s * pop
        sway = math.sin(t * 2 + i) * 4
        c.save(); c.translate(x, y); c.saveLayerAlpha(None, int(255 * a_out))
        c.drawLine(0, 0, sway * 0.5, -k * 2.2, stroke(rgb("#2f7d32"), 3 * s))
        c.drawOval(skia.Rect.MakeXYWH(-k * 0.6 + sway * 0.3, -k * 1.4, k * 0.5, k * 0.25), fill(rgb("#3d9a40")))
        cx, cy = sway * 0.6, -k * 2.4
        for j in range(9):
            a = j * math.tau / 9 + i
            c.drawCircle(cx + math.cos(a) * k * 0.45, cy + math.sin(a) * k * 0.35, k * 0.42, fill(rgb("#d7263d" if j % 2 else "#e8434f")))
        c.drawCircle(cx, cy, k * 0.4, fill(rgb("#b81d2f")))
        c.drawCircle(cx, cy, k * 0.95, stroke(with_alpha(INK, 0.6), 1.5))
        c.restore(); c.restore()


def ov_hatfly(mv, c, pr, t, cam, p):
    """A hat flying off and away from (lon, lat) (e.g. a regime toppling). p: hat, hat_opts, r, dx, dy."""
    te = t - pr["t0"]
    if te < 0 or te > 1.6:
        return
    x, y = mv.proj(cam, p["lon"], p["lat"])
    k = te / 1.6
    r = p.get("r", 60)
    hx = x + p.get("dx", 420) * ease("in", k)
    hy = y - r * 0.2 - 520 * math.sin(k * math.pi * 0.7) + 300 * k * k
    c.save(); c.translate(hx, hy); c.rotate(540 * k)
    c.saveLayerAlpha(None, int(255 * (1 - clamp((k - 0.75) / 0.25))))
    c.translate(0, r * 0.9)
    A.draw_hat(c, p.get("hat", "homburg"), r, 1, p.get("hat_opts"))
    c.restore(); c.restore()


# ------------------------------------------------------------------ 1904 navies (top-down, period shapes)
def draw_ship_1904(c, x, y, ang, s, kind="predread", t=0.0, moving=True, flag=None, hull=None, lamp=0.0, fire=0.0,
                   sink=0.0, alpha=1.0):
    """Top-down period warships and steam trawlers.
    kind: predread (two funnels, fore/aft turrets), cruiser (three funnels), tboat (long, low, narrow),
          trawler (small steam trawler: one tall funnel, mast, trailing net warp lines).
    hull: colour override. lamp: masthead light glow (night). sink 0..1: lists, settles, fades in a ring of foam."""
    spec = {"predread": (70, 15, "#1d1f24", "#d9b65a"), "cruiser": (64, 11, "#5c6670", "#c9b27a"),
            "tboat": (44, 6, "#2a2d33", "#3a3d42"), "trawler": (26, 8, "#3b2a22", "#2b2b2f"),
            "frigate": (64, 12, "#1c1a18", "#2b2b2f"), "corvette": (52, 10, "#221f1c", "#2b2b2f")}
    L, Wd, hc, fc = spec.get(kind, spec["predread"])
    hc = hull or hc
    if alpha <= 0.01:
        return
    c.save(); c.translate(x, y); c.rotate(math.degrees(ang)); c.scale(s, s)
    if alpha < 0.999:
        c.saveLayerAlpha(None, int(255 * alpha))
    if sink > 0:
        k = sink
        c.drawCircle(0, 0, (L * 0.9) * (0.6 + 0.6 * k), stroke(with_alpha(rgb("#e8f4f6"), 0.6 * (1 - k)), 3 + 4 * (1 - k)))
        for i in range(8):
            an = i / 8 * math.tau + t * 0.6
            rr = L * (0.5 + 0.5 * k)
            c.drawCircle(math.cos(an) * rr, math.sin(an) * rr * 0.6, 3 + 3 * hash01(i, "bb"), fill(with_alpha(rgb("#ffffff"), 0.55 * (1 - k))))
        c.scale(1 - 0.35 * k, 1 - 0.55 * k)
    if moving and sink <= 0:
        for i in range(6):
            ph = (t * 1.1 + i / 6) % 1
            d = L * 0.85 + ph * 80
            sp = Wd * 0.7 + ph * 30
            al = 0.6 * (1 - ph)
            c.drawLine(-d, -sp, -d + 12, -sp + 3, stroke(with_alpha(rgb("#ffffff"), al), 2.6))
            c.drawLine(-d, sp, -d + 12, sp - 3, stroke(with_alpha(rgb("#ffffff"), al), 2.6))
        c.drawPath(path_from([(L * 0.95, 0), (-L * 1.7, -Wd * 1.4), (-L * 1.7, Wd * 1.4)]), fill(with_alpha(rgb("#ffffff"), 0.14)))
        c.drawPath(path_from([(L * 1.05, 0), (L * 0.75, -Wd * 0.9), (L * 0.75, Wd * 0.9)]), fill(with_alpha(rgb("#ffffff"), 0.25)))
    hp = skia.Path()
    if kind == "trawler":
        hp.moveTo(L, 0); hp.quadTo(L * 0.7, -Wd, L * 0.1, -Wd); hp.quadTo(-L, -Wd, -L, 0)
        hp.quadTo(-L, Wd, L * 0.1, Wd); hp.quadTo(L * 0.7, Wd, L, 0)
    else:
        hp.moveTo(L, 0); hp.quadTo(L * 0.6, -Wd, L * 0.15, -Wd); hp.lineTo(-L * 0.85, -Wd * 0.9)
        hp.quadTo(-L, -Wd * 0.75, -L, 0); hp.quadTo(-L, Wd * 0.75, -L * 0.85, Wd * 0.9); hp.lineTo(L * 0.15, Wd)
        hp.quadTo(L * 0.6, Wd, L, 0)
    hp.close()
    sh = fill(with_alpha(rgb("#000000"), 0.3)); blur(sh, 3)
    c.save(); c.translate(3, 5); c.drawPath(hp, sh); c.restore()
    hcol = rgb(hc)
    c.drawPath(hp, lin_grad((0, -Wd), (0, Wd), [mix(hcol, rgb("#ffffff"), 0.22), hcol]))
    c.drawPath(hp, stroke(INK, 2.0))
    if kind in ("frigate", "corvette"):
        _sail_deck(c, L, Wd, hcol, t, moving, sink)
    elif kind == "trawler":
        c.drawRRect(rrect(-L * 0.55, -Wd * 0.55, L * 0.75, Wd * 1.1, 3), fill(rgb("#a8743f")))
        c.drawRRect(rrect(-L * 0.55, -Wd * 0.55, L * 0.75, Wd * 1.1, 3), stroke(INK, 1.2))
        c.drawCircle(-L * 0.05, 0, Wd * 0.42, fill(rgb("#c23b22"))); c.drawCircle(-L * 0.05, 0, Wd * 0.42, stroke(INK, 1.2))
        c.drawCircle(-L * 0.05, 0, Wd * 0.2, fill(INK))
        c.drawCircle(L * 0.5, 0, 2.2, fill(rgb("#d8c9a0")))
        if moving:                                       # trawl warps astern
            for sgn in (-1, 1):
                c.drawLine(-L, sgn * Wd * 0.5, -L * 3.2, sgn * Wd * 1.8, stroke(with_alpha(rgb("#f0e6c8"), 0.55), 1.3))
    else:
        deck = mix(hcol, rgb("#c9b48a"), 0.55)
        c.drawRRect(rrect(-L * 0.62, -Wd * 0.62, L * 1.05, Wd * 1.24, 5), fill(deck))
        c.drawRRect(rrect(-L * 0.62, -Wd * 0.62, L * 1.05, Wd * 1.24, 5), stroke(INK, 1.3))
        if kind == "predread":
            for gx, d in ((L * 0.58, 1), (-L * 0.74, -1)):
                c.drawCircle(gx, 0, Wd * 0.62, fill(mix(hcol, rgb("#000000"), 0.1))); c.drawCircle(gx, 0, Wd * 0.62, stroke(INK, 1.4))
                for o in (-Wd * 0.22, Wd * 0.22):
                    c.drawLine(gx, o, gx + d * Wd * 1.5, o, stroke(INK, 2.6))
            funnels = (-L * 0.12, L * 0.18)
        elif kind == "cruiser":
            for gx, d in ((L * 0.62, 1), (-L * 0.76, -1)):
                c.drawCircle(gx, 0, Wd * 0.48, fill(mix(hcol, rgb("#000000"), 0.15))); c.drawCircle(gx, 0, Wd * 0.48, stroke(INK, 1.3))
                c.drawLine(gx, 0, gx + d * Wd * 1.3, 0, stroke(INK, 2.4))
            funnels = (-L * 0.25, 0.0, L * 0.25)
        else:
            funnels = (-L * 0.1, L * 0.15)
        for fx in funnels:
            fw = Wd * (0.36 if kind != "tboat" else 0.5)
            c.drawOval(skia.Rect.MakeLTRB(fx - fw * 1.3, -fw, fx + fw * 1.3, fw), fill(rgb(fc)))
            c.drawOval(skia.Rect.MakeLTRB(fx - fw * 1.3, -fw, fx + fw * 1.3, fw), stroke(INK, 1.2))
            c.drawOval(skia.Rect.MakeLTRB(fx - fw * 0.8, -fw * 0.6, fx + fw * 0.8, fw * 0.6), fill(INK))
    if flag:
        waving_flag(c, flag, -L * 0.98 - 20, -6 - Wd * 0.3, 22, 14, t, amp=2, strips=6)
    if alpha < 0.999:
        c.restore()
    c.restore()
    if moving and kind != "trawler" and sink <= 0:          # funnel smoke drifting astern
        for i in range(7):
            ph = (t * 0.7 + i / 7) % 1.0
            d = (10 + ph * 70) * s
            c.drawCircle(x - math.cos(ang) * d + 6 * s * ph, y - math.sin(ang) * d - 10 * s * ph, (5 + 12 * ph) * s,
                         fill(with_alpha(rgb("#3a3a40"), 0.32 * (1 - ph) * alpha)))
    if lamp > 0:
        r = 26 * s
        c.drawCircle(x, y, r, rad_grad((x, y), r, [with_alpha(rgb("#fff4c2"), 0.95 * lamp * alpha), with_alpha(rgb("#ffcf6a"), 0.35 * lamp * alpha), with_alpha(rgb("#ffcf6a"), 0)], [0, 0.25, 1]))
    if fire > 0:
        for i in range(5):
            fl = 0.6 + 0.4 * math.sin(t * 15 + i * 2.1)
            fx = x + (hash01(i, "sf") - 0.5) * L * s
            fy = y + (hash01(i, "sg") - 0.5) * Wd * s
            r = (8 + 6 * hash01(i, "sr")) * s * fl * fire
            c.drawCircle(fx, fy, r, rad_grad((fx, fy), r, [with_alpha(rgb("#fff3b0"), 0.95), with_alpha(rgb("#ff7a1a"), 0.85), with_alpha(rgb("#c62d17"), 0)], [0, 0.5, 1]))


def _sail_deck(c, L, Wd, hcol, t, moving, sink):
    """1850s steam frigate seen from above: white gun strake with ports, planked deck, funnel, three masts with yards
    and sails (set and bellied while under way, furled when at anchor), bowsprit."""
    strake = skia.Path()
    strake.moveTo(L * 0.92, 0); strake.quadTo(L * 0.58, -Wd * 0.86, L * 0.12, -Wd * 0.86); strake.lineTo(-L * 0.84, -Wd * 0.78)
    strake.quadTo(-L * 0.95, -Wd * 0.64, -L * 0.95, 0); strake.quadTo(-L * 0.95, Wd * 0.64, -L * 0.84, Wd * 0.78)
    strake.lineTo(L * 0.12, Wd * 0.86); strake.quadTo(L * 0.58, Wd * 0.86, L * 0.92, 0); strake.close()
    c.drawPath(strake, fill(rgb("#ece6d6")))
    for i in range(11):                                   # gun ports along both sides
        gx = -L * 0.72 + i * L * 0.13
        for sg in (-1, 1):
            c.drawRect(skia.Rect.MakeXYWH(gx - 1.6, sg * Wd * 0.80 - 1.3, 3.2, 2.6), fill(INK))
    deck = skia.Path()
    deck.moveTo(L * 0.80, 0); deck.quadTo(L * 0.52, -Wd * 0.66, L * 0.10, -Wd * 0.66); deck.lineTo(-L * 0.80, -Wd * 0.58)
    deck.quadTo(-L * 0.88, -Wd * 0.45, -L * 0.88, 0); deck.quadTo(-L * 0.88, Wd * 0.45, -L * 0.80, Wd * 0.58)
    deck.lineTo(L * 0.10, Wd * 0.66); deck.quadTo(L * 0.52, Wd * 0.66, L * 0.80, 0); deck.close()
    c.drawPath(deck, lin_grad((0, -Wd), (0, Wd), [rgb("#c9a774"), rgb("#9f7d4c")]))
    for j in range(-2, 3):                                # planking
        c.drawLine(-L * 0.82, j * Wd * 0.2, L * 0.62, j * Wd * 0.2, stroke(with_alpha(rgb("#6b4c2a"), 0.45), 0.8))
    c.drawPath(deck, stroke(INK, 1.1))
    c.drawLine(L * 0.92, 0, L * 1.42, 0, stroke(rgb("#5a3d22"), 2.2))          # bowsprit + jib boom
    c.drawLine(L * 1.42, 0, L * 0.30, 0, stroke(with_alpha(rgb("#2a1d12"), 0.6), 0.8))
    if moving:
        jib = path_from([(L * 1.40, 0), (L * 0.70, -Wd * 0.25), (L * 0.70, Wd * 0.85)])
        c.drawPath(jib, fill(with_alpha(rgb("#f6f1e2"), 0.92))); c.drawPath(jib, stroke(with_alpha(INK, 0.7), 0.9))
    fx = -L * 0.02                                        # funnel between fore and main mast
    c.drawOval(skia.Rect.MakeLTRB(fx - Wd * 0.34, -Wd * 0.30, fx + Wd * 0.34, Wd * 0.30), fill(rgb("#2b2b2f")))
    c.drawOval(skia.Rect.MakeLTRB(fx - Wd * 0.34, -Wd * 0.30, fx + Wd * 0.34, Wd * 0.30), stroke(INK, 1.0))
    c.drawOval(skia.Rect.MakeLTRB(fx - Wd * 0.20, -Wd * 0.17, fx + Wd * 0.20, Wd * 0.17), fill(INK))
    billow = 0.5 + 0.5 * math.sin(t * 1.7)
    for mx, span in ((L * 0.42, 1.55), (-L * 0.25, 1.75), (-L * 0.66, 1.35)):
        half = Wd * span
        if moving:                                        # square sails set, bellied forward
            for k_, off in enumerate((-2.6, 2.4)):
                sp = skia.Path()
                y0, y1 = -half * (1 - 0.08 * k_), half * (1 - 0.08 * k_)
                bx = mx + off + (5.5 + 1.5 * billow)
                sp.moveTo(mx + off, y0); sp.quadTo(bx, 0, mx + off, y1)
                sp.lineTo(mx + off - 3.0, y1 * 0.96); sp.quadTo(bx - 3.0, 0, mx + off - 3.0, y0 * 0.96); sp.close()
                c.drawPath(sp, lin_grad((mx, y0), (mx, y1), [rgb("#fbf8ee"), rgb("#ddd5c0"), rgb("#fbf8ee")], [0, 0.5, 1]))
                c.drawPath(sp, stroke(with_alpha(INK, 0.65), 0.8))
        else:                                             # yards squared, sails furled
            c.drawLine(mx, -half, mx, half, stroke(rgb("#4a3420"), 2.2))
            c.drawLine(mx + 1.3, -half * 0.92, mx + 1.3, half * 0.92, stroke(rgb("#efe7d2"), 1.6))
        c.drawCircle(mx, 0, 2.4, fill(rgb("#3a2716"))); c.drawCircle(mx, 0, 2.4, stroke(INK, 0.8))
    for i in range(3):                                    # stays fore and aft
        c.drawLine(L * 0.42 - i * L * 0.5, 0, L * 0.42 - i * L * 0.5 - L * 0.3, 0, stroke(with_alpha(INK, 0.4), 0.6))


def ov_fleet(mv, c, pr, t, cam, p):
    """Ships following a route in column. p: pts, n, kinds (list), travel, delay, spacing (px), ease, size, flag,
    lag {index: extra seconds behind}, slow {index: speed factor}, lamp, fire {index: s}, sink {index: s},
    static (stay at u0), u0 (start fraction), u1 (end fraction), side (px lateral offset per ship), label/label_i."""
    a_in, a_out = _fade(pr, t, 0.3, 0.3)
    if a_out <= 0:
        return
    P = _path_pts(mv, cam, p["pts"], p.get("curve", 0.0))
    seg = [math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]) for i in range(len(P) - 1)]
    tot = sum(seg) or 1.0
    s = p.get("size", 1.0) * _zs(cam, p)
    n = p.get("n", 4)
    kinds = p.get("kinds", ["predread"])
    te = t - pr["t0"] - p.get("delay", 0.0)
    u0, u1 = p.get("u0", 0.0), p.get("u1", 1.0)
    travel = p.get("travel", 3.0)
    spacing = p.get("spacing", 90) * s
    lag, slow = p.get("lag", {}), p.get("slow", {})
    for k in range(n):
        tk = te - lag.get(k, 0.0)
        uu = clamp(tk / travel) * slow.get(k, 1.0) if not p.get("static") else 0.0
        u = lerp(u0, u1, ease(p.get("ease", "lin"), clamp(uu)))
        u -= k * spacing / tot
        if u < -0.0001 and not p.get("show_behind", False):
            u = max(u, 0.0)
        _, pe, ang = mv._partial(P, clamp(u))
        side = p.get("side", 0.0) * (k % 2 * 2 - 1) * s if p.get("side") else 0.0
        x, y = pe[0] - math.sin(ang) * side, pe[1] + math.cos(ang) * side
        sk = p.get("sink", {}).get(k)
        sink = clamp((te - sk) / 1.6) if sk is not None and te > sk else 0.0
        fk = p.get("fire", {}).get(k)
        fire = clamp((te - fk) / 0.3) * (1 - sink) if fk is not None and te > fk else 0.0
        moving = (not p.get("static")) and 0 < uu < 1
        alpha = a_in * a_out * (1 - clamp((sink - 0.75) / 0.25))
        draw_ship_1904(c, x, y, ang, s, kinds[k % len(kinds)], t + k * 0.37, moving, p.get("flag"), p.get("hull"),
                       p.get("lamp", 0.0), fire, sink, alpha)
        if p.get("labels") and k in p["labels"] and alpha > 0.05:
            mv._label_box(c, p["labels"][k], x, y - 30 * s, p.get("side_label", "right"), alpha * a_out, p.get("label_size", 32),
                          rgb(p.get("color", "#FFD45A")))


def ov_night(mv, c, pr, t, cam, p):
    """Night grade over the map: multiply toward moonlit navy, a dark wash and a vignette. p: a (0..1),
    moon (sx, sy) for a soft moonlight bloom, or False."""
    a_in, a_out = _fade(pr, t, p.get("tin", 0.5), p.get("tout", 0.5))
    a = p.get("a", 0.7) * a_in * a_out
    if a <= 0.01:
        return
    m = skia.Paint(Color=with_alpha(rgb(p.get("tone", "#3d5288")), min(1.0, a * 1.1)))
    m.setBlendMode(skia.BlendMode.kMultiply)
    c.drawRect(skia.Rect.MakeWH(W, H), m)
    c.drawColor(with_alpha(rgb("#040916"), 0.42 * a))
    v = skia.Paint(AntiAlias=True)
    v.setShader(skia.GradientShader.MakeRadial(skia.Point(W / 2, H * 0.45), H * 0.75,
                [with_alpha(rgb("#000510"), 0.0), with_alpha(rgb("#000510"), 0.0), with_alpha(rgb("#000510"), 0.55 * a)],
                [0.0, 0.55, 1.0]))
    c.drawRect(skia.Rect.MakeWH(W, H), v)
    moon = p.get("moon", (820, 260))
    if moon:
        mx, my = moon
        g = skia.Paint(AntiAlias=True)
        g.setShader(skia.GradientShader.MakeRadial(skia.Point(mx, my), 760, [with_alpha(rgb("#b9c9ff"), 0.26 * a),
                    with_alpha(rgb("#b9c9ff"), 0)], None))
        g.setBlendMode(skia.BlendMode.kScreen)
        c.drawRect(skia.Rect.MakeWH(W, H), g)


def ov_searchlight(mv, c, pr, t, cam, p):
    """Searchlight beams from map points, sweeping. p: srcs [(lon,lat)], a0, a1 (deg, screen; 0 = right, 90 = down),
    speed, length (px), width (deg), on (s after t0 to switch on), lock (target (lon,lat): beams swing onto it)."""
    a_in, a_out = _fade(pr, t, 0.08, 0.3)
    if a_out <= 0:
        return
    te = t - pr["t0"]
    on = p.get("on", 0.0)
    if te < on:
        return
    flick = clamp((te - on) / 0.12) * (0.85 + 0.15 * (hash01(int(t * 30), "fl") > 0.15))
    L = p.get("length", 700) * _zs(cam, p)
    wdeg = p.get("width", 9)
    tgt = p.get("lock")
    for i, src in enumerate(p["srcs"]):
        x, y = _P(mv, cam, src)
        a0, a1 = p.get("a0", 200), p.get("a1", 340)
        ph = hash01(i, "sl") * 6.28
        ang = lerp(a0, a1, 0.5 + 0.5 * math.sin(te * p.get("speed", 1.1) + ph))
        if tgt is not None and te > p.get("lock_at", 99):
            tx, ty = _P(mv, cam, tgt)
            ta = math.degrees(math.atan2(ty - y, tx - x))
            k = smooth(clamp((te - p["lock_at"]) / 0.5))
            ang = lerp(ang, ta, k)
        r0, r1 = math.radians(ang - wdeg / 2), math.radians(ang + wdeg / 2)
        beam = path_from([(x, y), (x + math.cos(r0) * L, y + math.sin(r0) * L), (x + math.cos(r1) * L, y + math.sin(r1) * L)])
        g = skia.Paint(AntiAlias=True)
        g.setShader(skia.GradientShader.MakeRadial(skia.Point(x, y), L, [with_alpha(rgb("#fffbe6"), 0.75 * flick * a_out),
                    with_alpha(rgb("#e8f0ff"), 0.30 * flick * a_out), with_alpha(rgb("#e8f0ff"), 0)], [0, 0.45, 1]))
        g.setBlendMode(skia.BlendMode.kScreen)
        blur(g, 4)
        c.drawPath(beam, g)
        c.drawCircle(x, y, 14, rad_grad((x, y), 14, [with_alpha(rgb("#ffffff"), flick * a_out), with_alpha(rgb("#ffffff"), 0)]))
        ex, ey = x + math.cos(math.radians(ang)) * L * 0.92, y + math.sin(math.radians(ang)) * L * 0.92
        g2 = skia.Paint(AntiAlias=True)
        g2.setShader(skia.GradientShader.MakeRadial(skia.Point(ex, ey), L * 0.16, [with_alpha(rgb("#fffbe6"), 0.35 * flick * a_out), with_alpha(rgb("#fffbe6"), 0)], None))
        g2.setBlendMode(skia.BlendMode.kScreen)
        c.drawCircle(ex, ey, L * 0.16, g2)


def ov_gunfire(mv, c, pr, t, cam, p):
    """Ships firing on targets: muzzle flash at a source, a glowing shell streak, a splash or hit at the target.
    p: srcs, dsts (lon,lat lists), rate (per s), dur_each, spread (px), hit (fraction of shots that flash on hit)."""
    a_in, a_out = _fade(pr, t, 0.05, 0.3)
    if a_out <= 0:
        return
    te = t - pr["t0"]
    rate = p.get("rate", 6)
    dur = p.get("dur_each", 0.45)
    spread = p.get("spread", 40) * _zs(cam, p)
    S_ = [_P(mv, cam, q) for q in p["srcs"]]
    D_ = [_P(mv, cam, q) for q in p["dsts"]]
    k0, k1 = int(max(0.0, te - dur - 0.6) * rate), int(te * rate) + 1
    for k in range(k0, k1):
        tb = k / rate + hash01(k, "gj") / rate
        age = te - tb
        if age < 0 or age > dur + 0.6:
            continue
        sx, sy = S_[int(hash01(k, "gs") * len(S_)) % len(S_)]
        dx, dy = D_[int(hash01(k, "gd") * len(D_)) % len(D_)]
        dx += (hash01(k, "gx") - 0.5) * spread; dy += (hash01(k, "gy") - 0.5) * spread * 0.7
        if age < 0.14:
            fr = 34 * (1 - age / 0.14) * _zs(cam, p) + 8
            g = skia.Paint(AntiAlias=True)
            g.setShader(skia.GradientShader.MakeRadial(skia.Point(sx, sy), fr, [with_alpha(rgb("#fffbe0"), a_out), with_alpha(rgb("#ffb43a"), 0.8 * a_out), with_alpha(rgb("#ff6a1a"), 0)], [0, 0.4, 1]))
            g.setBlendMode(skia.BlendMode.kScreen)
            c.drawCircle(sx, sy, fr, g)
        if age <= dur:
            u = age / dur
            hx, hy = lerp(sx, dx, u), lerp(sy, dy, u) - math.sin(u * math.pi) * 30
            tu = max(0.0, u - 0.15)
            tx, ty = lerp(sx, dx, tu), lerp(sy, dy, tu) - math.sin(tu * math.pi) * 30
            c.drawLine(tx, ty, hx, hy, stroke(with_alpha(rgb("#ffcf5a"), 0.9 * a_out), 3.0))
            c.drawLine(tx, ty, hx, hy, stroke(with_alpha(rgb("#ffffff"), 0.8 * a_out), 1.1))
        else:
            v = (age - dur) / 0.6
            if hash01(k, "hit") < p.get("hit", 0.3):
                fr = (14 + 26 * v) * _zs(cam, p)
                c.drawCircle(dx, dy, fr, rad_grad((dx, dy), fr, [with_alpha(rgb("#fff3b0"), (1 - v) * a_out), with_alpha(rgb("#ff7a1a"), 0.7 * (1 - v) * a_out), with_alpha(rgb("#ff7a1a"), 0)], [0, 0.4, 1]))
            else:
                c.drawCircle(dx, dy, (6 + 22 * v) * _zs(cam, p), stroke(with_alpha(rgb("#eaf6ff"), 0.8 * (1 - v) * a_out), 3 * (1 - v) + 1))
                c.drawCircle(dx, dy, 5 * (1 - v) * _zs(cam, p) + 1, fill(with_alpha(rgb("#ffffff"), 0.9 * (1 - v) * a_out)))


def ov_radio(mv, c, pr, t, cam, p):
    """Radio waves: arcs expanding from a point. p: lon, lat, color, n, speed, r (max px), urgent (red flashes)."""
    a_in, a_out = _fade(pr, t, 0.15, 0.3)
    if a_out <= 0:
        return
    x, y = mv.proj(cam, p["lon"], p["lat"])
    col = rgb(p.get("color", "#ff5a5a" if p.get("urgent") else "#9fe3ff"))
    R = p.get("r", 260) * _zs(cam, p)
    for i in range(p.get("n", 4)):
        ph = ((t - pr["t0"]) * p.get("speed", 1.4) + i / p.get("n", 4)) % 1.0
        rr = 20 + ph * R
        for a0 in (-60, 120):
            arc = skia.Path(); arc.addArc(skia.Rect.MakeLTRB(x - rr, y - rr, x + rr, y + rr), a0, 120)
            c.drawPath(arc, stroke(with_alpha(col, 0.85 * (1 - ph) * a_in * a_out), 6 * (1 - ph) + 2))
    if p.get("urgent") and int(t * 6) % 2 == 0:
        c.drawCircle(x, y, 16, fill(with_alpha(col, a_out)))


def ov_phantoms(mv, c, pr, t, cam, p):
    """Imagined torpedo boats: dashed red ghost outlines that flicker in around points. p: pts [(lon,lat)], size, stagger."""
    a_in, a_out = _fade(pr, t, 0.1, 0.3)
    if a_out <= 0:
        return
    s = p.get("size", 1.0) * _zs(cam, p)
    for i, ll in enumerate(p["pts"]):
        te = t - pr["t0"] - i * p.get("stagger", 0.12)
        if te < 0:
            continue
        k = clamp(te / 0.2)
        fl = 0.6 + 0.4 * (hash01(int(t * 14), i, "ph") > 0.25)
        x, y = _P(mv, cam, ll)
        ang = math.radians(p.get("angle", 0) + 40 * (hash01(i, "pa") - 0.5))
        c.save(); c.translate(x, y); c.rotate(math.degrees(ang)); c.scale(s * ease_out_back(k, 2.0), s * ease_out_back(k, 2.0))
        hp = path_from([(40, 0), (20, -7), (-36, -6), (-40, 0), (-36, 6), (20, 7)])
        c.drawPath(hp, fill(with_alpha(rgb("#d7263d"), 0.25 * fl * a_out)))
        pe = stroke(with_alpha(rgb("#ff4d5e"), 0.95 * fl * a_out), 3)
        pe.setPathEffect(skia.DashPathEffect.Make([9, 6], -t * 40))
        c.drawPath(hp, pe)
        c.restore()
        draw_text(c, "?", x + 34 * s, y - 26 * s, "comic", 44 * s, with_alpha(rgb("#ffffff"), fl * a_out * k), "center",
                  outline=with_alpha(INK, a_out * k), outline_w=5 * s)


def ov_icons28(mv, c, pr, t, cam, p):
    """Many small battleship icons popping in around an area (a fleet raising steam). p: n, center (lon,lat), rx, ry
    (deg), size, stagger, seed, flag."""
    a_in, a_out = _fade(pr, t, 0.1, 0.3)
    if a_out <= 0:
        return
    n = p.get("n", 28)
    s = p.get("size", 0.6) * _zs(cam, p)
    lon0, lat0 = p["center"]
    pts = p.get("pts")
    for i in range(n):
        te = t - pr["t0"] - i * p.get("stagger", 0.035)
        if te < 0:
            continue
        k = ease_out_back(clamp(te / 0.25), 2.2)
        if pts:
            lo, la = pts[i % len(pts)]
            lo += (hash01(i, "jx") - 0.5) * p.get("jit", 0.6); la += (hash01(i, "jy") - 0.5) * p.get("jit", 0.6) * 0.6
        else:
            an = hash01(i, p.get("seed", 1), "a") * math.tau
            rr = 0.45 + 0.55 * hash01(i, "r")
            lo, la = lon0 + math.cos(an) * p.get("rx", 4) * rr, lat0 + math.sin(an) * p.get("ry", 3) * rr
        x, y = mv.proj(cam, lo, la)
        draw_ship_1904(c, x, y, math.radians(p.get("angle", 0) + 20 * (hash01(i, "an") - 0.5)), s * k, "predread",
                       t + i, True, p.get("flag"), p.get("hull", "#4d555e"), 0.0, 0.0, 0.0, a_out)



def ov_aim(mv, c, pr, t, cam, p):
    """Guns trained on a target: dashed lines grow from each source to dst, a pulsing reticle locks on.
    p: srcs [(lon,lat)], dst (lon,lat), color, grow (s), r (reticle px)."""
    a_in, a_out = _fade(pr, t, 0.15, 0.3)
    if a_out <= 0:
        return
    te = t - pr["t0"]
    col = rgb(p.get("color", "#ff3b3b"))
    dx, dy = _P(mv, cam, p["dst"])
    for i, sll in enumerate(p["srcs"]):
        sx, sy = _P(mv, cam, sll)
        u = ease("out", clamp((te - i * p.get("stagger", 0.08)) / p.get("grow", 0.5)))
        if u <= 0:
            continue
        ex, ey = lerp(sx, dx, u), lerp(sy, dy, u)
        pe = stroke(with_alpha(col, 0.9 * a_out), 4)
        pe.setPathEffect(skia.DashPathEffect.Make([16, 10], -te * 60))
        c.drawLine(sx, sy, ex, ey, stroke(with_alpha(rgb("#000000"), 0.35 * a_out), 7))
        c.drawLine(sx, sy, ex, ey, pe)
        c.drawCircle(sx, sy, 7, fill(with_alpha(col, a_out)))
    lock = clamp((te - p.get("grow", 0.5)) / 0.25)
    if lock > 0:
        r = p.get("r", 70) * (1.6 - 0.6 * ease("out", lock)) * (1 + 0.06 * math.sin(t * 10))
        a = a_out * lock
        c.drawCircle(dx, dy, r, stroke(with_alpha(rgb("#000000"), 0.35 * a), 9))
        c.drawCircle(dx, dy, r, stroke(with_alpha(col, a), 5))
        c.drawCircle(dx, dy, r * 0.45, stroke(with_alpha(col, a), 3))
        for k_ in range(4):
            an = k_ * math.pi / 2 + t * 0.8
            c.drawLine(dx + math.cos(an) * r * 0.7, dy + math.sin(an) * r * 0.7, dx + math.cos(an) * r * 1.3,
                       dy + math.sin(an) * r * 1.3, stroke(with_alpha(col, a), 5))


def draw_fieldgun(c, x, y, ang, s, alpha=1.0, fire=0.0):
    """Top-down 1850s field gun: two wheels, trail, bronze barrel pointing along ang."""
    c.save(); c.translate(x, y); c.rotate(math.degrees(ang)); c.scale(s, s)
    if alpha < 0.999:
        c.saveLayerAlpha(None, int(255 * alpha))
    sh = fill(with_alpha(rgb("#000000"), 0.3)); blur(sh, 2.5)
    c.drawRect(skia.Rect.MakeLTRB(-22, -12, 22, 12), sh)
    c.drawLine(-24, 0, 0, 0, stroke(rgb("#5b3d22"), 7))                       # trail
    c.drawLine(-24, 0, 0, 0, stroke(INK, 1.2))
    for sg in (-1, 1):                                                          # wheels
        c.drawRRect(rrect(-6, sg * 11 - 2.5, 12, 5, 2), fill(rgb("#3a2716")))
        c.drawRRect(rrect(-6, sg * 11 - 2.5, 12, 5, 2), stroke(INK, 1.0))
    c.drawLine(-2, -11, -2, 11, stroke(rgb("#4a3420"), 3))                      # axle
    barrel = path_from([(-8, -3.6), (20, -2.6), (20, 2.6), (-8, 3.6)])
    c.drawPath(barrel, lin_grad((0, -3.6), (0, 3.6), [rgb("#e0b25a"), rgb("#8f6420")]))
    c.drawPath(barrel, stroke(INK, 1.1))
    if fire > 0:
        c.drawCircle(26, 0, 9 * fire, fill(with_alpha(rgb("#fff3b0"), fire)))
    if alpha < 0.999:
        c.restore()
    c.restore()


def ov_fieldguns(mv, c, pr, t, cam, p):
    """Field guns standing at map points, aimed at `aim` (lon,lat). p: pts, aim, size, stagger."""
    a_in, a_out = _fade(pr, t, 0.2, 0.3)
    if a_out <= 0:
        return
    s = p.get("size", 1.0) * _zs(cam, p)
    ax, ay = _P(mv, cam, p["aim"]) if p.get("aim") else (None, None)
    for i, ll in enumerate(p["pts"]):
        pop = 1.0 if pr["instant"] else ease_out_back(clamp((t - pr["t0"] - i * p.get("stagger", 0.06)) / 0.3), 2.0)
        if pop <= 0:
            continue
        x, y = _P(mv, cam, ll)
        ang = math.atan2(ay - y, ax - x) if ax is not None else math.radians(p.get("angle", 0))
        draw_fieldgun(c, x, y, ang, s * pop, a_out)
