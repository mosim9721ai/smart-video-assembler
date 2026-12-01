"""Reusable vector scenery: sky, clouds, mountains, sea, gulls, grass, houses. All in world units."""
import math
import skia
from .draw import (fill, stroke, rgb, lerp, clamp, hash01, noise1, path_from, smooth_path, lin_grad, rad_grad,
                   blur, mix, with_alpha, W, H)

INK = rgb("#1b1b22")


class Cam:
    """Virtual camera. Parallax layers are anchored to `base` (the scene's authoring camera), so at rest
    every depth lines up exactly as authored in world coordinates."""
    def __init__(self, x=540, y=960, z=1.0, rot=0.0, shake=(0, 0), base=(540, 960)):
        self.x, self.y, self.z, self.rot, self.shake = x, y, z, rot, shake
        self.bx, self.by = base

    def apply(self, c, depth=1.0):
        z = self.z ** depth
        cx = self.bx + (self.x - self.bx) * depth
        cy = self.by + (self.y - self.by) * depth
        c.translate(540 + self.shake[0] * depth, 960 + self.shake[1] * depth)
        c.scale(z, z)
        if self.rot:
            c.rotate(self.rot * depth)
        c.translate(-cx, -cy)

    def to_screen(self, x, y, depth=1.0):
        z = self.z ** depth
        cx = self.bx + (self.x - self.bx) * depth
        cy = self.by + (self.y - self.by) * depth
        a = math.radians(self.rot * depth)
        dx, dy = (x - cx) * z, (y - cy) * z
        return (540 + dx * math.cos(a) - dy * math.sin(a) + self.shake[0], 960 + dx * math.sin(a) + dy * math.cos(a) + self.shake[1])


def layer(c, cam, depth):
    c.save()
    cam.apply(c, depth)


def sky(c, top, mid, bottom, sun=None, sun_r=260):
    """Screen-space sky gradient (fills everything)."""
    c.drawRect(skia.Rect.MakeLTRB(-50, -50, W + 50, H + 50),
               lin_grad((0, 0), (0, H), [rgb(top), rgb(mid), rgb(bottom)], [0, 0.55, 1]))
    if sun:
        x, y, col = sun
        c.drawCircle(x, y, sun_r * 3, rad_grad((x, y), sun_r * 3, [with_alpha(rgb(col), 0.55), with_alpha(rgb(col), 0)]))
        c.drawCircle(x, y, sun_r * 0.32, fill(with_alpha(rgb("#fff6dc"), 0.95)))


def cloud(c, x, y, s, col="#ffffff", shade="#c9d6e6", alpha=1.0, seed=0):
    puffs = []
    n = 6 + int(hash01(seed, "n") * 3)
    for i in range(n):
        px = x + (i - n / 2) * 0.32 * s + (hash01(seed, i, "x") - 0.5) * 0.15 * s
        py = y - (0.12 + 0.25 * math.sin(i / (n - 1) * math.pi)) * s + (hash01(seed, i, "y") - 0.5) * 0.08 * s
        pr = (0.20 + 0.18 * math.sin(i / (n - 1) * math.pi) + 0.06 * hash01(seed, i, "r")) * s
        puffs.append((px, py, pr))
    p = skia.Path()
    for px, py, pr in puffs:
        p.addCircle(px, py, pr)
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x - n * 0.17 * s, y - 0.18 * s, x + n * 0.17 * s, y + 0.06 * s), 0.12 * s, 0.12 * s))
    sp = lin_grad((0, y - 0.6 * s), (0, y + 0.06 * s), [with_alpha(rgb(col), alpha), with_alpha(rgb(shade), alpha)])
    c.drawPath(p, sp)


def clouds(c, cam, t, seed, n, y0, y1, depth=0.2, speed=8.0, s0=180, s1=320, col="#ffffff", shade="#c9d6e6",
           alpha=0.95, x0=-900, x1=2000):
    layer(c, cam, depth)
    span = x1 - x0
    for i in range(n):
        s = lerp(s0, s1, hash01(seed, i, "s"))
        x = x0 + ((hash01(seed, i, "x") * span + t * speed * (0.6 + 0.8 * hash01(seed, i, "v"))) % span)
        y = lerp(y0, y1, hash01(seed, i, "y"))
        cloud(c, x, y, s, col, shade, alpha, seed=(seed, i))
    c.restore()


