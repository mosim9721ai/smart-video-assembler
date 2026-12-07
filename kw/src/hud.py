"""Screen-space graphics: captions, speaker tags, chips, stamps, counters, bursts, focus lines, poll card.

Safe zones (design units, 1080x1920): keep text below y=160 (top 8%), above y=1536 (bottom 20%),
and left of x~950 in the lower half (Shorts action buttons).
"""
import math
import skia
from .draw import (fill, stroke, rgb, clamp, lerp, ease_out_back, ease, smooth, draw_text, text_width, rrect,
                   burst_path, star_path, hash01, with_alpha, mix, blur, lin_grad, rad_grad, path_from, font, W, H)

INK = rgb("#0f1117")
YEL = rgb("#ffd23f")
SAFE_L, SAFE_R = 54, 946
CAP_Y = 1400            # caption baseline (~72.9% of frame height)
CAP_CX = 500


def _inout(t, t0, t1, tin=0.28, tout=0.22, instant=False):
    a_in = 1.0 if instant else clamp((t - t0) / tin)
    a_out = clamp((t1 - t) / tout)
    return a_in, a_out


def fit_x(cx, w):
    """Shift a centred box so it stays inside the safe area."""
    left = cx - w / 2
    if left < SAFE_L:
        cx += SAFE_L - left
    right = cx + w / 2
    if right > SAFE_R:
        cx -= right - SAFE_R
    return cx


# ------------------------------------------------------------------ captions
def draw_captions_box(c, tl, t):
    """High-energy style: UPPERCASE, current word on a colour box, springy pops, slight tilt per chunk."""
    for ci, ch in enumerate(tl["captions"]):
        if not (ch["t0"] <= t < ch["t1"]):
            continue
        if any(pr["t0"] <= t <= pr["t1"] and pr["p"].get("nocap") for pr in tl["hud"]):
            break
        words = ch["words"]
        size = 84
        sp = 36
        up = [w["w"].upper() for w in words]
        def total(sz):
            return sum(text_width(u, "cap", sz) for u in up) + sp * (len(up) - 1)
        tw = total(size)
        while tw > 860 and size > 50:
            size -= 2
            tw = total(size)
        box_col = [rgb("#FFE135"), rgb("#7CFF6B"), rgb("#4FC3FF"), rgb("#FF8FAB")][ci % 4]
        rot = (hash01(ch["line"], ci) - 0.5) * 4
        cx = fit_x(CAP_CX, tw)
        x = cx - tw / 2
        exit_a = clamp((ch["t1"] - t) / 0.05)
        enter = clamp((t - ch["t0"]) / 0.12)
        c.save()
        c.translate(cx, CAP_Y - size * 0.3)
        c.rotate(rot)
        c.scale(0.85 + 0.15 * ease_out_back(enter, 3), 0.85 + 0.15 * ease_out_back(enter, 3))
        c.translate(-cx, -(CAP_Y - size * 0.3))
        for w, u_txt in zip(words, up):
            ww = text_width(u_txt, "cap", size)
            if t >= w["s"] - 0.04:
                u = clamp((t - (w["s"] - 0.04)) / 0.16)
                sc = 0.55 + 0.45 * ease_out_back(u, 3.2)
                active = w["s"] - 0.04 <= t <= w["e"] + 0.06
                wcx = x + ww / 2
                c.save()
                c.translate(wcx, CAP_Y - size * 0.32)
                c.scale(sc * (1.04 if active else 1.0), sc * (1.04 if active else 1.0))
                c.translate(-wcx, -(CAP_Y - size * 0.32))
                if active:
                    pad = size * 0.12
                    sh = fill(with_alpha(rgb("#000000"), 0.45 * exit_a)); blur(sh, 6)
                    c.drawRRect(rrect(x - pad + 4, CAP_Y - size * 0.86 + 8, ww + 2 * pad, size * 1.1, size * 0.2), sh)
                    c.drawRRect(rrect(x - pad, CAP_Y - size * 0.86, ww + 2 * pad, size * 1.1, size * 0.2), fill(with_alpha(box_col, exit_a)))
                    c.drawRRect(rrect(x - pad, CAP_Y - size * 0.86, ww + 2 * pad, size * 1.1, size * 0.2), stroke(with_alpha(INK, exit_a), 6))
                    draw_text(c, u_txt, x, CAP_Y, "cap", size, with_alpha(INK, exit_a))
                else:
                    col = YEL if w["key"] else rgb("#ffffff")
                    draw_text(c, u_txt, x, CAP_Y, "cap", size, with_alpha(col, exit_a),
                              outline=with_alpha(INK, exit_a), outline_w=size * 0.14,
                              shadow=(with_alpha(rgb("#000000"), 0.6 * exit_a), 0, size * 0.09, 3))
                c.restore()
            x += ww + sp
        c.restore()
        break


