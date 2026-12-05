"""Dogger Bank 1904 / Voyage of the Damned: realistic terrain maps (night grades, period warships, searchlights),
argument scenes with strong faces and bodies. Sourcing: research/dogger_facts.md.

Palette: navy #0F1B2D, gold #FFD45A, white. Bubbles: Britain blue, Russia red, Kamchatka orange, Togo white.
Map camera = (lon, lat, width in degrees lon). framed() puts a point at a chosen screen height; SP() gives the lon/lat
under a screen point for a camera, so map actors and ships can be composed in screen space.
The hook (night, North Sea, Britain vs Russia over burning trawlers) is rebuilt at the end for the loop.
"""
import json
import re
from pathlib import Path

from src.dsl import L, Scene, Cam, Actor, Do, M, Sfx, Shake, Fx, Music, Punch
from src.mapbake import merc_y, merc_lat

BPM = 124
BEAT0 = 0.12
CAPTION_STYLE = "premium"
CAPTION_CHUNK = (6, 30)
CAPTION_SIZE = 76
HANDHELD = 1.5
AUTO_PUNCH = True
COVER_T = 1.55

NAVY = "#0F1B2D"
GOLD = "#FFD45A"
WHITE = "#FFFFFF"
RED = "#D7263D"
UK_C = "#3B7BE0"
RU_C = "#E04848"
KAM_C = "#FF8A3D"
JP_C = "#F2F2F2"

UK_HAT = ("tophat", dict(color="#1a1a1e", band="#2b2b33"))
RU_CAP = ("peaked", dict(crown="#f2f0e8", band="#16161a", badge="#e3892b", cockade=True))
ADMIRAL = ("peaked", dict(crown="#f2f0e8", band="#16161a", badge="#e3892b", cockade=True, braid=True))
SAILOR = ("sailor", {})
TOGO = ("peaked", dict(crown="#1a1d2e", band="#1a1d2e", badge="#e8c45a", braid=True))
FISH = ("souwester", dict(color="#e9b824"))
BANDAGE = ("bandage", {})

LIBAU = (21.01, 56.51)
HULL = (-0.33, 53.745)
DOGGER = (2.2, 54.75)
NOSY_BE = (48.27, -13.33)
PORT_ARTHUR = (121.25, 38.81)
TSUSHIMA = (129.6, 34.2)

ROUTE1 = [(21.0, 56.5), (16.5, 55.6), (12.5, 56.0), (10.9, 57.6), (7.5, 57.2), (4.0, 55.8), (2.2, 54.75), (1.8, 52.5),
          (1.4, 51.0), (-2.5, 49.8), (-6.0, 48.2), (-8.5, 45.5), (-9.3, 42.2), (-9.8, 38.0), (-6.4, 35.6), (-13.5, 28.0),
          (-17.8, 14.7), (-11.0, 6.0), (5.0, 1.0), (9.2, -1.0), (11.5, -10.0), (12.5, -16.5), (14.0, -24.0),
          (15.1, -26.6), (17.5, -33.0), (19.5, -35.6), (26.0, -35.5), (35.0, -31.0), (43.0, -27.5), (48.0, -24.5),
          (50.6, -18.0), (49.9, -16.9), (50.4, -12.5), (49.3, -11.9), (48.27, -13.33)]
ROUTE2 = [(48.27, -13.33), (55, -6), (70, 0), (85, 4), (95, 6), (98.5, 4), (101.5, 2.5), (104, 1.3), (106, 5), (109.2, 11.9)]
ROUTE3 = [(109.2, 11.9), (112, 15), (118, 19.5), (122.5, 24), (125.5, 28.5), (128, 32.5), (129.6, 34.2)]
ROUTE_ALL = ROUTE1 + ROUTE2[1:] + ROUTE3[1:]
AFRICA_LEG = ROUTE1[13:]
TITLE_LEG = ROUTE1[27:] + ROUTE2[1:] + ROUTE3[1:]
WORLD_CAM = (75.0, float(merc_lat(28.0)), 112)

# ------------------------------------------------------------------ word times (for in-overlay offsets)
_R = Path(__file__).resolve().parents[1]
_CUES = {c["id"]: c for c in json.loads((_R / "audio/cues_dogger.json").read_text())["cues"]}


def WT(line, word, nth=1, end=False):
    """Absolute time of a spoken word."""
    ws = json.loads((_R / f"audio/lines/dogger_{line}.words.json").read_text())["words"]
    k = 0
    for w in ws:
        if re.sub(r"[^\w'\-]", "", w["w"]).lower() == word.lower():
            k += 1
            if k == nth:
                return _CUES[line]["start"] + (w["e"] if end else w["s"])
    raise KeyError(f"{word} not in {line}")


def A(t):
    return f"abs:{t:.3f}"


# ------------------------------------------------------------------ helpers
def framed(lon, lat, z, y=760):
    """Camera (lon, lat_c, z) that puts (lon, lat) at screen height y."""
    s = 1080.0 / z
    yc = float(merc_y(lat)) + (y - 960) / s
    return (lon, float(merc_lat(yc)), z)


def SP(cam, sx, sy):
    """lon/lat under screen point (sx, sy) for camera cam."""
    s = 1080.0 / cam[2]
    lon = cam[0] + (sx - 540) / s
    lat = float(merc_lat(float(merc_y(cam[1])) - (sy - 960) / s))
    return (round(lon, 4), round(lat, 4))


def S(text, at, dur=0.9, y=520, size=130, gold=False, **kw):
    return M("slam", at=at, dur=dur, text=text, y=y, size=size, font="cap", rot=kw.pop("rot", -2),
             bg=GOLD if gold else NAVY, color=NAVY if gold else WHITE, spark=GOLD, nocap=kw.pop("nocap", False), **kw)


def CNT(at, to, frm=0, label="", dur=1.3, y=420, size=190, count=0.7, **kw):
    return M("bigcount", at=at, dur=dur, to=to, frm=frm, label=label, y=y, size=size, count=count, font="cap",
             color=GOLD, label_bg=NAVY, **kw)


def CHIP(text, at, dur=1.8, y=230, icon="cal", **kw):
    kw.setdefault("color", GOLD)
    kw.setdefault("bg", NAVY)
    return M("chip", at=at, dur=dur, text=text, icon=icon, y=y, **kw)


def BALL(name, ball, ll, size, at=0.0, **kw):
    kw.setdefault("enter", "pop")
    return Actor(name, ball, ll[0], ll[1], size, at=at, **kw)


def STAT(at, dur, pos, frm, kind="predread", flag="russia_navy", size=1.4, zref=None, **kw):
    """A ship standing at pos, bow pointing away from frm."""
    return M("fleet", cam=True, at=at, dur=dur, pts=[frm, pos], n=1, kinds=[kind], flag=flag, size=size, static=True,
             u0=1.0, zref=zref, **kw)


