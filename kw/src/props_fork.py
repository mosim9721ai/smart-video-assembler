"""Operation Fork: episode props and ground scenes, all drawn procedurally.

Scenes: harbour (Reykjavík, dawn, 10 May 1940), deck (at sea), town (Reykjavík street + Walrus),
bath (German consul's bathroom), radio (studio, evening), coast (Icelandic landscape), build (wartime boom).
Period notes: F-class destroyer (2 funnels), County-class cruiser (3 funnels), Supermarine Walrus pusher
biplane, corrugated-iron houses, Nissen huts, Mt Esja across the bay. No Hallgrímskirkja (built 1945-86).
"""
import math
import skia
from .draw import (fill, stroke, rgb, lerp, clamp, hash01, noise1, path_from, smooth_path, lin_grad, rad_grad,
                   blur, mix, with_alpha, draw_text, text_width, rrect, ease, smooth, ease_out_back, W, H)
from .scenery import (layer, sky, clouds, ridge, sea, gulls, grass, corrugated_house, ground_band, cloud, gull)

INK = rgb("#1b1b22")
HULL = "#6f7b86"


# ====================================================================== ships
def destroyer(c, x, y, L, facing=1, t=0.0, ensign=True, smoke=0.0, detail=True):
    """F-class destroyer, side view. (x, y) = waterline centre. facing=+1 bow to the right."""
    c.save()
    c.translate(x, y)
    c.scale(facing, 1)
    u = L / 100.0               # 1 unit = 1% of length
    # reflection
    refl = path_from([(-50 * u, 0), (44 * u, 0), (40 * u, 6 * u), (-48 * u, 5 * u)])
    c.drawPath(refl, fill(with_alpha(rgb("#2c3e50"), 0.25)))
    # hull
    hull = skia.Path()
    hull.moveTo(-50 * u, 0)
    hull.lineTo(-50 * u, -7.5 * u)
    hull.lineTo(4 * u, -8.2 * u)
    hull.lineTo(6 * u, -10.5 * u)           # forecastle break
    hull.quadTo(30 * u, -11.2 * u, 50 * u, -13.2 * u)
    hull.quadTo(47 * u, -6 * u, 43 * u, 0)
    hull.close()
    c.drawPath(hull, lin_grad((0, -13 * u), (0, 0), [rgb("#8592a0"), rgb(HULL), rgb("#56616b")], [0, 0.45, 1]))
    c.drawRect(skia.Rect.MakeLTRB(-50 * u, -1.1 * u, 43.5 * u, 0), fill(rgb("#202227")))     # boot topping
    c.drawPath(hull, stroke(INK, 0.45 * u))
    if detail:
        for i in range(16):
            px = -44 * u + i * 5.2 * u
            if px < 38 * u:
                c.drawCircle(px, -5.2 * u if px < 5 * u else -6.6 * u, 0.42 * u, fill(rgb("#2b3138")))
        # railing
        rail = stroke(with_alpha(INK, 0.8), 0.18 * u)
        for xx in range(-49, 46, 2):
            yy = -7.5 if xx < 5 else -10.5 - (xx - 5) / 45 * 2.5
            c.drawLine(xx * u, yy * u, xx * u, (yy - 1.5) * u, rail)
        c.drawLine(-49 * u, -9 * u, 4 * u, -9.7 * u, rail)
        c.drawLine(6 * u, -12 * u, 45 * u, -14.6 * u, rail)
    sup = rgb("#7b8794")
    def box(l, tp, r, b, col=sup):
        rr = skia.Rect.MakeLTRB(l * u, tp * u, r * u, b * u)
        c.drawRect(rr, fill(col)); c.drawRect(rr, stroke(INK, 0.35 * u))
    # bridge
    box(16, -19, 29, -10.6)
    box(19, -23, 28, -19, rgb("#8a96a3"))
    for i in range(4):
        c.drawRect(skia.Rect.MakeXYWH((20 + i * 2) * u, -22.2 * u, 1.3 * u, 1.4 * u), fill(rgb("#2d3e52")))
    # mast + yard + rigging
    c.drawLine(14 * u, -10.5 * u, 14 * u, -40 * u, stroke(INK, 0.55 * u))
    c.drawLine(11 * u, -34 * u, 17 * u, -34 * u, stroke(INK, 0.4 * u))
    c.drawLine(14 * u, -40 * u, 49 * u, -13.5 * u, stroke(with_alpha(INK, 0.6), 0.15 * u))
    c.drawLine(14 * u, -40 * u, -49 * u, -8 * u, stroke(with_alpha(INK, 0.6), 0.15 * u))
    # funnels (raked)
    for fx in (3.0, -8.0):
        fp = path_from([(fx * u, -8.3 * u), ((fx + 5) * u, -8.3 * u), ((fx + 4) * u, -21 * u), ((fx - 1) * u, -21 * u)])
        c.drawPath(fp, fill(rgb("#7d8996"))); c.drawPath(fp, stroke(INK, 0.4 * u))
        cap = path_from([((fx - 1.05) * u, -21 * u), ((fx + 4.05) * u, -21 * u), ((fx + 3.8) * u, -22.7 * u), ((fx - 1.3) * u, -22.7 * u)])
        c.drawPath(cap, fill(rgb("#141518")))
    # guns A, B forward, X, Y aft
    def gun(gx, gy, dirn):
        sh = path_from([((gx - 2.4) * u, gy * u), ((gx + 2.4) * u, gy * u), ((gx + 1.9) * u, (gy - 3.0) * u), ((gx - 2.0) * u, (gy - 3.0) * u)])
        c.drawPath(sh, fill(rgb("#8693a0"))); c.drawPath(sh, stroke(INK, 0.35 * u))
        c.drawLine(gx * u, (gy - 1.6) * u, (gx + dirn * 7.5) * u, (gy - 2.2) * u, stroke(INK, 0.75 * u))
    gun(37, -12.3, 1); gun(29.5, -14.0, 1)
    box(26.5, -14.0, 32.5, -11.2)
    gun(-31, -8.2, -1); gun(-42, -7.9, -1)
    # torpedo tubes + carley floats
    c.drawRect(skia.Rect.MakeLTRB(-22 * u, -9.6 * u, -14 * u, -8.2 * u), fill(rgb("#59636d")))
    for fx in (-4, 9):
        c.drawRRect(rrect(fx * u, -10.4 * u, 3.4 * u, 1.6 * u, 0.6 * u), fill(rgb("#d9c27a")))
    # white ensign at stern
    if ensign:
        c.drawLine(-49.5 * u, -7.5 * u, -49.5 * u, -15.5 * u, stroke(INK, 0.3 * u))
        wave = [(-49.5 - k * 1.2, -15.5 + 0.5 * math.sin(t * 6 + k * 0.9)) for k in range(6)]
        top = [(wx * u, wy * u) for wx, wy in wave]
        bot = [(wx * u, (wy + 3.4) * u) for wx, wy in reversed(wave)]
        fp = path_from(top + bot)
        c.drawPath(fp, fill(rgb("#f6f6f2")))
        c.save(); c.clipPath(fp, doAntiAlias=True)
        c.drawRect(skia.Rect.MakeLTRB(-56.5 * u, -14.3 * u, -49.5 * u, -13.5 * u), fill(rgb("#c8102e")))
        c.drawRect(skia.Rect.MakeLTRB(-53.4 * u, -16.5 * u, -52.6 * u, -11 * u), fill(rgb("#c8102e")))
        c.drawRect(skia.Rect.MakeLTRB(-53 * u, -16.5 * u, -49.5 * u, -14.3 * u), fill(rgb("#012169")))
        c.restore()
        c.drawPath(fp, stroke(INK, 0.2 * u))
    if smoke > 0:
        for i in range(6):
            ph = (t * 0.35 + i / 6) % 1
            c.drawCircle((0.5 - ph * 14) * u, (-23 - ph * 18) * u, (1.5 + ph * 5) * u,
                         fill(with_alpha(rgb("#9aa3ad"), smoke * 0.35 * (1 - ph))))
    c.restore()


