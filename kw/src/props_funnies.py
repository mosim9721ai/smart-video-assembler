"""Hobart's Funnies (1939-1944 and today): ground scenes and props, all procedural.
No insignia, lettering or symbols on any vehicle or uniform. German soldiers are plain field-grey balls in a plain
steel helmet; bunkers are plain concrete.

Scenes (actor ground line GY = 1868 unless noted):
  yard    : 79th Armoured Division workshop shed: corrugated walls, roof trusses, skylight light shafts, open doors
            onto a sunny field, concrete floor. P: dark (0..1 dims the shed), doors (bool)
  office  : War Office, 1939-40: panelled walls, taped blackout window, wall map, bookcase. P: churchill (bool:
            Churchill's room: green walls, globe, cigar haze)
  village : Cotswold village: honey-stone cottages, church tower, dry-stone wall, the green. P: dusk (bool)
  beach   : sand and sea. P: mode "range" (British practice beach, 1943: red range flags) or "dday" (Normandy,
            6 June 1944: dawn haze, obstacles, smoke, ships on the horizon, a plain concrete bunker)
  sea     : water level, the Channel. P: wl (waterline y, default 1795), dawn (bool), coast (bool)
  bunker  : inside a concrete casemate, looking out through the firing slit at the sea at dawn.
  paper   : blueprint paper (BASE 540, 960) for the top-down minefield diagram (cam prop "fieldplan")
  room    : a dark room with a door ajar. P: light (0..1)
  modern  : today's British Army training area, overcast.
Cam props (scene coords): tank, mines, blast, dustbin, seawall, gap, desk, bricks, smoke, fieldplan, sweepfx.
HUD props: rank (general -> lance corporal card), binoc (binocular mask).
Map overlays: tankrun (top-down tank icons along a path), atlantic (concrete coast defence line with bunkers).
"""
import math
import skia
from .draw import (W, H, fill, stroke, rgb, with_alpha, clamp, lerp, ease, smooth, ease_out_back, lin_grad, rad_grad,
                   rrect, blur, draw_text, text_width, path_from, smooth_path, hash01, mix, noise1)
from .scenery import layer, sky, clouds, sea, ridge, grass, ground_band, gulls
from .props_dogger import Versus, Scene
from .tanks import draw_tank, muzzle_tip, flail_point

INK = rgb("#16141a")
GY = 1868


def _px(col, a=1.0):
    return fill(with_alpha(rgb(col), a))


def _ol(w=3, a=1.0):
    return stroke(with_alpha(INK, a), w)


def _add(paint):
    paint.setBlendMode(skia.BlendMode.kPlus)
    return paint


def vignette(c, a=0.45):
    c.drawRect(skia.Rect.MakeLTRB(-60, -60, W + 60, H + 60),
               rad_grad((W / 2, H * 0.52), H * 0.75, [with_alpha(rgb("#000000"), 0), with_alpha(rgb("#000000"), a)], [0.55, 1]))


# ====================================================================== shared bits
def tree(c, x, y, h, seed=0, col="#3f6b34", alpha=1.0, t=0.0):
    """Round English broadleaf tree. (x, y) = trunk base."""
    c.drawRect(skia.Rect.MakeLTRB(x - h * 0.04, y - h * 0.45, x + h * 0.04, y), _px("#4a3524", alpha))
    base = rgb(col)
    sw = math.sin(t * 0.9 + seed) * h * 0.01
    for i in range(9):
        a = i / 9 * math.tau + hash01(seed, i) * 0.6
        rr = h * (0.22 + 0.08 * hash01(seed, i, "r"))
        cx = x + math.cos(a) * h * 0.22 + sw
        cy = y - h * 0.68 + math.sin(a) * h * 0.16
        c.drawCircle(cx, cy, rr, fill(with_alpha(mix(base, rgb("#000000"), 0.12 + 0.12 * (math.sin(a) > 0)), alpha)))
    c.drawCircle(x + sw - h * 0.05, y - h * 0.74, h * 0.24, fill(with_alpha(mix(base, rgb("#ffffff"), 0.10), alpha)))


def hedgehog(c, x, y, s, alpha=1.0):
    """Steel beach obstacle: three crossed angle-iron beams."""
    col = with_alpha(rgb("#3b3a38"), alpha)
    for a0, a1 in ((-0.9, 0.9), (0.9, -0.9), (0.0, 0.0)):
        if a0 == 0.0:
            c.drawLine(x - s * 0.15, y - s * 1.05, x + s * 0.15, y + s * 0.02, stroke(col, s * 0.13))
            continue
        c.drawLine(x - s * 0.6, y - s * (0.95 if a0 < 0 else 0.0), x + s * 0.6, y - s * (0.0 if a0 < 0 else 0.95), stroke(col, s * 0.13))
    c.drawLine(x - s * 0.6, y - s * 0.95, x + s * 0.6, y, stroke(with_alpha(rgb("#6b5a48"), 0.6 * alpha), s * 0.04))


def stake(c, x, y, s, lean=-0.25, alpha=1.0):
    c.drawLine(x, y, x + lean * s, y - s, stroke(with_alpha(rgb("#5a4632"), alpha), s * 0.09))
    c.drawCircle(x + lean * s, y - s, s * 0.08, fill(with_alpha(rgb("#2f2f2f"), alpha)))


def concrete_bunker(c, x, y, s, t, alpha=1.0, glint=True):
    """Plain concrete casemate in the dunes, firing slit facing the sea (left). (x, y) = ground centre."""
    body = smooth_path([(x - 1.2 * s, y), (x - 1.15 * s, y - 0.55 * s), (x - 0.9 * s, y - 0.78 * s), (x + 0.9 * s, y - 0.82 * s),
                        (x + 1.25 * s, y - 0.5 * s), (x + 1.3 * s, y)], close=True, tension=0.3)
    c.drawPath(body, lin_grad((0, y - 0.82 * s), (0, y), [with_alpha(rgb("#b9b5aa"), alpha), with_alpha(rgb("#8a867c"), alpha)]))
    c.drawPath(body, _ol(4, alpha))
    for i in range(5):
        c.drawLine(x - 1.1 * s, y - 0.12 * s - i * 0.13 * s, x + 1.2 * s, y - 0.12 * s - i * 0.13 * s,
                   stroke(with_alpha(rgb("#77736a"), 0.35 * alpha), 2))
    slit = path_from([(x - 0.95 * s, y - 0.5 * s), (x - 0.05 * s, y - 0.53 * s), (x - 0.1 * s, y - 0.38 * s), (x - 0.92 * s, y - 0.36 * s)])
    c.drawPath(slit, fill(with_alpha(rgb("#0d0d0f"), alpha)))
    if glint:
        g = 0.5 + 0.5 * math.sin(t * 2.3)
        c.drawCircle(x - 0.55 * s, y - 0.45 * s, 0.05 * s, fill(with_alpha(rgb("#f4e6a8"), 0.5 * g * alpha)))
    # dune grass
    for i in range(16):
        gx = x - 1.5 * s + i * 0.2 * s
        c.drawLine(gx, y + 4, gx + math.sin(t * 2 + i) * 6 + 8, y - 0.2 * s * (0.5 + hash01(i, "dg")),
                   stroke(with_alpha(rgb("#8f8a52"), alpha), 4))


def landing_craft(c, x, y, s, t, alpha=1.0):
    bob = math.sin(t * 2 + x) * 3
    hull = path_from([(x - s, y + bob), (x + s * 0.8, y + bob), (x + s, y - s * 0.32 + bob), (x - s, y - s * 0.32 + bob)])
    c.drawPath(hull, fill(with_alpha(rgb("#4d5560"), alpha))); c.drawPath(hull, _ol(2, alpha))
    c.drawRect(skia.Rect.MakeLTRB(x - s, y - s * 0.55 + bob, x - s * 0.6, y - s * 0.32 + bob), fill(with_alpha(rgb("#5f6873"), alpha)))
    for i in range(3):
        ph = (t * 1.2 + i / 3) % 1
        c.drawLine(x + s + ph * s * 0.6, y + bob + 2, x + s + ph * s * 1.4, y + bob + 2,
                   stroke(with_alpha(rgb("#ffffff"), 0.6 * (1 - ph) * alpha), 3))


def warship_far(c, x, y, s, alpha=1.0):
    hull = path_from([(x - s, y), (x + s * 1.1, y), (x + s * 0.95, y + s * 0.12), (x - s * 0.9, y + s * 0.12)])
    col = with_alpha(rgb("#6c7480"), alpha)
    c.drawPath(hull, fill(col))
    c.drawRect(skia.Rect.MakeLTRB(x - s * 0.35, y - s * 0.22, x + s * 0.3, y), fill(col))
    c.drawRect(skia.Rect.MakeLTRB(x - s * 0.15, y - s * 0.38, x + s * 0.05, y - s * 0.22), fill(col))
    c.drawLine(x + s * 0.12, y - s * 0.22, x + s * 0.12, y - s * 0.6, stroke(col, 2))
    c.drawLine(x + s * 0.4, y - s * 0.05, x + s * 0.85, y - s * 0.1, stroke(col, 3))


def smoke_column(c, x, y, h, t, seed=0, col="#5a5652", alpha=0.7):
    for i in range(12):
        ph = (t * 0.12 + i / 12 + hash01(seed, i) * 0.05) % 1
        yy = y - ph * h
        xx = x + ph * h * 0.35 + math.sin(t * 0.7 + i) * 18
        r = 40 + ph * h * 0.22
        c.drawCircle(xx, yy, r, fill(with_alpha(rgb(col), alpha * (1 - ph) * min(1, ph * 6))))


def rf_flag(c, x, y, h, t):
    """Red range flag on a pole (firing range in use)."""
    c.drawLine(x, y, x, y - h, stroke(rgb("#e8e2d2"), 6))
    w = h * 0.38
    pts = []
    for i in range(9):
        u = i / 8
        pts.append((x + u * w, y - h + math.sin(t * 6 - u * 4) * 8 * u))
    for i in range(8, -1, -1):
        u = i / 8
        pts.append((x + u * w, y - h + h * 0.24 + math.sin(t * 6 - u * 4) * 8 * u))
    c.drawPath(path_from(pts), fill(rgb("#c92a2a"))); c.drawPath(path_from(pts), _ol(2.5))


# ====================================================================== YARD (workshop shed)
def corrugated(c, x0, x1, y0, y1, col, rib=26, a=1.0):
    c.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), lin_grad((0, y0), (0, y1), [with_alpha(mix(rgb(col), rgb("#ffffff"), 0.1), a),
                                                                            with_alpha(rgb(col), a), with_alpha(mix(rgb(col), rgb("#000000"), 0.3), a)]))
    x = x0
    k = 0
    while x < x1:
        c.drawLine(x, y0, x, y1, stroke(with_alpha(mix(rgb(col), rgb("#000000"), 0.35), 0.55 * a), 4))
        c.drawLine(x + 7, y0, x + 7, y1, stroke(with_alpha(mix(rgb(col), rgb("#ffffff"), 0.25), 0.35 * a), 3))
        x += rib
        k += 1


def truss(c, x0, x1, y, h, col="#2b2f33"):
    c.drawRect(skia.Rect.MakeLTRB(x0, y - 14, x1, y + 14), fill(rgb(col)))
    c.drawRect(skia.Rect.MakeLTRB(x0, y + h - 12, x1, y + h + 12), fill(rgb(col)))
    n = int((x1 - x0) / 120)
    for i in range(n):
        xa = x0 + i * 120
        c.drawLine(xa, y, xa + 60, y + h, stroke(rgb(col), 10))
        c.drawLine(xa + 60, y + h, xa + 120, y, stroke(rgb(col), 10))


def crate(c, x, y, w, h, col="#8a6a3e"):
    c.drawRect(skia.Rect.MakeLTRB(x - w / 2, y - h, x + w / 2, y), lin_grad((0, y - h), (0, y), [mix(rgb(col), rgb("#ffffff"), 0.12), rgb(col)]))
    c.drawRect(skia.Rect.MakeLTRB(x - w / 2, y - h, x + w / 2, y), _ol(3))
    for j in range(1, 3):
        c.drawLine(x - w / 2, y - h * j / 3, x + w / 2, y - h * j / 3, stroke(with_alpha(INK, 0.35), 2))
    c.drawLine(x - w / 2, y - h, x + w / 2, y, stroke(with_alpha(INK, 0.45), 4))


def drum(c, x, y, s, col="#3f5a3a"):
    c.drawRect(skia.Rect.MakeLTRB(x - s * 0.4, y - s, x + s * 0.4, y), lin_grad((x - s * 0.4, 0), (x + s * 0.4, 0),
               [mix(rgb(col), rgb("#000000"), 0.3), mix(rgb(col), rgb("#ffffff"), 0.15), mix(rgb(col), rgb("#000000"), 0.4)]))
    c.drawRect(skia.Rect.MakeLTRB(x - s * 0.4, y - s, x + s * 0.4, y), _ol(3))
    for yy in (y - s * 0.33, y - s * 0.66):
        c.drawLine(x - s * 0.4, yy, x + s * 0.4, yy, stroke(with_alpha(INK, 0.5), 3))
    c.drawOval(skia.Rect.MakeLTRB(x - s * 0.4, y - s - s * 0.08, x + s * 0.4, y - s + s * 0.08), fill(mix(rgb(col), rgb("#ffffff"), 0.1)))
    c.drawOval(skia.Rect.MakeLTRB(x - s * 0.4, y - s - s * 0.08, x + s * 0.4, y - s + s * 0.08), _ol(2.5))


