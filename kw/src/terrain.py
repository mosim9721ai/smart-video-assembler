"""Realistic terrain style: real elevation + bathymetry, rendered in code.

Elevation source: AWS Open Data "Terrain Tiles" (Terrarium PNG encoding; Mapzen; built from SRTM, GMTED2010,
ETOPO1, NED and others). Elevation in metres = R*256 + G + B/256 - 32768. Tiles are cached under data/terrain/.

Web-Mercator tiles map affinely onto our Mercator levels (both are spherical Mercator in degree units), so a
level is just a resampled mosaic of tiles.

Look (bottom -> top):
  water : depth ramp from the real bathymetry (shallow teal shelves -> deep navy), soft seafloor hillshade,
          shoreline shallows
  land  : Natural Earth land-cover hue (with its own baked shading low-passed away), satellite grade,
          rock above ~1.5 km, snow above a latitude-dependent snowline (less on steep and sunny slopes),
          procedural field/forest mottling on close levels,
          multidirectional DEM hillshade (cool shadows, warm light) + local-relief ambient occlusion
  coast : GSHHS land mask, thin surf line
No political borders: 1904 borders differ from today's, so those are drawn as overlays where needed.

Usage: style="real" in episode/<id>_map.py, then python -m src.mapbake <id>
"""
import math, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/terrain"
TILE_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
ATTRIBUTION = ("Elevation: AWS Open Data Terrain Tiles (Mapzen; SRTM, GMTED2010, ETOPO1, NED and others). "
               "Coastlines: GSHHG. Land cover tint: Natural Earth.")


# ------------------------------------------------------------------ tiles
def _tpath(z, x, y):
    return CACHE / str(z) / str(x) / f"{y}.png"


def _fetch_one(key):
    z, x, y = key
    p = _tpath(z, x, y)
    if p.exists() and p.stat().st_size > 0:
        return True
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".part")
    for attempt in range(4):
        r = subprocess.run(["curl", "-s", "-f", "--max-time", "40", "-o", str(tmp), TILE_URL.format(z=z, x=x, y=y)])
        if r.returncode == 0 and tmp.exists() and tmp.stat().st_size > 0:
            tmp.rename(p)
            return True
        time.sleep(0.6 * (attempt + 1))
    return False


def fetch_tiles(keys, workers=24):
    keys = [k for k in keys if not _tpath(*k).exists()]
    if not keys:
        return
    t0 = time.time()
    with ThreadPoolExecutor(workers) as ex:
        ok = list(ex.map(_fetch_one, keys))
    bad = [k for k, o in zip(keys, ok) if not o]
    print(f"    fetched {len(keys) - len(bad)} tiles in {time.time() - t0:.1f}s" + (f", {len(bad)} failed" if bad else ""))
    if bad:
        raise RuntimeError(f"terrain tiles failed: {bad[:5]}")


def load_tile(z, x, y):
    a = np.asarray(Image.open(_tpath(z, x, y)).convert("RGB"), dtype=np.float32)
    return a[..., 0] * 256.0 + a[..., 1] + a[..., 2] / 256.0 - 32768.0


def _tile_range(level, z):
    n = 2 ** z
    tx0 = math.floor((level.lon0 + 180.0) / 360.0 * n)
    tx1 = math.floor((level.lon1 + 180.0) / 360.0 * n - 1e-9)
    ty0 = max(0, math.floor((0.5 - level.y1 / 360.0) * n))
    ty1 = min(n - 1, math.floor((0.5 - level.y0 / 360.0) * n - 1e-9))
    return tx0, tx1, ty0, ty1


def pick_zoom(level, max_tiles=720, zmax=12):
    z = int(math.ceil(math.log2(max(1.0, level.ppd * 360.0 / 256.0))))
    z = max(2, min(zmax, z))
    while z > 2:
        tx0, tx1, ty0, ty1 = _tile_range(level, z)
        if (tx1 - tx0 + 1) * (ty1 - ty0 + 1) <= max_tiles:
            break
        z -= 1
    return z


