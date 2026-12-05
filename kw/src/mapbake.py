"""Bake multi-level natural map atlases for an episode.

Projection: spherical Mercator around a configurable central meridian (lon0). Mercator stays north-up
and conformal, which suits high-latitude close-ups. Longitudes are unwrapped around each level centre,
so a level that crosses the 180° meridian bakes correctly (set lon0 near 180 for Pacific stories).

Layers per level (bottom -> top):
  water  : Natural Earth bathymetry (0/200/1000/2000/3000/4000 m) blended with the NE shaded-relief
           raster's ocean tones, lighter coastal shallows from a distance transform
  land   : NE shaded relief (real terrain colour + hillshade), nearest-land filled under hi-res coasts,
           + NE glaciers, + procedural micro-relief on close levels
  coast  : GSHHS (full res for close levels, high res for wide levels) land mask + soft coast line

Blur radii are capped in source pixels, so very fine levels still bake in seconds.

Usage (from kw/): python -m src.mapbake fork
"""
import json, math, sys, time, importlib
from pathlib import Path
import numpy as np
import skia
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
Image.MAX_IMAGE_PIXELS = None
GSHHS_DIR = Path("/usr/local/lib/python3.13/site-packages/mpl_toolkits/basemap_data")
D2R = math.pi / 180


# ------------------------------------------------------------------ projection (degree units)
def merc_y(lat):
    lat = np.clip(lat, -85, 85)
    return np.log(np.tan(np.pi / 4 + np.asarray(lat) * D2R / 2)) / D2R

def merc_lat(y):
    return (2 * np.arctan(np.exp(np.asarray(y) * D2R)) - np.pi / 2) / D2R

def wrap_lon(lon, center):
    return (np.asarray(lon) - center + 180.0) % 360.0 - 180.0 + center


class Level:
    def __init__(self, name, lon0, lon1, lat0, lat1, px, coast="h", detail=0.0):
        self.name, self.lon0, self.lon1, self.lat0, self.lat1 = name, lon0, lon1, lat0, lat1
        self.y0, self.y1 = float(merc_y(lat0)), float(merc_y(lat1))
        self.w = int(px)
        self.ppd = self.w / (lon1 - lon0)                  # pixels per degree (x and merc-y)
        self.h = int(round((self.y1 - self.y0) * self.ppd))
        self.coast, self.detail = coast, detail
        self.cx = (lon0 + lon1) / 2

    def meta(self):
        return dict(name=self.name, lon0=self.lon0, lon1=self.lon1, lat0=self.lat0, lat1=self.lat1,
                    y0=self.y0, y1=self.y1, w=self.w, h=self.h, ppd=self.ppd)

    def to_px(self, lon, lat):
        x = (wrap_lon(lon, self.cx) - self.lon0) * self.ppd
        y = (self.y1 - merc_y(lat)) * self.ppd
        return x, y

    def grid(self):
        xs = self.lon0 + (np.arange(self.w) + 0.5) / self.ppd
        ys = self.y1 - (np.arange(self.h) + 0.5) / self.ppd
        lat = merc_lat(ys)
        return np.meshgrid(xs, lat)


# ------------------------------------------------------------------ GSHHS reader (basemap binary format)
def read_gshhs(res, bounds, max_level=4):
    """Yield (level, lon[], lat[]) for polygons intersecting bounds=(lon0,lon1,lat0,lat1)."""
    lon0, lon1, lat0, lat1 = bounds
    cx = (lon0 + lon1) / 2
    meta = open(GSHHS_DIR / f"gshhsmeta_{res}.dat").read().splitlines()
    data = open(GSHHS_DIR / f"gshhs_{res}.dat", "rb")
    for line in meta:
        f = line.split()
        lev, npts, south, north, off, nbytes = int(f[0]), int(f[2]), float(f[3]), float(f[4]), int(f[5]), int(f[6])
        if lev > max_level or north < lat0 - 1 or south > lat1 + 1:
            continue
        data.seek(off)
        b = np.frombuffer(data.read(nbytes), dtype="<f4").astype(np.float64).reshape(npts, 2)
        lon = np.degrees(np.unwrap(np.radians(b[:, 0])))
        # shift whole polygon by 360s so it sits nearest the level centre
        lon = lon + 360.0 * np.round((cx - lon.mean()) / 360.0)
        if lon.max() < lon0 - 2 or lon.min() > lon1 + 2:
            continue
        yield lev, lon, b[:, 1]


