"""Custom Pig War cover: hook frame with the speech bubble kept, captions removed, title added.
Run from kw/: python src/cover_pig.py [t] [out.png]"""
import sys
sys.path.insert(0, ".")
import skia
from src.stage import Stage, load_timeline
from src import hud

T = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
OUT = sys.argv[2] if len(sys.argv) > 2 else "out/The_Pig_War_1859_cover.png"
tl = load_timeline("pig")
st = Stage(tl, 2.0)
st._bw = {}
for ch in tl["captions"]:
    st._bw.setdefault(ch["line"], []).extend(ch["words"])
tl["captions"] = []
st.render(T)
c = st.surface.getCanvas()
c.save(); c.scale(2.0, 2.0)
pr = dict(t0=T - 5, t1=T + 5, instant=True)
hud.title(c, pr, T, dict(text="THE PIG WAR", y=1365, size=150, font="cap", color="#ffffff"))
hud.title(c, pr, T, dict(text="ONE PIG. TWO EMPIRES.", y=1488, size=72, font="cap", color="#ffd23f", gold_line=0,
                         gold="#ffd23f"))
c.restore()
st.surface.makeImageSnapshot().save(OUT, skia.kPNG)
print("wrote", OUT)