def blueprint_board(c, x, y, w, h, t):
    c.drawRect(skia.Rect.MakeXYWH(x - 14, y - 14, w + 28, h + 28), fill(rgb("#5a4126"))); c.drawRect(skia.Rect.MakeXYWH(x - 14, y - 14, w + 28, h + 28), _ol(3))
    c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), lin_grad((x, y), (x + w, y + h), [rgb("#2a5d9c"), rgb("#1d4579")]))
    for i in range(1, 8):
        c.drawLine(x + w * i / 8, y, x + w * i / 8, y + h, stroke(with_alpha(rgb("#ffffff"), 0.12), 1.5))
    for i in range(1, 6):
        c.drawLine(x, y + h * i / 6, x + w, y + h * i / 6, stroke(with_alpha(rgb("#ffffff"), 0.12), 1.5))
    # white-line sketch of a tank with a screen, and a flail drum
    c.save(); c.translate(x + w * 0.5, y + h * 0.66); c.scale(w / 900, w / 900)
    wl = stroke(with_alpha(rgb("#eaf3ff"), 0.9), 5)
    c.drawRRect(rrect(-300, -120, 560, 120, 50), wl)
    c.drawPath(path_from([(-300, -120), (-290, -230), (250, -230), (270, -120)], close=False), wl)
    for i in range(6):
        c.drawCircle(-230 + i * 90, -50, 34, wl)
    c.drawLine(260, -150, 400, -60, wl); c.drawCircle(400, -60, 50, wl)
    for i in range(8):
        a = i / 8 * math.tau + t
        c.drawLine(400, -60, 400 + math.cos(a) * 95, -60 + math.sin(a) * 95, stroke(with_alpha(rgb("#eaf3ff"), 0.6), 3))
    c.restore()
    for (px, py) in ((x + 8, y + 8), (x + w - 8, y + 8)):
        c.drawCircle(px, py, 7, fill(rgb("#dd3333"))); c.drawCircle(px, py, 7, _ol(2))


class Yard(Scene):
    BASE = (540, 1450)

    def back(self, c, cam, t, P):
        sky(c, "#7aa6d8", "#b8d3ec", "#eef1e6", sun=(cam.to_screen(760, 900, 0.1)[0], 760, "#fff4cf"), sun_r=150)
        layer(c, cam, 0.3)                                   # outside, through the open doors
        ridge(c, [(-900 + i * 160, 1300 - 40 * abs(math.sin(i * 0.8))) for i in range(24)], "#6f9a5a", "#8fb26b", 1500)
        for i in range(10):
            tree(c, -200 + i * 150, 1330, 150 + 40 * hash01(i, "yt"), seed=i, col="#4e7d3d", t=t)
        ground_band(c, -1500, 2700, 1340, 1900, "#9ab86a", "#7c9b52")
        c.restore()
        layer(c, cam, 0.55)
        door = skia.Rect.MakeLTRB(250, 820, 830, 1560)
        c.save(); c.clipRect(door, skia.ClipOp.kDifference, True)
        corrugated(c, -1500, 2700, -900, 2000, "#6d7f8c", rib=30)
        c.restore()
        # door frame + slid-open doors
        c.drawRect(skia.Rect.MakeLTRB(230, 800, 850, 822), fill(rgb("#2c3238")))
        for sx in (180, 900):
            c.drawRect(skia.Rect.MakeLTRB(sx - 70, 800, sx + 70, 1560), fill(rgb("#5c6c77"))); c.drawRect(skia.Rect.MakeLTRB(sx - 70, 800, sx + 70, 1560), _ol(3))
            for j in range(4):
                c.drawLine(sx - 70, 900 + j * 160, sx + 70, 900 + j * 160, stroke(with_alpha(INK, 0.3), 3))
        # roof trusses and skylights
        for k, yy in enumerate((-260, 140)):
            truss(c, -1500, 2700, yy, 150)
        for sx in (-500, 160, 820, 1480):
            c.drawRect(skia.Rect.MakeLTRB(sx, -200, sx + 260, 40), fill(rgb("#dfe9f2")))
            c.drawRect(skia.Rect.MakeLTRB(sx, -200, sx + 260, 40), stroke(rgb("#2b2f33"), 8))
            c.drawLine(sx + 130, -200, sx + 130, 40, stroke(rgb("#2b2f33"), 6))
        blueprint_board(c, -520, 1030, 420, 300, t * 0.5)
        crate(c, 1180, 1560, 200, 160); crate(c, 1320, 1560, 140, 120, "#7a5c34"); crate(c, 1250, 1400, 150, 110, "#8f7144")
        drum(c, -720, 1560, 150); drum(c, -620, 1560, 140, "#5a4a32")
        c.restore()
        layer(c, cam, 1.0)
        fl = skia.Rect.MakeLTRB(-1500, 1555, 2700, 3400)
        c.drawRect(fl, lin_grad((0, 1555), (0, 2500), [rgb("#a39d90"), rgb("#8c867a"), rgb("#6f6a60")]))
        vx, vy = 540, 1150
        for i in range(-12, 13):                             # expansion joints in perspective
            x2 = vx + i * 420
            c.drawLine(lerp(vx, x2, 0.43), 1555, x2, 2600, stroke(with_alpha(rgb("#5f5a52"), 0.45), 3))
        for j, yy in enumerate((1640, 1760, 1940, 2220)):
            c.drawLine(-1500, yy, 2700, yy, stroke(with_alpha(rgb("#5f5a52"), 0.35), 3))
        for i in range(7):                                   # oil stains
            ox, oy = -600 + hash01(i, "ox") * 1800, 1650 + hash01(i, "oy") * 500
            c.drawOval(skia.Rect.MakeXYWH(ox, oy, 120 + 120 * hash01(i, "ow"), 30 + 20 * hash01(i, "oh")), fill(with_alpha(rgb("#3d3a35"), 0.25)))
        c.restore()
        # light shafts from the skylights
        layer(c, cam, 0.75)
        for k, sx in enumerate((160, 820, -500)):
            sh = path_from([(sx, 40), (sx + 260, 40), (sx + 520, 1900), (sx + 120, 1900)])
            pa = lin_grad((0, 40), (0, 1900), [with_alpha(rgb("#fff3d0"), 0.20), with_alpha(rgb("#fff3d0"), 0.05)])
            c.drawPath(sh, _add(pa))
        for i in range(26):                                  # dust motes in the light
            ph = (t * 0.05 + hash01(i, "dm")) % 1
            dx = 260 + hash01(i, "dx") * 500 + ph * 120
            c.drawCircle(dx, 200 + ph * 1500, 3, fill(with_alpha(rgb("#fff6dc"), 0.5 * math.sin(ph * math.pi))))
        c.restore()
        if P.get("dark"):
            c.drawColor(with_alpha(rgb("#0b0f18"), 0.55 * P["dark"]))

    def front(self, c, cam, t, P):
        layer(c, cam, 1.3)
        for lx in (-180, 1260):                              # hanging lamps
            sw = math.sin(t * 1.2 + lx) * 4
            c.drawLine(lx, -900, lx + sw, 420, stroke(rgb("#1d2024"), 5))
            shade = path_from([(lx + sw - 90, 520), (lx + sw - 30, 420), (lx + sw + 30, 420), (lx + sw + 90, 520)])
            c.drawPath(shade, fill(rgb("#2d4a3a"))); c.drawPath(shade, _ol(3))
            c.drawCircle(lx + sw, 525, 26, fill(rgb("#fff4c8")))
            c.drawCircle(lx + sw, 560, 180, _add(rad_grad((lx + sw, 560), 180, [with_alpha(rgb("#ffe9a8"), 0.25), with_alpha(rgb("#ffe9a8"), 0)])))
        c.restore()
        vignette(c, 0.35)


# ====================================================================== OFFICE (War Office / Churchill)
def taped_window(c, x, y, w, h, t, dusk=False):
    c.drawRect(skia.Rect.MakeXYWH(x - 22, y - 22, w + 44, h + 44), fill(rgb("#e8e0cc"))); c.drawRect(skia.Rect.MakeXYWH(x - 22, y - 22, w + 44, h + 44), _ol(3))
    c.save(); c.clipRect(skia.Rect.MakeXYWH(x, y, w, h))
    c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), lin_grad((0, y), (0, y + h), [rgb("#8fa9c4"), rgb("#c7d3dc")] if not dusk else [rgb("#5e6a86"), rgb("#c99e82")]))
    # London rooftops and chimney pots
    rp = [(x - 10, y + h)]
    for i in range(12):
        xx = x + i * w / 11
        hh = h * (0.28 + 0.18 * hash01(i, "rf"))
        rp += [(xx, y + h - hh), (xx + w / 22, y + h - hh - 18 * (i % 2)), (xx + w / 11, y + h - hh)]
    rp.append((x + w + 10, y + h))
    c.drawPath(path_from(rp), fill(rgb("#6c7380")))
    for i in range(6):
        cx = x + 30 + i * w / 6
        c.drawRect(skia.Rect.MakeXYWH(cx, y + h * 0.55 - 40 * hash01(i, "ch"), 16, 40), fill(rgb("#5c6270")))
    # barrage balloon
    bx = x + w * 0.65 + math.sin(t * 0.4) * 10
    c.drawOval(skia.Rect.MakeXYWH(bx - 50, y + 60, 100, 44), fill(rgb("#aeb4bb")))
    c.drawPath(path_from([(bx - 50, y + 82), (bx - 72, y + 66), (bx - 72, y + 98)]), fill(rgb("#aeb4bb")))
    c.drawLine(bx, y + 104, bx - 30, y + h, stroke(with_alpha(rgb("#6c7380"), 0.6), 1.5))
    c.restore()
    # sash bars and anti-blast tape crosses
    for k in (1, 2):
        c.drawLine(x, y + h * k / 3, x + w, y + h * k / 3, stroke(rgb("#e8e0cc"), 12))
    c.drawLine(x + w / 2, y, x + w / 2, y + h, stroke(rgb("#e8e0cc"), 12))
    tape = stroke(with_alpha(rgb("#efe7cf"), 0.85), 12, cap="butt")
    for i in range(2):
        for j in range(3):
            px, py, pw, ph = x + i * w / 2, y + j * h / 3, w / 2, h / 3
            c.drawLine(px + 8, py + 8, px + pw - 8, py + ph - 8, tape)
            c.drawLine(px + pw - 8, py + 8, px + 8, py + ph - 8, tape)


def wall_map(c, x, y, w, h):
    c.drawRect(skia.Rect.MakeXYWH(x - 16, y - 16, w + 32, h + 32), fill(rgb("#5a3a20"))); c.drawRect(skia.Rect.MakeXYWH(x - 16, y - 16, w + 32, h + 32), _ol(3))
    c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), fill(rgb("#b9d2df")))
    c.save(); c.clipRect(skia.Rect.MakeXYWH(x, y, w, h)); c.translate(x, y); c.scale(w / 400, h / 300)
    land = rgb("#e9dcb4")
    c.drawPath(smooth_path([(60, 40), (95, 30), (110, 80), (100, 130), (75, 150), (55, 120), (62, 80)]), fill(land))      # Britain
    c.drawPath(smooth_path([(150, 300), (140, 200), (170, 150), (230, 120), (300, 100), (400, 80), (400, 300)]), fill(land))  # Continent
    c.drawPath(smooth_path([(250, 0), (290, 40), (330, 70), (360, 30), (340, 0)]), fill(land))                           # Scandinavia
    for (px, py) in ((88, 110), (175, 175), (250, 160)):
        c.drawCircle(px, py, 6, fill(rgb("#c92a2a"))); c.drawCircle(px, py, 6, _ol(1.5))
    c.restore()


def bookcase(c, x, y, w, h):
    c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), fill(rgb("#4a2e1a"))); c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), _ol(3))
    for j in range(5):
        sy = y + 20 + j * (h - 40) / 5
        c.drawRect(skia.Rect.MakeXYWH(x + 14, sy + (h - 40) / 5 - 12, w - 28, 12), fill(rgb("#38220f")))
        bx = x + 18
        k = 0
        while bx < x + w - 34:
            bw = 14 + 12 * hash01(j, k, "bw")
            bh = (h - 40) / 5 - 22 - 20 * hash01(j, k, "bh")
            col = ["#7a2a2a", "#2c4a6b", "#3f5d3a", "#8a6a2a", "#4a3a5a"][int(hash01(j, k, "bc") * 5)]
            c.drawRect(skia.Rect.MakeXYWH(bx, sy + (h - 40) / 5 - 12 - bh, bw, bh), fill(rgb(col)))
            c.drawRect(skia.Rect.MakeXYWH(bx, sy + (h - 40) / 5 - 12 - bh, bw, bh), _ol(1.2, 0.6))
            bx += bw + 2
            k += 1