PREMIUM_ACCENT = rgb("#FFD45A")
PREMIUM_INK = rgb("#0B1220")


def draw_captions_premium(c, tl, t):
    """Premium: white uppercase phrase (1 or 2 lines), the spoken word in one gold accent.
    No boxes, no rotating colours; soft shadow and a thin dark outline for legibility on maps.
    Lines voiced through a speech bubble on screen are not captioned twice."""
    skip = tl.get("bubble_lines", ())
    for ch in tl["captions"]:
        if not (ch["t0"] <= t < ch["t1"]):
            continue
        if ch["line"] in skip:
            break
        if any(pr["t0"] <= t <= pr["t1"] and pr["p"].get("nocap") for pr in tl["hud"]):
            break
        words = ch["words"]
        size = tl.get("caption_size", 78)
        sp = 22
        up = [w["w"].upper() for w in words]
        def wid(u, sz):
            return text_width(u, "cap", sz) + 2.0 * (len(u) - 1)
        def total(idx, sz):
            return sum(wid(up[i], sz) for i in idx) + sp * (len(idx) - 1)
        allidx = list(range(len(up)))
        maxw = 880
        if total(allidx, size) <= maxw or len(up) < 3:
            lines = [allidx]
        else:
            best, cut = 1e9, 1
            for k in range(1, len(up)):
                d = abs(total(allidx[:k], size) - total(allidx[k:], size))
                if d < best:
                    best, cut = d, k
            lines = [allidx[:cut], allidx[cut:]]
        while max(total(ln, size) for ln in lines) > maxw and size > 50:
            size -= 2
        enter = clamp((t - ch["t0"]) / 0.14)
        exit_a = clamp((ch["t1"] - t) / 0.08)
        a = min(ease("out", enter), exit_a)
        dy = (1 - ease("out", enter)) * 18
        lh = size * 1.06
        y_last = CAP_Y + (lh * 0.5 if len(lines) == 2 else 0)
        for li, ln in enumerate(lines):
            tw = total(ln, size)
            cx = fit_x(CAP_CX, tw)
            x = cx - tw / 2
            yb = y_last - (len(lines) - 1 - li) * lh + dy
            for i in ln:
                w, u_txt = words[i], up[i]
                ww = wid(u_txt, size)
                spoken = t >= w["s"] - 0.03
                active = w["s"] - 0.03 <= t <= w["e"] + 0.05
                col = PREMIUM_ACCENT if active else rgb("#FFFFFF")
                alpha = a * (1.0 if spoken else 0.92)
                k = clamp((t - (w["s"] - 0.03)) / 0.12) if spoken else 0.0
                sc = 1.0 + 0.07 * math.sin(k * math.pi) if active else 1.0
                wcx = x + ww / 2
                c.save()
                c.translate(wcx, yb - size * 0.32)
                c.scale(sc, sc)
                c.translate(-wcx, -(yb - size * 0.32))
                draw_text(c, u_txt, x, yb, "cap", size, with_alpha(col, alpha), spacing=2.0,
                          outline=with_alpha(PREMIUM_INK, alpha * 0.85), outline_w=size * 0.075,
                          shadow=(with_alpha(rgb("#000000"), 0.55 * alpha), 0, size * 0.07, 7))
                c.restore()
                x += ww + sp
        break


