"""QA stills + contact sheets.

python -m src.qa fork stills 0 1.5 3.2 ...      -> build/qa/still_<t>.png
python -m src.qa fork sheets [scale]            -> build/qa/sheet_XX.png (frame 0, every line start, camera moves, gags)
"""
import sys, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from .stage import Stage, load_timeline
from .draw import ROOT

OUT = ROOT / "build/qa"


def key_times(tl):
    ts = {0.0}
    for c in tl["cues"]:
        ts.add(round(c["start"] + 0.25, 2))
        ts.add(round((c["start"] + c["end"]) / 2, 2))
    for sh in tl["shots"]:
        ts.add(round(sh["t0"] + sh["tdur"] + 0.05, 2))
        for k in sh["cams"]:
            if k["dur"] > 0:
                ts.add(round(k["t"] + k["dur"] + 0.02, 2))
    for pr in tl["hud"]:
        if pr["kind"] in ("stamp", "burst", "counter", "title", "poll"):
            ts.add(round(pr["t0"] + 0.4, 2))
    return sorted(t for t in ts if t < tl["total"])


def sheets(tl, scale, times, tag="sheet"):
    st = Stage(tl, scale)
    OUT.mkdir(parents=True, exist_ok=True)
    imgs = []
    t0 = time.time()
    for t in times:
        p = OUT / f"_tmp_{t:07.2f}.png"
        st.save_png(t, p)
        imgs.append((t, Image.open(p).convert("RGB")))
    w, h = imgs[0][1].size
    font = ImageFont.truetype(str(ROOT / "fonts/Montserrat-800.ttf"), max(14, int(w / 14)))
    paths = []
    for si in range(0, len(imgs), 8):
        chunk = imgs[si:si + 8]
        sheet = Image.new("RGB", (w * 4 + 50, h * 2 + 30), (30, 30, 30))
        for k, (t, im) in enumerate(chunk):
            x, y = 10 + (k % 4) * (w + 10), 10 + (k // 4) * (h + 10)
            sheet.paste(im, (x, y))
            d = ImageDraw.Draw(sheet)
            d.rectangle([x, y, x + int(w * 0.42), y + int(w / 11)], fill=(0, 0, 0))
            d.text((x + 6, y + 2), f"{t:.2f}s", fill=(255, 255, 0), font=font)
        p = OUT / f"{tag}_{si // 8:02d}.png"
        sheet.save(p)
        paths.append(p)
    for p in OUT.glob("_tmp_*.png"):
        p.unlink()
    print(f"{len(times)} frames in {time.time() - t0:.1f}s -> {len(paths)} sheets")
    return paths


if __name__ == "__main__":
    ep, mode = sys.argv[1], sys.argv[2]
    tl = load_timeline(ep)
    if mode == "stills":
        st = Stage(tl, 0.5)
        OUT.mkdir(parents=True, exist_ok=True)
        for t in map(float, sys.argv[3:]):
            t0 = time.time()
            st.save_png(t, OUT / f"still_{t:07.2f}.png")
            print(f"t={t}: {time.time() - t0:.2f}s")
    elif mode == "sheets":
        scale = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3
        sheets(tl, scale, key_times(tl))
    elif mode == "times":
        scale = float(sys.argv[3])
        sheets(tl, scale, [float(x) for x in sys.argv[4:]], tag="pick")