def ridge(c, pts, top_col, bot_col, y_bottom, snow=None, outline=None):
    """Mountain ridge from a list of (x, y) points, filled down to y_bottom."""
    path = smooth_path(pts, close=False, tension=0.35)
    path.lineTo(pts[-1][0], y_bottom)
    path.lineTo(pts[0][0], y_bottom)
    path.close()
    ymin = min(p[1] for p in pts)
    c.drawPath(path, lin_grad((0, ymin), (0, y_bottom), [rgb(top_col), rgb(bot_col)]))
    if snow:
        sy, scol = snow
        c.save()
        c.clipPath(path, doAntiAlias=True)
        jag = [(x, sy + 18 * math.sin(x * 0.045) + 12 * math.sin(x * 0.13)) for x in range(int(pts[0][0]), int(pts[-1][0]) + 20, 20)]
        sp = path_from([(pts[0][0], ymin - 50)] + jag + [(pts[-1][0], ymin - 50)])
        c.drawPath(sp, fill(with_alpha(rgb(scol), 0.92)))
        c.restore()
    if outline:
        c.drawPath(smooth_path(pts, close=False, tension=0.35), stroke(rgb(outline), 3))


def sea(c, t, x0, x1, y0, y1, top, bottom, lines=10, line_col="#ffffff", line_a=0.35, sparkle=True, seed=1):
    c.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), lin_grad((0, y0), (0, y1), [rgb(top), rgb(bottom)]))
    for i in range(lines):
        u = (i + 0.5) / lines
        y = lerp(y0, y1, u ** 1.4)
        amp = lerp(2, 9, u)
        wl = lerp(60, 180, u)
        p = skia.Path()
        first = True
        for xx in range(int(x0), int(x1) + 30, 24):
            yy = y + math.sin(xx / wl * 6.28 + t * (1.2 + u) + i * 1.7) * amp
            if first:
                p.moveTo(xx, yy); first = False
            else:
                p.lineTo(xx, yy)
        pa = stroke(with_alpha(rgb(line_col), line_a * (0.4 + 0.6 * u)), lerp(1.5, 4, u))
        pa.setPathEffect(skia.DashPathEffect.Make([lerp(30, 90, u), lerp(40, 120, u)], (i * 37 + t * 20 * (1 + u)) % 500))
        c.drawPath(p, pa)
    if sparkle:
        for i in range(26):
            x = lerp(x0, x1, hash01(seed, i, "sx"))
            y = lerp(y0, y1, hash01(seed, i, "sy") ** 1.5)
            tw = 0.5 + 0.5 * math.sin(t * (3 + 3 * hash01(seed, i)) + i)
            if tw > 0.7:
                r = (tw - 0.7) * 20 * lerp(0.4, 1.2, (y - y0) / max(1, y1 - y0))
                c.drawLine(x - r, y, x + r, y, stroke(with_alpha(rgb("#ffffff"), 0.8), 2))
                c.drawLine(x, y - r * 0.5, x, y + r * 0.5, stroke(with_alpha(rgb("#ffffff"), 0.6), 1.5))


def gull(c, x, y, s, t, seed=0):
    f = math.sin(t * 9 + hash01(seed) * 6)
    p = skia.Path()
    p.moveTo(x - s, y - f * s * 0.35)
    p.quadTo(x - s * 0.45, y - s * 0.55 - f * s * 0.2, x, y)
    p.quadTo(x + s * 0.45, y - s * 0.55 - f * s * 0.2, x + s, y - f * s * 0.35)
    c.drawPath(p, stroke(rgb("#2a2d36"), s * 0.16))


def gulls(c, cam, t, seed, n, x0, x1, y0, y1, depth=0.5, speed=40, s=26):
    layer(c, cam, depth)
    span = x1 - x0
    for i in range(n):
        x = x0 + ((hash01(seed, i) * span + t * speed * (0.7 + 0.6 * hash01(seed, i, "v"))) % span)
        y = lerp(y0, y1, hash01(seed, i, "y")) + math.sin(t * 0.8 + i) * 18
        gull(c, x, y, s * (0.7 + 0.6 * hash01(seed, i, "s")), t, seed=(seed, i))
    c.restore()


