"""The Battle for Parsley Island: episode props + ground scenes (all procedural, no logos or insignia text).

Scenes: island (Perejil islet, Moroccan coast + Jebel Musa behind; day/dawn/wind), navy (Spanish ships at sea),
patrol (patrol boat near the islet), press (Madrid press room), office (Powell's office, spinning clock).
Props: goat, parsley, heli (with fast-rope), ship (frigate/corvette/sub/lpd/patrol), tent, flagpole, flashes.
"""
import math
import skia
from .draw import (fill, stroke, rgb, lerp, clamp, hash01, noise1, path_from, smooth_path, lin_grad, rad_grad,
                   blur, mix, with_alpha, draw_text, text_width, rrect, ease, smooth, ease_out_back, star_path,
                   load_image, draw_image_rect, ROOT, W, H)
from .scenery import (layer, sky, clouds, ridge, sea, gulls, grass, ground_band, cloud, gull)

INK = rgb("#1b1b22")


# ====================================================================== flags (small, waving)
def flag_cloth(c, x, y, w, h, t, country, amp=0.12):
    n = 8
    top = [(x + w * i / n, y + h * amp * math.sin(t * 9 - i * 0.9) * (i / n)) for i in range(n + 1)]
    bot = [(px, py + h) for px, py in reversed(top)]
    p = path_from(top + bot)
    c.save(); c.clipPath(p, doAntiAlias=True)
    if country == "morocco":
        c.drawRect(skia.Rect.MakeXYWH(x - 5, y - h, w + 10, h * 3), fill(rgb("#C1272D")))
        c.drawPath(_pent(x + w * 0.5, y + h * 0.5 + h * amp * 0.5 * math.sin(t * 9 - 4 * 0.9) * 0.5, h * 0.3), stroke(rgb("#006233"), h * 0.06))
    elif country == "spain":
        c.drawRect(skia.Rect.MakeXYWH(x - 5, y - h, w + 10, h * 3), fill(rgb("#AA151B")))
        c.drawRect(skia.Rect.MakeXYWH(x - 5, y + h * 0.25, w + 10, h * 0.5), fill(rgb("#F1BF00")))
        c.drawRect(skia.Rect.MakeXYWH(x + w * 0.22, y + h * 0.36, w * 0.12, h * 0.28), fill(rgb("#C8102E")))
    elif country == "usa":
        for i in range(7):
            c.drawRect(skia.Rect.MakeXYWH(x - 5, y + i * h / 7 - 5, w + 10, h / 14 + 1), fill(rgb("#B22234")))
        c.drawRect(skia.Rect.MakeXYWH(x - 5, y - 5, w * 0.45, h * 0.54), fill(rgb("#3C3B6E")))
    c.restore()
    c.drawPath(p, stroke(INK, max(2, h * 0.03)))


def _pent(cx, cy, r):
    pts = [(cx + r * math.cos(-math.pi / 2 + i * 2 * math.pi / 5), cy + r * math.sin(-math.pi / 2 + i * 2 * math.pi / 5)) for i in range(5)]
    p = skia.Path(); order = [0, 2, 4, 1, 3]
    p.moveTo(*pts[0])
    for k in order[1:]:
        p.lineTo(*pts[k])
    p.close()
    return p


def flagpole(c, x, y, h, t, country, w=None):
    w = w or h * 0.55
    c.drawLine(x, y, x, y - h, stroke(rgb("#cfd3d8"), max(4, h * 0.03)))
    c.drawLine(x, y, x, y - h, stroke(INK, max(1.5, h * 0.008)))
    c.drawCircle(x, y - h, h * 0.025, fill(rgb("#e3b341")))
    flag_cloth(c, x, y - h + h * 0.02, w, w * 0.66, t, country)