def cruiser(c, x, y, L, facing=1, col="#7d8a98", alpha=1.0):
    """County-class heavy cruiser silhouette (three tall funnels)."""
    c.save(); c.translate(x, y); c.scale(facing, 1)
    if alpha < 1:
        c.saveLayerAlpha(None, int(255 * alpha))
    u = L / 100
    hull = path_from([(-50 * u, 0), (-50 * u, -9 * u), (50 * u, -11 * u), (45 * u, 0)])
    k = rgb(col)
    c.drawPath(hull, fill(k))
    c.drawRect(skia.Rect.MakeLTRB(-20 * u, -17 * u, 22 * u, -9 * u), fill(k))
    c.drawRect(skia.Rect.MakeLTRB(12 * u, -24 * u, 22 * u, -17 * u), fill(k))
    for fx in (-12, -2, 8):
        c.drawRect(skia.Rect.MakeLTRB(fx * u, -29 * u, (fx + 5) * u, -17 * u), fill(mix(k, rgb("#000000"), 0.08)))
    for gx, d in ((30, 1), (38, 1), (-32, -1), (-41, -1)):
        c.drawRect(skia.Rect.MakeLTRB((gx - 3) * u, -14 * u, (gx + 3) * u, -10 * u), fill(k))
        c.drawLine(gx * u, -12.5 * u, (gx + 7 * d) * u, -13 * u, stroke(k, 0.7 * u))
    c.drawLine(16 * u, -24 * u, 16 * u, -42 * u, stroke(k, 0.6 * u))
    c.drawLine(-25 * u, -9 * u, -25 * u, -36 * u, stroke(k, 0.5 * u))
    if alpha < 1:
        c.restore()
    c.restore()


def walrus(c, x, y, s, t, facing=1, bank=0.0):
    """Supermarine Walrus-style amphibian: boat hull, biplane wings, pusher engine. s ~ half wingspan."""
    c.save(); c.translate(x, y); c.rotate(bank); c.scale(facing, 1)
    silver = rgb("#b7bec6"); dark = rgb("#6d7681")
    # lower wing (far)
    lw = path_from([(-1.0 * s, 0.10 * s), (1.0 * s, 0.02 * s), (0.98 * s, 0.10 * s), (-1.0 * s, 0.18 * s)])
    c.drawPath(lw, fill(dark)); c.drawPath(lw, stroke(INK, 0.02 * s))
    # hull
    hull = skia.Path()
    hull.moveTo(-0.75 * s, 0.02 * s)
    hull.quadTo(-0.2 * s, -0.08 * s, 0.55 * s, -0.04 * s)
    hull.quadTo(0.72 * s, 0.02 * s, 0.62 * s, 0.14 * s)
    hull.quadTo(0.0, 0.26 * s, -0.75 * s, 0.10 * s)
    hull.close()
    c.drawPath(hull, lin_grad((0, -0.08 * s), (0, 0.26 * s), [rgb("#d4d9de"), silver, rgb("#7c858f")]))
    c.drawPath(hull, stroke(INK, 0.025 * s))
    # cockpit windows
    for i in range(3):
        c.drawRect(skia.Rect.MakeXYWH((0.22 + i * 0.08) * s, -0.06 * s, 0.06 * s, 0.05 * s), fill(rgb("#2d4660")))
    # tail fin
    fin = path_from([(-0.72 * s, 0.02 * s), (-0.86 * s, -0.30 * s), (-0.70 * s, -0.30 * s), (-0.55 * s, 0.0)])
    c.drawPath(fin, fill(silver)); c.drawPath(fin, stroke(INK, 0.02 * s))
    c.drawRect(skia.Rect.MakeLTRB(-0.84 * s, -0.30 * s, -0.75 * s, -0.12 * s), fill(rgb("#c8102e")))
    c.drawRect(skia.Rect.MakeLTRB(-0.81 * s, -0.30 * s, -0.78 * s, -0.12 * s), fill(rgb("#ffffff")))
    # struts
    for sx in (-0.55, -0.15, 0.25, 0.65):
        c.drawLine(sx * s, -0.32 * s, sx * s + 0.02 * s, 0.08 * s, stroke(INK, 0.02 * s))
    # engine nacelle + pusher prop
    c.drawRRect(rrect(-0.18 * s, -0.30 * s, 0.34 * s, 0.13 * s, 0.06 * s), fill(rgb("#8e979f")))
    c.drawRRect(rrect(-0.18 * s, -0.30 * s, 0.34 * s, 0.13 * s, 0.06 * s), stroke(INK, 0.02 * s))
    c.drawOval(skia.Rect.MakeXYWH(-0.26 * s, -0.48 * s, 0.06 * s, 0.50 * s), fill(with_alpha(rgb("#d9dde2"), 0.55)))
    a = t * 70
    c.drawLine(-0.23 * s, -0.24 * s + math.sin(a) * 0.24 * s, -0.23 * s, -0.24 * s - math.sin(a) * 0.24 * s, stroke(with_alpha(INK, 0.7), 0.02 * s))
    # upper wing (near)
    uw = path_from([(-1.1 * s, -0.36 * s), (1.12 * s, -0.42 * s), (1.10 * s, -0.31 * s), (-1.1 * s, -0.26 * s)])
    c.drawPath(uw, lin_grad((0, -0.42 * s), (0, -0.26 * s), [rgb("#dfe3e7"), silver]))
    c.drawPath(uw, stroke(INK, 0.025 * s))
    for rx in (-0.75, 0.75):
        cx, cy = rx * s, -0.335 * s - rx * 0.03 * s
        for rr, col in ((0.075, "#012169"), (0.05, "#ffffff"), (0.025, "#c8102e")):
            c.drawOval(skia.Rect.MakeXYWH(cx - rr * s * 1.4, cy - rr * s * 0.55, rr * s * 2.8, rr * s * 1.1), fill(rgb(col)))
    # wing floats
    for fx in (-0.9, 0.9):
        c.drawLine(fx * s, 0.14 * s, fx * s, 0.24 * s, stroke(INK, 0.015 * s))
        c.drawOval(skia.Rect.MakeXYWH(fx * s - 0.08 * s, 0.22 * s, 0.16 * s, 0.06 * s), fill(silver))
        c.drawOval(skia.Rect.MakeXYWH(fx * s - 0.08 * s, 0.22 * s, 0.16 * s, 0.06 * s), stroke(INK, 0.015 * s))
    # fuselage roundel
    for rr, col in ((0.06, "#012169"), (0.04, "#ffffff"), (0.02, "#c8102e")):
        c.drawCircle(-0.38 * s, 0.07 * s, rr * s, fill(rgb(col)))
    c.restore()


# ====================================================================== small props
def bollard(c, x, y, s=1.0):
    c.drawRRect(rrect(x - 26 * s, y - 50 * s, 52 * s, 50 * s, 10 * s), lin_grad((x - 26 * s, 0), (x + 26 * s, 0), [rgb("#3a3f47"), rgb("#5b636e"), rgb("#2c3036")]))
    c.drawOval(skia.Rect.MakeLTRB(x - 34 * s, y - 64 * s, x + 34 * s, y - 44 * s), fill(rgb("#4a515b")))
    c.drawOval(skia.Rect.MakeLTRB(x - 34 * s, y - 64 * s, x + 34 * s, y - 44 * s), stroke(INK, 3))
    c.drawRRect(rrect(x - 26 * s, y - 50 * s, 52 * s, 50 * s, 10 * s), stroke(INK, 3))


def cobbles(c, x0, x1, y0, y1):
    """Rows of rounded cobblestones getting bigger toward the viewer."""
    y = y0
    row = 0
    while y < y1:
        h = 14 + (y - y0) * 0.045
        w = h * 1.8
        off = (row % 2) * w / 2
        xx = x0 - off
        while xx < x1:
            k = hash01(row, int(xx))
            c.drawRRect(rrect(xx + 2, y + 2, w - 4, h - 3, h * 0.4), fill(mix(rgb("#9a9284"), rgb("#b4ac9c"), k)))
            xx += w
        y += h
        row += 1


