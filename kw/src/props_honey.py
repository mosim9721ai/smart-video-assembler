"""The Honey War (1839): episode props + ground scenes, all procedural.

Scenes: woods (autumn frontier woods, bee trees, log cabin, rail fence; ground y≈1640),
camp (border prairie with a boundary post, tents, campfire; ground y≈1640),
office (1830s governor's office with a candle, quill and a map; desk top y≈1600),
court (1849 Supreme Court bench with 9 seats; floor y≈1700).
Props: beetree (hollow oak + hive + bees), bees, axe, stump, honeyjar, jailbars, tent, campfire, post, pillar, gavel.
"""
import math
import skia
from .draw import (fill, stroke, rgb, lerp, clamp, hash01, noise1, path_from, smooth_path, lin_grad, rad_grad,
                   blur, mix, with_alpha, draw_text, text_width, rrect, ease, smooth, ease_out_back, star_path, W, H)
from .scenery import layer, sky, clouds, ridge, grass, ground_band, gulls

INK = rgb("#1b1b22")
AUTUMN = ["#d9822b", "#c0392b", "#e0a526", "#a8551e", "#7f8f3a"]


# ====================================================================== trees, bees, honey
def oak(c, x, y, h, t, seed=0, bare=0.0, sway=1.0):
    """Autumn oak. (x, y) = trunk base."""
    tw = h * 0.10
    trunk = path_from([(x - tw, y), (x - tw * 0.7, y - h * 0.55), (x + tw * 0.7, y - h * 0.55), (x + tw, y)])
    c.drawPath(trunk, lin_grad((x - tw, 0), (x + tw, 0), [rgb("#5a3b22"), rgb("#7a5233"), rgb("#4a301c")]))
    c.drawPath(trunk, stroke(INK, 3))
    for k in (-1, 1):
        br = skia.Path(); br.moveTo(x, y - h * 0.5); br.quadTo(x + k * h * 0.12, y - h * 0.62, x + k * h * 0.26, y - h * 0.72)
        c.drawPath(br, stroke(rgb("#5a3b22"), tw * 0.5)); c.drawPath(br, stroke(with_alpha(INK, 0.6), 2))
    sw = math.sin(t * 1.3 + seed) * 6 * sway
    n = 14
    for i in range(n):
        if hash01(seed, i, "bare") < bare:
            continue
        a = i / n * math.tau
        rx = x + math.cos(a) * h * 0.26 * (0.6 + 0.4 * hash01(seed, i)) + sw
        ry = y - h * 0.74 + math.sin(a) * h * 0.16 * (0.6 + 0.4 * hash01(seed, i, "y"))
        r = h * (0.11 + 0.05 * hash01(seed, i, "r"))
        col = rgb(AUTUMN[int(hash01(seed, i, "c") * len(AUTUMN))])
        c.drawCircle(rx, ry, r, fill(col))
        c.drawCircle(rx, ry, r, stroke(with_alpha(INK, 0.35), 2.5))
        c.drawCircle(rx - r * 0.3, ry - r * 0.35, r * 0.35, fill(with_alpha(rgb("#ffffff"), 0.12)))


def falling_leaves(c, t, x0, x1, y0, y1, n=18, seed=5):
    for i in range(n):
        ph = (t * (0.12 + 0.08 * hash01(seed, i)) + hash01(seed, i, "p")) % 1
        x = lerp(x0, x1, hash01(seed, i, "x")) + math.sin(t * 2 + i) * 40
        y = lerp(y0, y1, ph)
        rot = t * 120 * (1 if i % 2 else -1) + i * 40
        c.save(); c.translate(x, y); c.rotate(rot)
        leaf = skia.Path(); leaf.moveTo(0, -12); leaf.quadTo(10, 0, 0, 12); leaf.quadTo(-10, 0, 0, -12)
        c.drawPath(leaf, fill(rgb(AUTUMN[i % len(AUTUMN)])))
        c.restore()


def bee(c, x, y, s, t, seed=0):
    c.save(); c.translate(x, y); c.scale(s / 20, s / 20)
    wing = abs(math.sin(t * 60 + seed))
    for k in (-1, 1):
        c.drawOval(skia.Rect.MakeXYWH(-6 + k * 2, -16 - 6 * wing, 10, 14 * (0.5 + 0.5 * wing)), fill(with_alpha(rgb("#e8f6ff"), 0.85)))
    c.drawOval(skia.Rect.MakeXYWH(-12, -7, 24, 15), fill(rgb("#FFC93C")))
    for k in (-3, 3):
        c.drawRect(skia.Rect.MakeXYWH(k - 1.8, -7, 3.6, 15), fill(INK))
    c.drawOval(skia.Rect.MakeXYWH(-12, -7, 24, 15), stroke(INK, 1.6))
    c.drawCircle(11, -1, 2.2, fill(INK))
    c.restore()