def speech_bubble(c, t, cue, words, ax, ay, r, name, color="#FFD45A", side="auto"):
    """Reference-style speech bubble over a countryball: dark rounded box, uppercase line, the spoken word gold,
    a coloured speaker tag on top, a tail to the speaker."""
    t0, t1 = cue["start"] - 0.12, cue["end"] + 0.45
    a_in = 1.0 if t0 <= 0.02 else clamp((t - t0) / 0.22)     # a hook bubble is fully visible in frame 0
    a_out = clamp((t1 - t) / 0.2)
    a = min(a_in, a_out)
    if a <= 0 or not words:
        return
    size = 50
    sp = 15
    maxw = 600
    up = [w["w"].upper() for w in words]
    lines, cur, curw = [], [], 0.0
    for i, u in enumerate(up):
        ww = text_width(u, "cap", size)
        if cur and curw + sp + ww > maxw:
            lines.append(cur); cur, curw = [], 0.0
        curw += (sp if cur else 0) + ww
        cur.append(i)
    if cur:
        lines.append(cur)
    widths = [sum(text_width(up[i], "cap", size) for i in ln) + sp * (len(ln) - 1) for ln in lines]
    bw = max(widths) + 60
    lh = size * 1.15
    bh = lh * len(lines) + 44
    head = ay - r
    bx = clamp(ax - bw / 2, SAFE_L, SAFE_R - bw)
    below = side == "below"
    by = head - 54 - bh
    if not below and by < 200:
        below = True
    if below:
        by = ay + r + 54
    by = clamp(by, 190, 1290 - bh)
    tx = clamp(ax, bx + 50, bx + bw - 50)
    pivot = (tx, by + (0 if below else bh))
    sc = 0.55 + 0.45 * ease_out_back(a_in, 2.4)
    col = rgb(color)
    body = rgb("#121722")
    c.save()
    c.translate(*pivot); c.scale(sc, sc); c.translate(-pivot[0], -pivot[1])
    c.saveLayerAlpha(None, int(255 * a))
    sh = fill(with_alpha(rgb("#000000"), 0.42)); blur(sh, 12)
    c.drawRRect(rrect(bx + 4, by + 10, bw, bh, 32), sh)
    if below:
        tail = path_from([(tx - 24, by + 4), (tx + 24, by + 4), (lerp(tx, ax, 0.7), ay + r + 6)])
    else:
        tail = path_from([(tx - 24, by + bh - 4), (tx + 24, by + bh - 4), (lerp(tx, ax, 0.7), head - 6)])
    c.drawPath(tail, fill(with_alpha(body, 0.95)))
    c.drawPath(tail, stroke(col, 3.5))
    c.drawRRect(rrect(bx, by, bw, bh, 32), fill(with_alpha(body, 0.95)))
    c.drawRRect(rrect(bx, by, bw, bh, 32), stroke(col, 3.5))
    c.drawPath(path_from([(tx - 21, (by + 6) if below else (by + bh - 6)), (tx + 21, (by + 6) if below else (by + bh - 6))], close=False),
               stroke(with_alpha(body, 1.0), 7))
    if name:
        nm = name.upper()
        nfs = 30
        nw = text_width(nm, "bold", nfs) + 36
        r8, g8, b8 = (col >> 16) & 255, (col >> 8) & 255, col & 255
        dark_text = (0.299 * r8 + 0.587 * g8 + 0.114 * b8) > 150
        c.drawRRect(rrect(bx + 26, by - 25, nw, 48, 24), fill(col))
        c.drawRRect(rrect(bx + 26, by - 25, nw, 48, 24), stroke(INK, 3))
        draw_text(c, nm, bx + 26 + 18, by + 10, "bold", nfs, INK if dark_text else rgb("#ffffff"))
    for li, ln in enumerate(lines):
        x = bx + (bw - widths[li]) / 2
        yb = by + 24 + lh * (li + 1) - size * 0.22
        for i in ln:
            w = words[i]
            u = up[i]
            ww = text_width(u, "cap", size)
            active = w["s"] - 0.03 <= t <= w["e"] + 0.06
            spoken = t >= w["s"] - 0.03
            cc = PREMIUM_ACCENT if active else with_alpha(rgb("#ffffff"), 1.0 if spoken else 0.62)
            k = clamp((t - (w["s"] - 0.03)) / 0.12) if spoken else 0.0
            s2 = 1.0 + 0.08 * math.sin(k * math.pi) if active else 1.0
            c.save()
            c.translate(x + ww / 2, yb - size * 0.32); c.scale(s2, s2); c.translate(-(x + ww / 2), -(yb - size * 0.32))
            draw_text(c, u, x, yb, "cap", size, cc)
            c.restore()
            x += ww + sp
    c.restore()
    c.restore()


