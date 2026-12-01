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
    for key in ["iceland", "uk", "germany", "denmark", "usa48"]:
        p = OUT / f"{key}.png"
        if p.exists() and not force:
            print("keep", p)
            continue
        make_ball(key).save(p)
        print("wrote", p)


if __name__ == "__main__":
    main()