# ====================================================================== goat
def goat(c, x, y, s, t, facing=1, mode="chew", parsley=False, seed=0, tint="#f2ede4", crown=False):
    """Cartoon goat, side view. (x, y) = ground contact centre. s ~ body length/2."""
    c.save(); c.translate(x, y); c.scale(facing * s / 100, s / 100)
    ph = t + hash01(seed) * 5
    hop = 0
    if mode == "jump":
        k = (ph * 1.6) % 1
        hop = -math.sin(k * math.pi) * 60
    elif mode == "run":
        hop = -abs(math.sin(ph * 14)) * 10
    c.translate(0, hop)
    leg = 0.0
    if mode == "run":
        leg = math.sin(ph * 14) * 22
    body_col = rgb(tint)
    shade = mix(body_col, rgb("#8a7a66"), 0.35)
    # legs
    for i, lx in enumerate((-60, -40, 40, 60)):
        sw = leg * (1 if i % 2 == 0 else -1)
        c.drawLine(lx, -40, lx + sw * 0.4, 0, stroke(shade if i in (1, 3) else body_col, 13))
        c.drawLine(lx, -40, lx + sw * 0.4, 0, stroke(with_alpha(INK, 0.6), 2))
        c.drawRect(skia.Rect.MakeXYWH(lx + sw * 0.4 - 7, -6, 14, 8), fill(rgb("#3a3532")))
    # body
    body = skia.Path(); body.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-85, -105, 80, -38), 34, 34))
    c.drawPath(body, lin_grad((0, -105), (0, -38), [mix(body_col, rgb("#ffffff"), 0.3), body_col]))
    c.drawOval(skia.Rect.MakeXYWH(-50, -95, 50, 34), fill(with_alpha(rgb("#b9835a"), 0.85)))
    c.drawPath(body, stroke(INK, 4))
    # tail
    wag = math.sin(ph * 12) * 12
    c.drawLine(-84, -95, -100, -112 + wag, stroke(body_col, 10)); c.drawLine(-84, -95, -100, -112 + wag, stroke(with_alpha(INK, 0.7), 2))
    # neck + head
    head_up = {"bleat": -22, "chew": 0, "jump": -10, "run": 6}.get(mode, 0)
    chew = math.sin(ph * 10) * 4 if mode == "chew" else 0
    c.save(); c.translate(70, -100); c.rotate(-12 + head_up * 0.6)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-10, -45, 26, 10), 14, 14), fill(body_col))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-10, -45, 26, 10), 14, 14), stroke(INK, 3))
    c.translate(18, -50)
    # horns
    hp_ = skia.Path(); hp_.moveTo(-6, -18); hp_.cubicTo(-20, -48, -46, -44, -50, -26); hp_.cubicTo(-38, -36, -22, -30, 4, -12)
    c.drawPath(hp_, fill(rgb("#a89c86"))); c.drawPath(hp_, stroke(INK, 3))
    if crown:
        cr = path_from([(-30, -30), (-30, -62), (-18, -46), (-6, -70), (6, -46), (18, -62), (18, -30)])
        c.drawPath(cr, fill(rgb("#FFD23F"))); c.drawPath(cr, stroke(INK, 3))
        for gx in (-24, -6, 12):
            c.drawCircle(gx, -38, 4, fill(rgb("#D7263D")))
    # head
    head = skia.Path(); head.moveTo(-14, -20); head.cubicTo(-10, -32, 30, -30, 46, -6)
    head.cubicTo(54, 6, 46, 18, 34, 18 + chew * 0.5); head.cubicTo(18, 20, -12, 14, -14, -20); head.close()
    c.drawPath(head, fill(body_col)); c.drawPath(head, stroke(INK, 3))
    # ear
    ear = path_from([(-6, -14), (-34, -4), (-8, -2)])
    c.drawPath(ear, fill(shade)); c.drawPath(ear, stroke(INK, 2.5))
    # eye (rectangular goat pupil)
    blink = ((ph * 0.7) % 3.1) < 0.12
    c.drawOval(skia.Rect.MakeXYWH(8, -16, 16, 13), fill(rgb("#fff3b0")))
    if not blink:
        c.drawRect(skia.Rect.MakeXYWH(11, -11, 10, 3.5), fill(INK))
    c.drawOval(skia.Rect.MakeXYWH(8, -16, 16, 13), stroke(INK, 2))
    # mouth / bleat
    if mode == "bleat":
        c.drawOval(skia.Rect.MakeXYWH(34, 6, 16, 14), fill(rgb("#5c1420")))
    else:
        c.drawLine(32, 10 + chew * 0.4, 44, 8, stroke(INK, 2.5))
    # beard
    bd = path_from([(18, 16), (28, 16), (22, 38 + chew)])
    c.drawPath(bd, fill(rgb("#ddd6c8"))); c.drawPath(bd, stroke(INK, 2))
    if parsley:
        for k in range(5):
            a = -0.6 + k * 0.3
            lx, ly = 50 + math.cos(a) * 26, 10 + math.sin(a) * 26 + chew * 0.5
            c.drawLine(42, 12, lx, ly, stroke(rgb("#2f7d32"), 3))
            c.drawCircle(lx, ly, 8, fill(rgb("#3fa34d"))); c.drawCircle(lx, ly, 8, stroke(rgb("#1e5b23"), 1.5))
    c.restore()
    c.restore()


def parsley(c, x, y, s, t, rot=0.0):
    """Big cartoon parsley sprig."""
    c.save(); c.translate(x, y); c.rotate(rot + math.sin(t * 2) * 3); c.scale(s / 100, s / 100)
    stems = [(-30, -150), (0, -175), (35, -145), (-55, -100), (55, -95)]
    for sx, sy in stems:
        p = skia.Path(); p.moveTo(0, 60); p.quadTo(sx * 0.3, sy * 0.4, sx, sy)
        c.drawPath(p, stroke(rgb("#2e7d32"), 9)); c.drawPath(p, stroke(with_alpha(INK, 0.5), 2))
        for k in range(7):
            a = k / 7 * math.tau
            lx, ly = sx + math.cos(a) * 26, sy + math.sin(a) * 22
            leaf = skia.Path(); leaf.addCircle(lx, ly, 20)
            c.drawPath(leaf, fill(mix(rgb("#43a047"), rgb("#7cc96b"), hash01(sx, k))))
            c.drawPath(leaf, stroke(rgb("#1b5e20"), 3))
    c.drawLine(0, 60, 0, 140, stroke(rgb("#2e7d32"), 12))
    c.restore()


# ====================================================================== vehicles
def heli(c, x, y, s, t, facing=1, rope=0.0, door=True, col="#5d6b4f"):
    """Generic twin-engine transport helicopter, side view. s ~ fuselage half-length."""
    c.save(); c.translate(x, y); c.scale(facing * s / 100, s / 100)
    body_c = rgb(col)
    if rope > 0:
        c.drawLine(10, 30, 10, 30 + rope, stroke(rgb("#3b2f22"), 5))
    # tail boom
    tb = path_from([(-60, -10), (-210, -18), (-215, -6), (-60, 14)])
    c.drawPath(tb, fill(body_c)); c.drawPath(tb, stroke(INK, 4))
    fin = path_from([(-200, -14), (-232, -60), (-214, -60), (-188, -12)])
    c.drawPath(fin, fill(body_c)); c.drawPath(fin, stroke(INK, 4))
    # tail rotor
    a = t * 60
    c.drawCircle(-220, -40, 26, fill(with_alpha(rgb("#d9dde2"), 0.35)))
    c.drawLine(-220 + math.cos(a) * 26, -40 + math.sin(a) * 26, -220 - math.cos(a) * 26, -40 - math.sin(a) * 26, stroke(INK, 3))
    # fuselage
    fu = skia.Path()
    fu.moveTo(-80, -40); fu.lineTo(60, -44); fu.cubicTo(105, -42, 120, -10, 112, 18)
    fu.lineTo(100, 38); fu.lineTo(-70, 40); fu.cubicTo(-92, 30, -96, -20, -80, -40); fu.close()
    c.drawPath(fu, lin_grad((0, -44), (0, 40), [mix(body_c, rgb("#ffffff"), 0.2), body_c, mix(body_c, rgb("#000000"), 0.3)]))
    c.drawPath(fu, stroke(INK, 4))
    win = path_from([(64, -38), (104, -30), (110, -2), (70, -4)])
    c.drawPath(win, fill(rgb("#7fb4d6"))); c.drawPath(win, stroke(INK, 3))
    if door:
        c.drawRect(skia.Rect.MakeLTRB(-30, -30, 30, 30), fill(rgb("#1a1d22")))
        c.drawRect(skia.Rect.MakeLTRB(-30, -30, 30, 30), stroke(INK, 3))
    for wx in (-50, 40):
        c.drawCircle(wx, 48, 10, fill(rgb("#222222")))
    # engine housing + rotor mast
    c.drawRRect(rrect(-40, -66, 90, 24, 10), fill(mix(body_c, rgb("#000000"), 0.15)))
    c.drawRRect(rrect(-40, -66, 90, 24, 10), stroke(INK, 3))
    c.drawRect(skia.Rect.MakeLTRB(2, -84, 10, -66), fill(INK))
    # main rotor: blur disc + blades
    c.drawOval(skia.Rect.MakeLTRB(-190, -96, 200, -76), fill(with_alpha(rgb("#d9dde2"), 0.28)))
    for k in range(4):
        aa = t * 28 + k * math.pi / 2
        bx = math.cos(aa) * 195
        c.drawLine(6, -86, 6 + bx, -86 + math.sin(aa) * 5, stroke(with_alpha(INK, 0.75), 6))
    c.restore()


