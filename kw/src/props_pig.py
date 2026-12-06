"""The Pig War (1859): ground scenes and props, all procedural (generic period silhouettes, no lettering or insignia
beyond the period flags).

Scenes (ground y≈1640 unless noted):
  farm    : Cutlar's farm on San Juan Island: Olympic Mountains across the strait, golden prairie, Douglas firs,
            log cabin, rail fence, a potato patch in the foreground. P: dug (bool: uprooted potatoes near dig_x)
  camp    : Pickett's camp on the ridge above Griffin Bay: Mount Baker, the bay with British frigates (P ships 0..5,
            guns: gun ports open and run out), wedge tents, field guns, a flagpole (P flag_u 0..1), poster (bool)
  deck    : quarterdeck of a Royal Navy steam frigate, 1859 (BASE y 1200, deck y≈1420): mast, rigging, black
            muzzle-loading guns at the bulwark, ship's wheel; P island (San Juan Island and the US camp far off)
  ecamp   : English Camp today: Garrison Bay, white barracks and blockhouse, a big maple, a flagpole (P flag_u)
  versus  : argument stage (from Dogger Bank): P left/right colours, banner, papers, table
Props (scene coords): pig (root / ko / angel), tag (swinging price tag), muzzle (shot flash + smoke),
  scroll (unrolling arbitration award, HUD), dollars (falling notes), crossout.
"""
import math
import skia
from .draw import (W, H, fill, stroke, rgb, with_alpha, clamp, lerp, ease, smooth, ease_out_back, lin_grad, rad_grad,
                   rrect, blur, draw_text, text_width, path_from, smooth_path, hash01, mix, noise1)
from .scenery import layer, sky, clouds, sea, gulls, ridge, grass, ground_band
from .props_honey import log_cabin, rail_fence, campfire
from .props_dogger import Versus, Scene
from .mapfx import draw_flag, waving_flag

INK = rgb("#16141a")
FIR = ["#1f4a32", "#265a3a", "#1a3f2c"]


# ====================================================================== nature
def fir(c, x, y, h, t, seed=0, col=None, sway=1.0, alpha=1.0):
    """Douglas fir: tiered drooping boughs on a straight trunk. (x, y) = trunk base."""
    base = rgb(col or FIR[int(hash01(seed, "fc") * len(FIR))])
    c.drawRect(skia.Rect.MakeLTRB(x - h * 0.025, y - h * 0.25, x + h * 0.025, y), fill(with_alpha(rgb("#4a3020"), alpha)))
    tiers = 7
    sw = math.sin(t * 1.1 + hash01(seed, "ph") * 6.28) * 4 * sway
    for i in range(tiers):
        u = i / (tiers - 1)                      # 0 = bottom tier
        ty = y - h * (0.16 + 0.80 * u)
        half = h * (0.30 - 0.24 * u) * (0.9 + 0.2 * hash01(seed, i))
        th = h * 0.22
        dx = sw * u
        p = skia.Path()
        p.moveTo(x + dx, ty - th)
        p.quadTo(x + dx + half * 0.55, ty - th * 0.35, x + dx + half, ty + th * 0.12)
        p.quadTo(x + dx + half * 0.5, ty - th * 0.02, x + dx, ty + th * 0.05)
        p.quadTo(x + dx - half * 0.5, ty - th * 0.02, x + dx - half, ty + th * 0.12)
        p.quadTo(x + dx - half * 0.55, ty - th * 0.35, x + dx, ty - th)
        p.close()
        shade = 0.82 + 0.18 * u
        c.drawPath(p, lin_grad((x - half, 0), (x + half, 0), [with_alpha(mix(base, rgb("#000000"), 0.25), alpha),
                   with_alpha(mix(base, rgb("#ffffff"), 0.08 * shade), alpha)]))
        c.drawPath(p, stroke(with_alpha(mix(base, rgb("#000000"), 0.55), 0.6 * alpha), 1.6))


def firs(c, t, x0, x1, y, h0, h1, n, seed, sway=0.6, alpha=1.0, col=None):
    items = []
    for i in range(n):
        x = lerp(x0, x1, (i + hash01(seed, i, "fx") * 0.8) / n)
        h = lerp(h0, h1, hash01(seed, i, "fh"))
        items.append((h, x))
    for h, x in sorted(items):
        fir(c, x, y + hash01(seed, x, "fy") * 10, h, t, seed=(seed, x), sway=sway, alpha=alpha, col=col)


def pnw_sky(c, cam, t, seed=1, warm=False):
    if warm:
        sky(c, "#5d86c4", "#a9c6e6", "#f2dcb8", sun=(cam.to_screen(860, 600, 0.05)[0], 360, "#fff0c8"), sun_r=190)
    else:
        sky(c, "#4f8fd8", "#a7cdf0", "#eaf0ee", sun=(cam.to_screen(860, 600, 0.05)[0], 330, "#fff6d8"), sun_r=170)
    clouds(c, cam, t, seed, 5, 300, 760, depth=0.1, speed=9, col="#ffffff", shade="#c8d6e4", alpha=0.9)


def olympics(c, cam, y=1150, depth=0.12, seed=0):
    """Snow-capped Olympic Mountains across the strait, hazy blue."""
    layer(c, cam, depth)
    pts = []
    for i in range(27):
        x = -900 + i * 110
        hgt = 150 + 120 * abs(math.sin(i * 0.9 + seed)) + 60 * hash01(seed, i, "m")
        pts.append((x, y - hgt))
    ridge(c, pts, "#8aa3bf", "#b9c9d6", y + 120, snow=(y - 170, "#f4f7fb"))
    pts2 = [(-900 + i * 140, y - 40 - 70 * abs(math.sin(i * 1.3 + 2 + seed))) for i in range(22)]
    ridge(c, pts2, "#7d93ab", "#a8b9c8", y + 120)
    c.restore()


def baker(c, cam, x=820, y=1170, depth=0.1):
    """Mount Baker: a lone snow cone above the Cascades foothills."""
    layer(c, cam, depth)
    ridge(c, [(-900, y - 60), (-300, y - 110), (200, y - 70), (600, y - 120), (1100, y - 80), (1900, y - 90)], "#8ea4bb",
          "#b6c6d4", y + 100)
    cone = smooth_path([(x - 460, y), (x - 160, y - 300), (x - 40, y - 380), (x + 50, y - 372), (x + 180, y - 290), (x + 480, y)], close=False)
    cone.lineTo(x + 480, y + 100); cone.lineTo(x - 460, y + 100); cone.close()
    c.drawPath(cone, lin_grad((0, y - 380), (0, y + 50), [rgb("#9cb1c6"), rgb("#b8c7d4")]))
    c.save(); c.clipPath(cone, doAntiAlias=True)
    snow = path_from([(x - 300, y - 150), (x - 200, y - 230), (x - 120, y - 190), (x - 60, y - 250), (x, y - 210), (x + 80, y - 260),
                      (x + 150, y - 200), (x + 260, y - 160), (x + 300, y - 420), (x - 300, y - 420)])
    c.drawPath(snow, fill(rgb("#f5f8fb")))
    c.restore()
    c.restore()


def strait(c, cam, t, y0, y1, depth=0.22, seed=5):
    layer(c, cam, depth)
    sea(c, t * 0.8, -1500, 2700, y0, y1, "#5c86a6", "#2f5876", lines=10, seed=seed, line_col="#e8f2f8", line_a=0.3)
    c.restore()