def grass(c, t, x0, x1, y, seed=3, h=60, density=0.09, col="#4f8a3a", col2="#78b04f", flowers=True, wind=1.0):
    n = int((x1 - x0) * density)
    for i in range(n):
        x = x0 + (x1 - x0) * hash01(seed, i)
        hh = h * (0.5 + 0.8 * hash01(seed, i, "h"))
        sway = math.sin(t * 2.0 * wind + x * 0.01) * 0.25 * hh * wind
        p = skia.Path()
        w = 5 + 4 * hash01(seed, i, "w")
        p.moveTo(x - w, y)
        p.quadTo(x - w * 0.3 + sway * 0.4, y - hh * 0.6, x + sway, y - hh)
        p.quadTo(x + w * 0.3 + sway * 0.4, y - hh * 0.6, x + w, y)
        p.close()
        c.drawPath(p, fill(rgb(col if hash01(seed, i, "c") < 0.5 else col2)))
    if flowers:
        for i in range(int(n * 0.12)):
            x = x0 + (x1 - x0) * hash01(seed, i, "f")
            yy = y - 20 - 25 * hash01(seed, i, "fy")
            sway = math.sin(t * 2.0 + x * 0.01) * 6
            colf = ["#ffffff", "#ffd23f", "#e86fb0", "#a98bff"][int(hash01(seed, i, "fc") * 4)]
            c.drawLine(x, y, x + sway, yy, stroke(rgb("#3d6e2c"), 3))
            for k in range(5):
                a = k * 1.2566
                c.drawCircle(x + sway + math.cos(a) * 6, yy + math.sin(a) * 6, 5, fill(rgb(colf)))
            c.drawCircle(x + sway, yy, 4, fill(rgb("#ffb21c")))


def corrugated_house(c, x, y, w, h, wall, roof, trim="#ffffff", windows=2, floors=1, door=True, lit=0.0,
                     chimney=True, seed=0, roof_h=None):
    """x = left, y = ground. Reykjavík corrugated-iron house with pitched roof."""
    rh = roof_h or w * 0.36
    body = skia.Rect.MakeLTRB(x, y - h, x + w, y)
    c.drawRect(body, fill(rgb(wall)))
    # corrugation lines
    for i in range(int(w / 9)):
        xx = x + 4 + i * 9
        c.drawLine(xx, y - h + 2, xx, y - 2, stroke(with_alpha(mix(rgb(wall), rgb("#000000"), 0.25), 0.35), 2))
    c.drawRect(body, stroke(INK, 3))
    if chimney:
        c.drawRect(skia.Rect.MakeLTRB(x + w * 0.68, y - h - rh * 0.95, x + w * 0.78, y - h - rh * 0.35), fill(rgb("#8a5a44")))
        c.drawRect(skia.Rect.MakeLTRB(x + w * 0.68, y - h - rh * 0.95, x + w * 0.78, y - h - rh * 0.35), stroke(INK, 3))
    rp = path_from([(x - 14, y - h + 4), (x + w / 2, y - h - rh), (x + w + 14, y - h + 4)])
    c.drawPath(rp, fill(rgb(roof)))
    for i in range(1, 6):
        u = i / 6
        c.drawLine(lerp(x - 14, x + w / 2, u), lerp(y - h + 4, y - h - rh, u), lerp(x + w + 14, x + w / 2, u),
                   lerp(y - h + 4, y - h - rh, u), stroke(with_alpha(mix(rgb(roof), rgb("#000000"), 0.3), 0.5), 2))
    c.drawPath(rp, stroke(INK, 3))
    fh = h / floors
    for f in range(floors):
        for k in range(windows):
            ww, wh = w * 0.18, fh * 0.42
            wx = x + w * (k + 0.5) / windows - ww / 2
            if door and f == 0 and k == windows // 2 and windows % 2 == 1:
                continue
            wy = y - fh * (f + 1) + fh * 0.22
            glow = lit * (0.6 + 0.4 * hash01(seed, f, k))
            c.drawRect(skia.Rect.MakeXYWH(wx, wy, ww, wh), fill(mix(rgb("#30435a"), rgb("#ffd98a"), glow)))
            c.drawRect(skia.Rect.MakeXYWH(wx, wy, ww, wh), stroke(rgb(trim), 5))
            c.drawLine(wx + ww / 2, wy, wx + ww / 2, wy + wh, stroke(rgb(trim), 3))
            c.drawLine(wx, wy + wh / 2, wx + ww, wy + wh / 2, stroke(rgb(trim), 3))
    if door:
        dw, dh = w * 0.16, h / floors * 0.62
        dx = x + w * 0.5 - dw / 2 if windows % 2 == 1 else x + w * 0.08
        c.drawRect(skia.Rect.MakeXYWH(dx, y - dh, dw, dh), fill(rgb("#6b3e2a")))
        c.drawRect(skia.Rect.MakeXYWH(dx, y - dh, dw, dh), stroke(INK, 3))
        c.drawCircle(dx + dw * 0.8, y - dh * 0.5, 3.5, fill(rgb("#e3b341")))


def ground_band(c, x0, x1, y0, y1, top, bottom):
    c.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), lin_grad((0, y0), (0, y1), [rgb(top), rgb(bottom)]))