def draw_captions_word(c, tl, t):
    """One big word at a time (short-form story style): heavy white caps, thick dark outline, a quick pop on each
    word; numbers and words listed in tl["caption_accent"] turn gold. Bubble lines are not captioned twice."""
    skip = tl.get("bubble_lines", ())
    if any(pr["t0"] <= t <= pr["t1"] and pr["p"].get("nocap") for pr in tl["hud"]):
        return
    accent = set(tl.get("caption_accent", ()))
    for ch in tl["captions"]:
        if ch["line"] in skip or not (ch["t0"] <= t < ch["t1"] + 0.25):
            continue
        cur = None
        for i, w in enumerate(ch["words"]):
            nxt = ch["words"][i + 1]["s"] if i + 1 < len(ch["words"]) else w["e"] + 0.25
            if w["s"] - 0.04 <= t < nxt - 0.04:
                cur = w
                break
        if cur is None:
            continue
        txt = cur["w"].upper()
        size = tl.get("caption_size", 118)
        while text_width(txt, "cap", size) + 2.0 * len(txt) > 900 and size > 60:
            size -= 4
        k = clamp((t - (cur["s"] - 0.04)) / 0.12)
        sc = 0.72 + 0.28 * ease_out_back(k, 2.6)
        bare = "".join(ch_ for ch_ in txt if ch_.isalnum() or ch_ in "$,'-")
        gold = any(ch_.isdigit() for ch_ in bare) or bare.strip(",'") in accent
        col = PREMIUM_ACCENT if gold else rgb("#FFFFFF")
        tw = text_width(txt, "cap", size) + 2.0 * (len(txt) - 1)
        cx = CAP_CX + 40
        c.save()
        c.translate(cx, CAP_Y - size * 0.32)
        c.scale(sc, sc)
        c.rotate(-2.0)
        draw_text(c, txt, -tw / 2, size * 0.32, "cap", size, col, spacing=2.0, outline=PREMIUM_INK,
                  outline_w=size * 0.11, shadow=(with_alpha(rgb("#000000"), 0.6), 0, size * 0.08, 8))
        c.restore()
        return


def draw_captions(c, tl, t):
    if tl.get("caption_style") == "word":
        return draw_captions_word(c, tl, t)
    if tl.get("caption_style") == "premium":
        return draw_captions_premium(c, tl, t)
    if tl.get("caption_style") == "box":
        return draw_captions_box(c, tl, t)
    for ch in tl["captions"]:
        if not (ch["t0"] <= t < ch["t1"]):
            continue
        words = ch["words"]
        size = 74
        sp = 18
        def total(sz):
            return sum(text_width(w["w"], "cap", sz) for w in words) + sp * (len(words) - 1)
        tw = total(size)
        while tw > 880 and size > 48:
            size -= 2
            tw = total(size)
        x = fit_x(CAP_CX, tw) - tw / 2
        exit_a = clamp((ch["t1"] - t) / 0.06)
        for w in words:
            ww = text_width(w["w"], "cap", size)
            if t >= w["s"] - 0.03:
                u = clamp((t - (w["s"] - 0.03)) / 0.10)
                sc = 1.0 + 0.14 * (1 - ease("out", u))
                active = w["s"] - 0.03 <= t <= w["e"] + 0.05
                col = YEL if w["key"] else rgb("#ffffff")
                if active and not w["key"]:
                    col = rgb("#ffffff")
                c.save()
                cx = x + ww / 2
                c.translate(cx, CAP_Y - size * 0.35)
                c.scale(sc, sc)
                c.translate(-cx, -(CAP_Y - size * 0.35))
                draw_text(c, w["w"], x, CAP_Y, "cap", size, with_alpha(col, exit_a),
                          outline=with_alpha(INK, exit_a), outline_w=size * 0.13,
                          shadow=(with_alpha(rgb("#000000"), 0.55 * exit_a), 0, size * 0.09, 3))
                c.restore()
            x += ww + sp
        break


SPEAKER_COLORS = {"jonasson": "#02529C", "police": "#02529C", "sturges": "#C8102E", "officer": "#C8102E",
                  "shepherd": "#012169", "gerlach": "#DD0000"}


def draw_speaker(c, tl, t):
    skip = tl.get("bubble_lines", ())
    for s in tl["speakers"]:
        if s["line"] in skip:
            continue
        if s["t0"] <= t <= s["t1"]:
            a_in, a_out = _inout(t, s["t0"], s["t1"], 0.2, 0.15)
            a = min(a_in, a_out)
            name = s["name"].upper()
            role = s["role"]
            fs1, fs2 = 34, 28
            w1 = text_width(name, "bold", fs1)
            w2 = text_width(role, "semi", fs2)
            wbox = w1 + w2 + 74
            cx = fit_x(CAP_CX, wbox)
            x0 = cx - wbox / 2
            y0 = CAP_Y + 44 + (1 - ease("out", a_in)) * 30
            c.save()
            c.saveLayerAlpha(None, int(255 * a))
            c.drawRRect(rrect(x0, y0, wbox, 58, 29), fill(with_alpha(rgb("#0e1422"), 0.88)))
            acc = rgb("#FFD45A") if tl.get("caption_style") == "premium" else rgb(SPEAKER_COLORS.get(s["speaker"], "#e3b341"))
            c.drawRRect(rrect(x0, y0, wbox, 58, 29), stroke(rgb("#e3b341"), 3))
            c.drawCircle(x0 + 29, y0 + 29, 11, fill(acc))
            c.drawCircle(x0 + 29, y0 + 29, 11, stroke(rgb("#ffffff"), 2.5))
            draw_text(c, name, x0 + 52, y0 + 41, "bold", fs1, rgb("#ffffff"))
            draw_text(c, role, x0 + 62 + w1, y0 + 40, "semi", fs2, rgb("#ffd98a"))
            c.restore()
            c.restore()