def globe(c, x, y, r, t):
    c.drawLine(x, y + r, x, y + r * 1.9, stroke(rgb("#5a3a20"), 10))
    c.drawOval(skia.Rect.MakeXYWH(x - r * 0.7, y + r * 1.8, r * 1.4, r * 0.3), fill(rgb("#5a3a20")))
    c.drawCircle(x, y, r, lin_grad((x - r, y - r), (x + r, y + r), [rgb("#9fc2d6"), rgb("#4e7f9e")]))
    c.save(); c.clipPath(skia.Path().addCircle(x, y, r));
    rot = t * 18
    for i in range(3):
        cx = x - r + ((rot + i * 120) % 360) / 360 * 3 * r - r * 0.5
        c.drawOval(skia.Rect.MakeXYWH(cx, y - r * 0.5 + i * r * 0.3, r * 0.7, r * 0.6), fill(rgb("#d9cf9b")))
    c.restore()
    c.drawCircle(x, y, r, _ol(3))
    c.drawArc(skia.Rect.MakeXYWH(x - r * 1.12, y - r * 1.12, r * 2.24, r * 2.24), 100, 200, False, stroke(rgb("#b08a3a"), 6))


class Office(Scene):
    BASE = (540, 1450)

    def back(self, c, cam, t, P):
        ch = P.get("churchill", False)
        upper = "#5d7a5a" if ch else "#c9bf9f"
        c.drawRect(skia.Rect.MakeLTRB(-60, -60, W + 60, H + 60), fill(rgb(upper)))
        layer(c, cam, 0.7)
        c.drawRect(skia.Rect.MakeLTRB(-1500, -900, 2700, 2000), lin_grad((0, 200), (0, 1500), [mix(rgb(upper), rgb("#ffffff"), 0.08), rgb(upper), mix(rgb(upper), rgb("#000000"), 0.2)]))
        # wainscot panelling
        wood = rgb("#5e3a20") if not ch else rgb("#4a2c18")
        c.drawRect(skia.Rect.MakeLTRB(-1500, 1180, 2700, 2000), lin_grad((0, 1180), (0, 1600), [mix(wood, rgb("#ffffff"), 0.08), mix(wood, rgb("#000000"), 0.25)]))
        for i in range(-10, 22):
            px = i * 190
            c.drawRect(skia.Rect.MakeXYWH(px + 20, 1230, 150, 300), stroke(with_alpha(rgb("#000000"), 0.3), 4))
            c.drawRect(skia.Rect.MakeXYWH(px + 24, 1234, 150, 300), stroke(with_alpha(rgb("#ffffff"), 0.08), 3))
        c.drawRect(skia.Rect.MakeLTRB(-1500, 1166, 2700, 1190), fill(mix(wood, rgb("#ffffff"), 0.15)))
        c.drawRect(skia.Rect.MakeLTRB(-1500, 420, 2700, 440), fill(mix(wood, rgb("#ffffff"), 0.1)))   # picture rail
        taped_window(c, 660, 720, 360, 440, t, dusk=ch)
        if ch:
            globe(c, -120, 980, 120, t)
            wall_map(c, 40, 760, 420, 320)
            c.drawRect(skia.Rect.MakeXYWH(-330, 720, 230, 330), fill(rgb("#5a3a20")))      # picture frame (abstract)
            c.drawRect(skia.Rect.MakeXYWH(-310, 740, 190, 290), fill(rgb("#3d4a3a")))
            c.drawCircle(-215, 860, 60, fill(rgb("#6d7a62")))
        else:
            wall_map(c, 40, 760, 460, 340)
            bookcase(c, -460, 700, 380, 860)
        # ceiling lamp
        c.drawLine(380, -900, 380, 300, stroke(rgb("#2a2a2a"), 4))
        c.drawPath(path_from([(300, 380), (340, 300), (420, 300), (460, 380)]), fill(rgb("#e7d7a8")))
        c.drawCircle(380, 520, 360, _add(rad_grad((380, 520), 360, [with_alpha(rgb("#ffe9b0"), 0.16), with_alpha(rgb("#ffe9b0"), 0)])))
        c.restore()
        layer(c, cam, 1.0)
        fl = skia.Rect.MakeLTRB(-1500, 1560, 2700, 3400)
        c.drawRect(fl, lin_grad((0, 1560), (0, 2400), [rgb("#6b4428"), rgb("#4a2e1a")]))
        for i in range(-20, 30):
            c.drawLine(540 + i * 50, 1560, 540 + i * 190, 2600, stroke(with_alpha(rgb("#2e1c10"), 0.35), 3))
        rug = path_from([(60, 1700), (1020, 1700), (1180, 2120), (-100, 2120)])
        c.drawPath(rug, lin_grad((0, 1700), (0, 2120), [rgb("#7a2a2a" if not ch else "#2a3f6a"), rgb("#4e1a1a" if not ch else "#1a2846")]))
        inner = path_from([(110, 1730), (970, 1730), (1110, 2090), (-30, 2090)])
        c.drawPath(inner, stroke(rgb("#c9a548"), 5))
        c.drawPath(rug, stroke(rgb("#c9a548"), 6))
        c.restore()
        if ch:                                               # cigar haze
            for i in range(6):
                ph = (t * 0.05 + i / 6) % 1
                c.drawCircle(200 + i * 140 + math.sin(t * 0.3 + i) * 60, 600 - ph * 300, 260,
                             fill(with_alpha(rgb("#d9d4c8"), 0.07 * math.sin(ph * math.pi))))

    def front(self, c, cam, t, P):
        vignette(c, 0.42)


def desk(c, x, y, w, t, ch=False, papers=True, stamp=None):
    """Big desk seen from the front. (x, y) = centre of the front top edge."""
    top = path_from([(x - w / 2 - 30, y), (x + w / 2 + 30, y), (x + w / 2, y - 70), (x - w / 2, y - 70)])
    c.drawPath(top, fill(rgb("#2f5a3a" if not ch else "#5a2a22"))); c.drawPath(top, _ol(3))
    c.drawRect(skia.Rect.MakeLTRB(x - w / 2 - 30, y, x + w / 2 + 30, y + 26), fill(rgb("#4a2a14")))
    front = skia.Rect.MakeLTRB(x - w / 2 - 20, y + 26, x + w / 2 + 20, y + 620)
    c.drawRect(front, lin_grad((0, y), (0, y + 600), [rgb("#6b3f1f"), rgb("#3e2410")])); c.drawRect(front, _ol(4))
    for k in (-1, 1):
        px = x + k * w * 0.3
        c.drawRect(skia.Rect.MakeXYWH(px - w * 0.15, y + 70, w * 0.3, 220), stroke(with_alpha(rgb("#000000"), 0.35), 5))
        c.drawCircle(px, y + 180, 10, fill(rgb("#c9a548")))
    if papers:
        for i in range(3):
            c.save(); c.translate(x - w * 0.18 + i * 14, y - 36); c.rotate(-6 + i * 5)
            c.drawRect(skia.Rect.MakeXYWH(-90, -22, 180, 44), fill(rgb("#f4efe1"))); c.drawRect(skia.Rect.MakeXYWH(-90, -22, 180, 44), _ol(1.5))
            c.restore()
    # telephone + lamp
    c.drawOval(skia.Rect.MakeXYWH(x + w * 0.22, y - 70, 110, 40), fill(rgb("#141414")))
    c.drawRRect(rrect(x + w * 0.22 - 6, y - 96, 122, 26, 12), fill(rgb("#1c1c1c")))
    c.drawLine(x - w * 0.38, y - 40, x - w * 0.38, y - 170, stroke(rgb("#b08a3a"), 8))
    shade = path_from([(x - w * 0.38 - 70, y - 160), (x - w * 0.38 + 70, y - 160), (x - w * 0.38 + 50, y - 210), (x - w * 0.38 - 50, y - 210)])
    c.drawPath(shade, fill(rgb("#1f6b45"))); c.drawPath(shade, _ol(3))
    c.drawCircle(x - w * 0.38, y - 130, 120, _add(rad_grad((x - w * 0.38, y - 130), 120, [with_alpha(rgb("#ffe7a0"), 0.3), with_alpha(rgb("#ffe7a0"), 0)])))
    if ch:                                               # ashtray with a smoking cigar
        c.drawOval(skia.Rect.MakeXYWH(x + w * 0.02, y - 50, 90, 26), fill(rgb("#8a8f96"))); c.drawOval(skia.Rect.MakeXYWH(x + w * 0.02, y - 50, 90, 26), _ol(2))
        for i in range(5):
            ph = (t * 0.6 + i / 5) % 1
            c.drawCircle(x + w * 0.06 + math.sin(t * 2 + i) * 10, y - 60 - ph * 160, 10 + ph * 26, fill(with_alpha(rgb("#e6e2da"), 0.35 * (1 - ph))))


# ====================================================================== VILLAGE (Cotswolds)
def cottage(c, x, y, w, h, seed=0, t=0.0):
    stone = mix(rgb("#d8b47a"), rgb("#c99d5f"), hash01(seed, "st"))
    c.drawRect(skia.Rect.MakeLTRB(x, y - h, x + w, y), lin_grad((0, y - h), (0, y), [mix(stone, rgb("#ffffff"), 0.1), stone, mix(stone, rgb("#000000"), 0.15)]))
    for j in range(int(h / 26)):                         # stone courses
        c.drawLine(x, y - 14 - j * 26, x + w, y - 14 - j * 26, stroke(with_alpha(rgb("#8a6a3a"), 0.25), 2))
    c.drawRect(skia.Rect.MakeLTRB(x, y - h, x + w, y), _ol(3))
    rh = h * 0.9
    roof = path_from([(x - 18, y - h), (x + w * 0.5, y - h - rh), (x + w + 18, y - h)])
    c.drawPath(roof, lin_grad((0, y - h - rh), (0, y - h), [rgb("#6e7178"), rgb("#4d5057")])); c.drawPath(roof, _ol(3))
    for j in range(5):
        yy = y - h - rh * (j + 1) / 6
        half = (w * 0.5 + 18) * (1 - (j + 1) / 6)
        c.drawLine(x + w * 0.5 - half, yy, x + w * 0.5 + half, yy, stroke(with_alpha(rgb("#33353a"), 0.4), 2))
    cx = x + w * (0.25 if hash01(seed, "cx") < 0.5 else 0.72)
    c.drawRect(skia.Rect.MakeLTRB(cx - 16, y - h - rh * 0.85, cx + 16, y - h - rh * 0.35), fill(stone)); c.drawRect(skia.Rect.MakeLTRB(cx - 16, y - h - rh * 0.85, cx + 16, y - h - rh * 0.35), _ol(2.5))
    for i in range(6):
        ph = (t * 0.25 + i / 6 + hash01(seed, "sm")) % 1
        c.drawCircle(cx + ph * 70 + math.sin(t + i) * 6, y - h - rh * 0.9 - ph * 220, 10 + ph * 30, fill(with_alpha(rgb("#e9eef2"), 0.5 * (1 - ph))))
    nwin = max(2, int(w / 110))
    for i in range(nwin):
        wx = x + (i + 0.5) * w / nwin
        c.drawRect(skia.Rect.MakeXYWH(wx - 26, y - h * 0.78, 52, 60), fill(rgb("#2f3c48"))); c.drawRect(skia.Rect.MakeXYWH(wx - 26, y - h * 0.78, 52, 60), stroke(rgb("#efe6d0"), 5))
        c.drawRect(skia.Rect.MakeXYWH(wx - 32, y - h * 0.78 - 10, 64, 10), fill(mix(stone, rgb("#000000"), 0.2)))
    dx = x + w * (0.5 + 0.25 * (hash01(seed, "d") - 0.5))
    c.drawRRect(rrect(dx - 28, y - 120, 56, 120, 6), fill(rgb(["#2f5a3a", "#7a2a2a", "#2c4a6b"][int(hash01(seed, "dc") * 3)])))
    c.drawRRect(rrect(dx - 28, y - 120, 56, 120, 6), _ol(2.5))
    for i in range(int(w / 40)):                          # flowers along the front
        fx = x + 10 + i * 40 + hash01(seed, i) * 10
        c.drawCircle(fx, y - 10, 14, fill(rgb("#3f7a33")))
        c.drawCircle(fx + 4, y - 18, 6, fill(rgb(["#e86fb0", "#ffd23f", "#ffffff", "#c92a2a"][i % 4])))


