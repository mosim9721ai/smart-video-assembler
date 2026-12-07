"""Stylised but recognisable WW2 and modern armour, side view, drawn procedurally (no insignia or lettering).

All tanks are drawn in local units: hull length ~600, ground contact at y = 0, facing +x.
draw_tank(c, kind, x, y, L, t, facing=1, **opts) scales them to length L px at (x, y).

Kinds:
  sherman  : M4 Sherman (rounded cast turret, sloped glacis, 75 mm gun)
  dd       : Sherman DD "swimming tank": raised canvas flotation screen, twin propellers (opts: screen 0..1, prop)
  crab     : Sherman Crab flail: arms, rotating drum, whipping chains (opts: spin 0..1)
  churchill: Churchill infantry tank (long box hull, tracks over the top, many small bogies)
  avre     : Churchill AVRE with the short fat Petard spigot mortar (opts: recoil 0..1)
  bobbin   : AVRE carpet-layer: big bobbin on arms over the bow (opts: unroll 0..1 shrinks the roll)
  sbg      : AVRE with a Small Box Girder bridge on the bow (opts: drop 0..1: carried up -> laid forward)
  fascine  : AVRE carrying a bundle of logs on the bow (opts: drop 0..1)
  titan    : modern armoured bridge-layer (opts: drop 0..1)
  trojan   : modern armoured engineer vehicle with a full-width mine plough
"""
import math
import skia
from .draw import (fill, stroke, rgb, with_alpha, clamp, lerp, ease, lin_grad, rad_grad, path_from, smooth_path,
                   mix, hash01, blur)

INK = rgb("#15140f")
OLIVE = rgb("#5f6639")
OLIVE_L = rgb("#7f8752")
OLIVE_D = rgb("#3f4427")
CHURCH = rgb("#59603a")
MODERN = rgb("#6c7150")
TRACK = rgb("#2a2925")
STEEL = rgb("#3a3b3e")
CANVAS = rgb("#b9ab7c")


def _ol(w=5):
    return stroke(INK, w)


def _shade(p, col, y0, y1, light=0.18, dark=0.32):
    return lin_grad((0, y0), (0, y1), [mix(col, rgb("#ffffff"), light), col, mix(col, rgb("#000000"), dark)])


def _wheel(c, x, y, r, t, speed, col=None, spokes=5):
    col = col or rgb("#4a4c45")
    c.drawCircle(x, y, r, fill(col)); c.drawCircle(x, y, r, _ol(4))
    c.drawCircle(x, y, r * 0.45, fill(mix(col, rgb("#000000"), 0.35))); c.drawCircle(x, y, r * 0.45, _ol(2.5))
    rot = -t * speed / max(r, 1)
    for i in range(spokes):
        a = rot + i / spokes * math.tau
        c.drawCircle(x + math.cos(a) * r * 0.72, y + math.sin(a) * r * 0.72, r * 0.09, fill(INK))


def _track_loop(c, x0, x1, y0, y1, rad, t, speed, col=TRACK):
    rr = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x0, y0, x1, y1), rad, rad)
    c.drawRRect(rr, fill(col)); c.drawRRect(rr, _ol(5))
    # moving track links (dashes along the loop)
    p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x0 + 7, y0 + 7, x1 - 7, y1 - 7), rad - 7, rad - 7))
    pa = stroke(rgb("#6b6a62"), 9, cap="butt")
    pa.setPathEffect(skia.DashPathEffect.Make([10, 14], (-t * speed) % 24))
    c.drawPath(p, pa)


def _gun(c, x0, y, x1, r):
    c.drawRect(skia.Rect.MakeLTRB(x0, y - r, x1, y + r), lin_grad((0, y - r), (0, y + r), [rgb("#5a5e48"), rgb("#33362a")]))
    c.drawRect(skia.Rect.MakeLTRB(x0, y - r, x1, y + r), _ol(4))
    c.drawRect(skia.Rect.MakeLTRB(x1 - 14, y - r - 3, x1, y + r + 3), fill(rgb("#2c2e24")))


def _hatch(c, x, y, w=60):
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - w / 2, y - 14, w, 16), 6, 6), fill(mix(OLIVE, rgb("#000000"), 0.2)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - w / 2, y - 14, w, 16), 6, 6), _ol(3))