def prairie(c, cam, y, depth, top, bot, wave=40, seed=1):
    layer(c, cam, depth)
    pts = [(-1500 + i * 150, y - wave * (0.5 + 0.5 * math.sin(i * 0.7 + seed))) for i in range(30)]
    p = smooth_path(pts, close=False, tension=0.4)
    p.lineTo(pts[-1][0], 2800); p.lineTo(pts[0][0], 2800); p.close()
    c.drawPath(p, lin_grad((0, y - wave), (0, y + 500), [rgb(top), rgb(bot)]))
    c.restore()


# ====================================================================== potato patch
def potato(c, x, y, s, seed=0, rot=0.0):
    c.save(); c.translate(x, y); c.rotate(rot)
    pp = smooth_path([(-1.0 * s, 0.1 * s), (-0.55 * s, -0.62 * s), (0.6 * s, -0.55 * s), (1.05 * s, 0.05 * s),
                      (0.45 * s, 0.68 * s), (-0.6 * s, 0.58 * s)], close=True)
    c.drawPath(pp, lin_grad((0, -0.6 * s), (0, 0.7 * s), [rgb("#e0bd84"), rgb("#a87c45")]))
    c.drawPath(pp, stroke(INK, max(1.2, 0.09 * s)))
    for i in range(3):
        c.drawCircle((-0.45 + i * 0.42 + 0.1 * hash01(seed, i)) * s, (-0.12 + 0.28 * (i % 2)) * s, 0.07 * s, fill(rgb("#7a5530")))
    c.restore()


def potato_plant(c, x, y, s, t, seed=0, chewed=0.0):
    """Bushy potato plant: compound leaves, a few white-violet flowers. (x, y) = base."""
    sw = math.sin(t * 1.8 + hash01(seed, "ph") * 6.28) * 3 * s / 40
    for i in range(9):
        a = -math.pi / 2 + (i - 4) * 0.33
        ln = s * (0.65 + 0.35 * hash01(seed, i))
        ex, ey = x + math.cos(a) * ln + sw, y + math.sin(a) * ln * 0.9
        c.drawLine(x, y, ex, ey, stroke(rgb("#3e6b2a"), max(1.5, s * 0.05)))
        for j in range(3):
            u = 0.45 + j * 0.25
            lx, ly = lerp(x, ex, u), lerp(y, ey, u)
            r = s * (0.16 - 0.03 * j)
            col = rgb("#4f8a34" if (i + j) % 2 else "#64a043")
            if chewed > 0 and hash01(seed, i, j, "ch") < chewed:
                continue
            c.drawOval(skia.Rect.MakeXYWH(lx - r, ly - r * 0.7, r * 2, r * 1.4), fill(col))
            c.drawOval(skia.Rect.MakeXYWH(lx - r, ly - r * 0.7, r * 2, r * 1.4), stroke(with_alpha(INK, 0.35), 1.2))
    for i in range(3):
        fx = x + (hash01(seed, i, "flx") - 0.5) * s * 0.8 + sw
        fy = y - s * (0.75 + 0.2 * hash01(seed, i, "fly"))
        for k in range(5):
            an = k * 1.2566 + hash01(seed, "an") * 6.28
            c.drawCircle(fx + math.cos(an) * s * 0.06, fy + math.sin(an) * s * 0.06, s * 0.05, fill(rgb("#efe6f7")))
        c.drawCircle(fx, fy, s * 0.035, fill(rgb("#f2c200")))


def potato_patch(c, t, y0, P):
    """Foreground soil with curved furrows, rows of plants, uprooted potatoes near the dig spot."""
    c.drawRect(skia.Rect.MakeLTRB(-1500, y0, 2700, 3000), lin_grad((0, y0), (0, 2600), [rgb("#6d4a2e"), rgb("#4a2f1c")]))
    rows = [(y0 + 30, 40), (y0 + 110, 52), (y0 + 210, 66), (y0 + 330, 82), (y0 + 470, 100), (y0 + 640, 122),
            (y0 + 840, 146), (y0 + 1070, 172)]
    dig = P.get("dig_x", 600)
    for k, (yy, s) in enumerate(rows):
        c.drawRect(skia.Rect.MakeLTRB(-1500, yy + s * 0.15, 2700, yy + s * 0.55), fill(with_alpha(rgb("#2e1c10"), 0.35)))
        c.drawLine(-1500, yy + s * 0.1, 2700, yy + s * 0.1, stroke(with_alpha(rgb("#8a6440"), 0.6), 3 + k))
        step = s * 2.3
        n = int(4200 / step)
        for i in range(n):
            x = -1500 + i * step + (k % 2) * step * 0.5
            if P.get("dug") and abs(x - dig) < 230 and k in (1, 2):
                continue
            potato_plant(c, x, yy, s, t, seed=(k, i))
    if P.get("dug"):
        yy = rows[1][0] + 60
        c.drawOval(skia.Rect.MakeLTRB(dig - 240, yy - 30, dig + 240, yy + 70), fill(rgb("#3b2414")))
        for i in range(9):
            potato(c, dig - 200 + i * 48 + hash01(i, "px") * 20, yy + 10 + hash01(i, "py") * 50, 20 + 6 * hash01(i, "ps"),
                   seed=i, rot=hash01(i, "pr") * 90)
        for i in range(3):                       # torn-up plants
            potato_plant(c, dig - 170 + i * 160, yy + 40, 40, t, seed=(9, i), chewed=0.6)