def church(c, x, y, s, t):
    stone = rgb("#cfae76")
    c.drawRect(skia.Rect.MakeLTRB(x - 0.5 * s, y - 2.6 * s, x + 0.5 * s, y), lin_grad((x - 0.5 * s, 0), (x + 0.5 * s, 0), [mix(stone, rgb("#ffffff"), 0.12), mix(stone, rgb("#000000"), 0.2)]))
    c.drawRect(skia.Rect.MakeLTRB(x - 0.5 * s, y - 2.6 * s, x + 0.5 * s, y), _ol(3))
    for i in range(5):                                    # battlements
        bx = x - 0.5 * s + i * 0.25 * s
        if i % 2 == 0:
            c.drawRect(skia.Rect.MakeLTRB(bx - 0.05 * s, y - 2.8 * s, bx + 0.16 * s, y - 2.6 * s), fill(stone))
            c.drawRect(skia.Rect.MakeLTRB(bx - 0.05 * s, y - 2.8 * s, bx + 0.16 * s, y - 2.6 * s), _ol(2))
    c.drawPath(path_from([(x - 0.12 * s, y - 1.9 * s), (x, y - 2.12 * s), (x + 0.12 * s, y - 1.9 * s), (x + 0.12 * s, y - 1.6 * s), (x - 0.12 * s, y - 1.6 * s)]), fill(rgb("#3a3020")))
    c.drawCircle(x, y - 1.25 * s, 0.13 * s, fill(rgb("#efe6d0"))); c.drawCircle(x, y - 1.25 * s, 0.13 * s, _ol(2))
    c.drawLine(x, y - 1.25 * s, x + 0.07 * s, y - 1.3 * s, stroke(INK, 2.5)); c.drawLine(x, y - 1.25 * s, x, y - 1.35 * s, stroke(INK, 2.5))
    nave = path_from([(x + 0.5 * s, y), (x + 0.5 * s, y - 1.0 * s), (x + 1.0 * s, y - 1.5 * s), (x + 2.1 * s, y - 1.5 * s), (x + 2.1 * s, y)])
    c.drawPath(nave, fill(mix(stone, rgb("#000000"), 0.08))); c.drawPath(nave, _ol(3))
    c.drawPath(path_from([(x + 0.5 * s, y - 1.0 * s), (x + 1.0 * s, y - 1.5 * s), (x + 2.1 * s, y - 1.5 * s), (x + 2.1 * s, y - 1.0 * s)]), fill(rgb("#5b5e65")))


def drystone_wall(c, x0, x1, y, h, seed=3):
    c.drawRect(skia.Rect.MakeLTRB(x0, y - h, x1, y), fill(rgb("#b8955c")))
    x = x0
    k = 0
    while x < x1:
        for r in range(3):
            sw = 40 + 30 * hash01(seed, k, r)
            yy = y - h + r * h / 3
            c.drawRRect(rrect(x + (r % 2) * 18, yy + 2, sw - 4, h / 3 - 4, 6), fill(mix(rgb("#d6b37a"), rgb("#a68048"), hash01(seed, k, r, "c"))))
            c.drawRRect(rrect(x + (r % 2) * 18, yy + 2, sw - 4, h / 3 - 4, 6), _ol(1.5, 0.5))
        x += 52
        k += 1
    c.drawRect(skia.Rect.MakeLTRB(x0, y - h - 16, x1, y - h), fill(rgb("#a68048")))