def dem(level, max_tiles=720, zmax=12):
    """Elevation (m) on the level's pixel grid, float32 (h, w)."""
    z = pick_zoom(level, max_tiles, zmax)
    n = 2 ** z
    tx0, tx1, ty0, ty1 = _tile_range(level, z)
    keys = [(z, x % n, y) for y in range(ty0, ty1 + 1) for x in range(tx0, tx1 + 1)]
    fetch_tiles(sorted(set(keys)))
    mos = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256), np.float32)
    for y in range(ty0, ty1 + 1):
        for x in range(tx0, tx1 + 1):
            mos[(y - ty0) * 256:(y - ty0 + 1) * 256, (x - tx0) * 256:(x - tx0 + 1) * 256] = load_tile(z, x % n, y)
    N = 256.0 * n
    cols = (level.lon0 + (np.arange(level.w) + 0.5) / level.ppd + 180.0) / 360.0 * N - tx0 * 256 - 0.5
    rows = (0.5 - (level.y1 - (np.arange(level.h) + 0.5) / level.ppd) / 360.0) * N - ty0 * 256 - 0.5
    tile_ppd = N / 360.0
    order = 3 if level.ppd > tile_ppd * 1.15 else 1
    src = mos
    if level.ppd < tile_ppd * 0.7:                      # downsampling: pre-blur to avoid aliasing
        src = ndimage.gaussian_filter(mos, 0.45 * tile_ppd / level.ppd)
    if order == 3:
        src = ndimage.spline_filter(src, 3, output=np.float32)
    out = np.empty((level.h, level.w), np.float32)
    step = 512
    for r0 in range(0, level.h, step):
        rr = rows[r0:r0 + step]
        R, C = np.meshgrid(rr, cols, indexing="ij")
        out[r0:r0 + step] = ndimage.map_coordinates(src, [R, C], order=order, mode="nearest", prefilter=False)
    print(f"    dem z={z} tiles={len(keys)} tile_ppd={tile_ppd:.0f} level_ppd={level.ppd:.0f}")
    return out


# ------------------------------------------------------------------ land-cover colour (Natural Earth, de-shaded)
_NE = None

def landcover(level):
    """NE land-cover colour on the level grid, with NE's own hillshade low-passed out, nearest-filled into sea."""
    global _NE
    from .mapbake import wrap_lon, merc_lat
    if _NE is None:
        _NE = np.asarray(Image.open(ROOT / "data/raster/shadedrelief.jpg").convert("RGB"), dtype=np.float32) / 255.0
    R = _NE
    H, W = R.shape[:2]
    pps = W / 360.0
    m = 3.0
    c0 = int(math.floor((level.lon0 - m + 180) * pps)); c1 = int(math.ceil((level.lon1 + m + 180) * pps))
    r0 = int(max(0, math.floor((90 - level.lat1 - m) * pps))); r1 = int(min(H, math.ceil((90 - level.lat0 + m) * pps)))
    crop = R[r0:r1][:, np.arange(c0, c1) % W]
    r, g, b = crop[..., 0], crop[..., 1], crop[..., 2]
    water = (b > r + 0.08) & (b > g + 0.01) & ((r + g + b) / 3 < 0.90)
    water = ndimage.binary_opening(water, iterations=1)
    land = ndimage.binary_erosion(~water, iterations=2)

    def nfill(field, wmask, sig):
        wraw = ndimage.gaussian_filter(wmask.astype(np.float32), sig)
        out = np.stack([ndimage.gaussian_filter(field[..., ch] * wmask, sig) / (wraw + 1e-6) for ch in range(3)], -1)
        fb = np.median(field[wmask], axis=0) if wmask.any() else np.array([0.55, 0.62, 0.45])
        k = np.clip(wraw / 0.02, 0, 1)[..., None]
        return out * k + fb * (1 - k)
    fine = nfill(crop, land, 1.4)
    wide = nfill(crop, land, 10.0)
    cov = ndimage.gaussian_filter(land.astype(np.float32), 1.4)
    col = np.where((cov > 0.15)[..., None], fine, wide)
    # strip NE's baked hillshade: pull local luminance toward its wide average
    lum = col @ np.array([0.3, 0.55, 0.15], np.float32)
    lw = ndimage.gaussian_filter(lum, 6.0)
    col = col * np.clip((lw / (lum + 1e-4)) ** 0.75, 0.6, 1.7)[..., None]
    col = np.clip(col, 0, 1)
    xs = (level.lon0 + (np.arange(level.w) + 0.5) / level.ppd + 180) * pps - c0 - 0.5
    lat = merc_lat(level.y1 - (np.arange(level.h) + 0.5) / level.ppd)
    ys = (90 - lat) * pps - r0 - 0.5
    out = np.empty((level.h, level.w, 3), np.float32)
    step = 512
    for a in range(0, level.h, step):
        Y, X = np.meshgrid(ys[a:a + step], xs, indexing="ij")
        for ch in range(3):
            out[a:a + step, :, ch] = ndimage.map_coordinates(col[..., ch], [Y, X], order=1, mode="nearest")
    return out