def SHIP(at, dur, pts, travel, kind="predread", flag="russia_navy", size=1.4, zref=None, ease="out", **kw):
    """A single ship sailing pts over `travel` seconds, then stopping at the last point."""
    return M("fleet", cam=True, at=at, dur=dur, pts=pts, n=1, kinds=[kind], flag=flag, size=size, travel=travel,
             ease=ease, zref=zref, **kw)


def FLEET(at, dur, pts, n, travel, kinds=("predread",), flag="russia_navy", size=1.2, zref=None, spacing=90, **kw):
    return M("fleet", cam=True, at=at, dur=dur, pts=pts, n=n, kinds=list(kinds), flag=flag, size=size, travel=travel,
             spacing=spacing, zref=zref, **kw)


def NE(p, d=0.3):
    """A point north-east of p (ships heading south-west came from here)."""
    return (p[0] + d, p[1] + d * 0.5)


def lerp_pts(a, b, n):
    return [(a[0] + (b[0] - a[0]) * i / (n - 1), a[1] + (b[1] - a[1]) * i / (n - 1)) for i in range(n)]


# ------------------------------------------------------------------ hook composition (also rebuilt for the loop)
CH0 = framed(1.7, 54.75, 6.0, 640)
UK0 = SP(CH0, 240, 1440)          # map actors stand on their point: ball centre = point - size/2
RU0 = SP(CH0, 850, 1262)
TRW0 = [SP(CH0, *p) for p in [(415, 470), (515, 565), (355, 590), (615, 440), (470, 690)]]
TRW0_FROM = [(-0.25, 0.08), (0.2, 0.12), (-0.2, -0.1), (0.25, -0.05), (0.1, 0.22)]
BSH0 = [SP(CH0, *p) for p in [(705, 585), (835, 462), (965, 340)]]


def hook_set(at, dur, zref=6.0, fire_rate=3.2, lights=True):
    """Burning trawlers, battleships with searchlights, gunfire, night grade."""
    out = [M("night", cam=True, at=at, dur=dur, a=0.78, moon=(930, 300), z=-5, tin=0.3, tout=0.6)]
    for i, (p, d) in enumerate(zip(TRW0, TRW0_FROM)):
        out.append(STAT(at, dur, p, (p[0] + d[0], p[1] + d[1]), kind="trawler", flag="uk", size=1.7, zref=zref,
                        lamp=1.0, fire={0: -1.0} if i == 1 else {}))
    for p in BSH0:
        out.append(STAT(at, dur, p, NE(p), size=2.1, zref=zref, lamp=0.8))
    if lights:
        out.append(M("searchlight", cam=True, at=at, dur=dur, srcs=BSH0, a0=150, a1=215, speed=0.9, length=620, on=-1.0,
                     width=8, zref=zref))
    out.append(M("gunfire", cam=True, at=at, dur=dur, srcs=BSH0, dsts=TRW0, rate=fire_rate, hit=0.35, spread=40,
                 zref=zref))
    return out


# ------------------------------------------------------------------ Dogger Bank night composition (e3-e6)
CE3 = framed(2.3, 54.8, 2.8, 900)
TRW3 = [SP(CE3, *p) for p in [(330, 990), (440, 1075), (296, 1150), (548, 1000), (420, 1196), (585, 1118)]]
TRW3_FROM = [(-0.08, 0.03), (0.07, 0.05), (-0.06, -0.04), (0.08, -0.02), (0.03, 0.08), (-0.05, 0.06)]
BS3 = [SP(CE3, *p) for p in [(690, 800), (790, 700), (890, 600), (990, 500)]]
AURORA = SP(CE3, 975, 860)
CRANE = TRW3[1]


def trawlers3(at, dur, crane_fire=None, crane_sink=None, skip_crane=False):
    out = []
    for i, (p, d) in enumerate(zip(TRW3, TRW3_FROM)):
        if i == 1 and skip_crane:
            continue
        kw = {}
        if i == 1 and crane_fire is not None:
            kw["fire"] = {0: crane_fire}
        if i == 1 and crane_sink is not None:
            kw["sink"] = {0: crane_sink}
        out.append(STAT(at, dur, p, (p[0] + d[0], p[1] + d[1]), kind="trawler", flag="uk", size=1.3, zref=2.8,
                        lamp=1.0, **kw))
    return out


