"""Dogger Bank 1904 ground scenes, all procedural (generic period silhouettes, no lettering or insignia).

Scenes:
  versus : argument stage split in two team colours, a jagged glowing seam, halftone, a heavy table
           (table top y≈1385); P: banner (text), papers (bool)
  bridge : a warship's open bridge at sea. P: day (False = moonlit night), alarm=(t0, t1) red alert pulse,
           funnel colour, beam (searchlight sweep), smoke (enemy smoke on the horizon, day)
  statue : a memorial plaza in Hull: a bronze countryball skipper (souwester) on a stone plinth, flowers
Props (scene coords): ghostboats (imagined torpedo boats on the horizon), telegraph (wireless key with sparks
and radio arcs), zflag (signal flag hoisted up a halyard), coins (falling coins burst).
"""
import math
import skia
from .draw import (W, H, fill, stroke, rgb, with_alpha, clamp, lerp, ease, smooth, ease_out_back, lin_grad, rad_grad,
                   rrect, blur, draw_text, text_width, path_from, smooth_path, hash01, mix, noise1)
from .scenery import layer, sky, clouds, sea, gulls
from .actors import draw_actor, POSES

INK = rgb("#0f1117")


class Scene:
    BASE = (540, 960)

    def back(self, c, cam, t, P):
        pass

    def front(self, c, cam, t, P):
        pass


# ====================================================================== versus
class Versus(Scene):
    BASE = (540, 1150)

    def back(self, c, cam, t, P):
        L1, L2 = rgb(P.get("left", "#173d74")), rgb(P.get("right", "#6a1824"))
        c.drawRect(skia.Rect.MakeLTRB(-60, -60, W + 60, H + 60), fill(rgb("#0a0f1c")))
        layer(c, cam, 0.3)
        seam = []
        for i in range(13):
            y = -300 + i * 230
            x = 540 + (60 if i % 2 else -60) + 25 * math.sin(t * 3 + i)
            seam.append((x, y))
        left = path_from([(-900, -400)] + seam + [(-900, 2600)])
        right = path_from([(1980, -400)] + seam + [(1980, 2600)])
        c.drawPath(left, lin_grad((0, 0), (0, 1900), [mix(L1, rgb("#ffffff"), 0.12), L1, mix(L1, rgb("#000000"), 0.45)]))
        c.drawPath(right, lin_grad((0, 0), (0, 1900), [mix(L2, rgb("#ffffff"), 0.12), L2, mix(L2, rgb("#000000"), 0.45)]))
        for side, col in ((-1, L1), (1, L2)):            # halftone dots fading toward the seam
            for i in range(14):
                for j in range(26):
                    x = 540 + side * (40 + i * 46)
                    y = -100 + j * 80 + (i % 2) * 40
                    rr = 3 + 9 * (i / 14)
                    c.drawCircle(x, y, rr, fill(with_alpha(mix(col, rgb("#ffffff"), 0.35), 0.18)))
        sp = path_from(seam, close=False)
        for wpx, al in ((70, 0.10), (34, 0.22), (14, 0.6)):
            c.drawPath(sp, stroke(with_alpha(rgb("#ffe7a3"), al * (0.85 + 0.15 * math.sin(t * 20))), wpx))
        c.drawPath(sp, stroke(rgb("#fffaf0"), 5))
        for i in range(10):                               # sparks off the seam
            ph = (t * 1.6 + hash01(i, "vs")) % 1.0
            k = int(hash01(i, "vk") * 11)
            x0, y0 = seam[k]
            an = hash01(i, "va", int(t * 1.6 + hash01(i, "vs"))) * math.tau
            c.drawCircle(x0 + math.cos(an) * 160 * ph, y0 + math.sin(an) * 160 * ph, 7 * (1 - ph), fill(with_alpha(rgb("#ffe08a"), 1 - ph)))
        c.restore()
        if P.get("banner"):
            layer(c, cam, 0.55)
            tw = text_width(P["banner"], "cap", 64) + 90
            c.drawRRect(rrect(540 - tw / 2, 330, tw, 104, 22), fill(with_alpha(rgb("#0b1222"), 0.88)))
            c.drawRRect(rrect(540 - tw / 2, 330, tw, 104, 22), stroke(rgb("#FFD45A"), 4))
            draw_text(c, P["banner"], 540, 405, "cap", 64, rgb("#FFD45A"), "center", spacing=3)
            c.restore()
        layer(c, cam, 1.0)
        for x in (180, 900):                              # two spot pools on the floor
            c.drawOval(skia.Rect.MakeLTRB(x - 300, 1300, x + 300, 1460), fill(with_alpha(rgb("#ffffff"), 0.10)))
        c.restore()

    def front(self, c, cam, t, P):
        if not P.get("table", True):
            return
        layer(c, cam, 1.0)
        top = skia.Rect.MakeLTRB(-260, 1372, 1340, 1418)
        c.drawRect(skia.Rect.MakeLTRB(-260, 1418, 1340, 1760), lin_grad((0, 1418), (0, 1760), [rgb("#5b3a20"), rgb("#2e1c0e")]))
        for i in range(-2, 12):
            c.drawLine(i * 120, 1430, i * 120 + 30, 1750, stroke(with_alpha(rgb("#000000"), 0.18), 3))
        c.drawRect(top, lin_grad((0, 1372), (0, 1418), [rgb("#b07a46"), rgb("#7a4e28")]))
        c.drawLine(-260, 1372, 1340, 1372, stroke(rgb("#e2b47a"), 4))
        c.drawLine(-260, 1418, 1340, 1418, stroke(INK, 4))
        if P.get("papers"):
            for i, (x, rot) in enumerate(((330, -8), (420, 5), (700, -4))):
                c.save(); c.translate(x, 1380); c.rotate(rot)
                c.drawRect(skia.Rect.MakeXYWH(-70, -22, 140, 36), fill(rgb("#f4eedc")))
                c.drawRect(skia.Rect.MakeXYWH(-70, -22, 140, 36), stroke(INK, 2))
                for j in range(3):
                    c.drawLine(-55, -12 + j * 9, 50, -12 + j * 9, stroke(rgb("#9a9180"), 2))
                c.restore()
        c.restore()