# ------------------------------------------------------------------ shading helpers
def _lum(c):
    return c @ np.array([0.3, 0.59, 0.11], np.float32)


def _ramp(x, stops):
    xs = np.array([s[0] for s in stops], np.float32)
    cs = np.array([s[1] for s in stops], np.float32)
    out = np.empty(x.shape + (3,), np.float32)
    for ch in range(3):
        out[..., ch] = np.interp(x, xs, cs[:, ch])
    return out


def hillshade(e, px_m, ex, lights=((225, 0.10), (270, 0.25), (315, 0.45), (360, 0.20)), alt=42.0):
    """Multidirectional hillshade relative to flat ground (1.0 = flat). px_m: (h,1) metres per pixel."""
    gy, gx = np.gradient(e)
    gx = gx / px_m * ex
    gn = -gy / px_m * ex                                  # rows grow southward
    inv = 1.0 / np.sqrt(gx * gx + gn * gn + 1.0)
    sa, ca = math.sin(math.radians(alt)), math.cos(math.radians(alt))
    out = np.zeros_like(e)
    for az, w in lights:
        lx, ly = math.sin(math.radians(az)) * ca, math.cos(math.radians(az)) * ca
        out += w * (-gx * lx - gn * ly + sa) * inv
    return np.clip(out / sa, 0.0, 1.6), gx, gn


def value_noise(h, w, scale, seed):
    rng = np.random.default_rng(seed)
    gh, gw = int(h / scale) + 3, int(w / scale) + 3
    g = rng.random((gh, gw)).astype(np.float32)
    yy = np.linspace(0, gh - 3, h, dtype=np.float32)
    xx = np.linspace(0, gw - 3, w, dtype=np.float32)
    out = np.empty((h, w), np.float32)
    for a in range(0, h, 1024):
        Y, X = np.meshgrid(yy[a:a + 1024], xx, indexing="ij")
        out[a:a + 1024] = ndimage.map_coordinates(g, [Y, X], order=3, mode="reflect")
    return out


def _patchwork(col, h, w, km, amt, slope, elev, seed):
    """Farmland: blocks (~2.5 km) of rectangular fields at their own angle, varied crop tones, dark hedgerows;
    woods on slopes, high ground and a share of random fields."""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(seed)
    fw0 = max(3.0, 0.40 / km)                             # ~400 m field width in px
    sb = max(12.0, 2.6 / km)                              # block spacing
    gy, gx = np.mgrid[0:h + sb:sb, 0:w + sb:sb]
    bpts = np.stack([gy.ravel(), gx.ravel()], 1) + rng.uniform(-0.45, 0.45, (gy.size, 2)) * sb
    nb = len(bpts)
    tree = cKDTree(bpts)
    th = rng.uniform(0, np.pi / 2, nb).astype(np.float32)
    fw = (fw0 * rng.uniform(0.7, 1.45, nb)).astype(np.float32)
    fh = (fw * rng.uniform(0.45, 0.95, nb)).astype(np.float32)
    tones = np.array([[0.30, 0.40, 0.19], [0.35, 0.43, 0.21], [0.43, 0.48, 0.26], [0.50, 0.45, 0.31],
                      [0.58, 0.54, 0.35], [0.42, 0.37, 0.27], [0.20, 0.28, 0.15]], np.float32)
    cum = np.cumsum([0.20, 0.20, 0.17, 0.12, 0.10, 0.10, 0.11]); cum /= cum[-1]
    out = col.copy()
    hedge_px = 0.75 if fw0 > 6 else 0.0
    X = np.arange(w, dtype=np.float32)[None, :]
    for a in range(0, h, 256):
        b = min(h, a + 256)
        Y = np.arange(a, b, dtype=np.float32)[:, None]
        Yg, Xg = np.broadcast_arrays(Y, X)
        d, i = tree.query(np.stack([Yg.ravel(), Xg.ravel()], 1), k=2, workers=-1)
        bi = i[:, 0].reshape(b - a, w)
        t = th[bi]; ct, st = np.cos(t), np.sin(t)
        u = Xg * ct + Yg * st; v = -Xg * st + Yg * ct
        fwb, fhb = fw[bi], fh[bi]
        row = np.floor(v / fhb)
        off = ((row * 0.6180339 + bi * 0.37) % 1.0) * fwb
        colx = np.floor((u + off) / fwb)
        hsh = ((row.astype(np.int64) * 73856093) ^ (colx.astype(np.int64) * 19349663) ^ (bi.astype(np.int64) * 83492791)) & 0xFFFF
        r01 = hsh.astype(np.float32) / 65535.0
        ti = np.searchsorted(cum, r01)
        tone = tones[np.minimum(ti, 6)] * (0.94 + 0.12 * ((hsh >> 3) % 97 / 96.0))[..., None]
        wood = np.clip(np.clip((slope[a:b] - 0.10) * 6.0, 0, 1) + np.clip((elev[a:b] - 350.0) / 400.0, 0, 1), 0, 1)
        tone = tone * (1 - wood[..., None]) + tones[6] * wood[..., None]
        if hedge_px:
            fu = (u + off) - colx * fwb; fv = v - row * fhb
            de = np.minimum(np.minimum(fu, fwb - fu), np.minimum(fv, fhb - fv))
            db = (d[:, 1] - d[:, 0]).reshape(b - a, w) * 0.5
            hedge = np.clip(1 - np.minimum(de, db * 1.0) / hedge_px, 0, 1)
            road = np.clip(1 - db / 1.1, 0, 1)
            tone = tone * (1 - 0.20 * hedge[..., None]) + np.array([0.55, 0.52, 0.45], np.float32) * 0.0
            tone = tone * (1 - road[..., None] * 0.15) + np.array([0.62, 0.58, 0.50], np.float32) * road[..., None] * 0.15
        A = amt[a:b][..., None] * 0.55
        out[a:b] = col[a:b] * (1 - A) + tone * A
    return out