# ====================================================================== pig
def draw_pig(c, x, y, s, t, facing=1, ko=0.0, eat=False, angel=0.0, alpha=1.0, wiggle=1.0):
    """Cartoon pig, side view. (x, y) = ground under its body; s = body length (px).
    ko 0..1: tips over onto its back, legs up, X eyes. angel 0..1: halo, wings, translucent, floats up."""
    if alpha <= 0.01:
        return
    k = s / 100.0
    c.save()
    c.translate(x, y - angel * 260 * k + (math.sin(t * 2.4) * 8 * k * angel))
    sh = fill(with_alpha(rgb("#000000"), 0.25 * alpha * (1 - angel))); blur(sh, 6 * k)
    c.drawOval(skia.Rect.MakeXYWH(-58 * k, -8 * k, 116 * k, 16 * k), sh)
    c.scale(facing, 1)
    if alpha * (1 - 0.5 * angel) < 0.999:
        c.saveLayerAlpha(None, int(255 * alpha * (1 - 0.45 * angel)))
    if angel > 0:                                         # wings behind
        for sg, dx in ((1, -8), (-1, 8)):
            wf = math.sin(t * 9) * 0.25
            wpath = smooth_path([(dx * k, -58 * k), (dx * k - 46 * k, -110 * k - 20 * k * wf), (dx * k - 64 * k, -78 * k),
                                 (dx * k - 40 * k, -62 * k)], close=True)
            c.drawPath(wpath, fill(with_alpha(rgb("#ffffff"), 0.9 * angel))); c.drawPath(wpath, stroke(with_alpha(INK, angel), 2 * k))
    body_rot = 180.0 * ease("io", ko)
    c.translate(0, -34 * k)
    c.rotate(body_rot)                                     # on its back, legs in the air
    if ko > 0:
        c.translate(0, 4 * k * ko)
    pink, pink2, dark = rgb("#f6aebf"), rgb("#e98aa3"), rgb("#c25f7c")
    bob = 0.0 if ko > 0 else math.sin(t * 6) * 1.5 * k * wiggle
    # legs (behind first)
    for lx, ph in ((-30, 0.0), (22, 1.6)):
        sw = 0 if ko > 0 else math.sin(t * 7 + ph) * 3 * k * wiggle
        leg = rrect((lx - 7) * k + sw, 14 * k, 14 * k, 24 * k, 6 * k)
        c.drawRRect(leg, fill(pink2)); c.drawRRect(leg, stroke(INK, 2.2 * k))
        c.drawRect(skia.Rect.MakeXYWH((lx - 7) * k + sw, 32 * k, 14 * k, 6 * k), fill(rgb("#4a2b28")))
    # tail
    tail = skia.Path(); tail.moveTo(-48 * k, -6 * k + bob)
    for i in range(1, 16):
        a = i * 0.75 + t * 6 * (0 if ko > 0 else 1) * wiggle
        rr = (9 - i * 0.45) * k
        tail.lineTo(-56 * k - i * 0.6 * k + math.cos(a) * rr, -10 * k + bob + math.sin(a) * rr)
    c.drawPath(tail, stroke(INK, 5 * k)); c.drawPath(tail, stroke(pink2, 3 * k))
    # body
    bodyr = skia.Rect.MakeLTRB(-52 * k, -30 * k + bob, 40 * k, 30 * k + bob)
    c.drawOval(bodyr, lin_grad((0, -30 * k), (0, 30 * k), [mix(pink, rgb("#ffffff"), 0.25), pink, pink2]))
    for i, (sx, sy, sr) in enumerate(((-24, -10, 7), (-10, 8, 5), (6, -14, 4))):     # mud spots
        c.drawOval(skia.Rect.MakeXYWH((sx - sr) * k, (sy - sr * 0.7) * k + bob, sr * 2 * k, sr * 1.4 * k), fill(with_alpha(rgb("#8a5a3c"), 0.45)))
    c.drawOval(bodyr, stroke(INK, 2.6 * k))
    for lx, ph in ((-20, 0.8), (30, 2.4)):                # front legs
        sw = 0 if ko > 0 else math.sin(t * 7 + ph) * 3 * k * wiggle
        leg = rrect((lx - 7) * k + sw, 16 * k, 14 * k, 24 * k, 6 * k)
        c.drawRRect(leg, fill(pink)); c.drawRRect(leg, stroke(INK, 2.2 * k))
        c.drawRect(skia.Rect.MakeXYWH((lx - 7) * k + sw, 34 * k, 14 * k, 6 * k), fill(rgb("#4a2b28")))
    # head
    hx, hy = 44 * k, -10 * k + bob + (math.sin(t * 14) * 2.5 * k if eat else 0)
    c.drawCircle(hx, hy, 25 * k, lin_grad((0, hy - 25 * k), (0, hy + 25 * k), [mix(pink, rgb("#ffffff"), 0.25), pink]))
    c.drawCircle(hx, hy, 25 * k, stroke(INK, 2.6 * k))
    ear = path_from([(hx - 14 * k, hy - 18 * k), (hx - 4 * k, hy - 40 * k), (hx + 6 * k, hy - 20 * k)])
    c.drawPath(ear, fill(pink2)); c.drawPath(ear, stroke(INK, 2.2 * k))
    ear2 = path_from([(hx + 2 * k, hy - 22 * k), (hx + 22 * k, hy - 36 * k), (hx + 18 * k, hy - 14 * k)])
    c.drawPath(ear2, fill(pink)); c.drawPath(ear2, stroke(INK, 2.2 * k))
    sn = skia.Rect.MakeXYWH(hx + 14 * k, hy - 4 * k, 20 * k, 16 * k)
    c.drawOval(sn, fill(rgb("#ee95ad"))); c.drawOval(sn, stroke(INK, 2.2 * k))
    for nx in (hx + 20 * k, hx + 28 * k):
        c.drawOval(skia.Rect.MakeXYWH(nx - 2 * k, hy + 1 * k, 4 * k, 6 * k), fill(dark))
    ex, ey = hx + 6 * k, hy - 8 * k
    if ko > 0.5:
        for sg in (-1, 1):
            c.drawLine(ex - 5 * k, ey - 5 * k * sg, ex + 5 * k, ey + 5 * k * sg, stroke(INK, 2.6 * k))
        tg = rrect(hx + 14 * k, hy + 12 * k, 8 * k, 12 * k, 4 * k)
        c.drawRRect(tg, fill(rgb("#e05a7a"))); c.drawRRect(tg, stroke(INK, 1.6 * k))
    else:
        blink = 0.15 if (t * 0.7) % 3.0 < 0.08 else 1.0
        c.drawOval(skia.Rect.MakeXYWH(ex - 4.5 * k, ey - 5 * k * blink, 9 * k, 10 * k * blink), fill(INK))
        c.drawCircle(ex - 1.5 * k, ey - 2 * k, 1.8 * k, fill(rgb("#ffffff")))
        if eat:
            potato(c, hx + 30 * k, hy + 12 * k, 9 * k, seed=3, rot=20)
        else:
            m = skia.Path(); m.moveTo(hx + 10 * k, hy + 14 * k); m.quadTo(hx + 16 * k, hy + 18 * k, hx + 22 * k, hy + 14 * k)
            c.drawPath(m, stroke(INK, 2 * k))
    if alpha * (1 - 0.5 * angel) < 0.999:
        c.restore()
    c.restore()
    if angel > 0:                                         # halo (screen-up even when the body is tipped)
        c.save(); c.translate(x, y - angel * 260 * k + (math.sin(t * 2.4) * 8 * k * angel))
        hr = skia.Rect.MakeXYWH(-30 * k + facing * 36 * k, -118 * k, 60 * k, 16 * k)
        c.drawOval(hr, stroke(with_alpha(rgb("#ffd45a"), angel), 6 * k))
        c.drawOval(hr, stroke(with_alpha(rgb("#fff3c4"), angel), 2 * k))
        c.restore()


