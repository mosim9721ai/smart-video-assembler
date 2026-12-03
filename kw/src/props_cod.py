"""The Cod Wars: ships + ground scenes, all procedural (generic silhouettes, no lettering or insignia).

Scenes: sea (stormy North Atlantic, waterline y≈1500), split (above/below water, waterline y≈1100),
summit (dark navy hall with a glowing wall map; table top y≈1600), port (grey 1970s fish docks, quay y≈1640).
Props: trawler, cgship (Icelandic coast guard), frigate, cutter (net cutter on a tow cable), net, fish school,
collision sparks.
"""
import math
import skia
from .draw import (fill, stroke, rgb, lerp, clamp, hash01, noise1, path_from, smooth_path, lin_grad, rad_grad,
                   blur, mix, with_alpha, draw_text, text_width, rrect, ease, smooth, ease_out_back, star_path, W, H)
from .scenery import layer, sky, clouds, ridge, sea, gulls, ground_band

INK = rgb("#1b1b22")


def flag_iceland(c, x, y, w, h, t):
    wv = [(x - w * i / 6, y + h * 0.10 * math.sin(t * 8 + i) * (i / 6)) for i in range(7)]
    fp = path_from(wv + [(px, py + h) for px, py in reversed(wv)])
    c.save(); c.clipPath(fp, doAntiAlias=True)
    c.drawRect(skia.Rect.MakeXYWH(x - w - 4, y - h, w + 8, h * 3), fill(rgb("#02529C")))
    c.drawRect(skia.Rect.MakeXYWH(x - w * 0.62 - h * 0.12, y - h, h * 0.24, h * 3), fill(rgb("#ffffff")))
    c.drawRect(skia.Rect.MakeXYWH(x - w - 4, y + h * 0.38, w + 8, h * 0.24), fill(rgb("#ffffff")))
    c.drawRect(skia.Rect.MakeXYWH(x - w * 0.62 - h * 0.06, y - h, h * 0.12, h * 3), fill(rgb("#DC1E35")))
    c.drawRect(skia.Rect.MakeXYWH(x - w - 4, y + h * 0.44, w + 8, h * 0.12), fill(rgb("#DC1E35")))
    c.restore()
    c.drawPath(fp, stroke(INK, max(1.5, h * 0.04)))


def flag_uk(c, x, y, w, h, t):
    wv = [(x - w * i / 6, y + h * 0.10 * math.sin(t * 8 + i) * (i / 6)) for i in range(7)]
    fp = path_from(wv + [(px, py + h) for px, py in reversed(wv)])
    c.save(); c.clipPath(fp, doAntiAlias=True)
    c.drawRect(skia.Rect.MakeXYWH(x - w - 4, y - h, w + 8, h * 3), fill(rgb("#012169")))
    for a, b in (((x - w, y), (x, y + h)), ((x - w, y + h), (x, y))):
        c.drawLine(*a, *b, stroke(rgb("#ffffff"), h * 0.2, cap="butt"))
        c.drawLine(*a, *b, stroke(rgb("#C8102E"), h * 0.07, cap="butt"))
    c.drawRect(skia.Rect.MakeXYWH(x - w * 0.5 - h * 0.17, y - h, h * 0.34, h * 3), fill(rgb("#ffffff")))
    c.drawRect(skia.Rect.MakeXYWH(x - w - 4, y + h * 0.33, w + 8, h * 0.34), fill(rgb("#ffffff")))
    c.drawRect(skia.Rect.MakeXYWH(x - w * 0.5 - h * 0.1, y - h, h * 0.2, h * 3), fill(rgb("#C8102E")))
    c.drawRect(skia.Rect.MakeXYWH(x - w - 4, y + h * 0.4, w + 8, h * 0.2), fill(rgb("#C8102E")))
    c.restore()
    c.drawPath(fp, stroke(INK, max(1.5, h * 0.04)))