def ship_hull(c, pts, col, ink=4):
    p = path_from(pts)
    c.drawPath(p, fill(col)); c.drawPath(p, stroke(INK, ink))


def _radar(c, x, y, w, t):
    sx = math.cos(t * 3.2)
    c.save(); c.translate(x, y); c.scale(sx if abs(sx) > 0.08 else 0.08, 1)
    c.drawRRect(rrect(-w / 2, -w * 0.12, w, w * 0.24, w * 0.1), fill(rgb("#c9d1d9")))
    c.drawRRect(rrect(-w / 2, -w * 0.12, w, w * 0.24, w * 0.1), stroke(INK, 2.5))
    c.restore()


def warship(c, x, y, L, kind, t, facing=1, surf=1.0, ensign=True):
    """Spanish navy ships, side view (generic, detailed). y = waterline. kind: frigate, corvette, sub, lpd, patrol."""
    c.save(); c.translate(x, y); c.scale(facing, 1)
    u = L / 100.0
    hull_top, hull_mid, hull_low = rgb("#9aa6b2"), rgb("#7c8895"), rgb("#56616c")
    sup, sup2, win = rgb("#a7b2bd"), rgb("#8e9aa6"), rgb("#2b3d52")
    lw = max(2.0, 0.35 * u)
    def box(l, tp, r, b, col=sup):
        rr = skia.Rect.MakeLTRB(l * u, tp * u, r * u, b * u)
        c.drawRect(rr, lin_grad((0, tp * u), (0, b * u), [mix(col, rgb("#ffffff"), 0.18), col]))
        c.drawRect(rr, stroke(INK, lw))
    def windows(l, tp, n, step, w=2.2, h=1.8):
        for i in range(n):
            c.drawRect(skia.Rect.MakeXYWH((l + i * step) * u, tp * u, w * u, h * u), fill(win))
    def hull(pts):
        p = path_from([(px * u, py * u) for px, py in pts])
        c.drawPath(p, lin_grad((0, -16 * u), (0, 0), [hull_top, hull_mid, hull_low], [0, 0.55, 1]))
        c.drawRect(skia.Rect.MakeLTRB(-50 * u, -1.4 * u, 47 * u, 0), fill(rgb("#202227")))
        c.drawPath(p, stroke(INK, lw * 1.2))
        return p
    if kind != "sub":
        refl = path_from([(-50 * u, 0), (46 * u, 0), (40 * u, 5 * u), (-46 * u, 4 * u)])
        c.drawPath(refl, fill(with_alpha(rgb("#0e3a5c"), 0.35)))
    if kind in ("frigate", "corvette"):
        big = kind == "frigate"
        hull([(-50, 0), (-50, -9), (-10, -9.5), (30, -10.5), (50, -14), (45, -6), (42, 0)])
        c.drawLine(-50 * u, -9 * u, 50 * u, -14 * u, stroke(with_alpha(rgb("#ffffff"), 0.5), lw))
        for xx in range(-48, 48, 2):
            yy = -9 - max(0, (xx + 10)) * 0.08 if xx > -10 else -9
            c.drawLine(xx * u, yy * u, xx * u, (yy - 1.3) * u, stroke(with_alpha(INK, 0.6), max(1, 0.12 * u)))
        if big:
            box(-44, -16, -20, -9, sup2)                      # hangar
            c.drawLine(-49 * u, -9.4 * u, -45 * u, -9.4 * u, stroke(rgb("#f5f5f5"), lw))
            box(-20, -22, 12, -9)                             # main superstructure
            box(-12, -28, 8, -22, sup2)                       # bridge
            windows(-11, -26.6, 6, 3.1)
            windows(-18, -19, 8, 3.6, 2.0, 1.6)
            box(-4, -33, 3, -26, rgb("#6f7a86"))              # funnel
            c.drawRect(skia.Rect.MakeLTRB(-4.2 * u, -34.5 * u, 3.2 * u, -33 * u), fill(INK))
            c.drawLine(10 * u, -22 * u, 13 * u, -46 * u, stroke(INK, lw)); c.drawLine(16 * u, -22 * u, 13 * u, -46 * u, stroke(INK, lw))
            c.drawLine(9 * u, -38 * u, 17 * u, -38 * u, stroke(INK, lw))
            _radar(c, 13 * u, -47.5 * u, 9 * u, t)
            c.drawCircle(-14 * u, -24 * u, 2.6 * u, fill(rgb("#e9edf1"))); c.drawCircle(-14 * u, -24 * u, 2.6 * u, stroke(INK, lw * 0.7))
            # missile launcher + gun
            c.drawRect(skia.Rect.MakeLTRB(22 * u, -12.5 * u, 27 * u, -10.3 * u), fill(sup2))
            c.drawLine(24.5 * u, -12.5 * u, 30 * u, -16 * u, stroke(INK, lw * 1.4))
            gun = path_from([(33 * u, -11 * u), (39 * u, -11.6 * u), (38 * u, -14.5 * u), (34 * u, -14.3 * u)])
            c.drawPath(gun, fill(sup)); c.drawPath(gun, stroke(INK, lw))
            c.drawLine(38 * u, -13.2 * u, 46 * u, -13.8 * u, stroke(INK, lw * 1.3))
        else:
            box(-14, -20, 14, -10)
            box(-6, -26, 10, -20, sup2)
            windows(-5, -24.6, 4, 3.6)
            box(-22, -19, -14, -10, rgb("#6f7a86"))
            c.drawLine(4 * u, -26 * u, 4 * u, -42 * u, stroke(INK, lw))
            _radar(c, 4 * u, -43 * u, 7 * u, t)
            gun = path_from([(26 * u, -11.5 * u), (31 * u, -12 * u), (30 * u, -14.5 * u), (27 * u, -14.3 * u)])
            c.drawPath(gun, fill(sup)); c.drawPath(gun, stroke(INK, lw))
            c.drawLine(30 * u, -13.3 * u, 38 * u, -14 * u, stroke(INK, lw * 1.2))
        for fx in (-30, -24):
            c.drawRRect(rrect(fx * u, -11 * u, 4 * u, 1.8 * u, 0.8 * u), fill(rgb("#e0c060")))
    elif kind == "lpd":
        hull([(-50, 0), (-50, -14), (40, -14.5), (50, -19), (46, -7), (43, 0)])
        c.drawLine(-50 * u, -14 * u, 50 * u, -19 * u, stroke(with_alpha(rgb("#ffffff"), 0.5), lw))
        c.drawRect(skia.Rect.MakeLTRB(-50 * u, -16 * u, -6 * u, -14 * u), fill(rgb("#4a535c")))
        for k in range(4):
            c.drawLine((-46 + k * 10) * u, -15 * u, (-42 + k * 10) * u, -15 * u, stroke(rgb("#f5f5f5"), lw))
        box(-6, -32, 30, -14)
        box(2, -40, 24, -32, sup2)
        windows(3, -38.3, 6, 3.4)
        windows(-4, -28, 9, 3.6, 2.2, 1.6)
        box(14, -46, 20, -40, rgb("#6f7a86"))
        c.drawLine(26 * u, -40 * u, 28 * u, -60 * u, stroke(INK, lw))
        c.drawLine(24 * u, -52 * u, 32 * u, -52 * u, stroke(INK, lw))
        _radar(c, 28 * u, -61 * u, 9 * u, t)
        c.drawCircle(8 * u, -43 * u, 3 * u, fill(rgb("#e9edf1"))); c.drawCircle(8 * u, -43 * u, 3 * u, stroke(INK, lw * 0.7))
        c.drawRect(skia.Rect.MakeLTRB(-50 * u, -10 * u, -46 * u, -2 * u), fill(rgb("#3b434b")))   # stern gate
    elif kind == "sub":
        rise = clamp(surf)
        c.save()
        c.clipRect(skia.Rect.MakeLTRB(-70 * u, -120 * u, 70 * u, 0.6 * u))       # only what's above the waterline
        c.translate(0, (1 - rise) * 30 * u)
        hullp = skia.Path(); hullp.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-50 * u, -6 * u, 46 * u, 8 * u), 7 * u, 7 * u))
        c.drawPath(hullp, lin_grad((0, -6 * u), (0, 8 * u), [rgb("#4a525a"), rgb("#2b3137"), rgb("#1c2024")]))
        c.drawPath(hullp, stroke(INK, lw))
        sail = path_from([(-4 * u, -6 * u), (0, -24 * u), (15 * u, -24 * u), (19 * u, -6 * u)])
        c.drawPath(sail, lin_grad((-4 * u, 0), (19 * u, 0), [rgb("#525b63"), rgb("#2f353b")])); c.drawPath(sail, stroke(INK, lw))
        c.drawRect(skia.Rect.MakeLTRB(-6 * u, -19 * u, 26 * u, -17 * u), fill(rgb("#3a4148")))
        c.drawLine(9 * u, -24 * u, 9 * u, -34 * u, stroke(INK, lw * 1.2)); c.drawLine(9 * u, -34 * u, 13 * u, -34 * u, stroke(INK, lw * 1.2))
        c.drawLine(4 * u, -24 * u, 4 * u, -30 * u, stroke(INK, lw))
        c.restore()
        foam = 0.5 + 0.5 * rise
        for i in range(12):
            fx = -48 * u + i * 8.5 * u
            ph = math.sin(t * 5 + i)
            c.drawOval(skia.Rect.MakeXYWH(fx, -1.2 * u + ph * 0.6 * u, 9 * u, 2.6 * u), fill(with_alpha(rgb("#ffffff"), 0.8 * foam)))
    elif kind == "patrol":
        hp_ = path_from([(-50 * u, 0), (-50 * u, -12 * u), (40 * u, -12 * u), (50 * u, -18 * u), (42 * u, 0)])
        c.drawPath(hp_, lin_grad((0, -18 * u), (0, 0), [rgb("#ffffff"), rgb("#e4e8e4")])); c.drawPath(hp_, stroke(INK, lw * 1.2))
        stripe = path_from([(14 * u, -12 * u), (24 * u, -12 * u), (12 * u, 0), (2 * u, 0)])
        c.drawPath(stripe, fill(rgb("#1f7a3a")))
        c.drawRect(skia.Rect.MakeLTRB(-50 * u, -1.4 * u, 44 * u, 0), fill(rgb("#202227")))
        box(-20, -26, 18, -12, rgb("#eef1ee"))
        windows(-16, -23, 4, 8, 6, 5)
        c.drawLine(0, -26 * u, 0, -40 * u, stroke(INK, lw))
        _radar(c, 0, -41 * u, 8 * u, t)
        c.drawCircle(6 * u, -30 * u, 1.6 * u, fill(rgb("#3b82f6" if int(t * 3) % 2 else "#93c5fd")))
    if ensign and kind != "sub":
        c.drawLine(-48 * u, -10 * u, -48 * u, -22 * u, stroke(INK, lw * 0.7))
        flag_cloth(c, -48 * u - 9 * u, -22 * u, 9 * u, 6 * u, t, "spain", amp=0.08)
    if kind != "sub":
        for i in range(4):
            ph = (t * 1.3 + i / 4) % 1
            c.drawLine(44 * u + ph * 6 * u, -1 * u, 54 * u + ph * 10 * u, 2 * u, stroke(with_alpha(rgb("#ffffff"), 0.8 * (1 - ph)), max(2, 0.4 * u)))
            c.drawLine(-50 * u - ph * 30 * u, 0.5 * u, -80 * u - ph * 40 * u, 1.5 * u, stroke(with_alpha(rgb("#ffffff"), 0.6 * (1 - ph)), max(2, 0.5 * u)))
    c.restore()


