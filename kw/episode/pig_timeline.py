"""The Pig War 1859: a farmer, a pig and two empires. Realistic terrain maps of the San Juan Islands, period ships,
argument scenes with strong faces and bodies. Sourcing: research/pig_facts.md.

Palette: navy #0F1B2D, gold #FFD45A, white. Bubbles: USA blue, Britain red.
US flag by date: 32 stars (June 1859), 33 stars (from Pickett, July 1859), 37 stars (1871-72), 50 stars (today).
Map camera = (lon, lat, width in degrees lon). framed() puts a point at a chosen screen height; SP() gives the lon/lat
under a screen point. The hook (farm, dead pig, smoking rifle, $10 vs $100) is rebuilt at the end for the loop.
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
COVER_T = 1.0

NAVY = "#0F1B2D"
GOLD = "#FFD45A"
WHITE = "#FFFFFF"
RED = "#D7263D"
US_C = "#4C8DF0"
UK_C = "#E5484D"
US_D = "#1d3f8a"
UK_D = "#8a1d24"

STRAW = ("straw", dict(color="#e3c27a", band="#7a3b2a"))
HBC = ("tophat", dict(color="#3a2a1e", band="#1e140c"))
BOWLER = ("bowler", dict(color="#17171b"))
KEPI = ("kepi", dict(crown="#1d2a4d", band="#1d2a4d"))
MARINE = ("kepi", dict(crown="#16161a", band="#c8102e"))
BICORNE = ("bicorne", dict(color="#15161c", lace="#e3b23c", cockade="#16161a"))
SCOTT = ("bicorne", dict(color="#15161c", lace="#e3b23c", plume=True, plume_col="#f4f4f4"))
RANGER = ("ranger", dict(color="#8a6f45", band="#3a2f22"))
UK_TOP = ("tophat", dict(color="#1a1a1e", band="#2b2b33"))

FARM_CAM = (540, 1660, 1.12)
GY = 1868                      # farm ground line for actors and the pig
CY = GY - 165                  # ball centre for a size-330 actor standing on it
MZ = (585, CY - 55)            # muzzle of Cutlar's rifle

# places (lon, lat)
SJI = (-123.07, 48.535)
AM_CAMP = (-123.02, 48.466)
FARM = (-123.035, 48.474)
HBC_FARM = (-123.008, 48.463)
GRIFFIN_BAY = (-122.975, 48.494)
ENG_CAMP = (-123.152, 48.590)
VICTORIA = (-123.37, 48.425)
ESQUIMALT = (-123.43, 48.43)
BELLINGHAM = (-122.52, 48.775)
WASHINGTON = (-77.04, 38.9)
BERLIN = (13.4, 52.52)
LONDON = (-0.13, 51.5)

HARO = [(-122.98, 48.86), (-123.10, 48.78), (-123.20, 48.72), (-123.25, 48.66), (-123.24, 48.60), (-123.235, 48.55),
        (-123.23, 48.48), (-123.22, 48.42), (-123.24, 48.33)]
ROSARIO = [(-122.98, 48.86), (-122.84, 48.77), (-122.80, 48.70), (-122.74, 48.62), (-122.76, 48.58), (-122.74, 48.52),
           (-122.75, 48.45), (-122.75, 48.40), (-122.78, 48.32)]
ESQ_ROUTE = [(-123.43, 48.425), (-123.40, 48.40), (-123.25, 48.39), (-123.10, 48.42), (-123.00, 48.435),
             (-122.94, 48.445), (-122.95, 48.462), (-122.96, 48.48), (-122.975, 48.494)]
BELL_ROUTE = [(-122.56, 48.72), (-122.65, 48.62), (-122.74, 48.52), (-122.75, 48.45), (-122.85, 48.41),
              (-122.935, 48.44), (-122.95, 48.462), (-122.96, 48.48), (-122.978, 48.49)]
VIC_ROUTE = [(-123.30, 48.41), (-123.15, 48.43), (-123.06, 48.452)]
BAY_IN = [(-122.94, 48.445), (-122.95, 48.462), (-122.96, 48.48), (-122.975, 48.494), (-122.985, 48.505)]
RIDGE = [(-123.03 + 0.035 * i / 6.0, 48.468 - 0.006 * i / 6.0 - 0.0018 * r) for r in range(2) for i in range(7)]
BAY5 = [(-122.985, 48.496), (-122.972, 48.489), (-122.972, 48.503), (-122.959, 48.495), (-122.985, 48.509)]
GARRISON_OUT = [(-123.162, 48.599), (-123.175, 48.605), (-123.20, 48.61), (-123.24, 48.62)]

# ------------------------------------------------------------------ word times
_R = Path(__file__).resolve().parents[1]
_CUES = {c["id"]: c for c in json.loads((_R / "audio/cues_pig.json").read_text())["cues"]}


def WT(line, word, nth=1, end=False):
    """Absolute time of a spoken word."""
    ws = json.loads((_R / f"audio/lines/pig_{line}.words.json").read_text())["words"]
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
    return (round(lon, 5), round(lat, 5))


def S(text, at, dur=0.9, y=520, size=130, gold=False, **kw):
    return M("slam", at=at, dur=dur, text=text, y=y, size=size, font="cap", rot=kw.pop("rot", -2),
             bg=GOLD if gold else NAVY, color=NAVY if gold else WHITE, spark=GOLD, nocap=kw.pop("nocap", False), **kw)


def CNT(at, to, frm=0, label="", dur=1.3, y=420, size=190, count=0.7, bg=NAVY, **kw):
    return M("bigcount", at=at, dur=dur, to=to, frm=frm, label=label, y=y, size=size, count=count, font="cap",
             color=GOLD, label_bg=bg, **kw)


def CHIP(text, at, dur=1.8, y=230, icon="cal", **kw):
    kw.setdefault("color", GOLD)
    kw.setdefault("bg", NAVY)
    return M("chip", at=at, dur=dur, text=text, icon=icon, y=y, **kw)


def BALL(name, ball, ll, size, at=0.0, **kw):
    kw.setdefault("enter", "pop")
    return Actor(name, ball, ll[0], ll[1], size, at=at, **kw)


def STAT(at, dur, pos, frm, kind="frigate", flag="uk", size=1.4, zref=None, **kw):
    """A ship standing at pos, bow pointing away from frm."""
    return M("fleet", cam=True, at=at, dur=dur, pts=[frm, pos], n=1, kinds=[kind], flag=flag, size=size, static=True,
             u0=1.0, zref=zref, **kw)


def SHIP(at, dur, pts, travel, kind="frigate", flag="uk", size=1.4, zref=None, ease="out", **kw):
    return M("fleet", cam=True, at=at, dur=dur, pts=pts, n=1, kinds=[kind], flag=flag, size=size, travel=travel,
             ease=ease, zref=zref, **kw)


def FLEET(at, dur, pts, n, travel, kinds=("frigate",), flag="uk", size=1.2, zref=None, spacing=90, **kw):
    return M("fleet", cam=True, at=at, dur=dur, pts=pts, n=n, kinds=list(kinds), flag=flag, size=size, travel=travel,
             spacing=spacing, zref=zref, **kw)


def PIG(at, dur, x=540, y=GY + 45, size=255, **kw):
    return M("pig", cam=True, at=at, dur=dur, x=x, y=y, size=size, **kw)


def TAG(at, dur, text, x, y, **kw):
    kw.setdefault("string", False)
    return M("tag", cam=True, at=at, dur=dur, text=text, x=x, y=y, layer="front", **kw)


def NIGHTS(t0, n=4, step=0.5):
    return [M("night", cam=True, at=A(t0 + i * step), dur=step * 0.9, a=0.62, moon=(880, 300), z=-5, tin=0.12,
              tout=0.14) for i in range(n)]


# ------------------------------------------------------------------ the hook composition (also rebuilt for the loop)

def hook_cast(at, dur_pig, bubbles=True, enter=None):
    kw_c = dict(voice="cutlar", bubble=True, bubble_color=US_C, bubble_name="US FARMER") if bubbles else {}
    kw_g = dict(voice="griffin", bubble=True, bubble_color=UK_C, bubble_name="HUDSON'S BAY CO.") if bubbles else {}
    return [
        PIG(at, dur_pig, dead=True, facing=-1),
        Actor("cutlar", "usa32", 268, CY, 330, at=at, enter=enter, hat=STRAW, expr="shout", pose="rifle",
              hold="rifle", **kw_c),
        Actor("griffin", "uk", 812, CY, 330, at=at, enter=enter, hat=HBC, expr="shock", pose="idle", facing=-1,
              **kw_g),
    ]


# ------------------------------------------------------------------ map compositions
CH4 = framed(-122.995, 48.481, 0.095, 960)
CC1 = framed(-123.05, 48.55, 2.0, 900)
CC2 = framed(-123.0, 48.6, 0.9, 860)
CC2B = framed(-123.02, 48.6, 0.8, 860)
CE2 = framed(-123.02, 48.469, 0.1, 900)
CE4 = framed(-122.70, 48.66, 0.75, 900)
CB1 = framed(-123.2, 48.43, 0.55, 960)
CB3 = framed(-122.998, 48.478, 0.14, 960)
CT3 = framed(-100.0, 43.0, 60, 960)
CT3B = framed(-123.085, 48.528, 0.42, 900)
CV1 = framed(-45.0, 47.0, 110, 960)
CV2 = framed(-123.03, 48.6, 0.85, 860)
CV5 = framed(-123.163, 48.596, 0.1, 900)

TIMELINE = [
    # ===================================================================== HOOK: the argument, frame 0
    L("h1",
      Scene("farm", at="abs:0", cam=FARM_CAM, dug=True, dig_x=560, cabin_x=-60),
      Cam(470, 1665, 1.18, at="abs:0.04", dur=1.8, ease="out"),
      Music("hoedown", at="abs:0"),
      CHIP("1859 · SAN JUAN ISLAND", "abs:0", dur=6.6, y=230, icon="cal"),
      *hook_cast("abs:0", 8.8),
      M("muzzle", cam=True, at="abs:0", dur=1.7, x=MZ[0], y=MZ[1], dir=-1.3, layer="front", flash=False),
      Sfx("musket", at="abs:0", gain=0.45),
      Do("cutlar", "look", at="abs:0", target="griffin"), Do("griffin", "look", at="abs:0", target="cutlar"),
      Do("griffin", "take", at="abs:0.05", e="shock"),
      Do("cutlar", "hold", at="eating", prop=None), Do("cutlar", "pose", at="eating", p="accuse"),
      Do("cutlar", "expr", at="eating", e="furious"),
      Do("cutlar", "look", at="potatoes", x=0.7, y=0.8), Do("cutlar", "slam", at="potatoes-0.2"),
      Shake(8, at="potatoes+0.1", dur=0.25), Sfx("slam", at="potatoes+0.1", gain=0.45),
      Do("griffin", "fx", at="potatoes", k="sweat", dur=1.0),
      ),
    L("h2",
      Cam(660, 1670, 1.2, at=-0.08, dur=0.32, ease="out"),
      Cam(680, 1675, 1.25, at=0.3, dur=2.6, ease="lin"),
      Do("griffin", "expr", at=-0.04, e="disbelief"), Do("griffin", "pose", at=-0.04, p="arms_wide"),
      Do("griffin", "look", at="shot", x=-0.6, y=0.75),
      Do("griffin", "expr", at="That'll", e="furious"), Do("griffin", "pose", at="That'll", p="accuse"),
      Do("griffin", "look", at="That'll", target="cutlar"),
      Do("griffin", "slam", at="hundred-0.15"),
      Do("cutlar", "expr", at=0.1, e="angry"), Do("cutlar", "pose", at=0.1, p="akimbo"),
      Do("cutlar", "take", at="hundred+0.1", e="shock"),
      TAG("hundred", 3.4, "$100", 715, 1930, size=88, bg="#f7d9d3", color=UK_D),
      Shake(9, at="dollars", dur=0.25), Sfx("coins", at="hundred", gain=0.5), Sfx("slam", at="dollars", gain=0.4),
      ),
    L("h3",
      Cam(420, 1670, 1.2, at=-0.06, dur=0.3, ease="out"),
      Cam(405, 1675, 1.25, at=0.3, dur=1.7, ease="lin"),
      Do("cutlar", "expr", at=-0.05, e="defiant"), Do("cutlar", "pose", at=-0.05, p="wag"),
      Do("cutlar", "look", at=-0.05, target="griffin"),
      TAG("Ten", 2.15, "$10", 345, 1930, size=88, bg="#dbe7fb", color=US_D),
      Sfx("coins", at="Ten", gain=0.35),
      Do("cutlar", "pose", at="Not", p="cross"), Do("cutlar", "expr", at="Not", e="smug"),
      Do("cutlar", "headshake", at="cent", n=2, dur=0.5),
      Do("griffin", "expr", at="Ten", e="disbelief"), Do("griffin", "pose", at="Ten", p="head_hold"),
      Do("griffin", "fx", at="more", k="steam", dur=1.0),
      Shake(6, at="more", dur=0.2),
      ),
    # ===================================================================== weeks later: warships vs cannons
    L("h4",
      Cam(540, 1800, 1.8, at=-0.12, dur=0.7, ease="io"),
      Do("cutlar", "exit", at="dead", style="left", dur=0.35), Do("griffin", "exit", at="dead", style="right", dur=0.35),
      Fx("serious", at="One", dur=1.2),
      Scene("map", at="Weeks-0.14", trans="whip", cam=framed(-122.99, 48.483, 0.14, 960)),
      Music("build", at="Weeks-0.14"),
      Cam(*CH4, at="Weeks", dur=2.6, ease="io"),
      CHIP("WEEKS LATER", "Weeks", dur=2.2, y=230, icon="clock"),
      SHIP("warships-0.3", 4.3, BAY_IN[:4], 1.4, size=1.6, zref=0.15),
      STAT("warships-0.1", 4.1, (-122.962, 48.485), (-122.95, 48.475), size=1.5, zref=0.15),
      STAT("warships", 4.0, (-122.986, 48.506), (-122.975, 48.515), size=1.45, zref=0.15),
      M("fieldguns", cam=True, at="cannons-0.1", dur=3.4, pts=RIDGE[:7:2], aim=GRIFFIN_BAY, size=2.3, stagger=0.08),
      M("aim", cam=True, at="aimed", dur=1.4, srcs=[GRIFFIN_BAY, (-122.962, 48.485)], dst=(-123.012, 48.466),
        color=UK_C, r=60),
      M("aim", cam=True, at="aimed+0.2", dur=1.2, srcs=[RIDGE[2], RIDGE[4]], dst=GRIFFIN_BAY, color=US_C, r=60),
      Sfx("riser", at="aimed-0.4", gain=0.45, dur=1.2), Sfx("vs_hit", at="each", gain=0.6),
      Shake(6, at="each", dur=0.25),
      # title
      Cam(*framed(-122.99, 48.488, 0.17, 1000), at="This-0.12", dur=1.3, ease="io"),
      Music("epic", at="This-0.1"),
      M("title", at="Pig#2-0.1", dur=1.25, text="THE PIG WAR", y=320, size=128, font="cap", gold=GOLD),
      ),
    # ===================================================================== 1859: where is San Juan Island?
    L("c1",
      Scene("map", at=-0.12, trans="whip", cam=framed(-101.0, 46.0, 62, 960)),
      Music("tiptoe", at=-0.12),
      Cam(*framed(-104.0, 46.5, 56, 960), at=0.0, dur=0.95, ease="lin"),
      CHIP("1859", "Eighteen", dur=2.2, y=230, icon="cal"),
      Cam(*framed(-123.05, 48.55, 9.0, 900), at="fifty-nine+0.35", dur=0.85, ease="io"),
      M("pin", cam=True, at="San", dur=4.3, lon=SJI[0], lat=SJI[1], color=GOLD, label="SAN JUAN ISLAND", side="right"),
      Cam(*framed(-123.05, 48.55, 2.3, 900), at="Island-0.35", dur=0.8, ease="io"),
      Cam(*CC1, at="right", dur=2.9, ease="lin"),
      M("ring", cam=True, at="right", dur=2.6, lon=SJI[0], lat=SJI[1], r=120, color=GOLD),
      M("flagpin", cam=True, at="America", dur=2.5, lon=SP(CC1, 930, 760)[0], lat=SP(CC1, 930, 760)[1], flag="usa32",
        label="USA", side="left", size=110),
      BALL("us1", "usa32", SP(CC1, 880, 1240), 210, at="America-0.05", expr="suspicious", facing=-1, zref=2.0),
      Do("us1", "look", at="America", x=-0.9, y=-0.2),
      M("flagpin", cam=True, at="British", dur=1.7, lon=SP(CC1, 175, 660)[0], lat=SP(CC1, 175, 660)[1], flag="uk",
        label="VANCOUVER IS.", side="right", size=110),
      BALL("uk1", "uk", SP(CC1, 200, 1120), 210, at="British-0.05", expr="suspicious", zref=2.0),
      Do("uk1", "look", at="British", x=0.9, y=0.1),
      Do("us1", "expr", at="Vancouver", e="angry"), Do("uk1", "expr", at="Island#2", e="angry"),
      ),
    # ===================================================================== the treaty never named the channel
    L("c2",
      Do("us1", "exit", at=-0.1, style="shrink", dur=0.25), Do("uk1", "exit", at=-0.1, style="shrink", dur=0.25),
      Cam(*framed(-119.5, 48.7, 15, 900), at="treaty-0.15", dur=0.75, ease="io"),
      CHIP("OREGON TREATY · 1846", "treaty", dur=1.9, y=230, icon="cal"),
      M("hline", cam=True, at="split", dur=1.4, pts=[(-113.5, 49.0), (-117.0, 49.0), (-120.5, 49.0), (-123.32, 49.0)],
        color=GOLD, width=9, draw=0.7, dash=False, tag="49°N", side="right", tag_at=(-116.0, 49.0)),
      Sfx("paper", at="treaty", gain=0.4),
      Cam(*CC2, at="never-0.1", dur=0.75, ease="io"),
      M("hline", cam=True, at="which-0.05", dur=4.1, pts=HARO, color=US_C, width=8, draw=0.7, tag="HARO STRAIT",
        side="right", tag_at=(-123.228, 48.45)),
      M("hline", cam=True, at="channel", dur=3.8, pts=ROSARIO, color=UK_C, width=8, draw=0.7, tag="ROSARIO STR.",
        side="left", tag_at=(-122.75, 48.40)),
      M("burst", at="border", dur=1.0, text="WHICH ONE?", size=90, x=540, y=560, rot=-5),
      Cam(*CC2B, at="So", dur=2.2, ease="lin"),
      M("flagpin", cam=True, at="both", dur=2.0, lon=-123.03, lat=48.5, flag="usa32", size=100),
      M("flagpin", cam=True, at="sides", dur=1.7, lon=-123.12, lat=48.575, flag="uk", size=100),
      BALL("us2", "usa32", SP(CC2B, 905, 1010), 200, at="both-0.05", expr="angry", pose="accuse", facing=-1, zref=0.9),
      BALL("uk2", "uk", SP(CC2B, 175, 1010), 200, at="sides-0.05", expr="angry", pose="accuse", zref=0.9),
      Do("us2", "look", at="both", target="uk2"), Do("uk2", "look", at="sides", target="us2"),
      Do("us2", "slam", at="claimed-0.2"), Do("uk2", "slam", at="claimed-0.1"),
      Do("us2", "expr", at="claimed", e="shout"), Do("uk2", "expr", at="claimed", e="shout"),
      Shake(9, at="claimed", dur=0.3), Sfx("vs_hit", at="claimed", gain=0.6),
      M("stamp", at="island", dur=0.9, text="DISPUTED", color=RED, x=540, y=560, size=112, rot=-6),
      ),
    # ===================================================================== 15 June 1859: the pig
    L("e1",
      Scene("map", at=-0.12, trans="whip", cam=framed(-123.03, 48.48, 0.32, 900)),
      Music("hoedown", at=-0.12),
      Cam(*framed(-123.035, 48.474, 0.1, 900), at=0.0, dur=1.4, ease="io"),
      CHIP("15 JUNE 1859", "June", dur=1.5, y=230, icon="cal"),
      M("pin", cam=True, at="fifteenth-0.1", dur=1.2, lon=FARM[0], lat=FARM[1], color=US_C, label="CUTLAR'S FARM",
        side="right"),
      Scene("farm", at="Farmer-0.12", trans="zoompunch", cam=(520, 1660, 1.12), dug=False, cabin_x=-60),
      Cam(500, 1675, 1.16, at="Farmer", dur=1.4, ease="lin"),
      Actor("cut1", "usa32", 300, CY, 330, at="Farmer-0.1", enter="drop", hat=STRAW, expr="happy", pose="wave"),
      M("nameplate", at="Lyman", dur=1.9, name="Lyman Cutlar", role="American farmer", y=300, color=US_C),
      PIG("found-0.15", 4.9, x=680, size=215, facing=-1, run=1300, run_t=0.8, eat=True, ko=2.62),
      Sfx("oink", at="pig", gain=0.6), Sfx("chew", at="digging", gain=0.5, dur=1.2),
      Cam(600, 1720, 1.22, at="pig-0.1", dur=0.5, ease="out"),
      Do("cut1", "take", at="pig", e="shock"), Do("cut1", "pose", at="pig", p="hands_up"),
      Do("cut1", "look", at="pig", x=0.9, y=0.6),
      Do("cut1", "expr", at="potatoes", e="furious"), Do("cut1", "pose", at="potatoes", p="fists"),
      Do("cut1", "fx", at="potatoes", k="steam", dur=1.0),
      Cam(430, 1700, 1.2, at="He-0.1", dur=0.22, ease="out"),
      Do("cut1", "hold", at="He-0.15", prop="rifle"), Do("cut1", "pose", at="He-0.15", p="rifle"),
      Do("cut1", "expr", at="He-0.15", e="grit"),
      M("muzzle", cam=True, at="shot", dur=1.6, x=MZ[0] + 15, y=MZ[1], dir=-1.3, layer="front"),
      Sfx("musket", at="shot", gain=0.8), Shake(14, at="shot", dur=0.4), Fx("flash", at="shot", dur=0.14, a=0.5),
      Do("cut1", "recoil", at="shot", a=10), Music("stop", at="shot"),
      ),
    # ===================================================================== whose pig it was
    L("e2",
      Cam(580, 1740, 1.2, at=-0.1, dur=1.2, ease="io"),
      M("callout", at="belonged", dur=1.0, tx=650, ty=1010, text="HUDSON'S BAY CO.", lx=400, ly=640, size=62,
        color=UK_C),
      Do("cut1", "expr", at="British", e="worried"), Do("cut1", "hold", at="British", prop=None),
      Do("cut1", "pose", at="British", p="cover_mouth"), Do("cut1", "fx", at="British", k="sweat", dur=1.0),
      Scene("map", at="Hudson's-0.12", trans="whip", cam=framed(-123.02, 48.469, 0.14, 900)),
      Music("build", at="Hudson's-0.12"),
      Cam(*CE2, at="Hudson's", dur=1.6, ease="io"),
      M("flagpin", cam=True, at="Hudson's", dur=3.6, lon=HBC_FARM[0], lat=HBC_FARM[1], flag="uk",
        label="HUDSON'S BAY CO.", side="left", size=105),
      BALL("cut2", "usa32", (FARM[0], FARM[1]), 170, at="Hudson's", hat=STRAW, expr="worried", zref=0.1),
      BALL("grif2", "uk", (HBC_FARM[0] + 0.009, HBC_FARM[1] - 0.004), 200, at="Company-0.1", hat=HBC, expr="furious",
           pose="accuse", facing=-1, zref=0.1),
      Do("grif2", "look", at="Company", target="cut2"), Do("cut2", "look", at="Company", target="grif2"),
      M("nameplate", at="Company", dur=1.8, name="Charles Griffin", role="Hudson's Bay Co. farm", y=300, color=UK_C),
      Cam(*framed(-123.2, 48.45, 0.48, 960), at="Soon-0.1", dur=0.85, ease="io"),
      M("pin", cam=True, at="Soon", dur=1.3, lon=VICTORIA[0], lat=VICTORIA[1], color=UK_C, label="VICTORIA",
        side="left", ),
      SHIP("Soon+0.1", 2.8, VIC_ROUTE, 1.5, kind="corvette", size=1.25, zref=0.48),
      Cam(*framed(-123.04, 48.468, 0.13, 900), at="officials", dur=0.9, ease="io"),
      M("troops", cam=True, at="came-0.35", dur=1.6, src=(-123.052, 48.458), dst=(-123.038, 48.471), ball="uk",
        hat="bowler", n=4, rows=1, size=26, travel=1.1, expr="angry"),
      ),
    # ===================================================================== pay or we arrest you
    L("e3",
      Scene("farm", at=-0.1, trans="zoompunch", cam=(620, 1670, 1.14), dug=True, dig_x=560, cabin_x=-60),
      Music("action", at=-0.1),
      Cam(640, 1675, 1.2, at=0.0, dur=1.1, ease="lin"),
      PIG(-0.1, 2.1, dead=True, facing=-1),
      Actor("cut3", "usa32", 290, CY, 320, at=-0.1, hat=STRAW, expr="nervous", pose="idle"),
      Actor("off2", "uk", 985, CY - 40, 250, at=-0.06, enter="right", hat=BOWLER, expr="suspicious", pose="hold",
            hold="papers", facing=-1, layer=-1),
      Actor("off1", "uk", 795, CY, 330, at=-0.1, enter="right", hat=BOWLER, expr="furious", pose="accuse",
            facing=-1, voice="official", bubble=True, bubble_color=UK_C, bubble_name="BRITISH OFFICIAL"),
      Do("off1", "look", at=0.0, target="cut3"), Do("cut3", "look", at=0.0, target="off1"),
      Do("off1", "hold", at="arrest-0.1", prop="handcuffs"), Do("off1", "pose", at="arrest-0.1", p="hold"),
      Sfx("cuffs", at="arrest", gain=0.6),
      Do("cut3", "take", at="arrest", e="shock"),
      Cam(430, 1680, 1.22, at="you-0.1", dur=0.25, ease="out"),
      Do("cut3", "expr", at="you", e="defiant"), Do("cut3", "pose", at="you", p="cross"),
      ),
    # ===================================================================== the US Army arrives
    L("e4",
      Scene("map", at=-0.12, trans="whip", cam=framed(-122.64, 48.70, 0.95, 900)),
      Music("military", at=-0.12),
      Cam(*CE4, at=0.0, dur=1.3, ease="io"),
      M("pin", cam=True, at="Army", dur=2.2, lon=BELLINGHAM[0], lat=BELLINGHAM[1], color=US_C, label="FORT BELLINGHAM",
        side="left"),
      BALL("pick0", "usa33", (BELLINGHAM[0] + 0.03, BELLINGHAM[1] - 0.03), 200, at="Captain-0.1", hat=KEPI,
           expr="determined", pose="salute", zref=0.75),
      M("nameplate", at="Captain", dur=1.55, name="Capt. George Pickett", role="US Army", y=300, color=US_C),
      Do("pick0", "exit", at="with", style="shrink", dur=0.3),
      SHIP("Pickett", 2.4, BELL_ROUTE, 1.9, kind="corvette", flag="usa33", size=1.35, zref=0.75, ease="io"),
      Cam(*framed(-122.99, 48.478, 0.2, 960), at="with-0.2", dur=1.2, ease="io"),
      CNT("sixty-four", 64, label="SOLDIERS", y=420, dur=1.4, bg=US_D),
      M("troops", cam=True, at="soldiers-0.2", dur=1.1, src=(-123.0, 48.465), dst=(-123.02, 48.466), ball="usa33",
        hat="kepi", hat_opts=dict(crown="#1d2a4d", band="#1d2a4d"), n=12, rows=3, size=24, travel=0.9),
      Sfx("march", at="soldiers-0.2", gain=0.45, dur=1.0),
      ),
    # ===================================================================== "this island belongs to the United States"
    L("p1",
      Scene("camp", at=-0.1, trans="zoompunch", cam=(420, 1600, 1.26), pole=False, guns_us=False, ships=0, poster=True),
      Cam(450, 1600, 1.33, at=0.0, dur=2.3, ease="lin"),
      M("pole", cam=True, at="island", dur=2.2, x=70, y=1650, h=760, flag="usa33", rise=1.5, size=(190, 110)),
      Sfx("rope", at="island", gain=0.4, dur=1.5),
      Actor("s1", "usa33", 160, 1520, 200, at=-0.1, hat=KEPI, expr="determined", pose="rifle", hold="rifle", layer=-1),
      Actor("s2", "usa33", 765, 1520, 200, at=-0.1, hat=KEPI, expr="determined", pose="rifle", hold="rifle",
            facing=-1, layer=-1),
      Actor("pick", "usa33", 450, 1600, 350, at=-0.1, enter="drop", hat=KEPI, expr="shout", pose="point_up",
            voice="pickett", bubble=True, bubble_color=US_C, bubble_name="CAPT. PICKETT"),
      Do("s1", "pose", at="United", p="salute"), Do("s2", "pose", at="United", p="salute"),
      Do("s1", "hold", at="United", prop=None), Do("s2", "hold", at="United", prop=None),
      Do("pick", "slam", at="States-0.2"), Shake(8, at="States", dur=0.25), Sfx("flag_flap", at="United", gain=0.4),
      ),
    # ===================================================================== Britain sends warships
    L("b1",
      Scene("map", at=-0.12, trans="whip", cam=framed(-123.25, 48.43, 0.6, 960)),
      Music("build", at=-0.12),
      Cam(*CB1, at=0.0, dur=1.2, ease="io"),
      M("pin", cam=True, at="Britain", dur=1.6, lon=ESQUIMALT[0], lat=ESQUIMALT[1], color=UK_C, label="ROYAL NAVY",
        side="left"),
      SHIP("Britain", 3.9, ESQ_ROUTE, 2.0, size=1.55, zref=0.55, ease="io", labels=["HMS TRIBUNE"]),
      Sfx("horn_big", at="warships", gain=0.4), Sfx("waves", at="Britain", gain=0.3, dur=3.5),
      Cam(*framed(-123.0, 48.478, 0.16, 960), at="Their-0.35", dur=1.1, ease="io"),
      BALL("pick1", "usa33", (AM_CAMP[0], AM_CAMP[1]), 170, at="pointed-0.1", hat=KEPI, expr="worried", zref=0.16),
      M("aim", cam=True, at="guns", dur=2.0, srcs=[GRIFFIN_BAY], dst=AM_CAMP, color=UK_C, r=70),
      M("ring", cam=True, at="camp", dur=0.7, lon=AM_CAMP[0], lat=AM_CAMP[1], r=110, color=UK_C),
      Do("pick1", "take", at="camp", e="scared"), Do("pick1", "fx", at="camp", k="sweat", dur=0.8),
      Sfx("heartbeat", at="guns", gain=0.4, dur=1.6),
      ),
    L("b2",
      Scene("camp", at=-0.08, trans="zoompunch", cam=(460, 1590, 1.28), pole=False, guns_us=False, ships=1, guns=True,
            poster=True),
      Cam(490, 1595, 1.36, at=0.0, dur=1.2, ease="lin"),
      M("pole", cam=True, at=-0.08, dur=1.4, x=120, y=1650, h=760, flag="usa33", rise=0.1, u0=1.0, u1=1.0,
        size=(190, 110)),
      Actor("pick2", "usa33", 480, 1600, 350, at=-0.08, hat=KEPI, expr="defiant", pose="fists", voice="pickett",
            bubble=True, bubble_color=US_C, bubble_name="CAPT. PICKETT"),
      Do("pick2", "slam", at="leaving-0.2"), Shake(10, at="leaving", dur=0.3), Sfx("slam", at="leaving", gain=0.5),
      ),
    # ===================================================================== escalation: 461 + 14 vs 5 ships + 2,000
    L("b3",
      Scene("map", at=-0.12, trans="whip", cam=framed(-122.998, 48.478, 0.17, 960)),
      Music("action", at=-0.12),
      Cam(*CB3, at=0.0, dur=7.9, ease="io"),
      CHIP("LATE AUGUST 1859", "late", dur=1.6, y=230, icon="cal"),
      M("troops", cam=True, at="four-0.2", dur=6.9, src=(-123.0, 48.463), dst=(-123.024, 48.4675), ball="usa33",
        hat="kepi", hat_opts=dict(crown="#1d2a4d", band="#1d2a4d"), n=16, rows=4, size=22, travel=0.9),
      M("troops", cam=True, at="hundred", dur=6.4, src=(-123.0, 48.462), dst=(-123.008, 48.4645), ball="usa33",
        hat="kepi", hat_opts=dict(crown="#1d2a4d", band="#1d2a4d"), n=12, rows=3, size=22, travel=0.8, seed=3),
      CNT("four", 461, label="AMERICANS", y=420, dur=1.7, bg=US_D),
      M("fieldguns", cam=True, at="fourteen-0.1", dur=4.8, pts=RIDGE, aim=GRIFFIN_BAY, size=1.9, stagger=0.05),
      CNT("fourteen", 14, label="CANNONS", y=420, dur=1.3, bg=US_D),
      *[SHIP(A(WT("b3", "against") - 0.2 + 0.13 * i), 3.4 - 0.13 * i, [(p[0], p[1] - 0.013), p], 0.9,
             size=1.3, zref=0.14) for i, p in enumerate(BAY5)],
      CNT("five", 5, label="BRITISH WARSHIPS", y=420, dur=1.4, bg=UK_D),
      CNT("two", 2000, label="MEN", y=420, dur=1.3, bg=UK_D, suffix="+", count=0.5),
      M("aim", cam=True, at="men-0.3", dur=1.0, srcs=[(-122.96, 48.48), GRIFFIN_BAY], dst=AM_CAMP, color=UK_C, r=60),
      M("aim", cam=True, at="men-0.1", dur=0.8, srcs=[RIDGE[3], RIDGE[9]], dst=GRIFFIN_BAY, color=US_C, r=60),
      Shake(6, at="men", dur=0.3), Sfx("heartbeat", at="against", gain=0.4, dur=2.8), Sfx("riser", at="two-0.5",
                                                                                          gain=0.4, dur=1.4),
      ),
    # ===================================================================== the admiral says no
    L("t1",
      Scene("deck", at=-0.1, trans="zoompunch", cam=(540, 1190, 1.04)),
      Music("stop", at=-0.1),
      Cam(560, 1180, 1.1, at=0.0, dur=3.4, ease="lin"),
      Actor("baynes", "uk", 500, 1250, 340, at=-0.1, enter="drop", hat=BICORNE, expr="calm", pose="binoc",
            hold="telescope", voice="baynes", bubble=True, bubble_color=UK_C, bubble_name="ADM. BAYNES"),
      M("nameplate", at="Robert", dur=2.0, name="Rear Adm. Robert Baynes", role="Royal Navy", y=300, color=UK_C),
      Do("baynes", "look", at="admiral", x=0.9, y=0.1),
      Do("baynes", "hold", at="refused-0.1", prop=None), Do("baynes", "pose", at="refused-0.1", p="stop"),
      Do("baynes", "expr", at="refused-0.1", e="determined"), Do("baynes", "look", at="refused", x=0.0, y=0.2),
      M("stamp", at="refused", dur=1.1, text="REFUSED", color=RED, x=540, y=600, size=118, rot=-6),
      Music("calm", at="refused"),
      ),
    L("t2",
      Cam(520, 1200, 1.16, at=-0.05, dur=0.4, ease="out"),
      Cam(510, 1210, 1.24, at=0.4, dur=4.0, ease="lin"),
      Do("baynes", "expr", at="Two", e="disbelief"), Do("baynes", "pose", at="great", p="arms_wide"),
      Do("baynes", "pose", at="squabble", p="shrug"), Do("baynes", "expr", at="squabble", e="suspicious"),
      Do("baynes", "headshake", at="pig", n=2.5, dur=0.6), Do("baynes", "fx", at="pig", k="question", dur=0.9),
      Do("baynes", "expr", at="No-0.1", e="defiant"), Do("baynes", "pose", at="No-0.1", p="stop"),
      Do("baynes", "slam", at="No-0.25"), Shake(12, at="No", dur=0.3), Sfx("slam", at="No", gain=0.55),
      Punch(0.06, at="No"),
      ),
    # ===================================================================== Winfield Scott, joint occupation
    L("t3",
      Scene("map", at=-0.12, trans="whip", cam=framed(-97.0, 42.0, 64, 960)),
      Music("groove", at=-0.12),
      Cam(*CT3, at=0.0, dur=2.8, ease="lin"),
      M("pin", cam=True, at="America", dur=2.6, lon=WASHINGTON[0], lat=WASHINGTON[1], color=US_C, label="WASHINGTON",
        side="left"),
      BALL("scott", "usa33", (-90.0, 47.0), 220, at="General-0.1", hat=SCOTT,
           expr="determined", pose="point", facing=-1, zref=52),
      M("nameplate", at="General", dur=1.9, name="Gen. Winfield Scott", role="US Army", y=300, color=US_C),
      M("line", cam=True, at="Winfield", dur=1.6, pts=[WASHINGTON, (-100.0, 52.0), SJI], color=GOLD, width=7, draw=0.9,
        dash=True, curve=0.25),
      Scene("map", at="Both-0.12", trans="whip", cam=framed(-123.085, 48.528, 0.5, 900)),
      Cam(*CT3B, at="Both", dur=4.4, ease="io"),
      M("flagpin", cam=True, at="Both", dur=8.6, lon=ENG_CAMP[0], lat=ENG_CAMP[1], flag="uk", label="ENGLISH CAMP",
        side="left", size=100),
      M("flagpin", cam=True, at="sides", dur=8.3, lon=AM_CAMP[0], lat=AM_CAMP[1], flag="usa33", label="AMERICAN CAMP",
        side="right", size=100),
      BALL("ukm", "uk", (ENG_CAMP[0] + 0.036, ENG_CAMP[1] - 0.02), 190, at="sides", hat=MARINE, expr="suspicious",
           zref=0.42),
      BALL("usm", "usa33", (AM_CAMP[0] - 0.05, AM_CAMP[1] + 0.026), 190, at="sides+0.1", hat=KEPI, expr="suspicious",
           facing=-1, zref=0.42),
      Do("ukm", "look", at="agreed", target="usm"), Do("usm", "look", at="agreed", target="ukm"),
      Do("ukm", "pose", at="share", p="offer"), Do("usm", "pose", at="share", p="offer"),
      Do("ukm", "expr", at="share", e="calm"), Do("usm", "expr", at="share", e="calm"),
      Do("ukm", "nod", at="island"), Do("usm", "nod", at="island+0.1"),
      M("line", cam=True, at="share", dur=2.2, pts=[(ENG_CAMP[0] + 0.03, ENG_CAMP[1] - 0.03),
                                                    (AM_CAMP[0] - 0.045, AM_CAMP[1] + 0.036)],
        color=WHITE, width=5, draw=0.6, dash=True, curve=0.2),
      M("troops", cam=True, at="hundred-0.2", dur=6.0, src=(ENG_CAMP[0] - 0.004, ENG_CAMP[1] - 0.004),
        dst=(ENG_CAMP[0] - 0.006, ENG_CAMP[1] - 0.023), ball="uk", hat="kepi",
        hat_opts=dict(crown="#16161a", band="#c8102e"), n=9, rows=3, size=20, travel=0.6),
      M("troops", cam=True, at="hundred", dur=5.8, src=(AM_CAMP[0] + 0.006, AM_CAMP[1] - 0.001),
        dst=(AM_CAMP[0] - 0.02, AM_CAMP[1] - 0.004), ball="usa33", spacing=2.1, hat="kepi",
        hat_opts=dict(crown="#1d2a4d", band="#1d2a4d"), n=9, rows=3, size=20, travel=0.6),
      CHIP("~100 SOLDIERS EACH", "hundred", dur=1.6, y=230, icon="pin"),
      ),
    # ===================================================================== twelve years, zero battles
    L("t4",
      Cam(*framed(-123.085, 48.53, 0.38, 900), at=0.0, dur=4.3, ease="lin"),
      CHIP("1860 → 1872", "For", dur=4.2, y=230, icon="cal"),
      CNT("twelve", 12, label="YEARS", y=420, dur=1.5, bg=NAVY),
      *NIGHTS(WT("t4", "years"), n=4, step=0.45),
      Sfx("whoosh", at="years", gain=0.3), Sfx("whoosh", at="armies", gain=0.3), Sfx("whoosh", at="shared", gain=0.3),
      Do("ukm", "expr", at="And", e="calm"), Do("usm", "expr", at="And", e="calm"),
      Do("ukm", "fx", at="no", k="zz", dur=1.0), Do("usm", "fx", at="no", k="zz", dur=1.0),
      M("stamp", at="battles", dur=0.9, text="0 BATTLES", color=RED, x=540, y=600, size=118, rot=-6),
      ),
    # ===================================================================== a judge: the German Kaiser
    L("v1",
      Scene("map", at=-0.12, trans="whip", cam=framed(-80.0, 44.0, 44, 960)),
      Music("build", at=-0.12),
      Cam(*framed(-77.0, 44.0, 40, 960), at=0.0, dur=0.9, ease="lin"),
      CHIP("TREATY OF WASHINGTON · 1871", "Finally", dur=2.1, y=230, icon="cal"),
      BALL("us5", "usa37", WASHINGTON, 230, at=-0.05, expr="determined", zref=40),
      Do("us5", "nod", at="both"),
      Cam(*framed(4.0, 49.0, 40, 960), at="agreed-0.15", dur=1.0, ease="io"),
      BALL("uk5", "uk", LONDON, 210, at="let-0.05", hat=UK_TOP, expr="determined", facing=1, zref=40),
      Do("uk5", "look", at="judge", x=1.0, y=0.2),
      M("line", cam=True, at="judge-0.1", dur=3.6, pts=[WASHINGTON, (-40.0, 54.0), BERLIN], color=US_C, width=6,
        draw=0.8, dash=True, curve=0.15),
      M("line", cam=True, at="judge+0.1", dur=3.4, pts=[LONDON, BERLIN], color=UK_C, width=6, draw=0.5, dash=True,
        curve=0.2),
      M("pin", cam=True, at="German", dur=2.3, lon=BERLIN[0], lat=BERLIN[1], color=GOLD, label="BERLIN", side="right"),
      M("crown", at="Kaiser", dur=1.85, x=790, y=560, size=0.9),
      Sfx("bell", at="Kaiser", gain=0.35),
      M("nameplate", at="Wilhelm", dur=1.2, name="Kaiser Wilhelm I", role="Arbiter", y=300, color=GOLD),
      ),
    # ===================================================================== the award: Haro Strait
    L("v2",
      M("scroll", at="October-0.1", dur=2.45, x=540, y=760, w=620, h=640, title="AWARD", line2="HARO STRAIT", seal=1.1),
      CHIP("21 OCTOBER 1872", "October", dur=2.3, y=230, icon="cal"),
      Sfx("paper", at="October-0.1", gain=0.5), Sfx("gavel", at="seventy-two", gain=0.6),
      Scene("map", at="border-0.12", trans="whip", cam=framed(-123.03, 48.6, 0.95, 860)),
      Music("epic", at="border-0.12"),
      Cam(*CV2, at="border", dur=3.9, ease="io"),
      M("hline", cam=True, at="border-0.1", dur=1.1, pts=ROSARIO, color=UK_C, width=8, draw=0.05),
      M("hline", cam=True, at="through-0.1", dur=3.1, pts=HARO, color=GOLD, width=11, draw=0.7, dash=False,
        tag="HARO STRAIT", side="right", tag_at=(-123.228, 48.45)),
      M("flagpin", cam=True, at="islands", dur=1.7, lon=-123.07, lat=48.54, flag="usa37", size=96),
      M("flagpin", cam=True, at="islands+0.18", dur=1.5, lon=-122.92, lat=48.645, flag="usa37", size=90),
      M("flagpin", cam=True, at="islands+0.36", dur=1.4, lon=-122.86, lat=48.46, flag="usa37", size=90),
      Sfx("flag_plant", at="islands", gain=0.45), Sfx("flag_plant", at="islands+0.36", gain=0.4),
      BALL("us6", "usa37", SP(CV2, 920, 1250), 200, at="American-0.1", expr="laugh", pose="cheer", facing=-1, zref=0.85),
      Do("us6", "hop", at="American+0.1"),
      ),
    # ===================================================================== told you so / fine
    L("v3",
      Scene("versus", at=-0.08, trans="whip", cam=(540, 1130, 1.06), left="#173d74", right="#6a1824", banner="1872", papers=True),
      Music("groove", at=-0.08),
      Cam(470, 1140, 1.12, at=0.0, dur=1.0, ease="lin"),
      Actor("us7", "usa37", 300, 1195, 320, at=-0.08, enter="left", expr="smug", pose="point", voice="usa",
            bubble=True, bubble_color=US_C, bubble_name="USA"),
      Actor("uk7", "uk", 790, 1195, 320, at=-0.08, enter="right", hat=UK_TOP, expr="embarrassed", pose="cross",
            facing=-1, voice="uk", bubble=True, bubble_color=UK_C, bubble_name="BRITAIN"),
      Do("us7", "look", at=0.0, target="uk7"), Do("uk7", "look", at=0.0, x=0.2, y=0.6),
      Do("us7", "expr", at="so", e="laugh"), Do("us7", "pose", at="so", p="cheer"), Do("us7", "hop", at="so"),
      Do("uk7", "fx", at="so", k="blush", dur=1.6),
      ),
    L("v4",
      Cam(620, 1140, 1.14, at=-0.05, dur=0.35, ease="out"),
      Cam(640, 1145, 1.18, at=0.3, dur=1.4, ease="lin"),
      Do("uk7", "expr", at="Fine", e="sad"), Do("uk7", "look", at="Fine", target="us7"),
      Do("uk7", "expr", at="accept", e="calm"), Do("uk7", "nod", at="accept"), Do("uk7", "pose", at="accept", p="shrug"),
      Do("us7", "expr", at="Fine", e="happy"), Do("us7", "pose", at="Fine", p="idle"),
      ),
    # ===================================================================== the Royal Marines leave
    L("v5",
      Scene("map", at=-0.12, trans="whip", cam=framed(-123.16, 48.594, 0.13, 900)),
      Music("calm", at=-0.12),
      Cam(*CV5, at=0.0, dur=1.9, ease="io"),
      CHIP("25 NOVEMBER 1872", "month", dur=2.0, y=230, icon="cal"),
      M("flagpin", cam=True, at=-0.12, dur=2.1, lon=ENG_CAMP[0], lat=ENG_CAMP[1], flag="uk", label="ENGLISH CAMP",
        side="right", size=100),
      STAT(-0.12, 2.15, GARRISON_OUT[0], (-123.158, 48.594), kind="corvette", size=2.2, zref=0.1),
      M("troops", cam=True, at="Royal-0.1", dur=1.1, src=ENG_CAMP, dst=(-123.159, 48.5975), ball="uk", hat="kepi",
        hat_opts=dict(crown="#16161a", band="#c8102e"), n=8, rows=2, size=22, travel=0.9, fade_at=0.95),
      SHIP("sailed-0.1", 1.0, GARRISON_OUT, 2.4, kind="corvette", size=2.2, zref=0.1, ease="in"),
      Cam(*framed(-123.19, 48.607, 0.16, 900), at="sailed-0.1", dur=1.1, ease="io"),
      Sfx("horn_big", at="sailed", gain=0.3), Sfx("waves", at="Royal", gain=0.3, dur=2.0),
      ),
    # ===================================================================== total casualties: one pig
    L("x1",
      Scene("farm", at=-0.15, trans="fade", tdur=0.4, cam=(540, 1660, 1.1), warm=True, dug=True, dig_x=560,
            cabin_x=-60),
      Cam(540, 1690, 1.18, at=0.0, dur=3.1, ease="lin"),
      PIG(-0.15, 3.4, dead=True, facing=-1, angel=2.4),
      Actor("us8", "usa37", 275, CY + 10, 310, at=-0.15, expr="solemn", facing=1),
      Actor("uk8", "uk", 805, CY + 10, 310, at=-0.15, hat=UK_TOP, expr="solemn", facing=-1),
      Do("us8", "look", at=0.0, x=0.7, y=0.7), Do("uk8", "look", at=0.0, x=-0.7, y=0.7),
      CNT("one", 1, label="PIG", y=400, dur=1.0, size=210, count=0.15, bg=NAVY),
      Do("us8", "hat", at="one", dur=0.9, lift=0.0, rot=0), Do("uk8", "hat", at="one", dur=0.9, lift=0.6, rot=-12),
      Do("us8", "look", at="pig#2", x=0.4, y=-0.8), Do("uk8", "look", at="pig#2", x=-0.4, y=-0.8),
      Sfx("bell", at="pig#2", gain=0.3), Fx("serious", at="Total", dur=3.0),
      ),
    # ===================================================================== today: the British flag, raised by Americans
    L("x2",
      Scene("ecamp", at=-0.15, trans="fade", tdur=0.4, cam=(560, 1400, 1.0), pole_x=-3000),
      Cam(590, 1380, 1.05, at=0.0, dur=4.9, ease="lin"),
      CHIP("ENGLISH CAMP · TODAY", "today", dur=2.6, y=230, icon="pin"),
      M("pole", cam=True, at="American", dur=5.6, x=660, y=1660, h=980, flag="uk", rise=3.0, size=(220, 130)),
      Sfx("rope", at="American", gain=0.4, dur=3.0), Sfx("flag_flap", at="Camp", gain=0.35),
      Actor("ranger", "usa50", 470, 1560, 300, at=-0.1, hat=RANGER, expr="determined", pose="hold2"),
      Do("ranger", "look", at="flag", x=0.6, y=-0.9),
      Do("ranger", "pose", at="Camp", p="salute"), Do("ranger", "expr", at="Camp", e="proud"),
      Cam(625, 1330, 0.95, at="Every-0.15", dur=1.0, ease="io"),
      Actor("uk9", "uk", 880, 1580, 250, at="Every-0.05", hat=UK_TOP, expr="happy", pose="wave", facing=-1),
      Do("uk9", "fx", at="single", k="hearts", dur=1.0), Do("ranger", "nod", at="day"),
      ),
    # ===================================================================== CTA: back to the farm (loop to frame 0)
    L("cta",
      Scene("farm", at=-0.12, trans="whip", cam=(540, 1660, 1.16), dug=True, dig_x=560, cabin_x=-60),
      Music("hoedown", at=-0.12),
      *hook_cast(-0.12, 5.4, bubbles=False),
      Do("cutlar", "look", at=-0.1, target="griffin"), Do("griffin", "look", at=-0.1, target="cutlar"),
      Do("cutlar", "hold", at=-0.1, prop=None), Do("cutlar", "pose", at=-0.1, p="cross"),
      Do("cutlar", "expr", at=-0.1, e="smug"),
      Do("griffin", "expr", at=-0.1, e="furious"), Do("griffin", "pose", at=-0.1, p="accuse"),
      TAG("Ten", 1.55, "$10", 290, 1330, size=84, bg="#dbe7fb", color=US_D),
      TAG("or", 0.8, "$100", 790, 1330, size=84, bg="#f7d9d3", color=UK_D),
      Cam(430, 1670, 1.2, at="Ten-0.1", dur=0.3, ease="out"), Cam(650, 1670, 1.2, at="or-0.1", dur=0.3,
                                                                    ease="out"),
      M("poll", at="who-0.05", dur=2.15, q="WHO WAS RIGHT?", a="$10 · THE FARMER", b="$100 · THE COMPANY",
        kicker="TELL ME IN THE COMMENTS", y=250, a_color=US_C, b_color=UK_C, a_icon="A", b_icon="B"),
      Cam(*FARM_CAM, at="Tell", dur=1.4, ease="io"),
      Do("cutlar", "hold", at="comments", prop="rifle"), Do("cutlar", "pose", at="comments", p="rifle"),
      Do("cutlar", "expr", at="comments", e="shout"),
      Do("griffin", "expr", at="comments", e="shock"), Do("griffin", "pose", at="comments", p="idle"),
      M("muzzle", cam=True, at="comments+0.6", dur=1.0, x=MZ[0], y=MZ[1], dir=-1.3, layer="front", flash=False),
      ),
]