def swarm(c, cx, cy, t, n=12, r=90, s=22, seed=1, spread=1.0):
    for i in range(n):
        a = t * (2.0 + hash01(seed, i)) + i * 2.1
        rr = r * (0.4 + 0.6 * hash01(seed, i, "r")) * spread
        x = cx + math.cos(a) * rr + math.sin(t * 7 + i) * 8
        y = cy + math.sin(a * 1.3) * rr * 0.6 + math.cos(t * 6 + i) * 6
        bee(c, x, y, s, t, seed=i)


def beetree(c, x, y, h, t, honey=1.0, seed=3, bees=True):
    """Big old hollow oak with a hive hole oozing honey."""
    oak(c, x, y, h, t, seed=seed, bare=0.25)
    hx, hy = x, y - h * 0.40
    c.drawOval(skia.Rect.MakeXYWH(hx - h * 0.045, hy - h * 0.07, h * 0.09, h * 0.12), fill(rgb("#2a1a0e")))
    comb = skia.Path()
    for k in range(5):
        cx = hx - h * 0.02 + (k % 2) * h * 0.03
        cy = hy - h * 0.04 + (k // 2) * h * 0.03
        for j in range(6):
            a = j / 6 * math.tau
            (comb.moveTo if j == 0 else comb.lineTo)(cx + math.cos(a) * h * 0.012, cy + math.sin(a) * h * 0.012)
        comb.close()
    c.drawPath(comb, fill(with_alpha(rgb("#F2A900"), honey)))
    if honey > 0:
        drip = (t * 0.4) % 1
        d = skia.Path(); d.moveTo(hx - h * 0.01, hy + h * 0.04); d.quadTo(hx, hy + h * 0.04 + drip * h * 0.08, hx + h * 0.01, hy + h * 0.04)
        c.drawPath(d, stroke(with_alpha(rgb("#F2A900"), honey), h * 0.012))
        c.drawCircle(hx, hy + h * 0.05 + drip * h * 0.08, h * 0.008 * (1 + drip), fill(with_alpha(rgb("#F2A900"), honey)))
    if bees:
        swarm(c, hx + h * 0.02, hy - h * 0.02, t, n=8, r=h * 0.12, s=h * 0.03, seed=seed)


def stump(c, x, y, w):
    c.drawRect(skia.Rect.MakeXYWH(x - w / 2, y - w * 0.45, w, w * 0.45), lin_grad((x - w / 2, 0), (x + w / 2, 0), [rgb("#5a3b22"), rgb("#7a5233"), rgb("#4a301c")]))
    c.drawRect(skia.Rect.MakeXYWH(x - w / 2, y - w * 0.45, w, w * 0.45), stroke(INK, 3))
    c.drawOval(skia.Rect.MakeXYWH(x - w / 2, y - w * 0.55, w, w * 0.22), fill(rgb("#d9b77c")))
    for k in range(3):
        c.drawOval(skia.Rect.MakeXYWH(x - w * 0.15 * (k + 1), y - w * 0.45 - w * 0.03 * (k + 1), w * 0.3 * (k + 1), w * 0.06 * (k + 1) + 2), stroke(with_alpha(rgb("#8a6a43"), 0.7), 2))
    c.drawOval(skia.Rect.MakeXYWH(x - w / 2, y - w * 0.55, w, w * 0.22), stroke(INK, 3))


def falling_tree(c, x, y, h, t, u, seed=7):
    """Tree toppling (u 0..1) around its base."""
    ang = 88 * ease("inq", clamp(u)) if u < 1 else 88
    c.save(); c.translate(x, y); c.rotate(ang); c.translate(-x, -y)
    beetree(c, x, y, h, t, honey=1.0, seed=seed, bees=False)
    c.restore()
    stump(c, x, y + 4, h * 0.21)


def honeyjar(c, x, y, s, t, label=True):
    c.save(); c.translate(x, y); c.scale(s / 100, s / 100)
    body = skia.Path()
    body.moveTo(-60, -90); body.cubicTo(-85, -60, -85, 60, -55, 80); body.lineTo(55, 80); body.cubicTo(85, 60, 85, -60, 60, -90); body.close()
    c.drawPath(body, lin_grad((-80, 0), (80, 0), [rgb("#E8A317"), rgb("#FFD24D"), rgb("#C77C02")]))
    c.drawPath(body, stroke(INK, 5))
    c.drawOval(skia.Rect.MakeXYWH(-45, -60, 30, 90), fill(with_alpha(rgb("#ffffff"), 0.28)))
    c.drawRRect(rrect(-66, -118, 132, 34, 10), fill(rgb("#c0392b"))); c.drawRRect(rrect(-66, -118, 132, 34, 10), stroke(INK, 5))
    for k in range(7):
        c.drawCircle(-56 + k * 19, -101, 4, fill(rgb("#ffffff")))
    drip = skia.Path(); drip.moveTo(-50, -86); drip.quadTo(-44, -60 + 8 * math.sin(t * 2), -38, -86); drip.close()
    c.drawPath(drip, fill(rgb("#F2A900")))
    if label:
        c.drawRRect(rrect(-48, -18, 96, 46, 8), fill(rgb("#fff4d6"))); c.drawRRect(rrect(-48, -18, 96, 46, 8), stroke(INK, 3))
        draw_text(c, "HONEY", 0, 14, "comic", 26, rgb("#7a4a00"), "center")
    c.restore()


def axe(c, x, y, s, ang=0.0):
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s / 100, s / 100)
    c.drawRRect(rrect(-8, -120, 16, 200, 8), fill(rgb("#a8743c"))); c.drawRRect(rrect(-8, -120, 16, 200, 8), stroke(INK, 4))
    head = path_from([(-10, -120), (60, -140), (70, -90), (-10, -90)])
    c.drawPath(head, lin_grad((0, -140), (0, -90), [rgb("#cfd6dc"), rgb("#7d868f")])); c.drawPath(head, stroke(INK, 4))
    c.restore()