# ------------------------------------------------------------------ Sherman family
def _sherman_hull(c, t, speed, col=OLIVE, turret=True):
    _track_loop(c, -292, 292, -128, 0, 62, t, speed)
    for i, wx in enumerate((-205, -140, -40, 25, 125, 190)):
        _wheel(c, wx, -44, 36, t, speed)
    _wheel(c, 252, -82, 38, t, speed, spokes=8)      # drive sprocket (front)
    _wheel(c, -262, -66, 30, t, speed)               # idler (rear)
    for bx in (-172, 8, 158):                         # bogie brackets
        c.drawRect(skia.Rect.MakeLTRB(bx - 28, -98, bx + 28, -70), fill(mix(col, rgb("#000000"), 0.25)))
        c.drawRect(skia.Rect.MakeLTRB(bx - 28, -98, bx + 28, -70), _ol(3))
    hull = path_from([(-292, -122), (-300, -205), (-262, -232), (150, -232), (300, -148), (300, -122)])
    c.drawPath(hull, _shade(hull, col, -232, -122)); c.drawPath(hull, _ol(5))
    c.drawLine(-270, -205, 160, -205, stroke(with_alpha(INK, 0.35), 3))
    for i in range(9):
        c.drawCircle(-250 + i * 48, -214, 3.5, fill(with_alpha(INK, 0.5)))
    c.drawCircle(285, -160, 11, fill(rgb("#d9d2b0"))); c.drawCircle(285, -160, 11, _ol(3))     # headlight
    if turret:
        tur = smooth_path([(-170, -230), (-160, -300), (-100, -342), (60, -342), (128, -306), (140, -230)])
        c.drawPath(tur, _shade(tur, col, -342, -230, 0.24, 0.3)); c.drawPath(tur, _ol(5))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(120, -312, 168, -258), 10, 10), fill(mix(col, rgb("#000000"), 0.2)))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(120, -312, 168, -258), 10, 10), _ol(4))
        _gun(c, 164, -285, 410, 11)
        _hatch(c, -60, -342)


def _propeller(c, x, y, r, t):
    c.drawLine(x + 30, y, x, y, stroke(STEEL, 10))
    for i in range(3):
        a = t * 30 + i / 3 * math.tau
        c.drawLine(x, y, x, y + math.sin(a) * r, stroke(rgb("#8a8476"), 12))
    c.drawCircle(x, y, 8, fill(INK))


def _dd(c, t, speed, screen=1.0, prop=True):
    _sherman_hull(c, t, speed)
    if prop:
        for dy in (-40, -70):
            _propeller(c, -318, dy, 26, t)
    if screen <= 0:
        return
    top = lerp(-150, -318, ease("out", screen))       # canvas rises around the hull; the turret top peeks over
    scr = path_from([(-312, -118), (-322, top + 10), (-300, top), (300, top), (330, top + 16), (318, -118)])
    c.drawPath(scr, lin_grad((0, top), (0, -118), [mix(CANVAS, rgb("#ffffff"), 0.2), CANVAS, mix(CANVAS, rgb("#000000"), 0.25)]))
    for i in range(9):                                 # struts
        xx = -280 + i * 70
        c.drawLine(xx, top + 6, xx + 6, -122, stroke(with_alpha(rgb("#6d6141"), 0.75), 5))
    for j in (0.33, 0.66):                             # rubber hoops
        yy = lerp(top, -118, j)
        c.drawLine(-318, yy, 322, yy, stroke(with_alpha(rgb("#55492f"), 0.7), 4))
    c.drawLine(-300, top + 4, 300, top + 4, stroke(rgb("#6a5d3a"), 8))
    c.drawPath(scr, _ol(5))