def tent(c, x, y, w, h, col="#6b7046"):
    p = path_from([(x - w / 2, y), (x, y - h), (x + w / 2, y)])
    c.drawPath(p, lin_grad((x - w / 2, 0), (x + w / 2, 0), [mix(rgb(col), rgb("#ffffff"), 0.12), rgb(col), mix(rgb(col), rgb("#000000"), 0.25)]))
    c.drawPath(p, stroke(INK, 4))
    door = path_from([(x - w * 0.12, y), (x, y - h * 0.6), (x + w * 0.12, y)])
    c.drawPath(door, fill(rgb("#2a2c1c")))
    c.drawLine(x, y - h, x, y - h - 18, stroke(INK, 4))


# ====================================================================== scenes
class Scene:
    BASE = (540, 960)

    def back(self, c, cam, t, P):
        pass

    def front(self, c, cam, t, P):
        pass


def strait_sky(c, cam, t, mode, seed=1):
    if mode == "dawn":
        sun = cam.to_screen(820, 1180, 0.06)
        sky(c, "#3b4a7a", "#e98a5f", "#ffcf8f", sun=(sun[0], sun[1], "#ffb36b"), sun_r=200)
        clouds(c, cam, t, seed, 6, 500, 1000, depth=0.12, speed=60, col="#ffd7c2", shade="#c9897a", alpha=0.9)
    elif mode == "wind":
        sky(c, "#4f8fcf", "#9fc9ee", "#dcefff")
        clouds(c, cam, t, seed, 8, 450, 1050, depth=0.12, speed=90, col="#ffffff", shade="#b7c7d8")
    else:
        sky(c, "#2f8ae6", "#7cc3f7", "#d6f0ff")
        clouds(c, cam, t, seed, 6, 450, 1000, depth=0.12, speed=16)