WATER_RAMP = [  # log10(depth m + 10) -> colour
    (math.log10(10), (0.36, 0.66, 0.72)),
    (math.log10(25), (0.24, 0.54, 0.66)),
    (math.log10(60), (0.16, 0.43, 0.60)),
    (math.log10(150), (0.11, 0.33, 0.53)),
    (math.log10(400), (0.08, 0.26, 0.46)),
    (math.log10(1500), (0.06, 0.20, 0.40)),
    (math.log10(4000), (0.045, 0.16, 0.34)),
    (math.log10(7000), (0.035, 0.12, 0.28)),
]


def bake_real(level, cfg):
    from .mapbake import gshhs_land_mask, raster_mask, geojson_polys, merc_lat
    t0 = time.time()
    h, w = level.h, level.w
    elev = dem(level, cfg.get("max_tiles", 720), cfg.get("zmax", 12))
    mask = gshhs_land_mask(level)
    lat = merc_lat(level.y1 - (np.arange(h) + 0.5) / level.ppd).astype(np.float32)[:, None]
    px_m = (111320.0 * np.cos(np.radians(lat)) / level.ppd).astype(np.float32)
    km = float(px_m.mean()) / 1000.0
    ex = cfg.get("relief_ex") or float(np.clip((px_m.mean() / 40.0) ** 0.5, 1.3, 14.0))
    ex *= cfg.get("relief_mult", 1.0)
    land = mask > 0.5
    # --- elevation fields
    e_land = np.where(land, np.maximum(elev, 0.0), 0.0)
    e_land = ndimage.gaussian_filter(e_land, 0.6)
    shade, gx, gn = hillshade(e_land, px_m, ex)
    slope = np.sqrt(gx * gx + gn * gn) / ex               # true tan(slope)
    sig_ao = max(2.0, 2.5 / max(km, 1e-3) ** 0.3)
    local = e_land - ndimage.gaussian_filter(e_land, sig_ao * 3)
    ao = np.tanh(local / (40.0 + 120.0 * min(km, 4.0) ** 0.5))
    # --- land colour
    col = landcover(level)
    L = _lum(col)[..., None]
    col = L + (col - L) * 1.30                            # saturation
    col = np.clip(col, 0, 1) ** 1.30                      # satellite-like depth (darker greens)
    col *= np.array([1.02, 0.98, 0.80], np.float32)       # olive, not mint
    green = np.clip((col[..., 1] - col[..., 2]) * 5.0, 0, 1) * np.clip((col[..., 1] - col[..., 0]) * 8.0 + 0.6, 0, 1)
    if km < 0.6:                                          # close levels: fields, hedges and woods instead of blur
        k = np.clip((0.6 - km) / 0.4, 0, 1) * cfg.get("fields", 1.0)
        col = _patchwork(col, h, w, km, k * green, slope, e_land, sum(map(ord, level.name)))
    # rock above ~1.5 km, softened by slope
    rock = np.array([0.50, 0.46, 0.41], np.float32)
    rk = np.clip((e_land - 1300.0) / 1700.0, 0, 1) * 0.55 + np.clip(slope - 0.6, 0, 1) * 0.25
    col = col * (1 - rk[..., None]) + rock * rk[..., None]
    # snow: latitude snowline, more on shaded (north-facing) gentle slopes
    snowline = np.interp(np.abs(lat), [0, 35, 50, 62, 72], [5300, 5700, 3000, 1600, 600]).astype(np.float32)
    aspect_n = np.clip(gn / (np.sqrt(gx * gx + gn * gn) + 1e-6), -1, 1)   # >0: slope rises northward (faces south)
    sn = np.clip((e_land - snowline + 300.0 * (-aspect_n)) / 700.0, 0, 1) * np.clip(1.2 - slope * 0.8, 0.25, 1)
    gl = raster_mask(level, (r for _, r in geojson_polys(ROOT / "data/ne/ne_10m_glaciated_areas.geojson")))
    sn = np.maximum(sn, ndimage.gaussian_filter(gl, 1.2) * 0.9)
    snow = np.array([0.93, 0.95, 0.98], np.float32)
    col = col * (1 - sn[..., None]) + snow * sn[..., None]
    # lighting: cool shadows, warm light, ambient occlusion
    s = shade[..., None]
    lit = np.clip(s - 1.0, 0, 1); dark = np.clip(1.0 - s, 0, 1)
    strength = cfg.get("shade", 0.95)
    col = col * (1 + strength * (s - 1.0))
    col = col + lit * np.array([0.10, 0.07, 0.02], np.float32) * strength - dark * np.array([0.03, 0.02, -0.03], np.float32) * strength
    col = col * (1 + 0.18 * ao[..., None])
    # --- water
    elev_w = elev
    if cfg.get("water_zmax") is not None:
        # bathymetry from a coarse, seamless zoom (fine zooms mix national DEMs: steps at borders, zero-filled tiles)
        ew = dem(level, 400, cfg["water_zmax"])
        elev_w = ndimage.gaussian_filter(ew, cfg.get("water_sigma", 2.0))
    depth = np.where(land, 0.0, np.maximum(-elev_w, 0.0))
    dist_px = ndimage.distance_transform_edt(~land)
    dist_km = dist_px * px_m / 1000.0
    depth = np.maximum(depth, np.minimum(dist_km * 8.0, 12.0) * (depth < 2))   # DEM coarse at shore
    depth = ndimage.gaussian_filter(depth, 0.8)
    wcol = _ramp(np.log10(depth + 10.0), WATER_RAMP)
    wshade, _, _ = hillshade(ndimage.gaussian_filter(-depth, 1.0), px_m, ex * 0.6)
    wcol = wcol * (1 + 0.22 * (wshade[..., None] - 1.0))
    lab, nlab = ndimage.label(~land)
    edge_ids = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    big = np.bincount(lab.ravel(), minlength=nlab + 1)
    sea_ids = set(edge_ids.tolist()) | set(np.nonzero(big > 0.02 * h * w)[0].tolist())
    sea_ids.discard(0)
    lakes = (~land) & ~np.isin(lab, list(sea_ids))
    lk = ndimage.gaussian_filter(lakes.astype(np.float32), 0.6)[..., None]
    lake_col = np.array([0.09, 0.24, 0.36], np.float32) * (1 + 0.25 * np.exp(-dist_km / max(0.2, km * 2))[..., None])
    wcol = wcol * (1 - lk) + lake_col * lk
    shore = (np.exp(-dist_km / max(0.25, km * 1.5)) * (1 - lakes))[..., None]
    wcol = wcol * (1 - 0.30 * shore) + np.array([0.46, 0.72, 0.74], np.float32) * 0.30 * shore
    # --- composite
    m3 = ndimage.gaussian_filter(mask, 0.5)[..., None]
    rgb = col * m3 + wcol * (1 - m3)
    edge = ndimage.gaussian_filter(mask, 0.7)
    surf = np.clip(1 - np.abs(edge - 0.35) * 4.0, 0, 1) * (edge < 0.5)
    rgb = rgb + surf[..., None] * np.array([0.16, 0.18, 0.16], np.float32) * cfg.get("surf", 1.0)
    rgb = np.clip(rgb, 0, 1)
    out = ROOT / "build/maps" / cfg["episode"]
    out.mkdir(parents=True, exist_ok=True)
    Image.fromarray((rgb * 255 + 0.5).astype(np.uint8), "RGB").save(out / f"{level.name}.png", compress_level=1)
    print(f"  {level.name}: {w}x{h} ppd={level.ppd:.1f} km/px≈{km:.3f} ex={ex:.1f} coast={level.coast} ({time.time() - t0:.1f}s)")
    return level.meta()
