"""Motion-graphics library v2: high-energy HUD props + screen-space scene FX.

HUD props (M(kind, ...) with cam=False):
  slam      kinetic word slam (scale 3x -> 1, rotation, impact shake, sparks, optional skewed colour bar)
  impact    expanding rings + spark rays + flash at a screen point
  confetti  particle burst / rain
  vs        split-screen versus card with flags and stat lines that tick in
  callout   arrow that draws on toward a screen point + label + pulsing target ring
  phone     ringing phone icon that shakes, with a ticking call counter
  bigcount  huge counter with label and per-tick pops
  emoji     drawn reaction faces (lol, shock, eyes, angry, cool, cry) that pop and float
  rays      full-screen rotating sunburst (for title cards)
  typetext  typewriter text with blinking cursor
  wipe_bar  skewed colour bar sweeping across with text (section headers)
Scene FX (cam=True, layer="back"/"front"; drawn in screen space): rays_bg, halftone_bg, speed_bg, tint_bg
"""
import math
import skia
from .draw import (fill, stroke, rgb, clamp, lerp, ease, smooth, ease_out_back, ease_out_elastic, hash01,
                   noise1, draw_text, text_width, rrect, burst_path, star_path, with_alpha, mix, blur,
                   lin_grad, rad_grad, path_from, load_image, draw_image_rect, ROOT, W, H)
from . import hud

INK = rgb("#0d0f14")
YEL = rgb("#FFE135")


def _io(pr, t, tin=0.2, tout=0.2):
    a_in = 1.0 if pr["instant"] else clamp((t - pr["t0"]) / tin)
    a_out = clamp((pr["t1"] - t) / tout)
    return a_in, a_out


def sparks(c, x, y, u, n=14, r0=40, r1=260, col="#FFE135", seed=0, width=8):
    if u <= 0 or u >= 1:
        return
    for i in range(n):
        a = (i + hash01(seed, i) * 0.6) / n * math.tau
        rr0 = lerp(r0, r1, ease("out", u)) * (0.7 + 0.5 * hash01(seed, i, "r"))
        rr1 = rr0 + (1 - u) * 90
        c.drawLine(x + math.cos(a) * rr0, y + math.sin(a) * rr0, x + math.cos(a) * rr1, y + math.sin(a) * rr1,
                   stroke(with_alpha(rgb(col), 1 - u), width * (1 - u * 0.6)))


def rings(c, x, y, u, r=320, col="#FFFFFF", n=2, width=14):
    for k in range(n):
        uu = clamp(u * 1.4 - k * 0.25)
        if 0 < uu < 1:
            c.drawCircle(x, y, 30 + ease("out", uu) * r, stroke(with_alpha(rgb(col), (1 - uu) * 0.9), width * (1 - uu)))