class Island(Scene):
    """Perejil islet. Island top (where actors stand) y≈1560; sea level y≈1720."""
    BASE = (540, 1450)

    def back(self, c, cam, t, P):
        mode = P.get("sky", "day")
        wind = 1.0 if mode in ("wind", "dawn") and P.get("wind", True) else 0.3
        strait_sky(c, cam, t, mode, seed=61)
        # Spain on the far horizon (left), Jebel Musa + Moroccan coast (right, close)
        layer(c, cam, 0.18)
        ridge(c, [(-900, 1330), (-600, 1300), (-300, 1310), (0, 1290), (300, 1318), (600, 1330)], "#8fa6c4", "#a9bdd6", 1345)
        c.restore()
        layer(c, cam, 0.42)
        ridge(c, [(600, 1345), (760, 1180), (900, 1040), (1000, 980), (1120, 1010), (1260, 1120), (1500, 1200), (1900, 1250), (2400, 1300)],
              "#8c8f7a" if mode != "dawn" else "#9a7a72", "#6f7d5a" if mode != "dawn" else "#7d6157", 1400)
        for i in range(10):
            rx = 820 + i * 70 + hash01(i) * 30
            c.drawLine(rx, 1080 + i * 18, rx + 40, 1190 + i * 14, stroke(with_alpha(rgb("#5d5f52"), 0.35), 5))
        c.restore()
        gulls(c, cam, t, 62, 5, -400, 1500, 700, 1050, depth=0.5, speed=45 + 40 * wind)
        # sea
        layer(c, cam, 0.65)
        top = "#3d8fd0" if mode != "dawn" else "#5a7fb0"
        sea(c, t * (1 + wind), -1500, 2700, 1345, 2900, top, "#0f4f86", lines=14, seed=63,
            line_col="#ffffff" if mode != "dawn" else "#ffd8b8")
        if wind > 0.5:
            for i in range(30):
                ph = (t * (0.9 + hash01(i)) + hash01(i, "p")) % 1
                wx = -800 + ((hash01(i, "x") * 3000 + t * 220) % 3200)
                wy = 1380 + hash01(i, "y") * 420
                c.drawLine(wx, wy, wx + 40 + 30 * ph, wy - 4, stroke(with_alpha(rgb("#ffffff"), 0.75 * math.sin(ph * math.pi)), 5))
        c.restore()
        # the islet (depth 1)
        layer(c, cam, 1.0)
        bob = 0
        rock = smooth_path([(40, 1730), (90, 1600), (170, 1540), (290, 1510), (420, 1525), (560, 1500), (700, 1520),
                            (830, 1545), (930, 1600), (1010, 1730)], close=False, tension=0.4)
        rock.lineTo(1010, 1760); rock.lineTo(40, 1760); rock.close()
        c.drawPath(rock, lin_grad((0, 1500), (0, 1760), [rgb("#d8cfb8"), rgb("#b9ab8c"), rgb("#8f8169")]))
        for k in range(6):
            yy = 1600 + k * 24
            c.drawLine(80 + k * 10, yy, 980 - k * 15, yy + 6, stroke(with_alpha(rgb("#7d705a"), 0.35), 4))
        for k in range(9):
            cx = 120 + k * 100 + hash01(k, "c") * 40
            c.drawLine(cx, 1610, cx + 14, 1740, stroke(with_alpha(rgb("#6f624e"), 0.4), 5))
        c.drawPath(rock, stroke(INK, 5))
        # scrub on top
        top_pts = [(170, 1545), (290, 1515), (420, 1528), (560, 1505), (700, 1523), (830, 1548)]
        for i in range(26):
            u = i / 25
            k = min(len(top_pts) - 2, int(u * (len(top_pts) - 1)))
            f = u * (len(top_pts) - 1) - k
            bx = lerp(top_pts[k][0], top_pts[k + 1][0], f) + (hash01(i, "bx") - 0.5) * 30
            by = lerp(top_pts[k][1], top_pts[k + 1][1], f) + 8
            r = 22 + 18 * hash01(i, "br")
            sw = math.sin(t * 3 * (0.5 + wind) + i) * 4 * wind
            c.drawCircle(bx + sw, by, r, fill(mix(rgb("#5f8a3a"), rgb("#88a84f"), hash01(i, "bc"))))
            c.drawCircle(bx + sw, by, r, stroke(with_alpha(rgb("#2f4a1f"), 0.6), 2.5))
        # surf foam around the base
        for i in range(24):
            fx = 40 + i * 42
            ph = math.sin(t * 2.2 + i * 0.7)
            c.drawOval(skia.Rect.MakeXYWH(fx - 30, 1722 + ph * 6, 70, 22), fill(with_alpha(rgb("#ffffff"), 0.75)))
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.12)
        mode = P.get("sky", "day")
        sea(c, t * 1.3, -1600, 2800, 1790, 2900, "#2a7fc0" if mode != "dawn" else "#4c6f9c", "#0b3f6e", lines=6, sparkle=True, seed=64)
        for i in range(16):
            x = -400 + i * 140 + math.sin(t * 1.6 + i) * 20
            c.drawOval(skia.Rect.MakeXYWH(x, 1782 + math.sin(t * 2 + i) * 8, 120, 26), fill(with_alpha(rgb("#ffffff"), 0.6)))
        c.restore()


