"""Precompute maritime zone masks for map animation.

1) Iceland fishing limits (4 / 12 / 50 / 200 nautical miles) from GSHHS 'h' coastlines, computed in an
   azimuthal-equidistant projection (true km), the 200-nm zone clipped at the median line with any other land
   (Greenland, Faroes, Jan Mayen...). Output: build/zones/<ep>/isl_<nm>.png (+ _edge.png) on a Mercator
   lon/lat grid, plus a json of extents.
2) World 200-nm zones (equidistant buffer from Natural Earth 10m land), computed per latitude band with the right
   km-per-degree scaling. Output: build/zones/<ep>/world_<nm>.png for several radii (growth animation).

Usage (from kw/): python -m src.zones cod
"""
import json, math, sys
from pathlib import Path
import numpy as np
import skia
from PIL import Image
from scipy import ndimage
from pyproj import Transformer
from .mapbake import read_gshhs, merc_y, merc_lat, geojson_polys

ROOT = Path(__file__).resolve().parents[1]
NM = 1.852


def raster_polys(polys, to_px, w, h):
    surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(w, h, skia.kAlpha_8_ColorType, skia.kPremul_AlphaType))
    c = surf.getCanvas(); c.clear(skia.Color(0, 0, 0, 0))
    p = skia.Paint(AntiAlias=False, Color=skia.Color(255, 255, 255, 255))
    for ring in polys:
        x, y = to_px(ring[:, 0], ring[:, 1])
        if len(x) < 3:
            continue
        path = skia.Path()
        path.addPoly([skia.Point(float(a), float(b)) for a, b in zip(x, y)], True)
        c.drawPath(path, p)
    img = surf.makeImageSnapshot()
    return np.asarray(img.toarray(colorType=skia.kAlpha_8_ColorType)).reshape(h, w) > 127


def to_mercator_grid(field_fn, lon0, lon1, lat0, lat1, width):
    """Sample a function f(lon, lat)->array on a Mercator grid. Returns (array, meta)."""
    y0, y1 = float(merc_y(lat0)), float(merc_y(lat1))
    ppd = width / (lon1 - lon0)
    h = int(round((y1 - y0) * ppd))
    xs = lon0 + (np.arange(width) + 0.5) / ppd
    ys = y1 - (np.arange(h) + 0.5) / ppd
    LON, LAT = np.meshgrid(xs, merc_lat(ys))
    return field_fn(LON, LAT), dict(lon0=lon0, lon1=lon1, lat0=lat0, lat1=lat1, y0=y0, y1=y1, w=width, h=h)


def save_mask(mask_f, path, soft=1.2):
    a = ndimage.gaussian_filter(mask_f.astype(np.float32), soft)
    a = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    rgba = np.dstack([np.full_like(a, 255), np.full_like(a, 255), np.full_like(a, 255), a])
    Image.fromarray(rgba, "RGBA").save(path, compress_level=1)


def edge_of(mask, width_px=3):
    m = mask.astype(bool)
    e = m & ~ndimage.binary_erosion(m, iterations=width_px)
    return e


def iceland_zones(out, ep):
    center = (-18.6, 65.0)
    tf = Transformer.from_crs("EPSG:4326", f"+proj=aeqd +lat_0={center[1]} +lon_0={center[0]} +units=km", always_xy=True)
    R = 1100.0                       # km half-size of the work grid
    res = 0.8                        # km per px
    n = int(2 * R / res)
    def to_px(lon, lat):
        x, y = tf.transform(lon, lat)
        return (np.asarray(x) + R) / res, (R - np.asarray(y)) / res
    ice, other = [], []
    for lev, lon, lat in read_gshhs("h", (-45, 12, 55, 78), max_level=1):
        cx, cy = lon.mean(), lat.mean()
        ring = np.stack([lon, lat], 1)
        if -25.5 < cx < -12.5 and 63.0 < cy < 67.0 and lat.min() > 62.8:
            ice.append(ring)
        else:
            other.append(ring)
    ice_m = raster_polys(ice, to_px, n, n)
    oth_m = raster_polys(other, to_px, n, n)
    land = ice_m | oth_m
    d_ice = ndimage.distance_transform_edt(~ice_m) * res
    d_oth = ndimage.distance_transform_edt(~oth_m) * res
    # sample back on Mercator grid
    inv = Transformer.from_crs("EPSG:4326", f"+proj=aeqd +lat_0={center[1]} +lon_0={center[0]} +units=km", always_xy=True)
    def sample(arr):
        def f(LON, LAT):
            x, y = inv.transform(LON, LAT)
            px = (np.asarray(x) + R) / res
            py = (R - np.asarray(y)) / res
            return ndimage.map_coordinates(arr.astype(np.float32), [py, px], order=1, mode="nearest")
        return f
    lon0, lon1, lat0, lat1, width = -38.0, 2.0, 58.5, 71.8, 3072
    DI, meta = to_mercator_grid(sample(d_ice), lon0, lon1, lat0, lat1, width)
    DO, _ = to_mercator_grid(sample(d_oth), lon0, lon1, lat0, lat1, width)
    LAND, _ = to_mercator_grid(sample(land.astype(np.float32)), lon0, lon1, lat0, lat1, width)
    sea = LAND < 0.5
    metas = {}
    for nm in (4, 12, 50, 200):
        z = (DI <= nm * NM) & sea
        if nm == 200:
            z &= DI <= DO
        save_mask(z, out / f"isl_{nm}.png", soft=1.0)
        save_mask(edge_of(z, 3), out / f"isl_{nm}_edge.png", soft=0.8)
        metas[f"isl_{nm}"] = meta
        print(f"  isl_{nm}: {z.mean() * 100:.1f}% of grid")
    return metas