# ------------------------------------------------------------------ HUD props
def slam(c, pr, t, p):
    u = t - pr["t0"]
    a_out = clamp((pr["t1"] - t) / 0.15)
    if a_out <= 0:
        return
    text = p["text"]
    size = p.get("size", 140)
    font = p.get("font", "comic")
    x, y = p.get("x", 540), p.get("y", 700)
    rot = p.get("rot", -4)
    tw = text_width(text, font, size)
    s_fit = min(1.0, (hud.SAFE_R - hud.SAFE_L) / max(tw * 1.08, 1))
    x = hud.fit_x(x, tw * s_fit)
    if pr["instant"]:
        sc, rr = 1.0, rot
    elif u < 0.11:
        k = ease("inq", u / 0.11)
        sc = lerp(3.2, 0.92, k)
        rr = lerp(rot + p.get("spin", 14), rot, k)
    else:
        k = clamp((u - 0.11) / 0.18)
        sc = lerp(0.92, 1.0, ease_out_back(k, 3))
        rr = rot
    shk = 0
    if 0.11 <= u < 0.4 and not pr["instant"]:
        shk = (1 - (u - 0.11) / 0.29) * 12
    c.save()
    c.translate(x + noise1(t * 60, 1) * shk, y + noise1(t * 60, 2) * shk)
    c.rotate(rr)
    c.scale(sc * s_fit, sc * s_fit)
    c.saveLayerAlpha(None, int(255 * a_out * (clamp(u / 0.05) if not pr["instant"] else 1)))
    bg = p.get("bg")
    if bg:
        pad = size * 0.25
        bar = path_from([(-tw / 2 - pad - 20, -size * 0.62), (tw / 2 + pad + 30, -size * 0.70),
                         (tw / 2 + pad + 10, size * 0.42), (-tw / 2 - pad - 30, size * 0.50)])
        sh = fill(with_alpha(rgb("#000000"), 0.45)); blur(sh, 10)
        c.save(); c.translate(10, 14); c.drawPath(bar, sh); c.restore()
        c.drawPath(bar, fill(rgb(bg)))
        c.drawPath(bar, stroke(INK, 8))
    colh = p.get("color", "#FFFFFF")
    col = rgb(colh)
    dark = sum(int(colh.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) < 200
    draw_text(c, text, 0, size * 0.35, font, size, col, "center", outline=rgb("#FFFFFF") if dark else INK,
              outline_w=size * (0.05 if dark else 0.085),
              shadow=None if dark else (with_alpha(rgb("#000000"), 0.6), 0, size * 0.08, 6))
    if p.get("sub"):
        draw_text(c, p["sub"], 0, size * 0.35 + size * 0.62, "cap", size * 0.34, rgb(p.get("sub_color", "#FFE135")),
                  "center", outline=INK, outline_w=size * 0.05)
    c.restore()
    c.restore()
    if not pr["instant"] and p.get("sparks", True):
        sparks(c, x, y, (u - 0.1) / 0.45, n=16, r0=tw * 0.35, r1=tw * 0.75 + 120, col=p.get("spark", "#FFE135"),
               seed=text)


def impact(c, pr, t, p):
    u = (t - pr["t0"]) / max(0.2, pr["t1"] - pr["t0"])
    x, y = p.get("x", 540), p.get("y", 900)
    col = p.get("color", "#FFFFFF")
    if u < 0.12:
        c.drawCircle(x, y, 260 * (1 - u / 0.12) + 60, rad_grad((x, y), 360, [with_alpha(rgb("#ffffff"), 0.9 * (1 - u / 0.12)), with_alpha(rgb("#ffffff"), 0)]))
    rings(c, x, y, u, r=p.get("r", 420), col=col, n=p.get("n", 3), width=p.get("width", 16))
    sparks(c, x, y, u, n=18, r0=60, r1=p.get("r", 420) * 0.9, col=p.get("spark", "#FFE135"), seed=pr["t0"], width=10)


def confetti(c, pr, t, p):
    u = t - pr["t0"]
    dur = pr["t1"] - pr["t0"]
    a_out = clamp((pr["t1"] - t) / 0.4)
    cols = ["#FFE135", "#FF4F79", "#4FC3FF", "#7CFF6B", "#FFFFFF", "#FF9F1C"]
    n = p.get("n", 90)
    x0, y0 = p.get("x", 540), p.get("y", 900)
    rain = p.get("rain", False)
    for i in range(n):
        h1, h2, h3 = hash01(i, "a"), hash01(i, "b"), hash01(i, "c")
        if rain:
            x = h1 * W + math.sin(u * 3 + i) * 30
            y = -60 + (u * (380 + 300 * h2) + h3 * 900) % (H + 120)
        else:
            ang = -math.pi / 2 + (h1 - 0.5) * 2.4
            v = 900 + 900 * h2
            x = x0 + math.cos(ang) * v * u + math.sin(u * 6 + i) * 20
            y = y0 + math.sin(ang) * v * u + 1300 * u * u
        rot = u * (300 + 400 * h3) * (1 if i % 2 else -1)
        c.save(); c.translate(x, y); c.rotate(rot)
        sq = abs(math.cos(u * 8 + i))
        c.drawRect(skia.Rect.MakeXYWH(-9, -14 * sq - 2, 18, 28 * sq + 4), fill(with_alpha(rgb(cols[i % len(cols)]), a_out)))
        c.restore()


def vs(c, pr, t, p):
    a_in, a_out = _io(pr, t, 0.3, 0.25)
    if a_out <= 0:
        return
    u = t - pr["t0"]
    y0, h = p.get("y", 250), p.get("h", 1000)
    k = ease("out", a_in)
    c.save()
    c.saveLayerAlpha(None, int(255 * a_out))
    L = p["left"]; R = p["right"]
    # left panel slides from left, right from right; diagonal split
    lp = path_from([(-40 - (1 - k) * 700, y0), (560 - (1 - k) * 700, y0), (500 - (1 - k) * 700, y0 + h), (-40 - (1 - k) * 700, y0 + h)])
    rp = path_from([(580 + (1 - k) * 700, y0), (1120 + (1 - k) * 700, y0), (1120 + (1 - k) * 700, y0 + h), (520 + (1 - k) * 700, y0 + h)])
    for path, col in ((lp, L.get("color", "#AA151B")), (rp, R.get("color", "#C1272D"))):
        c.drawPath(path, lin_grad((0, y0), (0, y0 + h), [with_alpha(rgb(col), 0.96), with_alpha(mix(rgb(col), rgb("#000000"), 0.45), 0.96)]))
        c.drawPath(path, stroke(INK, 8))
    for side, d, cx in ((L, -1, 270), (R, 1, 810)):
        ox = d * (1 - k) * 700
        img = load_image(ROOT / "assets/gold" / f"{side['ball']}.png")
        bob = math.sin(t * 6 + d) * 6
        draw_image_rect(c, img, skia.Rect.MakeXYWH(cx + ox - 105, y0 + 40 + bob, 210, 210))
        nsz = min(64, 64 * 440 / max(1, text_width(side["name"], "comic", 64)))
        draw_text(c, side["name"], cx + ox, y0 + 320, "comic", nsz, rgb("#FFFFFF"), "center", outline=INK, outline_w=7)
        for i, line in enumerate(side["stats"]):
            ti = p.get("stat_t", 0.45) + i * p.get("stat_dt", 0.32) + (0 if d < 0 else p.get("right_delay", 0.0))
            uu = clamp((u - ti) / 0.22)
            if uu <= 0:
                continue
            sc = ease_out_back(uu, 2.5)
            ly = y0 + 400 + i * 92
            c.save(); c.translate(cx + ox, ly); c.scale(sc, sc)
            tw = text_width(line, "cap", 40)
            s2 = min(1.0, 440 / max(tw, 1))
            c.scale(s2, s2)
            c.drawRRect(rrect(-tw / 2 - 22, -38, tw + 44, 62, 31), fill(with_alpha(rgb("#000000"), 0.45)))
            draw_text(c, line, 0, 6, "cap", 40, rgb(side.get("stat_color", "#FFFFFF")), "center")
            c.restore()
    # VS slam in the middle
    vu = u - 0.25
    if vu > 0:
        sc = lerp(3, 1, ease("inq", clamp(vu / 0.12))) if vu < 0.12 else 1 + 0.06 * math.sin(t * 9)
        c.save(); c.translate(540, y0 + 170); c.rotate(-8); c.scale(sc, sc)
        c.drawPath(burst_path(0, 0, 130, 95, n=12, seed="vs"), fill(YEL))
        c.drawPath(burst_path(0, 0, 130, 95, n=12, seed="vs"), stroke(INK, 7))
        draw_text(c, "VS", 0, 34, "comic", 96, rgb("#D7263D"), "center", outline=rgb("#FFFFFF"), outline_w=5)
        c.restore()
    c.restore(); c.restore()


def callout(c, pr, t, p):
    a_in, a_out = _io(pr, t, 0.35, 0.2)
    if a_out <= 0:
        return
    tx, ty = p["tx"], p["ty"]
    lx, ly = p.get("lx", tx - 260), p.get("ly", ty - 360)
    col = rgb(p.get("color", "#FFE135"))
    u = ease("out", a_in)
    ex, ey = lerp(lx, tx, u), lerp(ly, ty, u)
    c.save(); c.saveLayerAlpha(None, int(255 * a_out))
    mx, my = (lx + tx) / 2 + p.get("bend", 80), (ly + ty) / 2
    path = skia.Path(); path.moveTo(lx, ly)
    path.quadTo(lerp(lx, mx, u), lerp(ly, my, u), ex, ey)
    c.drawPath(path, stroke(INK, 22)); c.drawPath(path, stroke(col, 13))
    ang = math.atan2(ey - lerp(ly, my, u), ex - lerp(lx, mx, u))
    hs = 46
    head = path_from([(ex + math.cos(ang) * hs * 0.6, ey + math.sin(ang) * hs * 0.6),
                      (ex + math.cos(ang + 2.5) * hs, ey + math.sin(ang + 2.5) * hs),
                      (ex + math.cos(ang - 2.5) * hs, ey + math.sin(ang - 2.5) * hs)])
    c.drawPath(head, stroke(INK, 10)); c.drawPath(head, fill(col))
    if a_in >= 1:
        ph = (t * 1.6) % 1
        c.drawCircle(tx, ty, 30 + ph * 90, stroke(with_alpha(col, 1 - ph), 8))
    text = p.get("text")
    if text:
        size = p.get("size", 70)
        tw = text_width(text, "comic", size)
        bx = hud.fit_x(lx, tw + 60)
        sc = ease_out_back(clamp((t - pr["t0"]) / 0.25), 2.5) if not pr["instant"] else 1
        c.save(); c.translate(bx, ly - size * 0.7); c.rotate(p.get("rot", -6)); c.scale(sc, sc)
        c.drawRRect(rrect(-tw / 2 - 30, -size * 0.85, tw + 60, size * 1.3, 18), fill(col))
        c.drawRRect(rrect(-tw / 2 - 30, -size * 0.85, tw + 60, size * 1.3, 18), stroke(INK, 7))
        draw_text(c, text, 0, size * 0.18, "comic", size, INK, "center")
        c.restore()
    c.restore(); c.restore()


def phone(c, pr, t, p):
    a_in, a_out = _io(pr, t, 0.25, 0.2)
    if a_out <= 0:
        return
    u = t - pr["t0"]
    x, y = p.get("x", 760), p.get("y", 560)
    n_to = p.get("to", 14)
    dur = p.get("count", 1.6)
    n = int(round(lerp(0, n_to, ease("out", clamp((u - 0.2) / dur)))))
    ring = math.sin(t * 50) * 10 * (1 if (int(t * 4) % 2 == 0) else 0.2)
    sc = ease_out_back(a_in, 2.5)
    c.save(); c.translate(x, y); c.scale(sc, sc)
    c.saveLayerAlpha(None, int(255 * a_out))
    c.rotate(ring)
    c.drawCircle(0, 0, 105, fill(rgb("#2E9E5B"))); c.drawCircle(0, 0, 105, stroke(INK, 8))
    hs = skia.Path()
    hs.moveTo(-52, -40); hs.cubicTo(-70, -10, -40, 40, 10, 60); hs.lineTo(30, 40); hs.lineTo(5, 15)
    hs.lineTo(-15, 25); hs.cubicTo(-30, 10, -35, -5, -30, -15); hs.lineTo(-15, -30); hs.lineTo(-35, -55); hs.close()
    c.save(); c.translate(8, 0); c.drawPath(hs, fill(rgb("#FFFFFF"))); c.drawPath(hs, stroke(INK, 5)); c.restore()
    c.rotate(-ring)
    for k in (1, 2):
        arc = skia.Path(); arc.addArc(skia.Rect.MakeXYWH(-105 - k * 32, -105 - k * 32, 210 + k * 64, 210 + k * 64), -60, 50)
        c.drawPath(arc, stroke(with_alpha(rgb("#FFFFFF"), 0.9), 10))
    # counter badge
    c.drawCircle(80, -80, 58, fill(rgb("#D7263D"))); c.drawCircle(80, -80, 58, stroke(INK, 6))
    draw_text(c, str(n), 80, -58, "comic", 64, rgb("#FFFFFF"), "center")
    if p.get("label"):
        draw_text(c, p["label"], 0, 175, "cap", 46, rgb("#FFFFFF"), "center", outline=INK, outline_w=7)
    c.restore(); c.restore()


def bigcount(c, pr, t, p):
    a_in, a_out = _io(pr, t, 0.2, 0.2)
    if a_out <= 0:
        return
    u = t - pr["t0"]
    dur = p.get("count", 0.9)
    v = lerp(p.get("frm", 0), p["to"], ease("out", clamp(u / dur)))
    dec = p.get("decimals", 0)
    txt = p.get("prefix", "") + (f"{v:,.{dec}f}" if dec else f"{int(round(v)):,}") + p.get("suffix", "")
    size = p.get("size", 220)
    x, y = p.get("x", 540), p.get("y", 640)
    tick = (v % 1)
    pop = 1 + 0.08 * (1 - clamp(u * 10 % 1)) if u < dur else 1 + 0.15 * math.sin(clamp((u - dur) / 0.3) * math.pi)
    sc = ease_out_back(a_in, 2.2) * pop
    c.save(); c.translate(x, y); c.rotate(p.get("rot", -3)); c.scale(sc, sc)
    c.saveLayerAlpha(None, int(255 * a_out))
    draw_text(c, txt, 0, 0, p.get("font", "comic"), size, rgb(p.get("color", "#FFE135")), "center", outline=INK, outline_w=size * 0.07,
              shadow=(with_alpha(rgb("#000000"), 0.6), 0, size * 0.06, 6))
    if p.get("label"):
        lw = text_width(p["label"], "cap", size * 0.24)
        c.drawRRect(rrect(-lw / 2 - 26, size * 0.12, lw + 52, size * 0.38, size * 0.19), fill(rgb(p.get("label_bg", "#D7263D"))))
        c.drawRRect(rrect(-lw / 2 - 26, size * 0.12, lw + 52, size * 0.38, size * 0.19), stroke(INK, 6))
        draw_text(c, p["label"], 0, size * 0.40, "cap", size * 0.24, rgb("#FFFFFF"), "center")
    c.restore(); c.restore()


def emoji_face(c, x, y, r, kind, t):
    c.drawCircle(x, y, r, rad_grad((x - r * 0.3, y - r * 0.3), r * 1.4, [rgb("#FFE66D"), rgb("#FFB703")]))
    c.drawCircle(x, y, r, stroke(INK, r * 0.07))
    e = stroke(INK, r * 0.1)
    if kind == "lol":
        for d in (-1, 1):
            arc = skia.Path(); arc.moveTo(x + d * r * 0.55, y - r * 0.15); arc.quadTo(x + d * r * 0.35, y - r * 0.45, x + d * r * 0.15, y - r * 0.15)
            c.drawPath(arc, e)
            tear = (t * 2 + (d > 0) * 0.5) % 1
            c.drawCircle(x + d * r * 0.62, y - r * 0.05 + tear * r * 0.5, r * 0.12, fill(rgb("#4FC3FF")))
        m = skia.Path(); m.moveTo(x - r * 0.55, y + r * 0.1); m.quadTo(x, y + r * 0.95, x + r * 0.55, y + r * 0.1); m.close()
        c.drawPath(m, fill(rgb("#7A1022"))); c.drawPath(m, stroke(INK, r * 0.06))
    elif kind == "shock":
        for d in (-1, 1):
            c.drawOval(skia.Rect.MakeXYWH(x + d * r * 0.35 - r * 0.14, y - r * 0.4, r * 0.28, r * 0.38), fill(rgb("#FFFFFF")))
            c.drawOval(skia.Rect.MakeXYWH(x + d * r * 0.35 - r * 0.14, y - r * 0.4, r * 0.28, r * 0.38), e)
            c.drawCircle(x + d * r * 0.35, y - r * 0.2, r * 0.07, fill(INK))
        c.drawOval(skia.Rect.MakeXYWH(x - r * 0.2, y + r * 0.15, r * 0.4, r * 0.5), fill(rgb("#7A1022")))
        c.drawOval(skia.Rect.MakeXYWH(x - r * 0.2, y + r * 0.15, r * 0.4, r * 0.5), stroke(INK, r * 0.06))
    elif kind == "eyes":
        c.drawCircle(x, y, r, fill(rgb("#FFFFFF")))
        for d in (-1, 1):
            c.drawOval(skia.Rect.MakeXYWH(x + d * r * 0.45 - r * 0.35, y - r * 0.5, r * 0.7, r * 1.0), fill(rgb("#FFFFFF")))
            c.drawOval(skia.Rect.MakeXYWH(x + d * r * 0.45 - r * 0.35, y - r * 0.5, r * 0.7, r * 1.0), e)
            lx = math.sin(t * 3) * r * 0.15
            c.drawCircle(x + d * r * 0.45 + lx, y, r * 0.2, fill(INK))
    elif kind == "angry":
        c.drawCircle(x, y, r, rad_grad((x - r * 0.3, y - r * 0.3), r * 1.4, [rgb("#FF8A5B"), rgb("#E63946")]))
        c.drawCircle(x, y, r, stroke(INK, r * 0.07))
        for d in (-1, 1):
            c.drawLine(x + d * r * 0.65, y - r * 0.45, x + d * r * 0.15, y - r * 0.25, e)
            c.drawCircle(x + d * r * 0.35, y - r * 0.1, r * 0.09, fill(INK))
        m = skia.Path(); m.moveTo(x - r * 0.4, y + r * 0.5); m.quadTo(x, y + r * 0.2, x + r * 0.4, y + r * 0.5)
        c.drawPath(m, e)
    elif kind == "cool":
        sh = path_from([(x - r * 0.8, y - r * 0.35), (x + r * 0.8, y - r * 0.35), (x + r * 0.7, y), (x + r * 0.1, y), (x, y - r * 0.15), (x - r * 0.1, y), (x - r * 0.7, y)])
        c.drawPath(sh, fill(INK))
        m = skia.Path(); m.moveTo(x - r * 0.4, y + r * 0.35); m.quadTo(x + r * 0.1, y + r * 0.6, x + r * 0.45, y + r * 0.25)
        c.drawPath(m, e)
    elif kind == "cry":
        for d in (-1, 1):
            c.drawLine(x + d * r * 0.6, y - r * 0.3, x + d * r * 0.15, y - r * 0.35, e)
            tear = (t * 1.5 + (d > 0) * 0.4) % 1
            c.drawRect(skia.Rect.MakeXYWH(x + d * r * 0.38 - r * 0.08, y - r * 0.25, r * 0.16, r * (0.2 + tear * 0.9)), fill(rgb("#4FC3FF")))
        m = skia.Path(); m.moveTo(x - r * 0.4, y + r * 0.55); m.quadTo(x, y + r * 0.15, x + r * 0.4, y + r * 0.55)
        c.drawPath(m, e)


def emoji(c, pr, t, p):
    a_in, a_out = _io(pr, t, 0.25, 0.25)
    if a_out <= 0:
        return
    u = t - pr["t0"]
    x, y = p.get("x", 800), p.get("y", 600)
    r = p.get("r", 90)
    sc = ease_out_back(a_in, 3)
    c.save(); c.translate(x, y - u * p.get("float", 40)); c.rotate(math.sin(t * 7) * 8); c.scale(sc, sc)
    c.saveLayerAlpha(None, int(255 * a_out))
    emoji_face(c, 0, 0, r, p.get("face", "lol"), t)
    c.restore(); c.restore()


def rays_draw(c, cx, cy, t, col1, col2, a, n=18, speed=12, r=2600):
    c.save()
    c.drawRect(skia.Rect.MakeLTRB(-100, -100, W + 100, H + 100), fill(with_alpha(rgb(col1), a)))
    rot = t * speed
    p = skia.Path()
    for i in range(n):
        a0 = math.radians(rot + i * 360 / n)
        a1 = math.radians(rot + (i + 0.5) * 360 / n)
        p.moveTo(cx, cy)
        p.lineTo(cx + math.cos(a0) * r, cy + math.sin(a0) * r)
        p.lineTo(cx + math.cos(a1) * r, cy + math.sin(a1) * r)
        p.close()
    c.drawPath(p, fill(with_alpha(rgb(col2), a)))
    c.drawCircle(cx, cy, 900, rad_grad((cx, cy), 900, [with_alpha(rgb("#FFFFFF"), 0.35 * a), with_alpha(rgb("#FFFFFF"), 0)]))
    c.restore()


def rays(c, pr, t, p):
    a_in, a_out = _io(pr, t, 0.2, 0.25)
    a = min(a_in, a_out) * p.get("alpha", 1.0)
    if a > 0:
        rays_draw(c, p.get("x", 540), p.get("y", 760), t, p.get("c1", "#FFB703"), p.get("c2", "#FFD166"), a)


def typetext(c, pr, t, p):
    a_in, a_out = _io(pr, t, 0.05, 0.2)
    if a_out <= 0:
        return
    text = p["text"]
    cps = p.get("cps", 22)
    n = min(len(text), int((t - pr["t0"]) * cps) + (len(text) if pr["instant"] else 0))
    shown = text[:n]
    size = p.get("size", 64)
    x, y = p.get("x", 540), p.get("y", 300)
    tw = text_width(text, "cond", size)
    if tw > 820:
        size *= 820 / tw
        tw = text_width(text, "cond", size)
    x0 = hud.fit_x(x, tw + 40) - tw / 2
    c.save(); c.saveLayerAlpha(None, int(255 * a_out))
    c.drawRRect(rrect(x0 - 24, y - size * 0.95, tw + 70, size * 1.35, 14), fill(with_alpha(rgb("#0e1422"), 0.9)))
    c.drawRRect(rrect(x0 - 24, y - size * 0.95, tw + 70, size * 1.35, 14), stroke(rgb(p.get("color", "#FFE135")), 4))
    w = draw_text(c, shown, x0, y, "cond", size, rgb("#FFFFFF"))
    if int(t * 3) % 2 == 0 or n < len(text):
        c.drawRect(skia.Rect.MakeXYWH(x0 + w + 6, y - size * 0.75, size * 0.12, size * 0.85), fill(rgb(p.get("color", "#FFE135"))))
    c.restore(); c.restore()


def wipe_bar(c, pr, t, p):
    u = (t - pr["t0"]) / max(0.2, pr["t1"] - pr["t0"])
    y = p.get("y", 860)
    h = p.get("h", 200)
    col = rgb(p.get("color", "#FFE135"))
    k_in = ease("out", clamp(u / 0.25))
    k_out = ease("inq", clamp((u - 0.8) / 0.2))
    x0 = lerp(-1400, -120, k_in) + k_out * 1500
    c.save(); c.rotate(-6)
    c.drawRect(skia.Rect.MakeXYWH(x0, y - h / 2 + 60, 1500, h), fill(col))
    c.drawRect(skia.Rect.MakeXYWH(x0, y - h / 2 + 60, 1500, h), stroke(INK, 8))
    fs = h * 0.55
    tw = text_width(p["text"], "comic", fs)
    if tw > 860:
        fs *= 860 / tw
    draw_text(c, p["text"], x0 + 120 + 540, y + 60 + fs * 0.33, "comic", fs, INK, "center")
    c.restore()


def card(c, pr, t, p):
    """Playing card that slides in face-down, then flips to reveal big text (e.g. a 'trump card')."""
    u = t - pr["t0"]
    a_out = clamp((pr["t1"] - t) / 0.2)
    if a_out <= 0:
        return
    x, y = p.get("x", 540), p.get("y", 700)
    w, h = p.get("w", 420), p.get("h", 600)
    slide = 1.0 if pr["instant"] else ease("out", clamp(u / 0.35))
    flip_t = p.get("flip", 0.8)
    f = clamp((u - flip_t) / 0.32)
    sx = math.cos(f * math.pi)
    front = sx < 0
    rot = lerp(-24, -5, slide) + 3 * math.sin(t * 2)
    c.save()
    c.translate(x + (1 - slide) * 700, y + (1 - slide) * 120)
    c.rotate(rot)
    pop = 1 + 0.12 * math.sin(clamp((u - flip_t - 0.32) / 0.25) * math.pi)
    c.scale(max(0.02, abs(sx)) * pop, pop)
    c.saveLayerAlpha(None, int(255 * a_out))
    sh = fill(with_alpha(rgb("#000000"), 0.45)); blur(sh, 16)
    c.drawRRect(rrect(-w / 2 + 10, -h / 2 + 18, w, h, 34), sh)
    gold = rgb(p.get("accent", "#FFD45A"))
    navy = rgb(p.get("navy", "#0F1B2D"))
    if not front:
        c.drawRRect(rrect(-w / 2, -h / 2, w, h, 34), fill(navy))
        c.drawRRect(rrect(-w / 2 + 22, -h / 2 + 22, w - 44, h - 44, 22), stroke(gold, 5))
        for i in range(-8, 9):
            c.drawLine(-w / 2 + 30, i * 40, w / 2 - 30, i * 40 + 120, stroke(with_alpha(gold, 0.18), 3))
        c.drawCircle(0, 0, 70, stroke(gold, 6))
        c.drawCircle(0, 0, 40, fill(with_alpha(gold, 0.3)))
    else:
        c.drawRRect(rrect(-w / 2, -h / 2, w, h, 34), fill(rgb("#fbf7ee")))
        c.drawRRect(rrect(-w / 2 + 18, -h / 2 + 18, w - 36, h - 36, 22), stroke(gold, 6))
        corner = p.get("corner", "A")
        for sgn in (1, -1):
            c.save(); c.rotate(0 if sgn == 1 else 180)
            draw_text(c, corner, -w / 2 + 52, -h / 2 + 96, "cap", 64, navy, "center")
            spade = skia.Path()
            spade.moveTo(-w / 2 + 52, -h / 2 + 118); spade.cubicTo(-w / 2 + 20, -h / 2 + 150, -w / 2 + 34, -h / 2 + 180, -w / 2 + 52, -h / 2 + 165)
            spade.cubicTo(-w / 2 + 70, -h / 2 + 180, -w / 2 + 84, -h / 2 + 150, -w / 2 + 52, -h / 2 + 118)
            c.drawPath(spade, fill(navy))
            c.restore()
        txt = p.get("text", "ACE")
        fs = p.get("size", 120)
        tw = text_width(txt, "cap", fs)
        fs *= min(1.0, (w - 80) / max(tw, 1))
        if p.get("kicker"):
            draw_text(c, p["kicker"], 0, -fs * 0.9, "bold", 34, with_alpha(navy, 0.7), "center", spacing=4)
        draw_text(c, txt, 0, fs * 0.35, "cap", fs, navy, "center", spacing=2)
        c.drawLine(-w * 0.28, fs * 0.75, w * 0.28, fs * 0.75, stroke(gold, 8))
    c.restore()
    c.restore()
    if f >= 1 and p.get("sparks", True):
        sparks(c, x, y, (u - flip_t - 0.32) / 0.5, n=18, r0=w * 0.45, r1=w * 0.95 + 120, col=p.get("accent", "#FFD45A"), seed="card")


HUD = dict(card=card, slam=slam, impact=impact, confetti=confetti, vs=vs, callout=callout, phone=phone, bigcount=bigcount,
           emoji=emoji, rays=rays, typetext=typetext, wipe_bar=wipe_bar)


# ------------------------------------------------------------------ scene FX (screen space, behind/above actors)
def scene_fx(c, pr, t):
    k, p = pr["kind"], pr["p"]
    a_in = 1.0 if pr["instant"] else clamp((t - pr["t0"]) / p.get("tin", 0.15))
    a_out = clamp((pr["t1"] - t) / p.get("tout", 0.2))
    a = min(a_in, a_out) * p.get("alpha", 1.0)
    if a <= 0:
        return
    if k == "rays_bg":
        rays_draw(c, p.get("x", 540), p.get("y", 900), t, p.get("c1", "#FF7B00"), p.get("c2", "#FFB703"), a,
                  n=p.get("n", 16), speed=p.get("speed", 14))
    elif k == "halftone_bg":
        col = rgb(p.get("color", "#000000"))
        c.drawRect(skia.Rect.MakeLTRB(-50, -50, W + 50, H + 50), fill(with_alpha(rgb(p.get("bg", "#FFD166")), a)))
        cx, cy = p.get("x", 540), p.get("y", 900)
        for j in range(0, H + 60, 44):
            for i in range(0, W + 60, 44):
                d = math.hypot(i - cx, j - cy) / 1100
                r = 3 + 15 * clamp(d)
                c.drawCircle(i + (j // 44 % 2) * 22, j, r, fill(with_alpha(col, 0.18 * a)))
    elif k == "speed_bg":
        cx, cy = p.get("x", 540), p.get("y", 900)
        fr = int(t * 30)
        c.drawRect(skia.Rect.MakeLTRB(-50, -50, W + 50, H + 50), fill(with_alpha(rgb(p.get("bg", "#1d3557")), a)))
        for i in range(70):
            ang = (i + hash01(fr, i)) / 70 * math.tau
            r0 = 250 + 300 * hash01(fr, i, "r")
            w = 0.006 + 0.012 * hash01(fr, i, "w")
            pts = [(cx + math.cos(ang - w) * 2500, cy + math.sin(ang - w) * 2500), (cx + math.cos(ang) * r0, cy + math.sin(ang) * r0),
                   (cx + math.cos(ang + w) * 2500, cy + math.sin(ang + w) * 2500)]
            c.drawPath(path_from(pts), fill(with_alpha(rgb(p.get("color", "#FFFFFF")), 0.5 * a)))
    elif k == "tint_bg":
        c.drawRect(skia.Rect.MakeLTRB(-50, -50, W + 50, H + 50), fill(with_alpha(rgb(p.get("color", "#000000")), a)))


SCENE_FX = {"rays_bg", "halftone_bg", "speed_bg", "tint_bg"}