# ====================================================================== warships (side view)
def frigate_side(c, x, y, L, t, guns=False, flag="uk", smoke=True, alpha=1.0):
    """1850s Royal Navy screw frigate, side view. (x, y) = waterline centre; L = hull length (px); bow to the left."""
    k = L / 100.0
    if alpha < 0.999:
        c.saveLayerAlpha(None, int(255 * alpha))
    c.save(); c.translate(x, y + math.sin(t * 1.3) * 1.2 * k)
    hull = path_from([(-56 * k, -14 * k), (50 * k, -14 * k), (54 * k, -8 * k), (46 * k, 0), (-46 * k, 0), (-50 * k, -8 * k)])
    c.drawPath(hull, fill(rgb("#141317")))
    c.drawRect(skia.Rect.MakeLTRB(-52 * k, -11 * k, 50 * k, -7.5 * k), fill(rgb("#ece4cf")))
    for i in range(13):
        gx = -44 * k + i * 7.2 * k
        c.drawRect(skia.Rect.MakeXYWH(gx, -10.6 * k, 2.6 * k, 2.6 * k), fill(INK))
        if guns:
            c.drawRect(skia.Rect.MakeXYWH(gx + 0.6 * k, -10 * k - 0.3 * k, 1.4 * k, 1.5 * k), fill(rgb("#2a2a2a")))
            c.drawLine(gx + 1.3 * k, -9.3 * k, gx + 1.3 * k + 0.2 * k, -9.3 * k + 2.6 * k, stroke(rgb("#000000"), 1.4 * k))
    c.drawPath(hull, stroke(INK, 1.2 * k))
    c.drawLine(-56 * k, -14 * k, -80 * k, -24 * k, stroke(rgb("#3a2716"), 1.6 * k))            # bowsprit
    for mx, mh in ((-28 * k, 74 * k), (2 * k, 84 * k), (30 * k, 66 * k)):
        c.drawLine(mx, -14 * k, mx, -14 * k - mh, stroke(rgb("#3a2716"), 1.8 * k))
        for j, (yy, wy) in enumerate(((0.32, 22), (0.58, 17), (0.80, 12))):
            yv = -14 * k - mh * yy
            c.drawLine(mx - wy * k, yv, mx + wy * k, yv, stroke(rgb("#3a2716"), 1.3 * k))
            c.drawRRect(rrect(mx - wy * k, yv - 0.6 * k, wy * 2 * k, 2.6 * k, 1.2 * k), fill(rgb("#f1ead6")))
        c.drawLine(mx, -14 * k - mh, mx - 26 * k, -14 * k, stroke(with_alpha(INK, 0.5), 0.6 * k))
        c.drawLine(mx, -14 * k - mh, mx + 26 * k, -14 * k, stroke(with_alpha(INK, 0.5), 0.6 * k))
    c.drawLine(-80 * k, -24 * k, -28 * k, -88 * k, stroke(with_alpha(INK, 0.55), 0.7 * k))
    c.drawRect(skia.Rect.MakeLTRB(-12 * k, -34 * k, -6 * k, -14 * k), fill(rgb("#2b2b2f")))      # funnel
    if smoke:
        for i in range(6):
            ph = (t * 0.35 + i / 6) % 1
            c.drawCircle(-9 * k + ph * 40 * k, -36 * k - ph * 30 * k, (3 + 8 * ph) * k, fill(with_alpha(rgb("#55565c"), 0.4 * (1 - ph))))
    if flag:                                                                                  # ensign at the stern
        c.drawLine(52 * k, -14 * k, 56 * k, -30 * k, stroke(rgb("#3a2716"), 1.0 * k))
        waving_flag(c, flag, 56 * k, -30 * k, 14 * k, 8 * k, t, amp=1.0 * k, strips=6)
        waving_flag(c, flag, 2 * k, -14 * k - 92 * k, 8 * k, 5 * k, t + 1, amp=0.6 * k, strips=4)
    c.restore()
    # waterline foam + reflection
    for i in range(5):
        c.drawLine(x - 50 * k + i * 22 * k, y + 1.5 * k, x - 40 * k + i * 22 * k, y + 1.5 * k,
                   stroke(with_alpha(rgb("#ffffff"), 0.5), 1.2 * k))
    c.drawRect(skia.Rect.MakeLTRB(x - 48 * k, y + 2 * k, x + 46 * k, y + 8 * k), fill(with_alpha(rgb("#0b1a28"), 0.25)))
    if alpha < 0.999:
        c.restore()


def fieldgun_side(c, x, y, s, t, facing=1, fire=0.0):
    """1850s bronze field gun on a wooden carriage, side view. (x, y) = ground under the wheel."""
    k = s / 100.0
    c.save(); c.translate(x, y); c.scale(facing, 1)
    c.drawLine(-10 * k, -26 * k, -70 * k, 0, stroke(rgb("#5b3d22"), 9 * k)); c.drawLine(-10 * k, -26 * k, -70 * k, 0, stroke(INK, 1.5 * k))
    barrel = path_from([(-30 * k, -40 * k), (56 * k, -34 * k), (56 * k, -26 * k), (-30 * k, -24 * k)])
    c.drawPath(barrel, lin_grad((0, -40 * k), (0, -24 * k), [rgb("#ecc06a"), rgb("#a87a2a"), rgb("#7a5418")]))
    c.drawPath(barrel, stroke(INK, 2.2 * k))
    c.drawCircle(-32 * k, -32 * k, 6 * k, fill(rgb("#a87a2a"))); c.drawCircle(-32 * k, -32 * k, 6 * k, stroke(INK, 2 * k))
    c.drawCircle(0, -24 * k, 24 * k, stroke(rgb("#6b4526"), 5 * k)); c.drawCircle(0, -24 * k, 24 * k, stroke(INK, 1.2 * k))
    for i in range(7):
        an = i / 7 * math.tau
        c.drawLine(0, -24 * k, math.cos(an) * 22 * k, -24 * k + math.sin(an) * 22 * k, stroke(rgb("#6b4526"), 2.6 * k))
    c.drawCircle(0, -24 * k, 5 * k, fill(rgb("#3a2716")))
    if fire > 0:
        fx = 62 * k
        c.drawCircle(fx, -30 * k, 22 * k * fire, rad_grad((fx, -30 * k), 22 * k * fire, [rgb("#fff4b8"), with_alpha(rgb("#ff8a1a"), 0.8), with_alpha(rgb("#ff8a1a"), 0)]))
    c.restore()


def wedge_tent(c, x, y, w, h, t, seed=0):
    """US Army wedge tent (white canvas). (x, y) = front base centre."""
    flap = math.sin(t * 2 + hash01(seed, "ph") * 6.28) * 4
    back = path_from([(x - w / 2 + w * 0.18, y - 6), (x + w * 0.18, y - h - 6), (x + w / 2 + w * 0.18, y - 6)])
    c.drawPath(back, fill(rgb("#cfc8b4"))); c.drawPath(back, stroke(INK, 2.5))
    front = path_from([(x - w / 2, y), (x, y - h), (x + w / 2, y)])
    c.drawPath(front, lin_grad((x - w / 2, 0), (x + w / 2, 0), [rgb("#f4efe2"), rgb("#ddd5c0")])); c.drawPath(front, stroke(INK, 3))
    door = path_from([(x - w * 0.12 + flap * 0.3, y), (x, y - h * 0.82), (x + w * 0.12, y)])
    c.drawPath(door, fill(rgb("#5c5446"))); c.drawPath(door, stroke(INK, 2))
    c.drawLine(x + w * 0.18, y - h - 6, x, y - h, stroke(INK, 3))
    for sg in (-1, 1):
        c.drawLine(x + sg * w / 2, y, x + sg * (w / 2 + 40), y + 10, stroke(with_alpha(rgb("#e8e2d0"), 0.8), 1.5))


def flagpole(c, x, y, h, key, u, t, size=(150, 90)):
    """Flagpole with a halyard; flag at fraction u of the hoist (0 = bottom, 1 = top)."""
    c.drawRect(skia.Rect.MakeLTRB(x - 5, y - h, x + 5, y), lin_grad((x - 5, 0), (x + 5, 0), [rgb("#f2efe8"), rgb("#b9b4a8")]))
    c.drawCircle(x, y - h - 6, 9, fill(rgb("#d4af37"))); c.drawCircle(x, y - h - 6, 9, stroke(INK, 2))
    c.drawLine(x + 8, y - h, x + 8, y - 60, stroke(with_alpha(rgb("#ffffff"), 0.8), 1.5))
    fy = lerp(y - 160 - size[1], y - h + 4, clamp(u))
    waving_flag(c, key, x + 6, fy, size[0], size[1], t, strips=12)