# ------------------------------------------------------------------ props
def draw_hud_prop(c, pr, t, tl):
    k = pr["kind"]
    fn = HUD_PROPS.get(k)
    if fn is None:
        raise KeyError(f"unknown HUD prop {k}")
    fn(c, pr, t, pr["p"])


def chip(c, pr, t, p):
    a_in, a_out = _inout(t, pr["t0"], pr["t1"], instant=pr["instant"])
    if a_out <= 0:
        return
    text = p["text"]
    size = p.get("size", 42)
    tw = text_width(text, "bold", size)
    icon = p.get("icon")
    pad = 30
    iw = size * 1.05 if icon else 0
    w = tw + pad * 2 + iw
    h = size * 1.55
    cx = fit_x(p.get("x", 540), w)
    y = p.get("y", 260)
    sc = ease_out_back(a_in, 2.0)
    c.save()
    c.translate(cx, y)
    c.scale(sc, sc)
    c.saveLayerAlpha(None, int(255 * a_out))
    x0 = -w / 2
    sh = fill(with_alpha(rgb("#000000"), 0.35)); blur(sh, 8)
    c.drawRRect(rrect(x0 + 4, -h / 2 + 8, w, h, h / 2), sh)
    bg = rgb(p.get("bg", "#111827"))
    c.drawRRect(rrect(x0, -h / 2, w, h, h / 2), fill(with_alpha(bg, 0.92)))
    acc = rgb(p.get("color", "#e3b341"))
    c.drawRRect(rrect(x0, -h / 2, w, h, h / 2), stroke(acc, 4))
    tx = x0 + pad
    if icon:
        draw_icon(c, icon, tx + iw * 0.4, 0, size * 0.42, acc, t)
        tx += iw
    draw_text(c, text, tx, size * 0.36, "bold", size, rgb(p.get("fg", "#ffffff")))
    c.restore()
    c.restore()


def draw_icon(c, icon, x, y, r, col, t):
    if icon == "clock":
        c.drawCircle(x, y, r, stroke(col, r * 0.22))
        c.drawLine(x, y, x, y - r * 0.6, stroke(col, r * 0.2))
        a = t * 2.0
        c.drawLine(x, y, x + math.cos(a) * r * 0.7, y + math.sin(a) * r * 0.7, stroke(col, r * 0.16))
    elif icon == "pin":
        p = skia.Path()
        p.moveTo(x, y + r * 1.1)
        p.cubicTo(x - r * 1.2, y - r * 0.1, x - r * 0.8, y - r * 1.2, x, y - r * 1.2)
        p.cubicTo(x + r * 0.8, y - r * 1.2, x + r * 1.2, y - r * 0.1, x, y + r * 1.1)
        c.drawPath(p, fill(col))
        c.drawCircle(x, y - r * 0.45, r * 0.38, fill(rgb("#111827")))
    elif icon == "cal":
        c.drawRRect(rrect(x - r, y - r * 0.8, r * 2, r * 1.8, r * 0.3), stroke(col, r * 0.2))
        c.drawLine(x - r, y - r * 0.25, x + r, y - r * 0.25, stroke(col, r * 0.2))
        for i in (-0.5, 0.5):
            c.drawLine(x + i * r, y - r * 1.05, x + i * r, y - r * 0.6, stroke(col, r * 0.2))
    elif icon == "ship":
        hull = path_from([(x - r * 1.2, y + r * 0.1), (x + r * 1.2, y + r * 0.1), (x + r * 0.8, y + r * 0.7), (x - r * 0.9, y + r * 0.7)])
        c.drawPath(hull, fill(col))
        c.drawRect(skia.Rect.MakeLTRB(x - r * 0.5, y - r * 0.5, x + r * 0.3, y + r * 0.1), fill(col))
        c.drawRect(skia.Rect.MakeLTRB(x - r * 0.25, y - r * 1.0, x + r * 0.0, y - r * 0.5), fill(col))
    elif icon == "x":
        c.drawLine(x - r * 0.7, y - r * 0.7, x + r * 0.7, y + r * 0.7, stroke(col, r * 0.3))
        c.drawLine(x + r * 0.7, y - r * 0.7, x - r * 0.7, y + r * 0.7, stroke(col, r * 0.3))
    elif icon == "check":
        p = path_from([(x - r * 0.8, y), (x - r * 0.2, y + r * 0.6), (x + r * 0.9, y - r * 0.7)], close=False)
        c.drawPath(p, stroke(col, r * 0.3))
    elif icon == "radio":
        c.drawRRect(rrect(x - r * 0.4, y - r, r * 0.8, r * 1.4, r * 0.4), fill(col))
        for k in (1, 2):
            arc = skia.Path(); arc.addArc(skia.Rect.MakeXYWH(x - r * 0.5 * k - r * 0.2, y - r * 0.5 * k - r * 0.4, r * (1 * k + 0.4), r * (1 * k + 0.4)), -60, 120)
            c.drawPath(arc, stroke(col, r * 0.15))
    elif len(icon) == 1:                      # a single letter, e.g. poll options "A" / "B"
        draw_text(c, icon, x, y + r * 0.62, "cap", r * 1.75, col, "center")
    else:
        c.drawCircle(x, y, r * 0.6, fill(col))