# ====================================================================== ships (side view, bow to the right at facing=1)
def trawler(c, x, y, L, t, facing=1, roll=0.0, gallows=True):
    """1960s/70s British side trawler: high bow, black hull, white wheelhouse aft, gallows. y = waterline."""
    c.save(); c.translate(x, y); c.rotate(roll); c.scale(facing, 1)
    u = L / 100
    hull = skia.Path()
    hull.moveTo(-50 * u, 0); hull.lineTo(-50 * u, -10 * u); hull.lineTo(20 * u, -10 * u)
    hull.quadTo(40 * u, -12 * u, 50 * u, -20 * u); hull.quadTo(46 * u, -8 * u, 40 * u, 0); hull.close()
    c.drawPath(hull, lin_grad((0, -20 * u), (0, 0), [rgb("#3b4045"), rgb("#1f2326")]))
    c.drawRect(skia.Rect.MakeLTRB(-50 * u, -2.2 * u, 41 * u, 0), fill(rgb("#a33a2a")))
    c.drawLine(-50 * u, -10 * u, 20 * u, -10 * u, stroke(rgb("#e8e2d0"), 0.8 * u))
    c.drawPath(hull, stroke(INK, max(2, 0.4 * u)))
    # wheelhouse + funnel aft
    c.drawRect(skia.Rect.MakeLTRB(-34 * u, -22 * u, -14 * u, -10 * u), fill(rgb("#f2efe6")))
    c.drawRect(skia.Rect.MakeLTRB(-34 * u, -22 * u, -14 * u, -10 * u), stroke(INK, max(2, 0.35 * u)))
    for i in range(4):
        c.drawRect(skia.Rect.MakeXYWH((-32 + i * 4.5) * u, -20 * u, 3.2 * u, 3 * u), fill(rgb("#2d3e52")))
    c.drawRect(skia.Rect.MakeLTRB(-44 * u, -26 * u, -37 * u, -10 * u), fill(rgb("#2a2a2e")))
    c.drawRect(skia.Rect.MakeLTRB(-44 * u, -26 * u, -37 * u, -23 * u), fill(rgb("#a33a2a")))
    # masts + gallows
    c.drawLine(10 * u, -10 * u, 10 * u, -40 * u, stroke(INK, max(2, 0.5 * u)))
    c.drawLine(-24 * u, -22 * u, -24 * u, -38 * u, stroke(INK, max(2, 0.4 * u)))
    c.drawLine(10 * u, -40 * u, -24 * u, -38 * u, stroke(with_alpha(INK, 0.6), max(1, 0.15 * u)))
    if gallows:
        for gx in (26, -8):
            g = skia.Path(); g.moveTo(gx * u, -10.5 * u); g.quadTo((gx + 4) * u, -18 * u, (gx + 7) * u, -14 * u)
            c.drawPath(g, stroke(rgb("#7a3b2a"), max(2, 0.9 * u)))
    for i in range(3):
        ph = (t * 1.4 + i / 3) % 1
        c.drawCircle(-40 * u - ph * 8 * u, -28 * u - ph * 14 * u, (1.5 + ph * 3) * u, fill(with_alpha(rgb("#8a9098"), 0.4 * (1 - ph))))
    c.drawLine(-50 * u, -10 * u, -50 * u, -18 * u, stroke(INK, max(1.5, 0.25 * u)))
    flag_uk(c, -50 * u, -18 * u, 7 * u, 4.5 * u, t)
    c.restore()