def crate(c, x, y, s, seed=0):
    """Wooden supply crate, (x, y) = bottom centre."""
    w = 120 * s
    r = skia.Rect.MakeLTRB(x - w / 2, y - w * 0.8, x + w / 2, y)
    c.drawRect(r, lin_grad((x - w / 2, 0), (x + w / 2, 0), [rgb("#b58a55"), rgb("#8e6638")]))
    for k in range(1, 4):
        yy = y - w * 0.8 * k / 4
        c.drawLine(x - w / 2, yy, x + w / 2, yy, stroke(with_alpha(rgb("#5e4024"), 0.7), 2.5 * s))
    c.drawLine(x - w / 2, y - w * 0.8, x + w / 2, y, stroke(rgb("#6e4b2a"), 7 * s))
    c.drawRect(r, stroke(INK, 3.5 * s))


def barrel(c, x, y, s):
    w, h = 80 * s, 110 * s
    body = smooth_path([(x - w * 0.42, y), (x - w * 0.5, y - h * 0.5), (x - w * 0.42, y - h), (x + w * 0.42, y - h),
                        (x + w * 0.5, y - h * 0.5), (x + w * 0.42, y)], close=True)
    c.drawPath(body, lin_grad((x - w / 2, 0), (x + w / 2, 0), [rgb("#8a5a32"), rgb("#b07a46"), rgb("#6e4526")]))
    for f in (0.18, 0.5, 0.82):
        c.drawLine(x - w * 0.48, y - h * f, x + w * 0.48, y - h * f, stroke(rgb("#3a3a40"), 6 * s))
    c.drawPath(body, stroke(INK, 3.5 * s))


def rifle_stack(c, x, y, s):
    """Three muskets stacked in a tripod."""
    for ang in (-16, 0, 16):
        c.save(); c.translate(x, y); c.rotate(ang)
        c.drawRect(skia.Rect.MakeLTRB(-4 * s, -170 * s, 4 * s, -40 * s), fill(rgb("#2c2c30")))
        c.drawRRect(rrect(-9 * s, -50 * s, 18 * s, 52 * s, 5 * s), fill(rgb("#6b4526")))
        c.drawRRect(rrect(-9 * s, -50 * s, 18 * s, 52 * s, 5 * s), stroke(INK, 2.5 * s))
        c.restore()


def camp_ground(c, t, P):
    """Foreground of Pickett's camp: a worn dirt track, tufts, supplies, a campfire."""
    track = smooth_path([(380, 2900), (460, 2300), (560, 1950), (620, 1700), (660, 1600), (760, 1600), (760, 1700),
                         (760, 1950), (760, 2300), (820, 2900)], close=True)
    c.drawPath(track, lin_grad((0, 1600), (0, 2600), [with_alpha(rgb("#a68a5a"), 0.55), with_alpha(rgb("#8c6f44"), 0.8)]))
    for k, yy in enumerate((1660, 1780, 1930, 2120, 2350)):
        grass(c, t, -1300, 2500, yy, seed=70 + k, h=26 + 14 * k, density=0.03, col="#8a8a3a", col2="#6f7a32",
              flowers=k > 1, wind=0.6)
    if P.get("clutter", True):
        crate(c, 170, 1880, 0.95); crate(c, 120, 1990, 1.25); crate(c, 255, 2000, 1.05)
        barrel(c, 850, 1840, 1.15); barrel(c, 930, 1860, 1.05)
        rifle_stack(c, 650, 1690, 0.9)
        campfire(c, 730, 2010, 1.35, t, lit=1.0, smoke=1.0)


# ====================================================================== scenes
class Farm(Scene):
    BASE = (540, 1450)

    def back(self, c, cam, t, P):
        pnw_sky(c, cam, t, seed=31, warm=P.get("warm", False))
        olympics(c, cam, y=1180, depth=0.10, seed=1)
        strait(c, cam, t, 1180, 1330, depth=0.18)
        prairie(c, cam, 1330, 0.32, "#a9a65a", "#8a8a46", wave=26, seed=2)
        layer(c, cam, 0.32)
        firs(c, t, -1100, 2200, 1318, 150, 230, 22, seed=7, sway=0.3)
        c.restore()
        prairie(c, cam, 1450, 0.6, "#c4b366", "#a38f4a", wave=34, seed=4)
        layer(c, cam, 0.6)
        firs(c, t, 900, 1900, 1440, 280, 420, 5, seed=11, sway=0.5)
        firs(c, t, -1200, -500, 1440, 280, 420, 4, seed=12, sway=0.5)
        c.restore()
        layer(c, cam, 0.85)
        if P.get("cabin", True):
            log_cabin(c, P.get("cabin_x", -420), 1560, 380, 250, t)
        rail_fence(c, -1400, 2700, 1590, 78)
        c.restore()
        layer(c, cam, 1.0)
        potato_patch(c, t, 1610, P)
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.18)
        grass(c, t, -1500, 2700, 2560, seed=33, h=150, col="#5d8a35", col2="#8aa640", density=0.05, flowers=False)
        c.restore()


class Camp(Scene):
    BASE = (540, 1450)

    def back(self, c, cam, t, P):
        pnw_sky(c, cam, t, seed=41)
        baker(c, cam, x=760, y=1150, depth=0.08)
        layer(c, cam, 0.16)
        ridge(c, [(-1000, 1150), (-500, 1110), (0, 1135), (400, 1100), (900, 1140), (1900, 1130)], "#5f7f62", "#7d9a78", 1250)
        c.restore()
        layer(c, cam, 0.26)
        sea(c, t * 0.8, -1500, 2700, 1180, 1500, "#5a86a8", "#2e5a7b", lines=9, seed=9, line_col="#e8f2f8", line_a=0.3)
        n = P.get("ships", 1)
        spots = [(380, 1290, 300), (760, 1270, 250), (110, 1250, 210), (980, 1240, 190), (560, 1235, 170)]
        for i, (sx, sy, sl) in enumerate(sorted(spots[:n], key=lambda q: q[1])):
            frigate_side(c, sx, sy, sl, t + i * 0.7, guns=P.get("guns", False))
        c.restore()
        prairie(c, cam, 1470, 0.55, "#b8b062", "#93884a", wave=46, seed=6)
        layer(c, cam, 0.55)
        firs(c, t, -1200, -600, 1460, 300, 420, 4, seed=21, sway=0.4)
        firs(c, t, 1500, 2100, 1460, 300, 420, 3, seed=22, sway=0.4)
        if P.get("tents", True):
            for i, (tx, ts) in enumerate(((-420, 1.0), (-160, 0.9), (60, 0.8))):
                wedge_tent(c, tx, 1488, 220 * ts, 150 * ts, t, seed=i)
        c.restore()
        layer(c, cam, 1.0)
        ground_band(c, -1500, 2700, 1600, 3000, "#a7a056", "#7e7638")
        camp_ground(c, t, P)
        for i in range(3 if P.get("guns_us", True) else 0):
            fieldgun_side(c, 380 + i * 270, 1700 + i * 18, 150 - i * 6, t, facing=1)
        if P.get("pole", True):
            flagpole(c, P.get("pole_x", -160), 1650, 760, "usa", P.get("flag_u", 1.0), t, size=(190, 110))
        if P.get("poster"):
            c.drawRect(skia.Rect.MakeLTRB(-430, 1420, -418, 1660), fill(rgb("#6b4a2b")))
            c.save(); c.translate(-424, 1460); c.rotate(-3)
            c.drawRect(skia.Rect.MakeXYWH(-90, 0, 180, 230), fill(rgb("#f3ead2"))); c.drawRect(skia.Rect.MakeXYWH(-90, 0, 180, 230), stroke(INK, 3))
            draw_text(c, "PROCLAMATION", 0, 36, "cap", 22, INK, "center")
            for j in range(8):
                c.drawLine(-70, 58 + j * 20, 70 - (j % 3) * 18, 58 + j * 20, stroke(rgb("#8a7f6a"), 3))
            c.restore()
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.18)
        grass(c, t, -1500, 2700, 2600, seed=43, h=150, col="#8a8a3a", col2="#a9a54f", density=0.05, flowers=False)
        c.restore()