def jailbars(c, x, y, w, h, t, drop=1.0):
    """Cell bars dropping in front of an actor (x, y) = bottom centre."""
    yy = y - h - (1 - ease("out", clamp(drop))) * 900
    c.drawRect(skia.Rect.MakeXYWH(x - w / 2 - 14, yy - 22, w + 28, 26), fill(rgb("#3a3f46"))); c.drawRect(skia.Rect.MakeXYWH(x - w / 2 - 14, yy - 22, w + 28, 26), stroke(INK, 3))
    for k in range(7):
        bx = x - w / 2 + k * w / 6
        c.drawRect(skia.Rect.MakeXYWH(bx - 8, yy, 16, h), lin_grad((bx - 8, 0), (bx + 8, 0), [rgb("#5b636e"), rgb("#aab4be"), rgb("#4a515b")]))
        c.drawRect(skia.Rect.MakeXYWH(bx - 8, yy, 16, h), stroke(INK, 2.5))
    c.drawRect(skia.Rect.MakeXYWH(x - w / 2 - 14, yy + h * 0.45, w + 28, 18), fill(rgb("#3a3f46")))


def tent(c, x, y, w, h, col="#e9dfc6", flag=None, t=0.0):
    p = path_from([(x - w / 2, y), (x, y - h), (x + w / 2, y)])
    c.drawPath(p, lin_grad((x - w / 2, 0), (x + w / 2, 0), [mix(rgb(col), rgb("#ffffff"), 0.2), rgb(col), mix(rgb(col), rgb("#000000"), 0.2)]))
    c.drawPath(p, stroke(INK, 4))
    door = path_from([(x - w * 0.13, y), (x, y - h * 0.62), (x + w * 0.13, y)])
    c.drawPath(door, fill(rgb("#3a2c1c")))
    c.drawLine(x, y - h, x, y - h - 30, stroke(INK, 4))
    if flag:
        fp = path_from([(x, y - h - 30), (x + 34 + 4 * math.sin(t * 8), y - h - 24), (x, y - h - 16)])
        c.drawPath(fp, fill(rgb(flag))); c.drawPath(fp, stroke(INK, 2))


def campfire(c, x, y, s, t, lit=1.0, smoke=0.0):
    for k in (-1, 1):
        c.drawLine(x - 40 * s * k, y, x + 30 * s * k, y - 20 * s, stroke(rgb("#5a3b22"), 14 * s))
    if lit > 0:
        for i in range(5):
            fx = x + (i - 2) * 12 * s
            hh = (60 + 30 * (0.5 + 0.5 * noise1(t * 4 + i * 3, i))) * s * lit
            fl = skia.Path(); fl.moveTo(fx - 16 * s, y - 6 * s)
            fl.quadTo(fx - 12 * s, y - hh * 0.6, fx + noise1(t * 5 + i, 9) * 8 * s, y - hh)
            fl.quadTo(fx + 12 * s, y - hh * 0.6, fx + 16 * s, y - 6 * s); fl.close()
            c.drawPath(fl, fill(rgb("#ff7b1c")))
        c.drawCircle(x, y - 30 * s, 120 * s, rad_grad((x, y - 30 * s), 120 * s, [with_alpha(rgb("#ffb347"), 0.35 * lit), with_alpha(rgb("#ffb347"), 0)]))
    if smoke > 0:
        for i in range(8):
            ph = (t * 0.25 + i / 8) % 1
            c.drawCircle(x + math.sin(ph * 5 + i) * 20 * s, y - 40 * s - ph * 420 * s, (14 + ph * 50) * s, fill(with_alpha(rgb("#9aa0a6"), 0.4 * smoke * (1 - ph))))