def cgship(c, x, y, L, t, facing=1, roll=0.0, cutter_drum=True):
    """Icelandic coast guard patrol vessel: grey hull, white superstructure, gun fwd, Icelandic flag aft."""
    c.save(); c.translate(x, y); c.rotate(roll); c.scale(facing, 1)
    u = L / 100
    hull = skia.Path()
    hull.moveTo(-50 * u, 0); hull.lineTo(-50 * u, -9 * u); hull.lineTo(28 * u, -10 * u)
    hull.quadTo(44 * u, -12 * u, 50 * u, -17 * u); hull.quadTo(47 * u, -7 * u, 42 * u, 0); hull.close()
    c.drawPath(hull, lin_grad((0, -17 * u), (0, 0), [rgb("#9aa6b2"), rgb("#6d7884")]))
    c.drawRect(skia.Rect.MakeLTRB(-50 * u, -2 * u, 43 * u, 0), fill(rgb("#202227")))
    # diagonal hull band (generic, no lettering)
    band = path_from([(12 * u, -10 * u), (18 * u, -10 * u), (10 * u, -1 * u), (4 * u, -1 * u)])
    c.drawPath(band, fill(rgb("#c0392b")))
    c.drawPath(hull, stroke(INK, max(2, 0.4 * u)))
    c.drawRect(skia.Rect.MakeLTRB(-14 * u, -24 * u, 18 * u, -10 * u), fill(rgb("#f4f6f8")))
    c.drawRect(skia.Rect.MakeLTRB(-14 * u, -24 * u, 18 * u, -10 * u), stroke(INK, max(2, 0.35 * u)))
    c.drawRect(skia.Rect.MakeLTRB(-4 * u, -31 * u, 14 * u, -24 * u), fill(rgb("#f4f6f8")))
    c.drawRect(skia.Rect.MakeLTRB(-4 * u, -31 * u, 14 * u, -24 * u), stroke(INK, max(2, 0.3 * u)))
    for i in range(4):
        c.drawRect(skia.Rect.MakeXYWH((-2 + i * 4) * u, -29.5 * u, 2.8 * u, 2.4 * u), fill(rgb("#2d3e52")))
    c.drawRect(skia.Rect.MakeLTRB(-12 * u, -36 * u, -5 * u, -24 * u), fill(rgb("#c9d1d9")))
    c.drawLine(6 * u, -31 * u, 6 * u, -46 * u, stroke(INK, max(2, 0.4 * u)))
    gun = path_from([(30 * u, -11 * u), (35 * u, -11.5 * u), (34 * u, -14 * u), (31 * u, -14 * u)])
    c.drawPath(gun, fill(rgb("#aab4be"))); c.drawPath(gun, stroke(INK, max(1.5, 0.3 * u)))
    c.drawLine(34 * u, -13 * u, 41 * u, -13.6 * u, stroke(INK, max(2, 0.5 * u)))
    if cutter_drum:
        c.drawCircle(-40 * u, -12 * u, 3.4 * u, fill(rgb("#596673"))); c.drawCircle(-40 * u, -12 * u, 3.4 * u, stroke(INK, max(1.5, 0.3 * u)))
    c.drawLine(-48 * u, -9 * u, -48 * u, -19 * u, stroke(INK, max(1.5, 0.25 * u)))
    flag_iceland(c, -48 * u, -19 * u, 8 * u, 5.5 * u, t)
    c.restore()


def frigate(c, x, y, L, t, facing=1, roll=0.0):
    """Generic 1970s Royal Navy frigate silhouette (Leander-type)."""
    c.save(); c.translate(x, y); c.rotate(roll); c.scale(facing, 1)
    u = L / 100
    hull = skia.Path()
    hull.moveTo(-50 * u, 0); hull.lineTo(-50 * u, -8 * u); hull.lineTo(30 * u, -9 * u)
    hull.quadTo(44 * u, -11 * u, 50 * u, -15 * u); hull.quadTo(46 * u, -6 * u, 42 * u, 0); hull.close()
    c.drawPath(hull, lin_grad((0, -15 * u), (0, 0), [rgb("#8d99a6"), rgb("#5f6b77")]))
    c.drawRect(skia.Rect.MakeLTRB(-50 * u, -1.6 * u, 43 * u, 0), fill(rgb("#202227")))
    c.drawPath(hull, stroke(INK, max(2, 0.4 * u)))
    for l, tp, r, b in [(-40, -14, -18, -8), (-18, -22, 16, -8), (-6, -28, 12, -22)]:
        c.drawRect(skia.Rect.MakeLTRB(l * u, tp * u, r * u, b * u), fill(rgb("#9aa6b2")))
        c.drawRect(skia.Rect.MakeLTRB(l * u, tp * u, r * u, b * u), stroke(INK, max(1.5, 0.3 * u)))
    fun = path_from([(-14 * u, -22 * u), (-4 * u, -22 * u), (-5 * u, -32 * u), (-13 * u, -32 * u)])
    c.drawPath(fun, fill(rgb("#7b8794"))); c.drawPath(fun, stroke(INK, max(1.5, 0.3 * u)))
    c.drawRect(skia.Rect.MakeLTRB(-13.3 * u, -33.5 * u, -4.7 * u, -32 * u), fill(INK))
    c.drawLine(6 * u, -28 * u, 7 * u, -48 * u, stroke(INK, max(2, 0.45 * u)))
    c.drawLine(2 * u, -42 * u, 12 * u, -42 * u, stroke(INK, max(1.5, 0.3 * u)))
    sx = math.cos(t * 3)
    c.save(); c.translate(7 * u, -49 * u); c.scale(sx if abs(sx) > 0.1 else 0.1, 1)
    c.drawRRect(rrect(-4 * u, -0.9 * u, 8 * u, 1.8 * u, 0.6 * u), fill(rgb("#c9d1d9"))); c.restore()
    tur = path_from([(30 * u, -9.5 * u), (37 * u, -10 * u), (36 * u, -13.5 * u), (31 * u, -13.5 * u)])
    c.drawPath(tur, fill(rgb("#9aa6b2"))); c.drawPath(tur, stroke(INK, max(1.5, 0.3 * u)))
    for k in (0, 1):
        c.drawLine(36 * u, (-12.2 + k * 1.2) * u, 44 * u, (-12.8 + k * 1.2) * u, stroke(INK, max(1.5, 0.4 * u)))
    c.drawLine(-48 * u, -8 * u, -48 * u, -17 * u, stroke(INK, max(1.5, 0.25 * u)))
    c.drawRect(skia.Rect.MakeXYWH(-55 * u, -17 * u, 7 * u, 4.5 * u), fill(rgb("#f6f6f2")))
    c.drawRect(skia.Rect.MakeXYWH(-55 * u, -15.2 * u, 7 * u, 0.9 * u), fill(rgb("#C8102E")))
    c.drawRect(skia.Rect.MakeXYWH(-52 * u, -17 * u, 0.9 * u, 4.5 * u), fill(rgb("#C8102E")))
    c.drawRect(skia.Rect.MakeXYWH(-55 * u, -17 * u, 2.6 * u, 1.8 * u), fill(rgb("#012169")))
    c.restore()