def _crab(c, t, speed, spin=1.0):
    # arms and drum ahead of the hull, chains whipping round it
    dx, dy = 520, -110
    for side in (0, 1):
        c.drawLine(230, -180 + side * 10, dx, dy, stroke(OLIVE_D, 20))
        c.drawLine(230, -180 + side * 10, dx, dy, _ol(3))
    _sherman_hull(c, t, speed)
    rot = t * 16 * spin
    n = 12
    for i in range(n):
        a = rot + i / n * math.tau
        L = 108 + 8 * math.sin(t * 9 + i)
        ex, ey = dx + math.cos(a) * L, dy + math.sin(a) * L
        mx, my = dx + math.cos(a - 0.35 * spin) * L * 0.55, dy + math.sin(a - 0.35 * spin) * L * 0.55
        p = skia.Path(); p.moveTo(dx, dy); p.quadTo(mx, my, ex, ey)
        c.drawPath(p, stroke(rgb("#2b2b2b"), 6))
        c.drawCircle(ex, ey, 9, fill(rgb("#3d3d3d"))); c.drawCircle(ex, ey, 9, _ol(2.5))
    if spin > 0.3:                                     # motion blur ring
        c.drawCircle(dx, dy, 104, stroke(with_alpha(rgb("#333333"), 0.22 * spin), 26))
    c.drawCircle(dx, dy, 34, lin_grad((dx, dy - 34), (dx, dy + 34), [rgb("#6f7457"), rgb("#373a2a")]))
    c.drawCircle(dx, dy, 34, _ol(4))
    for i in range(4):
        a = rot * 0.5 + i / 4 * math.tau
        c.drawLine(dx, dy, dx + math.cos(a) * 26, dy + math.sin(a) * 26, stroke(INK, 3))


# ------------------------------------------------------------------ Churchill family
def _churchill_hull(c, t, speed, col=CHURCH, turret=True, petard=False, recoil=0.0):
    # tall track loop running over the top of the hull, many small bogies
    _track_loop(c, -318, 318, -232, 0, 46, t, speed)
    pan = skia.Rect.MakeLTRB(-276, -202, 276, -64)                 # pannier between the runs
    c.drawRect(pan, _shade(None, col, -202, -64)); c.drawRect(pan, _ol(4))
    for i in range(5):                                             # mud chutes
        c.drawRect(skia.Rect.MakeXYWH(-236 + i * 104, -112, 54, 34), fill(mix(col, rgb("#000000"), 0.45)))
        c.drawRect(skia.Rect.MakeXYWH(-236 + i * 104, -112, 54, 34), _ol(3))
    for i in range(11):
        _wheel(c, -250 + i * 50, -26, 20, t, speed, spokes=3)
    _wheel(c, 292, -190, 30, t, speed, spokes=8)
    _wheel(c, -292, -190, 28, t, speed)
    top = path_from([(-262, -232), (-250, -262), (250, -262), (296, -232)])
    c.drawPath(top, fill(mix(col, rgb("#ffffff"), 0.08))); c.drawPath(top, _ol(4))
    if turret:
        tur = path_from([(-150, -258), (-138, -352), (96, -352), (128, -258)])
        c.drawPath(tur, _shade(tur, col, -352, -258, 0.22, 0.3)); c.drawPath(tur, _ol(5))
        c.drawLine(-140, -330, 104, -330, stroke(with_alpha(INK, 0.3), 3))
        _hatch(c, -40, -352, 70)
        if petard:                                                 # short, fat spigot mortar
            rx = -26 * recoil
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(112 + rx, -330, 226 + rx, -276), 14, 14),
                        lin_grad((0, -330), (0, -276), [rgb("#646851"), rgb("#33362a")]))
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(112 + rx, -330, 226 + rx, -276), 14, 14), _ol(4))
            c.drawOval(skia.Rect.MakeLTRB(214 + rx, -336, 244 + rx, -270), fill(rgb("#24261d"))); c.drawOval(skia.Rect.MakeLTRB(214 + rx, -336, 244 + rx, -270), _ol(3))
        else:
            _gun(c, 126, -306, 330, 10)