# ====================================================================== bridge (night / day)
def stars(c, t, n=110, seed=3, y1=1000):
    for i in range(n):
        x = hash01(i, seed, "x") * 1200 - 60
        y = hash01(i, seed, "y") * y1
        tw = 0.55 + 0.45 * math.sin(t * (1.5 + 2 * hash01(i, "tw")) + i)
        c.drawCircle(x, y, 1.2 + 2.2 * hash01(i, "r"), fill(with_alpha(rgb("#ffffff"), 0.75 * tw)))


def side_tboat(c, x, y, L, col="#24262c", alpha=1.0):
    u = L / 100
    hull = path_from([(-50 * u, 0), (-50 * u, -6 * u), (40 * u, -6 * u), (50 * u, -9 * u), (44 * u, 0)])
    c.drawPath(hull, fill(with_alpha(rgb(col), alpha)))
    for fx in (-12, 6):
        c.drawRect(skia.Rect.MakeLTRB(x * 0 + fx * u, -16 * u, (fx + 5) * u, -6 * u), fill(with_alpha(rgb(col), alpha)))
    c.drawRect(skia.Rect.MakeLTRB(18 * u, -12 * u, 28 * u, -6 * u), fill(with_alpha(rgb(col), alpha)))


class Bridge(Scene):
    BASE = (540, 1200)

    def back(self, c, cam, t, P):
        day = P.get("day", False)
        if day:
            sky(c, "#7ea6c6", "#b4cddc", "#dde6ea", sun=(860, 300, "#fff1c9"), sun_r=200)
            clouds(c, cam, t, 41, 6, 200, 760, depth=0.1, speed=12, col="#f1f4f6", shade="#b8c4cf", alpha=0.85)
        else:
            sky(c, "#03060f", "#0b1730", "#1b2c4d")
            layer(c, cam, 0.05)
            stars(c, t)
            mx, my = 830, 300
            c.drawCircle(mx, my, 420, rad_grad((mx, my), 420, [with_alpha(rgb("#9fb4e6"), 0.30), with_alpha(rgb("#9fb4e6"), 0)]))
            c.drawCircle(mx, my, 70, fill(rgb("#f3f1e4")))
            c.drawCircle(mx + 22, my - 10, 16, fill(rgb("#e1ddc8"))); c.drawCircle(mx - 18, my + 20, 10, fill(rgb("#e1ddc8")))
            c.restore()
        layer(c, cam, 0.35)
        hz = 1130
        if day:
            sea(c, t * 1.2, -1400, 2600, hz, 2600, "#6f8ea3", "#2c4a60", lines=14, seed=43, line_col="#eef4f7")
            if P.get("smoke"):
                for i in range(5):
                    x = 560 + i * 110
                    for j in range(7):
                        ph = (t * 0.15 + j / 7) % 1
                        c.drawCircle(x + ph * 60, hz - 8 - ph * 260, 18 + 40 * ph, fill(with_alpha(rgb("#4a4c52"), 0.35 * (1 - ph))))
                    c.save(); c.translate(x, hz + 2); side_tboat(c, 0, 0, 70, "#3b3f46"); c.restore()
        else:
            sea(c, t * 1.0, -1400, 2600, hz, 2600, "#14223d", "#050a16", lines=12, seed=44, line_col="#9fb4e6", line_a=0.18)
            for i in range(26):                           # moon glitter path
                y = hz + 10 + i * i * 1.3
                w = 30 + i * 9
                xx = 830 + math.sin(t * 2 + i * 1.7) * (8 + i)
                c.drawOval(skia.Rect.MakeXYWH(xx - w / 2, y, w, 4 + i * 0.25), fill(with_alpha(rgb("#dfe6ff"), 0.30 * (1 - i / 26))))
        c.restore()
        if P.get("beam", not day):                        # searchlight sweeping the sea
            layer(c, cam, 0.6)
            sx, sy = 170, 1330
            ang = math.radians(-14 + 12 * math.sin(t * 0.9))
            Lb = 1500
            beam = path_from([(sx, sy), (sx + math.cos(ang - 0.07) * Lb, sy + math.sin(ang - 0.07) * Lb),
                              (sx + math.cos(ang + 0.07) * Lb, sy + math.sin(ang + 0.07) * Lb)])
            g = skia.Paint(AntiAlias=True)
            g.setShader(skia.GradientShader.MakeRadial(skia.Point(sx, sy), Lb, [with_alpha(rgb("#fffbe6"), 0.55),
                        with_alpha(rgb("#e8f0ff"), 0.18), with_alpha(rgb("#e8f0ff"), 0)], [0, 0.5, 1]))
            g.setBlendMode(skia.BlendMode.kScreen)
            c.drawPath(beam, g)
            c.restore()
        layer(c, cam, 1.0)
        # mast + rigging (left), funnel (right)
        mast = rgb("#3a2d22" if not day else "#5a4a3a")
        c.drawRect(skia.Rect.MakeLTRB(80, -300, 104, 1420), fill(mast))
        c.drawRect(skia.Rect.MakeLTRB(20, 120, 170, 140), fill(mast))
        for xx in (-200, 380):
            c.drawLine(92, -200, xx, 1420, stroke(with_alpha(rgb("#1a1a1a" if not day else "#3a3a3a"), 0.7), 3))
        fcol = rgb(P.get("funnel", "#d9b65a"))
        if not day:
            fcol = mix(fcol, rgb("#0a0f1c"), 0.55)
        c.drawRRect(rrect(870, 560, 230, 880, 30), lin_grad((870, 0), (1100, 0), [mix(fcol, rgb("#ffffff"), 0.2), fcol, mix(fcol, rgb("#000000"), 0.4)]))
        c.drawRect(skia.Rect.MakeLTRB(870, 560, 1100, 660), fill(rgb("#141414")))
        for j in range(6):                                # funnel smoke
            ph = (t * 0.4 + j / 6) % 1
            c.drawCircle(985 - ph * 260, 520 - ph * 420, 50 + 120 * ph, fill(with_alpha(rgb("#2a2a2e" if not day else "#55565c"), 0.45 * (1 - ph))))
        # deck + railing
        deck = rgb("#3b2c20" if not day else "#8a7458")
        c.drawRect(skia.Rect.MakeLTRB(-400, 1420, 1500, 2400), lin_grad((0, 1420), (0, 2000), [mix(deck, rgb("#ffffff"), 0.08), mix(deck, rgb("#000000"), 0.5)]))
        for i in range(-6, 22):
            c.drawLine(540 + i * 60, 1420, 540 + i * 230 - 1000 * 0.0, 2400, stroke(with_alpha(rgb("#000000"), 0.22), 3))
        rail = rgb("#d8d4c8" if day else "#7c8596")
        for i in range(-4, 20):
            c.drawRect(skia.Rect.MakeLTRB(i * 90 - 4, 1250, i * 90 + 4, 1420), fill(rail))
        c.drawRect(skia.Rect.MakeLTRB(-400, 1244, 1500, 1256), fill(rail))
        c.drawRect(skia.Rect.MakeLTRB(-400, 1330, 1500, 1338), fill(rail))
        # searchlight housing on the rail
        if P.get("beam", not day):
            c.drawCircle(170, 1330, 44, fill(rgb("#2b2f36"))); c.drawCircle(170, 1330, 30, fill(rgb("#fff8dc")))
            c.drawCircle(170, 1330, 120, rad_grad((170, 1330), 120, [with_alpha(rgb("#fff6cf"), 0.55), with_alpha(rgb("#fff6cf"), 0)]))
        c.restore()

    def front(self, c, cam, t, P):
        al = P.get("alarm")
        if al and al[0] <= t <= al[1]:
            k = 0.5 + 0.5 * math.sin((t - al[0]) * 12)
            env = clamp((t - al[0]) / 0.15) * clamp((al[1] - t) / 0.2)
            c.drawRect(skia.Rect.MakeLTRB(-60, -60, W + 60, H + 60), rad_grad((540, 960), 1300, [with_alpha(rgb("#ff1e1e"), 0.0),
                       with_alpha(rgb("#ff1e1e"), 0.42 * k * env)], [0.35, 1.0]))