def barrel(c, x, y, s=1.0):
    w, h = 120 * s, 160 * s
    body = skia.Path()
    body.moveTo(x - w * 0.42, y - h); body.quadTo(x - w * 0.55, y - h / 2, x - w * 0.42, y)
    body.lineTo(x + w * 0.42, y); body.quadTo(x + w * 0.55, y - h / 2, x + w * 0.42, y - h); body.close()
    c.drawPath(body, lin_grad((x - w / 2, 0), (x + w / 2, 0), [rgb("#6b4526"), rgb("#9c6a3c"), rgb("#5a3a20")]))
    for fy in (0.18, 0.5, 0.82):
        c.drawLine(x - w * 0.5, y - h * fy, x + w * 0.5, y - h * fy, stroke(rgb("#3a3f46"), 7 * s))
    c.drawPath(body, stroke(INK, 3))
    c.drawOval(skia.Rect.MakeLTRB(x - w * 0.42, y - h - 12 * s, x + w * 0.42, y - h + 12 * s), fill(rgb("#7d5430")))
    c.drawOval(skia.Rect.MakeLTRB(x - w * 0.42, y - h - 12 * s, x + w * 0.42, y - h + 12 * s), stroke(INK, 3))


def rope_coil(c, x, y, s=1.0):
    for i in range(5):
        r = (70 - i * 12) * s
        c.drawOval(skia.Rect.MakeLTRB(x - r, y - r * 0.45 - i * 6 * s, x + r, y + r * 0.45 - i * 6 * s), stroke(rgb("#c9b28a"), 13 * s))
        c.drawOval(skia.Rect.MakeLTRB(x - r, y - r * 0.45 - i * 6 * s, x + r, y + r * 0.45 - i * 6 * s), stroke(with_alpha(INK, 0.5), 2))


def fish_crate(c, x, y, s=1.0):
    w, h = 220 * s, 90 * s
    c.drawRect(skia.Rect.MakeLTRB(x - w / 2, y - h, x + w / 2, y), fill(rgb("#7a8b96")))
    for k in range(7):
        fx = x - w * 0.4 + k * w * 0.13
        fsh = skia.Path(); fsh.addOval(skia.Rect.MakeXYWH(fx - 20 * s, y - h - 16 * s, 46 * s, 22 * s))
        c.drawPath(fsh, fill(rgb("#b9c6cf"))); c.drawPath(fsh, stroke(INK, 2))
        c.drawCircle(fx + 16 * s, y - h - 6 * s, 2.5 * s, fill(INK))
    c.drawRect(skia.Rect.MakeLTRB(x - w / 2, y - h, x + w / 2, y), stroke(INK, 3))
    c.drawLine(x - w / 2, y - h * 0.5, x + w / 2, y - h * 0.5, stroke(with_alpha(INK, 0.4), 2))


def crate(c, x, y, w, h, col="#a0723f"):
    r = skia.Rect.MakeLTRB(x, y - h, x + w, y)
    c.drawRect(r, fill(rgb(col)))
    for i in range(1, 4):
        c.drawLine(x, y - h * i / 4, x + w, y - h * i / 4, stroke(with_alpha(INK, 0.35), 2))
    c.drawLine(x, y - h, x + w, y, stroke(mix(rgb(col), INK, 0.3), 6))
    c.drawRect(r, stroke(INK, 3))


def lamp_post(c, x, y, h, t, lit=0.0):
    c.drawRect(skia.Rect.MakeLTRB(x - 7, y - h, x + 7, y), fill(rgb("#2a2e35")))
    c.drawRect(skia.Rect.MakeLTRB(x - 16, y - 24, x + 16, y), fill(rgb("#2a2e35")))
    c.drawLine(x, y - h, x + 50, y - h - 10, stroke(rgb("#2a2e35"), 7))
    lamp = path_from([(x + 34, y - h - 8), (x + 66, y - h - 8), (x + 60, y - h + 18), (x + 40, y - h + 18)])
    c.drawPath(lamp, fill(rgb("#2a2e35")))
    c.drawRect(skia.Rect.MakeLTRB(x + 42, y - h + 4, x + 58, y - h + 18), fill(mix(rgb("#5b6470"), rgb("#ffe7a3"), lit)))
    if lit > 0:
        c.drawCircle(x + 50, y - h + 12, 90, rad_grad((x + 50, y - h + 12), 90, [with_alpha(rgb("#ffe7a3"), 0.5 * lit), with_alpha(rgb("#ffe7a3"), 0)]))


def gangplank(c, x0, y0, x1, y1):
    c.drawLine(x0, y0, x1, y1, stroke(rgb("#8a6a43"), 26, cap="butt"))
    c.drawLine(x0, y0, x1, y1, stroke(INK, 30, cap="butt"))
    c.drawLine(x0, y0, x1, y1, stroke(rgb("#a8814f"), 24, cap="butt"))
    n = 9
    for i in range(1, n):
        u = i / n
        x, y = lerp(x0, x1, u), lerp(y0, y1, u)
        c.drawLine(x - 10, y - 4, x + 10, y + 4, stroke(rgb("#6b4f2f"), 3))
    for dy in (-46,):
        c.drawLine(x0, y0 + dy, x1, y1 + dy, stroke(rgb("#3b3f46"), 4))
        for i in range(0, n + 1, 2):
            u = i / n
            c.drawLine(lerp(x0, x1, u), lerp(y0, y1, u), lerp(x0, x1, u), lerp(y0, y1, u) + dy, stroke(rgb("#3b3f46"), 3))


def bathtub(c, x, y, s, t, fire=0.0, smoke=0.0, papers=True):
    """Clawfoot tub, (x, y) = floor centre."""
    w, h = 520 * s, 230 * s
    for fx in (-0.38, 0.38):
        foot = path_from([(x + fx * w - 22 * s, y - 40 * s), (x + fx * w + 22 * s, y - 40 * s), (x + fx * w + 30 * s, y), (x + fx * w - 30 * s, y)])
        c.drawPath(foot, fill(rgb("#d4a637"))); c.drawPath(foot, stroke(INK, 3))
    body = skia.Path()
    body.moveTo(x - w / 2, y - 40 * s - h)
    body.lineTo(x + w / 2, y - 40 * s - h)
    body.cubicTo(x + w / 2, y - 40 * s - h * 0.2, x + w * 0.35, y - 40 * s, x + w * 0.2, y - 40 * s)
    body.lineTo(x - w * 0.2, y - 40 * s)
    body.cubicTo(x - w * 0.35, y - 40 * s, x - w / 2, y - 40 * s - h * 0.2, x - w / 2, y - 40 * s - h)
    body.close()
    # fire glow behind/above
    top = y - 40 * s - h
    if fire > 0:
        c.drawCircle(x, top, 420 * s, rad_grad((x, top), 420 * s, [with_alpha(rgb("#ffb347"), 0.45 * fire), with_alpha(rgb("#ff7b1c"), 0)]))
        for i in range(9):
            fx = x + (i - 4) * w * 0.09
            hh = (110 + 90 * (0.5 + 0.5 * noise1(t * 3.1 + i * 7.3, i))) * s * fire
            ww = 46 * s
            sway = noise1(t * 4 + i, 99) * 20 * s
            fl = skia.Path()
            fl.moveTo(fx - ww, top + 10 * s)
            fl.cubicTo(fx - ww, top - hh * 0.5, fx + sway, top - hh * 0.7, fx + sway * 1.5, top - hh)
            fl.cubicTo(fx + sway, top - hh * 0.6, fx + ww, top - hh * 0.4, fx + ww, top + 10 * s)
            fl.close()
            c.drawPath(fl, fill(rgb("#ff6a1c")))
            c.save(); c.translate(fx, top); c.scale(0.55, 0.62); c.translate(-fx, -top)
            c.drawPath(fl, fill(rgb("#ffc93c")))
            c.restore()
    if smoke > 0:
        for i in range(14):
            ph = (t * 0.25 + i / 14) % 1
            sx = x + (hash01(i, "sx") - 0.5) * w * 0.6 + math.sin(ph * 5 + i) * 40 * s
            sy = top - ph * 900 * s
            rr = (40 + ph * 160) * s
            c.drawCircle(sx, sy, rr, fill(with_alpha(rgb("#6e6a66"), smoke * 0.45 * (1 - ph))))
    c.drawPath(body, lin_grad((x - w / 2, 0), (x + w / 2, 0), [rgb("#e8e6e0"), rgb("#ffffff"), rgb("#cfcbc2")]))
    c.drawPath(body, stroke(INK, 4))
    c.drawRRect(rrect(x - w / 2 - 14 * s, top - 10 * s, w + 28 * s, 26 * s, 13 * s), fill(rgb("#f6f4ee")))
    c.drawRRect(rrect(x - w / 2 - 14 * s, top - 10 * s, w + 28 * s, 26 * s, 13 * s), stroke(INK, 4))
    # scorched paper corners sticking out
    if papers:
        for i in range(6):
            px = x + (i - 2.5) * w * 0.13
            ang = (hash01(i, "pa") - 0.5) * 50
            c.save(); c.translate(px, top - 4 * s); c.rotate(ang)
            pr = skia.Rect.MakeXYWH(-26 * s, -50 * s, 52 * s, 60 * s)
            c.drawRect(pr, fill(mix(rgb("#f6f0de"), rgb("#3a2a1a"), 0.25 + 0.5 * (1 - fire) * (smoke > 0))))
            c.drawRect(pr, stroke(INK, 2))
            c.restore()


