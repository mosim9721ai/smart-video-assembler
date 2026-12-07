"""Gold 3D countryball sprites, drawn procedurally: a flag wrapped on a glossy sphere with a polished gold rim.

The brief points at assets/gold/*.png. This repo didn't have those files, so this script makes them.
Drop your own PNGs into assets/gold/ with the same names and the engine uses those instead
(regenerate with --force only if you want these back).

Usage (from kw/): python -m src.goldballs [--force]
"""
import math, sys
from pathlib import Path
import numpy as np
import skia
from PIL import Image
from scipy.ndimage import map_coordinates

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/gold"
T = 1024          # flag texture size
N = 1536          # final sprite size
SS = 2            # supersampling


def _surface(n):
    return skia.Surface(n, n)


USA_ROWS = {
    "usa32": [8, 8, 8, 8],          # 4 Jul 1858 - 3 Jul 1859
    "usa33": [6, 5, 6, 5, 6, 5],    # 4 Jul 1859 - 3 Jul 1861
    "usa37": [7, 8, 7, 8, 7],       # 4 Jul 1867 - 3 Jul 1877
}


def flag_texture(key):
    s = _surface(T)
    c = s.getCanvas()
    P = lambda col: skia.Paint(AntiAlias=True, Color=col)
    C = lambda h: skia.Color(int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))
    R = lambda x, y, w, h: skia.Rect.MakeXYWH(x * T, y * T, w * T, h * T)
    if key in ("iceland", "denmark"):
        if key == "iceland":
            c.drawRect(R(0, 0, 1, 1), P(C("#02529C")))
            vx, hy, ww, rw = 0.40, 0.50, 0.24, 0.12
            c.drawRect(R(vx - ww / 2, 0, ww, 1), P(C("#FFFFFF")))
            c.drawRect(R(0, hy - ww / 2, 1, ww), P(C("#FFFFFF")))
            c.drawRect(R(vx - rw / 2, 0, rw, 1), P(C("#DC1E35")))
            c.drawRect(R(0, hy - rw / 2, 1, rw), P(C("#DC1E35")))
        else:
            c.drawRect(R(0, 0, 1, 1), P(C("#C8102E")))
            vx, hy, ww = 0.40, 0.50, 0.15
            c.drawRect(R(vx - ww / 2, 0, ww, 1), P(C("#FFFFFF")))
            c.drawRect(R(0, hy - ww / 2, 1, ww), P(C("#FFFFFF")))
    elif key == "fieldgrey":                           # WW2 German soldier: plain field-grey, deliberately no symbol
        c.drawRect(R(0, 0, 1, 1), P(C("#7c8072")))
        c.drawRect(R(0, 0.47, 1, 0.06), P(C("#6a6e61")))
    elif key == "germany":
        for i, h in enumerate(["#000000", "#DD0000", "#FFCE00"]):
            c.drawRect(R(0, i / 3, 1, 1 / 3 + 0.002), P(C(h)))
    elif key == "uk":
        c.drawRect(R(0, 0, 1, 1), P(C("#012169")))
        def diag(width, col, off=0.0):
            p = skia.Paint(AntiAlias=True, Color=col, StrokeWidth=width * T)
            p.setStyle(skia.Paint.kStroke_Style)
            c.save()
            c.clipRect(R(0, 0, 1, 1))
            c.drawLine(-0.1 * T, -0.1 * T, 1.1 * T, 1.1 * T, p)
            c.drawLine(1.1 * T, -0.1 * T, -0.1 * T, 1.1 * T, p)
            c.restore()
        diag(0.20, C("#FFFFFF"))
        # counterchanged red saltire: draw thin red diagonals offset clockwise in each quarter
        red = C("#C8102E")
        p = skia.Paint(AntiAlias=True, Color=red, StrokeWidth=0.066 * T)
        p.setStyle(skia.Paint.kStroke_Style)
        o = 0.033 * T
        c.save(); c.clipRect(R(0, 0, 0.5, 0.5)); c.drawLine(-0.1 * T + o, -0.1 * T - o, 0.6 * T + o, 0.6 * T - o, p); c.restore()
        c.save(); c.clipRect(R(0.5, 0.5, 0.5, 0.5)); c.drawLine(0.4 * T - o, 0.4 * T + o, 1.1 * T - o, 1.1 * T + o, p); c.restore()
        c.save(); c.clipRect(R(0.5, 0, 0.5, 0.5)); c.drawLine(1.1 * T + o, -0.1 * T + o, 0.4 * T + o, 0.6 * T + o, p); c.restore()
        c.save(); c.clipRect(R(0, 0.5, 0.5, 0.5)); c.drawLine(0.6 * T - o, 0.4 * T - o, -0.1 * T - o, 1.1 * T - o, p); c.restore()
        c.drawRect(R(0.5 - 0.17, 0, 0.34, 1), P(C("#FFFFFF")))
        c.drawRect(R(0, 0.5 - 0.17, 1, 0.34), P(C("#FFFFFF")))
        c.drawRect(R(0.5 - 0.1, 0, 0.2, 1), P(red))
        c.drawRect(R(0, 0.5 - 0.1, 1, 0.2), P(red))
    elif key == "usa48":
        for i in range(13):
            c.drawRect(R(0, i / 13, 1, 1 / 13 + 0.002), P(C("#B22234") if i % 2 == 0 else C("#FFFFFF")))
        cw, ch = 0.52, 7 / 13
        c.drawRect(R(0, 0, cw, ch), P(C("#3C3B6E")))
        # 48 stars: 6 rows x 8 columns (1912-1959 flag)
        for r in range(6):
            for k in range(8):
                x = (k + 0.5) / 8 * cw
                y = (r + 0.5) / 6 * ch
                rad = 0.022
                pts = []
                for i in range(10):
                    rr = rad if i % 2 == 0 else rad * 0.4
                    a = -math.pi / 2 + i * math.pi / 5
                    pts.append(skia.Point(x * T + rr * T * math.cos(a), y * T + rr * T * math.sin(a)))
                path = skia.Path(); path.addPoly(pts, True)
                c.drawPath(path, P(C("#FFFFFF")))
    elif key == "spain":
        c.drawRect(R(0, 0, 1, 1), P(C("#AA151B")))
        c.drawRect(R(0, 0.25, 1, 0.5), P(C("#F1BF00")))
        # simplified coat of arms: crowned quartered shield
        cx, cy, w, h = 0.34 * T, 0.52 * T, 0.17 * T, 0.2 * T
        sh = skia.Path()
        sh.moveTo(cx - w / 2, cy - h / 2); sh.lineTo(cx + w / 2, cy - h / 2); sh.lineTo(cx + w / 2, cy + h * 0.15)
        sh.quadTo(cx + w / 2, cy + h / 2, cx, cy + h / 2); sh.quadTo(cx - w / 2, cy + h / 2, cx - w / 2, cy + h * 0.15); sh.close()
        c.save(); c.clipPath(sh, doAntiAlias=True)
        c.drawRect(skia.Rect.MakeLTRB(cx - w / 2, cy - h / 2, cx, cy), P(C("#C8102E")))
        c.drawRect(skia.Rect.MakeLTRB(cx, cy - h / 2, cx + w / 2, cy), P(C("#FFFFFF")))
        c.drawRect(skia.Rect.MakeLTRB(cx - w / 2, cy, cx, cy + h / 2), P(C("#FFFFFF")))
        c.drawRect(skia.Rect.MakeLTRB(cx, cy, cx + w / 2, cy + h / 2), P(C("#C8102E")))
        c.restore()
        ol = skia.Paint(AntiAlias=True, Color=C("#7a5a00"), StrokeWidth=0.008 * T); ol.setStyle(skia.Paint.kStroke_Style)
        c.drawPath(sh, ol)
        cr = skia.Path()
        cr.moveTo(cx - w * 0.42, cy - h * 0.55); cr.lineTo(cx - w * 0.42, cy - h * 0.8); cr.lineTo(cx - w * 0.2, cy - h * 0.66)
        cr.lineTo(cx, cy - h * 0.9); cr.lineTo(cx + w * 0.2, cy - h * 0.66); cr.lineTo(cx + w * 0.42, cy - h * 0.8)
        cr.lineTo(cx + w * 0.42, cy - h * 0.55); cr.close()
        c.drawPath(cr, P(C("#D4A10C"))); c.drawPath(cr, ol)
        for px in (-0.68, 0.68):
            c.drawRect(skia.Rect.MakeXYWH(cx + px * w - 0.015 * T, cy - h * 0.45, 0.03 * T, h * 0.9), P(C("#D9D9D9")))
            c.drawRect(skia.Rect.MakeXYWH(cx + px * w - 0.015 * T, cy - h * 0.45, 0.03 * T, h * 0.9), ol)
    elif key == "morocco":
        c.drawRect(R(0, 0, 1, 1), P(C("#C1272D")))
        pts = []
        for i in range(5):
            a = -math.pi / 2 + i * 2 * math.pi / 5
            pts.append((0.5 * T + 0.19 * T * math.cos(a), 0.34 * T + 0.19 * T * math.sin(a)))
        st = skia.Paint(AntiAlias=True, Color=C("#006233"), StrokeWidth=0.03 * T)
        st.setStyle(skia.Paint.kStroke_Style); st.setStrokeJoin(skia.Paint.kMiter_Join)
        path = skia.Path(); order = [0, 2, 4, 1, 3]
        path.moveTo(*pts[order[0]])
        for k in order[1:]:
            path.lineTo(*pts[k])
        path.close()
        c.drawPath(path, st)
    elif key == "usa26":
        # 1837-1845 flag: 26 stars (rows of 7-6-7-6, a common period arrangement)
        for i in range(13):
            c.drawRect(R(0, i / 13, 1, 1 / 13 + 0.002), P(C("#B22234") if i % 2 == 0 else C("#FFFFFF")))
        cw, ch = 0.52, 7 / 13
        c.drawRect(R(0, 0, cw, ch), P(C("#3C3B6E")))
        rows = [7, 6, 7, 6]
        for r, n in enumerate(rows):
            for k in range(n):
                x = ((k + 0.5) / 7 + (0.5 / 7 if n == 6 else 0)) * cw
                y = (r + 0.5) / 4 * ch
                rad = 0.024
                pts = []
                for i in range(10):
                    rr = rad if i % 2 == 0 else rad * 0.4
                    a = -math.pi / 2 + i * math.pi / 5
                    pts.append(skia.Point(x * T + rr * T * math.cos(a), y * T + rr * T * math.sin(a)))
                path = skia.Path(); path.addPoly(pts, True)
                c.drawPath(path, P(C("#FFFFFF")))
    elif key == "usa30":
        # 1848-1851 flag: 30 stars (5 rows of 6)
        for i in range(13):
            c.drawRect(R(0, i / 13, 1, 1 / 13 + 0.002), P(C("#B22234") if i % 2 == 0 else C("#FFFFFF")))
        cw, ch = 0.52, 7 / 13
        c.drawRect(R(0, 0, cw, ch), P(C("#3C3B6E")))
        for r in range(5):
            for k in range(6):
                x = (k + 0.5) / 6 * cw
                y = (r + 0.5) / 5 * ch
                rad = 0.021
                pts = []
                for i in range(10):
                    rr = rad if i % 2 == 0 else rad * 0.4
                    a = -math.pi / 2 + i * math.pi / 5
                    pts.append(skia.Point(x * T + rr * T * math.cos(a), y * T + rr * T * math.sin(a)))
                path = skia.Path(); path.addPoly(pts, True)
                c.drawPath(path, P(C("#FFFFFF")))
    elif key in USA_ROWS:
        # period flags with a common star arrangement (rows of stars; no official pattern before 1912)
        for i in range(13):
            c.drawRect(R(0, i / 13, 1, 1 / 13 + 0.002), P(C("#B22234") if i % 2 == 0 else C("#FFFFFF")))
        cw, ch = 0.52, 7 / 13
        c.drawRect(R(0, 0, cw, ch), P(C("#3C3B6E")))
        rows = USA_ROWS[key]
        mx = max(rows)
        for r, n in enumerate(rows):
            for k in range(n):
                x = (k + 0.5 + (mx - n) / 2) / mx * cw
                y = (r + 0.5) / len(rows) * ch
                rad = 0.020
                pts = []
                for i in range(10):
                    rr = rad if i % 2 == 0 else rad * 0.4
                    a = -math.pi / 2 + i * math.pi / 5
                    pts.append(skia.Point(x * T + rr * T * math.cos(a), y * T + rr * T * math.sin(a)))
                path = skia.Path(); path.addPoly(pts, True)
                c.drawPath(path, P(C("#FFFFFF")))
    elif key == "usa50":
        for i in range(13):
            c.drawRect(R(0, i / 13, 1, 1 / 13 + 0.002), P(C("#B22234") if i % 2 == 0 else C("#FFFFFF")))
        cw, ch = 0.52, 7 / 13
        c.drawRect(R(0, 0, cw, ch), P(C("#3C3B6E")))
        for r in range(9):
            n = 6 if r % 2 == 0 else 5
            for k in range(n):
                x = ((k + 0.5) / 6 if r % 2 == 0 else (k + 1) / 6) * cw
                y = (r + 0.5) / 9 * ch
                rad = 0.018
                pts = []
                for i in range(10):
                    rr = rad if i % 2 == 0 else rad * 0.4
                    a = -math.pi / 2 + i * math.pi / 5
                    pts.append(skia.Point(x * T + rr * T * math.cos(a), y * T + rr * T * math.sin(a)))
                path = skia.Path(); path.addPoly(pts, True)
                c.drawPath(path, P(C("#FFFFFF")))
    elif key == "india":
        for i, h in enumerate(["#FF9933", "#FFFFFF", "#138808"]):
            c.drawRect(R(0, i / 3, 1, 1 / 3 + 0.002), P(C(h)))
        cx, cy, rr = 0.5 * T, 0.5 * T, 0.135 * T
        navy = C("#000080")
        ring = skia.Paint(AntiAlias=True, Color=navy, StrokeWidth=0.022 * T); ring.setStyle(skia.Paint.kStroke_Style)
        c.drawCircle(cx, cy, rr, ring)
        sp = skia.Paint(AntiAlias=True, Color=navy, StrokeWidth=0.007 * T); sp.setStyle(skia.Paint.kStroke_Style)
        for k in range(24):
            a = k * math.tau / 24
            c.drawLine(cx, cy, cx + rr * math.cos(a), cy + rr * math.sin(a), sp)
        c.drawCircle(cx, cy, 0.03 * T, P(navy))
    elif key == "portugal":
        c.drawRect(R(0, 0, 1, 1), P(C("#DA291C")))
        c.drawRect(R(0, 0, 0.4, 1), P(C("#046A38")))
        cx, cy, rr = 0.4 * T, 0.5 * T, 0.19 * T
        gold = C("#FFE000")
        ring = skia.Paint(AntiAlias=True, Color=gold, StrokeWidth=0.034 * T); ring.setStyle(skia.Paint.kStroke_Style)
        c.drawCircle(cx, cy, rr, ring)
        thin = skia.Paint(AntiAlias=True, Color=gold, StrokeWidth=0.014 * T); thin.setStyle(skia.Paint.kStroke_Style)
        c.drawOval(skia.Rect.MakeLTRB(cx - rr, cy - rr * 0.32, cx + rr, cy + rr * 0.32), thin)
        c.drawLine(cx - rr, cy, cx + rr, cy, thin)
        # simplified shield: white with red border
        w, h = 0.17 * T, 0.2 * T
        sh = skia.Path()
        sh.moveTo(cx - w / 2, cy - h / 2); sh.lineTo(cx + w / 2, cy - h / 2); sh.lineTo(cx + w / 2, cy + h * 0.12)
        sh.quadTo(cx + w / 2, cy + h / 2, cx, cy + h / 2); sh.quadTo(cx - w / 2, cy + h / 2, cx - w / 2, cy + h * 0.12); sh.close()
        c.drawPath(sh, P(C("#DA291C")))
        inner = skia.Path()
        k = 0.72
        inner.moveTo(cx - w * k / 2, cy - h * k / 2); inner.lineTo(cx + w * k / 2, cy - h * k / 2); inner.lineTo(cx + w * k / 2, cy + h * k * 0.12)
        inner.quadTo(cx + w * k / 2, cy + h * k / 2, cx, cy + h * k / 2); inner.quadTo(cx - w * k / 2, cy + h * k / 2, cx - w * k / 2, cy + h * k * 0.12); inner.close()
        c.drawPath(inner, P(C("#FFFFFF")))
        for dx, dy in [(0, -0.05), (-0.035, 0.0), (0.035, 0.0), (0, 0.05), (0, 0.0)]:
            c.drawRect(skia.Rect.MakeXYWH(cx + dx * T - 0.012 * T, cy + dy * T - 0.016 * T, 0.024 * T, 0.032 * T), P(C("#003399")))
    elif key == "france":
        for i, h in enumerate(["#0055A4", "#FFFFFF", "#EF4135"]):
            c.drawRect(R(i / 3, 0, 1 / 3 + 0.002, 1), P(C(h)))
    elif key == "ussr":
        c.drawRect(R(0, 0, 1, 1), P(C("#CC0000")))
        gold = C("#FFD700")
        # star
        pts = []
        for i in range(10):
            rr = 0.05 if i % 2 == 0 else 0.02
            a = -math.pi / 2 + i * math.pi / 5
            pts.append(skia.Point((0.30 + rr * math.cos(a)) * T, (0.20 + rr * math.sin(a)) * T))
        st = skia.Path(); st.addPoly(pts, True); c.drawPath(st, P(gold))
        # hammer and sickle (simplified)
        sk = skia.Paint(AntiAlias=True, Color=gold, StrokeWidth=0.035 * T); sk.setStyle(skia.Paint.kStroke_Style)
        sk.setStrokeCap(skia.Paint.kRound_Cap)
        c.drawArc(skia.Rect.MakeXYWH(0.20 * T, 0.27 * T, 0.2 * T, 0.2 * T), 200, 250, False, sk)
        hm = skia.Paint(AntiAlias=True, Color=gold, StrokeWidth=0.03 * T); hm.setStyle(skia.Paint.kStroke_Style)
        c.drawLine(0.24 * T, 0.46 * T, 0.37 * T, 0.31 * T, hm)
        c.save(); c.translate(0.37 * T, 0.31 * T); c.rotate(-48)
        c.drawRect(skia.Rect.MakeXYWH(-0.06 * T, -0.025 * T, 0.12 * T, 0.05 * T), P(gold)); c.restore()
    elif key == "russia":                              # 1883-1917 national flag: white, blue, red
        for i, h in enumerate(["#FFFFFF", "#0039A6", "#D52B1E"]):
            c.drawRect(R(0, i / 3, 1, 1 / 3 + 0.002), P(C(h)))
    elif key == "japan":                               # Hinomaru (national flag), disc 3/5 of the hoist
        c.drawRect(R(0, 0, 1, 1), P(C("#FFFFFF")))
        c.drawCircle(0.5 * T, 0.5 * T, 0.30 * T, P(C("#BC002D")))
    else:
        raise ValueError(key)
    img = s.makeImageSnapshot()
    arr = np.asarray(img.convert(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType).toarray())[:, :, :3].astype(np.float32) / 255.0
    return arr


