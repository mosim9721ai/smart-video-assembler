"""Flat political-map atlas (reference style): bold flat country fills on paper, thin borders,
a darker coastline, a light grey-blue sea with a pale coastal halo and two thin water lines.

Enabled by MAP["style"] = "flat" in episode/<id>_map.py. Same atlas format as src/mapbake.py, so MapView,
camera moves and overlays work unchanged.

MAP keys used here
  countries : geojson path (relative to kw/), default data/ne/ne_10m_admin_0_countries.geojson
  palette   : {ADM0_A3: "#hex"} explicit colours
  merge     : {ADM0_A3: ADM0_A3}  paint a country in another's colour, with no border between them
  extras    : [dict(file=..., name=..., as_="PRT", parts=callable or None)] admin-1 polygons painted on top
  sea, halo, paper : optional colour/strength overrides
"""
import json, math, time
from pathlib import Path
import numpy as np
import skia
from PIL import Image
from scipy import ndimage

from .mapbake import ROOT, Level, geojson_polys, value_noise, chaikin, read_gshhs, raster_mask

# A bold-but-soft 9-colour palette indexed by Natural Earth MAPCOLOR9 (neighbours never share a colour).
DEFAULT9 = ["#e9c46a", "#9cc47a", "#e59a7c", "#b7a0d8", "#eaa7bf", "#d3c46c", "#d9b48f", "#bcd38a", "#f0b866"]


def _area(lon, lat):
    return 0.5 * abs(float(np.dot(lon, np.roll(lat, 1)) - np.dot(lat, np.roll(lon, 1))))


def flat_land_mask(level, min_lake=1.0):
    """GSHHS land(1) + islands(3) minus only big lakes(2) (>= min_lake deg^2); ponds ignored.
    A flat political map shows the Caspian or Lake Victoria, not thousands of tiny lakes."""
    layers = {1: [], 2: [], 3: []}
    for lev, lon, lat in read_gshhs(level.coast, (level.lon0, level.lon1, level.lat0, level.lat1), max_level=3):
        if lev == 2 and _area(lon, lat) < min_lake:
            continue
        ring = np.stack([lon, lat], 1)
        if level.coast == "f" and len(ring) > 8:
            ring = chaikin(ring, 2)
        layers[lev].append([ring])
    m = np.zeros((level.h, level.w), np.float32)
    for lev in (1, 2, 3):
        if layers[lev]:
            lm = raster_mask(level, layers[lev])
            m = np.maximum(m, lm) if lev in (1, 3) else m * (1 - lm)
    return m


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def _rings_path(level, rings_list, smooth=0):
    path = skia.Path()
    path.setFillType(skia.PathFillType.kEvenOdd)
    for ring in rings_list:
        if smooth and len(ring) > 8:
            ring = chaikin(ring, smooth)
        lon = np.degrees(np.unwrap(np.radians(ring[:, 0])))
        lon = lon + 360.0 * np.round((level.cx - lon.mean()) / 360.0)
        x = (lon - level.lon0) * level.ppd
        _, y = level.to_px(lon, ring[:, 1])
        if len(x) > 2:
            path.addPoly([skia.Point(float(a), float(b)) for a, b in zip(x, y)], True)
    return path


def id_raster(level, shapes):
    """shapes: list of (gid, [rings]) drawn in order without AA; returns int32 id map (0 = none)."""
    surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(level.w, level.h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
    c = surf.getCanvas()
    c.clear(skia.Color(0, 0, 0, 0))
    for gid, rings, smooth in shapes:
        p = skia.Paint(AntiAlias=False, Color=skia.Color(gid & 255, (gid >> 8) & 255, 0, 255))
        c.drawPath(_rings_path(level, rings, smooth), p)
    a = np.asarray(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))
    ids = a[..., 0].astype(np.int32) + 256 * a[..., 1].astype(np.int32)
    ids[a[..., 3] == 0] = 0
    return ids