def ribbon_mic(c, x, y, s, t, on=1.0):
    """1930s studio ribbon microphone on a desk stand. (x, y) = base."""
    c.drawRRect(rrect(x - 70 * s, y - 18 * s, 140 * s, 18 * s, 9 * s), fill(rgb("#2a2d33")))
    c.drawRect(skia.Rect.MakeLTRB(x - 7 * s, y - 230 * s, x + 7 * s, y - 18 * s), lin_grad((x - 7 * s, 0), (x + 7 * s, 0), [rgb("#9aa3ad"), rgb("#e9edf1"), rgb("#7e8791")]))
    # ring yoke
    c.drawOval(skia.Rect.MakeLTRB(x - 78 * s, y - 380 * s, x + 78 * s, y - 210 * s), stroke(rgb("#c9cfd6"), 9 * s))
    c.drawOval(skia.Rect.MakeLTRB(x - 78 * s, y - 380 * s, x + 78 * s, y - 210 * s), stroke(INK, 2))
    for a in range(0, 360, 45):
        ra = math.radians(a)
        c.drawLine(x + math.cos(ra) * 74 * s, y - 295 * s + math.sin(ra) * 80 * s, x + math.cos(ra) * 48 * s,
                   y - 295 * s + math.sin(ra) * 52 * s, stroke(rgb("#8f979f"), 3 * s))
    body = rrect(x - 46 * s, y - 352 * s, 92 * s, 114 * s, 40 * s)
    c.drawRRect(body, lin_grad((x - 46 * s, 0), (x + 46 * s, 0), [rgb("#6f7882"), rgb("#e6eaee"), rgb("#7d868f")]))
    c.save(); c.clipRRect(body, True)
    for i in range(14):
        yy = y - 348 * s + i * 8 * s
        c.drawLine(x - 46 * s, yy, x + 46 * s, yy, stroke(with_alpha(rgb("#3b424a"), 0.7), 2.2 * s))
    c.restore()
    c.drawRRect(body, stroke(INK, 3))
    if on > 0:
        for k in range(3):
            ph = (t * 0.9 + k / 3) % 1
            arc = skia.Path()
            rr = (80 + ph * 260) * s
            arc.addArc(skia.Rect.MakeLTRB(x - rr, y - 295 * s - rr, x + rr, y - 295 * s + rr), -50, 100)
            c.drawPath(arc, stroke(with_alpha(rgb("#ffd23f"), 0.7 * on * (1 - ph)), 7 * s))
            arc2 = skia.Path()
            arc2.addArc(skia.Rect.MakeLTRB(x - rr, y - 295 * s - rr, x + rr, y - 295 * s + rr), 130, 100)
            c.drawPath(arc2, stroke(with_alpha(rgb("#ffd23f"), 0.7 * on * (1 - ph)), 7 * s))


def nissen_hut(c, x, y, w, h, col="#7c8a72"):
    p = skia.Path()
    p.moveTo(x, y)
    p.cubicTo(x, y - h * 1.33, x + w, y - h * 1.33, x + w, y)
    p.close()
    c.drawPath(p, lin_grad((0, y - h), (0, y), [mix(rgb(col), rgb("#ffffff"), 0.15), rgb(col)]))
    c.save(); c.clipPath(p, doAntiAlias=True)
    for i in range(int(w / 12)):
        c.drawLine(x + i * 12, y - h * 1.4, x + i * 12, y, stroke(with_alpha(INK, 0.18), 2))
    c.restore()
    c.drawPath(p, stroke(INK, 3))
    c.drawRect(skia.Rect.MakeXYWH(x + w * 0.42, y - h * 0.55, w * 0.16, h * 0.55), fill(rgb("#4b3a2a")))
    c.drawRect(skia.Rect.MakeXYWH(x + w * 0.42, y - h * 0.55, w * 0.16, h * 0.55), stroke(INK, 3))


def crane(c, x, y, h, t, ang=0.0):
    c.drawRect(skia.Rect.MakeLTRB(x - 18, y - h, x + 18, y), stroke(rgb("#d89a1c"), 6))
    for i in range(int(h / 40)):
        yy = y - i * 40
        c.drawLine(x - 18, yy, x + 18, yy - 40, stroke(rgb("#d89a1c"), 4))
    c.save(); c.translate(x, y - h); c.rotate(ang)
    c.drawRect(skia.Rect.MakeLTRB(-90, -14, 330, 14), stroke(rgb("#d89a1c"), 6))
    for i in range(10):
        c.drawLine(-90 + i * 42, -14, -48 + i * 42, 14, stroke(rgb("#d89a1c"), 4))
    sw = math.sin(t * 1.3) * 8
    c.drawLine(300, 14, 300 + sw, 200, stroke(INK, 3))
    c.drawRect(skia.Rect.MakeXYWH(270 + sw, 200, 60, 26), fill(rgb("#a0723f")))
    c.drawRect(skia.Rect.MakeXYWH(270 + sw, 200, 60, 26), stroke(INK, 3))
    c.drawRect(skia.Rect.MakeLTRB(-90, 14, -40, 60), fill(rgb("#555b63")))
    c.restore()


def sheep(c, x, y, s, t, seed=0, facing=1):
    c.save(); c.translate(x, y); c.scale(facing, 1)
    bob = abs(math.sin(t * 2 + seed)) * 2
    for lx in (-30, -12, 14, 30):
        c.drawLine(lx * s, -12 * s, lx * s, 0, stroke(rgb("#2a2a30"), 7 * s))
    p = skia.Path()
    for i in range(9):
        a = i / 9 * math.tau
        p.addCircle(math.cos(a) * 36 * s, -38 * s + math.sin(a) * 20 * s - bob, 17 * s)
    p.addOval(skia.Rect.MakeLTRB(-44 * s, -62 * s - bob, 44 * s, -14 * s - bob))
    c.drawPath(p, fill(rgb("#f3efe4")))
    c.drawPath(p, stroke(with_alpha(INK, 0.6), 2.5))
    c.drawOval(skia.Rect.MakeXYWH(34 * s, -58 * s - bob, 30 * s, 24 * s), fill(rgb("#3a3532")))
    c.drawCircle(56 * s, -50 * s - bob, 3.2 * s, fill(rgb("#ffffff")))
    c.restore()