def _bobbin(c, t, speed, unroll=0.0):
    _churchill_hull(c, t, speed, petard=True)
    for side in (0, 1):
        c.drawLine(180, -250 + side * 12, 430, -300, stroke(mix(CHURCH, rgb("#000000"), 0.25), 16))
        c.drawLine(180, -250 + side * 12, 430, -300, _ol(3))
    R = lerp(92, 42, clamp(unroll))
    cx, cy = 430, -300
    # carpet running from the roll down to the ground ahead of the tracks
    mat = path_from([(cx + R * 0.2, cy + R * 0.95), (cx + 40, cy + R), (360, 0), (300, 0)])
    c.drawPath(mat, fill(rgb("#b7a46e"))); c.drawPath(mat, _ol(3))
    c.drawCircle(cx, cy, R, lin_grad((cx, cy - R), (cx, cy + R), [rgb("#d8c793"), rgb("#9c8a55")]))
    c.drawCircle(cx, cy, R, _ol(4))
    rot = -t * speed / max(R, 1)
    for k in range(3):
        c.drawCircle(cx, cy, R * (0.35 + 0.22 * k), stroke(with_alpha(rgb("#7a6a3f"), 0.6), 2.5))
    c.drawCircle(cx, cy, 16, fill(STEEL)); c.drawLine(cx, cy, cx + math.cos(rot) * 14, cy + math.sin(rot) * 14, stroke(rgb("#cfcfcf"), 3))


def _girder(c, length, h=44):
    c.drawRect(skia.Rect.MakeLTRB(0, -h / 2, length, h / 2), lin_grad((0, -h / 2), (0, h / 2), [rgb("#8b8f74"), rgb("#55583f")]))
    c.drawRect(skia.Rect.MakeLTRB(0, -h / 2, length, h / 2), _ol(4))
    n = int(length / 40)
    for i in range(n):
        x = i * length / n
        c.drawLine(x, -h / 2, x + length / n, h / 2, stroke(with_alpha(INK, 0.55), 3))
        c.drawLine(x + length / n, -h / 2, x, h / 2, stroke(with_alpha(INK, 0.35), 2))


def _sbg(c, t, speed, drop=0.0):
    _churchill_hull(c, t, speed, petard=True)
    ang = lerp(-68, 8, ease("inq", clamp(drop)))                    # pivot at the bow
    c.save(); c.translate(300, -250); c.rotate(ang)
    _girder(c, 470)
    c.restore()
    c.drawLine(140, -352, 300 + math.cos(math.radians(ang)) * 300, -250 + math.sin(math.radians(ang)) * 300,
               stroke(with_alpha(INK, 0.8), 3))                    # hoist cable


def _fascine(c, t, speed, drop=0.0):
    _churchill_hull(c, t, speed, petard=True)
    u = ease("inq", clamp(drop))
    cx, cy = lerp(300, 470, u), lerp(-340, -95, u)
    R = 95
    c.drawCircle(cx, cy, R, fill(rgb("#7a5a33"))); c.drawCircle(cx, cy, R, _ol(4))
    for i in range(19):
        a = i * 2.4
        rr = R * math.sqrt((i + 0.5) / 19) * 0.9
        c.drawCircle(cx + math.cos(a) * rr, cy + math.sin(a) * rr, 13, fill(rgb("#a47b48")))
        c.drawCircle(cx + math.cos(a) * rr, cy + math.sin(a) * rr, 13, stroke(rgb("#5a3f20"), 2))


# ------------------------------------------------------------------ modern
def _modern_hull(c, t, speed, col=MODERN):
    _track_loop(c, -330, 300, -120, 0, 54, t, speed, col=rgb("#262624"))
    for i in range(6):
        _wheel(c, -250 + i * 92, -46, 40, t, speed, col=rgb("#3e403a"))
    skirt = path_from([(-330, -150), (300, -150), (318, -92), (-330, -92)])
    c.drawPath(skirt, _shade(skirt, col, -150, -92)); c.drawPath(skirt, _ol(4))
    hull = path_from([(-336, -150), (-336, -232), (160, -240), (330, -178), (318, -150)])
    c.drawPath(hull, _shade(hull, col, -240, -150, 0.22, 0.28)); c.drawPath(hull, _ol(5))
    for i in range(7):                                              # camo blotches
        bx = -300 + hash01(i, "cx") * 560
        by = -230 + hash01(i, "cy") * 60
        c.drawOval(skia.Rect.MakeXYWH(bx, by, 70 + 50 * hash01(i, "cw"), 26), fill(with_alpha(rgb("#3f4430"), 0.55)))


def _titan(c, t, speed, drop=0.0):
    _modern_hull(c, t, speed)
    u = ease("io", clamp(drop))
    # two-part bridge: rides flat on top, swings forward and down across the gap
    c.save(); c.translate(240, -270)
    c.rotate(lerp(180, 388, u))                                     # up and over the cab, then forward-down
    _girder(c, 520, 50)
    c.restore()
    c.drawRect(skia.Rect.MakeLTRB(150, -300, 260, -240), fill(mix(MODERN, rgb("#000000"), 0.2))); c.drawRect(skia.Rect.MakeLTRB(150, -300, 260, -240), _ol(4))