def bake_flat(level, cfg):
    t0 = time.time()
    land = flat_land_mask(level, cfg.get("min_lake", 1.0))  # 0..1 AA
    landb = land > 0.5
    # ---- countries -> group ids
    cfile = ROOT / cfg.get("countries", "data/ne/ne_10m_admin_0_countries.geojson")
    pal = {k: hexrgb(v) for k, v in cfg.get("palette", {}).items()}
    merge = cfg.get("merge", {})
    groups, colors = {}, [np.zeros(3, np.float32)]
    def gid_for(key, mapcolor, color_of=None):
        key = merge.get(key, key)
        if key not in groups:
            groups[key] = len(colors)
            ck = color_of or key
            colors.append(pal.get(ck, hexrgb(DEFAULT9[(int(mapcolor or 1) - 1) % 9])))
        return groups[key]
    mc = {}
    feats = []
    for props, rings in geojson_polys(cfile):
        key = props.get("ADM0_A3")
        mc.setdefault(key, props.get("MAPCOLOR9", 1))
        feats.append((key, rings))
    # make sure merge targets get their own colour first
    shapes = []
    for key, rings in feats:
        tgt = merge.get(key, key)
        g = gid_for(key, mc.get(tgt, mc.get(key)))
        shapes.append((g, rings, 0))
    ex_boxes = []
    for ex in cfg.get("extras", []):
        tgt = merge.get(ex["as_"], ex["as_"])
        g = gid_for("X:" + ex["name"], mc.get(tgt), color_of=tgt)
        for props, rings in geojson_polys(ROOT / ex["file"], keep=lambda p, n=ex["name"]: p.get("name") == n):
            if ex.get("parts"):
                outer = rings[0]
                if not ex["parts"](float(outer[:, 0].mean()), float(outer[:, 1].mean())):
                    continue
            shapes.append((g, rings[:1], 2))           # exterior only: NE river holes would show India through
            o = rings[0]
            ex_boxes.append((g, o[:, 0].min(), o[:, 0].max(), o[:, 1].min(), o[:, 1].max()))
    ids = id_raster(level, shapes)
    # land pixels with no country -> nearest country (coastline datasets differ slightly)
    have = ids > 0
    if have.any():
        idx = ndimage.distance_transform_edt(~have, return_distances=False, return_indices=True)
        ids_f = ids[idx[0], idx[1]]
    else:
        ids_f = ids
    # pockets of another colour enclosed by an extra region (Goa's river islands, slivers along its rivers,
    # where the admin-1 and admin-0 outlines disagree) take the region's colour
    for g, lo0, lo1, la0, la1 in ex_boxes:
        m = 0.03
        x0, y1 = level.to_px(lo0 - m, la0 - m); x1, y0 = level.to_px(lo1 + m, la1 + m)
        x0, x1 = int(max(0, x0)), int(min(level.w, x1 + 1)); y0, y1 = int(max(0, y0)), int(min(level.h, y1 + 1))
        if x1 - x0 < 3 or y1 - y0 < 3:
            continue
        win = (slice(y0, y1), slice(x0, x1))
        sub = ids_f[win].copy()
        if not (sub == g).any():
            continue
        other = (sub != g) & landb[win]
        L, n = ndimage.label(other)
        if n == 0:
            continue
        sizes = ndimage.sum(other, L, np.arange(1, n + 1))
        border_lab = set(np.unique(np.concatenate([L[0], L[-1], L[:, 0], L[:, -1]]))) - {0}
        area_lim = 0.004 * level.ppd * level.ppd
        r = int(min(120, max(2, 0.03 * level.ppd)))
        near = ndimage.binary_dilation(sub == g, iterations=r)
        for k in range(1, n + 1):
            if k in border_lab or sizes[k - 1] > area_lim:
                continue
            cm = L == k
            if (cm & near).any():
                sub[cm] = g
        ids_f[win] = sub
    C = np.stack(colors, 0)
    s = cfg.get("px_scale", 1.0)                          # level px ~ device px when the level is on screen
    cd_land = ndimage.distance_transform_edt(landb)       # distance inside land to coast
    cd_sea = ndimage.distance_transform_edt(~landb)        # distance at sea to coast
    if cfg.get("paper_tex", True):
        low = value_noise(level.h, level.w, max(level.w, level.h) / 7, 11) - 0.5
        mid = value_noise(level.h, level.w, 60, 12) - 0.5
        rng = np.random.default_rng(5)
        grain = ndimage.gaussian_filter(rng.standard_normal((level.h, level.w)).astype(np.float32), 0.6)
        tex = 1 + 0.045 * low + 0.025 * mid + 0.012 * grain
        del low, mid, grain
    else:
        tex = None

    def render(ids_map, win=None):
        """Colour the level (or a window of it) from a group-id map. Same pixels in, same pixels out,
        so an alternate crop drawn over the base is seamless outside the recoloured region."""
        sl = win or (slice(0, level.h), slice(0, level.w))
        y0 = sl[0].start; x0 = sl[1].start
        pad = 40
        py0, px0 = max(0, y0 - pad), max(0, x0 - pad)
        py1, px1 = min(level.h, sl[0].stop + pad), min(level.w, sl[1].stop + pad)
        P = (slice(py0, py1), slice(px0, px1))
        idm = ids_map[P]; lb = landb[P]; ln_ = land[P]; cdl = cd_land[P]; cds = cd_sea[P]
        rgb = C[idm]
        gl = np.where(lb, idm, -1)
        edge = np.zeros(gl.shape, bool)
        for dy, dx in ((0, 1), (1, 0)):
            a_ = gl[: gl.shape[0] - dy, : gl.shape[1] - dx]
            b_ = gl[dy:, dx:]
            e = (a_ != b_) & (a_ >= 0) & (b_ >= 0)
            edge[: gl.shape[0] - dy, : gl.shape[1] - dx] |= e
            edge[dy:, dx:] |= e
        bw = cfg.get("border_px", 1.5) * s
        bd = ndimage.distance_transform_edt(~edge) if edge.any() else np.full(gl.shape, 1e6, np.float32)
        border = np.clip(bw + 0.5 - bd, 0, 1)
        inner = np.exp(-bd / (8.0 * s)) * 0.12
        coast_shade = np.exp(-cdl / (9.0 * s)) * 0.16
        rgb = rgb * (1 - inner[..., None] - coast_shade[..., None])
        paper = hexrgb(cfg.get("paper", "#efe6d2"))
        rgb = rgb * 0.92 + paper * 0.08
        bcol = hexrgb(cfg.get("border_color", "#3b3a42"))
        rgb = rgb * (1 - 0.75 * border[..., None]) + bcol * 0.75 * border[..., None]
        sea = hexrgb(cfg.get("sea", "#a9c3d2"))
        halo = hexrgb(cfg.get("halo", "#d6e5ea"))
        glow = np.exp(-cds / (26.0 * s))
        srgb = sea[None, None] * (1 - 0.75 * glow[..., None]) + halo * 0.75 * glow[..., None]
        for dist, wl in ((16.0, 0.30), (34.0, 0.20)):
            lnn = np.exp(-((cds - dist * s) / (1.4 * s)) ** 2) * wl
            srgb = srgb * (1 - lnn[..., None]) + hexrgb("#f4f8fa") * lnn[..., None]
        m = ln_[..., None]
        out = rgb * m + srgb * (1 - m)
        sd = np.where(lb, cdl - 0.5, 0.5 - cds)
        ring = np.clip(cfg.get("coast_px", 1.6) * s + 0.5 - np.abs(sd), 0, 1)
        out = out * (1 - 0.7 * ring[..., None]) + hexrgb("#33444f") * 0.7 * ring[..., None]
        if tex is not None:
            out = out * tex[P][..., None]
        out = np.clip(out, 0, 1)
        return out[y0 - py0: y0 - py0 + (sl[0].stop - y0), x0 - px0: x0 - px0 + (sl[1].stop - x0)]

    out = render(ids_f)
    outdir = ROOT / "build/maps" / cfg["episode"]
    outdir.mkdir(parents=True, exist_ok=True)
    Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGB").save(outdir / f"{level.name}.png", compress_level=1)
    meta = level.meta()
    # ---- alternates: the same level with some groups recoloured (e.g. British India -> GBR, Goa -> IND),
    # saved as crops over the changed pixels' bounding box. MapView draws them with an animated clip.
    meta["alts"] = {}
    for alt in cfg.get("alts", []):
        if alt.get("levels") and level.name not in alt["levels"]:
            continue
        lut = np.arange(len(colors), dtype=np.int32)
        for k, v in alt["remap"].items():
            srcs = [g for key, g in groups.items() if key.startswith("X:")] if k == "@extras" else [groups.get(merge.get(k, k))]
            for g in srcs:
                if g is not None and merge.get(v, v) in groups:
                    lut[g] = groups[merge.get(v, v)]
        ids_alt = lut[ids_f]
        diff = (ids_alt != ids_f) & landb
        if not diff.any():
            continue
        ys, xs = np.nonzero(diff)
        pad = 24
        y0, y1 = max(0, ys.min() - pad), min(level.h, ys.max() + pad + 1)
        x0, x1 = max(0, xs.min() - pad), min(level.w, xs.max() + pad + 1)
        crop = render(ids_alt, (slice(y0, y1), slice(x0, x1)))
        Image.fromarray((crop * 255 + 0.5).astype(np.uint8), "RGB").save(outdir / f"{level.name}__{alt['name']}.png", compress_level=1)
        meta["alts"][alt["name"]] = [int(x0), int(y0), int(x1), int(y1)]
    print(f"  {level.name}: {level.w}x{level.h} ppd={level.ppd:.1f} flat alts={list(meta['alts'])} ({time.time() - t0:.1f}s)")
    return meta