TIMELINE = [
    # ===================================================================== HOOK: the argument, frame 0
    L("h1",
      Scene("map", at="abs:0", cam=CH0),
      Cam(*framed(1.62, 54.72, 5.7, 640), at="abs:0.04", dur=2.3, ease="out"),
      Music("build", at="abs:0"),
      *hook_set("abs:0", 6.9),
      CHIP("1904 · DOGGER BANK", "abs:0", dur=6.1, y=230, icon="cal"),
      Sfx("cannon", at="abs:0.02", gain=0.55), Sfx("waves", at="abs:0", gain=0.3, dur=6.0),
      Sfx("fire", at="abs:0", gain=0.25, dur=6.0),
      BALL("uk0", "uk", UK0, 290, at="abs:0", enter=None, hat=UK_HAT, voice="uk", expr="furious", pose="accuse",
           bubble=True, bubble_color=UK_C, bubble_name="BRITAIN", zref=6.0),
      BALL("ru0", "russia", RU0, 270, at="abs:0", enter=None, hat=RU_CAP, voice="russia", expr="nervous", facing=-1,
           bubble=True, bubble_color=RU_C, bubble_name="RUSSIA", zref=6.0),
      Do("uk0", "look", at="abs:0", target="ru0"), Do("ru0", "look", at="abs:0", target="uk0"),
      Do("uk0", "slam", at="boats-0.26"),
      Shake(11, at="boats+0.16", dur=0.32), Sfx("slam", at="boats+0.16", gain=0.6), Sfx("cannon", at="fishing", gain=0.4),
      Do("ru0", "recoil", at="boats+0.16", a=12), Do("ru0", "expr", at="boats+0.16", e="scared", dur=0.5, back="nervous"),
      ),
    L("h2",
      Cam(*framed(1.82, 54.75, 5.6, 645), at=-0.12, dur=0.45, ease="io"),
      Cam(*framed(1.86, 54.75, 5.5, 645), at=0.4, dur=1.6, ease="lin"),
      Do("ru0", "expr", at=-0.05, e="defiant"), Do("ru0", "pose", at=-0.05, p="arms_wide"),
      Do("ru0", "pose", at="Japanese", p="accuse"), Do("ru0", "expr", at="torpedo", e="shout"),
      M("phantoms", cam=True, at="Japanese", dur=2.6, pts=TRW0, size=1.6, stagger=0.09, zref=6.0),
      Sfx("glitch", at="Japanese", gain=0.35),
      Do("uk0", "expr", at=0.05, e="disbelief"), Do("uk0", "pose", at=0.05, p="idle"),
      Do("uk0", "take", at="torpedo", e="disbelief"),
      ),
    L("h3",
      Cam(*framed(1.6, 54.74, 5.45, 640), at=-0.08, dur=0.3, ease="out"),
      Cam(*framed(1.58, 54.74, 5.35, 640), at=0.25, dur=1.5, ease="lin"),
      Punch(0.06, at="In"),
      Do("uk0", "expr", at=-0.06, e="disbelief"), Do("uk0", "pose", at=-0.06, p="arms_wide"),
      Do("uk0", "headshake", at="North", n=2.5, dur=0.7),
      Do("uk0", "expr", at="Sea", e="furious"), Do("uk0", "pose", at="Sea", p="accuse"),
      Do("ru0", "expr", at=0.0, e="nervous"), Do("ru0", "pose", at=0.0, p="idle"),
      Do("ru0", "fx", at=0.15, k="sweat", dur=1.7),
      M("label", cam=True, at="North", dur=1.5, lon=SP(CH0, 300, 830)[0], lat=SP(CH0, 300, 830)[1], text="NORTH SEA",
        size=48, style="sea", color="#d8e8ff"),
      ),
    # ===================================================================== Japan is on the other side of the world
    L("h4",
      Cam(*framed(9.0, 52.0, 58, 760), at=-0.15, dur=0.75, ease="io"),
      Do("uk0", "exit", at=-0.12, style="shrink", dur=0.3), Do("ru0", "exit", at=-0.1, style="shrink", dur=0.3),
      Sfx("whoosh", at=-0.15, gain=0.5),
      Cam(*framed(128.5, 38.0, 52, 760), at="other-0.2", dur=1.05, ease="io"),
      Sfx("whoosh_long", at="other-0.2", gain=0.6),
      M("line", cam=True, at="other-0.25", dur=2.2, pts=[DOGGER, (40.0, 60.0), (95.0, 54.0), (136.0, 37.5)], color=GOLD,
        width=6, draw=1.15, dash=True, curve=0.25),
      BALL("jp0", "japan", (138.4, 36.6), 230, at="world-0.4", expr="surprised", zref=52),
      Do("jp0", "fx", at="world-0.25", k="question", dur=1.4), Do("jp0", "pose", at="world", p="shrug"),
      Sfx("boing", at="world-0.4", gain=0.4),
      # title: the whole voyage
      Cam(98.0, float(merc_lat(28.0)), 112, at="This-0.12", dur=1.3, ease="io"),
      Music("epic", at="This-0.1"),
      M("line", cam=True, at="This", dur=2.6, pts=TITLE_LEG, color=RED, width=7, draw=1.6, dash=False),
      FLEET("This", 2.6, TITLE_LEG, 3, 1.6, size=1.1, spacing=40, zref=112, ease="io"),
      M("title", at="Voyage-0.08", dur=2.1, text="VOYAGE OF\nTHE DAMNED", y=300, size=112, font="cap", gold=GOLD),
      ),
    # ===================================================================== 1904: Port Arthur trapped
    L("c1",
      Scene("map", at=-0.15, trans="whip", cam=framed(122.3, 38.4, 8.6, 820)),
      Music("tiptoe", at=-0.15),
      Cam(*framed(122.0, 38.5, 7.2, 820), at=0.0, dur=4.9, ease="io"),
      CHIP("1904 · RUSSO-JAPANESE WAR", "Nineteen-oh-four", dur=2.0),
      M("pin", cam=True, at="Pacific", dur=4.0, lon=PORT_ARTHUR[0], lat=PORT_ARTHUR[1], color=RU_C, label="PORT ARTHUR",
        side="left"),
      *[STAT(-0.15, 5.4, p, (p[0] - 0.2, p[1] + 0.05), size=1.5, zref=7.2)
        for p in [(121.40, 38.70), (121.66, 38.63), (121.48, 38.53), (121.80, 38.76)]],
      *[SHIP(-0.15, 5.4, [a, b], 6.0, kind=k, flag="japan", hull="#5c636b", size=1.45, zref=7.2, ease="lin")
        for a, b, k in [((120.55, 38.45), (120.75, 38.22), "cruiser"), ((121.0, 37.98), (121.3, 37.9), "predread"),
                        ((121.75, 37.86), (122.05, 37.9), "predread"), ((122.35, 38.02), (122.55, 38.25), "cruiser"),
                        ((122.68, 38.5), (122.75, 38.78), "predread")]],
      M("ring", cam=True, at="trapped", dur=2.6, lon=121.58, lat=38.66, r=230, color=RED),
      BALL("ru1", "russia", SP(framed(122.0, 38.5, 7.2, 820), 600, 545), 220, at="Russia's", hat=RU_CAP,
           expr="worried", zref=7.2),
      Do("ru1", "look", at="Russia's", x=-0.4, y=0.7),
      Do("ru1", "expr", at="trapped", e="scared"), Do("ru1", "pose", at="trapped", p="head_hold"),
      Do("ru1", "tremble", at="trapped", dur=1.0),
      BALL("jp1", "japan", SP(framed(122.0, 38.5, 7.2, 820), 835, 1090), 220, at="Japan-0.12", expr="smug",
           pose="cross", facing=-1, zref=7.2),
      Do("jp1", "look", at="Japan", target="ru1"),
      M("stamp", at="trapped", dur=1.2, text="TRAPPED", color=RED, x=400, y=1130, size=120, rot=-6),
      Shake(6, at="trapped", dur=0.2),
      ),
    # ===================================================================== the Baltic Fleet sails
    L("c2",
      Scene("map", at=-0.12, trans="whip", cam=framed(20.0, 56.6, 12.5, 760)),
      Music("build", at=-0.12),
      Cam(*framed(19.0, 56.4, 11, 760), at=0.0, dur=1.3, ease="out"),
      Cam(*framed(14.5, 56.0, 11.5, 800), at="Fleet", dur=1.6, ease="io"),
      Cam(*framed(9.5, 55.0, 16, 820), at="rescue-0.2", dur=1.2, ease="io"),
      Cam(*framed(2.0, 46.0, 44, 900), at="eighteen-0.1", dur=1.4, ease="io"),
      M("pin", cam=True, at=0.0, dur=2.4, lon=LIBAU[0], lat=LIBAU[1], color=RU_C, label="LIBAU", side="below"),
      CHIP("15 OCTOBER 1904", "sends", dur=2.0),
      BALL("ru2", "russia", (23.4, 56.75), 220, at=-0.05, hat=RU_CAP, expr="determined", pose="point", facing=-1,
           zref=11),
      Do("ru2", "hop", at="rescue"), Do("ru2", "expr", at="rescue", e="proud"),
      M("line", cam=True, at="Baltic", dur=4.4, pts=ROUTE_ALL, color=GOLD, width=6, draw=3.6, dash=True),
      FLEET("Baltic-0.3", 4.6, ROUTE1[:7], 6, 3.4, kinds=("predread", "predread", "cruiser"), size=1.5, zref=11,
            spacing=80, ease="lin", zmax=1.2),
      Sfx("horn_big", at="Baltic", gain=0.45), Sfx("waves", at="Baltic", gain=0.3, dur=3.0),
      CNT("eighteen", 18000, label="MILES", y=400, size=180, count=0.8, dur=1.6),
      Sfx("whoosh_long", at="eighteen-0.1", gain=0.5),
      ),
    # ===================================================================== the admiral's fear
    L("c3",
      Scene("bridge", at=-0.15, trans="zoompunch", cam=(540, 1150, 1.04)),
      Music("tiptoe", at=-0.15),
      Cam(540, 1110, 1.13, at=0.0, dur=6.1, ease="io"),
      Actor("adm", "russia", 520, 1140, 330, at=-0.12, enter="drop", hat=ADMIRAL, expr="suspicious", pose="binoc",
            hold="binoculars"),
      M("nameplate", at="Rozhestvensky", dur=2.6, name="Admiral Rozhestvensky", role="Commander, Baltic Fleet", y=300,
        color=RU_C),
      Do("adm", "look", at="fears", x=0.85, y=0.1),
      Do("adm", "expr", at="fears", e="worried"),
      M("ghostboats", cam=True, at="torpedo", dur=3.2, xs=[130, 330, 760, 960], y=1128, stagger=0.14),
      Sfx("heartbeat", at="torpedo", gain=0.4, dur=2.2), Sfx("sonar_soft", at="torpedo", gain=0.3),
      Do("adm", "expr", at="everywhere", e="panic"), Do("adm", "hold", at="everywhere", prop=None),
      Do("adm", "pose", at="everywhere", p="head_hold"),
      Do("adm", "face", at="everywhere+0.3", dir=-1), Do("adm", "face", at="everywhere+0.7", dir=1),
      S("EVEN IN EUROPE?!", "Even", dur=1.3, y=520, size=116),
      Shake(6, at="Even", dur=0.2),
      ),
    # ===================================================================== 21 October: Kamchatka falls behind
    L("e1",
      Scene("map", at=-0.15, trans="whip", cam=framed(7.4, 57.1, 8.4, 860)),
      Cam(*framed(6.9, 56.95, 7.8, 860), at=0.0, dur=2.6, ease="io"),
      Cam(*framed(8.2, 57.35, 6.6, 900), at="Kamchatka-0.2", dur=1.2, ease="io"),
      Cam(*framed(9.3, 57.75, 3.6, 940), at="radios-0.4", dur=0.8, ease="io"),
      M("night", cam=True, at=-0.15, dur=7.3, a=0.34, moon=False, z=-5),
      CHIP("21 OCTOBER 1904", "October", dur=2.4),
      M("label", cam=True, at="North", dur=1.7, lon=5.2, lat=56.0, text="NORTH SEA", style="sea", color="#d8e8ff",
        size=46),
      FLEET(-0.15, 7.3, [(10.7, 58.05), (8.0, 57.35), (6.5, 56.95), (5.0, 56.35), (3.5, 55.6)], 4, 5.6,
            kinds=("predread", "predread", "cruiser"), size=1.55, zref=8.0, spacing=72, ease="lin", lamp=0.4,
            u0=0.42, u1=1.0),
      SHIP(-0.15, 7.3, [(10.75, 58.12), (9.3, 57.75)], 5.0, kind="cruiser", hull="#6b6258", size=1.4, zref=8.0,
           lamp=0.6),
      M("label", cam=True, at="Kamchatka", dur=3.4, lon=9.3, lat=57.97, text="KAMCHATKA", size=40, color=KAM_C),
      M("ring", cam=True, at="behind", dur=1.4, lon=9.3, lat=57.75, r=130, color=KAM_C),
      M("radio", cam=True, at="radios-0.1", dur=1.5, lon=9.3, lat=57.75, urgent=True, r=320, zref=3.6),
      Sfx("morse", at="Then", gain=0.55, dur=1.6),
      ),
    L("e2",
      Scene("bridge", at=-0.1, trans="zoompunch", cam=(540, 1170, 1.1), funnel="#4a4f57", alarm=(34.3, 37.1)),
      Music("action", at=-0.1),
      Cam(540, 1150, 1.2, at=0.0, dur=2.4, ease="out"),
      Actor("kam", "russia", 450, 1110, 330, at=-0.1, enter="pop", hat=SAILOR, voice="kamchatka", expr="panic",
            pose="telegraph", bubble=True, bubble_color=KAM_C, bubble_name="KAMCHATKA"),
      M("telegraph", cam=True, at=-0.1, dur=2.9, x=790, y=1300, tapping=True),
      M("ghostboats", cam=True, at="attacked", dur=2.3, xs=[110, 300, 820, 1000], y=1128, stagger=0.08),
      Sfx("alarm_bell", at=0.0, gain=0.45, dur=2.3), Sfx("telegraph", at=0.0, gain=0.4, dur=2.0),
      Shake(8, at="attacked", dur=0.3), Shake(5, at="torpedo", dur=0.25),
      Do("kam", "face", at="all", dir=-1), Do("kam", "face", at="sides", dir=1),
      Do("kam", "hop", at="torpedo", h=40),
      ),
    # ===================================================================== the night of 21/22 October
    L("e3",
      Scene("map", at=-0.12, trans="zoompunch", cam=framed(2.5, 54.85, 3.3, 900)),
      Cam(*CE3, at=0.0, dur=3.0, ease="io"),
      Cam(*framed(2.2, 54.78, 2.55, 920), at="Open-0.1", dur=1.5, ease="out"),
      M("night", cam=True, at=-0.12, dur=7.9, a=0.74, moon=(900, 300), z=-5, tin=0.2),
      *trawlers3(-0.12, 7.9, crane_fire=WT("e3", "fire") + 0.25 - (_CUES["e3"]["start"] - 0.12)),
      *[SHIP(-0.12, 7.9, [(p[0] + 0.45, p[1] + 0.22), p], 3.3 + 0.15 * i, size=1.45, zref=2.8, lamp=0.8)
        for i, p in enumerate(BS3)],
      M("phantoms", cam=True, at="small", dur=1.8, pts=TRW3, size=1.15, stagger=0.07, zref=2.8),
      M("searchlight", cam=True, at="Searchlights", dur=7.0, srcs=BS3, a0=150, a1=225, speed=1.2, length=720, width=8,
        lock=TRW3[0], lock_at=0.5, zref=2.8),
      Sfx("searchlight", at="Searchlights", gain=0.7),
      M("gunfire", cam=True, at="fire-0.05", dur=6.6, srcs=BS3, dsts=TRW3, rate=7, hit=0.4, spread=36, zref=2.8),
      S("OPEN FIRE!", "Open", dur=1.0, y=650, size=130, gold=True),
      Sfx("cannon", at="fire", gain=0.8), Sfx("cannon", at="fire+0.3", gain=0.6), Sfx("mg", at="fire+0.1", gain=0.3, dur=1.2),
      Shake(12, at="fire", dur=0.4),
      BALL("adm3", "russia", SP(CE3, 875, 455), 210, at="battleships", hat=ADMIRAL, expr="suspicious", pose="binoc",
           hold="binoculars", facing=-1, zref=2.8),
      Do("adm3", "expr", at="dark", e="scared"),
      Do("adm3", "hold", at="Searchlights", prop=None), Do("adm3", "pose", at="Searchlights", p="point"),
      Do("adm3", "expr", at="Searchlights", e="determined"),
      Do("adm3", "expr", at="Open", e="shout"), Do("adm3", "pose", at="Open", p="accuse"),
      ),
    L("e4",
      Cam(*framed(SP(CE3, 440, 1080)[0], SP(CE3, 440, 1080)[1], 1.75, 1000), at=-0.15, dur=0.8, ease="io"),
      Cam(*framed(0.9, 54.25, 4.8, 900), at="from-0.05", dur=0.55, ease="io"),
      *[BALL(f"fm{i}", "uk", (TRW3[k][0], TRW3[k][1] + 0.025), 92, at=-0.1 + 0.08 * i, hat=FISH, expr=e, zref=2.8)
        for i, (k, e) in enumerate([(0, "scared"), (3, "panic"), (4, "shock")])],
      Do("fm0", "tremble", at=0.2, dur=1.6), Do("fm1", "pose", at=0.0, p="hands_up"), Do("fm2", "pose", at=0.1, p="head_hold"),
      M("label", cam=True, at="British", dur=1.3, lon=SP(CE3, 440, 870)[0], lat=SP(CE3, 440, 870)[1],
        text="BRITISH TRAWLERS", size=40, color=GOLD),
      M("line", cam=True, at="from", dur=1.2, pts=[CRANE, HULL], color=GOLD, width=5, draw=0.45, dash=True),
      M("pin", cam=True, at="Hull", dur=1.0, lon=HULL[0], lat=HULL[1], color=UK_C, label="HULL", side="left"),
      ),
    # ===================================================================== the dead
    L("e5",
      Scene("map", at=-0.12, trans="zoompunch", cam=framed(CRANE[0], CRANE[1], 1.15, 880)),
      Music("somber", at=-0.12),
      Fx("serious", at="Crane", dur=4.6),
      Cam(*framed(CRANE[0], CRANE[1], 0.95, 900), at=0.0, dur=4.9, ease="io"),
      M("searchlight", cam=True, at=-0.12, dur=5.0, srcs=BS3[:2], a0=170, a1=200, speed=0.3, length=1500, width=6,
        lock=CRANE, lock_at=-1.0, on=-1.0, zref=2.8, zmax=1.0),
      M("night", cam=True, at=-0.12, dur=9.2, a=0.74, moon=(900, 300), z=-5, tin=0.01),
      *trawlers3(-0.12, 9.2, skip_crane=True),
      STAT(-0.12, 9.2, CRANE, (CRANE[0] + TRW3_FROM[1][0], CRANE[1] + TRW3_FROM[1][1]), kind="trawler", flag="uk",
           size=1.6, zref=2.8, lamp=1.0, fire={0: -1.0}, sink={0: WT("e5", "sank") - (_CUES["e5"]["start"] - 0.12)},
           labels={0: "CRANE"}, label_size=36, color=WHITE),
      *[STAT(-0.12, 9.2, p, NE(p, 0.45), size=1.45, zref=2.8, lamp=0.8) for p in BS3],
      STAT(-0.12, 9.2, AURORA, NE(AURORA, 0.45), kind="cruiser", size=1.3, zref=2.8, lamp=0.6),
      Sfx("splash_big", at="sank", gain=0.4), Sfx("heartbeat", at="killed", gain=0.3, dur=2.2),
      CHIP("2 FISHERMEN KILLED", "Two", dur=2.0, icon=None, color=WHITE, y=300),
      CHIP("A THIRD DIED IN 1905", "third", dur=1.9, icon=None, color=WHITE, y=300),
      ),
    L("e6",
      Fx("serious", at="sailor-0.2", dur=2.4),
      Cam(*framed(SP(CE3, 830, 720)[0], SP(CE3, 830, 720)[1], 2.3, 880), at=-0.2, dur=1.1, ease="io"),
      Cam(*framed(SP(CE3, 830, 720)[0], SP(CE3, 830, 720)[1], 2.1, 880), at=1.0, dur=2.9, ease="lin"),
      M("gunfire", cam=True, at=0.0, dur=1.6, srcs=BS3[:2], dsts=[AURORA], rate=5, hit=0.5, spread=28, zref=2.8),
      M("gunfire", cam=True, at=0.2, dur=1.4, srcs=[AURORA], dsts=BS3[1:3], rate=3, hit=0.3, spread=28, zref=2.8),
      M("boom", cam=True, at="each", dur=1.8, lon=AURORA[0], lat=AURORA[1], size=0.6, smoke=True, fire=False, zref=2.8),
      Sfx("cannon", at=0.05, gain=0.5), Sfx("blast", at="each", gain=0.5), Shake(6, at="each", dur=0.25),
      M("label", cam=True, at="each", dur=2.9, lon=AURORA[0], lat=AURORA[1] - 0.05, text="AURORA", size=36, color=GOLD),
      BALL("ru6", "russia", SP(framed(SP(CE3, 830, 720)[0], SP(CE3, 830, 720)[1], 2.2, 880), 300, 1200), 230,
           at="ships-0.1", hat=RU_CAP, expr="shock", zref=2.2),
      Do("ru6", "expr", at="each", e="embarrassed"), Do("ru6", "pose", at="each", p="facepalm"),
      Do("ru6", "expr", at="sailor-0.1", e="solemn"), Do("ru6", "pose", at="sailor-0.1", p="grieve"),
      ),
    # ===================================================================== Britain explodes
    L("b1",
      Scene("map", at=-0.12, trans="whip", cam=framed(-2.0, 54.2, 10.5, 900)),
      Music("military", at=-0.12),
      Cam(*framed(-2.0, 54.0, 9.4, 900), at=0.0, dur=1.0, ease="out"),
      Cam(*framed(-1.4, 53.4, 11.0, 860), at="Twenty-eight-0.1", dur=2.6, ease="io"),
      BALL("uk1", "uk", (-1.6, 53.0), 320, at=-0.1, enter="drop", hat=UK_HAT, expr="angry", pose="fists", zref=9.4),
      Do("uk1", "expr", at="exploded", e="furious"), Do("uk1", "slam", at="exploded-0.3"),
      Do("uk1", "fx", at="exploded", k="steam", dur=3.6),
      M("burst", at="exploded", dur=0.8, text="!!", y=560, size=150),
      Shake(14, at="exploded", dur=0.45), Sfx("boom", at="exploded", gain=0.6),
      M("icons28", cam=True, at="Twenty-eight", dur=3.0, n=28, center=(-1.0, 54.0), stagger=0.03, size=0.75,
        flag="uk", hull="#4d555e", jit=0.5, angle=-20,
        pts=[(-4.2, 50.1), (-2.6, 50.4), (-1.0, 50.6), (0.8, 50.8), (1.7, 51.6), (1.9, 52.6), (1.0, 53.3),
             (0.2, 54.0), (-0.6, 54.8), (-1.3, 55.5), (-2.2, 56.2), (-1.7, 57.3), (-2.9, 58.6), (-5.4, 50.0)]),
      CNT("Twenty-eight", 28, label="BATTLESHIPS", y=400, size=200, count=0.6, dur=1.8),
      M("stamp", at="ready", dur=1.2, text="READY FOR WAR", color=RED, y=1060, size=104, rot=-5),
      Do("uk1", "pose", at="ready", p="fists_up"),
      Sfx("horn_big", at="Twenty-eight", gain=0.4), Sfx("march", at="battleships", gain=0.35, dur=2.0),
      ),
    # ===================================================================== the argument, round 2
    L("b2",
      Scene("versus", at=-0.1, trans="whip", cam=(540, 1130, 1.06), left="#173d74", right="#6a1824"),
      Cam(540, 1120, 1.14, at=0.0, dur=1.8, ease="out"),
      Actor("uk2", "uk", 315, 1195, 320, at=-0.1, enter="left", hat=UK_HAT, voice="uk", expr="furious", pose="akimbo",
            bubble=True, bubble_color=UK_C, bubble_name="BRITAIN"),
      Actor("ru2b", "russia", 765, 1195, 310, at=-0.1, enter="right", hat=RU_CAP, voice="russia", expr="nervous",
            facing=-1, bubble=True, bubble_color=RU_C, bubble_name="RUSSIA"),
      Do("uk2", "look", at=0.0, target="ru2b"), Do("ru2b", "look", at=0.0, target="uk2"),
      Do("uk2", "slam", at="Explain-0.15"),
      Shake(13, at="Explain+0.27", dur=0.35), Sfx("slam", at="Explain+0.27", gain=0.8),
      Do("ru2b", "recoil", at="Explain+0.27", a=18), Do("ru2b", "expr", at="Explain+0.27", e="scared"),
      Do("uk2", "pose", at="yourself", p="accuse"),
      ),
    L("b3",
      Cam(575, 1120, 1.2, at=-0.1, dur=0.5, ease="io"),
      Cam(585, 1120, 1.23, at=0.5, dur=2.1, ease="lin"),
      Do("ru2b", "expr", at=-0.05, e="defiant"), Do("ru2b", "pose", at=-0.05, p="akimbo"),
      Do("ru2b", "expr", at="hiding", e="shout"), Do("ru2b", "pose", at="hiding", p="accuse"),
      Do("uk2", "expr", at="hiding", e="disbelief"), Do("uk2", "pose", at="hiding", p="idle"),
      Do("uk2", "take", at="fishermen", e="disbelief"), Do("uk2", "pose", at="fishermen", p="arms_wide"),
      Do("uk2", "headshake", at="fishermen+0.3", n=2, dur=0.7),
      ),
    # ===================================================================== shadowed across Biscay
    L("b4",
      Scene("map", at=-0.12, trans="whip", cam=framed(-5.8, 47.6, 9.5, 820)),
      Music("tiptoe", at=-0.12),
      Cam(*framed(-7.0, 46.2, 9.0, 820), at=0.0, dur=4.0, ease="io"),
      FLEET(-0.12, 4.3, [(-4.8, 50.2), (-6.4, 48.6), (-8.0, 46.4), (-9.0, 43.6)], 5, 6.0,
            kinds=("predread", "predread", "cruiser"), size=1.5, zref=9.0, spacing=80, ease="lin", u0=0.25, u1=0.95),
      FLEET(0.1, 4.1, [(-3.2, 50.0), (-4.6, 48.4), (-6.1, 46.3), (-7.0, 43.8)], 3, 6.0, kinds=("cruiser",), flag="uk",
            hull="#8a939b", size=1.4, zref=9.0, spacing=85, ease="lin", u0=0.2, u1=0.9,
            labels={0: "BRITISH CRUISERS"}, label_size=30, side_label="right", color="#9cc2ff"),
      BALL("uk4", "uk", (-3.6, 44.6), 230, at="cruisers-0.1", hat=UK_HAT, expr="suspicious", pose="binoc",
           hold="binoculars", facing=-1, zref=9.0),
      BALL("ru4", "russia", (-9.9, 47.4), 220, at="Russian-0.1", hat=RU_CAP, expr="nervous", zref=9.0),
      Do("ru4", "look", at="Russian", target="uk4"), Do("ru4", "fx", at="fleet", k="sweat", dur=2.2),
      Do("ru4", "expr", at="Biscay", e="worried"),
      Sfx("waves", at=0.0, gain=0.3, dur=3.5),
      ),
    # ===================================================================== the inquiry
    L("b5",
      Scene("versus", at=-0.12, trans="whip", cam=(540, 1110, 0.98), left="#173d74", right="#6a1824",
            banner="INQUIRY · PARIS · 1905", papers=True),
      Cam(540, 1110, 1.02, at=0.0, dur=4.6, ease="io"),
      Actor("uk5", "uk", 280, 1195, 330, at=-0.1, enter="drop", hat=UK_HAT, expr="determined", pose="cross"),
      Actor("ru5", "russia", 800, 1195, 330, at=-0.05, enter="drop", hat=RU_CAP, expr="defiant", facing=-1, pose="akimbo"),
      Do("uk5", "look", at=0.0, target="ru5"),
      M("stamp", at="no", dur=1.4, text="NO TORPEDO BOATS", color=RED, y=640, size=96, rot=-6),
      Do("ru5", "take", at="no+0.1", e="shock"), Do("ru5", "expr", at="all", e="embarrassed"),
      Do("ru5", "pose", at="all", p="idle"),
      Do("ru5", "pose", at="paid", p="offer"), Do("ru5", "hold", at="paid", prop="moneybag"),
      M("coins", cam=True, at="compensation", dur=1.6, x=640, y=1250),
      Sfx("coins", at="compensation", gain=0.5),
      Do("uk5", "nod", at="compensation", n=2), Do("uk5", "expr", at="compensation", e="calm"),
      ),
    # ===================================================================== around Africa
    L("v1",
      Scene("map", at=-0.12, trans="whip", cam=framed(-12.0, 30.0, 48, 760)),
      Music("calm", at=-0.12),
      Cam(*framed(-6.0, 4.0, 50, 820), at="big", dur=1.4, ease="io"),
      Cam(*framed(20.0, -28.0, 46, 860), at="around", dur=1.3, ease="io"),
      Cam(*framed(47.0, -16.0, 17, 860), at="waited-0.1", dur=1.2, ease="io"),
      M("line", cam=True, at=-0.1, dur=4.8, pts=AFRICA_LEG, color=GOLD, width=6, draw=3.5, dash=True),
      FLEET(-0.1, 4.8, AFRICA_LEG, 4, 3.6, kinds=("predread",), size=1.5, zref=48, spacing=55, ease="io", zmax=1.15),
      M("pin", cam=True, at="Madagascar-0.1", dur=1.6, lon=NOSY_BE[0], lat=NOSY_BE[1], color=RU_C, label="NOSY BE",
        side="right"),
      CHIP("2 MONTHS", "two", dur=2.0, icon="clock"),
      BALL("ru7", "russia", (46.6, -19.3), 220, at="waited", hat=RU_CAP, expr="sick", zref=17),
      Do("ru7", "fx", at="two", k="zz", dur=2.4),
      ),
    # ===================================================================== Port Arthur has fallen
    L("v2",
      Cam(*framed(46.8, -18.6, 13, 860), at=-0.1, dur=1.4, ease="io"),
      Do("ru7", "expr", at=-0.05, e="calm"), Do("ru7", "hold", at=-0.05, prop="letter"), Do("ru7", "pose", at=-0.05, p="hold"),
      Sfx("paper", at=-0.05, gain=0.5),
      Do("ru7", "expr", at="learned", e="worried"),
      Do("ru7", "take", at="Port", e="shock"),
      Scene("map", at="Arthur-0.05", trans="whip", cam=framed(121.6, 38.7, 6.0, 860)),
      Cam(*framed(121.5, 38.72, 5.0, 860), at="Arthur", dur=3.2, ease="io"),
      M("flagpin", cam=True, at="fallen-0.15", dur=3.3, flag="japan", lon=PORT_ARTHUR[0], lat=PORT_ARTHUR[1], size=110,
        sfx="flag_plant"),
      M("stamp", at="fallen", dur=1.2, text="FALLEN", color=RED, y=440, size=130, rot=-7),
      CHIP("2 JANUARY 1905", "fallen+0.3", dur=1.6, y=230),
      *[STAT("Arthur-0.05", 3.6, p, (p[0] - 0.2, p[1] + 0.05), size=1.5, zref=6.0,
             sink={0: WT("v2", "gone") - WT("v2", "Arthur") + 0.05 + 0.12 * i})
        for i, p in enumerate([(121.42, 38.70), (121.62, 38.64), (121.50, 38.56), (121.75, 38.74)])],
      M("label", cam=True, at="fleet", dur=1.6, lon=121.6, lat=38.45, text="FIRST PACIFIC SQUADRON", size=40, color=GOLD),
      Sfx("splash_big", at="gone", gain=0.4), Sfx("downlifter", at="gone", gain=0.4),
      ),
    # ===================================================================== to Tsushima
    L("v3",
      Scene("map", at=-0.12, trans="whip", cam=framed(56.0, -8.0, 50, 860)),
      Music("build", at=-0.12),
      Cam(*framed(96.0, 4.0, 48, 860), at="on", dur=1.5, ease="io"),
      Cam(*framed(116.0, 21.0, 40, 860), at="months-0.1", dur=1.3, ease="io"),
      Cam(*framed(129.3, 34.1, 8.0, 900), at="met-0.1", dur=1.4, ease="io"),
      M("line", cam=True, at=-0.1, dur=5.3, pts=ROUTE2 + ROUTE3[1:], color=GOLD, width=6, draw=4.0, dash=True),
      FLEET(-0.1, 5.3, ROUTE2 + ROUTE3[1:], 4, 4.2, size=1.5, zref=48, spacing=55, ease="io", zmax=1.15),
      CHIP("27 MAY 1905", "Seven", dur=2.4),
      FLEET("months", 3.6, [(131.5, 34.9), (130.6, 34.55), (130.0, 34.35)], 6, 3.2, kinds=("predread", "cruiser"),
            flag="japan", hull="#5c636b", size=1.4, zref=8.0, spacing=80, ease="out"),
      BALL("jp3", "japan", (131.0, 32.9), 220, at="Japan's-0.1", expr="determined", pose="fists", facing=-1, zref=8.0),
      M("pin", cam=True, at="Tsushima-0.1", dur=1.4, lon=129.33, lat=34.42, color=GOLD, label="TSUSHIMA", side="left"),
      ),
    L("v4",
      Scene("bridge", at=-0.1, trans="zoompunch", cam=(540, 1170, 1.08), day=True, smoke=True, funnel="#5d6066"),
      Music("epic", at=-0.1),
      Cam(540, 1130, 1.16, at=0.0, dur=3.4, ease="io"),
      Actor("togo", "japan", 560, 1140, 330, at=-0.1, enter="drop", hat=TOGO, voice="togo", expr="determined",
            pose="idle", bubble=True, bubble_color=JP_C, bubble_name="ADMIRAL TOGO"),
      M("zflag", cam=True, at="fate-0.2", dur=2.8, **{"from": (100, 1240), "to": (100, 640)}, rise=1.1, size=150),
      Sfx("flag_flap", at="fate", gain=0.5),
      Do("togo", "pose", at="fate", p="salute"), Do("togo", "expr", at="battle", e="grit"),
      Do("togo", "nod", at="battle", n=1),
      ),
    # ===================================================================== the battle
    L("v5",
      Scene("map", at=-0.12, trans="zoompunch", cam=framed(129.55, 34.1, 3.4, 880)),
      Cam(*framed(129.55, 34.12, 2.9, 900), at=0.0, dur=3.3, ease="io"),
      *[STAT(-0.12, 3.6, p, (p[0] - 0.3, p[1] - 0.27), size=1.25, zref=3.0, lamp=0.0,
             fire={0: 0.6 + 0.35 * i}, sink={0: 1.3 + 0.32 * i} if i % 3 != 2 else {})
        for i, p in enumerate(lerp_pts((128.85, 33.6), (129.75, 34.42), 7))],
      *[STAT(-0.12, 3.6, p, (p[0] - 0.3, p[1] + 0.05), flag="japan", hull="#5c636b", size=1.2, zref=3.0)
        for p in lerp_pts((129.6, 34.78), (130.55, 34.62), 5)],
      M("gunfire", cam=True, at=0.0, dur=3.5, srcs=lerp_pts((129.6, 34.78), (130.55, 34.62), 5),
        dsts=lerp_pts((128.85, 33.6), (129.75, 34.42), 7), rate=10, hit=0.55, spread=30, zref=3.0),
      M("gunfire", cam=True, at=0.2, dur=2.0, srcs=lerp_pts((128.85, 33.6), (129.75, 34.42), 7)[4:],
        dsts=lerp_pts((129.6, 34.78), (130.55, 34.62), 5), rate=3, hit=0.1, spread=40, zref=3.0),
      *[M("boom", cam=True, at=0.6 + 0.35 * i, dur=3.0 - 0.35 * i, lon=p[0], lat=p[1], size=0.55, smoke=True,
          fire=False, zref=3.0) for i, p in enumerate(lerp_pts((128.85, 33.6), (129.75, 34.42), 7))],
      Sfx("cannon", at=0.0, gain=0.7), Sfx("blast", at=0.7, gain=0.6), Sfx("blast", at=1.4, gain=0.6),
      Sfx("cannon", at=1.9, gain=0.6), Shake(10, at=0.7, dur=0.3), Shake(9, at=1.75, dur=0.3),
      M("stamp", at="sunk", dur=1.3, text="SUNK OR CAPTURED", color=RED, y=330, size=100, rot=-5),
      ),
    L("v6",
      Scene("map", at=-0.15, trans="fade", tdur=0.4, cam=framed(129.4, 34.0, 3.2, 900)),
      Music("somber", at=-0.15),
      Fx("serious", at=0.0, dur=5.3),
      Cam(*framed(129.4, 34.0, 2.7, 900), at=0.0, dur=5.3, ease="lin"),
      *[M("boom", cam=True, at=-0.15, dur=5.6, lon=p[0], lat=p[1], size=0.5, smoke=True, fire=False, zref=3.0)
        for p in [(129.0, 33.75), (129.3, 34.0), (129.6, 34.3)]],
      M("counter", at="four-0.1", dur=2.6, to=4000, suffix="+", label="RUSSIAN SAILORS DIED", y=420, size=130,
        color=WHITE, count=1.0),
      CHIP("JAPAN LOST 3 TORPEDO BOATS", "Japan", dur=2.3, icon="ship", color=WHITE, y=420),
      BALL("ru6s", "russia", SP(framed(129.4, 34.0, 2.95, 900), 300, 1230), 240, at="Russian-0.1", hat=SAILOR,
           expr="solemn", pose="grieve", zref=2.95),
      Do("ru6s", "fx", at="died", k="tears", dur=2.6),
      *[STAT("Japan-0.1", 2.6, p, (p[0] - 0.12, p[1] - 0.04), kind="tboat", flag="japan", hull="#4d555e", size=1.6,
             zref=2.95, sink={0: WT("v6", "torpedo") - WT("v6", "Japan") + 0.1 + 0.25 * i})
        for i, p in enumerate([(129.95, 34.42), (130.12, 34.30), (129.86, 34.22)])],
      Sfx("heartbeat", at=0.2, gain=0.3, dur=2.4), Sfx("waves", at=0.0, gain=0.3, dur=5.0),
      ),
    L("v7",
      Scene("map", at=-0.15, trans="whip", cam=framed(130.5, 37.0, 24, 860)),
      Cam(*framed(130.5, 37.0, 22, 860), at=0.0, dur=3.6, ease="io"),
      BALL("adm7", "russia", (129.0, 34.6), 210, at=-0.05, hat=BANDAGE, expr="sad", zref=22),
      BALL("jp7", "japan", (134.6, 35.2), 220, at="captured-0.3", expr="proud", pose="cross", facing=-1, zref=22),
      Do("jp7", "move", at="captured-0.2", x=131.9, y=34.25, dur=0.4),
      Do("adm7", "expr", at="captured", e="solemn"),
      BALL("ru7b", "russia", (132.5, 44.0), 230, at="Russia-0.1", hat=RU_CAP, expr="sad", zref=22),
      Do("ru7b", "expr", at="lost", e="cry"),
      CHIP("TREATY OF PORTSMOUTH · 1905", "war-0.3", dur=1.6, icon="cal", y=1190),
      Sfx("downlifter", at="lost", gain=0.4),
      ),
    # ===================================================================== today
    L("x1",
      Scene("statue", at=-0.2, trans="fade", tdur=0.4, cam=(540, 1110, 1.0), plaque="1904"),
      Music("calm", at=-0.2),
      Cam(540, 1010, 1.16, at=0.0, dur=3.4, ease="io"),
      CHIP("HULL · TODAY", -0.1, dur=2.9, icon="pin"),
      CHIP("STATUE UNVEILED 1906", "statue+0.2", dur=1.9, icon="cal", y=320),
      Sfx("gulls", at=0.0, gain=0.3, dur=3.0),
      ),
    # ===================================================================== callback / loop
    L("x2",
      Scene("map", at=-0.15, trans="whip", cam=WORLD_CAM),
      Music("build", at=-0.15),
      Cam(*WORLD_CAM[:2], 108, at=0.0, dur=2.4, ease="lin"),
      M("line", cam=True, at=-0.15, dur=WT("x2", "first") + 0.3 - (_CUES["x2"]["start"] - 0.15), pts=ROUTE_ALL, color=RED,
        width=7, draw=0.6, dash=False),
      CNT("Eighteen", 18000, label="MILES", y=400, size=180, count=0.7, dur=1.5),
      M("ring", cam=True, at="Japan", dur=1.0, lon=TSUSHIMA[0], lat=TSUSHIMA[1], r=140, color=GOLD),
      Cam(*framed(1.62, 54.72, 5.7, 500), at="and", dur=1.5, ease="io"),
      Sfx("whoosh_long", at="and", gain=0.6),
      *hook_set("and+0.9", 9.0, fire_rate=2.4),
      BALL("uk9", "uk", UK0, 290, at="target", hat=UK_HAT, expr="disbelief", pose="arms_wide", zref=6.0),
      BALL("ru9", "russia", RU0, 270, at="target+0.1", hat=RU_CAP, expr="embarrassed", facing=-1, zref=6.0),
      Do("uk9", "look", at="target+0.1", target="ru9"), Do("ru9", "look", at="target+0.1", x=-0.3, y=0.6),
      M("title", at="first-0.05", dur=1.8, text="FIRST TARGET:\nFISHERMEN", y=300, size=96, font="cap", gold=GOLD),
      ),
    L("cta",
      Cam(*framed(1.66, 54.74, 5.85, 520), at=-0.1, dur=3.4, ease="lin"),
      Cam(*CH0, at="comments+0.2", dur=0.9, ease="io"),
      M("poll", at=-0.1, dur=4.5, q="WHO WAS TO\nBLAME?", a="THE ADMIRAL", b="THE RUMOURS",
        kicker="TELL ME IN THE COMMENTS", y=290),
      Do("ru9", "pose", at="admiral", p="shrug"), Do("ru9", "expr", at="rumours", e="nervous"),
      Do("ru9", "pose", at="rumours", p="idle"),
      Do("uk9", "expr", at="Tell-0.2", e="furious"), Do("uk9", "pose", at="Tell-0.2", p="accuse"),
      ),
]