def fish(c, x, y, s, t, seed=0, facing=1, col="#9fb8c8"):
    c.save(); c.translate(x, y); c.scale(facing * s / 30, s / 30)
    wig = math.sin(t * 10 + seed) * 4
    body = skia.Path(); body.moveTo(-28, 0); body.quadTo(-5, -14, 22, 0); body.quadTo(-5, 14, -28, 0)
    c.drawPath(body, fill(rgb(col))); c.drawPath(body, stroke(with_alpha(INK, 0.6), 1.5))
    tail = path_from([(-26, 0), (-38, -9 + wig), (-38, 9 + wig)])
    c.drawPath(tail, fill(rgb(col))); c.drawPath(tail, stroke(with_alpha(INK, 0.6), 1.5))
    c.drawCircle(13, -3, 2.2, fill(INK))
    c.restore()


def net_bag(c, x, y, w, h, t, fill_frac=0.7):
    """Trawl net bag (cod end) with fish inside; (x,y) = mouth centre, net extends left."""
    sway = math.sin(t * 1.4) * 10
    outline = [(x, y - h / 2), (x - w * 0.5, y - h * 0.42 + sway * 0.3), (x - w, y - h * 0.22 + sway),
               (x - w * 1.08, y + sway), (x - w, y + h * 0.22 + sway), (x - w * 0.5, y + h * 0.42 + sway * 0.3), (x, y + h / 2)]
    p = smooth_path(outline, close=True, tension=0.4)
    c.save(); c.clipPath(p, doAntiAlias=True)
    c.drawRect(skia.Rect.MakeLTRB(x - w * 1.2, y - h, x + 10, y + h), fill(with_alpha(rgb("#0c2f4a"), 0.35)))
    for i in range(int(18 * fill_frac)):
        fish(c, x - w * (0.35 + 0.6 * hash01(i, "nx")), y + (hash01(i, "ny") - 0.5) * h * 0.6 + sway * 0.5, 22, t, seed=i,
             facing=-1 if i % 2 else 1, col="#b9c9d4")
    mesh = stroke(with_alpha(rgb("#d9cfa8"), 0.85), 2)
    for k in range(-20, 30):
        c.drawLine(x - w * 1.2 + k * 26, y - h, x - w * 1.2 + k * 26 + h * 1.2, y + h, mesh)
        c.drawLine(x - w * 1.2 + k * 26, y + h, x - w * 1.2 + k * 26 + h * 1.2, y - h, mesh)
    c.restore()
    c.drawPath(p, stroke(rgb("#d9cfa8"), 4))
    c.drawRRect(rrect(x - 12, y - h / 2 - 6, 24, h + 12, 10), fill(rgb("#6b5a3a"))); c.drawRRect(rrect(x - 12, y - h / 2 - 6, 24, h + 12, 10), stroke(INK, 3))


