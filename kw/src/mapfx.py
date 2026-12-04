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