# ====================================================================== statue (Hull, today)
BRONZE = skia.ColorFilters.Matrix([        # low-contrast patina bronze (flag pattern reads as a soft relief)
    0.30 * 0.42, 0.59 * 0.42, 0.11 * 0.42, 0, 0.36,
    0.30 * 0.30, 0.59 * 0.30, 0.11 * 0.30, 0, 0.24,
    0.30 * 0.20, 0.59 * 0.20, 0.11 * 0.20, 0, 0.12,
    0, 0, 0, 1, 0])


def static_state(x, y, expr="solemn", pose="idle", facing=1, look=(0.2, 0.6)):
    hands = [POSES[pose][0], POSES[pose][1]]
    return dict(x=x, y=y, facing=facing, expr=expr, pose=pose, hold=None, alpha=1.0, scale=1.0, squash=0.0, rot=0.0,
                look=look, tint=0.0, sweat=0.0, anger=0.0, bang=0.0, question=0.0, hearts=0.0, zz=0.0, blush=0.0,
                tremble=0.0, hat_rot=0.0, hat_lift=0.0, blink=0.0, mouth=0.0, hands=hands, lean=0.0)


class Statue(Scene):
    BASE = (540, 1100)

    def back(self, c, cam, t, P):
        sky(c, "#8fb4d4", "#c4d7e4", "#e9edee")
        clouds(c, cam, t, 61, 7, 160, 700, depth=0.1, speed=10, col="#ffffff", shade="#c6d2dc", alpha=0.9)
        gulls(c, cam, t, 62, 3, -300, 1400, 300, 650, depth=0.3, speed=50, s=20)
        layer(c, cam, 0.35)
        # Victorian terrace rooftops (generic brick, slate, chimneys)
        x = -500
        i = 0
        while x < 1700:
            w = 150 + 70 * hash01(i, "hw")
            h = 260 + 120 * hash01(i, "hh")
            top = 1180 - h
            brick = mix(rgb("#8a5642"), rgb("#a46b4f"), hash01(i, "hb"))
            c.drawRect(skia.Rect.MakeLTRB(x, top, x + w, 1200), fill(brick))
            roof = path_from([(x - 8, top), (x + w * 0.5, top - 70), (x + w + 8, top)])
            c.drawPath(roof, fill(rgb("#4a4f57")))
            c.drawRect(skia.Rect.MakeLTRB(x + w * 0.7, top - 95, x + w * 0.7 + 22, top - 30), fill(mix(brick, rgb("#000000"), 0.2)))
            for r_ in range(2):
                for k in range(2):
                    c.drawRect(skia.Rect.MakeXYWH(x + 22 + k * (w * 0.5), top + 40 + r_ * 110, w * 0.25, 70), fill(rgb("#d9e2e8")))
                    c.drawRect(skia.Rect.MakeXYWH(x + 22 + k * (w * 0.5), top + 40 + r_ * 110, w * 0.25, 70), stroke(rgb("#f2efe6"), 4))
            x += w
            i += 1
        for k in range(5):                                 # round street trees
            tx = -200 + k * 330
            c.drawRect(skia.Rect.MakeLTRB(tx - 9, 1080, tx + 9, 1200), fill(rgb("#4a3a2a")))
            for j in range(4):
                c.drawCircle(tx + (hash01(k, j, "tx") - 0.5) * 80, 1020 - j * 22, 70 - j * 8, fill(mix(rgb("#3f6b3a"), rgb("#5f8a4a"), j / 4)))
        c.restore()
        layer(c, cam, 1.0)
        c.drawRect(skia.Rect.MakeLTRB(-600, 1190, 1700, 2600), lin_grad((0, 1190), (0, 2000), [rgb("#b9b4aa"), rgb("#8d887e")]))
        for i in range(-14, 30):
            c.drawLine(540 + i * 40, 1190, 540 + i * 190, 2500, stroke(with_alpha(rgb("#000000"), 0.10), 2))
        for j in range(12):
            yy = 1190 + j * j * 9
            c.drawLine(-600, yy, 1700, yy, stroke(with_alpha(rgb("#000000"), 0.08), 2))
        # plinth
        c.drawOval(skia.Rect.MakeLTRB(300, 1520, 780, 1600), fill(with_alpha(rgb("#000000"), 0.25)))
        c.drawRect(skia.Rect.MakeLTRB(340, 1060, 740, 1560), lin_grad((340, 0), (740, 0), [rgb("#d8d3c6"), rgb("#bdb6a6"), rgb("#9d968a")]))
        c.drawRect(skia.Rect.MakeLTRB(310, 1020, 770, 1070), fill(rgb("#cfc9bb")))
        c.drawRect(skia.Rect.MakeLTRB(310, 1510, 770, 1560), fill(rgb("#a8a194")))
        for yy in (1020, 1070, 1510):
            c.drawLine(310, yy, 770, yy, stroke(with_alpha(INK, 0.35), 3))
        c.drawRRect(rrect(400, 1200, 280, 160, 12), fill(rgb("#5b4630")))
        c.drawRRect(rrect(400, 1200, 280, 160, 12), stroke(rgb("#c9a46a"), 5))
        draw_text(c, P.get("plaque", "1904"), 540, 1300, "cap", 70, rgb("#e2c48a"), "center")
        # bronze countryball skipper (souwester)
        c.saveLayer(None, skia.Paint(ColorFilter=BRONZE))
        a = dict(name="statue", ball=P.get("ball", "uk"), size=330, hat=("souwester", dict(color="#c8a04a")), hands=True, shadow=False)
        draw_actor(c, a, static_state(540, 845, "solemn", "idle"), 0.0)
        c.restore()
        # sheen
        c.drawCircle(470, 760, 90, fill(with_alpha(rgb("#fff3d0"), 0.10)))
        # flowers at the base
        for i, (fx, col) in enumerate(((380, "#d7263d"), (450, "#ffffff"), (630, "#d7263d"), (700, "#f2d16b"))):
            for j in range(6):
                an = j / 6 * math.tau
                c.drawLine(fx, 1580, fx + math.cos(an) * 14, 1530 + math.sin(an) * 10, stroke(rgb("#3f7a3a"), 4))
                c.drawCircle(fx + math.cos(an) * 18, 1526 + math.sin(an) * 12, 11, fill(rgb(col)))
                c.drawCircle(fx + math.cos(an) * 18, 1526 + math.sin(an) * 12, 4, fill(rgb("#f6d24a")))
        c.restore()