class Navy(Scene):
    """Open sea, Spanish navy. Horizon y≈1250."""
    BASE = (540, 1400)

    def back(self, c, cam, t, P):
        strait_sky(c, cam, t, P.get("sky", "day"), seed=71)
        layer(c, cam, 0.25)
        ridge(c, [(-900, 1250), (-400, 1225), (100, 1238), (600, 1220), (1200, 1240), (1900, 1250)], "#9db3cc", "#b5c7da", 1262)
        c.restore()
        layer(c, cam, 0.6)
        sea(c, t * 1.4, -1600, 2800, 1258, 2900, "#3d8fd0", "#0f4f86", lines=16, seed=72)
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.15)
        sea(c, t * 1.6, -1600, 2800, 1880, 2500, "#2a7fc0", "#0b3f6e", lines=5, seed=73)
        c.restore()


class Patrol(Scene):
    """Patrol boat in the foreground, islet small in the distance."""
    BASE = (540, 1400)

    def back(self, c, cam, t, P):
        strait_sky(c, cam, t, "day", seed=81)
        layer(c, cam, 0.4)
        ridge(c, [(500, 1300), (700, 1150), (850, 1060), (1000, 1100), (1300, 1220), (1800, 1290)], "#8c8f7a", "#6f7d5a", 1320)
        sea(c, t, -1600, 2800, 1300, 2900, "#3d8fd0", "#0f4f86", lines=12, seed=82)
        # distant islet with a tiny Moroccan flag
        isl = smooth_path([(120, 1330), (170, 1290), (260, 1280), (340, 1295), (380, 1330)], close=True)
        c.drawPath(isl, fill(rgb("#c8bc9f"))); c.drawPath(isl, stroke(INK, 3))
        for i in range(6):
            c.drawCircle(170 + i * 34, 1286, 12, fill(rgb("#6f8f45")))
        flagpole(c, 270, 1282, 60, t, "morocco", w=34)
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.12)
        sea(c, t * 1.5, -1600, 2800, 1860, 2500, "#2a7fc0", "#0b3f6e", lines=5, seed=83)
        c.restore()


class Press(Scene):
    """Madrid press room: backdrop, flag, podium with microphones. Podium top y≈1560."""
    BASE = (540, 1430)

    def back(self, c, cam, t, P):
        layer(c, cam, 1.0)
        c.drawRect(skia.Rect.MakeLTRB(-900, -300, 2100, 1900), lin_grad((0, 600), (0, 1700), [rgb("#1e3a6b"), rgb("#13284d")]))
        for j in range(12):
            for i in range(-8, 24):
                c.drawCircle(i * 120 + (j % 2) * 60, 500 + j * 110, 6, fill(with_alpha(rgb("#ffffff"), 0.06)))
        c.drawRect(skia.Rect.MakeLTRB(-900, 1700, 2100, 2600), fill(rgb("#2a2420")))
        # flag on pole with fringe
        c.drawLine(880, 1700, 880, 820, stroke(rgb("#d4a637"), 12))
        c.drawCircle(880, 812, 16, fill(rgb("#d4a637")))
        fw, fh = 280, 190
        drape = [(880 - fw * i / 8 - 6 * math.sin(t * 2 + i), 830 + 12 * math.sin(i * 0.8)) for i in range(9)]
        fl = path_from(drape + [(x, y + fh + 140) for x, y in reversed(drape)])
        c.save(); c.clipPath(fl, doAntiAlias=True)
        c.drawRect(skia.Rect.MakeLTRB(560, 800, 900, 1200), fill(rgb("#AA151B")))
        c.drawRect(skia.Rect.MakeLTRB(560, 900, 900, 1060), fill(rgb("#F1BF00")))
        c.restore()
        c.drawPath(fl, stroke(INK, 3))
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.0)
        # podium
        pod = path_from([(340, 1560), (740, 1560), (700, 1900), (380, 1900)])
        c.drawPath(pod, lin_grad((340, 0), (740, 0), [rgb("#6b4529"), rgb("#8f6240"), rgb("#5a3a22")]))
        c.drawPath(pod, stroke(INK, 5))
        c.drawRect(skia.Rect.MakeLTRB(320, 1540, 760, 1566), fill(rgb("#7a5233"))); c.drawRect(skia.Rect.MakeLTRB(320, 1540, 760, 1566), stroke(INK, 4))
        c.drawCircle(540, 1700, 60, stroke(with_alpha(rgb("#d4a637"), 0.7), 6))
        cols = ["#d7263d", "#2563eb", "#16a34a", "#f59e0b", "#7c3aed", "#0f172a"]
        for i, col in enumerate(cols):
            mx = 420 + i * 48
            ang = (i - 2.5) * 6
            c.save(); c.translate(mx, 1545); c.rotate(ang)
            c.drawLine(0, 0, 0, -50, stroke(rgb("#2a2a30"), 6))
            c.drawRRect(rrect(-14, -86, 28, 42, 12), fill(rgb(col))); c.drawRRect(rrect(-14, -86, 28, 42, 12), stroke(INK, 3))
            c.restore()
        c.restore()