class Deck(Scene):
    BASE = (540, 1200)

    def back(self, c, cam, t, P):
        sky(c, "#6f9ccc", "#b2cde4", "#e3ebee", sun=(820, 300, "#fff1c9"), sun_r=170)
        clouds(c, cam, t, 51, 5, 220, 760, depth=0.1, speed=10, col="#f4f6f8", shade="#bccad8", alpha=0.9)
        layer(c, cam, 0.25)
        hz = 1140
        if P.get("island", True):
            isl = smooth_path([(380, hz + 4), (470, hz - 48), (600, hz - 70), (760, hz - 50), (900, hz - 22), (980, hz + 4)], close=False)
            isl.lineTo(980, hz + 10); isl.lineTo(380, hz + 10); isl.close()
            c.drawPath(isl, lin_grad((0, hz - 70), (0, hz), [rgb("#4f6e52"), rgb("#6e8a68")]))
            for i in range(12):
                fir(c, 470 + i * 38, hz - 30 - 22 * math.sin(i / 11 * math.pi), 44, t, seed=(5, i), alpha=0.85)
            c.drawLine(640, hz - 66, 640, hz - 150, stroke(rgb("#ece8dc"), 3))
            waving_flag(c, "usa", 641, hz - 150, 46, 26, t, strips=6)
            for i in range(6):
                ph = (t * 0.2 + i / 6) % 1
                c.drawCircle(700 + ph * 40, hz - 60 - ph * 150, 8 + 24 * ph, fill(with_alpha(rgb("#d9dde2"), 0.5 * (1 - ph))))
        sea(c, t * 1.1, -1400, 2600, hz, 2600, "#5f86a3", "#284a63", lines=13, seed=53, line_col="#eef4f7")
        c.restore()
        layer(c, cam, 1.0)
        # main mast + shrouds (left), mizzen rigging (right)
        c.drawRect(skia.Rect.MakeLTRB(60, -400, 120, 1420), lin_grad((60, 0), (120, 0), [rgb("#7a5a3a"), rgb("#5a3e24"), rgb("#3e2a18")]))
        for i in range(8):
            c.drawLine(90, -200, -260 + i * 70, 1290, stroke(with_alpha(rgb("#2a1d12"), 0.8), 4))
        for j in range(10):
            yy = 300 + j * 110
            c.drawLine(-300, yy, 340, yy + 30, stroke(with_alpha(rgb("#2a1d12"), 0.5), 2.5))
        c.drawRect(skia.Rect.MakeLTRB(-40, 180, 260, 200), fill(rgb("#5a3e24")))
        c.drawRRect(rrect(-40, 150, 300, 40, 18), fill(rgb("#efe6cf"))); c.drawRRect(rrect(-40, 150, 300, 40, 18), stroke(INK, 2.5))
        for xx in (880, 1180):
            c.drawLine(xx, -300, xx - 160, 1290, stroke(with_alpha(rgb("#2a1d12"), 0.7), 3))
        # bulwark (wood, with gun ports) and deck
        deck = rgb("#a88a5f")
        c.drawRect(skia.Rect.MakeLTRB(-400, 1420, 1500, 2400), lin_grad((0, 1420), (0, 2100), [mix(deck, rgb("#ffffff"), 0.08), mix(deck, rgb("#000000"), 0.5)]))
        for i in range(-8, 24):
            c.drawLine(540 + i * 55, 1420, 540 + i * 210, 2400, stroke(with_alpha(rgb("#3e2a18"), 0.35), 3))
        c.drawRect(skia.Rect.MakeLTRB(-400, 1250, 1500, 1420), lin_grad((0, 1250), (0, 1420), [rgb("#2a221c"), rgb("#18130f")]))
        c.drawRect(skia.Rect.MakeLTRB(-400, 1236, 1500, 1256), fill(rgb("#7a5a3a")))
        for gx in (330, 760):                      # guns run out through the ports
            c.drawRect(skia.Rect.MakeLTRB(gx - 70, 1290, gx + 70, 1400), fill(rgb("#0b0907")))
            c.drawRRect(rrect(gx - 120, 1330, 240, 70, 12), fill(rgb("#5b3d22"))); c.drawRRect(rrect(gx - 120, 1330, 240, 70, 12), stroke(INK, 3))
            barrel = path_from([(gx - 130, 1318), (gx + 80, 1328), (gx + 80, 1356), (gx - 130, 1366)])
            c.drawPath(barrel, lin_grad((0, 1318), (0, 1366), [rgb("#4a4a50"), rgb("#1c1c20")])); c.drawPath(barrel, stroke(INK, 3))
            for wx in (gx - 90, gx + 60):
                c.drawCircle(wx, 1404, 18, fill(rgb("#3a2716"))); c.drawCircle(wx, 1404, 18, stroke(INK, 2.5))
            c.drawLine(gx - 140, 1342, gx - 260, 1400, stroke(rgb("#c8b48a"), 3))
        c.restore()

    def front(self, c, cam, t, P):
        if not P.get("wheel", True):
            return
        layer(c, cam, 1.12)
        wx, wy, R = 980, 1560, 200
        rot = math.sin(t * 0.6) * 8
        c.save(); c.translate(wx, wy); c.rotate(rot)
        for i in range(8):
            an = i / 8 * math.tau
            c.drawLine(0, 0, math.cos(an) * (R + 50), math.sin(an) * (R + 50), stroke(rgb("#6b4526"), 18))
            c.drawCircle(math.cos(an) * (R + 52), math.sin(an) * (R + 52), 14, fill(rgb("#6b4526")))
        c.drawCircle(0, 0, R, stroke(rgb("#7a5233"), 26)); c.drawCircle(0, 0, R, stroke(INK, 3))
        c.drawCircle(0, 0, 40, fill(rgb("#c9a04a"))); c.drawCircle(0, 0, 40, stroke(INK, 3))
        c.restore()
        c.restore()


