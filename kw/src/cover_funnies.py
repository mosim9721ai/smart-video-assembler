"""Custom Hobart's Funnies cover: the frame-0 hook (Hobart saluting, Crab flailing behind), captions removed,
title added in the caption band.
Run from kw/: python src/cover_funnies.py [t] [out.png]"""
import sys
sys.path.insert(0, ".")
import skia
from src.stage import Stage, load_timeline
from src import hud

T = float(sys.argv[1]) if len(sys.argv) > 1 else 0.6
OUT = sys.argv[2] if len(sys.argv) > 2 else "out/Hobarts_Funnies_cover.png"
tl = load_timeline("funnies")
st = Stage(tl, 2.0)
st._bw = {}
for ch in tl["captions"]:
    st._bw.setdefault(ch["line"], []).extend(ch["words"])
tl["captions"] = []
st.render(T)
c = st.surface.getCanvas()
c.save(); c.scale(2.0, 2.0)
pr = dict(t0=T - 5, t1=T + 5, instant=True)
hud.title(c, pr, T, dict(text="HOBART'S FUNNIES", y=1345, size=128, font="cap", color="#ffffff"))
hud.title(c, pr, T, dict(text="THE WEIRDEST TANKS OF D-DAY", y=1462, size=64, font="cap", color="#ffd23f", gold_line=0,
                         gold="#ffd23f"))
c.restore()
st.surface.makeImageSnapshot().save(OUT, skia.kPNG)
print("wrote", OUT)