SCENES = dict(versus=Versus(), bridge=Bridge(), statue=Statue())


# ====================================================================== scene props
def _io(pr, t, tin=0.2, tout=0.25):
    a_in = 1.0 if pr.get("instant") else clamp((t - pr["t0"]) / tin)
    return a_in, clamp((pr["t1"] - t) / tout)


def draw_cam_prop(c, pr, t, cam):
    k, p = pr["kind"], pr["p"]
    a_in, a_out = _io(pr, t)
    if a_out <= 0:
        return
    if k == "ghostboats":
        for i, x in enumerate(p.get("xs", [140, 380, 620, 860, 1000])):
            te = t - pr["t0"] - i * p.get("stagger", 0.25)
            if te < 0:
                continue
            kk = ease_out_back(clamp(te / 0.25), 2.0)
            fl = 0.65 + 0.35 * (hash01(int(t * 12), i, "g") > 0.2)
            y = p.get("y", 1128) + math.sin(t * 2 + i) * 4
            Lb = p.get("L", 150) * (0.7 + 0.5 * hash01(i, "gl"))
            c.save(); c.translate(x, y); c.scale(kk * (1 if i % 2 else -1), kk)
            side_tboat(c, 0, 0, Lb, "#d7263d", 0.30 * fl * a_out)
            c.restore()
            c.save(); c.translate(x, y); c.scale(kk * (1 if i % 2 else -1), kk)
            u = Lb / 100
            outline = path_from([(-50 * u, 0), (-50 * u, -6 * u), (40 * u, -6 * u), (50 * u, -9 * u), (44 * u, 0)])
            pe = stroke(with_alpha(rgb("#ff5a6a"), 0.95 * fl * a_out), 4)
            pe.setPathEffect(skia.DashPathEffect.Make([10, 7], -t * 50))
            c.drawPath(outline, pe)
            c.restore()
            draw_text(c, "?", x, y - 40, "comic", 64, with_alpha(rgb("#ffffff"), a_out * clamp(te / 0.2) * fl), "center",
                      outline=with_alpha(INK, a_out), outline_w=6)
    elif k == "telegraph":
        x, y = p.get("x", 760), p.get("y", 1300)
        c.save(); c.translate(x, y)
        c.drawRRect(rrect(-150, 0, 300, 40, 8), fill(rgb("#6b4526"))); c.drawRRect(rrect(-150, 0, 300, 40, 8), stroke(INK, 3))
        c.drawRect(skia.Rect.MakeLTRB(-130, 40, -110, 260), fill(rgb("#4a2e18"))); c.drawRect(skia.Rect.MakeLTRB(110, 40, 130, 260), fill(rgb("#4a2e18")))
        c.drawRRect(rrect(-90, -30, 180, 30, 6), fill(rgb("#3b2a1a")))
        tap = max(0.0, math.sin(t * 24)) if p.get("tapping", True) else 0.0
        c.save(); c.translate(-50, -38); c.rotate(-6 * tap)
        c.drawRRect(rrect(0, -6, 120, 12, 6), fill(rgb("#c9a04a"))); c.drawRRect(rrect(0, -6, 120, 12, 6), stroke(INK, 2.5))
        c.drawCircle(120, 0, 14, fill(rgb("#1a1a1a")))
        c.restore()
        if tap > 0.8:
            for i in range(6):
                an = hash01(i, int(t * 24), "sp") * math.tau
                c.drawLine(-50, -40, -50 + math.cos(an) * 40, -40 + math.sin(an) * 40, stroke(rgb("#9fe3ff"), 3))
        c.restore()
        ax, ay = p.get("ant", (92, 380))
        for i in range(4):
            ph = ((t - pr["t0"]) * 1.6 + i / 4) % 1.0
            rr = 30 + ph * 340
            for a0 in (-50, 130):
                arc = skia.Path(); arc.addArc(skia.Rect.MakeLTRB(ax - rr, ay - rr, ax + rr, ay + rr), a0, 100)
                c.drawPath(arc, stroke(with_alpha(rgb(p.get("color", "#ff5a5a")), 0.8 * (1 - ph) * a_out), 7 * (1 - ph) + 2))
    elif k == "zflag":
        x0, y0 = p.get("from", (100, 1240)); x1, y1 = p.get("to", (100, 120))
        u = ease("out", clamp((t - pr["t0"]) / p.get("rise", 1.2)))
        c.drawLine(x0 + 14, y0, x1 + 14, y1, stroke(rgb("#e8e2d0"), 3))
        fx, fy = lerp(x0, x1, u), lerp(y0, y1, u)
        sz = p.get("size", 150)
        wv = lambda q: 8 * math.sin(t * 7 + q * 3)
        cx, cy = fx + 14 + sz / 2, fy + sz / 2
        quads = [("#111111", [(fx + 14, fy), (fx + 14 + sz, fy + wv(1)), (cx, cy)]),            # top: black
                 ("#f2c200", [(fx + 14, fy), (cx, cy), (fx + 14, fy + sz)]),                     # hoist: yellow
                 ("#d7263d", [(fx + 14, fy + sz), (cx, cy), (fx + 14 + sz, fy + sz + wv(1))]),  # bottom: red
                 ("#1d4fa8", [(fx + 14 + sz, fy + wv(1)), (fx + 14 + sz, fy + sz + wv(1)), (cx, cy)])]   # fly: blue
        for col, pts in quads:
            c.drawPath(path_from(pts), fill(rgb(col)))
        c.drawPath(path_from([(fx + 14, fy), (fx + 14 + sz, fy + wv(1)), (fx + 14 + sz, fy + sz + wv(1)), (fx + 14, fy + sz)]), stroke(INK, 3))
    elif k == "coins":
        x, y = p.get("x", 540), p.get("y", 1250)
        te = t - pr["t0"]
        for i in range(18):
            ph = te * 1.4 - i * 0.03
            if ph < 0 or ph > 1:
                continue
            vx = (hash01(i, "cx") - 0.5) * 520
            vy = -500 - 300 * hash01(i, "cy")
            cx_, cy_ = x + vx * ph, y + vy * ph + 900 * ph * ph
            c.drawOval(skia.Rect.MakeXYWH(cx_ - 16, cy_ - 16 * abs(math.cos(t * 9 + i)), 32, 32 * abs(math.cos(t * 9 + i)) + 2),
                       fill(with_alpha(rgb("#f2c94c"), a_out)))
            c.drawOval(skia.Rect.MakeXYWH(cx_ - 16, cy_ - 16 * abs(math.cos(t * 9 + i)), 32, 32 * abs(math.cos(t * 9 + i)) + 2),
                       stroke(with_alpha(rgb("#8a6a1a"), a_out), 3))