class Village(Scene):
    BASE = (540, 1450)

    def back(self, c, cam, t, P):
        dusk = P.get("dusk", False)
        if dusk:
            sky(c, "#4d5f8a", "#c98f7a", "#f2c99a", sun=(cam.to_screen(820, 900, 0.05)[0], 1000, "#ffcf8a"), sun_r=170)
        else:
            sky(c, "#5d97d6", "#a9cdee", "#eef3ee", sun=(cam.to_screen(860, 600, 0.05)[0], 360, "#fff6d8"), sun_r=160)
        clouds(c, cam, t, 71, 5, 280, 760, depth=0.1, speed=8, col="#ffffff", shade="#c8d6e4", alpha=0.9)
        layer(c, cam, 0.14)                                  # patchwork hills with hedgerows
        hp = smooth_path([(-1000 + i * 160, 1180 - 60 * abs(math.sin(i * 0.7))) for i in range(24)], close=False)
        hp.lineTo(2900, 1700); hp.lineTo(-1000, 1700); hp.close()
        c.drawPath(hp, lin_grad((0, 1100), (0, 1400), [rgb("#8fb06a"), rgb("#7c9e58")]))
        c.save(); c.clipPath(hp, doAntiAlias=True)
        for i in range(30):
            fx, fy = -900 + hash01(i, "fx") * 3600, 1130 + hash01(i, "fy") * 220
            c.drawRect(skia.Rect.MakeXYWH(fx, fy, 160 + 120 * hash01(i, "fw"), 40), fill(with_alpha(rgb(["#c8b45a", "#a3b86a", "#6f9a4a"][i % 3]), 0.6)))
        for i in range(14):
            c.drawLine(-900 + i * 260, 1150, -950 + i * 280, 1400, stroke(with_alpha(rgb("#3f5f30"), 0.6), 5))
        c.restore()
        c.restore()
        layer(c, cam, 0.35)
        for i in range(8):
            tree(c, -700 + i * 330 + 80 * hash01(i, "vt"), 1390, 170 + 50 * hash01(i, "vh"), seed=10 + i, col="#4a7a3a", t=t)
        church(c, P.get("church_x", 980), 1400, 150, t)
        ground_band(c, -1500, 2700, 1385, 1800, "#88a95e", "#6f8f48")
        c.restore()
        layer(c, cam, 0.6)
        for i, (cxp, cw, chh) in enumerate(((-700, 300, 210), (-360, 380, 240), (60, 300, 200), (400, 340, 230), (790, 320, 210), (1150, 360, 240))):
            cottage(c, cxp, 1545, cw, chh, seed=i, t=t)
        ground_band(c, -1500, 2700, 1540, 1900, "#86a95c", "#6e9046")
        c.drawRect(skia.Rect.MakeLTRB(-1500, 1540, 2700, 1575), fill(rgb("#bfae8a")))     # the lane
        c.restore()
        layer(c, cam, 0.85)
        drystone_wall(c, -1500, 2700, 1650, 84)
        if P.get("phonebox", True):
            px, py = P.get("phonebox_x", -260), 1648
            c.drawRRect(rrect(px - 55, py - 330, 110, 330, 10), fill(rgb("#c3202a"))); c.drawRRect(rrect(px - 55, py - 330, 110, 330, 10), _ol(3))
            c.drawPath(path_from([(px - 62, py - 330), (px, py - 372), (px + 62, py - 330)]), fill(rgb("#c3202a")))
            for j in range(6):
                c.drawRect(skia.Rect.MakeXYWH(px - 40 + (j % 2) * 42, py - 300 + (j // 2) * 62, 36, 54), fill(rgb("#d9e4e8")))
        c.restore()
        layer(c, cam, 1.0)
        ground_band(c, -1500, 2700, 1640, 3400, "#79a24f", "#5b833a")
        for k, yy in enumerate((1700, 1820, 2000, 2250)):
            grass(c, t, -1500, 2700, yy, seed=80 + k, h=18 + 10 * k, density=0.03, col="#6f9a44", col2="#8ab456", flowers=k > 0, wind=0.5)
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.18)
        grass(c, t, -1500, 2700, 2560, seed=88, h=140, col="#5d8a35", col2="#7da040", density=0.05, flowers=False)
        c.restore()


# ====================================================================== BEACH (practice range 1943 / Normandy 1944)
class Beach(Scene):
    BASE = (540, 1450)

    def back(self, c, cam, t, P):
        dday = P.get("mode", "range") == "dday"
        if dday:
            sky(c, "#5b6577", "#a8a5a2", "#e2c39c", sun=(cam.to_screen(300, 900, 0.05)[0], 1100, "#ffd9a0"), sun_r=170)
            clouds(c, cam, t, 91, 6, 200, 820, depth=0.1, speed=6, col="#c9c6c4", shade="#8d8f96", alpha=0.85)
        else:
            sky(c, "#7f9fc4", "#b9cde0", "#e9ece6", sun=(cam.to_screen(820, 600, 0.05)[0], 420, "#fff2d0"), sun_r=150)
            clouds(c, cam, t, 92, 5, 260, 800, depth=0.1, speed=8, col="#ffffff", shade="#c4cfd9", alpha=0.85)
        layer(c, cam, 0.18)
        hz = 1210
        sea(c, t * 0.7, -1500, 2700, hz, 1700, "#6f8ea5" if dday else "#6a9ab8", "#3c5e78" if dday else "#3d6f90", lines=10, seed=93,
            line_col="#eef4f7", line_a=0.3)
        if dday:
            for i in range(7):
                warship_far(c, -700 + i * 420 + 60 * hash01(i, "wx"), hz + 4, 70 + 40 * hash01(i, "ws"), alpha=0.8)
            for i in range(9):
                landing_craft(c, -500 + i * 300 + 90 * hash01(i, "lx"), hz + 70 + 60 * hash01(i, "ly"), 34, t + i, alpha=0.85)
        else:
            c.drawPath(smooth_path([(-1500, hz + 2), (-700, hz - 50), (-300, hz - 60), (0, hz + 2)], close=True), fill(rgb("#8aa0a6")))
        c.restore()
        if dday:
            layer(c, cam, 0.3)
            smoke_column(c, -200, 1300, 900, t, seed=1, col="#5f5b57", alpha=0.45)
            smoke_column(c, 1250, 1300, 1100, t, seed=2, col="#4f4b47", alpha=0.5)
            c.restore()
        layer(c, cam, 0.45)                                  # surf and wet sand
        ground_band(c, -1500, 2700, 1400, 2200, "#b8a27a", "#a58e66")
        for i in range(4):
            yy = 1404 + i * 22 + math.sin(t * 1.2 + i) * 6
            c.drawLine(-1500, yy, 2700, yy, stroke(with_alpha(rgb("#ffffff"), 0.45 - 0.1 * i), 5 - i))
        if dday:
            for i in range(14):
                ox = -1000 + i * 260 + 60 * hash01(i, "ho")
                if i % 3 == 0:
                    stake(c, ox, 1470 + 30 * hash01(i, "hy"), 120, lean=-0.3)
                else:
                    hedgehog(c, ox, 1480 + 40 * hash01(i, "hy"), 90)
        c.restore()
        layer(c, cam, 0.7)
        ground_band(c, -1500, 2700, 1500, 2400, "#cdb489", "#bfa47a")
        if dday:
            concrete_bunker(c, P.get("bunker_x", 1380), 1560, 230, t)
            for i in range(10):                              # barbed wire coils
                wx = -900 + i * 330
                for k in range(6):
                    c.drawOval(skia.Rect.MakeXYWH(wx + k * 26, 1520, 46, 40), stroke(with_alpha(rgb("#3a3a3a"), 0.8), 2))
        else:
            for fx in (-650, 1500):
                rf_flag(c, fx, 1560, 260, t)
            if P.get("observers", True):
                for i in range(3):
                    ox = -420 + i * 80
                    c.drawCircle(ox, 1520, 34, fill(rgb("#6e6a3e"))); c.drawCircle(ox, 1520, 34, _ol(2))
                    c.drawArc(skia.Rect.MakeXYWH(ox - 36, 1478, 72, 40), 180, 180, True, fill(rgb("#5d6040")))
        c.restore()
        layer(c, cam, 1.0)
        ground_band(c, -1500, 2700, 1640, 3400, "#d8c095", "#bea173")
        for i in range(40):                                  # ripples and tyre marks
            rx, ry = -1200 + hash01(i, "rx") * 3600, 1700 + hash01(i, "ry") * 900
            c.drawArc(skia.Rect.MakeXYWH(rx, ry, 160, 30), 200, 140, False, stroke(with_alpha(rgb("#a58a5e"), 0.45), 3))
        if P.get("tracks", True):
            for yy in (1890, 1950):
                c.drawLine(-1500, yy, 2700, yy, stroke(with_alpha(rgb("#9c8358"), 0.35), 24))
        c.restore()

    def front(self, c, cam, t, P):
        if P.get("mode", "range") == "dday":
            c.drawRect(skia.Rect.MakeLTRB(-60, -60, W + 60, H + 60), fill(with_alpha(rgb("#b7a68f"), 0.10)))
        layer(c, cam, 1.22)
        for i in range(10):                                  # foreground dune grass tufts
            gx = -1000 + i * 420 + 120 * hash01(i, "fg")
            for k in range(7):
                c.drawLine(gx + k * 10, 2620, gx + k * 14 - 30 + math.sin(t * 2 + k) * 10, 2440 - 60 * hash01(i, k),
                           stroke(rgb("#8a8550"), 7))
        c.restore()
        vignette(c, 0.32)


# ====================================================================== SEA (water level)
class Sea(Scene):
    BASE = (540, 1450)

    def back(self, c, cam, t, P):
        dawn = P.get("dawn", False)
        if dawn:
            sky(c, "#4f5b70", "#a39b98", "#e8c29a", sun=(cam.to_screen(260, 900, 0.05)[0], 1120, "#ffd59a"), sun_r=170)
        else:
            sky(c, "#7a9cc4", "#b6cbe0", "#e6ebe8", sun=(cam.to_screen(820, 600, 0.05)[0], 420, "#fff2d0"), sun_r=150)
        clouds(c, cam, t, 95, 6, 220, 800, depth=0.1, speed=7, col="#ffffff" if not dawn else "#cbc6c2", shade="#a9b4c0", alpha=0.85)
        layer(c, cam, 0.15)
        hz = 1250
        if P.get("coast", True):
            cp = smooth_path([(-1500, hz + 2), (-600, hz - 40), (200, hz - 30), (900, hz - 55), (1700, hz - 35), (2700, hz + 2)], close=True)
            c.drawPath(cp, fill(rgb("#8e9a8c" if not dawn else "#7d7f86")))
            if dawn:
                for i in range(3):
                    smoke_column(c, 100 + i * 520, hz - 30, 500, t, seed=10 + i, col="#6a6560", alpha=0.35)
        c.restore()
        layer(c, cam, 0.3)
        sea(c, t * 1.2, -1500, 2700, hz, 3400, "#6b8ea8" if not dawn else "#71879a", "#24465f", lines=16, seed=97,
            line_col="#eef4f7", line_a=0.35)
        if dawn:
            for i in range(5):
                warship_far(c, -500 + i * 500, hz + 6, 60 + 30 * hash01(i, "sw"), alpha=0.75)
        c.restore()

    def front(self, c, cam, t, P):
        wl = P.get("wl", 1795)
        layer(c, cam, 1.0)
        pts = []
        for i in range(70):
            x = -1500 + i * 62
            pts.append((x, wl + 10 * math.sin(t * 2.2 + i * 0.6) + 6 * math.sin(t * 3.1 + i * 1.3)))
        p = path_from(pts + [(pts[-1][0], 3600), (pts[0][0], 3600)])
        c.drawPath(p, lin_grad((0, wl - 20), (0, wl + 700), [rgb("#5b84a0"), rgb("#2c5470"), rgb("#1b3a52")]))
        c.drawPath(path_from(pts, close=False), stroke(with_alpha(rgb("#e9f3f7"), 0.8), 7))
        for i in range(30):
            fx = -1400 + hash01(i, "fx") * 3800
            fy = wl + 40 + hash01(i, "fy") * 500
            c.drawLine(fx + math.sin(t + i) * 20, fy, fx + 90 + math.sin(t + i) * 20, fy, stroke(with_alpha(rgb("#e9f3f7"), 0.25), 4))
        c.restore()
        layer(c, cam, 1.25)                                  # a near swell rolling past the lens
        sw = []
        for i in range(60):
            x = -1500 + i * 80
            sw.append((x, 2540 + 30 * math.sin(t * 1.6 + i * 0.35)))
        p2 = path_from(sw + [(sw[-1][0], 3800), (sw[0][0], 3800)])
        c.drawPath(p2, lin_grad((0, 2500), (0, 3000), [with_alpha(rgb("#2f5a78"), 0.95), rgb("#163049")]))
        c.drawPath(path_from(sw, close=False), stroke(with_alpha(rgb("#e9f3f7"), 0.6), 9))
        c.restore()
        vignette(c, 0.3)


# ====================================================================== BUNKER (interior)
class Bunker(Scene):
    BASE = (540, 1450)

    def back(self, c, cam, t, P):
        c.drawRect(skia.Rect.MakeLTRB(-60, -60, W + 60, H + 60), fill(rgb("#1a1b1d")))
        slit = skia.Rect.MakeLTRB(470, 1040, 1150, 1310)
        # the view outside, through the slit (deep parallax)
        layer(c, cam, 0.25)
        vs = skia.Rect.MakeLTRB(-600, 700, 1700, 1800)
        c.drawRect(vs, lin_grad((0, 700), (0, 1200), [rgb("#5d6578"), rgb("#c9a888")]))
        hz = 1215
        sea(c, t * 0.6, -600, 1700, hz, 1800, "#71879a", "#2c4a60", lines=8, seed=99, line_col="#eef4f7", line_a=0.3)
        for i in range(8):
            warship_far(c, -300 + i * 230, hz + 3, 34 + 14 * hash01(i, "bw"), alpha=0.85)
        c.drawCircle(300, 1150, 260, _add(rad_grad((300, 1150), 260, [with_alpha(rgb("#ffd59a"), 0.4), with_alpha(rgb("#ffd59a"), 0)])))
        c.restore()
        layer(c, cam, 0.7)
        # concrete wall with a cut-out slit (drawn as 4 slabs around the opening)
        big = skia.Path(); big.addRect(skia.Rect.MakeLTRB(-1500, -900, 2700, 2100))
        hole = skia.Path(); hole.addRect(slit)
        wallp = skia.Op(big, hole, skia.PathOp.kDifference_PathOp)
        c.drawPath(wallp, lin_grad((0, 300), (0, 1700), [rgb("#6a6862"), rgb("#57554f"), rgb("#3e3c38")]))
        for j in range(30):                                   # board-form marks
            yy = -800 + j * 95
            c.drawLine(-1500, yy, 2700, yy, stroke(with_alpha(rgb("#2c2b28"), 0.35), 3))
        for i in range(10):
            sx = -400 + hash01(i, "stx") * 1800
            c.drawLine(sx, 400 + hash01(i, "sty") * 600, sx + 10, 1000 + hash01(i, "sty") * 500, stroke(with_alpha(rgb("#2a2925"), 0.3), 6))
        # stepped embrasure frame
        for k in range(3):
            d = 22 + k * 26
            r = skia.Rect.MakeLTRB(slit.left() - d, slit.top() - d, slit.right() + d, slit.bottom() + d)
            c.drawRect(r, stroke(with_alpha(rgb("#2d2c29"), 0.6 - 0.15 * k), 10))
        c.drawRect(skia.Rect.MakeLTRB(slit.left() - 30, slit.bottom(), slit.right() + 30, slit.bottom() + 60), fill(rgb("#6f6d66")))
        # light spilling in
        c.drawPath(path_from([(slit.left(), slit.bottom()), (slit.right(), slit.bottom()), (slit.right() + 500, 2100), (slit.left() - 300, 2100)]),
                   _add(lin_grad((0, slit.bottom()), (0, 2100), [with_alpha(rgb("#ffd9a8"), 0.12), with_alpha(rgb("#ffd9a8"), 0)])))
        # shelf with a field telephone
        c.drawRect(skia.Rect.MakeLTRB(-600, 1480, -60, 1500), fill(rgb("#5a4126")))
        c.drawRRect(rrect(-420, 1400, 140, 80, 10), fill(rgb("#3a3f2e"))); c.drawRRect(rrect(-420, 1400, 140, 80, 10), _ol(2))
        c.drawLine(-400, 1395, -300, 1395, stroke(rgb("#121212"), 14))
        c.restore()
        layer(c, cam, 1.0)
        ground_band(c, -1500, 2700, 1620, 3400, "#4b4945", "#2f2d2a")
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.25)
        for i in range(9):                                    # sandbags at the bottom
            bx = -900 + i * 330
            for r in range(2):
                c.drawRRect(rrect(bx + r * 160, 2480 - r * 90, 300, 110, 50), fill(rgb("#8a7a58" if (i + r) % 2 else "#7c6d4d")))
                c.drawRRect(rrect(bx + r * 160, 2480 - r * 90, 300, 110, 50), _ol(3))
        c.restore()
        vignette(c, 0.6)


# ====================================================================== PAPER (blueprint)
class Paper(Scene):
    BASE = (540, 960)

    def back(self, c, cam, t, P):
        c.drawRect(skia.Rect.MakeLTRB(-60, -60, W + 60, H + 60), fill(rgb("#173a66")))
        layer(c, cam, 1.0)
        c.drawRect(skia.Rect.MakeLTRB(-900, -900, 1980, 2820), lin_grad((0, -900), (0, 2820), [rgb("#1f4a80"), rgb("#183e6c")]))
        for i in range(-30, 60):
            x = i * 40
            c.drawLine(x, -900, x, 2820, stroke(with_alpha(rgb("#ffffff"), 0.16 if i % 5 == 0 else 0.06), 2 if i % 5 == 0 else 1))
        for j in range(-30, 80):
            y = j * 40
            c.drawLine(-900, y, 1980, y, stroke(with_alpha(rgb("#ffffff"), 0.16 if j % 5 == 0 else 0.06), 2 if j % 5 == 0 else 1))
        c.restore()

    def front(self, c, cam, t, P):
        vignette(c, 0.5)


# ====================================================================== ROOM (dark)
class Room(Scene):
    BASE = (540, 1450)

    def back(self, c, cam, t, P):
        lt = P.get("light", 0.0)
        c.drawRect(skia.Rect.MakeLTRB(-60, -60, W + 60, H + 60), fill(rgb("#10131c")))
        layer(c, cam, 0.7)
        c.drawRect(skia.Rect.MakeLTRB(-1500, -900, 2700, 2000), fill(mix(rgb("#1b2030"), rgb("#6a6f86"), lt * 0.6)))
        # window with moonlight
        c.drawRect(skia.Rect.MakeXYWH(-120, 640, 320, 400), fill(rgb("#2a3c5c")))
        c.drawCircle(60, 760, 50, fill(rgb("#e8eef8")))
        c.drawRect(skia.Rect.MakeXYWH(-120, 640, 320, 400), stroke(rgb("#3a3f50"), 14))
        c.drawLine(40, 640, 40, 1040, stroke(rgb("#3a3f50"), 10)); c.drawLine(-120, 840, 200, 840, stroke(rgb("#3a3f50"), 10))
        # door ajar, warm light
        dx = 820
        c.drawRect(skia.Rect.MakeLTRB(dx, 900, dx + 280, 1560), fill(rgb("#ffcf86")))
        c.drawPath(path_from([(dx, 900), (dx + 280 * (0.25 + 0.65 * (1 - lt)), 860), (dx + 280 * (0.25 + 0.65 * (1 - lt)), 1600), (dx, 1560)]),
                   fill(rgb("#2a2420")))
        c.drawRect(skia.Rect.MakeLTRB(dx - 20, 880, dx + 300, 1560), stroke(rgb("#2a2f3c"), 18))
        c.restore()
        layer(c, cam, 1.0)
        fl = skia.Rect.MakeLTRB(-1500, 1560, 2700, 3400)
        c.drawRect(fl, lin_grad((0, 1560), (0, 2400), [mix(rgb("#3a2a20"), rgb("#8a6a4a"), lt), mix(rgb("#1c140f"), rgb("#5a4030"), lt)]))
        for i in range(-20, 30):
            c.drawLine(540 + i * 60, 1560, 540 + i * 220, 2700, stroke(with_alpha(rgb("#000000"), 0.35), 3))
        # wedge of light on the floor from the door
        dw = 0.35 + 0.65 * lt
        c.drawPath(path_from([(820, 1560), (1100, 1560), (1100 + 900 * dw, 2700), (820 - 600 * dw, 2700)]),
                   _add(lin_grad((0, 1560), (0, 2700), [with_alpha(rgb("#ffcf86"), 0.30), with_alpha(rgb("#ffcf86"), 0.04)])))
        c.restore()

    def front(self, c, cam, t, P):
        vignette(c, 0.55)


# ====================================================================== MODERN training area
class Modern(Scene):
    BASE = (540, 1450)

    def back(self, c, cam, t, P):
        sky(c, "#8d9cad", "#c3cbd3", "#e6e8e6", sun=(cam.to_screen(800, 600, 0.05)[0], 420, "#f6f2e6"), sun_r=140)
        clouds(c, cam, t, 101, 6, 220, 820, depth=0.1, speed=9, col="#f1f2f3", shade="#b7bfc8", alpha=0.95)
        layer(c, cam, 0.14)
        ridge(c, [(-1000 + i * 170, 1250 - 70 * abs(math.sin(i * 0.6 + 1))) for i in range(24)], "#7b8f7a", "#95a68f", 1500)
        c.restore()
        layer(c, cam, 0.35)
        for i in range(16):
            tree(c, -800 + i * 200 + 60 * hash01(i, "mt"), 1400, 160 + 60 * hash01(i, "mh"), seed=30 + i, col="#4b6a3c", t=t)
        ground_band(c, -1500, 2700, 1395, 1900, "#7f8f5a", "#6a7a48")
        c.restore()
        layer(c, cam, 1.0)
        ground_band(c, -1500, 2700, 1560, 3400, "#8a8a5c", "#6b6640")
        for i in range(30):
            mx, my = -1200 + hash01(i, "mx") * 3600, 1640 + hash01(i, "my") * 900
            c.drawOval(skia.Rect.MakeXYWH(mx, my, 200 + 160 * hash01(i, "mw"), 40), fill(with_alpha(rgb("#5a4a32"), 0.35)))
        for yy in (1880, 1950):
            c.drawLine(-1500, yy, 2700, yy, stroke(with_alpha(rgb("#4a3e28"), 0.3), 26))
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.2)
        grass(c, t, -1500, 2700, 2600, seed=103, h=150, col="#6d7a44", col2="#8a9455", density=0.05, flowers=False)
        c.restore()
        vignette(c, 0.3)


SCENES = dict(yard=Yard(), office=Office(), village=Village(), beach=Beach(), sea=Sea(), bunker=Bunker(), paper=Paper(),
              room=Room(), modern=Modern(), versus=Versus())


# ====================================================================== cam props
def _io(pr, t, tin=0.2, tout=0.25):
    a_in = 1.0 if pr.get("instant") else clamp((t - pr["t0"]) / tin)
    return a_in, clamp((pr["t1"] - t) / tout)


def _tank_x(p, te):
    x0 = p.get("x", 540)
    if p.get("x1") is None:
        return x0, 0.0
    d = p.get("move", 1.5)
    u0 = clamp((te - p.get("move_at", 0.0)) / d)
    x = lerp(x0, p["x1"], ease(p.get("ease", "io"), u0))
    u1 = clamp((te + 1 / 60 - p.get("move_at", 0.0)) / d)
    x2 = lerp(x0, p["x1"], ease(p.get("ease", "io"), u1))
    return x, (x2 - x) * 60


