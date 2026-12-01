"""Shared drawing helpers (skia-python). All sizes are in design units (1080x1920 frame)."""
import math
from functools import lru_cache
from pathlib import Path
import numpy as np
import skia

ROOT = Path(__file__).resolve().parents[1]
W, H = 1080, 1920

# ---------------------------------------------------------------- easing / math
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def lerp(a, b, t):
    return a + (b - a) * t

def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)

def ease_in_out(t):
    t = clamp(t)
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2

def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3

def ease_in(t):
    t = clamp(t)
    return t * t * t

def ease_out_back(t, s=1.70158):
    t = clamp(t)
    return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2

def ease_out_elastic(t):
    t = clamp(t)
    if t in (0, 1):
        return t
    return 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi) / 3) + 1

EASES = dict(linear=clamp, smooth=smooth, io=ease_in_out, out=ease_out, inq=ease_in,
             back=ease_out_back, elastic=ease_out_elastic)

def ease(name, t):
    return EASES.get(name, ease_in_out)(t)

def window(t, t0, t1, fade_in=0.2, fade_out=0.2):
    """0..1 envelope: ramps up after t0, down before t1."""
    if t < t0 or t > t1:
        return 0.0
    a = 1.0 if fade_in <= 0 else clamp((t - t0) / fade_in)
    b = 1.0 if fade_out <= 0 else clamp((t1 - t) / fade_out)
    return min(a, b)

def hash01(*args):
    """Deterministic pseudo random in [0,1)."""
    h = 2166136261
    for a in args:
        for ch in str(a):
            h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 1274126177) & 0xFFFFFFFF
    return (h & 0xFFFFFF) / float(0x1000000)

def noise1(x, seed=0):
    """Smooth 1D value noise in [-1,1]."""
    i = math.floor(x)
    f = x - i
    a = hash01(seed, i) * 2 - 1
    b = hash01(seed, i + 1) * 2 - 1
    return lerp(a, b, f * f * (3 - 2 * f))

# ---------------------------------------------------------------- colours
def rgb(hexstr, a=1.0):
    h = hexstr.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return skia.Color(r, g, b, int(clamp(a) * 255))

def mix(c1, c2, t):
    """Mix two skia colours (ints)."""
    t = clamp(t)
    a = [skia.ColorGetA(c1), skia.ColorGetR(c1), skia.ColorGetG(c1), skia.ColorGetB(c1)]
    b = [skia.ColorGetA(c2), skia.ColorGetR(c2), skia.ColorGetG(c2), skia.ColorGetB(c2)]
    v = [int(lerp(x, y, t)) for x, y in zip(a, b)]
    return skia.Color(v[1], v[2], v[3], v[0])

def with_alpha(c, a):
    return skia.ColorSetA(c, int(clamp(a) * skia.ColorGetA(c)))

# ---------------------------------------------------------------- paints
def fill(color, aa=True):
    p = skia.Paint(AntiAlias=aa, Color=color)
    p.setStyle(skia.Paint.kFill_Style)
    return p

def stroke(color, width, cap="round", join="round"):
    p = skia.Paint(AntiAlias=True, Color=color, StrokeWidth=width)
    p.setStyle(skia.Paint.kStroke_Style)
    p.setStrokeCap(dict(round=skia.Paint.kRound_Cap, butt=skia.Paint.kButt_Cap, square=skia.Paint.kSquare_Cap)[cap])
    p.setStrokeJoin(dict(round=skia.Paint.kRound_Join, miter=skia.Paint.kMiter_Join, bevel=skia.Paint.kBevel_Join)[join])
    return p

def lin_grad(p0, p1, colors, pos=None):
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(*p0), skia.Point(*p1)], colors, pos))
    return p

def rad_grad(c, r, colors, pos=None):
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeRadial(skia.Point(*c), max(r, 0.01), colors, pos))
    return p

def blur(paint, sigma):
    if sigma > 0:
        paint.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sigma))
    return paint