def turf_house(c, x, y, w, h):
    """Icelandic turf house: grass roof, wooden gable front."""
    roof = smooth_path([(x - 20, y - h * 0.45), (x + w * 0.25, y - h * 1.05), (x + w * 0.5, y - h * 1.1), (x + w * 0.75, y - h * 1.05), (x + w + 20, y - h * 0.45), (x + w + 20, y), (x - 20, y)])
    c.drawPath(roof, lin_grad((0, y - h * 1.1), (0, y), [rgb("#7fae55"), rgb("#557d3a")]))
    c.drawPath(roof, stroke(INK, 3))
    g = path_from([(x + w * 0.32, y), (x + w * 0.32, y - h * 0.55), (x + w * 0.5, y - h * 0.9), (x + w * 0.68, y - h * 0.55), (x + w * 0.68, y)])
    c.drawPath(g, fill(rgb("#c0392b"))); c.drawPath(g, stroke(INK, 3))
    c.drawRect(skia.Rect.MakeXYWH(x + w * 0.45, y - h * 0.35, w * 0.1, h * 0.35), fill(rgb("#4b2e1e")))
    c.drawRect(skia.Rect.MakeXYWH(x + w * 0.45, y - h * 0.62, w * 0.1, h * 0.12), fill(rgb("#fff1b8")))


# ====================================================================== scenes
class Scene:
    def back(self, c, cam, t, P):
        pass

    def front(self, c, cam, t, P):
        pass


class Harbour(Scene):
    """Reykjavík harbour at dawn, 10 May 1940. Quay top y≈1560, characters stand at y≈1700."""
    BASE = (540, 1545)

    def back(self, c, cam, t, P):
        light = P.get("light", "dawn")
        if light == "dawn":
            sun_xy = cam.to_screen(900, 1270, 0.08)
            sky(c, "#6f98cc", "#f4c7a4", "#ffe2b8", sun=(sun_xy[0], sun_xy[1], "#ffcf8a"), sun_r=230)
        else:
            sky(c, "#5d97d6", "#a9cfee", "#e8f3fb")
        clouds(c, cam, t, 11, 7, 560, 1060, depth=0.12, speed=7, col="#fff2e6" if light == "dawn" else "#ffffff",
               shade="#e6b8a8" if light == "dawn" else "#cfdbe8", alpha=0.9)
        # Esja across the bay
        layer(c, cam, 0.25)
        ridge(c, [(-700, 1310), (-450, 1240), (-200, 1215), (150, 1190), (420, 1185), (650, 1205), (900, 1175),
                  (1150, 1190), (1450, 1230), (1800, 1290)], "#8a8fb4", "#a6a9c6", 1340,
              snow=(1215, "#f3f1f8"))
        c.restore()
        layer(c, cam, 0.32)
        ridge(c, [(-700, 1325), (-300, 1295), (100, 1308), (500, 1290), (900, 1302), (1300, 1282), (1800, 1322)],
              "#7d86a6", "#97a0b9", 1345)
        cruiser(c, 180, 1346, 300, facing=-1, col="#6f7f94", alpha=0.85)    # HMS Berwick anchored offshore
        c.restore()
        gulls(c, cam, t, 5, 6, -400, 1600, 760, 1080, depth=0.5, speed=50)
        # bay water
        layer(c, cam, 0.55)
        sea(c, t, -1400, 2600, 1340, 1700, "#9fb7cf" if light == "dawn" else "#7fb2d6", "#4f7896", lines=10,
            line_col="#ffe9cf" if light == "dawn" else "#ffffff", seed=4)
        # breakwater + beacon + town on the left shore
        c.drawRRect(rrect(-1200, 1372, 1450, 30, 12), fill(rgb("#6b6a68")))
        c.drawRRect(rrect(-1200, 1372, 1450, 30, 12), stroke(INK, 3))
        c.drawRect(skia.Rect.MakeLTRB(215, 1318, 238, 1374), fill(rgb("#f2f0ea")))
        c.drawRect(skia.Rect.MakeLTRB(212, 1308, 241, 1321), fill(rgb("#c0392b")))
        cols = [("#f3e6c4", "#b23a2e"), ("#cfe3ec", "#2f5a3c"), ("#f6f2ea", "#7a2f2a"), ("#f0d36e", "#3b4f7a"),
                ("#e4b9a5", "#2f3d48"), ("#dfe9d2", "#a33a2a")]
        for i, (wall, roof) in enumerate(cols):
            corrugated_house(c, -1150 + i * 175, 1376, 150, 100 - (i % 2) * 18, wall, roof, windows=2, door=False,
                             chimney=i % 2 == 0, seed=i, lit=0.5 if light == "dawn" else 0.0)
        c.restore()
        # destroyer at the quay (depth 1)
        layer(c, cam, 1.0)
        bob = math.sin(t * 1.1) * 3
        sea(c, t, -1500, 2700, 1480, 1580, "#5f88a6", "#3f6684", lines=4, sparkle=False, seed=7)
        if P.get("ship", True):
            destroyer(c, P.get("ship_x", 760), 1500 + bob, P.get("ship_L", 1100), facing=-1, t=t, smoke=0.6)
        # quay
        ground_band(c, -1500, 2700, 1540, 1600, "#7c7a76", "#5d5b58")
        for i in range(-30, 60):
            c.drawLine(i * 60, 1540, i * 60, 1600, stroke(with_alpha(INK, 0.35), 2))
        ground_band(c, -1500, 2700, 1600, 2600, "#a49c8e", "#7d7568")
        cobbles(c, -1500, 2700, 1606, 2600)
        if P.get("plank", True):
            gangplank(c, P.get("ship_x", 760) - 70, 1395 + bob, P.get("ship_x", 760) - 240, 1650)
        bollard(c, 1010, 1640, 1.1)
        c.drawLine(1010, 1600, 1200, 1430 + bob, stroke(rgb("#c9b28a"), 7))
        crate(c, -300, 1690, 140, 110)
        crate(c, -190, 1690, 110, 80, "#8f6a3c")
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.15)
        lamp_post(c, 1150, 2050, 640, t, lit=0.7 if P.get("light", "dawn") == "dawn" else 0.0)
        barrel(c, -90, 2120, 1.25); barrel(c, 60, 2160, 1.1)
        crate(c, -260, 2190, 230, 170, "#8f6a3c")
        rope_coil(c, 900, 2150, 1.2)
        fish_crate(c, 620, 2210, 1.1)
        c.restore()