class Office(Scene):
    """Powell's office: window, US flag, desk with phones, wall clock. Desk top y≈1600."""
    BASE = (540, 1430)

    def back(self, c, cam, t, P):
        layer(c, cam, 1.0)
        c.drawRect(skia.Rect.MakeLTRB(-900, -300, 2100, 1900), lin_grad((0, 500), (0, 1700), [rgb("#e9dcc3"), rgb("#d6c4a3")]))
        for i in range(-10, 26):
            c.drawLine(i * 110, 1200, i * 110, 1900, stroke(with_alpha(rgb("#8a6a43"), 0.35), 4))
        c.drawRect(skia.Rect.MakeLTRB(-900, 1180, 2100, 1200), fill(rgb("#8a6a43")))
        # window with generic city skyline
        c.drawRect(skia.Rect.MakeXYWH(-180, 560, 520, 520), lin_grad((0, 560), (0, 1080), [rgb("#7cc3f7"), rgb("#e2f3ff")]))
        for i in range(9):
            bh = 120 + 160 * hash01(i, "b")
            c.drawRect(skia.Rect.MakeXYWH(-170 + i * 58, 1080 - bh, 50, bh), fill(rgb("#9fb3c8")))
        c.drawRect(skia.Rect.MakeXYWH(-180, 560, 520, 520), stroke(rgb("#f6f1e6"), 22))
        c.drawLine(80, 560, 80, 1080, stroke(rgb("#f6f1e6"), 12))
        # wall clock (spins fast during the "whole Saturday" gag)
        cx, cy = 700, 760
        spin = P.get("spin_from")
        rate = 0.0
        if spin is not None:
            rate = clamp((t - spin) / 0.5) * P.get("spin_rate", 6.0)
        ang_m = (t * 0.1 + (t - (spin or t)) * rate) * math.tau if spin is not None and t > spin else t * 0.1 * math.tau
        c.drawCircle(cx, cy, 120, fill(rgb("#fffaf0"))); c.drawCircle(cx, cy, 120, stroke(rgb("#3b2a1a"), 12))
        for k in range(12):
            a = k / 12 * math.tau
            c.drawLine(cx + math.cos(a) * 95, cy + math.sin(a) * 95, cx + math.cos(a) * 108, cy + math.sin(a) * 108, stroke(INK, 5))
        c.drawLine(cx, cy, cx + math.sin(ang_m) * 90, cy - math.cos(ang_m) * 90, stroke(INK, 7))
        c.drawLine(cx, cy, cx + math.sin(ang_m / 12) * 60, cy - math.cos(ang_m / 12) * 60, stroke(INK, 10))
        c.drawCircle(cx, cy, 10, fill(INK))
        c.drawRRect(rrect(cx - 130, cy + 150, 260, 66, 12), fill(rgb("#3b2a1a")))
        draw_text(c, "SATURDAY", cx, cy + 196, "bold", 40, rgb("#ffe7a3"), "center")
        # US flag on pole
        c.drawLine(1290, 1700, 1290, 860, stroke(rgb("#d4a637"), 12))
        flag_cloth(c, 1290 - 260, 870, 250, 160, t, "usa", amp=0.05)
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.0)
        c.drawRect(skia.Rect.MakeLTRB(-900, 1600, 2100, 2600), lin_grad((0, 1600), (0, 2000), [rgb("#6b4529"), rgb("#3e2715")]))
        c.drawRect(skia.Rect.MakeLTRB(-900, 1590, 2100, 1620), fill(rgb("#8f6240")))
        for i, col in enumerate(["#2b2b33", "#b91c1c", "#2b2b33"]):
            px = 640 + i * 150
            c.drawRRect(rrect(px, 1540, 120, 56, 14), fill(rgb(col))); c.drawRRect(rrect(px, 1540, 120, 56, 14), stroke(INK, 3))
            c.drawRRect(rrect(px + 10, 1515, 100, 30, 14), fill(rgb(col))); c.drawRRect(rrect(px + 10, 1515, 100, 30, 14), stroke(INK, 3))
            ring = P.get("ring_from")
            if ring is not None and t > ring and int((t - ring) * 6 + i) % 3 == 0:
                c.save(); c.translate(px + 60, 1500)
                for k in (1, 2):
                    arc = skia.Path(); arc.addArc(skia.Rect.MakeXYWH(-30 * k, -30 * k, 60 * k, 60 * k), -150, 120)
                    c.drawPath(arc, stroke(rgb("#d7263d"), 5))
                c.restore()
        for i in range(4):
            pr = skia.Rect.MakeXYWH(120 + i * 10, 1555 - i * 8, 220, 50)
            c.drawRect(pr, fill(rgb("#f6f0de"))); c.drawRect(pr, stroke(INK, 2))
        c.restore()