# ---------------------------------------------------------------- paths
def path_from(points, close=True):
    p = skia.Path()
    if not points:
        return p
    p.moveTo(*points[0])
    for q in points[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    return p

def smooth_path(points, close=True, tension=0.5):
    """Catmull-Rom through points -> cubic path."""
    p = skia.Path()
    n = len(points)
    if n < 2:
        return p
    pts = list(points)
    p.moveTo(*pts[0])
    rng = range(n) if close else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if (close or i > 0) else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (close or i + 2 < n) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) * tension / 3, p1[1] + (p2[1] - p0[1]) * tension / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * tension / 3, p2[1] - (p3[1] - p1[1]) * tension / 3)
        p.cubicTo(*c1, *c2, *p2)
    if close:
        p.close()
    return p

def rrect(x, y, w, h, r):
    return skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)

def star_path(cx, cy, r_out, r_in, n=5, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return path_from(pts)

def burst_path(cx, cy, r_out, r_in, n=14, seed=0, rot=0.0):
    pts = []
    for i in range(n * 2):
        j = hash01(seed, i)
        r = (r_out * (0.85 + 0.3 * j)) if i % 2 == 0 else r_in * (0.9 + 0.2 * j)
        a = rot + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return path_from(pts)

# ---------------------------------------------------------------- fonts / text
FONTS = {
    "cap": "Montserrat-900.ttf",
    "bold": "Montserrat-800.ttf",
    "semi": "Montserrat-600.ttf",
    "comic": "LuckiestGuy-400.ttf",
    "cond": "Oswald-700.ttf",
}

@lru_cache(maxsize=None)
def typeface(kind):
    return skia.Typeface.MakeFromFile(str(ROOT / "fonts" / FONTS[kind]))

@lru_cache(maxsize=4096)
def font(kind, size):
    f = skia.Font(typeface(kind), size)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    f.setSubpixel(True)
    return f

def text_width(s, kind, size):
    return font(kind, size).measureText(s)

def draw_text(c, s, x, y, kind, size, color, align="left", outline=None, outline_w=0, shadow=None,
              spacing=0.0):
    """Draw text with optional outline + drop shadow. y is the baseline."""
    f = font(kind, size)
    if spacing:
        blob = _spaced_blob(s, f, spacing)
        w = f.measureText(s) + spacing * (len(s) - 1)
    else:
        blob = skia.TextBlob.MakeFromString(s, f)
        w = f.measureText(s)
    if blob is None:
        return w
    dx = {"left": 0, "center": -w / 2, "right": -w}[align]
    if shadow:
        sp = fill(shadow[0])
        blur(sp, shadow[3] if len(shadow) > 3 else 0)
        c.drawTextBlob(blob, x + dx + shadow[1], y + shadow[2], sp)
        if outline and outline_w:
            so = stroke(shadow[0], outline_w * 2)
            blur(so, shadow[3] if len(shadow) > 3 else 0)
            c.drawTextBlob(blob, x + dx + shadow[1], y + shadow[2], so)
    if outline and outline_w:
        c.drawTextBlob(blob, x + dx, y, stroke(outline, outline_w * 2))
    c.drawTextBlob(blob, x + dx, y, fill(color))
    return w

def _spaced_blob(s, f, spacing):
    glyphs = f.textToGlyphs(s)
    widths = f.getWidths(glyphs)
    xs, x = [], 0.0
    for wv in widths:
        xs.append(x)
        x += wv + spacing
    builder = skia.TextBlobBuilder()
    builder.allocRunPosH(f, glyphs, xs, 0)
    return builder.make()

# ---------------------------------------------------------------- images
_img_cache = {}

def load_image(path):
    path = str(path)
    if path not in _img_cache:
        img = skia.Image.open(path)
        _img_cache[path] = img.withDefaultMipmaps()
    return _img_cache[path]

SAMPLING = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)

def draw_image_rect(c, img, rect, paint=None, sampling=SAMPLING):
    c.drawImageRect(img, rect, sampling, paint)