def dirt_burst(c, x, y, s, k, seed=0, col="#8a6a42", flash=True):
    """Mine / shell going off in sand: flash, a fountain of dirt, then a drifting brown-grey cloud. k = seconds since."""
    if k < 0 or k > 2.6:
        return
    if flash and k < 0.12:
        f = 1 - k / 0.12
        c.drawCircle(x, y - s * 0.3, s * (0.6 + f), rad_grad((x, y - s * 0.3), s * (0.6 + f), [with_alpha(rgb("#fff4c4"), f), with_alpha(rgb("#ff9a30"), 0.6 * f), with_alpha(rgb("#ff6a00"), 0)]))
    for i in range(22):                                   # dirt clods on ballistic arcs
        a = -math.pi / 2 + (hash01(seed, i, "a") - 0.5) * 1.3
        v = s * (2.2 + 2.0 * hash01(seed, i, "v"))
        xx = x + math.cos(a) * v * k
        yy = y + math.sin(a) * v * k + 0.5 * s * 9.0 * k * k
        if yy > y + 10:
            continue
        r = s * (0.05 + 0.06 * hash01(seed, i, "r"))
        c.drawCircle(xx, yy, r, fill(with_alpha(rgb(col), 0.95)))
    for i in range(9):                                    # cloud
        ph = clamp(k / 2.6)
        a = -math.pi / 2 + (hash01(seed, i, "ca") - 0.5) * 1.6
        d = s * (0.3 + 1.1 * ease("out", clamp(k / 0.9))) * (0.6 + 0.6 * hash01(seed, i, "cd"))
        r = s * (0.35 + 0.7 * ease("out", clamp(k / 1.2))) * (0.7 + 0.5 * hash01(seed, i, "cr"))
        c.drawCircle(x + math.cos(a) * d + k * 30, y - s * 0.2 + math.sin(a) * d - k * s * 0.25, r,
                     fill(with_alpha(mix(rgb(col), rgb("#bdb3a2"), 0.5), 0.75 * (1 - ph))))
    if k < 0.5:                                            # scorch
        c.drawOval(skia.Rect.MakeXYWH(x - s * 0.6, y - s * 0.08, s * 1.2, s * 0.18), fill(with_alpha(rgb("#3a2e22"), 0.5)))


def concrete_burst(c, x, y, s, k, seed=0):
    if k < 0 or k > 2.4:
        return
    if k < 0.15:
        f = 1 - k / 0.15
        c.drawCircle(x, y, s * (0.8 + 1.4 * f), rad_grad((x, y), s * (0.8 + 1.4 * f), [with_alpha(rgb("#fffbe0"), f), with_alpha(rgb("#ffb040"), 0.8 * f), with_alpha(rgb("#ff5a00"), 0)]))
    for i in range(18):
        a = (hash01(seed, i, "a") - 0.5) * 2.6 - math.pi / 2
        v = s * (2.5 + 2.5 * hash01(seed, i, "v"))
        xx = x + math.cos(a) * v * k
        yy = y + math.sin(a) * v * k + 0.5 * s * 8.0 * k * k
        r = s * (0.06 + 0.07 * hash01(seed, i, "r"))
        c.save(); c.translate(xx, yy); c.rotate(k * 400 * (hash01(seed, i) - 0.5))
        c.drawRect(skia.Rect.MakeXYWH(-r, -r * 0.7, r * 2, r * 1.4), fill(rgb("#9a968c"))); c.drawRect(skia.Rect.MakeXYWH(-r, -r * 0.7, r * 2, r * 1.4), _ol(1.5))
        c.restore()
    for i in range(10):
        ph = clamp(k / 2.4)
        a = (hash01(seed, i, "ca")) * math.tau
        d = s * (0.2 + 1.0 * ease("out", clamp(k / 0.8)))
        r = s * (0.4 + 0.8 * ease("out", clamp(k / 1.0)))
        col = mix(rgb("#3a3836"), rgb("#bdb8ae"), clamp(k / 0.8))
        c.drawCircle(x + math.cos(a) * d, y + math.sin(a) * d * 0.6 - k * s * 0.3, r, fill(with_alpha(col, 0.8 * (1 - ph))))


def dustbin_bomb(c, x, y, s, rot):
    """The Petard's finned, drum-like demolition bomb (the "flying dustbin"): stubby cylinder, tail tube."""
    c.save(); c.translate(x, y); c.rotate(rot)
    c.drawRect(skia.Rect.MakeLTRB(-s * 1.1, -s * 0.12, -s * 0.4, s * 0.12), fill(rgb("#3b3d33"))); c.drawRect(skia.Rect.MakeLTRB(-s * 1.1, -s * 0.12, -s * 0.4, s * 0.12), _ol(2))
    for k in (-1, 1):
        c.drawPath(path_from([(-s * 1.1, 0), (-s * 0.85, 0), (-s * 1.15, k * s * 0.32)]), fill(rgb("#4a4c40")))
    body = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-s * 0.45, -s * 0.5, s * 0.55, s * 0.5), s * 0.16, s * 0.16)
    c.drawRRect(body, lin_grad((0, -s * 0.5), (0, s * 0.5), [rgb("#7a7d66"), rgb("#4a4c3c"), rgb("#2c2e24")])); c.drawRRect(body, _ol(3))
    for xx in (-s * 0.2, s * 0.15):
        c.drawLine(xx, -s * 0.5, xx, s * 0.5, stroke(with_alpha(INK, 0.5), 3))
    c.drawOval(skia.Rect.MakeLTRB(s * 0.45, -s * 0.5, s * 0.65, s * 0.5), fill(rgb("#5c5f4c"))); c.drawOval(skia.Rect.MakeLTRB(s * 0.45, -s * 0.5, s * 0.65, s * 0.5), _ol(2.5))
    c.restore()


def toy_brick(c, x, y, s, col, rot=0.0, studs=2):
    c.save(); c.translate(x, y); c.rotate(rot)
    w, h = s * studs * 0.5, s * 0.36
    base = rgb(col)
    c.drawRRect(rrect(-w / 2, -h, w, h, s * 0.04), lin_grad((0, -h), (0, 0), [mix(base, rgb("#ffffff"), 0.25), base, mix(base, rgb("#000000"), 0.25)]))
    c.drawRRect(rrect(-w / 2, -h, w, h, s * 0.04), _ol(2))
    for i in range(studs):
        sx = -w / 2 + (i + 0.5) * w / studs
        c.drawRRect(rrect(sx - s * 0.13, -h - s * 0.1, s * 0.26, s * 0.12, s * 0.03), fill(mix(base, rgb("#ffffff"), 0.15)))
        c.drawRRect(rrect(sx - s * 0.13, -h - s * 0.1, s * 0.26, s * 0.12, s * 0.03), _ol(1.5))
    c.restore()


BRICK_COLS = ["#d7263d", "#1d6fd1", "#ffd23f", "#2f9e44", "#f08c00", "#e9ecef"]