def geojson_polys(path, keep=None):
    gj = json.loads(Path(path).read_text())
    for ft in gj["features"]:
        props = ft.get("properties", {})
        if keep and not keep(props):
            continue
        g = ft["geometry"]
        if g is None:
            continue
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]] if g["type"] == "Polygon" else []
        for poly in polys:
            yield props, [np.asarray(r, dtype=np.float64) for r in poly]


def raster_mask(level, rings_iter, aa=True):
    """Rasterize rings (list of (lon,lat) arrays, even-odd per feature) into a float mask 0..1."""
    surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(level.w, level.h, skia.kAlpha_8_ColorType, skia.kPremul_AlphaType))
    c = surf.getCanvas()
    c.clear(skia.Color(0, 0, 0, 0))
    paint = skia.Paint(AntiAlias=aa, Color=skia.Color(255, 255, 255, 255))
    for rings in rings_iter:
        path = skia.Path()
        path.setFillType(skia.PathFillType.kEvenOdd)
        for ring in rings:
            lon = np.degrees(np.unwrap(np.radians(ring[:, 0])))
            lon = lon + 360.0 * np.round((level.cx - lon.mean()) / 360.0)
            x, y = level.to_px(lon, ring[:, 1])
            x = (lon - level.lon0) * level.ppd
            pts = [skia.Point(float(a), float(b)) for a, b in zip(x, y)]
            if len(pts) > 2:
                path.addPoly(pts, True)
        c.drawPath(path, paint)
    img = surf.makeImageSnapshot()
    return np.asarray(img.toarray(colorType=skia.kAlpha_8_ColorType)).reshape(level.h, level.w).astype(np.float32) / 255.0


def chaikin(ring, iters=2):
    pts = ring
    for _ in range(iters):
        q = 0.75 * pts + 0.25 * np.roll(pts, -1, 0)
        r = 0.25 * pts + 0.75 * np.roll(pts, -1, 0)
        pts = np.empty((len(pts) * 2, 2)); pts[0::2] = q; pts[1::2] = r
    return pts


def gshhs_land_mask(level):
    """Even-odd style composition of GSHHS levels: land(1) - lake(2) + island(3) - pond(4)."""
    layers = {k: [] for k in (1, 2, 3, 4)}
    for lev, lon, lat in read_gshhs(level.coast, (level.lon0, level.lon1, level.lat0, level.lat1)):
        ring = np.stack([lon, lat], 1)
        if level.coast == "f" and len(ring) > 8:
            ring = chaikin(ring, 2)
        layers[lev].append([ring])
    m = np.zeros((level.h, level.w), np.float32)
    for lev in (1, 2, 3, 4):
        if not layers[lev]:
            continue
        lm = raster_mask(level, layers[lev])
        m = np.maximum(m, lm) if lev in (1, 3) else m * (1 - lm)
    return m


# ------------------------------------------------------------------ relief raster
_RELIEF = None