def stamp(c, pr, t, p):
    u = t - pr["t0"]
    a_out = clamp((pr["t1"] - t) / 0.25)
    if a_out <= 0:
        return
    text = p["text"]
    size = p.get("size", 104)
    col = rgb(p.get("color", "#d7263d"))
    rot = p.get("rot", -8)
    tw = text_width(text, "cond", size) + size * 0.25 * (len(text) - 1) * 0.0
    w, h = tw + size * 0.7, size * 1.35
    cx = fit_x(p.get("x", 540), w * 1.05)
    y = p.get("y", 700)
    if pr["instant"]:
        sc = 1.0
    elif u < 0.13:
        sc = lerp(2.7, 0.94, ease("inq", u / 0.13))
    else:
        sc = lerp(0.94, 1.0, clamp((u - 0.13) / 0.12))
    a_in = 1.0 if pr["instant"] else clamp(u / 0.06)
    c.save()
    c.translate(cx, y)
    c.rotate(rot)
    c.scale(sc, sc)
    c.saveLayerAlpha(None, int(255 * a_in * a_out * p.get("alpha", 0.96)))
    c.saveLayer(None, None)
    c.drawRRect(rrect(-w / 2, -h / 2, w, h, 14), stroke(col, size * 0.09))
    c.drawRRect(rrect(-w / 2 + size * 0.14, -h / 2 + size * 0.14, w - size * 0.28, h - size * 0.28, 8), stroke(col, size * 0.03))
    draw_text(c, text, 0, size * 0.36, "cond", size, col, "center")
    # distress speckles
    er = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, 255))
    er.setBlendMode(skia.BlendMode.kDstOut)
    for i in range(70):
        sx = (hash01(text, i, "x") - 0.5) * w
        sy = (hash01(text, i, "y") - 0.5) * h
        rr = size * (0.012 + 0.03 * hash01(text, i, "r"))
        c.drawCircle(sx, sy, rr, er)
    c.restore()
    c.restore()
    c.restore()


def fmt_num(v):
    return f"{int(round(v)):,}"


def counter(c, pr, t, p):
    a_in, a_out = _inout(t, pr["t0"], pr["t1"], instant=pr["instant"])
    if a_out <= 0:
        return
    dur = p.get("count", 1.1)
    u = clamp((t - pr["t0"] - 0.15) / dur)
    v = lerp(p.get("frm", 0), p["to"], ease("out", u))
    txt = p.get("prefix", "") + fmt_num(v) + p.get("suffix", "")
    size = p.get("size", 120)
    label = p.get("label", "")
    x, y = p.get("x", 540), p.get("y", 520)
    tw = max(text_width(fmt_num(p["to"]) + p.get("suffix", ""), "comic", size), text_width(label, "bold", size * 0.32))
    x = fit_x(x, tw + 40)
    sc = ease_out_back(a_in, 1.8)
    done_pop = 1 + 0.12 * math.sin(clamp((t - pr["t0"] - 0.15 - dur) / 0.25) * math.pi) if u >= 1 else 1
    c.save(); c.translate(x, y); c.scale(sc * done_pop, sc * done_pop)
    c.saveLayerAlpha(None, int(255 * a_out))
    col = rgb(p.get("color", "#ffd23f"))
    draw_text(c, txt, 0, 0, "comic", size, col, "center", outline=INK, outline_w=size * 0.07,
              shadow=(with_alpha(rgb("#000000"), 0.5), 0, size * 0.06, 4))
    if label:
        lw = text_width(label, "bold", size * 0.30)
        c.drawRRect(rrect(-lw / 2 - 18, size * 0.16, lw + 36, size * 0.46, size * 0.23), fill(with_alpha(rgb("#111827"), 0.9)))
        draw_text(c, label, 0, size * 0.50, "bold", size * 0.30, rgb("#ffffff"), "center")
    c.restore(); c.restore()