def draw_cam_prop(c, pr, t, cam):
    k, p = pr["kind"], pr["p"]
    a_in, a_out = _io(pr, t)
    if a_out <= 0:
        return
    te = t - pr["t0"]
    alpha = a_out * (1.0 if pr.get("instant") or p.get("pop") is False else a_in)
    if k == "tank":
        kind = p.get("tank", "sherman")
        x, vx = _tank_x(p, te)
        L = p.get("L", 600)
        y = p.get("y", GY + 10)
        f = p.get("facing", 1)
        speed = p.get("speed", abs(vx) / (L / 600.0))
        o = {}
        if "screen" in p:
            sc = p["screen"]
            o["screen"] = sc if not isinstance(sc, (list, tuple)) else ease("out", clamp((te - sc[0]) / sc[1]))
        if kind == "crab":
            sp = p.get("spin", 1.0)
            o["spin"] = sp if not isinstance(sp, (list, tuple)) else clamp((te - sp[0]) / sp[1])
        if kind == "bobbin":
            if p.get("x1") is not None:
                u = abs(x - p["x"]) / max(1, abs(p["x1"] - p["x"]))
            else:
                u = clamp((te - p.get("unroll_at", 0.0)) / p.get("unroll_dur", 2.0))
            o["unroll"] = 0.15 + 0.7 * u
            # carpet already laid on the sand behind the bow
            front = x + 360 * L / 600 * f
            sx0 = p["x"] + 360 * L / 600 * f if p.get("x1") is not None else front - 10
            if abs(front - sx0) > 2:
                lo, hi = min(sx0, front), max(sx0, front)
                c.drawRect(skia.Rect.MakeLTRB(lo, y - 6, hi, y + 22), fill(with_alpha(rgb("#b7a46e"), alpha)))
                for j in range(int((hi - lo) / 40)):
                    c.drawLine(lo + j * 40, y - 6, lo + j * 40, y + 22, stroke(with_alpha(rgb("#8d7a48"), 0.6 * alpha), 3))
                c.drawRect(skia.Rect.MakeLTRB(lo, y - 6, hi, y + 22), _ol(2, alpha))
        for key in ("drop",):
            if key in p:
                v = p[key]
                o[key] = v if not isinstance(v, (list, tuple)) else ease("io", clamp((te - v[0]) / v[1]))
        if p.get("fire") is not None:
            kf = te - p["fire"]
            o["recoil"] = math.exp(-kf * 8) * math.sin(min(1.0, kf * 12) * math.pi / 2) if kf >= 0 else 0.0
        if p.get("floating"):
            o["floating"] = True
            # wake and propeller churn behind
            for i in range(6):
                ph = (t * 1.1 + i / 6) % 1
                wx = x - (330 + ph * 500) * L / 600 * f
                c.drawLine(wx, y - 4, wx - 80 * f * L / 600, y - 4, stroke(with_alpha(rgb("#eef6f9"), 0.7 * (1 - ph) * alpha), 6))
        draw_tank(c, kind, x, y, L, t + p.get("phase", 0.0), facing=f, alpha=alpha, speed=speed, bob=p.get("bob", 0.0), **o)
        if p.get("water"):                                 # local water patch hides the hull below the waterline
            wy = y - p["water"].get("h", 150) * L / 600
            xs = [x - 360 * L / 600 + i * (720 * L / 600) / 24 for i in range(25)]
            pts = [(xx, wy + 6 * math.sin(t * 2.4 + xx * 0.03)) for xx in xs]
            wp = path_from(pts + [(xs[-1], y + 40), (xs[0], y + 40)])
            col = rgb(p["water"].get("col", "#5b7d96"))
            c.drawPath(wp, fill(with_alpha(col, alpha)))
            c.drawPath(path_from(pts, close=False), stroke(with_alpha(rgb("#e9f3f7"), 0.8 * alpha), max(2, 5 * L / 600)))
        if p.get("floating"):
            for i in range(10):                            # bow wave
                ph = (t * 2 + i / 10) % 1
                bx = x + (300 + ph * 90) * L / 600 * f
                c.drawCircle(bx, y - 10 - 30 * math.sin(ph * math.pi), 10 + 18 * ph, fill(with_alpha(rgb("#f2f8fa"), 0.6 * (1 - ph) * alpha)))
        if kind == "crab" and o.get("spin", 0) > 0.2 and not p.get("nodust"):
            fx, fy = flail_point(x, y, L, f)
            for i in range(14):                            # sand thrown up by the chains
                ph = (t * 2.4 + i / 14) % 1
                a = -math.pi / 2 - 0.6 * f + (hash01(i, "fd") - 0.5) * 1.0
                d = ph * L * 0.45
                c.drawCircle(fx + math.cos(a) * d, fy + math.sin(a) * d + ph * ph * L * 0.2, L * (0.015 + 0.03 * ph),
                             fill(with_alpha(rgb("#c9ad7c"), 0.8 * (1 - ph) * alpha * o["spin"])))
        if p.get("dust") and abs(vx) > 5:
            for i in range(8):
                ph = (t * 1.6 + i / 8) % 1
                dx = x - (300 + ph * 260) * L / 600 * f
                c.drawCircle(dx, y - ph * 60, L * (0.04 + 0.08 * ph), fill(with_alpha(rgb(p.get("dust_col", "#cdb68a")), 0.5 * (1 - ph) * alpha)))
        if p.get("fire") is not None and 0 <= te - p["fire"] < 0.35:
            mx, my = muzzle_tip(kind, x, y, L, f)
            kf = (te - p["fire"]) / 0.35
            c.drawCircle(mx, my, L * 0.25 * (1 - kf) + 10, rad_grad((mx, my), L * 0.25 * (1 - kf) + 10,
                         [with_alpha(rgb("#fff6c8"), 1 - kf), with_alpha(rgb("#ffa030"), 0.7 * (1 - kf)), with_alpha(rgb("#ff6000"), 0)]))
            for i in range(7):
                ph = kf
                a = (hash01(i, "mz") - 0.5) * 1.2 + (0 if f > 0 else math.pi)
                c.drawCircle(mx + math.cos(a) * ph * L * 0.4, my + math.sin(a) * ph * L * 0.3 - ph * 30, L * 0.05 + ph * L * 0.08,
                             fill(with_alpha(rgb("#d8d4cc"), 0.6 * (1 - ph))))
    elif k == "mines":
        s = p.get("size", 110)
        for i, (mx, my) in enumerate(p["pts"]):
            at = p["times"][i] if i < len(p["times"]) else 99
            kk = te - at
            if kk < 0 and p.get("show"):
                c.drawOval(skia.Rect.MakeXYWH(mx - s * 0.35, my - s * 0.08, s * 0.7, s * 0.16), fill(with_alpha(rgb("#3a3a30"), 0.6 * alpha)))
            dirt_burst(c, mx, my, s, kk, seed=i + p.get("seed", 0))
    elif k == "blast":
        at = p.get("delay", 0.0)
        if p.get("concrete"):
            concrete_burst(c, p["x"], p["y"], p.get("size", 140), te - at, seed=p.get("seed", 3))
        else:
            dirt_burst(c, p["x"], p["y"], p.get("size", 140), te - at, seed=p.get("seed", 3), col=p.get("col", "#8a6a42"),
                       flash=p.get("flash", True))
    elif k == "dustbin":
        dur = p.get("dur", 0.6)
        u = clamp(te / dur)
        if u >= 1:
            return
        x = lerp(p["x0"], p["x1"], u)
        y = lerp(p["y0"], p["y1"], u) - math.sin(u * math.pi) * p.get("arc", 160)
        rot = p.get("rot0", 0.0) + te * p.get("spin", 520)
        s = p.get("size", 60)
        for i in range(6):                                 # motion streaks
            uu = clamp(u - (i + 1) * 0.03)
            xx = lerp(p["x0"], p["x1"], uu); yy = lerp(p["y0"], p["y1"], uu) - math.sin(uu * math.pi) * p.get("arc", 160)
            c.drawCircle(xx, yy, s * (0.4 - i * 0.05), fill(with_alpha(rgb("#e8e2d6"), 0.35 * (1 - i / 6))))
        dustbin_bomb(c, x, y, s, rot)
    elif k == "wingbin":                                   # comic sticker: a galvanised dustbin with flapping wings
        dur = p.get("dur", 1.0)
        u = clamp(te / dur)
        x = lerp(p["x0"], p["x1"], u)
        y = lerp(p["y0"], p["y1"], u) + math.sin(te * 9) * 14
        s = p.get("size", 150)
        c.save(); c.translate(x, y); c.rotate(-12 + math.sin(te * 6) * 8)
        flap = math.sin(te * 22)
        for k2 in (-1, 1):
            c.save(); c.translate(k2 * s * 0.42, -s * 0.15); c.rotate(k2 * (25 + 30 * flap)); c.scale(k2, 1)
            wing = smooth_path([(0, 0), (s * 0.35, -s * 0.35), (s * 0.75, -s * 0.42), (s * 0.62, -s * 0.18), (s * 0.7, -s * 0.05),
                                (s * 0.5, s * 0.06), (s * 0.55, s * 0.18), (s * 0.2, s * 0.12)], close=True)
            c.drawPath(wing, fill(rgb("#ffffff"))); c.drawPath(wing, _ol(4))
            c.restore()
        body = path_from([(-s * 0.4, -s * 0.45), (s * 0.4, -s * 0.45), (s * 0.33, s * 0.5), (-s * 0.33, s * 0.5)])
        c.drawPath(body, lin_grad((-s * 0.4, 0), (s * 0.4, 0), [rgb("#8d949b"), rgb("#d7dce0"), rgb("#7b8288")])); c.drawPath(body, _ol(4))
        for j in range(4):
            yy = -s * 0.32 + j * s * 0.24
            c.drawLine(-s * 0.39 + j * 0.02 * s, yy, s * 0.39 - j * 0.02 * s, yy, stroke(with_alpha(INK, 0.45), 4))
        c.drawRRect(rrect(-s * 0.48, -s * 0.58, s * 0.96, s * 0.16, s * 0.06), fill(rgb("#a7aeb4"))); c.drawRRect(rrect(-s * 0.48, -s * 0.58, s * 0.96, s * 0.16, s * 0.06), _ol(4))
        c.drawRRect(rrect(-s * 0.12, -s * 0.68, s * 0.24, s * 0.1, s * 0.04), fill(rgb("#6d747a"))); c.drawRRect(rrect(-s * 0.12, -s * 0.68, s * 0.24, s * 0.1, s * 0.04), _ol(3))
        c.restore()
        for i in range(6):                                 # speed puffs behind
            ph = (t * 3 + i / 6) % 1
            c.drawCircle(x - (p["x1"] - p["x0"]) / abs(p["x1"] - p["x0"] or 1) * (s * 0.6 + ph * s * 1.2), y + (hash01(i, "wb") - 0.5) * s * 0.6,
                         s * 0.08 * (1 - ph) + 4, fill(with_alpha(rgb("#ffffff"), 0.7 * (1 - ph))))
    elif k == "pillbox":
        x, y, sz = p.get("x", 760), p.get("y", GY + 10), p.get("size", 200)
        hit = p.get("hit")
        concrete_bunker(c, x, y, sz, t, alpha, glint=False)
        if hit is not None and te >= hit:
            kk = te - hit
            c.save()
            gap = path_from([(x - 0.4 * sz, y - 0.82 * sz), (x - 0.1 * sz, y - 0.5 * sz), (x + 0.2 * sz, y - 0.62 * sz), (x + 0.5 * sz, y - 0.82 * sz)])
            c.drawPath(gap, fill(with_alpha(rgb("#2a2826"), alpha)))
            for j in range(5):
                a = -0.8 + j * 0.4
                c.drawLine(x, y - 0.55 * sz, x + math.cos(a) * sz * 0.9, y - 0.55 * sz + math.sin(a) * sz * 0.5, stroke(with_alpha(INK, alpha), 4))
            c.restore()
            smoke_column(c, x, y - 0.6 * sz, 700, t, seed=7, col="#5a5652", alpha=0.5 * clamp(kk / 0.6) * alpha)
    elif k == "seawall":
        x, y, w, h = p.get("x", 760), p.get("y", GY + 10), p.get("w", 220), p.get("h", 230)
        body = path_from([(x, y), (x + 20, y - h), (x + w * 0.6, y - h), (x + w, y - h * 0.65), (x + w, y)])
        c.drawPath(body, lin_grad((0, y - h), (0, y), [with_alpha(rgb("#b8b4aa"), alpha), with_alpha(rgb("#8a867c"), alpha)]))
        for j in range(6):
            c.drawLine(x + 6, y - h + 30 + j * 34, x + w, y - h + 30 + j * 34, stroke(with_alpha(rgb("#6f6b62"), 0.35 * alpha), 2))
        c.drawPath(body, _ol(4, alpha))
    elif k == "gap":
        x0, x1, y = p.get("x0", 700), p.get("x1", 1050), p.get("y", GY + 10)
        d = p.get("depth", 220)
        pit = path_from([(x0 - 40, y), (x0 + 30, y + d), (x1 - 30, y + d), (x1 + 40, y)])
        c.drawPath(pit, lin_grad((0, y), (0, y + d), [with_alpha(rgb("#4a3a26"), alpha), with_alpha(rgb("#2a2018"), alpha)]))
        c.drawRect(skia.Rect.MakeLTRB(x0 + 20, y + d * 0.72, x1 - 20, y + d), fill(with_alpha(rgb("#3d6378"), alpha)))
        for i in range(4):
            yy = y + d * 0.75 + i * 12
            c.drawLine(x0 + 30 + math.sin(t + i) * 10, yy, x1 - 40, yy, stroke(with_alpha(rgb("#cfe2ea"), 0.3 * alpha), 3))
        c.drawPath(pit, _ol(3, alpha))
    elif k == "desk":
        desk(c, p.get("x", 540), p.get("y", 1700), p.get("w", 760), t, ch=p.get("churchill", False), papers=p.get("papers", True))
    elif k == "bricks":
        n = p.get("n", 28)
        sw = p.get("sweep")                                # [start, dur, bx0, bx1]: broom edge moving right
        bx = None
        if sw:
            u = clamp((te - sw[0]) / sw[1])
            if u > 0:
                bx = lerp(sw[2], sw[3], ease("io", u))
        lit = p.get("lit", 1.0)
        items = []
        for i in range(n):
            x = lerp(p.get("x0", -100), p.get("x1", 1180), hash01(i, "bx"))
            y = lerp(p.get("y0", 1760), p.get("y1", 2200), hash01(i, "by"))
            rot = (hash01(i, "br") - 0.5) * 80
            if bx is not None and x < bx + 40:
                # pushed ahead of the broom into a growing pile
                x = bx + 40 + 30 * hash01(i, "pile")
                y = lerp(y, 1900 + 120 * hash01(i, "py"), 0.6)
                rot = (hash01(i, "pr") - 0.5) * 50
            items.append((y, x, rot, i))
        for y, x, rot, i in sorted(items):
            col = mix(rgb(BRICK_COLS[i % len(BRICK_COLS)]), rgb("#0c0e14"), 0.55 * (1 - lit))
            toy_brick(c, x, y, p.get("size", 70) * (0.8 + 0.4 * hash01(i, "bs")), "#%02x%02x%02x" % (
                skia.ColorGetR(col), skia.ColorGetG(col), skia.ColorGetB(col)), rot, studs=2 + (i % 3 == 0) * 2)
    elif k == "smoke":
        smoke_column(c, p.get("x", 540), p.get("y", 1600), p.get("h", 900), t, seed=p.get("seed", 0), col=p.get("col", "#5a5652"),
                     alpha=p.get("a", 0.6) * alpha)
    elif k == "torch":                                     # flashlight cone (dark room)
        x, y = p.get("x", 300), p.get("y", 1500)
        ang = math.radians(p.get("ang", 60) + 10 * math.sin(t * 1.3))
        L = p.get("len", 900)
        a1, a2 = ang - 0.32, ang + 0.32
        cone = path_from([(x, y), (x + math.cos(a1) * L, y + math.sin(a1) * L), (x + math.cos(a2) * L, y + math.sin(a2) * L)])
        c.drawPath(cone, _add(rad_grad((x, y), L, [with_alpha(rgb("#fff1c4"), 0.42 * alpha), with_alpha(rgb("#fff1c4"), 0.0)])))
    elif k == "fieldplan":
        fieldplan(c, p, te, t, alpha)
    elif k == "sweepfx":                                   # dust kicked up by a broom at a moving x
        sw = p["sweep"]
        u = clamp((te - sw[0]) / sw[1])
        if 0 < u < 1:
            bx = lerp(sw[2], sw[3], ease("io", u))
            for i in range(10):
                ph = (t * 3 + i / 10) % 1
                c.drawCircle(bx + 50 + ph * 120, p.get("y", 2000) - ph * 80, 10 + ph * 26, fill(with_alpha(rgb("#c7b9a4"), 0.4 * (1 - ph))))


# ---------------------------------------------------------------------- top-down minefield diagram
def _td_tank(c, x, y, s, t, flail=True, spin=1.0):
    """Top-down Sherman Crab pointing up (-y)."""
    c.save(); c.translate(x, y)
    for k in (-1, 1):
        c.drawRRect(rrect(k * s * 0.42 - s * 0.14, -s * 0.6, s * 0.28, s * 1.2, s * 0.08), fill(rgb("#2a2925")))
        for j in range(10):
            yy = -s * 0.6 + ((j * 0.12 * s + t * s * 0.8) % (s * 1.2))
            c.drawLine(k * s * 0.42 - s * 0.14, yy, k * s * 0.42 + s * 0.14, yy, stroke(rgb("#6b6a62"), 3))
        c.drawRRect(rrect(k * s * 0.42 - s * 0.14, -s * 0.6, s * 0.28, s * 1.2, s * 0.08), _ol(2))
    c.drawRRect(rrect(-s * 0.3, -s * 0.62, s * 0.6, s * 1.22, s * 0.1), fill(rgb("#5f6639"))); c.drawRRect(rrect(-s * 0.3, -s * 0.62, s * 0.6, s * 1.22, s * 0.1), _ol(3))
    c.drawCircle(0, s * 0.05, s * 0.26, fill(rgb("#7f8752"))); c.drawCircle(0, s * 0.05, s * 0.26, _ol(3))
    c.drawLine(0, s * 0.05, 0, -s * 0.75, stroke(rgb("#3a3d2c"), s * 0.07))
    if flail:
        for k in (-1, 1):
            c.drawLine(k * s * 0.36, -s * 0.5, k * s * 0.5, -s * 1.0, stroke(rgb("#3f4427"), s * 0.07))
        c.drawRRect(rrect(-s * 0.62, -s * 1.06, s * 1.24, s * 0.12, s * 0.06), fill(rgb("#6f7457"))); c.drawRRect(rrect(-s * 0.62, -s * 1.06, s * 1.24, s * 0.12, s * 0.06), _ol(2))
        for i in range(14):
            xx = -s * 0.58 + i * s * 0.089
            ln = s * (0.16 + 0.1 * abs(math.sin(t * 22 * spin + i)))
            c.drawLine(xx, -s * 1.0, xx + math.sin(t * 30 + i) * s * 0.03, -s * 1.0 - ln, stroke(rgb("#2b2b2b"), 4))
    c.restore()