def relief_fields(level):
    """Sample NE shaded relief; return (land_rgb, water_rgb) fields with nearest-fill across the coast."""
    global _RELIEF
    if _RELIEF is None:
        _RELIEF = np.asarray(Image.open(ROOT / "data/raster/shadedrelief.jpg").convert("RGB"), dtype=np.float32) / 255.0
    R = _RELIEF
    H, W = R.shape[:2]
    ppd_src = W / 360.0
    # crop source around level (with margin), handle wrap by np.take
    m = 2.0
    c0 = int(math.floor((level.lon0 - m + 180) * ppd_src)); c1 = int(math.ceil((level.lon1 + m + 180) * ppd_src))
    r0 = int(max(0, math.floor((90 - level.lat1 - m) * ppd_src))); r1 = int(min(H, math.ceil((90 - level.lat0 + m) * ppd_src)))
    cols = np.arange(c0, c1) % W
    crop = R[r0:r1][:, cols]
    r, g, b = crop[..., 0], crop[..., 1], crop[..., 2]
    water = (b > r + 0.08) & (b > g + 0.01) & ((r + g + b) / 3 < 0.90)
    water = ndimage.binary_opening(water, iterations=1)
    land = ~water
    def nconv(field, wmask, sig):
        wraw = ndimage.gaussian_filter(wmask.astype(np.float32), sig)
        wf = wraw + 1e-6
        out = np.stack([ndimage.gaussian_filter(field[..., ch] * wmask, sig) / wf for ch in range(3)], -1)
        if wmask.any():
            fallback = np.median(field[wmask], axis=0)
        else:
            fallback = np.array([0.62, 0.70, 0.58]) if field is crop else np.array([0.70, 0.84, 0.92])
        k = np.clip(wraw / 0.02, 0, 1)[..., None]       # no nearby samples -> regional median, never black
        return out * k + fallback * (1 - k)
    land_core = ndimage.binary_erosion(land, iterations=1)
    smooth_land = nconv(crop, land_core, 2.5)
    wide_land = nconv(crop, land_core, 8.0)
    cov = ndimage.gaussian_filter(land_core.astype(np.float32), 2.5)
    smooth_land = np.where((cov > 0.08)[..., None], smooth_land, wide_land)
    dl = ndimage.distance_transform_edt(~land_core)
    wdet = np.clip(1 - dl / 1.5, 0, 1)[..., None]          # keep raster detail only well inside land
    land_f = crop * wdet + smooth_land * (1 - wdet)
    water_f = nconv(crop, ndimage.binary_erosion(water, iterations=1), 2.0)
    LON, LAT = level.grid()
    sx = (wrap_lon(LON, level.cx) + 180) * ppd_src - c0 - 0.5
    sy = (90 - LAT) * ppd_src - r0 - 0.5
    out = []
    for fld in (land_f, water_f):
        out.append(np.stack([ndimage.map_coordinates(fld[..., ch], [sy, sx], order=3, mode="nearest")
                             for ch in range(3)], -1))
    return out[0], out[1], LON, LAT


def value_noise(h, w, scale, seed):
    rng = np.random.default_rng(seed)
    gh, gw = int(h / scale) + 3, int(w / scale) + 3
    g = rng.random((gh, gw)).astype(np.float32)
    yy = np.linspace(0, gh - 3, h, dtype=np.float32)
    xx = np.linspace(0, gw - 3, w, dtype=np.float32)
    Y, X = np.meshgrid(yy, xx, indexing="ij")
    return ndimage.map_coordinates(g, [Y, X], order=3, mode="reflect")


def micro_relief(h, w, seed=7):
    """Fractal noise height -> hillshade, for crisp close-up terrain."""
    hgt = np.zeros((h, w), np.float32)
    amp, sc = 1.0, max(h, w) / 6
    for o in range(6):
        hgt += amp * value_noise(h, w, sc, seed + o)
        amp *= 0.5; sc /= 2.1
        if sc < 2:
            break
    gy, gx = np.gradient(hgt)
    k = 6.0
    nx, ny = -gx * k, -gy * k
    nz = 1.0
    L = np.array([-0.6, -0.6, 0.55]); L /= np.linalg.norm(L)
    shade = (nx * L[0] + ny * L[1] + nz * L[2]) / np.sqrt(nx * nx + ny * ny + nz * nz)
    shade = shade - shade.mean()
    return shade / (shade.std() + 1e-6)