def ramp(v, stops):
    v = np.clip(v, 0, 1)
    xs = np.array([s[0] for s in stops])
    out = np.zeros(v.shape + (3,), np.float32)
    for ch in range(3):
        out[..., ch] = np.interp(v, xs, [s[1][ch] for s in stops])
    return out


def make_ball(key):
    tex = flag_texture(key)
    n = N * SS
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    cx = cy = (n - 1) / 2
    R = n * 0.485
    dx, dy = (xx - cx) / R, (yy - cy) / R
    r = np.sqrt(dx * dx + dy * dy)
    rim_in = 0.915
    inside = r <= 1.0
    # --- sphere body
    rb = np.clip(r / rim_in, 0, 0.99999)
    bx, by = dx / rim_in, dy / rim_in
    nz = np.sqrt(np.clip(1 - bx * bx - by * by, 0, 1))
    lon = np.arctan2(bx, nz)
    lat = np.arcsin(np.clip(by, -1, 1))
    a = 0.30   # 0 = flat decal, 1 = full spherical wrap
    u = 0.5 + 0.5 * 0.99 * ((1 - a) * bx + a * lon / (math.pi / 2))
    v = 0.5 + 0.5 * 0.99 * ((1 - a) * by + a * lat / (math.pi / 2))
    coords = [np.clip(v * (T - 1), 0, T - 1), np.clip(u * (T - 1), 0, T - 1)]
    col = np.stack([map_coordinates(tex[..., ch], coords, order=1) for ch in range(3)], -1)
    L = np.array([-0.42, -0.62, 0.66]); L /= np.linalg.norm(L)
    ndl = np.clip(bx * L[0] + by * L[1] + nz * L[2], 0, 1)
    shade = 0.60 + 0.50 * ndl
    ao = 1 - 0.30 * np.clip((by - 0.15) / 0.85, 0, 1) ** 1.5
    fres = 1 - 0.22 * np.clip((rb - 0.75) / 0.25, 0, 1) ** 2
    col = col * (shade * ao * fres)[..., None]
    # specular: sharp + soft gloss blob
    Hh = L + np.array([0, 0, 1.0]); Hh /= np.linalg.norm(Hh)
    ndh = np.clip(bx * Hh[0] + by * Hh[1] + nz * Hh[2], 0, 1)
    spec = 0.38 * ndh ** 70 + 0.10 * ndh ** 8
    gx, gy = bx + 0.38, by + 0.46
    gloss = 0.22 * np.exp(-(gx * gx * 3.2 + gy * gy * 7.0))
    col = col + (spec + gloss)[..., None]
    # bounce light at bottom
    col = col + (0.06 * np.clip(by, 0, 1) ** 3)[..., None] * np.array([1.0, 0.85, 0.5])
    # --- gold rim (torus profile)
    in_rim = (r > rim_in) & inside
    t = (r - rim_in) / (1 - rim_in) * 2 - 1           # -1 inner edge .. 1 outer edge
    th = np.arctan2(dy, dx)
    tube_nz = np.sqrt(np.clip(1 - t * t, 0, 1))
    rnx, rny = np.cos(th) * t, np.sin(th) * t
    rdl = np.clip(rnx * L[0] + rny * L[1] + tube_nz * L[2], 0, 1)
    m = 0.18 + 0.62 * rdl + 0.10 * np.cos(3 * th + 0.7) + 0.06 * np.cos(9 * th)
    gold = ramp(m, [(0.0, (0.25, 0.14, 0.03)), (0.3, (0.55, 0.35, 0.08)), (0.55, (0.84, 0.62, 0.18)),
                    (0.78, (0.98, 0.84, 0.38)), (0.92, (1.0, 0.95, 0.70)), (1.0, (1.0, 1.0, 0.92))])
    rspec = np.clip(rnx * Hh[0] + rny * Hh[1] + tube_nz * Hh[2], 0, 1) ** 40
    gold = gold + (0.6 * rspec)[..., None]
    # dark separation lines
    edge_in = np.exp(-((r - rim_in) / 0.006) ** 2)
    edge_out = np.exp(-((r - 1.0) / 0.007) ** 2)
    col = np.where(in_rim[..., None], gold, col)
    col = col * (1 - 0.55 * edge_in)[..., None] * (1 - 0.6 * edge_out)[..., None]
    col = np.clip(col, 0, 1)
    alpha = np.clip((1.0 - r) * R + 0.5, 0, 1)
    rgba = np.concatenate([col, alpha[..., None]], -1)
    img = Image.fromarray((rgba * 255).astype(np.uint8), "RGBA").resize((N, N), Image.LANCZOS)
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    force = "--force" in sys.argv
    keys = sys.argv[1:] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else ["iceland", "uk", "germany", "denmark", "usa48", "spain", "morocco", "usa50"]
    for key in [k for k in keys if not k.startswith("-")]:
        p = OUT / f"{key}.png"
        if p.exists() and not force:
            print("keep", p)
            continue
        make_ball(key).save(p)
        print("wrote", p)


if __name__ == "__main__":
    main()