def cutter_tool(c, x, y, s, t, ang=0.0):
    """Net cutter: weighted body with forward blades, towed on a wire."""
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s / 100, s / 100)
    body = path_from([(-40, -14), (30, -14), (44, 0), (30, 14), (-40, 14)])
    c.drawPath(body, lin_grad((0, -14), (0, 14), [rgb("#c9d1d9"), rgb("#6d7884")])); c.drawPath(body, stroke(INK, 3))
    for k in (-1, 1):
        bl = path_from([(10, k * 12), (58, k * 44), (62, k * 36), (24, k * 6)])
        c.drawPath(bl, fill(rgb("#e9edf1"))); c.drawPath(bl, stroke(INK, 3))
    c.drawCircle(-30, 0, 8, fill(rgb("#2a2e33")))
    c.restore()


def sparks_burst(c, x, y, u, n=16, r=220, seed=0):
    if not (0 <= u < 1):
        return
    for i in range(n):
        a = hash01(seed, i) * math.tau
        rr = ease("out", u) * r * (0.5 + hash01(seed, i, "r"))
        c.drawLine(x + math.cos(a) * rr * 0.6, y + math.sin(a) * rr * 0.6, x + math.cos(a) * rr, y + math.sin(a) * rr,
                   stroke(with_alpha(rgb("#FFD45A"), 1 - u), 6 * (1 - u) + 1))
    c.drawCircle(x, y, 160 * (1 - u), rad_grad((x, y), 200, [with_alpha(rgb("#ffffff"), 0.8 * (1 - u)), with_alpha(rgb("#ffffff"), 0)]))


# ====================================================================== scenes
class Scene:
    BASE = (540, 960)

    def back(self, c, cam, t, P):
        pass

    def front(self, c, cam, t, P):
        pass


def storm_sky(c, cam, t, seed=1, mood="storm"):
    if mood == "grey":
        sky(c, "#5d6b7a", "#8a97a3", "#b9c2ca")
        clouds(c, cam, t, seed, 9, 300, 1000, depth=0.12, speed=30, col="#c9d0d6", shade="#7d8792", alpha=0.95)
    else:
        sky(c, "#3e5a78", "#7c96ad", "#c4d0da")
        clouds(c, cam, t, seed, 9, 300, 1050, depth=0.12, speed=60, col="#dfe5ea", shade="#8796a6", alpha=0.95)


class Sea(Scene):
    """Stormy North Atlantic, horizon y≈1200, waterline for ships y≈1500."""
    BASE = (540, 1400)

    def back(self, c, cam, t, P):
        storm_sky(c, cam, t, 111, P.get("mood", "storm"))
        layer(c, cam, 0.25)
        if P.get("iceland_coast", True):
            ridge(c, [(500, 1210), (700, 1120), (900, 1080), (1100, 1110), (1400, 1150), (1800, 1205)], "#7d8a99", "#9aa7b4", 1215,
                  snow=(1110, "#eef2f5"))
        c.restore()
        gulls(c, cam, t, 112, 4, -400, 1500, 700, 1000, depth=0.5, speed=70, s=22)
        layer(c, cam, 0.6)
        sea(c, t * 1.8, -1600, 2800, 1205, 2900, "#4a6a86", "#16324a", lines=16, seed=113, line_col="#e6edf2")
        c.restore()

    def front(self, c, cam, t, P):
        if not P.get("front_sea", True):
            return
        layer(c, cam, 1.12)
        sea(c, t * 2.0, -1600, 2800, 1860, 2900, "#2f506c", "#0f2436", lines=6, seed=114, line_col="#e6edf2")
        for i in range(10):
            ph = (t * 0.9 + hash01(i)) % 1
            x = -400 + hash01(i, "x") * 1900
            c.drawCircle(x, 1860 - math.sin(ph * math.pi) * 120, 10 + 14 * hash01(i, "r"), fill(with_alpha(rgb("#ffffff"), 0.55 * math.sin(ph * math.pi))))
        c.restore()