def bake_level(level, cfg):
    t0 = time.time()
    land_rgb, water_rgb, LON, LAT = relief_fields(level)
    mask = gshhs_land_mask(level)
    km_per_px = 111.32 * np.cos(np.radians(LAT)) / level.ppd
    # --- bathymetry
    ne = ROOT / "data/ne"
    depth = np.zeros_like(mask)
    for d, fn in [(200, "K_200"), (1000, "J_1000"), (2000, "I_2000"), (3000, "H_3000"), (4000, "G_4000")]:
        p = ne / f"ne_10m_bathymetry_{fn}.geojson"
        if p.exists():
            depth += raster_mask(level, (rings for _, rings in geojson_polys(p)))
    sig = min(6.0, max(1.0, 6.0 / max(1e-3, km_per_px.mean())))
    depth = ndimage.gaussian_filter(depth, min(sig, 24))
    dn = np.clip(depth / 5.0, 0, 1)
    shallow = np.array([0.66, 0.82, 0.90]); deep = np.array([0.20, 0.42, 0.66])
    bathy = shallow[None, None] * (1 - dn[..., None] ** 0.8) + deep[None, None] * (dn[..., None] ** 0.8)
    water = 0.55 * bathy + 0.45 * water_rgb
    # coastal shallows (distance in km)
    dist_px = ndimage.distance_transform_edt(mask < 0.5)
    dist_km = dist_px * km_per_px
    shelf = np.exp(-dist_km / cfg.get("shallow_km", 6.0))[..., None]
    water = water * (1 - 0.35 * shelf) + np.array([0.80, 0.92, 0.95]) * 0.35 * shelf
    # --- land
    land = land_rgb.copy()
    lum = land.mean(-1, keepdims=True)
    land = lum + (land - lum) * 1.25                    # a touch more colour
    land = (land - 0.5) * 1.12 + 0.5 + 0.02             # a touch more relief contrast
    land = land * np.array([0.98, 1.02, 0.94])           # warmer greens
    gl = raster_mask(level, (rings for _, rings in geojson_polys(ne / "ne_10m_glaciated_areas.geojson")))
    gl = ndimage.gaussian_filter(gl, min(2.0, max(0.6, 0.8 / max(1e-3, km_per_px.mean()))))
    ice = np.array([0.94, 0.97, 1.0])
    land = land * (1 - 0.85 * gl[..., None]) + ice * 0.85 * gl[..., None] * (0.9 + 0.2 * (land.mean(-1, keepdims=True)))
    if level.detail > 0:
        mr = micro_relief(level.h, level.w, seed=sum(map(ord, level.name)))
        inland_km = ndimage.distance_transform_edt(mask > 0.5) * km_per_px
        low = np.exp(-inland_km / 2.5)[..., None]
        land = land * (1 - 0.35 * low) + np.array([0.56, 0.68, 0.46]) * 0.35 * low   # green coastal lowland
        hi = np.clip((inland_km - 4) / 25, 0, 1)[..., None]
        land = land * (1 - 0.25 * hi) + np.array([0.62, 0.62, 0.55]) * 0.25 * hi      # grey-green moss highland
        land = land * (1 + level.detail * mr[..., None])
        water = water * (1 + 0.15 * level.detail * value_noise(level.h, level.w, 40, 3)[..., None])
    # inland lakes get the water colour (mask already removes them)
    m3 = mask[..., None]
    rgb = land * m3 + water * (1 - m3)
    # soft coast line: darker rim on land side + light surf glow on water side
    edge = ndimage.gaussian_filter(mask, 0.8)
    ring = np.clip(np.abs(edge - 0.5) * -2 + 1, 0, 1) ** 2
    rgb = rgb * (1 - 0.30 * ring[..., None]) + np.array([0.15, 0.30, 0.35]) * 0.30 * ring[..., None]
    rgb = np.clip(rgb, 0, 1)
    out = ROOT / "build/maps" / cfg["episode"]
    out.mkdir(parents=True, exist_ok=True)
    Image.fromarray((rgb * 255 + 0.5).astype(np.uint8), "RGB").save(out / f"{level.name}.png", compress_level=1)
    print(f"  {level.name}: {level.w}x{level.h} ppd={level.ppd:.1f} km/px≈{km_per_px.mean():.3f} coast={level.coast} ({time.time() - t0:.1f}s)")
    return level.meta()


def main(ep):
    sys.path.insert(0, str(ROOT))
    cfg = importlib.import_module(f"episode.{ep}_map").MAP
    cfg["episode"] = ep
    LK = ("name", "lon0", "lon1", "lat0", "lat1", "px", "coast", "detail")
    levels = [Level(**{k: v for k, v in L.items() if k in LK}) for L in cfg["levels"]]
    extra = {L["name"]: {k: v for k, v in L.items() if k not in LK} for L in cfg["levels"]}
    only = set(sys.argv[2:])
    metas = []
    out = ROOT / "build/maps" / ep
    old = {}
    if (out / "atlas.json").exists():
        old = {m["name"]: m for m in json.loads((out / "atlas.json").read_text())["levels"]}
    for L in levels:
        if only and L.name not in only and L.name in old:
            metas.append(old[L.name]); continue
        if cfg.get("style") == "flat":
            from .flatbake import bake_flat
            metas.append(bake_flat(L, dict(cfg, **extra.get(L.name, {}))))
        elif cfg.get("style") == "real":
            from .terrain import bake_real
            metas.append(bake_real(L, dict(cfg, **extra.get(L.name, {}))))
        else:
            metas.append(bake_level(L, cfg))
    (out / "atlas.json").write_text(json.dumps(dict(levels=metas), indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "fork")