class Deck(Scene):
    """Deck of HMS Berwick at sea: rolling, overcast. Railing at y≈1330, deck y 1420+."""
    BASE = (540, 1280)

    def back(self, c, cam, t, P):
        sky(c, "#7f93a8", "#b6c3cf", "#d7dee4")
        clouds(c, cam, t, 21, 8, 380, 900, depth=0.15, speed=40, col="#e9edf0", shade="#9aa6b2", alpha=0.95)
        layer(c, cam, 0.3)
        sea(c, t * 1.5, -1500, 2600, 1040, 1500, "#6f8ea5", "#34556f", lines=14, seed=12)
        cruiser(c, 980, 1052, 260, facing=-1, col="#5e6e80", alpha=0.8)     # HMS Glasgow
        destroyer(c, -60, 1060, 220, facing=-1, t=t, detail=False, ensign=False)
        c.restore()
        layer(c, cam, 1.0)
        # spray
        for i in range(18):
            ph = (t * 0.7 + hash01(i, "spr")) % 1
            x = -300 + hash01(i, "x") * 1700
            y = 1330 - math.sin(ph * math.pi) * 260
            c.drawCircle(x, y, 8 + 10 * hash01(i), fill(with_alpha(rgb("#ffffff"), 0.6 * math.sin(ph * math.pi))))
        # superstructure + funnel on the right
        c.drawRect(skia.Rect.MakeLTRB(900, 820, 1500, 1420), lin_grad((900, 0), (1500, 0), [rgb("#8d99a6"), rgb("#6d7884")]))
        c.drawRect(skia.Rect.MakeLTRB(900, 820, 1500, 1420), stroke(INK, 4))
        for i in range(4):
            c.drawCircle(960 + i * 110, 960, 22, fill(rgb("#2d3e52")))
            c.drawCircle(960 + i * 110, 960, 22, stroke(INK, 4))
        c.drawRect(skia.Rect.MakeLTRB(1020, 380, 1190, 820), lin_grad((1020, 0), (1190, 0), [rgb("#97a3ae"), rgb("#6f7a86")]))
        c.drawRect(skia.Rect.MakeLTRB(1020, 380, 1190, 820), stroke(INK, 4))
        c.drawRect(skia.Rect.MakeLTRB(1012, 360, 1198, 410), fill(rgb("#15161a")))
        for i in range(6):
            ph = (t * 0.5 + i / 6) % 1
            c.drawCircle(1100 - ph * 300, 340 - ph * 300, 40 + ph * 120, fill(with_alpha(rgb("#8a9098"), 0.35 * (1 - ph))))
        # ventilator cowl
        c.drawRect(skia.Rect.MakeLTRB(820, 1250, 860, 1420), fill(rgb("#7b8692")))
        c.drawOval(skia.Rect.MakeLTRB(790, 1190, 890, 1270), fill(rgb("#7b8692")))
        c.drawOval(skia.Rect.MakeLTRB(808, 1205, 872, 1255), fill(rgb("#22252a")))
        # railing
        for xx in range(-600, 900, 120):
            c.drawLine(xx, 1230, xx, 1440, stroke(rgb("#59636e"), 10))
        for yy in (1240, 1310, 1380):
            c.drawLine(-600, yy, 900, yy, stroke(rgb("#6c7782"), 8))
        # deck planking
        ground_band(c, -1500, 2700, 1430, 2600, "#a58b66", "#7c6648")
        for i in range(30):
            yy = 1440 + i * 22 + i * i * 1.6
            c.drawLine(-1500, yy, 2700, yy, stroke(with_alpha(INK, 0.25), 2))
        c.drawRect(skia.Rect.MakeLTRB(-1500, 1420, 2700, 1440), fill(rgb("#5f6a75")))
        c.restore()


class Town(Scene):
    """Reykjavík street at dawn; houses along y≈1560; German consulate on the right (x 760-1180)."""
    BASE = (540, 1240)

    def back(self, c, cam, t, P):
        sun_xy = cam.to_screen(980, 1250, 0.08)
        sky(c, "#5f8fcb", "#e8c2a8", "#ffd9b0", sun=(sun_xy[0], sun_xy[1], "#ffcf8a"), sun_r=200)
        clouds(c, cam, t, 31, 6, 300, 800, depth=0.12, speed=8, col="#fff2e6", shade="#e6b8a8")
        layer(c, cam, 0.3)
        ridge(c, [(-800, 1260), (-300, 1180), (300, 1150), (800, 1170), (1400, 1140), (2000, 1210)], "#8a8fb4", "#a6a9c6", 1400, snow=(1185, "#f3f1f8"))
        c.restore()
        layer(c, cam, 0.6)
        for i in range(9):
            corrugated_house(c, -900 + i * 260, 1420, 200, 140 + (i % 3) * 30, ["#dfe9d2", "#f3e6c4", "#cfe3ec", "#f0d36e"][i % 4],
                             ["#b23a2e", "#2f5a3c", "#3b4f7a", "#7a2f2a"][i % 4], windows=2, door=False, seed=i + 20, lit=0.6)
        c.restore()
        layer(c, cam, 1.0)
        lit = P.get("lit", 0.0)
        houses = [(-560, 300, 330, "#f3e6c4", "#b23a2e"), (-200, 280, 300, "#cfe3ec", "#2f5a3c"), (140, 300, 340, "#f6d6c6", "#3b4f7a"),
                  (460, 260, 290, "#dfe9d2", "#7a2f2a")]
        for i, (x, w, h, wall, roof) in enumerate(houses):
            lt = clamp((t - P.get("lit_t", 0) - i * 0.25) / 0.3) * lit
            corrugated_house(c, x, 1560, w, h, wall, roof, windows=3, floors=2, seed=i, lit=lt)
        # consulate: bigger 2-storey house with sign
        corrugated_house(c, 760, 1560, 420, 430, "#efe7d6", "#4b3a2f", windows=3, floors=2, seed=9, lit=lit * 0.8)
        c.drawRRect(rrect(805, 1318, 330, 52, 8), fill(rgb("#20242b")))
        c.drawRRect(rrect(805, 1318, 330, 52, 8), stroke(rgb("#e3b341"), 3))
        draw_text(c, "GERMAN CONSULATE", 970, 1354, "bold", 29, rgb("#ffffff"), "center")
        c.drawLine(1180, 1140, 1260, 1080, stroke(INK, 6))    # empty flagpole
        ground_band(c, -1500, 2700, 1560, 2600, "#8f8a80", "#6f6a61")
        for i in range(-20, 50):
            for j in range(10):
                x = i * 70 + (j % 2) * 35
                y = 1580 + j * 48
                c.drawRRect(rrect(x, y, 62, 40, 10), fill(with_alpha(rgb("#a39d91"), 0.5)))
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.12)
        for xx in range(-1300, 2400, 70):
            c.drawRect(skia.Rect.MakeLTRB(xx, 1940, xx + 16, 2100), fill(rgb("#f2efe6")))
        c.drawRect(skia.Rect.MakeLTRB(-1300, 1975, 2400, 1995), fill(rgb("#f2efe6")))
        grass(c, t, -1300, 2400, 2110, seed=33, h=80, density=0.05)
        c.restore()


class Bath(Scene):
    """The consul's bathroom. Tub centre (600, 1660); window on the left; door on the right."""
    BASE = (600, 1450)

    def back(self, c, cam, t, P):
        layer(c, cam, 1.0)
        c.drawRect(skia.Rect.MakeLTRB(-800, -200, 2000, 1200), fill(rgb("#efe4cb")))
        c.drawRect(skia.Rect.MakeLTRB(-800, 1100, 2000, 1640), fill(rgb("#bcd9c6")))
        for i in range(-30, 60):
            c.drawLine(i * 60, 1100, i * 60, 1640, stroke(with_alpha(rgb("#ffffff"), 0.8), 3))
        for j in range(10):
            c.drawLine(-800, 1100 + j * 60, 2000, 1100 + j * 60, stroke(with_alpha(rgb("#ffffff"), 0.8), 3))
        c.drawRect(skia.Rect.MakeLTRB(-800, 1090, 2000, 1110), fill(rgb("#2f5a3c")))
        # window with harbour view
        wx, wy, ww, wh = -230, 600, 420, 460
        c.save()
        c.clipRect(skia.Rect.MakeXYWH(wx, wy, ww, wh))
        c.drawRect(skia.Rect.MakeXYWH(wx, wy, ww, wh), lin_grad((0, wy), (0, wy + wh), [rgb("#6f98cc"), rgb("#ffd9b0")]))
        ridge(c, [(wx, wy + 300), (wx + 150, wy + 260), (wx + 300, wy + 270), (wx + ww, wy + 250)], "#8a8fb4", "#a6a9c6", wy + 330)
        c.drawRect(skia.Rect.MakeLTRB(wx, wy + 330, wx + ww, wy + wh), fill(rgb("#6f8ea5")))
        destroyer(c, wx + 210 + math.sin(t * 0.2) * 20, wy + 360, 300, facing=-1, t=t, detail=False)
        c.restore()
        c.drawRect(skia.Rect.MakeXYWH(wx, wy, ww, wh), stroke(rgb("#f7f4ec"), 26))
        c.drawLine(wx + ww / 2, wy, wx + ww / 2, wy + wh, stroke(rgb("#f7f4ec"), 14))
        c.drawLine(wx, wy + wh / 2, wx + ww, wy + wh / 2, stroke(rgb("#f7f4ec"), 14))
        c.drawRect(skia.Rect.MakeXYWH(wx - 13, wy - 13, ww + 26, wh + 26), stroke(INK, 3))
        # door (right)
        open_a = 0.0
        dx0, dy0, dw, dh = 1180, 700, 330, 940
        c.drawRect(skia.Rect.MakeXYWH(dx0, dy0, dw, dh), fill(rgb("#2a2018")))
        door = path_from([(dx0, dy0), (dx0 + dw * (1 - 0.8 * open_a), dy0 - 30 * open_a), (dx0 + dw * (1 - 0.8 * open_a), dy0 + dh + 30 * open_a), (dx0, dy0 + dh)])
        c.drawPath(door, fill(rgb("#8a5a36"))); c.drawPath(door, stroke(INK, 4))
        c.drawRect(skia.Rect.MakeXYWH(dx0 - 18, dy0 - 18, dw + 36, dh + 18), stroke(rgb("#f7f4ec"), 18))
        # mirror + sink
        c.drawOval(skia.Rect.MakeXYWH(380, 640, 200, 260), fill(rgb("#cfe0e6")))
        c.drawOval(skia.Rect.MakeXYWH(380, 640, 200, 260), stroke(rgb("#d4a637"), 10))
        # floor
        for i in range(-20, 40):
            for j in range(10):
                col = "#6b6660" if (i + j) % 2 == 0 else "#d9d2c4"
                c.drawRect(skia.Rect.MakeXYWH(i * 90, 1640 + j * 90, 90, 90), fill(rgb(col)))
        c.restore()