class Split(Scene):
    """Above/below the water. Waterline y≈1100. Ships float at 1100; underwater down to 2400."""
    BASE = (540, 1300)

    def back(self, c, cam, t, P):
        storm_sky(c, cam, t, 121, "grey")
        layer(c, cam, 0.6)
        sea(c, t * 1.5, -1600, 2800, 900, 1110, "#5a7a96", "#3e5f7c", lines=6, seed=122, sparkle=False)
        c.restore()
        layer(c, cam, 1.0)
        c.drawRect(skia.Rect.MakeLTRB(-1600, 1100, 2800, 3200), lin_grad((0, 1100), (0, 2600), [rgb("#1f5a80"), rgb("#0b2a40"), rgb("#061623")]))
        for i in range(7):
            x = -200 + i * 230 + math.sin(t * 0.4 + i) * 30
            ray = path_from([(x, 1100), (x + 90, 1100), (x + 260, 2400), (x + 120, 2400)])
            c.drawPath(ray, fill(with_alpha(rgb("#9fd3f0"), 0.06)))
        for i in range(10):
            fx = ((hash01(i, "fx") * 1800 + t * 40 * (0.5 + hash01(i))) % 2200) - 500
            fish(c, fx, 1500 + hash01(i, "fy") * 700, 26, t, seed=i, facing=1, col="#7fa3b8")
        for i in range(30):
            ph = (t * 0.2 + hash01(i, "b")) % 1
            bx = -300 + hash01(i, "bx") * 1700
            c.drawCircle(bx + math.sin(t + i) * 10, 2300 - ph * 1200, 3 + 4 * hash01(i, "br"), stroke(with_alpha(rgb("#cfefff"), 0.4 * (1 - ph)), 2))
        c.drawRect(skia.Rect.MakeLTRB(-1600, 2380, 2800, 3200), fill(rgb("#2a2a22")))
        for i in range(-20, 40):
            c.drawCircle(i * 70 + hash01(i) * 30, 2390, 30 + 20 * hash01(i, "s"), fill(rgb("#3a3a30")))
        c.drawLine(-1600, 1100, 2800, 1100, stroke(with_alpha(rgb("#e6f4ff"), 0.85), 5))
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.0)
        for i in range(36):
            x = -1500 + i * 120
            yy = 1100 + math.sin(t * 2.4 + i * 0.7) * 8
            c.drawOval(skia.Rect.MakeXYWH(x, yy - 10, 110, 20), fill(with_alpha(rgb("#ffffff"), 0.35)))
        c.restore()


class Summit(Scene):
    """Dark navy hall with a glowing North Atlantic wall map. Table top y≈1600."""
    BASE = (540, 1400)

    def back(self, c, cam, t, P):
        layer(c, cam, 1.0)
        c.drawRect(skia.Rect.MakeLTRB(-1000, -400, 2200, 2600), lin_grad((0, 300), (0, 1700), [rgb("#0d1a2e"), rgb("#13253f")]))
        for i in range(-6, 14):
            x = i * 160
            c.drawRect(skia.Rect.MakeXYWH(x + 70, 300, 12, 1300), fill(with_alpha(rgb("#ffffff"), 0.03)))
        # wall map (stylised North Atlantic with Iceland)
        mx, my, mw, mh = 120, 520, 840, 600
        c.drawRRect(rrect(mx, my, mw, mh, 24), fill(rgb("#0f3554")))
        c.save(); c.clipRRect(rrect(mx, my, mw, mh, 24), True)
        isl = smooth_path([(470, 760), (540, 720), (640, 740), (700, 800), (650, 860), (540, 870), (470, 830)], close=True)
        for k, rr in enumerate((330, 230, 140)):
            c.drawCircle(585, 795, rr * (1 + 0.02 * math.sin(t * 2 + k)), stroke(with_alpha(rgb("#FFD45A"), 0.25 + 0.15 * k), 4))
        c.drawPath(isl, fill(rgb("#cfe0c3"))); c.drawPath(isl, stroke(rgb("#ffffff"), 3))
        uk = smooth_path([(820, 1000), (860, 950), (900, 1010), (880, 1100), (830, 1110)], close=True)
        c.drawPath(uk, fill(rgb("#cfe0c3")))
        gl = smooth_path([(140, 520), (330, 540), (380, 700), (300, 860), (140, 900)], close=True)
        c.drawPath(gl, fill(rgb("#e9eef2")))
        c.restore()
        c.drawRRect(rrect(mx, my, mw, mh, 24), stroke(rgb("#FFD45A"), 6))
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.0)
        c.drawRect(skia.Rect.MakeLTRB(-1000, 1600, 2200, 2600), lin_grad((0, 1600), (0, 2000), [rgb("#1d2b40"), rgb("#0b1424")]))
        c.drawRect(skia.Rect.MakeLTRB(-1000, 1590, 2200, 1616), fill(rgb("#2c4060")))
        for i, xx in enumerate((380, 700)):
            c.drawLine(xx, 1590, xx + 20, 1500, stroke(rgb("#9aa5b1"), 6))
            c.drawRRect(rrect(xx + 6, 1462, 30, 48, 12), fill(rgb("#2a2e35"))); c.drawRRect(rrect(xx + 6, 1462, 30, 48, 12), stroke(INK, 3))
        c.restore()