def post(c, x, y, h, t, text="BORDER?", col="#c8a06a"):
    c.drawRect(skia.Rect.MakeXYWH(x - 14, y - h, 28, h), lin_grad((x - 14, 0), (x + 14, 0), [rgb("#6b4a2b"), rgb("#8a643c")]))
    c.drawRect(skia.Rect.MakeXYWH(x - 14, y - h, 28, h), stroke(INK, 3))
    sw = math.sin(t * 2) * 2
    c.save(); c.translate(x, y - h + 40); c.rotate(-4 + sw)
    tw = text_width(text, "comic", 40)
    c.drawRRect(rrect(-tw / 2 - 22, -36, tw + 44, 62, 6), fill(rgb(col))); c.drawRRect(rrect(-tw / 2 - 22, -36, tw + 44, 62, 6), stroke(INK, 4))
    draw_text(c, text, 0, 12, "comic", 40, rgb("#3a2614"), "center")
    c.restore()


def pillar(c, x, y, h, num="IOWA | MO"):
    """Cast-iron boundary marker (1850s style)."""
    body = path_from([(x - 22, y), (x - 16, y - h), (x + 16, y - h), (x + 22, y)])
    c.drawPath(body, lin_grad((x - 22, 0), (x + 22, 0), [rgb("#2f3438"), rgb("#6c757d"), rgb("#2a2e33")]))
    c.drawPath(body, stroke(INK, 3))
    cap = path_from([(x - 22, y - h), (x, y - h - 26), (x + 22, y - h)])
    c.drawPath(cap, fill(rgb("#495057"))); c.drawPath(cap, stroke(INK, 3))


def log_cabin(c, x, y, w, h, t, smoke=True):
    for k in range(int(h / 26)):
        yy = y - (k + 1) * 26
        c.drawRRect(rrect(x - 10, yy, w + 20, 26, 13), lin_grad((0, yy), (0, yy + 26), [rgb("#9a6a3a"), rgb("#6e4826")]))
        c.drawRRect(rrect(x - 10, yy, w + 20, 26, 13), stroke(INK, 2.5))
        c.drawCircle(x - 4, yy + 13, 9, fill(rgb("#c49a5c"))); c.drawCircle(x + w + 4, yy + 13, 9, fill(rgb("#c49a5c")))
    roof = path_from([(x - 34, y - h), (x + w / 2, y - h - w * 0.42), (x + w + 34, y - h)])
    c.drawPath(roof, fill(rgb("#5a3b22"))); c.drawPath(roof, stroke(INK, 4))
    c.drawRect(skia.Rect.MakeXYWH(x + w * 0.42, y - h * 0.62, w * 0.18, h * 0.62), fill(rgb("#3b2615"))); c.drawRect(skia.Rect.MakeXYWH(x + w * 0.42, y - h * 0.62, w * 0.18, h * 0.62), stroke(INK, 3))
    c.drawRect(skia.Rect.MakeXYWH(x + w * 0.12, y - h * 0.7, w * 0.18, w * 0.14), fill(rgb("#ffe7a3"))); c.drawRect(skia.Rect.MakeXYWH(x + w * 0.12, y - h * 0.7, w * 0.18, w * 0.14), stroke(INK, 3))
    c.drawRect(skia.Rect.MakeXYWH(x + w * 0.7, y - h - w * 0.36, w * 0.12, w * 0.3), fill(rgb("#7d6a5a"))); c.drawRect(skia.Rect.MakeXYWH(x + w * 0.7, y - h - w * 0.36, w * 0.12, w * 0.3), stroke(INK, 3))
    if smoke:
        for i in range(7):
            ph = (t * 0.25 + i / 7) % 1
            c.drawCircle(x + w * 0.76 + math.sin(ph * 5 + i) * 18, y - h - w * 0.36 - ph * 300, 12 + ph * 40, fill(with_alpha(rgb("#c9ccd1"), 0.45 * (1 - ph))))