def burst(c, pr, t, p):
    u = t - pr["t0"]
    a_out = clamp((pr["t1"] - t) / 0.18)
    if a_out <= 0:
        return
    text = p["text"]
    size = p.get("size", 86)
    x, y = p.get("x", 540), p.get("y", 700)
    rot = p.get("rot", -6)
    tw = text_width(text, "comic", size)
    r_out = max(tw * 0.68, size * 1.3)
    x = fit_x(x, r_out * 2.0)
    sc = 1.0 if pr["instant"] else ease_out_back(clamp(u / 0.22), 2.6)
    wob = 1 + 0.03 * math.sin(u * 22)
    c.save(); c.translate(x, y); c.rotate(rot + 2 * math.sin(u * 9)); c.scale(sc * wob, sc * wob)
    c.saveLayerAlpha(None, int(255 * a_out))
    col = rgb(p.get("color", "#ffd23f"))
    bp = burst_path(0, 0, r_out, r_out * 0.72, n=p.get("n", 13), seed=text, rot=0.2)
    sh = fill(with_alpha(rgb("#000000"), 0.4)); blur(sh, 6)
    c.save(); c.translate(8, 10); c.drawPath(bp, sh); c.restore()
    c.drawPath(bp, fill(col))
    c.drawPath(bp, stroke(INK, 7))
    draw_text(c, text, 0, size * 0.36, "comic", size, rgb(p.get("fg", "#d7263d")), "center", outline=rgb("#ffffff"), outline_w=size * 0.06)
    c.restore(); c.restore()


def focus(c, pr, t, p):
    a_in, a_out = _inout(t, pr["t0"], pr["t1"], 0.12, 0.2, pr["instant"])
    a = min(a_in, a_out) * p.get("alpha", 0.55)
    if a <= 0:
        return
    cx, cy = p.get("cx", 540), p.get("cy", 900)
    r0 = p.get("r0", 380)
    fr = int(t * 24)
    paint = fill(with_alpha(rgb(p.get("color", "#ffffff")), a))
    for i in range(64):
        ang = (i + hash01(fr, i) * 0.8) / 64 * math.tau
        w = 0.008 + 0.018 * hash01(fr, i, "w")
        rr = r0 * (0.9 + 0.35 * hash01(fr, i, "r"))
        far = 2400
        pts = [(cx + math.cos(ang - w) * far, cy + math.sin(ang - w) * far),
               (cx + math.cos(ang) * rr, cy + math.sin(ang) * rr),
               (cx + math.cos(ang + w) * far, cy + math.sin(ang + w) * far)]
        c.drawPath(path_from(pts), paint)


def title(c, pr, t, p):
    a_in, a_out = _inout(t, pr["t0"], pr["t1"], 0.35, 0.25, pr["instant"])
    if a_out <= 0:
        return
    lines = p["text"].split("\n")
    size = p.get("size", 92)
    y = p.get("y", 330)
    gap = size * 1.08
    for i, ln in enumerate(lines):
        u = 1.0 if pr["instant"] else clamp((t - pr["t0"] - i * 0.1) / 0.3)
        sc = ease_out_back(u, 2.0)
        font = p.get("font", "comic")
        tw = text_width(ln, font, size)
        s2 = min(1.0, 880 / max(tw, 1))
        cx = fit_x(p.get("x", 540), tw * s2)
        c.save(); c.translate(cx, y + i * gap); c.scale(sc * s2, sc * s2)
        c.saveLayerAlpha(None, int(255 * a_out))
        col = rgb(p.get("colors", ["#ffffff", "#ffd23f", "#ffffff"])[i % 3] if isinstance(p.get("colors"), list) else p.get("color", "#ffffff"))
        if i == p.get("gold_line", 1):
            col = rgb(p.get("gold", "#ffd23f")) if p.get("gold") else YEL
        draw_text(c, ln, 0, 0, font, size, col, "center", outline=INK, outline_w=size * p.get("outline", 0.085),
                  shadow=(with_alpha(rgb("#000000"), 0.6), 0, size * 0.08, 5))
        c.restore(); c.restore()


