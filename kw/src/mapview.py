"""Natural map layer + map overlays (tints, dim, lines, routes, arrows, pins, labels, glows).

Camera for map shots: (lon, lat, z) where z = visible width in degrees of longitude (Mercator).
Map units for overlay paths: (lon, -merc_y(lat)).
"""
import json, math
from functools import lru_cache
from pathlib import Path
import numpy as np
import skia
from PIL import Image
from .draw import (ROOT, W, H, fill, stroke, rgb, with_alpha, clamp, lerp, ease, smooth, ease_out_back,
                   draw_text, text_width, rrect, blur, rad_grad, hash01, mix, path_from, SAMPLING, load_image,
                   draw_image_rect)
from .mapbake import merc_y, merc_lat, read_gshhs, chaikin, geojson_polys
from . import hud

Image.MAX_IMAGE_PIXELS = None
INK = rgb("#0f1117")


class MapView:
    def __init__(self, ep, scale, lon_center=-15.0):
        self.ep = ep
        self.S = scale
        self.lon_c = lon_center
        meta = json.loads((ROOT / f"build/maps/{ep}/atlas.json").read_text())["levels"]
        self.levels = sorted(meta, key=lambda m: m["ppd"])
        self._imgs = {}
        self._paths = {}
        self._centroids = {}

    # ---------------------------------------------------------- images
    def img(self, name):
        if name not in self._imgs:
            im = np.asarray(Image.open(ROOT / f"build/maps/{self.ep}/{name}.png").convert("RGB"))
            h, w = im.shape[:2]
            f = 48
            ax = np.minimum(np.arange(w), np.arange(w)[::-1]) / f
            ay = np.minimum(np.arange(h), np.arange(h)[::-1]) / f
            alpha = (np.clip(np.minimum(ay[:, None], ax[None, :]), 0, 1) * 255).astype(np.uint8)
            rgba = np.dstack([im, alpha])
            simg = skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType,
                                        alphaType=skia.kUnpremul_AlphaType)
            self._imgs[name] = simg.withDefaultMipmaps()
        return self._imgs[name]

    # ---------------------------------------------------------- transforms
    @staticmethod
    def matrix(cam):
        lon, lat, z = cam
        s = W / z
        m = skia.Matrix()
        m.setTranslate(W / 2, H / 2)
        m.preScale(s, s)
        m.preTranslate(-lon, float(merc_y(lat)))
        return m

    @staticmethod
    def proj(cam, lon, lat):
        clon, clat, z = cam
        s = W / z
        return (W / 2 + (lon - clon) * s, H / 2 - (float(merc_y(lat)) - float(merc_y(clat))) * s)

    def draw_base(self, c, cam):
        lon, lat, z = cam
        s = W / z
        need = s * self.S                       # device pixels per degree
        cy = float(merc_y(lat))
        vx0, vx1 = lon - z / 2, lon + z / 2
        vh = z * H / W
        vy0, vy1 = cy - vh / 2, cy + vh / 2
        c.drawColor(rgb("#9cc3dc"))
        prev = None
        for L in self.levels:
            covers = L["lon0"] <= vx0 and L["lon1"] >= vx1 and L["y0"] <= vy0 and L["y1"] >= vy1
            intersects = not (L["lon1"] < vx0 or L["lon0"] > vx1 or L["y1"] < vy0 or L["y0"] > vy1)
            if not intersects:
                continue
            if prev is None:
                a = 1.0
            else:
                ratio = need / prev["ppd"]
                a = smooth((ratio - 0.55) / 0.5)
            if a <= 0.002:
                continue
            m = self.matrix(cam)
            c.save()
            c.concat(m)
            rect = skia.Rect.MakeLTRB(L["lon0"], -L["y1"], L["lon1"], -L["y0"])
            p = skia.Paint(AntiAlias=False)
            if a < 0.999:
                p.setAlphaf(a)
            c.drawImageRect(self.img(L["name"]), rect, SAMPLING, p)
            c.restore()
            if covers and a >= 0.999:
                prev = L
            elif prev is None:
                prev = L
            else:
                prev = L if a > 0.5 else prev

    # ---------------------------------------------------------- geometry
    def country_path(self, iso):
        if iso in self._paths:
            return self._paths[iso]
        path = skia.Path()
        path.setFillType(skia.PathFillType.kEvenOdd)
        pts_all = []
        if iso == "ISL_hi":
            for lev, lon, lat in read_gshhs("f", (-25.5, -12.5, 62.8, 67.2), max_level=1):
                if lon.mean() < -25.5 or lon.mean() > -12.5 or lat.mean() < 62.8 or lat.mean() > 67.2:
                    continue
                ring = chaikin(np.stack([lon, lat], 1), 1)
                self._add_ring(path, ring)
                pts_all.append(ring)
        else:
            for props, rings in geojson_polys(ROOT / "data/ne/ne_10m_admin_0_countries.geojson",
                                              keep=lambda p: p.get("ADM0_A3") == iso):
                for ring in rings:
                    self._add_ring(path, ring)
                    pts_all.append(ring)
        self._paths[iso] = path
        if pts_all:
            big = max(pts_all, key=len)
            lon = np.degrees(np.unwrap(np.radians(big[:, 0])))
            lon += 360 * np.round((self.lon_c - lon.mean()) / 360)
            self._centroids[iso] = (float(np.mean(lon)), float(merc_lat(np.mean(merc_y(big[:, 1])))))
        return path

    def _add_ring(self, path, ring):
        lon = np.degrees(np.unwrap(np.radians(ring[:, 0])))
        lon += 360 * np.round((self.lon_c - lon.mean()) / 360)
        y = -merc_y(ring[:, 1])
        if len(lon) > 2:
            path.addPoly([skia.Point(float(a), float(b)) for a, b in zip(lon, y)], True)

    def centroid(self, iso):
        self.country_path(iso)
        return self._centroids.get(iso, (0.0, 0.0))

    # ---------------------------------------------------------- overlays
    def draw_overlay(self, c, pr, t, cam):
        fn = getattr(self, "ov_" + pr["kind"], None)
        if fn is None:
            raise KeyError(f"unknown map overlay {pr['kind']}")
        fn(c, pr, t, cam, pr["p"])

    def _fade(self, pr, t, tin=0.35, tout=0.3):
        a_in = 1.0 if pr["instant"] else clamp((t - pr["t0"]) / tin)
        a_out = clamp((pr["t1"] - t) / tout)
        return a_in, a_out

    def ov_dim(self, c, pr, t, cam, p):
        a_in, a_out = self._fade(pr, t, 0.5, 0.4)
        a = min(a_in, a_out) * p.get("amount", 0.5)
        if a <= 0:
            return
        c.save()
        for iso in p.get("keep", []):
            c.save(); c.concat(self.matrix(cam))
            c.clipPath(self.country_path(iso), skia.ClipOp.kDifference, True)
            c.restore()
        c.drawColor(with_alpha(rgb("#0b1424"), a))
        c.restore()

    def ov_tint(self, c, pr, t, cam, p):
        a_in, a_out = self._fade(pr, t, p.get("reveal", 0.9), 0.35)
        if a_out <= 0:
            return
        isos = p["iso"] if isinstance(p["iso"], (list, tuple)) else [p["iso"]]
        col = rgb(p.get("color", "#ffc83d"))
        s = W / cam[2]
        for k, iso in enumerate(isos):
            path = self.country_path(iso)
            u = 1.0 if pr["instant"] else clamp((t - pr["t0"] - k * p.get("stagger", 0.0)) / p.get("reveal", 0.9))
            if u <= 0:
                continue
            clon, clat = p.get("center", self.centroid(iso))
            c.save()
            c.concat(self.matrix(cam))
            if u < 1:
                rad = ease("out", u) * p.get("radius", 30.0)
                circ = skia.Path(); circ.addCircle(clon, -float(merc_y(clat)), rad)
                c.clipPath(circ, doAntiAlias=True)
            pulse = 1 + 0.15 * math.sin(t * 4) if p.get("pulse") else 1
            fa = p.get("alpha", 0.45) * a_out
            c.drawPath(path, fill(with_alpha(col, fa)))
            if p.get("glow", True):
                for wpx, al in [(16, 0.10), (9, 0.18), (4, 0.45)]:
                    c.drawPath(path, stroke(with_alpha(col, al * a_out * pulse), wpx / s))
                c.drawPath(path, stroke(with_alpha(mix(col, rgb("#ffffff"), 0.5), 0.9 * a_out), 1.6 / s))
            c.restore()

    def _line_pts(self, cam, pts, curve=0.0, n=64):
        # pts in lon/lat -> screen; optional quadratic bulge for a 2-point arc
        P = [self.proj(cam, lo, la) for lo, la in pts]
        if len(P) == 2 and curve:
            (x0, y0), (x1, y1) = P
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            dx, dy = x1 - x0, y1 - y0
            L = math.hypot(dx, dy) + 1e-6
            cx, cy = mx - dy / L * curve * L, my + dx / L * curve * L
            out = []
            for i in range(n + 1):
                u = i / n
                out.append(((1 - u) ** 2 * x0 + 2 * (1 - u) * u * cx + u * u * x1,
                            (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cy + u * u * y1))
            return out
        if len(P) > 2 and curve:
            from .draw import smooth_path
        return P

    @staticmethod
    def _partial(P, u):
        """Polyline truncated to fraction u of its length; returns (points, end_point, end_angle)."""
        seg = [math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]) for i in range(len(P) - 1)]
        tot = sum(seg) or 1
        target = tot * clamp(u)
        out = [P[0]]
        acc = 0
        ang = 0
        for i, sl in enumerate(seg):
            ang = math.atan2(P[i + 1][1] - P[i][1], P[i + 1][0] - P[i][0])
            if acc + sl >= target:
                f = (target - acc) / (sl or 1)
                pe = (lerp(P[i][0], P[i + 1][0], f), lerp(P[i][1], P[i + 1][1], f))
                out.append(pe)
                return out, pe, ang
            out.append(P[i + 1])
            acc += sl
        return out, P[-1], ang

    def ov_line(self, c, pr, t, cam, p):
        a_in, a_out = self._fade(pr, t, 0.15, 0.3)
        if a_out <= 0:
            return
        P = self._line_pts(cam, p["pts"], p.get("curve", 0.0))
        u = 1.0 if pr["instant"] else clamp((t - pr["t0"]) / p.get("draw", 0.8))
        pts, pe, ang = self._partial(P, ease("io", u))
        col = rgb(p.get("color", "#ffffff"))
        wpx = p.get("width", 7)
        cut = p.get("cut")          # seconds after t0 when the line snaps
        path = path_from(pts, close=False)
        pa = stroke(with_alpha(col, a_out), wpx)
        if p.get("dash", True):
            pa.setPathEffect(skia.DashPathEffect.Make([wpx * 2.6, wpx * 1.8], -t * 60 * p.get("flow", 1.0)))
        sh = stroke(with_alpha(INK, 0.45 * a_out), wpx + 5)
        if p.get("dash", True):
            sh.setPathEffect(skia.DashPathEffect.Make([wpx * 2.6, wpx * 1.8], -t * 60 * p.get("flow", 1.0)))
        if cut is not None and t >= pr["t0"] + cut:
            k = t - pr["t0"] - cut
            gap = 0.03 + 0.08 * ease("out", clamp(k / 0.4))
            droop = ease("inq", clamp(k / 0.9)) * 60
            ccol = rgb(p.get("cut_color", "#ff4d4d"))
            for lo, hi, end_side in [(0.0, 0.5 - gap, "hi"), (0.5 + gap, 1.0, "lo")]:
                seg = self._sub(P, lo, hi)
                n = len(seg)
                seg = [(x, y + droop * ((i / max(1, n - 1)) if end_side == "hi" else (1 - i / max(1, n - 1))) ** 3)
                       for i, (x, y) in enumerate(seg)]
                c.drawPath(path_from(seg, close=False), stroke(with_alpha(INK, 0.45 * a_out), wpx + 5))
                c.drawPath(path_from(seg, close=False), stroke(with_alpha(ccol, a_out), wpx))
            mx, my = self._partial(P, 0.5)[1]
            if k < 0.5:
                for i in range(12):
                    an = hash01(i, "sp") * math.tau
                    rr = k * 260 * (0.5 + hash01(i, "r"))
                    c.drawCircle(mx + math.cos(an) * rr, my + math.sin(an) * rr, 7 * (1 - k * 2), fill(rgb("#ffd23f")))
            return
        c.drawPath(path, sh)
        c.drawPath(path, pa)
        if p.get("head") and u > 0.02:
            self._arrowhead(c, pe, ang, col, wpx * 3.2, a_out)

    def _sub(self, P, lo, hi, n=40):
        return [self._partial(P, lo + (hi - lo) * i / n)[1] for i in range(n + 1)]

    @staticmethod
    def _frac(P, q):
        best, bi = 1e18, 0
        for i, pp in enumerate(P):
            d = (pp[0] - q[0]) ** 2 + (pp[1] - q[1]) ** 2
            if d < best:
                best, bi = d, i
        return bi / max(1, len(P) - 1)

    def _arrowhead(self, c, pe, ang, col, size, a):
        x, y = pe
        pts = [(x + math.cos(ang) * size, y + math.sin(ang) * size),
               (x + math.cos(ang + 2.5) * size * 0.8, y + math.sin(ang + 2.5) * size * 0.8),
               (x + math.cos(ang - 2.5) * size * 0.8, y + math.sin(ang - 2.5) * size * 0.8)]
        hp = path_from(pts)
        c.drawPath(hp, stroke(with_alpha(INK, 0.5 * a), 6))
        c.drawPath(hp, fill(with_alpha(col, a)))

    def ov_arrow(self, c, pr, t, cam, p):
        q = dict(p); q.setdefault("dash", False); q.setdefault("head", True); q.setdefault("width", 12)
        q.setdefault("color", "#ff4d4d")
        self.ov_line(c, pr, t, cam, q)

    def ov_route(self, c, pr, t, cam, p):
        a_in, a_out = self._fade(pr, t, 0.2, 0.3)
        if a_out <= 0:
            return
        P = self._line_pts(cam, p["pts"], p.get("curve", 0.0))
        u = 1.0 if pr["instant"] else clamp((t - pr["t0"] - p.get("delay", 0.0)) / p.get("travel", 2.0))
        pts, pe, ang = self._partial(P, ease("io", u))
        col = rgb(p.get("color", "#ffffff"))
        trail = stroke(with_alpha(col, 0.9 * a_out), 6)
        trail.setPathEffect(skia.DashPathEffect.Make([14, 12], -t * 40))
        c.drawPath(path_from(pts, close=False), stroke(with_alpha(INK, 0.4 * a_out), 10))
        c.drawPath(path_from(pts, close=False), trail)
        n = p.get("n", 1)
        gap = p.get("gap", 0.045)
        for k in range(n):
            uk = clamp(u - k * gap)
            if u - k * gap <= 0 and k > 0:
                continue
            _, pk, ak = self._partial(P, ease("io", uk) if k == 0 else max(0.0, ease("io", u) - k * gap))
            pop = clamp((u - k * gap) / 0.05) if k > 0 else 1.0
            kinds = p.get("kinds", ["cruiser", "cruiser", "destroyer", "destroyer"])
            self._ship_icon(c, pk[0], pk[1], p.get("icon_size", 1.0) * (0.6 + 0.4 * pop), a_out * pop,
                            kinds[k % len(kinds)] if n > 1 else p.get("ship", "destroyer"),
                            facing=-1 if math.cos(ak) < 0 else 1, t=t + k)

    def _ship_icon(self, c, x, y, sz, a, kind, facing, t):
        s = 1.0 * sz
        bob = math.sin(t * 3) * 2
        c.save(); c.translate(x, y + bob); c.scale(facing * s, s)
        c.saveLayerAlpha(None, int(255 * a))
        L = 64 if kind == "cruiser" else 50
        hull = path_from([(-L, -4), (L + 10, -4), (L - 4, 10), (-L + 6, 10)])
        c.drawPath(hull, fill(rgb("#5d6873")))
        c.drawPath(hull, stroke(INK, 3))
        c.drawRect(skia.Rect.MakeLTRB(-L * 0.45, -16, L * 0.35, -4), fill(rgb("#7b8794")))
        c.drawRect(skia.Rect.MakeLTRB(-L * 0.45, -16, L * 0.35, -4), stroke(INK, 2.5))
        nf = 3 if kind == "cruiser" else 2
        for i in range(nf):
            fx = -L * 0.3 + i * 18
            c.drawRect(skia.Rect.MakeLTRB(fx, -30, fx + 10, -16), fill(rgb("#6d7884")))
            c.drawRect(skia.Rect.MakeLTRB(fx, -30, fx + 10, -16), stroke(INK, 2.5))
            c.drawRect(skia.Rect.MakeLTRB(fx, -32, fx + 10, -27), fill(INK))
        c.drawLine(L * 0.2, -16, L * 0.2, -40, stroke(INK, 2.5))
        # wake
        for i in range(3):
            ph = (t * 1.5 + i / 3) % 1
            c.drawLine(-L - 8 - ph * 40, 6 + i * 2, -L - 30 - ph * 60, 6 + i * 2, stroke(with_alpha(rgb("#ffffff"), 0.7 * (1 - ph)), 3))
        c.restore(); c.restore()

    def ov_pin(self, c, pr, t, cam, p):
        a_in, a_out = self._fade(pr, t, 0.35, 0.25)
        if a_out <= 0:
            return
        x, y = self.proj(cam, p["lon"], p["lat"])
        col = rgb(p.get("color", "#d7263d"))
        u = 1.0 if pr["instant"] else clamp((t - pr["t0"]) / 0.4)
        drop = (1 - ease("out", u)) * -120
        sc = p.get("size", 1.0)
        c.save(); c.translate(x, y + drop); c.scale(sc, sc)
        c.saveLayerAlpha(None, int(255 * a_out * clamp(u * 3)))
        # ripple
        ph = (t * 0.9) % 1
        c.drawCircle(0, 0, 10 + ph * 60, stroke(with_alpha(col, 0.6 * (1 - ph)), 4))
        pp = skia.Path()
        pp.moveTo(0, 0)
        pp.cubicTo(-30, -36, -26, -74, 0, -74)
        pp.cubicTo(26, -74, 30, -36, 0, 0)
        sh = fill(with_alpha(rgb("#000000"), 0.35)); blur(sh, 5)
        c.save(); c.translate(5, 6); c.drawPath(pp, sh); c.restore()
        c.drawPath(pp, fill(col)); c.drawPath(pp, stroke(INK, 4))
        c.drawCircle(0, -48, 11, fill(rgb("#ffffff")))
        c.restore(); c.restore()
        if p.get("label"):
            self._label_box(c, p["label"], x, y + drop, p.get("side", "right"), a_out * clamp(u * 2),
                            p.get("label_size", 40), col)

    def _label_box(self, c, text, x, y, side, a, size, col):
        tw = text_width(text, "bold", size)
        w, h = tw + 36, size * 1.45
        if side == "right":
            bx, by = x + 34, y - 60 - h / 2
        elif side == "left":
            bx, by = x - 34 - w, y - 60 - h / 2
        elif side == "below":
            bx, by = x - w / 2, y + 20
        else:
            bx, by = x - w / 2, y - 100 - h
        # keep inside safe area
        bx = clamp(bx, hud.SAFE_L, hud.SAFE_R - w)
        by = clamp(by, 170, 1500 - h)
        c.save(); c.saveLayerAlpha(None, int(255 * a))
        sh = fill(with_alpha(rgb("#000000"), 0.35)); blur(sh, 6)
        c.drawRRect(rrect(bx + 3, by + 6, w, h, 12), sh)
        c.drawRRect(rrect(bx, by, w, h, 12), fill(with_alpha(rgb("#101826"), 0.92)))
        c.drawRRect(rrect(bx, by, w, h, 12), stroke(col, 3))
        draw_text(c, text, bx + 18, by + h * 0.68, "bold", size, rgb("#ffffff"))
        c.restore(); c.restore()

    def ov_label(self, c, pr, t, cam, p):
        a_in, a_out = self._fade(pr, t, 0.4, 0.3)
        a = min(a_in, a_out)
        if a <= 0:
            return
        x, y = self.proj(cam, p["lon"], p["lat"])
        style = p.get("style", "country")
        size = p.get("size", 46)
        text = p["text"]
        if style == "sea":
            col = rgb(p.get("color", "#1d4a78"))
            tw = text_width(text, "bold", size) + 6 * (len(text) - 1)
            x = clamp(x, hud.SAFE_L + tw / 2, hud.SAFE_R - tw / 2)
            draw_text(c, text, x, y, "bold", size, with_alpha(col, a * 0.9), "center", spacing=6,
                      outline=with_alpha(rgb("#eaf6ff"), 0.85 * a), outline_w=3)
        else:
            col = rgb(p.get("color", "#ffffff"))
            tw = text_width(text, "cap", size) + 3 * (len(text) - 1)
            x = clamp(x, hud.SAFE_L + tw / 2, hud.SAFE_R - tw / 2)
            y = clamp(y, 180, 1500)
            sc = 0.85 + 0.15 * ease_out_back(a_in, 2)
            c.save(); c.translate(x, y); c.scale(sc, sc)
            draw_text(c, text, 0, 0, "cap", size, with_alpha(col, a), "center", spacing=3,
                      outline=with_alpha(INK, a), outline_w=size * 0.11,
                      shadow=(with_alpha(rgb("#000000"), 0.5 * a), 0, 4, 3))
            c.restore()

    def ov_glow(self, c, pr, t, cam, p):
        a_in, a_out = self._fade(pr, t, 0.5, 0.4)
        a = min(a_in, a_out)
        if a <= 0:
            return
        x, y = self.proj(cam, p["lon"], p["lat"])
        r = p.get("r", 220) * (1 + 0.06 * math.sin(t * 3))
        col = rgb(p.get("color", "#ffc83d"))
        c.drawCircle(x, y, r, rad_grad((x, y), r, [with_alpha(col, 0.55 * a), with_alpha(col, 0.18 * a), with_alpha(col, 0)], [0, 0.5, 1]))

    def ov_ball(self, c, pr, t, cam, p):
        a_in, a_out = self._fade(pr, t, 0.35, 0.3)
        if a_out <= 0:
            return
        x, y = self.proj(cam, p["lon"], p["lat"])
        r = p.get("r", 60)
        sc = 1.0 if pr["instant"] else ease_out_back(a_in, 2.2)
        bob = math.sin(t * 3 + hash01(p["ball"]) * 6) * 5
        c.save(); c.translate(x, y + bob); c.scale(sc, sc)
        c.saveLayerAlpha(None, int(255 * a_out))
        sh = fill(with_alpha(rgb("#000000"), 0.35)); blur(sh, 6)
        c.drawOval(skia.Rect.MakeXYWH(-r * 0.8, r * 0.85, r * 1.6, r * 0.3), sh)
        img = load_image(ROOT / "assets/gold" / f"{p['ball']}.png")
        draw_image_rect(c, img, skia.Rect.MakeLTRB(-r, -r, r, r))
        # tiny eyes so it reads as a character
        for ex in (-0.28, 0.28):
            c.drawOval(skia.Rect.MakeXYWH((ex + 0.08) * r - 0.15 * r, -0.32 * r, 0.30 * r, 0.40 * r), fill(rgb("#ffffff")))
            c.drawOval(skia.Rect.MakeXYWH((ex + 0.08) * r - 0.15 * r, -0.32 * r, 0.30 * r, 0.40 * r), stroke(INK, 0.05 * r))
            c.drawCircle((ex + 0.13) * r, -0.10 * r, 0.08 * r, fill(INK))
        c.restore(); c.restore()

    def ov_ring(self, c, pr, t, cam, p):
        a_in, a_out = self._fade(pr, t, 0.2, 0.3)
        if a_out <= 0:
            return
        x, y = self.proj(cam, p["lon"], p["lat"])
        col = rgb(p.get("color", "#ffd23f"))
        for k in range(3):
            ph = ((t - pr["t0"]) * 0.8 + k / 3) % 1
            c.drawCircle(x, y, 20 + ph * p.get("r", 160), stroke(with_alpha(col, 0.8 * (1 - ph) * a_out), 5))

    def ov_soldiers(self, c, pr, t, cam, p):
        """Little helmet icons appearing in a cluster (troop build-up)."""
        a_in, a_out = self._fade(pr, t, 0.2, 0.3)
        if a_out <= 0:
            return
        x0, y0 = self.proj(cam, p["lon"], p["lat"])
        n = p.get("n", 40)
        u = 1.0 if pr["instant"] else clamp((t - pr["t0"]) / p.get("grow", 1.5))
        col = rgb(p.get("color", "#6b6a45"))
        spread = p.get("spread", 160)
        for i in range(int(n * u)):
            ang = hash01(i, "a") * math.tau
            rr = math.sqrt(hash01(i, "r")) * spread
            x = x0 + math.cos(ang) * rr
            y = y0 + math.sin(ang) * rr * 0.7
            pop = ease_out_back(clamp((u * n - i) / 3), 2)
            s = 13 * pop
            c.drawOval(skia.Rect.MakeLTRB(x - s * 1.4, y - s * 0.2, x + s * 1.4, y + s * 0.35), fill(with_alpha(col, a_out)))
            arc = skia.Path(); arc.addArc(skia.Rect.MakeLTRB(x - s * 0.8, y - s * 0.9, x + s * 0.8, y + s * 0.5), 180, 180); arc.close()
            c.drawPath(arc, fill(with_alpha(mix(col, rgb("#ffffff"), 0.2), a_out)))
            c.drawPath(arc, stroke(with_alpha(INK, a_out), 2))