class Radio(Scene):
    """1940 radio studio, evening. Desk top y≈1600; mic base (640, 1600)."""
    BASE = (560, 1420)

    def back(self, c, cam, t, P):
        layer(c, cam, 1.0)
        c.drawRect(skia.Rect.MakeLTRB(-900, -300, 2100, 1700), fill(rgb("#6b4529")))
        for i in range(-12, 30):
            x = i * 110
            c.drawRect(skia.Rect.MakeLTRB(x + 6, -300, x + 104, 1700), lin_grad((x, 0), (x + 110, 0), [rgb("#7c5233"), rgb("#8f6240"), rgb("#6e4629")]))
        # curtain left
        for i in range(8):
            x = -700 + i * 70
            c.drawRect(skia.Rect.MakeLTRB(x, -300, x + 70, 1700), lin_grad((x, 0), (x + 70, 0), [rgb("#5c1f26"), rgb("#8a2f38"), rgb("#5c1f26")]))
        # on-air lamp
        on = P.get("on_air", 1.0)
        c.drawRRect(rrect(850, 520, 200, 90, 20), fill(rgb("#2a2a30")))
        lampc = mix(rgb("#5a1b1b"), rgb("#ff3b3b"), on * (0.85 + 0.15 * math.sin(t * 6)))
        c.drawRRect(rrect(865, 535, 170, 60, 14), fill(lampc))
        if on > 0:
            c.drawCircle(950, 565, 260, rad_grad((950, 565), 260, [with_alpha(rgb("#ff3b3b"), 0.35 * on), with_alpha(rgb("#ff3b3b"), 0)]))
        # window to control room
        c.drawRect(skia.Rect.MakeXYWH(-120, 640, 560, 320), fill(rgb("#24313c")))
        c.drawRect(skia.Rect.MakeXYWH(-120, 640, 560, 320), stroke(rgb("#3d2a1a"), 18))
        for i in range(6):
            c.drawCircle(-60 + i * 90, 900, 14, fill(rgb("#ffd23f" if (int(t * 3) + i) % 3 else "#59c36a")))
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.0)
        c.drawRect(skia.Rect.MakeLTRB(-900, 1600, 2100, 2600), lin_grad((0, 1600), (0, 2000), [rgb("#5a3a22"), rgb("#3a2414")]))
        c.drawRect(skia.Rect.MakeLTRB(-900, 1590, 2100, 1625), fill(rgb("#7a5233")))
        for i in range(3):
            pr = skia.Rect.MakeXYWH(250 + i * 16, 1555 - i * 6, 230, 50)
            c.save(); c.rotate(-3 + i * 2)
            c.drawRect(pr, fill(rgb("#f6f0de"))); c.drawRect(pr, stroke(INK, 2))
            c.restore()
        ribbon_mic(c, 700, 1600, 0.9, t, on=P.get("waves", 1.0))
        c.restore()


class Coast(Scene):
    """Icelandic landscape: fjord, mountains, turf house, meadow (ground y≈1640)."""
    BASE = (560, 1450)

    def back(self, c, cam, t, P):
        sky(c, "#4f8fd6", "#9cc8ee", "#e2f1fb")
        clouds(c, cam, t, 41, 7, 380, 980, depth=0.15, speed=12)
        layer(c, cam, 0.2)
        ridge(c, [(-800, 1250), (-400, 1090), (-100, 1130), (250, 1000), (520, 1070), (800, 980), (1150, 1090), (1500, 1010), (1900, 1200)],
              "#7b84a8", "#a3abc6", 1380, snow=(1075, "#f6f7fb"))
        c.restore()
        layer(c, cam, 0.35)
        sea(c, t, -1600, 2800, 1300, 1560, "#7fb6dc", "#4d8bb8", lines=7, seed=44)
        ridge(c, [(600, 1330), (850, 1180), (1100, 1230), (1400, 1150), (1700, 1220), (2100, 1330)],
              "#6c8a6a", "#86a275", 1345, snow=(1205, "#eef3f2"))
        ship = P.get("ship")
        if ship:
            sx = lerp(-700, -180, ease("out", clamp((t - ship) / 2.0)))
            destroyer(c, sx, 1395, 320, facing=1, t=t, detail=False)
        c.restore()
        layer(c, cam, 1.0)
        hill = smooth_path([(-1500, 1585), (-700, 1520), (-100, 1545), (500, 1515), (1100, 1490), (2700, 1550)], close=False)
        hill.lineTo(2700, 2600); hill.lineTo(-1500, 2600); hill.close()
        c.drawPath(hill, lin_grad((0, 1490), (0, 2000), [rgb("#8dbb60"), rgb("#4f7e36")]))
        turf_house(c, 900, 1525, 230, 160)
        for i, (x, y) in enumerate([(250, 1600), (730, 1585), (840, 1610)]):
            sheep(c, x, y, 0.85, t, seed=i, facing=1 if i % 2 else -1)
        grass(c, t, -1500, 2700, 1720, seed=46, h=55, density=0.05)
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.15)
        grass(c, t, -1500, 2700, 2080, seed=47, h=90, density=0.06)
        c.restore()


class Build(Scene):
    """Wartime boom: Nissen huts, runway, crane, road; ground y≈1600."""
    BASE = (540, 1460)

    def back(self, c, cam, t, P):
        sky(c, "#5a9be0", "#a8d2f2", "#e9f5fd")
        clouds(c, cam, t, 51, 7, 300, 800, depth=0.15, speed=14)
        layer(c, cam, 0.25)
        ridge(c, [(-700, 1150), (-200, 1060), (300, 1040), (800, 1060), (1300, 1030), (1900, 1120)], "#8a8fb4", "#a6a9c6", 1250, snow=(1065, "#f3f1f8"))
        c.restore()
        layer(c, cam, 0.55)
        ground_band(c, -1500, 2700, 1250, 1500, "#8fae6a", "#7c9a5a")
        c.drawRect(skia.Rect.MakeLTRB(-1500, 1330, 2700, 1400), fill(rgb("#6f7275")))
        for i in range(-30, 60):
            c.drawRect(skia.Rect.MakeXYWH(i * 90, 1362, 50, 6), fill(rgb("#f2f2f2")))
        for i in range(6):
            nissen_hut(c, -900 + i * 300, 1320, 230, 110)
        c.restore()
        layer(c, cam, 1.0)
        crane(c, 980, 1600, 760, t, ang=math.sin(t * 0.6) * 4)
        ground_band(c, -1500, 2700, 1560, 2600, "#a49276", "#7f6d55")
        c.drawRect(skia.Rect.MakeLTRB(-1500, 1650, 2700, 1760), fill(rgb("#4a4c50")))
        for i in range(-30, 60):
            c.drawRect(skia.Rect.MakeXYWH(i * 120 + (t * 0) % 120, 1700, 70, 8), fill(rgb("#e8d58a")))
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.12)
        grass(c, t, -1500, 2700, 2090, seed=57, h=80, density=0.05)
        c.restore()