def world_zones(out, radii_nm=(50, 100, 150, 200)):
    """Distance-to-land on an equirectangular 0.1° grid, banded by latitude; output on a Mercator grid."""
    dlon = 0.1
    lat_lo, lat_hi = -72.0, 84.0
    W = int(360 / dlon)
    Hh = int((lat_hi - lat_lo) / dlon)
    def to_px(lon, lat):
        lon = np.asarray(lon); lat = np.asarray(lat)
        return (lon + 180.0) / dlon, (lat_hi - lat) / dlon
    rings = []
    for props, rr in geojson_polys(ROOT / "data/ne/ne_10m_land.geojson"):
        rings.extend(rr)
    for props, rr in geojson_polys(ROOT / "data/ne/ne_10m_minor_islands.geojson"):
        rings.extend(rr)
    land = raster_polys(rings, to_px, W, Hh)
    # wrap padding in longitude so zones cross the antimeridian
    pad = 60
    landp = np.concatenate([land[:, -pad:], land, land[:, :pad]], 1)
    dist = np.full(land.shape, 1e9, np.float32)
    band = 50                                         # rows per band (5°)
    halo = 60                                         # rows of halo (6° ≥ 370 km)
    for r0 in range(0, Hh, band):
        r1 = min(Hh, r0 + band)
        a, b = max(0, r0 - halo), min(Hh, r1 + halo)
        lat_c = lat_hi - (r0 + r1) / 2 * dlon
        dy = 111.32 * dlon
        dx = max(1.0, 111.32 * math.cos(math.radians(lat_c)) * dlon)
        sub = ~landp[a:b]
        d = ndimage.distance_transform_edt(sub, sampling=(dy, dx)).astype(np.float32)
        dist[r0:r1] = d[r0 - a:r1 - a, pad:pad + W]
    def sample(arr):
        def f(LON, LAT):
            px = (LON + 180.0) / dlon - 0.5
            py = (lat_hi - LAT) / dlon - 0.5
            return ndimage.map_coordinates(arr, [py, px], order=1, mode="nearest")
        return f
    width = 4096
    D, meta = to_mercator_grid(sample(dist), -180.0, 180.0, -66.0, 80.0, width)
    L, _ = to_mercator_grid(sample(land.astype(np.float32)), -180.0, 180.0, -66.0, 80.0, width)
    sea = L < 0.5
    metas = {}
    for nm in radii_nm:
        z = (D <= nm * NM) & sea
        save_mask(z, out / f"world_{nm}.png", soft=0.8)
        metas[f"world_{nm}"] = meta
        print(f"  world_{nm}: {z.mean() * 100:.1f}%")
    save_mask(edge_of((D <= 200 * NM) & sea, 2), out / "world_200_edge.png", soft=0.6)
    metas["world_200_edge"] = meta
    return metas


def main(ep):
    out = ROOT / "build/zones" / ep
    out.mkdir(parents=True, exist_ok=True)
    metas = {}
    metas.update(iceland_zones(out, ep))
    for k in ("isl_4", "isl_12", "isl_50", "isl_200"):
        metas[k + "_edge"] = metas[k]
    metas.update(world_zones(out))
    (out / "zones.json").write_text(json.dumps(metas, indent=1))
    print("wrote", out)


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    main(sys.argv[1] if len(sys.argv) > 1 else "cod")