class ECamp(Scene):
    BASE = (540, 1450)

    def back(self, c, cam, t, P):
        pnw_sky(c, cam, t, seed=61)
        layer(c, cam, 0.14)
        ridge(c, [(-1000, 1180), (-400, 1120), (200, 1150), (800, 1100), (1900, 1150)], "#3f6448", "#5e7f60", 1300)
        firs(c, t, -1000, 1900, 1170, 90, 140, 26, seed=63, sway=0.2)
        c.restore()
        layer(c, cam, 0.26)
        sea(c, t * 0.4, -1500, 2700, 1240, 1460, "#6f97b4", "#3e6b8a", lines=8, seed=65, line_col="#f2f7fa", line_a=0.25)
        c.restore()
        layer(c, cam, 0.55)
        ground_band(c, -1500, 2700, 1420, 2800, "#7fa65a", "#5e8540")
        # white blockhouse on the shore (left) and the barracks (centre-right)
        bx, by = -300, 1470
        c.drawRect(skia.Rect.MakeLTRB(bx - 90, by - 150, bx + 90, by), fill(rgb("#f4f2ec"))); c.drawRect(skia.Rect.MakeLTRB(bx - 90, by - 150, bx + 90, by), stroke(INK, 3))
        c.drawRect(skia.Rect.MakeLTRB(bx - 112, by - 250, bx + 112, by - 150), fill(rgb("#f8f6f0"))); c.drawRect(skia.Rect.MakeLTRB(bx - 112, by - 250, bx + 112, by - 150), stroke(INK, 3))
        c.drawPath(path_from([(bx - 130, by - 250), (bx, by - 330), (bx + 130, by - 250)]), fill(rgb("#7b7f86")))
        c.drawPath(path_from([(bx - 130, by - 250), (bx, by - 330), (bx + 130, by - 250)]), stroke(INK, 3))
        for j in range(3):
            c.drawRect(skia.Rect.MakeXYWH(bx - 70 + j * 56, by - 214, 24, 34), fill(rgb("#3a3f46")))
        x0, x1, y0 = 520, 1180, 1500
        c.drawRect(skia.Rect.MakeLTRB(x0, y0 - 190, x1, y0), fill(rgb("#f6f4ee"))); c.drawRect(skia.Rect.MakeLTRB(x0, y0 - 190, x1, y0), stroke(INK, 3))
        for j in range(9):
            c.drawLine(x0, y0 - 190 + j * 21, x1, y0 - 190 + j * 21, stroke(with_alpha(rgb("#c9c4b8"), 0.8), 2))
        roof = path_from([(x0 - 30, y0 - 190), (x0 + 80, y0 - 290), (x1 - 80, y0 - 290), (x1 + 30, y0 - 190)])
        c.drawPath(roof, fill(rgb("#6d737b"))); c.drawPath(roof, stroke(INK, 3))
        for j in range(6):
            wx = x0 + 50 + j * 105
            c.drawRect(skia.Rect.MakeXYWH(wx, y0 - 150, 48, 70), fill(rgb("#2f3a44"))); c.drawRect(skia.Rect.MakeXYWH(wx, y0 - 150, 48, 70), stroke(rgb("#ffffff"), 4))
        c.drawRect(skia.Rect.MakeXYWH(x0 + 320, y0 - 110, 60, 110), fill(rgb("#4a3a2a")))
        # big maple
        mx, my = 1260, 1520
        c.drawRect(skia.Rect.MakeLTRB(mx - 28, my - 260, mx + 28, my), fill(rgb("#5a4030")))
        for i in range(16):
            a = i / 16 * math.tau
            rx, ry = mx + math.cos(a) * 190 * (0.6 + 0.4 * hash01(i, "mx")), my - 420 + math.sin(a) * 140 * (0.6 + 0.4 * hash01(i, "my"))
            c.drawCircle(rx, ry, 110 + 30 * hash01(i, "mr"), fill(rgb("#4d8a3c" if i % 2 else "#3f7a33")))
        c.restore()
        layer(c, cam, 1.0)
        ground_band(c, -1500, 2700, 1600, 2800, "#86ad5e", "#5f8a3f")
        for i in range(10):                       # garden hedges
            hx = -500 + i * 200
            c.drawRRect(rrect(hx, 1700 + (i % 2) * 30, 140, 46, 23), fill(rgb("#3f7034"))); c.drawRRect(rrect(hx, 1700 + (i % 2) * 30, 140, 46, 23), stroke(with_alpha(INK, 0.4), 2))
        flagpole(c, P.get("pole_x", 640), 1660, 980, "uk", P.get("flag_u", 1.0), t, size=(220, 130))
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.18)
        grass(c, t, -1500, 2700, 2200, seed=67, h=90, col="#5d8a35", col2="#7da040", density=0.05, flowers=True)
        c.restore()


SCENES = dict(farm=Farm(), camp=Camp(), deck=Deck(), ecamp=ECamp(), versus=Versus())


# ====================================================================== scene props
def _io(pr, t, tin=0.2, tout=0.25):
    a_in = 1.0 if pr.get("instant") else clamp((t - pr["t0"]) / tin)
    return a_in, clamp((pr["t1"] - t) / tout)