def rail_fence(c, x0, x1, y, h=90):
    for k in range(int((x1 - x0) / 120) + 1):
        px = x0 + k * 120
        c.drawLine(px, y, px + 10, y - h, stroke(rgb("#6b4a2b"), 10))
    for yy, off in ((y - h * 0.35, 0), (y - h * 0.75, 30)):
        for k in range(int((x1 - x0) / 120)):
            px = x0 + k * 120
            c.drawLine(px - 10, yy + 6, px + 130, yy - 6, stroke(rgb("#8a643c"), 9))
            c.drawLine(px - 10, yy + 6, px + 130, yy - 6, stroke(with_alpha(INK, 0.4), 2))


# ====================================================================== scenes
class Scene:
    BASE = (540, 960)

    def back(self, c, cam, t, P):
        pass

    def front(self, c, cam, t, P):
        pass


def prairie_sky(c, cam, t, mode="day", seed=1):
    if mode == "dusk":
        sun = cam.to_screen(800, 1200, 0.06)
        sky(c, "#3d4a7a", "#e9875f", "#ffcf8f", sun=(sun[0], sun[1], "#ffb36b"), sun_r=200)
        clouds(c, cam, t, seed, 6, 500, 1000, depth=0.12, speed=10, col="#ffd7c2", shade="#c9897a")
    else:
        sky(c, "#4c8fd6", "#9cc8ee", "#f0e6cc")
        clouds(c, cam, t, seed, 6, 420, 1000, depth=0.12, speed=12, col="#ffffff", shade="#d6c9b4")


class Woods(Scene):
    """Autumn frontier woods: log cabin left, bee tree centre-right. Ground y≈1640."""
    BASE = (540, 1450)

    def back(self, c, cam, t, P):
        prairie_sky(c, cam, t, P.get("sky", "day"), seed=91)
        layer(c, cam, 0.25)
        ridge(c, [(-900, 1350), (-400, 1290), (100, 1320), (600, 1280), (1100, 1310), (1800, 1340)], "#a4876a", "#c2a27c", 1400)
        for i in range(12):
            oak(c, -700 + i * 230, 1400, 260 + 60 * hash01(i, "h"), t, seed=100 + i, bare=0.2, sway=0.5)
        c.restore()
        layer(c, cam, 0.55)
        ground_band(c, -1500, 2700, 1460, 2600, "#b59a62", "#8c7448")
        for i in range(8):
            oak(c, -800 + i * 360 + hash01(i) * 80, 1500, 420 + 80 * hash01(i, "h2"), t, seed=200 + i, bare=0.15, sway=0.7)
        c.restore()
        layer(c, cam, 1.0)
        ground_band(c, -1500, 2700, 1600, 2600, "#a88b52", "#7b6238")
        for i in range(30):
            lx = -1200 + i * 130 + hash01(i, "lx") * 60
            c.drawOval(skia.Rect.MakeXYWH(lx, 1640 + hash01(i, "ly") * 220, 40, 16), fill(rgb(AUTUMN[i % len(AUTUMN)])))
        if P.get("cabin", True):
            log_cabin(c, -330, 1640, 360, 260, t)
        rail_fence(c, -1300, 2600, 1680, 80)
        if P.get("beetree", True) and not P.get("felled"):
            beetree(c, P.get("tree_x", 820), 1650, P.get("tree_h", 900), t, seed=11)
        c.restore()
        layer(c, cam, 1.0)
        falling_leaves(c, t, -400, 1500, 300, 1700, n=16)
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.15)
        grass(c, t, -1500, 2700, 2080, seed=93, h=80, col="#9a8a3a", col2="#b9a54f", density=0.05, flowers=False)
        c.restore()


class Camp(Scene):
    """Border prairie: boundary post in the middle, camps on both sides. Ground y≈1640."""
    BASE = (540, 1450)

    def back(self, c, cam, t, P):
        prairie_sky(c, cam, t, P.get("sky", "day"), seed=95)
        layer(c, cam, 0.25)
        ridge(c, [(-900, 1360), (-300, 1320), (300, 1340), (900, 1310), (1600, 1350)], "#b6a27a", "#c9b48a", 1400)
        c.restore()
        layer(c, cam, 0.5)
        ground_band(c, -1500, 2700, 1390, 2600, "#c6ae6c", "#a88f52")
        for i in range(14):
            oak(c, -900 + i * 260, 1420, 200 + 60 * hash01(i, "c"), t, seed=300 + i, bare=0.35, sway=0.4)
        c.restore()
        layer(c, cam, 1.0)
        ground_band(c, -1500, 2700, 1560, 2600, "#b89d5c", "#8a7040")
        left = P.get("left_camp", True)
        right = P.get("right_camp", True)
        if left:
            for i, (tx, ts) in enumerate([(-560, 1.0), (-300, 0.85), (-80, 0.75)]):
                tent(c, tx, 1600, 260 * ts, 190 * ts, flag="#2A9D8F" if i == 0 else None, t=t)
            campfire(c, -200, 1660, 0.9, t, lit=1.0, smoke=0.6)
        if right:
            for i, (tx, ts) in enumerate([(1160, 0.75), (1380, 0.85), (1640, 1.0)]):
                tent(c, tx, 1600, 260 * ts, 190 * ts, flag="#F77F00" if i == 2 else None, t=t)
            campfire(c, 1260, 1660, 0.9, t, lit=P.get("right_fire", 1.0), smoke=P.get("right_smoke", 0.6))
        post(c, 540, 1680, 300, t, text=P.get("post_text", "BORDER?"))
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.15)
        grass(c, t, -1500, 2700, 2090, seed=97, h=90, col="#a08f3a", col2="#c2ad55", density=0.05, flowers=False)
        c.restore()