def fieldplan(c, p, te, t, alpha):
    """Top-down minefield on sand (scene coords, Paper scene). Mines are buried (invisible) until an x-ray lens passes,
    then the Crab drives up the lane, its flail band turning the sand over and setting the mines off."""
    x0, y0, x1, y1 = p.get("rect", (140, 380, 940, 1500))
    c.drawRRect(rrect(x0 - 10, y0 - 10, x1 - x0 + 20, y1 - y0 + 20, 26), fill(with_alpha(rgb("#ffffff"), 0.9 * alpha)))
    c.drawRRect(rrect(x0, y0, x1 - x0, y1 - y0, 20), lin_grad((x0, y0), (x1, y1), [with_alpha(rgb("#e3cc9c"), alpha), with_alpha(rgb("#cfb27e"), alpha)]))
    c.save(); c.clipRect(skia.Rect.MakeLTRB(x0, y0, x1, y1))
    for i in range(160):                                  # sand grain speckle
        gx, gy = lerp(x0, x1, hash01(i, "gx")), lerp(y0, y1, hash01(i, "gy"))
        c.drawCircle(gx, gy, 2 + 2 * hash01(i, "gr"), fill(with_alpha(rgb("#b39462"), 0.5 * alpha)))
    mines = p.get("mines", [(330, 1180), (560, 1010), (720, 1290), (420, 820), (640, 640), (300, 560), (800, 900)])
    lane = p.get("lane", (360, 720))                      # x band swept by the flail
    ct0, cdur = p.get("crab", (2.6, 3.2))
    cy = lerp(y1 + 120, y0 - 40, clamp((te - ct0) / cdur)) if te >= ct0 else y1 + 200
    front = cy - 1.0 * p.get("tank_s", 210)
    # swept band (turned sand, raked lines)
    if te >= ct0:
        top = max(y0, front)
        c.drawRect(skia.Rect.MakeLTRB(lane[0], top, lane[1], y1), fill(with_alpha(rgb("#bf9c66"), 0.95 * alpha)))
        for j in range(int((y1 - top) / 18)):
            yy = y1 - j * 18
            c.drawLine(lane[0], yy, lane[1], yy, stroke(with_alpha(rgb("#8f6f40"), 0.5 * alpha), 3))
        gl = clamp((te - ct0 - cdur * 0.5) / 0.6) * p.get("glow", 1.0)
        if gl > 0:
            c.drawRect(skia.Rect.MakeLTRB(lane[0], top, lane[1], y1), stroke(with_alpha(rgb("#FFD45A"), gl * alpha), 8))
    # x-ray lens reveal
    xr = p.get("xray")                                     # [at, dur, x, y, r]
    for i, (mx, my) in enumerate(mines):
        inlane = lane[0] - 30 <= mx <= lane[1] + 30
        hit = te >= ct0 and front <= my and inlane
        reveal = 0.0
        if xr:
            u = clamp((te - xr[0]) / xr[1])
            lx, ly = xr[2], xr[3]
            if u > 0 and math.hypot(mx - lx, my - ly) < xr[4] * ease("out", u):
                reveal = 1.0
            if p.get("keep_revealed") and te > xr[0] + xr[1]:
                reveal = 1.0
        if hit:
            # time since the flail front passed this mine
            tpass = ct0 + cdur * clamp((y1 + 120 - (my + p.get("tank_s", 210))) / (y1 + 120 - (y0 - 40)))
            dirt_burst(c, mx, my, 90, te - tpass, seed=i, col="#8a6a42")
        elif reveal > 0:
            c.drawCircle(mx, my, 34, fill(with_alpha(rgb("#3a3f2e"), alpha))); c.drawCircle(mx, my, 34, stroke(with_alpha(rgb("#d7263d"), alpha), 6))
            c.drawCircle(mx, my, 10, fill(with_alpha(rgb("#9aa08a"), alpha)))
        else:
            c.drawOval(skia.Rect.MakeXYWH(mx - 30, my - 10, 60, 20), fill(with_alpha(rgb("#c6a874"), 0.5 * alpha)))
    c.restore()
    if xr:
        u = clamp((te - xr[0]) / xr[1])
        fade = clamp((xr[0] + xr[1] + p.get("xray_hold", 1.2) - te) / 0.3)
        if u > 0 and fade > 0:
            r = xr[4] * ease("out", u)
            c.drawCircle(xr[2], xr[3], r, stroke(with_alpha(rgb("#7fd3ff"), 0.9 * fade * alpha), 8))
            c.drawCircle(xr[2], xr[3], r, fill(with_alpha(rgb("#7fd3ff"), 0.12 * fade * alpha)))
    if te >= ct0 and cy < y1 + 400:
        _td_tank(c, (lane[0] + lane[1]) / 2, cy, p.get("tank_s", 210), t)
    c.drawRRect(rrect(x0, y0, x1 - x0, y1 - y0, 20), stroke(with_alpha(INK, alpha), 5))


# ====================================================================== HUD props
from . import hud as _hud


def _rank_hud(c, pr, t, p):
    """Rank card: MAJOR-GENERAL insignia (crossed sword and baton under a pip), then at `swap` it drops away and a
    single LANCE CORPORAL chevron stamps in. Generic shapes, no badge artwork."""
    a_in = 1.0 if pr["instant"] else clamp((t - pr["t0"]) / 0.25)
    a_out = clamp((pr["t1"] - t) / 0.25)
    if a_out <= 0:
        return
    te = t - pr["t0"]
    x, y = p.get("x", 540), p.get("y", 420)
    sw = p.get("swap", 99)
    us = clamp((te - sw) / 0.35)
    c.save(); c.translate(x, y); sc = ease_out_back(a_in, 2.0); c.scale(sc, sc)
    c.saveLayerAlpha(None, int(255 * a_out))
    w, h = 520, 300
    sh = fill(with_alpha(rgb("#000000"), 0.4)); blur(sh, 12)
    c.drawRRect(rrect(-w / 2 + 6, -h / 2 + 12, w, h, 28), sh)
    c.drawRRect(rrect(-w / 2, -h / 2, w, h, 28), fill(rgb("#0F1B2D"))); c.drawRRect(rrect(-w / 2, -h / 2, w, h, 28), stroke(rgb("#FFD45A"), 5))
    if us < 1:                                             # general's insignia falling away
        c.save(); c.translate(0, -30 + us * us * 420); c.rotate(us * 40)
        c.saveLayerAlpha(None, int(255 * (1 - us)))
        c.drawLine(-80, 50, 80, -50, stroke(rgb("#e9e4d4"), 16)); c.drawLine(-80, 50, 80, -50, stroke(INK, 3))
        c.drawLine(80, 50, -80, -50, stroke(rgb("#c9a548"), 22)); c.drawLine(80, 50, -80, -50, stroke(INK, 3))
        star = path_from([(math.cos(-math.pi / 2 + i * math.pi / 4) * (40 if i % 2 == 0 else 18),
                           -100 + math.sin(-math.pi / 2 + i * math.pi / 4) * (40 if i % 2 == 0 else 18)) for i in range(8)])
        c.drawPath(star, fill(rgb("#FFD45A"))); c.drawPath(star, _ol(3))
        c.restore(); c.restore()
        draw_text(c, "MAJOR-GENERAL", 0, h / 2 - 36, "cap", 52, with_alpha(rgb("#ffffff"), 1 - us), "center", spacing=2)
    if te >= sw:                                           # one chevron stamps in
        uc = clamp((te - sw - 0.1) / 0.25)
        s2 = 1.8 - 0.8 * ease_out_back(uc, 2.4)
        c.save(); c.translate(0, -30); c.scale(s2, s2)
        c.saveLayerAlpha(None, int(255 * uc))
        chev = path_from([(-120, -10), (0, 60), (120, -10), (120, 30), (0, 100), (-120, 30)])
        c.drawPath(chev, lin_grad((0, -10), (0, 100), [rgb("#f2e6c2"), rgb("#c9b27a")])); c.drawPath(chev, stroke(INK, 5))
        c.restore(); c.restore()
        draw_text(c, "LANCE CORPORAL", 0, h / 2 - 36, "cap", 52, with_alpha(rgb("#FFD45A"), uc), "center", spacing=2)
    c.restore(); c.restore()


def _binoc_hud(c, pr, t, p):
    a_in = 1.0 if pr["instant"] else clamp((t - pr["t0"]) / 0.18)
    a_out = clamp((pr["t1"] - t) / 0.18)
    a = min(a_in, a_out)
    if a <= 0:
        return
    ox = math.sin(t * 1.7) * 14 + p.get("pan", 0.0)
    oy = math.sin(t * 2.3) * 9
    r = p.get("r", 420)
    cy = p.get("y", 900) + oy
    holes = skia.Path()
    holes.addCircle(540 - r * 0.62 + ox, cy, r)
    holes.addCircle(540 + r * 0.62 + ox, cy, r)
    holes.setFillType(skia.PathFillType.kWinding)
    full = skia.Path(); full.addRect(skia.Rect.MakeLTRB(-80, -80, W + 80, H + 80))
    mask = skia.Op(full, holes, skia.PathOp.kDifference_PathOp)
    c.drawPath(mask, fill(with_alpha(rgb("#050607"), a)))
    # soft inner edge
    for k in range(6):
        c.drawPath(holes, stroke(with_alpha(rgb("#000000"), 0.12 * a), 30 + k * 18))
    tick = stroke(with_alpha(rgb("#e8e8e8"), 0.55 * a), 3)
    cx = 540 + ox
    c.drawLine(cx - 220, cy, cx + 220, cy, tick)
    for i in range(-5, 6):
        c.drawLine(cx + i * 40, cy - (14 if i % 5 else 26), cx + i * 40, cy + (14 if i % 5 else 26), tick)


_hud.HUD_PROPS["rank"] = _rank_hud
_hud.HUD_PROPS["binoc"] = _binoc_hud


# ====================================================================== map overlays
from . import mapfx as _mapfx


def ov_tankrun(mv, c, pr, t, cam, p):
    """Top-down tank icons driving along a lon/lat path: n icons, spaced; optional flail (Crab) on the leader."""
    a_in, a_out = _mapfx._fade(pr, t, 0.2, 0.3)
    if a_out <= 0:
        return
    P = mv._line_pts(cam, p["pts"])
    u = 1.0 if pr["instant"] else clamp((t - pr["t0"] - p.get("delay", 0.0)) / p.get("travel", 2.0))
    s = p.get("size", 34)
    n = p.get("n", 1)
    gap = p.get("gap", 0.08)
    col = p.get("trail")
    if col:
        pts, pe, ang = mv._partial(P, ease("io", u))
        c.drawPath(path_from(pts, close=False), stroke(with_alpha(rgb(col), 0.7 * a_out), s * 0.5))
    for k in range(n):
        uk = ease("io", u) - k * gap
        if uk < 0:
            continue
        _, pk, ak = mv._partial(P, uk)
        c.save(); c.translate(pk[0], pk[1]); c.rotate(math.degrees(ak) + 90)
        c.saveLayerAlpha(None, int(255 * a_out))
        _td_tank(c, 0, 0, s, t + k, flail=(k == 0 and p.get("flail", False)))
        c.restore(); c.restore()


def ov_atlantic(mv, c, pr, t, cam, p):
    """A coast-defence line: thick concrete-grey band drawn along lon/lat points, with bunker blocks popping in."""
    a_in, a_out = _mapfx._fade(pr, t, 0.2, 0.3)
    if a_out <= 0:
        return
    P = mv._line_pts(cam, p["pts"])
    u = 1.0 if pr["instant"] else clamp((t - pr["t0"]) / p.get("draw", 1.2))
    pts, pe, ang = mv._partial(P, ease("io", u))
    w = p.get("width", 16)
    c.drawPath(path_from(pts, close=False), stroke(with_alpha(INK, 0.6 * a_out), w + 8))
    c.drawPath(path_from(pts, close=False), stroke(with_alpha(rgb("#b9b5aa"), a_out), w))
    n = p.get("n", 9)
    for i in range(n):
        f = (i + 0.5) / n
        if f > ease("io", u):
            continue
        _, q, a = mv._partial(P, f)
        pop = ease_out_back(clamp((t - pr["t0"] - f * p.get("draw", 1.2)) / 0.25), 2.4)
        bs = p.get("bunker", 26) * pop
        c.save(); c.translate(q[0], q[1]); c.rotate(math.degrees(a))
        c.drawRRect(rrect(-bs, -bs * 0.7, bs * 2, bs * 1.4, bs * 0.3), fill(with_alpha(rgb("#9d998e"), a_out)))
        c.drawRRect(rrect(-bs, -bs * 0.7, bs * 2, bs * 1.4, bs * 0.3), stroke(with_alpha(INK, a_out), 3))
        c.drawRect(skia.Rect.MakeLTRB(-bs * 0.6, -bs * 0.15, bs * 0.6, bs * 0.15), fill(with_alpha(rgb("#121212"), a_out)))
        c.restore()


_mapfx.ov_tankrun = ov_tankrun
_mapfx.ov_atlantic = ov_atlantic