SCENES = dict(island=Island(), navy=Navy(), patrol=Patrol(), press=Press(), office=Office())


# ====================================================================== camera-anchored props
def _path_pos(p, u, dur, t0, t):
    pts = p["path"]
    f = clamp(u / p.get("travel", dur))
    f = ease(p.get("ease", "linear"), f) if p.get("ease") else f
    n = len(pts) - 1
    i = min(n - 1, int(f * n))
    lf = f * n - i
    x = lerp(pts[i][0], pts[i + 1][0], lf)
    y = lerp(pts[i][1], pts[i + 1][1], lf)
    facing = 1 if pts[i + 1][0] >= pts[i][0] else -1
    return x, y, facing


def draw_cam_prop(c, pr, t, cam):
    k, p = pr["kind"], pr["p"]
    u = t - pr["t0"]
    dur = max(1e-3, pr["t1"] - pr["t0"])
    pop = 1.0 if pr["instant"] or not p.get("pop", True) else ease_out_back(clamp(u / 0.3), 2.4)
    if k == "goat":
        if "path" in p:
            x, y, fc = _path_pos(p, u, dur, pr["t0"], t)
            facing = p.get("facing", fc)
        else:
            x, y, facing = p["x"], p["y"], p.get("facing", 1)
        mode = p.get("mode", "chew")
        if p.get("bleat_at") is not None and 0 <= u - p["bleat_at"] < 0.8:
            mode = "bleat"
        c.save(); c.translate(x, y); c.scale(pop, pop); c.translate(-x, -y)
        goat(c, x, y, p.get("s", 80), t, facing=facing, mode=mode, parsley=p.get("parsley", False), seed=p.get("seed", 0),
             crown=p.get("crown", False))
        c.restore()
    elif k == "parsley":
        x, y = p.get("x", 540), p.get("y", 900)
        if p.get("fall"):
            f = clamp(u / 0.6)
            y = lerp(y - 900, y, ease("out", f)) - abs(math.sin(f * 8)) * 60 * (1 - f)
        c.save(); c.translate(x, y); c.scale(pop, pop); c.translate(-x, -y)
        parsley(c, x, y, p.get("s", 100), t, p.get("rot", 0))
        c.restore()
    elif k == "heli":
        if "path" in p:
            x, y, fc = _path_pos(p, u, dur, pr["t0"], t)
            facing = p.get("facing", fc)
        else:
            x, y, facing = p["x"], p["y"], p.get("facing", 1)
        y += math.sin(t * 2.4 + p.get("seed", 0)) * 8
        rope = 0.0
        if p.get("rope"):
            ra = p.get("rope_at", 0.0)
            rope = clamp((u - ra) / 0.4) * p["rope"]
        heli(c, x, y, p.get("s", 120), t, facing=facing, rope=rope, col=p.get("col", "#5d6b4f"))
    elif k == "ship":
        if "path" in p:
            x, y, fc = _path_pos(p, u, dur, pr["t0"], t)
            facing = p.get("facing", fc)
        else:
            x, y, facing = p["x"], p["y"], p.get("facing", 1)
        y += math.sin(t * 1.2 + p.get("seed", 0)) * 3
        surf = 1.0
        if p.get("ship") == "sub" and p.get("surface_at") is not None:
            surf = ease("out", clamp((u - p["surface_at"]) / 0.8))
            if 0 < u - p["surface_at"] < 1.4:
                su = (u - p["surface_at"]) / 1.4
                L = p.get("L", 500)
                for i in range(22):
                    a = -math.pi * hash01(i, "sa")
                    rr = su * L * 0.4 * (0.4 + hash01(i, "sr"))
                    c.drawCircle(x + math.cos(a) * rr + (i - 11) * L * 0.02, y + math.sin(a) * rr * 0.8 + su * su * 120,
                                 L * 0.025 * (1 - su) + 3, fill(with_alpha(rgb("#ffffff"), 0.9 * (1 - su))))
        warship(c, x, y, p.get("L", 500), p.get("ship", "frigate"), t, facing=facing, surf=surf)
    elif k == "tent":
        x, y = p["x"], p["y"]
        c.save(); c.translate(x, y); c.scale(pop, pop); c.translate(-x, -y)
        tent(c, x, y, p.get("w", 180), p.get("h", 120))
        c.restore()
    elif k == "flagpole":
        x, y = p["x"], p["y"]
        rise = clamp(u / 0.5) if p.get("rise") else 1.0
        flagpole(c, x, y, p.get("h", 300) * (0.2 + 0.8 * ease_out_back(rise, 1.5)), t, p.get("country", "morocco"), w=p.get("w"))
    elif k == "flashes":
        for i in range(p.get("n", 8)):
            ph = (u * p.get("rate", 2.2) + hash01(i, "f")) % 1
            if ph < 0.12:
                fx = p.get("x0", 100) + hash01(i, int(u * 2.2 + hash01(i, "f")), "x") * (p.get("x1", 980) - p.get("x0", 100))
                fy = p.get("y", 1850) + (hash01(i, "y") - 0.5) * 80
                a = 1 - ph / 0.12
                c.drawCircle(fx, fy, 160 * a + 40, rad_grad((fx, fy), 200, [with_alpha(rgb("#ffffff"), 0.95 * a), with_alpha(rgb("#ffffff"), 0)]))
                c.drawPath(star_path(fx, fy, 70 * a + 10, 12, n=4), fill(with_alpha(rgb("#ffffff"), a)))
        # photographer silhouettes
        for i in range(5):
            sx = 120 + i * 210
            c.drawCircle(sx, 2010, 60, fill(rgb("#0b0d12")))
            c.drawRRect(rrect(sx - 34, 1900, 68, 50, 10), fill(rgb("#0b0d12")))
            c.drawCircle(sx, 1925, 18, fill(rgb("#2b3342")))
    elif k == "rope_slider":
        pass
    else:
        raise KeyError(f"unknown cam prop {k}")