def _trojan(c, t, speed):
    _modern_hull(c, t, speed)
    plough = path_from([(310, -150), (420, -150), (470, -10), (330, 0)])
    c.drawPath(plough, lin_grad((0, -150), (0, 0), [rgb("#7a7d6a"), rgb("#3a3c31")])); c.drawPath(plough, _ol(4))
    for i in range(5):
        c.drawLine(350 + i * 22, -140, 380 + i * 22, -6, stroke(with_alpha(INK, 0.5), 3))
    c.drawLine(180, -240, 310, -150, stroke(STEEL, 14)); c.drawLine(180, -240, 310, -150, _ol(3))
    tur = path_from([(-120, -236), (-100, -300), (120, -300), (150, -240)])
    c.drawPath(tur, _shade(tur, MODERN, -300, -236)); c.drawPath(tur, _ol(4))
    # excavator arm folded on top
    c.drawLine(-60, -300, 120, -380, stroke(rgb("#4a4d3a"), 22)); c.drawLine(120, -380, 230, -330, stroke(rgb("#4a4d3a"), 18))
    c.drawLine(-60, -300, 120, -380, _ol(3)); c.drawLine(120, -380, 230, -330, _ol(3))


# ------------------------------------------------------------------ public
def draw_tank(c, kind, x, y, L, t, facing=1, alpha=1.0, speed=0.0, bob=0.0, **o):
    """speed: track speed in local units/s (0 = parked). bob: vertical wobble amplitude (px) for engines idling or
    floating."""
    s = L / 600.0
    c.save()
    c.translate(x, y + math.sin(t * 7.0) * bob)
    c.scale(s * facing, s)
    if alpha < 1.0:
        c.saveLayerAlpha(None, int(255 * clamp(alpha)))
    sh = fill(with_alpha(rgb("#000000"), 0.28)); blur(sh, 10)
    if not o.get("floating"):
        c.drawOval(skia.Rect.MakeLTRB(-330, -18, 340, 22), sh)
    if kind == "sherman":
        _sherman_hull(c, t, speed)
    elif kind == "dd":
        _dd(c, t, speed, o.get("screen", 1.0), o.get("prop", True))
    elif kind == "crab":
        _crab(c, t, speed, o.get("spin", 1.0))
    elif kind == "churchill":
        _churchill_hull(c, t, speed)
    elif kind == "avre":
        _churchill_hull(c, t, speed, petard=True, recoil=o.get("recoil", 0.0))
    elif kind == "bobbin":
        _bobbin(c, t, speed, o.get("unroll", 0.0))
    elif kind == "sbg":
        _sbg(c, t, speed, o.get("drop", 0.0))
    elif kind == "fascine":
        _fascine(c, t, speed, o.get("drop", 0.0))
    elif kind == "titan":
        _titan(c, t, speed, o.get("drop", 0.0))
    elif kind == "trojan":
        _trojan(c, t, speed)
    else:
        raise KeyError(f"unknown tank {kind}")
    if o.get("exhaust", True) and speed:
        for i in range(5):
            ph = (t * 1.3 + i / 5) % 1
            c.drawCircle(-330 - ph * 160, -180 - ph * 120, 18 + 40 * ph, fill(with_alpha(rgb("#bdbab2"), 0.35 * (1 - ph))))
    if alpha < 1.0:
        c.restore()
    c.restore()


def muzzle_tip(kind, x, y, L, facing=1):
    """World position of the Petard / gun muzzle, for flashes and projectiles."""
    s = L / 600.0
    lx, ly = {"avre": (240, -303), "bobbin": (240, -303), "sbg": (240, -303), "fascine": (240, -303),
              "sherman": (410, -285), "dd": (410, -285), "crab": (410, -285), "churchill": (330, -306)}.get(kind, (300, -300))
    return x + lx * s * facing, y + ly * s


def flail_point(x, y, L, facing=1):
    s = L / 600.0
    return x + 520 * s * facing, y - 10 * s