class Port(Scene):
    """Grey 1970s fish docks: idle trawlers moored, quay at y≈1640 (serious beat)."""
    BASE = (540, 1450)

    def back(self, c, cam, t, P):
        storm_sky(c, cam, t, 131, "grey")
        layer(c, cam, 0.3)
        for i in range(10):
            bx = -600 + i * 230
            bh = 160 + 120 * hash01(i, "wh")
            c.drawRect(skia.Rect.MakeXYWH(bx, 1260 - bh, 200, bh), fill(rgb("#6b7280")))
            c.drawRect(skia.Rect.MakeXYWH(bx, 1260 - bh, 200, bh), stroke(with_alpha(INK, 0.5), 2))
            for k in range(3):
                c.drawRect(skia.Rect.MakeXYWH(bx + 20 + k * 60, 1260 - bh + 30, 34, 30), fill(rgb("#4b5563")))
        c.restore()
        layer(c, cam, 0.6)
        sea(c, t * 0.6, -1600, 2800, 1260, 1560, "#5b6b78", "#3d4a55", lines=6, seed=132, sparkle=False)
        for i, xx in enumerate((-260, 260, 760, 1260)):
            trawler(c, xx, 1450 + i % 2 * 10, 520, t * 0.2, facing=1 if i % 2 else -1, roll=math.sin(t * 0.6 + i) * 1.2)
        c.restore()
        layer(c, cam, 1.0)
        ground_band(c, -1600, 2800, 1600, 2600, "#7b7f86", "#565a61")
        for i in range(-20, 40):
            c.drawLine(i * 80, 1600, i * 80 - 60, 2600, stroke(with_alpha(INK, 0.15), 3))
        c.drawRect(skia.Rect.MakeLTRB(-1600, 1590, 2800, 1612), fill(rgb("#3b3f46")))
        for xx in (-200, 500, 1200):
            c.drawRRect(rrect(xx - 26, 1560, 52, 50, 10), fill(rgb("#2f3338")))
            c.drawOval(skia.Rect.MakeLTRB(xx - 34, 1548, xx + 34, 1568), fill(rgb("#3d4248")))
        c.restore()


SCENES = dict(sea=Sea(), split=Split(), summit=Summit(), port=Port())


# ====================================================================== camera-anchored props
def _path_pos(p, u, dur):
    pts = p["path"]
    f = clamp(u / p.get("travel", dur))
    if p.get("ease"):
        f = ease(p["ease"], f)
    n = len(pts) - 1
    i = min(n - 1, int(f * n))
    lf = f * n - i
    return lerp(pts[i][0], pts[i + 1][0], lf), lerp(pts[i][1], pts[i + 1][1], lf)