def nameplate(c, pr, t, p):
    a_in, a_out = _inout(t, pr["t0"], pr["t1"], 0.3, 0.2, pr["instant"])
    if a_out <= 0:
        return
    name, role = p["name"].upper(), p["role"]
    fs1, fs2 = p.get("size", 44), p.get("size", 44) * 0.68
    w = max(text_width(name, "bold", fs1), text_width(role, "semi", fs2)) + 70
    h = fs1 * 2.25
    x = p.get("x", 540); y = p.get("y", 300)
    x = fit_x(x, w)
    slide = (1 - ease("out", a_in)) * 60 * (p.get("from", 1))
    c.save(); c.translate(x - w / 2 + slide, y)
    c.saveLayerAlpha(None, int(255 * a_out * clamp(a_in * 2)))
    sh = fill(with_alpha(rgb("#000000"), 0.35)); blur(sh, 8)
    c.drawRRect(rrect(5, 8, w, h, 16), sh)
    c.drawRRect(rrect(0, 0, w, h, 16), fill(with_alpha(rgb("#0e1422"), 0.92)))
    acc = rgb(p.get("color", "#e3b341"))
    c.drawRRect(rrect(0, 0, 12, h, 6), fill(acc))
    c.drawRRect(rrect(0, 0, w, h, 16), stroke(rgb("#e3b341"), 3))
    draw_text(c, name, 34, fs1 * 1.05, "bold", fs1, rgb("#ffffff"))
    draw_text(c, role, 34, fs1 * 1.05 + fs2 * 1.25, "semi", fs2, rgb("#ffd98a"))
    c.restore(); c.restore()


def poll(c, pr, t, p):
    a_in, a_out = _inout(t, pr["t0"], pr["t1"], 0.35, 0.3, pr["instant"])
    if a_out <= 0:
        return
    w, h = 820, 560
    x0 = 500 - w / 2
    y0 = p.get("y", 470)
    sc = ease_out_back(a_in, 1.6)
    c.save(); c.translate(500, y0 + h / 2); c.scale(sc, sc); c.translate(-500, -(y0 + h / 2))
    c.saveLayerAlpha(None, int(255 * a_out))
    sh = fill(with_alpha(rgb("#000000"), 0.45)); blur(sh, 18)
    c.drawRRect(rrect(x0 + 8, y0 + 16, w, h, 40), sh)
    c.drawRRect(rrect(x0, y0, w, h, 40), fill(rgb("#fffaf0")))
    c.drawRRect(rrect(x0, y0, w, h, 40), stroke(rgb("#e3b341"), 8))
    draw_text(c, p.get("kicker", "YOUR CALL"), 500, y0 + 74, "bold", 34, rgb("#b07d12"), "center", spacing=4)
    qlines = p["q"].split("\n")
    for i, ln in enumerate(qlines):
        draw_text(c, ln, 500, y0 + 150 + i * 66, "cap", 56, INK, "center")
    opts = [(p.get("a", "YES"), p.get("a_color", "#2e9e5b"), p.get("a_icon", "check")),
            (p.get("b", "NO"), p.get("b_color", "#d7263d"), p.get("b_icon", "x"))]
    for i, (txt, colh, ic) in enumerate(opts):
        oy = y0 + 150 + len(qlines) * 66 + 20 + i * 108
        u = clamp((t - pr["t0"] - 0.35 - i * 0.15) / 0.3)
        ox = x0 + 60 + (1 - ease("out", u)) * 80
        c.save(); c.saveLayerAlpha(None, int(255 * u))
        c.drawRRect(rrect(ox, oy, w - 120, 86, 43), fill(rgb(colh)))
        c.drawCircle(ox + 43, oy + 43, 30, fill(rgb("#ffffff")))
        draw_icon(c, ic, ox + 43, oy + 43, 18, rgb(colh), t)
        draw_text(c, txt, ox + 96, oy + 58, "cap", 44, rgb("#ffffff"))
        c.restore(); c.restore()
    c.restore(); c.restore()


def flagcard(c, pr, t, p):
    """A gold ball portrait in a circular frame (versus / intro)."""
    from .draw import load_image, draw_image_rect, ROOT
    a_in, a_out = _inout(t, pr["t0"], pr["t1"], 0.3, 0.2, pr["instant"])
    if a_out <= 0:
        return
    r = p.get("r", 120)
    x, y = p.get("x", 540), p.get("y", 500)
    sc = ease_out_back(a_in, 2)
    c.save(); c.translate(x, y); c.scale(sc, sc)
    c.saveLayerAlpha(None, int(255 * a_out))
    img = load_image(ROOT / "assets/gold" / f"{p['ball']}.png")
    draw_image_rect(c, img, skia.Rect.MakeLTRB(-r, -r, r, r))
    if p.get("label"):
        draw_text(c, p["label"], 0, r + 56, "cap", 44, rgb("#ffffff"), "center", outline=INK, outline_w=6)
    c.restore(); c.restore()


HUD_PROPS = dict(chip=chip, stamp=stamp, counter=counter, burst=burst, focus=focus, title=title,
                 nameplate=nameplate, poll=poll, flagcard=flagcard)