SCENES = dict(harbour=Harbour(), deck=Deck(), town=Town(), bath=Bath(), radio=Radio(), coast=Coast(), build=Build())


# ====================================================================== camera-anchored props
def draw_cam_prop(c, pr, t, cam):
    k, p = pr["kind"], pr["p"]
    u = t - pr["t0"]
    dur = max(1e-3, pr["t1"] - pr["t0"])
    if k == "walrus" and "circle" in p:
        cx, cy, rx, ry, a0, turns = p["circle"]
        f = clamp(u / p.get("travel", dur))
        th = a0 + f * turns * math.tau
        x, y = cx + rx * math.cos(th), cy + ry * math.sin(th)
        vx = -math.sin(th) * (1 if turns > 0 else -1)
        walrus(c, x, y + math.sin(t * 2) * 6, p.get("s", 200), t, facing=1 if vx >= 0 else -1,
               bank=p.get("bank", 10) * math.cos(th))
    elif k == "walrus":
        # flight path: list of (x, y) keyframes over its duration (world coords)
        pts = p["path"]
        f = clamp(u / p.get("travel", dur))
        n = len(pts) - 1
        i = min(n - 1, int(f * n))
        lf = f * n - i
        x = lerp(pts[i][0], pts[i + 1][0], smooth(lf) if p.get("smooth") else lf)
        y = lerp(pts[i][1], pts[i + 1][1], smooth(lf) if p.get("smooth") else lf)
        facing = 1 if pts[i + 1][0] >= pts[i][0] else -1
        bank = p.get("bank", 0) * math.sin(f * math.pi * 2)
        walrus(c, x, y + math.sin(t * 2) * 8, p.get("s", 220), t, facing=facing, bank=bank)
    elif k == "papers":
        # flying sheets from (x0,y0) into the tub (x1,y1)
        x0, y0, x1, y1 = p["from"] + p["to"]
        rate = p.get("rate", 6)
        for i in range(int(u * rate) + 1):
            tt = u - i / rate
            if tt < 0 or tt > 0.9:
                continue
            f = tt / 0.9
            x = lerp(x0, x1, f) + math.sin(i * 1.7) * 60 * f
            y = lerp(y0, y1, f) - math.sin(f * math.pi) * 260
            c.save(); c.translate(x, y); c.rotate(tt * 500 * (1 if i % 2 else -1))
            r = skia.Rect.MakeXYWH(-30, -38, 60, 76)
            c.drawRect(r, fill(rgb("#f6f0de"))); c.drawRect(r, stroke(INK, 2.5))
            for j in range(4):
                c.drawLine(-20, -24 + j * 14, 20, -24 + j * 14, stroke(rgb("#9a9180"), 2))
            c.restore()
    elif k == "window_frame":
        # sill in front of an actor leaning out of a window
        x, y, w = p["x"], p["y"], p.get("w", 160)
        wh = p.get("wall_h", 0)
        if wh:
            c.drawRect(skia.Rect.MakeLTRB(x - w / 2, y + 26, x + w / 2, y + 26 + wh), fill(rgb(p.get("wall", "#f3e6c4"))))
        c.drawRect(skia.Rect.MakeLTRB(x - w / 2 - 12, y, x + w / 2 + 12, y + 26), fill(rgb("#f7f4ec")))
        c.drawRect(skia.Rect.MakeLTRB(x - w / 2 - 12, y, x + w / 2 + 12, y + 26), stroke(INK, 3))
    elif k == "window_hole":
        x, y, w, h = p["x"], p["y"], p.get("w", 160), p.get("h", 170)
        c.drawRect(skia.Rect.MakeLTRB(x - w / 2, y - h, x + w / 2, y), fill(rgb("#2c3a4c")))
        c.drawRect(skia.Rect.MakeLTRB(x - w / 2, y - h, x + w / 2, y), stroke(rgb("#ffffff"), 10))
    elif k == "tub":
        fa, fe = p.get("fire_at"), p.get("fire_end")
        fire = 0.0
        if fa is not None:
            fire = clamp((u - fa) / 0.4) * (clamp((fe - u) / 0.6) if fe is not None else 1.0)
        sm = p.get("smoke", 0.0)
        if p.get("smoke_at") is not None:
            sm = max(sm, clamp((u - p["smoke_at"]) / 0.8))
        bathtub(c, p.get("x", 640), p.get("y", 1830), p.get("s", 1.0), t, fire=fire, smoke=max(sm, fire * 0.6))
    elif k == "door_open":
        oa = clamp((u - p.get("open_at", 0.0)) / 0.35)
        dx0, dy0, dw, dh = 1180, 700, 330, 940
        c.drawRect(skia.Rect.MakeXYWH(dx0, dy0, dw, dh), fill(rgb("#2a2018")))
        door = path_from([(dx0, dy0), (dx0 + dw * (1 - 0.8 * oa), dy0 - 30 * oa), (dx0 + dw * (1 - 0.8 * oa), dy0 + dh + 30 * oa), (dx0, dy0 + dh)])
        c.drawPath(door, fill(rgb("#8a5a36"))); c.drawPath(door, stroke(INK, 4))
    elif k == "smoke_puff":
        x, y = p["x"], p["y"]
        for i in range(10):
            ph = clamp(u / 1.6) * (0.6 + 0.4 * hash01(i))
            a = hash01(i, "a") * math.tau
            c.drawCircle(x + math.cos(a) * ph * 220, y + math.sin(a) * ph * 120 - ph * 200, 30 + ph * 90,
                         fill(with_alpha(rgb("#6e6a66"), 0.5 * (1 - clamp(u / 2.2)))))
    elif k == "coins":
        x, y = p["x"], p["y"]
        for i in range(p.get("n", 14)):
            tt = u - i * 0.07
            if tt < 0:
                continue
            f = clamp(tt / 1.1)
            vx = (hash01(i, "vx") - 0.5) * 700
            vy = -600 - 500 * hash01(i, "vy")
            cx = x + vx * f
            cy = y + vy * f + 1200 * f * f
            sq = abs(math.cos(tt * 12 + i))
            c.drawOval(skia.Rect.MakeXYWH(cx - 26 * sq, cy - 26, 52 * sq + 2, 52), fill(rgb("#ffcf3f")))
            c.drawOval(skia.Rect.MakeXYWH(cx - 26 * sq, cy - 26, 52 * sq + 2, 52), stroke(rgb("#a8740c"), 4))
    elif k == "planks":
        x, y = p["x"], p["y"]
        c.drawRect(skia.Rect.MakeXYWH(x - 160, y - 18, 320, 22), fill(rgb("#c49a5c")))
        c.drawRect(skia.Rect.MakeXYWH(x - 160, y - 18, 320, 22), stroke(INK, 3))
    elif k == "speech_lines":
        x, y = p["x"], p["y"]
        for i in range(3):
            a = -0.6 + i * 0.6
            l0, l1 = 60 + 10 * math.sin(t * 20 + i), 120 + 10 * math.sin(t * 20 + i)
            c.drawLine(x + math.cos(a) * l0, y + math.sin(a) * l0, x + math.cos(a) * l1, y + math.sin(a) * l1, stroke(INK, 7))
    elif k == "steam_cup":
        pass
    else:
        raise KeyError(f"unknown cam prop {k}")