def draw_cam_prop(c, pr, t, cam):
    k, p = pr["kind"], pr["p"]
    u = t - pr["t0"]
    dur = max(1e-3, pr["t1"] - pr["t0"])
    if k in ("trawler", "cgship", "frigate"):
        x, y = _path_pos(p, u, dur) if "path" in p else (p["x"], p["y"])
        roll = p.get("roll", 2.0) * math.sin(t * 1.3 + p.get("seed", 0))
        y += math.sin(t * 1.1 + p.get("seed", 0)) * p.get("bob", 6)
        hit = p.get("hit_at")
        if hit is not None and 0 <= u - hit < 0.5:
            d = u - hit
            x += math.sin(d * 60) * 14 * (1 - d / 0.5) * p.get("hit_dir", 1)
            roll += 6 * (1 - d / 0.5) * p.get("hit_dir", 1)
        fn = dict(trawler=trawler, cgship=cgship, frigate=frigate)[k]
        fn(c, x, y, p.get("L", 600), t, facing=p.get("facing", 1), roll=roll)
    elif k == "warps":
        # trawl cables from a stern point down to a net mouth, optional snap
        x0, y0 = p["src"]
        x1, y1 = p["dst"]
        snap = p.get("snap_at")
        if snap is not None and u >= snap:
            d = u - snap
            mx, my = lerp(x0, x1, p.get("snap_frac", 0.55)), lerp(y0, y1, p.get("snap_frac", 0.55))
            # upper part whips back, lower part sinks with the net
            c.drawLine(x0, y0, lerp(x0, mx, 0.9) + math.sin(d * 20) * 30 * max(0, 1 - d), lerp(y0, my, 0.9) - d * 120,
                       stroke(rgb("#3a3328"), 6))
            sink = ease("inq", clamp(d / 1.6)) * 520
            c.drawLine(mx, my + sink * 0.6, x1, y1 + sink, stroke(rgb("#3a3328"), 6))
            sparks_burst(c, mx, my, d / 0.5, n=14, r=180, seed=7)
        else:
            sway = math.sin(t * 1.4) * 10
            pth = skia.Path(); pth.moveTo(x0, y0); pth.quadTo((x0 + x1) / 2 + sway, (y0 + y1) / 2 + 40, x1, y1)
            c.drawPath(pth, stroke(rgb("#3a3328"), 6))
    elif k == "net":
        x, y = p["x"], p["y"]
        snap = p.get("snap_at")
        if snap is not None and u >= snap:
            d = u - snap
            y += ease("inq", clamp(d / 1.6)) * 520
            x -= d * 60
        net_bag(c, x, y, p.get("w", 520), p.get("h", 300), t, p.get("fill", 0.8))
    elif k == "cutter":
        # towed from (x0, y0) — cutter slides along a path toward the warp, cut at end
        x0, y0 = p["tow"]
        x, y = _path_pos(p, u, dur)
        c.drawLine(x0, y0, x, y, stroke(rgb("#2a2e33"), 5))
        cutter_tool(c, x, y, p.get("s", 140), t, ang=p.get("ang", 20))
    elif k == "deck":
        # ship deck in the foreground: floor from y down, railing behind the actors
        y = p.get("y", 1640)
        style = p.get("style", "navy")
        floor = ("#7d8792", "#4f5862") if style == "navy" else ("#6b5a48", "#3f342a")
        railc = rgb("#c9d1d9" if style == "navy" else "#b9543a")
        tilt = math.sin(t * 0.9) * p.get("roll", 10)
        c.save(); c.translate(540, y); c.rotate(tilt * 0.12); c.translate(-540, -y)
        for i in range(-12, 26):
            c.drawLine(i * 90, y - 150, i * 90, y, stroke(railc, 10))
        for k2 in (0, 1):
            c.drawLine(-1600, y - 150 + k2 * 70, 2800, y - 150 + k2 * 70, stroke(railc, 12))
            c.drawLine(-1600, y - 150 + k2 * 70, 2800, y - 150 + k2 * 70, stroke(with_alpha(INK, 0.35), 3))
        c.drawRect(skia.Rect.MakeLTRB(-1600, y, 2800, y + 1400), lin_grad((0, y), (0, y + 500), [rgb(floor[0]), rgb(floor[1])]))
        for i in range(-30, 60):
            c.drawLine(-1600, y + 18 + i * 34, 2800, y + 18 + i * 34, stroke(with_alpha(INK, 0.12), 2))
        c.drawRect(skia.Rect.MakeLTRB(-1600, y - 8, 2800, y + 10), fill(mix(railc, INK, 0.4)))
        if style != "navy":
            for xx in p.get("coils", [880]):
                for r in (70, 52, 34):
                    c.drawOval(skia.Rect.MakeLTRB(xx - r * 1.3, y + 30 - r * 0.35, xx + r * 1.3, y + 30 + r * 0.35), stroke(rgb("#c9b27a"), 9))
        c.restore()
    elif k == "collision":
        x, y = p["x"], p["y"]
        sparks_burst(c, x, y, u / 0.6, n=22, r=320, seed=int(pr["t0"] * 10))
    elif k == "fishswarm":
        for i in range(p.get("n", 12)):
            fx = p["x"] + math.cos(t * 1.5 + i * 0.6) * p.get("r", 200) * (0.4 + 0.6 * hash01(i))
            fy = p["y"] + math.sin(t * 2.0 + i) * p.get("r", 200) * 0.4
            fish(c, fx, fy, 30, t, seed=i, facing=1 if math.sin(t * 1.5 + i * 0.6) < 0 else -1)
    else:
        raise KeyError(f"unknown cam prop {k}")