class Office(Scene):
    """1830s governor's office. Desk top y≈1600; wall map left; window right."""
    BASE = (540, 1430)

    def back(self, c, cam, t, P):
        layer(c, cam, 1.0)
        tone = P.get("tone", "#e8d9b8")
        c.drawRect(skia.Rect.MakeLTRB(-900, -300, 2100, 1900), lin_grad((0, 500), (0, 1700), [rgb(tone), mix(rgb(tone), rgb("#000000"), 0.15)]))
        for i in range(-10, 26):
            c.drawLine(i * 120, 1180, i * 120, 1900, stroke(with_alpha(rgb("#6b4a2b"), 0.35), 5))
        c.drawRect(skia.Rect.MakeLTRB(-900, 1170, 2100, 1190), fill(rgb("#6b4a2b")))
        # framed map on the wall
        c.drawRect(skia.Rect.MakeXYWH(-160, 600, 520, 420), fill(rgb("#efe2c0")))
        c.drawRect(skia.Rect.MakeXYWH(-160, 600, 520, 420), stroke(rgb("#7a5233"), 18))
        river = smooth_path([(250, 600), (230, 720), (270, 820), (240, 920), (280, 1020)], close=False)
        c.drawPath(river, stroke(rgb("#5aa9e6"), 8))
        c.drawLine(-150, 830, 250, 830, stroke(rgb("#b23a3a"), 5))
        dl = stroke(rgb("#2a7d2e"), 5); dl.setPathEffect(skia.DashPathEffect.Make([18, 12], 0))
        c.drawLine(-150, 770, 250, 770, dl)
        draw_text(c, "?", 50, 820, "comic", 70, rgb("#b23a3a"), "center")
        # window
        c.drawRect(skia.Rect.MakeXYWH(760, 560, 360, 460), lin_grad((0, 560), (0, 1020), [rgb("#9cc8ee"), rgb("#f0e6cc")]))
        for i in range(4):
            oak(c, 790 + i * 100, 1020, 170, t, seed=400 + i, bare=0.3, sway=0.6)
        c.drawRect(skia.Rect.MakeXYWH(760, 560, 360, 460), stroke(rgb("#f6efe0"), 20))
        c.drawLine(940, 560, 940, 1020, stroke(rgb("#f6efe0"), 12))
        c.restore()

    def front(self, c, cam, t, P):
        layer(c, cam, 1.0)
        c.drawRect(skia.Rect.MakeLTRB(-900, 1600, 2100, 2600), lin_grad((0, 1600), (0, 2000), [rgb("#6b4529"), rgb("#3e2715")]))
        c.drawRect(skia.Rect.MakeLTRB(-900, 1590, 2100, 1620), fill(rgb("#8f6240")))
        # candle + inkwell + quill + paper
        cx = 180
        c.drawRect(skia.Rect.MakeXYWH(cx - 14, 1490, 28, 100), fill(rgb("#f5ecd2"))); c.drawRect(skia.Rect.MakeXYWH(cx - 14, 1490, 28, 100), stroke(INK, 3))
        fl = 0.8 + 0.2 * math.sin(t * 20)
        c.drawOval(skia.Rect.MakeXYWH(cx - 9, 1450 - 10 * fl, 18, 40 * fl), fill(rgb("#ffb21c")))
        c.drawCircle(cx, 1470, 120, rad_grad((cx, 1470), 120, [with_alpha(rgb("#ffd27a"), 0.35), with_alpha(rgb("#ffd27a"), 0)]))
        c.drawRRect(rrect(cx - 40, 1586, 80, 12, 6), fill(rgb("#c9a227")))
        pr = skia.Rect.MakeXYWH(560, 1556, 260, 40)
        c.save(); c.rotate(-2)
        c.drawRect(pr, fill(rgb("#f6f0de"))); c.drawRect(pr, stroke(INK, 2))
        c.restore()
        c.drawRRect(rrect(880, 1550, 50, 44, 10), fill(rgb("#20242b")))
        q = skia.Path(); q.moveTo(905, 1552); q.quadTo(940, 1460, 990, 1420)
        c.drawPath(q, stroke(rgb("#f4f1ea"), 10)); c.drawPath(q, stroke(with_alpha(INK, 0.6), 2))
        c.restore()