def draw_cam_prop(c, pr, t, cam):
    k, p = pr["kind"], pr["p"]
    a_in, a_out = _io(pr, t)
    if a_out <= 0:
        return
    te = t - pr["t0"]
    if k == "pig":
        ko = 0.0
        if p.get("ko") is not None and te > p["ko"]:
            ko = clamp((te - p["ko"]) / 0.35)
        if p.get("dead"):
            ko = 1.0
        ang = 0.0
        if p.get("angel") is not None and te > p["angel"]:
            ang = clamp((te - p["angel"]) / 1.2)
        x = p.get("x", 600)
        if p.get("run"):                          # trots in from x0
            x = lerp(p["run"], x, ease("out", clamp(te / p.get("run_t", 0.8))))
        draw_pig(c, x, p.get("y", 1700), p.get("size", 200), t, p.get("facing", 1), ko, p.get("eat", False) and ko == 0,
                 ang, a_out * (a_in if not p.get("instant") else 1.0), p.get("wiggle", 1.0))
    elif k == "tag":
        x, y = p.get("x", 540), p.get("y", 1300)
        pop = ease_out_back(clamp(te / 0.3), 2.4)
        sw = math.sin(t * 3.0 + x) * 10 * (1 - clamp(te / 3)) + math.sin(t * 1.6) * 3
        c.save(); c.translate(x, y); c.rotate(sw); c.scale(pop, pop)
        txt = p.get("text", "$100")
        sz = p.get("size", 90)
        tw = text_width(txt, "cap", sz) + 70
        th = sz + 50
        if p.get("string", True):
            c.drawLine(0, -110, 0, 0, stroke(rgb("#8a7a5a"), 4))
        tag = path_from([(-tw / 2 + 30, 0), (tw / 2, 0), (tw / 2, th), (-tw / 2 + 30, th), (-tw / 2, th / 2)])
        sh = fill(with_alpha(rgb("#000000"), 0.3)); blur(sh, 8)
        c.save(); c.translate(6, 10); c.drawPath(tag, sh); c.restore()
        c.drawPath(tag, fill(rgb(p.get("bg", "#f3e6c4")))); c.drawPath(tag, stroke(INK, 5))
        c.drawCircle(-tw / 2 + 32, th / 2, 9, fill(INK))
        draw_text(c, txt, 16, th / 2 + sz * 0.36, "cap", sz, rgb(p.get("color", "#1d6b33")), "center")
        if p.get("cross") is not None and te > p["cross"]:
            u = clamp((te - p["cross"]) / 0.18)
            c.drawLine(-tw / 2, th * 0.15, -tw / 2 + tw * u, th * 0.85, stroke(rgb("#d7263d"), 14))
        c.restore()
    elif k == "muzzle":
        x, y = p.get("x", 540), p.get("y", 1300)
        fl = clamp(1 - te / 0.12) if p.get("flash", True) else 0.0
        if fl > 0:
            c.drawCircle(x, y, 120 * fl + 30, rad_grad((x, y), 120 * fl + 30, [with_alpha(rgb("#fff7cc"), fl), with_alpha(rgb("#ffb030"), 0.7 * fl), with_alpha(rgb("#ff6a00"), 0)]))
            for i in range(8):
                an = i / 8 * math.tau + 0.3
                c.drawLine(x, y, x + math.cos(an) * 170 * fl, y + math.sin(an) * 170 * fl, stroke(with_alpha(rgb("#fff1b0"), fl), 6))
        for i in range(10):                        # black-powder smoke
            ph = clamp(te / 2.2 + hash01(i, "sm") * 0.1)
            if ph >= 1:
                continue
            an = (hash01(i, "sa") - 0.5) * 1.6 + p.get("dir", 0.0)
            d = 40 + 260 * ease("out", ph)
            r = (30 + 70 * ph) * (0.7 + 0.5 * hash01(i, "sr"))
            c.drawCircle(x + math.cos(an) * d, y + math.sin(an) * d - 60 * ph, r, fill(with_alpha(rgb("#e9e6df"), 0.75 * (1 - ph) * a_out)))
    elif k == "pole":                              # flagpole whose flag is hoisted over `rise` s
        u = ease("io", clamp((te - p.get("delay", 0.0)) / p.get("rise", 1.5)))
        u = p.get("u0", 0.0) + (p.get("u1", 1.0) - p.get("u0", 0.0)) * u
        flagpole(c, p.get("x", 540), p.get("y", 1660), p.get("h", 900), p.get("flag", "usa"), u, t,
                 size=tuple(p.get("size", (200, 120))))
    elif k == "dollars":
        x, y = p.get("x", 540), p.get("y", 600)
        for i in range(p.get("n", 14)):
            ph = te * 0.6 - i * 0.05
            if ph < 0:
                continue
            xx = x + (hash01(i, "dx") - 0.5) * 900 + math.sin(t * 2 + i) * 40
            yy = y + ph * 900 * (0.7 + 0.5 * hash01(i, "dv"))
            c.save(); c.translate(xx, yy); c.rotate(math.sin(t * 3 + i) * 35)
            c.drawRect(skia.Rect.MakeXYWH(-50, -24, 100, 48), fill(with_alpha(rgb("#9fc79a"), a_out)))
            c.drawRect(skia.Rect.MakeXYWH(-50, -24, 100, 48), stroke(with_alpha(rgb("#2f5a2c"), a_out), 3))
            draw_text(c, "$", 0, 14, "cap", 38, with_alpha(rgb("#2f5a2c"), a_out), "center")
            c.restore()
    elif k == "scroll":                            # unrolling award document (place with cam=False)
        x, y = p.get("x", 540), p.get("y", 760)
        w, h = p.get("w", 620), p.get("h", 640)
        u = ease("out", clamp(te / 0.6))
        hh = h * u
        c.save()
        sh = fill(with_alpha(rgb("#000000"), 0.35 * a_out)); blur(sh, 14)
        c.drawRect(skia.Rect.MakeXYWH(x - w / 2 + 10, y + 16, w, hh), sh)
        c.drawRect(skia.Rect.MakeXYWH(x - w / 2, y, w, hh), lin_grad((x - w / 2, 0), (x + w / 2, 0), [rgb("#ead9b0"), rgb("#f6ecd2"), rgb("#e2cfa2")]))
        c.drawRect(skia.Rect.MakeXYWH(x - w / 2, y, w, hh), stroke(rgb("#8a6a3a"), 4))
        c.clipRect(skia.Rect.MakeXYWH(x - w / 2, y, w, hh))
        draw_text(c, p.get("title", "AWARD"), x, y + 90, "cap", 64, rgb("#3a2410"), "center", spacing=4)
        c.drawLine(x - w * 0.35, y + 120, x + w * 0.35, y + 120, stroke(rgb("#8a6a3a"), 3))
        for j in range(7):
            ww = w * (0.72 - 0.08 * (j % 3))
            c.drawLine(x - ww / 2, y + 170 + j * 40, x + ww / 2, y + 170 + j * 40, stroke(rgb("#9a8a6a"), 6))
        if p.get("line2"):
            draw_text(c, p["line2"], x, y + h - 150, "cap", 54, rgb("#7a1c28"), "center", spacing=2)
        seal_u = clamp((te - p.get("seal", 0.9)) / 0.25)
        if seal_u > 0:
            sx, sy = x + w * 0.30, y + h - 70
            sc = 1.6 - 0.6 * ease_out_back(seal_u, 2.0)
            c.drawCircle(sx, sy, 56 * sc, fill(rgb("#a3192a"))); c.drawCircle(sx, sy, 56 * sc, stroke(rgb("#5c0d16"), 4))
            c.drawCircle(sx, sy, 38 * sc, stroke(rgb("#d9535f"), 3))
        c.restore()
        for yy in (y, y + hh):                     # rollers
            c.drawRRect(rrect(x - w / 2 - 30, yy - 18, w + 60, 36, 18), lin_grad((0, yy - 18), (0, yy + 18), [rgb("#b08a52"), rgb("#6e4a22")]))
            c.drawRRect(rrect(x - w / 2 - 30, yy - 18, w + 60, 36, 18), stroke(INK, 3))


# the award scroll is a screen-space (HUD) prop
from . import hud as _hud


def _scroll_hud(c, pr, t, p):
    draw_cam_prop(c, pr, t, None)


_hud.HUD_PROPS["scroll"] = _scroll_hud


def _crown_hud(c, pr, t, p):
    """Gold crown over a gavel: the arbiter (no national insignia)."""
    a_in = 1.0 if pr["instant"] else clamp((t - pr["t0"]) / 0.25)
    a_out = clamp((pr["t1"] - t) / 0.25)
    if a_out <= 0:
        return
    x, y, s = p.get("x", 540), p.get("y", 640), p.get("size", 1.0)
    sc = ease_out_back(a_in, 2.2) * s
    c.save(); c.translate(x, y + math.sin(t * 2) * 6); c.scale(sc, sc)
    c.saveLayerAlpha(None, int(255 * a_out))
    c.drawCircle(0, 0, 230, rad_grad((0, 0), 230, [with_alpha(rgb("#ffe7a3"), 0.45), with_alpha(rgb("#ffe7a3"), 0)]))
    crown = path_from([(-120, 40), (-140, -70), (-70, -10), (0, -100), (70, -10), (140, -70), (120, 40)])
    c.drawPath(crown, lin_grad((0, -100), (0, 40), [rgb("#ffe08a"), rgb("#d4a017"), rgb("#9c6f0b")]))
    c.drawPath(crown, stroke(INK, 6))
    c.drawRRect(rrect(-128, 30, 256, 46, 12), lin_grad((0, 30), (0, 76), [rgb("#f5c84c"), rgb("#a87810")]))
    c.drawRRect(rrect(-128, 30, 256, 46, 12), stroke(INK, 6))
    for gx, col in ((-70, "#c8102e"), (0, "#1d4fa8"), (70, "#c8102e")):
        c.drawCircle(gx, 53, 12, fill(rgb(col))); c.drawCircle(gx, 53, 12, stroke(INK, 3))
    for px in (-140, 0, 140):
        c.drawCircle(px, -78 if px else -108, 13, fill(rgb("#fff3c4"))); c.drawCircle(px, -78 if px else -108, 13, stroke(INK, 4))
    c.restore(); c.restore()


_hud.HUD_PROPS["crown"] = _crown_hud
