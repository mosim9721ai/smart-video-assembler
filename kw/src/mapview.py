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
from .draw import (ROOT, W, H, fill, stroke, rgb, with_alpha, clamp, lerp, ease, smooth, ease_out_back, lin_grad,
                   draw_text, text_width, rrect, blur, rad_grad, hash01, mix, path_from, SAMPLING, load_image,
                   draw_image_rect)
from .mapbake import merc_y, merc_lat, read_gshhs, chaikin, geojson_polys
from . import hud

Image.MAX_IMAGE_PIXELS = None
INK = rgb("#0f1117")


class MapView:
    def __init__(self, ep, scale, lon_center=-15.0, countries=None, sea=None):
        self.ep = ep
        self.sea = sea or "#9cc3dc"
        self.countries = ROOT / (countries or "data/ne/ne_10m_admin_0_countries.geojson")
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

    def img_alt(self, level, name):
        key = f"{level}__{name}"
        if key not in self._imgs:
            im = np.asarray(Image.open(ROOT / f"build/maps/{self.ep}/{key}.png").convert("RGB"))
            rgba = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
            simg = skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType,
                                        alphaType=skia.kUnpremul_AlphaType)
            self._imgs[key] = simg.withDefaultMipmaps()
        return self._imgs[key]

    def _draw_alts(self, c, L, m, alts, alpha):
        for al in alts:
            box = L.get("alts", {}).get(al["name"])
            if not box:
                continue
            x0, y0, x1, y1 = box
            ppd = L["ppd"]
            rect = skia.Rect.MakeLTRB(L["lon0"] + x0 / ppd, -(L["y1"] - y0 / ppd), L["lon0"] + x1 / ppd, -(L["y1"] - y1 / ppd))
            c.save()
            c.concat(m)
            if al["r"] is not None:
                clon, clat = al["center"]
                circ = skia.Path(); circ.addCircle(clon, -float(merc_y(clat)), max(1e-6, al["r"]))
                c.clipPath(circ, skia.ClipOp.kIntersect if al["mode"] == "in" else skia.ClipOp.kDifference, True)
            p = skia.Paint(AntiAlias=False)
            if alpha < 0.999:
                p.setAlphaf(alpha)
            c.drawImageRect(self.img_alt(L["name"], al["name"]), rect, SAMPLING, p)
            c.restore()

    def draw_base(self, c, cam, alts=None):
        lon, lat, z = cam
        s = W / z
        need = s * self.S                       # device pixels per degree
        cy = float(merc_y(lat))
        vx0, vx1 = lon - z / 2, lon + z / 2
        vh = z * H / W
        vy0, vy1 = cy - vh / 2, cy + vh / 2
        c.drawColor(rgb(self.sea))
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
            # level + its baked recolours fade in together (a layer), so a half-faded level never leaks its
            # un-recoloured base through the recolour of the level below
            group = bool(alts) and a < 0.999 and any(al["name"] in L.get("alts", {}) for al in alts)
            if group:
                c.saveLayerAlpha(None, int(255 * a))
            c.save()
            c.concat(m)
            rect = skia.Rect.MakeLTRB(L["lon0"], -L["y1"], L["lon1"], -L["y0"])
            p = skia.Paint(AntiAlias=False)
            if a < 0.999 and not group:
                p.setAlphaf(a)
            c.drawImageRect(self.img(L["name"]), rect, SAMPLING, p)
            c.restore()
            if alts:
                self._draw_alts(c, L, m, alts, 1.0 if group else a)
            if group:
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
        if iso.startswith("GSHHS:"):
            from shapely.geometry import Polygon, box as sbox
            lon0, lon1, lat0, lat1 = map(float, iso[6:].split(","))
            bb = sbox(lon0, lat0, lon1, lat1)
            for lev, lon, lat in read_gshhs("f", (lon0, lon1, lat0, lat1), max_level=1):
                if lon.max() < lon0 or lon.min() > lon1 or lat.max() < lat0 or lat.min() > lat1:
                    continue
                try:
                    g = Polygon(np.stack([lon, lat], 1)).buffer(0).intersection(bb)
                except Exception:
                    continue
                geoms = getattr(g, "geoms", [g])
                for gg in geoms:
                    if gg.is_empty or gg.geom_type != "Polygon":
                        continue
                    ring = chaikin(np.asarray(gg.exterior.coords), 1)
                    self._add_ring(path, ring)
                    pts_all.append(ring)
        elif iso == "ISL_hi":
            for lev, lon, lat in read_gshhs("f", (-25.5, -12.5, 62.8, 67.2), max_level=1):
                if lon.mean() < -25.5 or lon.mean() > -12.5 or lat.mean() < 62.8 or lat.mean() > 67.2:
                    continue
                ring = chaikin(np.stack([lon, lat], 1), 1)
                self._add_ring(path, ring)
                pts_all.append(ring)
        elif iso.startswith("ADM1:"):
            # "ADM1:Goa" or "ADM1:<name>@<max centroid lon>" (pick parts of a multipart region); exterior rings only
            name, _, lmax = iso[5:].partition("@")
            for props, rings in geojson_polys(ROOT / "data/ne/ind_admin1.geojson", keep=lambda p: p.get("name") == name):
                ring = rings[0]
                if lmax and ring[:, 0].mean() >= float(lmax):
                    continue
                ring = chaikin(ring, 2)
                self._add_ring(path, ring)
                pts_all.append(ring)
        else:
            for props, rings in geojson_polys(self.countries, keep=lambda p: p.get("ADM0_A3") == iso):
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
            from . import mapfx
            g = getattr(mapfx, "ov_" + pr["kind"], None)
            if g is None:
                raise KeyError(f"unknown map overlay {pr['kind']}")
            return g(self, c, pr, t, cam, pr["p"])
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
        if kind == "heli":
            c.drawOval(skia.Rect.MakeLTRB(-34, -16, 34, 12), fill(rgb("#5d6b4f"))); c.drawOval(skia.Rect.MakeLTRB(-34, -16, 34, 12), stroke(INK, 3))
            c.drawLine(-30, -2, -70, -6, stroke(rgb("#5d6b4f"), 8)); c.drawLine(-30, -2, -70, -6, stroke(INK, 2))
            c.drawOval(skia.Rect.MakeLTRB(-60, -30, 60, -22), fill(with_alpha(rgb("#ffffff"), 0.5)))
            aa = t * 30
            c.drawLine(math.cos(aa) * 58, -26, -math.cos(aa) * 58, -26, stroke(INK, 3))
            c.drawRRect(rrect(10, -12, 18, 10, 4), fill(rgb("#7fb4d6")))
        elif kind == "trawler":
            hull = path_from([(-34, -6), (30, -6), (38, -14), (34, 6), (-30, 6)])
            c.drawPath(hull, fill(rgb("#2d3436"))); c.drawPath(hull, stroke(INK, 2.5))
            c.drawRect(skia.Rect.MakeLTRB(-30, -1, 34, 2), fill(rgb("#c0392b")))
            c.drawRect(skia.Rect.MakeLTRB(-26, -18, -6, -6), fill(rgb("#f2f2f0"))); c.drawRect(skia.Rect.MakeLTRB(-26, -18, -6, -6), stroke(INK, 2))
            c.drawLine(10, -6, 10, -30, stroke(INK, 2.5)); c.drawLine(10, -30, 30, -8, stroke(INK, 1.5))
            for i in range(2):
                ph = (t * 1.6 + i / 2) % 1
                c.drawLine(-34 - ph * 30, 4 + i * 2, -50 - ph * 40, 4 + i * 2, stroke(with_alpha(rgb("#ffffff"), 0.7 * (1 - ph)), 2.5))
        elif kind == "cg":
            hull = path_from([(-40, -6), (36, -6), (46, -14), (40, 8), (-36, 8)])
            c.drawPath(hull, fill(rgb("#8a96a3"))); c.drawPath(hull, stroke(INK, 2.5))
            c.drawRect(skia.Rect.MakeLTRB(-18, -22, 18, -6), fill(rgb("#f4f6f8"))); c.drawRect(skia.Rect.MakeLTRB(-18, -22, 18, -6), stroke(INK, 2))
            c.drawRect(skia.Rect.MakeLTRB(-6, -32, 4, -22), fill(rgb("#c9d1d9")))
            fx = -30
            c.drawLine(fx, -6, fx, -26, stroke(INK, 2))
            c.drawRect(skia.Rect.MakeXYWH(fx - 16, -26, 16, 11), fill(rgb("#02529C")))
            c.drawRect(skia.Rect.MakeXYWH(fx - 11, -26, 3, 11), fill(rgb("#DC1E35")))
            c.drawRect(skia.Rect.MakeXYWH(fx - 16, -22, 16, 3), fill(rgb("#DC1E35")))
            for i in range(3):
                ph = (t * 1.8 + i / 3) % 1
                c.drawLine(-40 - ph * 40, 5 + i * 2, -60 - ph * 60, 5 + i * 2, stroke(with_alpha(rgb("#ffffff"), 0.7 * (1 - ph)), 3))
        elif kind == "cod":
            wig = math.sin(t * 9) * 5
            body = skia.Path(); body.moveTo(-30, 0); body.quadTo(-4, -17, 26, 0); body.quadTo(-4, 17, -30, 0)
            c.drawPath(body, lin_grad((0, -14), (0, 14), [rgb("#c9b98a"), rgb("#8f7d54")])); c.drawPath(body, stroke(INK, 2.5))
            tail = path_from([(-28, 0), (-44, -11 + wig), (-44, 11 + wig)])
            c.drawPath(tail, fill(rgb("#a8956a"))); c.drawPath(tail, stroke(INK, 2.5))
            c.drawLine(-20, 2, 18, 2, stroke(with_alpha(rgb("#ffffff"), 0.7), 2))
            c.drawCircle(15, -4, 3, fill(INK))
        elif kind == "pillar":
            body = path_from([(-9, 8), (-7, -34), (7, -34), (9, 8)])
            c.drawPath(body, lin_grad((-9, 0), (9, 0), [rgb("#2f3438"), rgb("#8a939b"), rgb("#2a2e33")])); c.drawPath(body, stroke(INK, 2.5))
            c.drawPath(path_from([(-9, -34), (0, -46), (9, -34)]), fill(rgb("#495057")))
            c.drawPath(path_from([(-9, -34), (0, -46), (9, -34)]), stroke(INK, 2.5))
        elif kind == "van":
            c.drawRRect(rrect(-36, -26, 72, 30, 6), fill(rgb("#f2f2f0"))); c.drawRRect(rrect(-36, -26, 72, 30, 6), stroke(INK, 3))
            c.drawRect(skia.Rect.MakeLTRB(14, -22, 30, -10), fill(rgb("#7fb4d6")))
            for wx in (-20, 20):
                c.drawCircle(wx, 6, 8, fill(INK))
        elif kind == "sub":
            c.drawRRect(rrect(-50, -6, 100, 14, 7), fill(rgb("#2c3238"))); c.drawRRect(rrect(-50, -6, 100, 14, 7), stroke(INK, 3))
            c.drawRect(skia.Rect.MakeLTRB(0, -18, 14, -6), fill(rgb("#2c3238"))); c.drawRect(skia.Rect.MakeLTRB(0, -18, 14, -6), stroke(INK, 2))
        else:
            L = {"cruiser": 64, "frigate": 58, "lpd": 66, "corvette": 46, "destroyer": 50}.get(kind, 50)
            hull = path_from([(-L, -4), (L + 10, -4), (L - 4, 10), (-L + 6, 10)])
            c.drawPath(hull, fill(rgb("#5d6873"))); c.drawPath(hull, stroke(INK, 3))
            c.drawRect(skia.Rect.MakeLTRB(-L * 0.45, -16, L * 0.35, -4), fill(rgb("#7b8794")))
            c.drawRect(skia.Rect.MakeLTRB(-L * 0.45, -16, L * 0.35, -4), stroke(INK, 2.5))
            nf = {"cruiser": 3, "destroyer": 2}.get(kind, 1)
            for i in range(nf):
                fx = -L * 0.3 + i * 18
                c.drawRect(skia.Rect.MakeLTRB(fx, -30, fx + 10, -16), fill(rgb("#6d7884")))
                c.drawRect(skia.Rect.MakeLTRB(fx, -30, fx + 10, -16), stroke(INK, 2.5))
            c.drawLine(L * 0.2, -16, L * 0.2, -40, stroke(INK, 2.5))
            for i in range(3):
                ph = (t * 1.5 + i / 3) % 1
                c.drawLine(-L - 8 - ph * 40, 6 + i * 2, -L - 30 - ph * 60, 6 + i * 2, stroke(with_alpha(rgb("#ffffff"), 0.7 * (1 - ph)), 3))
        c.restore(); c.restore()

    _rivers = None

    def river_lines(self, name):
        if MapView._rivers is None:
            gj = json.loads((ROOT / "data/ne/ne_10m_rivers_lake_centerlines.geojson").read_text())
            MapView._rivers = {}
            for ft in gj["features"]:
                n = ft["properties"].get("name") or ""
                g = ft["geometry"]
                if not g:
                    continue
                lines = g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]
                MapView._rivers.setdefault(n, []).extend(np.asarray(l, dtype=float) for l in lines)
        return MapView._rivers.get(name, [])

    def ov_river(self, c, pr, t, cam, p):
        """Draw named river(s) as a glowing animated line; optional label."""
        a_in, a_out = self._fade(pr, t, p.get("reveal", 0.6), 0.3)
        if a_out <= 0:
            return
        col = rgb(p.get("color", "#4FC3FF"))
        s = W / cam[2]
        c.save(); c.concat(self.matrix(cam))
        for name in (p["name"] if isinstance(p["name"], (list, tuple)) else [p["name"]]):
            for line in self.river_lines(name):
                path = skia.Path()
                path.moveTo(float(line[0, 0]), float(-merc_y(line[0, 1])))
                for lo, la in line[1:]:
                    path.lineTo(float(lo), float(-merc_y(la)))
                w = p.get("width", 7)
                gl = stroke(with_alpha(col, 0.35 * a_out), (w + 10) / s)
                c.drawPath(path, gl)
                st = stroke(with_alpha(col, a_out), w / s)
                if a_in < 1:
                    meas = skia.PathMeasure(path, False)
                    L = meas.getLength()
                    st.setPathEffect(skia.DashPathEffect.Make([L * a_in + 1e-3, L + 1], 0))
                c.drawPath(path, stroke(with_alpha(rgb("#0d3b66"), 0.7 * a_out), (w + 3) / s))
                c.drawPath(path, st)
        c.restore()
        if p.get("label"):
            x, y = self.proj(cam, *p["label_at"])
            size = p.get("size", 40)
            c.save(); c.translate(x, y); c.rotate(p.get("rot", 0))
            draw_text(c, p["label"], 0, 0, "bold", size, with_alpha(rgb("#0d3b66"), a_out * clamp(a_in * 2)), "center",
                      outline=with_alpha(rgb("#eaf6ff"), a_out * clamp(a_in * 2)), outline_w=5, spacing=4)
            c.restore()

    def ov_band(self, c, pr, t, cam, p):
        """Lat band between two latitudes (disputed strip), revealed west->east, striped."""
        a_in, a_out = self._fade(pr, t, p.get("reveal", 0.8), 0.3)
        if a_out <= 0:
            return
        lon0, lon1, lat0, lat1 = p["box"]
        col = rgb(p.get("color", "#FFE135"))
        x0, y1 = self.proj(cam, lon0, lat1)
        x1, y0 = self.proj(cam, lon1, lat0)
        xr = lerp(x1, x0, ease("out", a_in)) if p.get("from_east", True) else lerp(x0, x1, ease("out", a_in))
        rect = skia.Rect.MakeLTRB(min(xr, x1), y1, x1, y0) if p.get("from_east", True) else skia.Rect.MakeLTRB(x0, y1, xr, y0)
        c.save(); c.clipRect(rect)
        pulse = 0.85 + 0.15 * math.sin(t * 5)
        c.drawRect(skia.Rect.MakeLTRB(x0, y1, x1, y0), fill(with_alpha(col, p.get("alpha", 0.45) * a_out * pulse)))
        step = 34
        hp = stroke(with_alpha(rgb("#ffffff"), 0.35 * a_out), 8)
        off = (t * 40) % step
        for k in range(-40, int((x1 - x0 + (y0 - y1)) / step) + 40):
            xx = x0 + k * step + off
            c.drawLine(xx, y0, xx + (y0 - y1), y1, hp)
        c.restore()
        c.drawRect(rect, stroke(with_alpha(INK, 0.8 * a_out), 5))

    def ov_hline(self, c, pr, t, cam, p):
        """A survey line (list of lon/lat points) that draws on, with an optional tag at its west end."""
        q = dict(p); q.setdefault("dash", True); q.setdefault("width", 9); q.setdefault("draw", 1.0)
        self.ov_line(c, pr, t, cam, q)
        if p.get("tag"):
            a_in, a_out = self._fade(pr, t, 0.6, 0.3)
            x, y = self.proj(cam, *p.get("tag_at", p["pts"][0]))
            self._label_box(c, p["tag"], x, y + p.get("tag_dy", 0), p.get("side", "right"), a_out * clamp(a_in * 1.5),
                            p.get("tag_size", 36), rgb(p.get("color", "#ffffff")))

    _zone_imgs = {}
    _zone_meta = None

    def zone_img(self, name):
        if MapView._zone_meta is None:
            MapView._zone_meta = json.loads((ROOT / f"build/zones/{self.ep}/zones.json").read_text())
        if name not in MapView._zone_imgs:
            MapView._zone_imgs[name] = skia.Image.open(str(ROOT / f"build/zones/{self.ep}/{name}.png")).withDefaultMipmaps()
        return MapView._zone_imgs[name], MapView._zone_meta[name]

    def _draw_zone(self, c, cam, name, col, alpha, clip=None):
        img, m = self.zone_img(name)
        p = skia.Paint(AntiAlias=True)
        p.setColorFilter(skia.ColorFilters.Blend(col, skia.BlendMode.kSrcIn))
        p.setAlphaf(clamp(alpha))
        c.save(); c.concat(self.matrix(cam))
        if clip is not None:
            c.clipPath(clip, doAntiAlias=True)
        c.drawImageRect(img, skia.Rect.MakeLTRB(m["lon0"], -m["y1"], m["lon1"], -m["y0"]), SAMPLING, p)
        c.restore()

    def ov_zone(self, c, pr, t, cam, p):
        """Fishing-limit zone around Iceland, growing from the coast via an expanding radial clip."""
        a_in, a_out = self._fade(pr, t, 0.2, 0.35)
        if a_out <= 0:
            return
        u = 1.0 if pr["instant"] else ease("out", clamp((t - pr["t0"]) / p.get("grow", 1.2)))
        clon, clat = p.get("center", (-18.6, 64.95))
        clip = None
        if u < 1:
            rdeg = u * p.get("radius", 14.0)
            clip = skia.Path(); clip.addCircle(clon, -float(merc_y(clat)), rdeg)
        col = rgb(p.get("color", "#FFD45A"))
        pulse = 0.9 + 0.1 * math.sin(t * 4) if p.get("pulse", True) else 1.0
        name = p["zone"]
        self._draw_zone(c, cam, name, col, p.get("alpha", 0.42) * a_out * pulse, clip)
        self._draw_zone(c, cam, name + "_edge", mix(col, rgb("#ffffff"), 0.45), 0.95 * a_out, clip)
        if clip is not None:
            # glowing growth front
            c.save(); c.concat(self.matrix(cam))
            c.clipPath(clip, doAntiAlias=True)
            c.restore()

    def ov_eez(self, c, pr, t, cam, p):
        """World 200-nm zones growing in steps (50 -> 100 -> 150 -> 200 nm) with crossfades."""
        a_in, a_out = self._fade(pr, t, 0.2, 0.4)
        if a_out <= 0:
            return
        col = rgb(p.get("color", "#FFD45A"))
        steps = p.get("steps", [50, 100, 150, 200])
        dur = p.get("grow", 2.0)
        u = 1.0 if pr["instant"] else clamp((t - pr["t0"]) / dur)
        k = u * (len(steps) - 1)
        i = min(len(steps) - 2, int(k))
        f = k - i
        alpha = p.get("alpha", 0.55) * a_out * (0.9 + 0.1 * math.sin(t * 3))
        if u >= 1:
            self._draw_zone(c, cam, f"world_{steps[-1]}", col, alpha)
            self._draw_zone(c, cam, "world_200_edge", mix(col, rgb("#ffffff"), 0.5), 0.9 * a_out)
        else:
            self._draw_zone(c, cam, f"world_{steps[i]}", col, alpha * (1 - f) * clamp(u * 6))
            self._draw_zone(c, cam, f"world_{steps[i + 1]}", col, alpha * f)

    def ov_icon(self, c, pr, t, cam, p):
        a_in, a_out = self._fade(pr, t, 0.3, 0.25)
        if a_out <= 0:
            return
        x, y = self.proj(cam, p["lon"], p["lat"])
        sc = ease_out_back(a_in, 2.4) * p.get("size", 1.0)
        self._ship_icon(c, x + p.get("dx", 0), y + p.get("dy", 0), sc, a_out, p.get("ship", "frigate"), p.get("facing", 1), t + p.get("seed", 0))
        if p.get("label"):
            self._label_box(c, p["label"], x + p.get("dx", 0), y + p.get("dy", 0), p.get("side", "right"), a_out * clamp(a_in * 2), p.get("label_size", 34), rgb(p.get("color", "#e3b341")))

    def ov_ruler(self, c, pr, t, cam, p):
        a_in, a_out = self._fade(pr, t, 0.5, 0.25)
        a = min(1.0, a_out)
        if a <= 0:
            return
        x0, y0 = self.proj(cam, *p["a"])
        x1, y1 = self.proj(cam, *p["b"])
        u = ease("out", a_in)
        xe, ye = lerp(x0, x1, u), lerp(y0, y1, u)
        col = rgb(p.get("color", "#FFE135"))
        c.save(); c.saveLayerAlpha(None, int(255 * a))
        c.drawLine(x0, y0, xe, ye, stroke(INK, 14)); c.drawLine(x0, y0, xe, ye, stroke(col, 7))
        ang = math.atan2(y1 - y0, x1 - x0) + math.pi / 2
        for (xx, yy) in ((x0, y0), (xe, ye)):
            c.drawLine(xx - math.cos(ang) * 22, yy - math.sin(ang) * 22, xx + math.cos(ang) * 22, yy + math.sin(ang) * 22, stroke(INK, 12))
            c.drawLine(xx - math.cos(ang) * 22, yy - math.sin(ang) * 22, xx + math.cos(ang) * 22, yy + math.sin(ang) * 22, stroke(col, 6))
        if u > 0.6:
            mx, my = (x0 + x1) / 2 + p.get("ldx", 0), (y0 + y1) / 2 + p.get("ldy", -60)
            size = p.get("size", 54)
            tw = text_width(p["text"], "comic", size)
            sc = ease_out_back(clamp((u - 0.6) / 0.4), 2.5)
            c.save(); c.translate(mx, my); c.scale(sc, sc)
            c.drawRRect(rrect(-tw / 2 - 20, -size * 0.85, tw + 40, size * 1.25, 14), fill(col))
            c.drawRRect(rrect(-tw / 2 - 20, -size * 0.85, tw + 40, size * 1.25, 14), stroke(INK, 6))
            draw_text(c, p["text"], 0, size * 0.2, "comic", size, INK, "center")
            c.restore()
        c.restore(); c.restore()

    def ov_lens(self, c, pr, t, cam, p):
        """Magnifier: draws the map around (lon, lat) at `mag`x inside a circle at screen (x, y)."""
        a_in, a_out = self._fade(pr, t, 0.35, 0.25)
        if a_out <= 0:
            return
        tx, ty = self.proj(cam, p["lon"], p["lat"])
        lx, ly, r = p.get("x", 700), p.get("y", 560), p.get("r", 230) * ease_out_back(a_in, 2.0)
        if r <= 2:
            return
        col = rgb(p.get("color", "#FFE135"))
        c.save(); c.saveLayerAlpha(None, int(255 * a_out))
        c.drawLine(tx, ty, lx, ly, stroke(INK, 12)); c.drawLine(tx, ty, lx, ly, stroke(col, 6))
        c.drawCircle(tx, ty, 26, stroke(INK, 10)); c.drawCircle(tx, ty, 26, stroke(col, 5))
        c.save()
        clip = skia.Path(); clip.addCircle(lx, ly, r)
        c.clipPath(clip, doAntiAlias=True)
        z2 = cam[2] / p.get("mag", 8.0)
        c.translate(lx - W / 2, ly - H / 2)
        sub = (p["lon"], p["lat"], z2)
        self.draw_base(c, sub)
        if p.get("vector"):
            vp = self.country_path("GSHHS:" + p["vector"])
            c.save(); c.concat(self.matrix(sub))
            c.drawPath(vp, fill(rgb(p.get("land", "#b7cf9f"))))
            c.drawPath(vp, stroke(rgb("#2f4a3a"), 3.0 / (W / z2)))
            c.restore()
        if p.get("islet"):
            ip = self.country_path("GSHHS:" + p["islet"])
            c.save(); c.concat(self.matrix(sub))
            c.drawPath(ip, fill(rgb("#e8d9a8")))
            c.drawPath(ip, stroke(rgb("#7a5a00"), 4.0 / (W / z2)))
            c.restore()
        if p.get("ruler"):
            (ra, rb, rtxt) = p["ruler"]
            ru = clamp((t - pr["t0"] - p.get("ruler_at", 0.8)) / 0.4)
            if ru > 0:
                x0, y0 = self.proj(sub, *ra); x1, y1 = self.proj(sub, *rb)
                xe, ye = lerp(x0, x1, ease("out", ru)), lerp(y0, y1, ease("out", ru))
                c.drawLine(x0, y0, xe, ye, stroke(INK, 16)); c.drawLine(x0, y0, xe, ye, stroke(col, 8))
                for (xx, yy) in ((x0, y0), (xe, ye)):
                    c.drawLine(xx - 24, yy, xx + 24, yy, stroke(INK, 14)); c.drawLine(xx - 24, yy, xx + 24, yy, stroke(col, 7))
                if ru >= 0.99:
                    size = 52
                    tw = text_width(rtxt, "comic", size)
                    mx, my = x0 + 40, (y0 + y1) / 2
                    c.drawRRect(rrect(mx, my - size * 0.8, tw + 36, size * 1.25, 14), fill(col))
                    c.drawRRect(rrect(mx, my - size * 0.8, tw + 36, size * 1.25, 14), stroke(INK, 6))
                    draw_text(c, rtxt, mx + 18, my + size * 0.25, "comic", size, INK)
        for iso in p.get("tint", []):
            c.save(); c.concat(self.matrix(sub))
            c.drawPath(self.country_path(iso), stroke(with_alpha(col, 0.9), 6 / (W / z2)))
            c.restore()
        c.restore()
        c.drawCircle(lx, ly, r, stroke(INK, 18)); c.drawCircle(lx, ly, r, stroke(col, 10))
        ang = math.radians(45)
        hx, hy = lx + math.cos(ang) * r, ly + math.sin(ang) * r
        c.drawLine(hx, hy, hx + 90, hy + 90, stroke(INK, 34)); c.drawLine(hx, hy, hx + 90, hy + 90, stroke(rgb("#6b4529"), 22))
        if p.get("label"):
            size = 44
            tw = text_width(p["label"], "comic", size)
            c.drawRRect(rrect(lx - tw / 2 - 18, ly + r + 24, tw + 36, size * 1.3, 14), fill(col))
            c.drawRRect(rrect(lx - tw / 2 - 18, ly + r + 24, tw + 36, size * 1.3, 14), stroke(INK, 6))
            draw_text(c, p["label"], lx, ly + r + 24 + size * 0.98, "comic", size, INK, "center")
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
        if not (-60 <= x <= W + 60 and 100 <= y <= H - 100):
            return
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