class Court(Scene):
    """1849 Supreme Court: marble columns, raised bench with 9 seats. Bench top y≈1240, floor y≈1700."""
    BASE = (540, 1300)

    def back(self, c, cam, t, P):
        layer(c, cam, 1.0)
        c.drawRect(skia.Rect.MakeLTRB(-900, -300, 2100, 2600), lin_grad((0, 300), (0, 1700), [rgb("#2e2a3a"), rgb("#4a4458")]))
        for i in range(-3, 9):
            x = i * 200 - 60
            c.drawRect(skia.Rect.MakeXYWH(x, 300, 80, 1000), lin_grad((x, 0), (x + 80, 0), [rgb("#cfc8bb"), rgb("#f2ede4"), rgb("#bcb4a6")]))
            for k in range(5):
                c.drawLine(x + 12 + k * 14, 300, x + 12 + k * 14, 1300, stroke(with_alpha(rgb("#8f8778"), 0.4), 2))
        c.drawRect(skia.Rect.MakeLTRB(-900, 240, 2100, 310), fill(rgb("#d9d1c3")))
        # bench
        c.drawRect(skia.Rect.MakeLTRB(-900, 1240, 2100, 1480), lin_grad((0, 1240), (0, 1480), [rgb("#6b4529"), rgb("#3e2715")]))
        c.drawRect(skia.Rect.MakeLTRB(-900, 1230, 2100, 1252), fill(rgb("#8f6240")))
        for i in range(9):
            x = 100 + i * 110
            c.drawRRect(rrect(x - 46, 940, 92, 210, 34), fill(rgb("#5a1f26"))); c.drawRRect(rrect(x - 46, 940, 92, 210, 34), stroke(INK, 3))
        c.drawRect(skia.Rect.MakeLTRB(-900, 1480, 2100, 2600), lin_grad((0, 1480), (0, 2000), [rgb("#8a7a63"), rgb("#5c4f3d")]))
        c.restore()

    def front(self, c, cam, t, P):
        pass


SCENES = dict(woods=Woods(), camp=Camp(), office=Office(), court=Court())


# ====================================================================== camera-anchored props
def _path_pos(p, u, dur):
    pts = p["path"]
    f = clamp(u / p.get("travel", dur))
    if p.get("ease"):
        f = ease(p["ease"], f)
    n = len(pts) - 1
    i = min(n - 1, int(f * n))
    lf = f * n - i
    return lerp(pts[i][0], pts[i + 1][0], lf), lerp(pts[i][1], pts[i + 1][1], lf), (1 if pts[i + 1][0] >= pts[i][0] else -1)


def draw_cam_prop(c, pr, t, cam):
    k, p = pr["kind"], pr["p"]
    u = t - pr["t0"]
    dur = max(1e-3, pr["t1"] - pr["t0"])
    pop = 1.0 if pr["instant"] or not p.get("pop", True) else ease_out_back(clamp(u / 0.3), 2.4)
    if k == "beetree":
        fall_at = p.get("fall_at")
        if fall_at is not None and u >= fall_at:
            falling_tree(c, p["x"], p["y"], p["h"], t, (u - fall_at) / p.get("fall_dur", 0.6), seed=p.get("seed", 7))
        else:
            sh = 0.0
            if p.get("chop_at") is not None:
                for ct in p["chop_at"]:
                    d = u - ct
                    if 0 <= d < 0.18:
                        sh = math.sin(d * 90) * 10 * (1 - d / 0.18)
            c.save(); c.translate(sh, 0)
            beetree(c, p["x"], p["y"], p["h"], t, seed=p.get("seed", 7), bees=p.get("bees", True))
            c.restore()
    elif k == "stump":
        stump(c, p["x"], p["y"], p.get("w", 160))
    elif k == "swarm":
        if "path" in p:
            x, y, _ = _path_pos(p, u, dur)
        else:
            x, y = p["x"], p["y"]
        swarm(c, x, y, t, n=p.get("n", 14), r=p.get("r", 110), s=p.get("s", 26), seed=p.get("seed", 2), spread=pop)
    elif k == "honeyjar":
        x, y = p.get("x", 540), p.get("y", 1500)
        if p.get("fall"):
            f = clamp(u / 0.5)
            y = lerp(y - 900, y, ease("out", f)) - abs(math.sin(f * 7)) * 40 * (1 - f)
        if "path" in p:
            x, y, _ = _path_pos(p, u, dur)
        c.save(); c.translate(x, y); c.scale(pop, pop); c.rotate(p.get("rot", 0) + (math.sin(t * 3) * 4 if p.get("wobble") else 0)); c.translate(-x, -y)
        honeyjar(c, x, y, p.get("s", 100), t, label=p.get("label", True))
        c.restore()
    elif k == "axe":
        x, y = p["x"], p["y"]
        ang = p.get("ang", -30)
        if p.get("chop_at") is not None:
            for ct in p["chop_at"]:
                d = u - ct
                if -0.18 <= d < 0:
                    ang = lerp(-80, 30, ease("inq", (d + 0.18) / 0.18))
                elif 0 <= d < 0.12:
                    ang = 30
        axe(c, x, y, p.get("s", 100), ang)
    elif k == "chips":
        for ct in p.get("hits", [0.0]):
            d = u - ct
            if 0 <= d < 0.6:
                for i in range(8):
                    a = -math.pi / 2 + (hash01(ct, i) - 0.5) * 2.4
                    v = 500 + 300 * hash01(ct, i, "v")
                    x = p["x"] + math.cos(a) * v * d
                    y = p["y"] + math.sin(a) * v * d + 1400 * d * d
                    c.save(); c.translate(x, y); c.rotate(d * 900 + i * 40)
                    c.drawRect(skia.Rect.MakeXYWH(-10, -5, 20, 10), fill(rgb("#d9b77c"))); c.drawRect(skia.Rect.MakeXYWH(-10, -5, 20, 10), stroke(INK, 1.5))
                    c.restore()
    elif k == "jailbars":
        jailbars(c, p["x"], p["y"], p.get("w", 300), p.get("h", 320), t, drop=clamp(u / 0.35))
    elif k == "pillar":
        x, y = p["x"], p["y"]
        c.save(); c.translate(x, y); c.scale(pop, pop); c.translate(-x, -y)
        pillar(c, x, y, p.get("h", 200))
        c.restore()
    elif k == "post":
        post(c, p["x"], p["y"], p.get("h", 300), t, text=p.get("text", "BORDER?"))
    elif k == "gavel":
        x, y = p["x"], p["y"]
        ang = -40
        for ct in p.get("bang_at", [0.0]):
            d = u - ct
            if -0.15 <= d < 0:
                ang = lerp(-60, 10, ease("inq", (d + 0.15) / 0.15))
            elif 0 <= d < 0.1:
                ang = 10
        c.save(); c.translate(x, y); c.rotate(ang); c.scale(p.get("s", 1.0), p.get("s", 1.0))
        c.drawRRect(rrect(-8, -10, 16, 170, 8), fill(rgb("#7a5233"))); c.drawRRect(rrect(-8, -10, 16, 170, 8), stroke(INK, 3))
        c.drawRRect(rrect(-60, -50, 120, 50, 14), fill(rgb("#8f6240"))); c.drawRRect(rrect(-60, -50, 120, 50, 14), stroke(INK, 4))
        c.restore()
        c.drawRRect(rrect(x - 90, y + 150, 180, 30, 10), fill(rgb("#5a3b22"))); c.drawRRect(rrect(x - 90, y + 150, 180, 30, 10), stroke(INK, 3))
    elif k == "tumbleweed":
        x, y, _ = _path_pos(p, u, dur)
        r = p.get("r", 60)
        y -= abs(math.sin(u * 6)) * 40
        c.save(); c.translate(x, y); c.rotate(u * 400)
        for i in range(10):
            a = i / 10 * math.pi
            c.drawOval(skia.Rect.MakeXYWH(-r, -r * 0.45, 2 * r, 0.9 * r), stroke(rgb("#9a7a45"), 4))
            c.rotate(18)
        c.restore()
    elif k == "speech_lines":
        x, y = p["x"], p["y"]
        for i in range(3):
            a = -0.6 + i * 0.6
            l0, l1 = 60 + 10 * math.sin(t * 20 + i), 120 + 10 * math.sin(t * 20 + i)
            c.drawLine(x + math.cos(a) * l0, y + math.sin(a) * l0, x + math.cos(a) * l1, y + math.sin(a) * l1, stroke(INK, 7))
    else:
        raise KeyError(f"unknown cam prop {k}")
