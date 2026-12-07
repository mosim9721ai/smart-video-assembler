"""Hobart's Funnies: a sacked tank general becomes a Home Guard lance corporal, then builds D-Day's strangest tanks.
Cut grammar modelled on a reference story Short: a new angle every 1-2 s (close-ups, over-the-shoulder, enemy POV),
one big word on screen at a time, a music bed under everything. Sourcing: research/funnies_facts.md.

Palette: navy #0F1B2D, gold #FFD45A, white. Hobart wears a general's peaked cap (khaki, red band); as a Home Guard
lance corporal, a khaki side cap. German soldiers: plain field-grey ball, plain steel helmet, no symbols.
Frame 0 (Hobart saluting in front of a Crab flail tank) is rebuilt at the end so the Short loops.
"""
import json
import re
from pathlib import Path

from src.dsl import L, Scene, Cam, Actor, Do, M, Sfx, Shake, Fx, Music, Punch
from src.mapbake import merc_y, merc_lat

BPM = 120
BEAT0 = 0.12
CAPTION_STYLE = "word"
CAPTION_SIZE = 118
CAPTION_ACCENT = ("GENERAL", "CORPORAL", "CHURCHILL", "SWIMS", "WEIRDER", "CARPET", "BRIDGE", "DUSTBIN", "FUNNIES",
                  "MINES", "LEGO")
HANDHELD = 1.2
AUTO_PUNCH = True
COVER_T = 0.6

NAVY = "#0F1B2D"
GOLD = "#FFD45A"
WHITE = "#FFFFFF"
RED = "#D7263D"
US_C = "#4C8DF0"
UK_C = "#E5484D"

GEN = ("peaked", dict(crown="#8b7d55", band="#b0242c", badge="#e8c45a"))
SIDE = ("sidecap", {})
BOWLER = ("bowler", dict(color="#17171b"))
HOMBURG = ("homburg", dict(color="#1c1c20"))
BRODIE = ("brodie", {})
M1 = ("m1", {})
STAHL = ("stahlhelm", {})
HELMET = ("helmet", {})

GY = 1868                      # ground line for actors and tanks
CY = GY - 165                  # ball centre of a size-330 actor standing on it
FRAME0 = (520, 1700, 1.2)      # hook framing (and the loop's last frame)
HOOK_CRAB = dict(tank="crab", x=520, y=GY - 100, L=430, spin=1.0, speed=0)

# Normandy beaches (lon, lat)
GOLD_B = (-0.56, 49.345)
JUNO = (-0.42, 49.335)
SWORD = (-0.28, 49.296)
# coast-defence line along the French and Low Countries coast (lon, lat)
AW_PTS = [(-1.78, 43.39), (-1.25, 44.6), (-1.2, 46.15), (-2.2, 47.27), (-3.37, 47.7), (-4.1, 47.85), (-4.73, 48.04),
          (-4.49, 48.39), (-4.7, 48.55), (-3.83, 48.68), (-2.76, 48.55), (-2.0, 48.65), (-1.6, 48.84), (-1.57, 49.2),
          (-1.85, 49.65), (-1.62, 49.65), (-1.27, 49.69), (-1.25, 49.4), (-0.9, 49.37), (-0.5, 49.34), (-0.25, 49.29),
          (0.1, 49.45), (1.08, 49.93), (1.6, 50.5), (1.85, 50.95), (2.37, 51.05), (2.92, 51.23), (3.6, 51.45),
          (4.1, 51.95), (4.6, 52.6)]

# ------------------------------------------------------------------ word times
_R = Path(__file__).resolve().parents[1]
_CUES = {c["id"]: c for c in json.loads((_R / "audio/cues_funnies.json").read_text())["cues"]}


def WT(line, word, nth=1, end=False):
    """Absolute time of a spoken word."""
    ws = json.loads((_R / f"audio/lines/funnies_{line}.words.json").read_text())["words"]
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


def CHIP(text, at, dur=1.8, y=230, icon="cal", **kw):
    kw.setdefault("color", GOLD)
    kw.setdefault("bg", NAVY)
    return M("chip", at=at, dur=dur, text=text, icon=icon, y=y, **kw)


def BALL(name, ball, ll, size, at=0.0, **kw):
    kw.setdefault("enter", "pop")
    return Actor(name, ball, ll[0], ll[1], size, at=at, **kw)


def TANK(at, kind, x, dur=None, **kw):
    return M("tank", cam=True, at=at, dur=dur, tank=kind, x=x, **kw)


def flail_hits(x0, x1, move, L, mines_x, delay=0.0):
    """Seconds (from the prop's start) when a Crab moving linearly x0 -> x1 reaches each mine with its flail."""
    reach = 520 * L / 600.0
    return [delay + (mx - reach - x0) / (x1 - x0) * move for mx in mines_x]


def hob(at, x=300, y=CY, size=330, hat=GEN, **kw):
    kw.setdefault("expr", "proud")
    kw.setdefault("pose", "idle")
    return Actor("hob", "uk", x, y, size, at=at, hat=hat, **kw)


# ------------------------------------------------------------------ precomputed beats
T_W3M = WT("w3", "blowing") - 0.08
W3M_X = [430, 650, 880, 1110]
W3M_T = flail_hits(-150, 760, 2.7, 520, W3M_X)
T_D3M = WT("d3", "Mines") - 0.08
D3M_X = [420, 640, 860, 1080, 1300]
D3M_T = flail_hits(-200, 900, 2.85, 520, D3M_X)
T_K1 = WT("k1", "Here's") - 0.12

TIMELINE = [
    # ===================================================================== HOOK: a general and a very strange tank
    L("h1",
      Scene("yard", at="abs:0", cam=FRAME0),
      Cam(480, 1705, 1.28, at="abs:0.04", dur=2.0, ease="out"),
      Music("military", at="abs:0"),
      hob("abs:0", x=250, size=340, y=GY - 170, expr="proud", pose="salute"),
      M("tank", cam=True, at="abs:0", **HOOK_CRAB),
      Sfx("flail", at="abs:0", gain=0.45, dur=2.1),
      M("nameplate", at="British", dur=1.7, name="Percy Hobart", role="British tank general", y=300, color=GOLD),
      Do("hob", "look", at="abs:0", x=0.3, y=0.05),
      Do("hob", "pose", at="general", p="point"), Do("hob", "expr", at="general", e="smug"),
      Do("hob", "look", at="general", x=0.9, y=-0.25),
      # war: lights down, close on his face
      Scene("yard", at="Then-0.06", cam=(320, CY + 40, 1.75), dark=0.55),
      Cam(315, CY + 20, 1.95, at="Then", dur=2.0, ease="lin"),
      hob("Then-0.06", expr="worried", pose="idle"),
      Do("hob", "look", at="Then", x=-0.5, y=-0.6),
      Sfx("siren", at="start#1", gain=0.3, dur=2.0), Fx("serious", at="start#1", dur=2.0),
      CHIP("WORLD WAR II", "World", dur=1.25, y=230, icon="cal"),
      Do("hob", "take", at="Two", e="scared"),
      # general -> lance corporal: the cap flips into a side cap
      Scene("yard", at="he#2-0.1", trans="zoompunch", cam=(420, 1640, 1.3)),
      Cam(400, 1650, 1.38, at="he#2", dur=1.6, ease="lin"),
      hob("he#2-0.1", x=250, size=340, y=GY - 170, expr="calm", pose="idle"),
      M("tank", cam=True, at="he#2-0.1", **HOOK_CRAB),
      Do("hob", "hat", at="became", dur=0.5, lift=1.0, rot=-25, swap=list(SIDE)),
      Do("hob", "expr", at="became+0.25", e="embarrassed"), Do("hob", "pose", at="became+0.25", p="salute"),
      M("rank", at="became-0.15", dur=1.9, x=540, y=380, swap=WT("h1", "lance") - WT("h1", "became") + 0.15),
      Do("hob", "fx", at="corporal", k="sweat", dur=1.0),
      Sfx("boing", at="became+0.2", gain=0.35),
      ),
    # ===================================================================== the War Office: retire
    L("h2",
      Scene("office", at="Your-0.12", trans="whip", cam=(560, 1600, 1.12)),
      Music("tiptoe", at="Your-0.12"),
      Cam(600, 1590, 1.2, at="Your", dur=1.6, ease="lin"),
      Actor("off", "uk", 650, 1530, 330, at="Your-0.12", hat=BOWLER, expr="smug", pose="wag", facing=-1,
            voice="official", bubble=True, bubble_color=UK_C, bubble_name="WAR OFFICE"),
      M("desk", cam=True, at="Your-0.12", x=650, y=1720, w=720, layer="over:off"),
      hob("Your-0.12", x=190, y=1890, size=480, expr="worried", layer=1),
      Do("hob", "look", at="Your-0.1", target="off"), Do("off", "look", at="Your-0.1", target="hob"),
      Do("off", "hold", at="ideas", prop="papers"), Do("off", "pose", at="ideas", p="hold"),
      Do("off", "expr", at="strange", e="disbelief"),
      Cam(420, 1700, 1.45, at="General-0.08", dur=0.2, ease="out"),
      Do("hob", "take", at="General", e="shock"),
      Cam(640, 1540, 1.5, at="Retire-0.12", dur=0.22, ease="out"),
      Do("off", "hold", at="Retire-0.1", prop=None), Do("off", "pose", at="Retire-0.1", p="slam"),
      Do("off", "expr", at="Retire", e="shout"),
      M("stamp", at="Retire", dur=0.85, text="RETIRED", color=RED, x=520, y=1180, size=120, rot=-8),
      Shake(10, at="Retire+0.05", dur=0.3),
      ),
    # ===================================================================== home, and the Home Guard
    L("h3",
      Scene("village", at="So-0.12", trans="whip", cam=(300, 1640, 1.05)),
      Music("calm", at="So-0.12"),
      Cam(460, 1650, 1.12, at="So", dur=2.1, ease="lin"),
      hob("So-0.12", x=-150, hat=None, expr="sad"),
      Do("hob", "walk", at="So", x=430, dur=1.6, ease="out"),
      M("nameplate", at="Percy", dur=1.6, name="Percy Hobart", role="retired", y=300, color=GOLD),
      Do("hob", "look", at="home", x=0.2, y=0.5),
      CHIP("CHIPPING CAMPDEN", "home", dur=1.4, y=230, icon="pin"),
      Scene("village", at="and-0.08", trans="zoompunch", cam=(500, 1660, 1.05), phonebox=False),
      Cam(520, 1665, 1.1, at="and", dur=1.8, ease="lin"),
      Actor("hg1", "uk", 150, GY - 125, 250, at="and-0.08", hat=SIDE, expr="determined", pose="rifle", hold="rifle"),
      Actor("hg2", "uk", 395, GY - 125, 250, at="and-0.08", hat=SIDE, expr="determined", pose="rifle", hold="rifle"),
      Actor("hg3", "uk", 890, GY - 125, 250, at="and-0.08", hat=SIDE, expr="suspicious", pose="rifle", hold="rifle",
            facing=-1),
      hob("joined-0.1", x=640, y=GY - 125, size=250, hat=SIDE, expr="embarrassed", pose="salute", enter="drop"),
      Do("hg3", "look", at="joined", target="hob"), Do("hg2", "look", at="joined", target="hob"),
      Do("hob", "hop", at="Guard"), Do("hob", "expr", at="Guard", e="nervous"),
      Sfx("march", at="and", gain=0.35, dur=1.6),
      ),
    # ===================================================================== Churchill hears about it
    L("h4",
      Scene("office", at="Until-0.12", trans="whip", cam=(560, 1600, 1.15), churchill=True),
      Music("build", at="Until-0.12"),
      Cam(560, 1590, 1.25, at="Until", dur=2.2, ease="lin"),
      Actor("ch", "uk", 560, 1500, 360, at="Until-0.12", hat=HOMBURG, expr="calm", pose="hold", hold="papers",
            voice="churchill", bubble=True, bubble_color=UK_C, bubble_name="CHURCHILL"),
      M("desk", cam=True, at="Until-0.12", x=560, y=1730, w=780, churchill=True, layer="over:ch"),
      M("nameplate", at="Winston", dur=1.5, name="Winston Churchill", role="Prime Minister", y=300, color=GOLD),
      Do("ch", "look", at="Until", x=0.2, y=0.6),
      Do("ch", "take", at="heard", e="shock"), Do("ch", "hold", at="heard", prop=None),
      Do("ch", "pose", at="heard", p="hands_up"),
      Punch(0.06, at="heard"),
      ),
    L("h5",
      Cam(560, 1470, 1.7, at="Bring-0.1", dur=0.25, ease="out"),
      Do("ch", "hold", at="Bring-0.15", prop="cigar"), Do("ch", "expr", at="Bring", e="shout"),
      Do("ch", "pose", at="Bring", p="point"),
      Do("ch", "slam", at="back-0.2"), Shake(12, at="back", dur=0.3), Sfx("slam", at="back", gain=0.5),
      ),
    # ===================================================================== 1943: crack the beach defences
    L("w1",
      Scene("map", at="In-0.12", trans="whip", cam=framed(-2.0, 52.5, 18, 900)),
      Music("action", at="In-0.12"),
      Cam(*framed(-2.0, 51.6, 13, 900), at="In", dur=1.4, ease="io"),
      CHIP("1943", "nineteen", dur=1.9, y=230, icon="cal"),
      BALL("hobm", "uk", (-1.7, 52.5), 220, at="strange-0.1", hat=GEN, expr="determined", zref=13),
      CHIP("79TH ARMOURED DIVISION", "job", dur=1.7, y=230, icon="pin"),
      Cam(*framed(-0.8, 49.9, 10.5, 900), at="crack-0.3", dur=0.9, ease="io"),
      M("atlantic", cam=True, at="crack", pts=AW_PTS, draw=1.1, n=12, width=13, bunker=15),
      Sfx("crunch", at="crack", gain=0.5), Sfx("riser", at="crack-0.4", gain=0.35, dur=1.2),
      BALL("ger1", "fieldgrey", (1.8, 49.0), 200, at="Hitler's-0.05", hat=STAHL, expr="smug", facing=-1, zref=10.5),
      CHIP("ATLANTIC WALL", "defences-0.1", dur=1.0, y=230, icon="pin"),
      Do("hobm", "look", at="crack", target="ger1"), Do("ger1", "look", at="Hitler's", target="hobm"),
      Do("hobm", "expr", at="defences", e="grit"),
      ),
    # ===================================================================== a tank that swims
    L("w2",
      Scene("yard", at="So-0.1", trans="zoompunch", cam=(600, 1650, 1.1)),
      Music("groove", at="So-0.1"),
      Cam(640, 1660, 1.16, at="So", dur=1.3, ease="lin"),
      TANK("So-0.1", "dd", -450, x1=400, move=0.85, ease="out", y=GY - 20, L=520, screen=[1.0, 0.45]),
      hob("So-0.1", x=930, size=300, y=GY - 150, expr="smug", pose="presenting", facing=-1),
      Do("hob", "look", at="So", x=-0.9, y=0.1),
      Sfx("tank", at="So-0.1", gain=0.5, dur=1.4), Sfx("unroll", at="tank", gain=0.4, dur=0.8),
      Scene("sea", at="swims-0.06", cam=(560, 1720, 1.12), wl=1795),
      Cam(640, 1715, 1.18, at="swims", dur=0.8, ease="lin"),
      TANK("swims-0.06", "dd", 300, x1=520, move=2.0, ease="linear", y=1795 + 140, L=560, screen=1.0, floating=True,
           bob=4, speed=40),
      Sfx("splashy", at="swims-0.06", gain=0.5),
      ),
    # ===================================================================== it gets weirder: the flail
    L("w3",
      Scene("beach", at="And-0.1", trans="whip", cam=(510, 1640, 1.28), mode="range", observers=False),
      Cam(520, 1640, 1.34, at="And", dur=1.3, ease="lin"),
      Actor("obs1", "uk", 380, CY, 300, at="And-0.1", hat=BRODIE, expr="disbelief"),
      Actor("obs2", "uk", 650, CY, 300, at="And-0.1", hat=BRODIE, expr="surprised", facing=-1),
      Do("obs1", "look", at="And", target="obs2"), Do("obs2", "look", at="And", target="obs1"),
      Do("obs1", "take", at="weirder", e="shock"), Do("obs2", "fx", at="weirder", k="question", dur=0.9),
      Scene("beach", at="A-0.08", cam=(260, 1660, 1.0), mode="range", observers=False),
      Cam(400, 1660, 1.06, at="A", dur=1.5, ease="lin"),
      TANK("A-0.08", "crab", -300, x1=330, move=1.6, ease="out", y=GY - 10, L=560, spin=1.0, dust=True),
      Sfx("tank", at="A-0.08", gain=0.45, dur=1.6), Sfx("flail", at="whips-0.1", gain=0.55, dur=1.5),
      Scene("beach", at="spinning-0.06", cam=(700, 1800, 1.9), mode="range", observers=False),
      Cam(760, 1790, 2.05, at="spinning", dur=1.2, ease="lin"),
      TANK("spinning-0.06", "crab", 120, x1=200, move=1.3, ease="linear", y=GY - 10, L=560, spin=1.0),
      Sfx("flail", at="spinning-0.06", gain=0.6, dur=1.2),
      Scene("beach", at=A(T_W3M), cam=(300, 1660, 0.95), mode="range", observers=False),
      Cam(620, 1650, 1.0, at="blowing", dur=2.6, ease="lin"),
      TANK(A(T_W3M), "crab", -150, x1=760, move=2.7, ease="linear", y=GY - 10, L=520, spin=1.0, dust=True),
      M("mines", cam=True, at=A(T_W3M), pts=[(x, GY + 14) for x in W3M_X], times=W3M_T, size=120),
      *[Sfx("mine", at=A(T_W3M + tm), gain=0.55) for tm in W3M_T],
      Actor("inf1", "uk", -620, GY - 115, 230, at=A(T_W3M), hat=BRODIE, expr="nervous", pose="rifle", hold="rifle"),
      Actor("inf2", "uk", -860, GY - 115, 230, at=A(T_W3M), hat=BRODIE, expr="nervous", pose="rifle", hold="rifle"),
      Do("inf1", "walk", at="before-0.3", x=230, dur=1.5, ease="linear"),
      Do("inf2", "walk", at="before-0.2", x=-30, dur=1.5, ease="linear"),
      Do("inf1", "expr", at="steps", e="happy"), Do("inf2", "expr", at="steps", e="happy"),
      Sfx("flail", at=A(T_W3M), gain=0.45, dur=2.7),
      ),
    # ===================================================================== carpet and bridge
    L("w4",
      Scene("beach", at="A-0.1", trans="whip", cam=(300, 1700, 1.15), mode="range", observers=False, tracks=False),
      Cam(480, 1690, 1.22, at="A", dur=1.8, ease="lin"),
      TANK("A-0.1", "bobbin", -250, x1=420, move=1.9, ease="out", y=GY - 10, L=560),
      Sfx("tank", at="A-0.1", gain=0.45, dur=1.9), Sfx("unroll", at="rolls", gain=0.5, dur=1.3),
      Punch(0.05, at="carpet"),
      Scene("beach", at="One-0.1", cam=(560, 1680, 1.05), mode="range", observers=False, tracks=False),
      Cam(600, 1670, 1.1, at="One", dur=1.5, ease="lin"),
      M("seawall", cam=True, at="One-0.1", x=700, y=GY + 10, w=230, h=230),
      TANK("One-0.1", "sbg", 300, y=GY + 10, L=600, drop=[WT("w4", "bridge") - 0.55 - (WT("w4", "One") - 0.1), 0.55]),
      Shake(10, at="bridge", dur=0.3), Sfx("girder", at="bridge", gain=0.6),
      M("blast", cam=True, at="bridge", dur=1.4, x=930, y=1655, size=70, col="#c9bfae", flash=False),
      ),
    # ===================================================================== the flying dustbin
    L("w5",
      Scene("beach", at="And-0.1", trans="zoompunch", cam=(470, 1600, 1.35), mode="range", observers=False),
      Cam(520, 1590, 1.42, at="And", dur=1.0, ease="lin"),
      TANK("And-0.1", "avre", 260, y=GY + 10, L=640, fire=WT("w5", "fires") - (WT("w5", "And") - 0.1)),
      M("dustbin", cam=True, at="fires", dur=0.35, x0=516, y0=1555, x1=1400, y1=1300, arc=60, size=50, spin=600),
      Sfx("petard", at="fires", gain=0.8), Shake(12, at="fires", dur=0.3),
      Scene("beach", at="forty-pound-0.08", cam=(540, 1250, 1.1), mode="range", observers=False),
      M("dustbin", cam=True, at="forty-pound-0.08", dur=1.0, x0=-120, y0=1360, x1=1120, y1=1150, arc=80, size=140,
        spin=180, rot0=-20),
      Sfx("bomb_whistle", at="forty-pound", gain=0.45, dur=0.8),
      Scene("beach", at="bomb-0.06", cam=(640, 1660, 1.1), mode="range", observers=False),
      M("pillbox", cam=True, at="bomb-0.06", x=780, y=GY - 20, size=230, hit=0.36),
      M("dustbin", cam=True, at="bomb-0.06", dur=0.36, x0=-150, y0=1450, x1=660, y1=1720, arc=90, size=55, spin=600),
      M("blast", cam=True, at="bomb-0.06", x=680, y=1700, size=190, concrete=True, delay=0.36),
      Shake(16, at="bomb+0.3", dur=0.4), Sfx("boom", at="bomb+0.3", gain=0.7), Fx("flash", at="bomb+0.3", dur=0.15, a=0.5),
      Scene("beach", at="nicknamed-0.08", trans="whip", cam=(540, 1560, 1.05), mode="range", observers=False),
      Cam(540, 1520, 1.1, at="nicknamed", dur=1.6, ease="lin"),
      Actor("obs1", "uk", 330, CY, 300, at="nicknamed-0.08", hat=BRODIE, expr="laugh", pose="point_up"),
      Actor("obs2", "uk", 760, CY, 300, at="nicknamed-0.08", hat=BRODIE, expr="laugh", pose="cheer", facing=-1),
      Do("obs1", "look", at="nicknamed", x=0.4, y=-0.9), Do("obs2", "look", at="nicknamed", x=-0.4, y=-0.9),
      M("wingbin", cam=True, at="flying-0.3", dur=1.5, x0=-250, y0=1080, x1=1350, y1=900, size=170),
      Sfx("whoosh", at="flying-0.2", gain=0.5), Sfx("boing", at="dustbin", gain=0.35),
      Do("obs1", "hop", at="dustbin"),
      ),
    # ===================================================================== Hobart's Funnies (title)
    L("w6",
      Scene("yard", at="Soldiers-0.1", trans="whip", cam=(-260, 1600, 0.95)),
      Music("epic", at="Soldiers-0.1"),
      Cam(1000, 1600, 0.95, at="Soldiers", dur=2.2, ease="io"),
      TANK("Soldiers-0.1", "dd", -900, y=GY - 50, L=440, screen=1.0),
      TANK("Soldiers-0.1", "crab", -380, y=GY - 50, L=440, spin=0.5),
      TANK("Soldiers-0.1", "bobbin", 140, y=GY - 50, L=440),
      TANK("Soldiers-0.1", "avre", 660, y=GY - 50, L=440),
      TANK("Soldiers-0.1", "sbg", 1180, y=GY - 50, L=440),
      TANK("Soldiers-0.1", "fascine", 1700, y=GY - 50, L=440),
      Actor("s1", "uk", -640, GY - 90, 260, at="Soldiers-0.1", hat=BRODIE, expr="laugh", pose="point"),
      Actor("s2", "uk", 420, GY - 90, 260, at="Soldiers-0.1", hat=BRODIE, expr="laugh", pose="belly", facing=-1),
      hob("Soldiers-0.1", x=1420, y=GY - 100, size=280, expr="smug", pose="cross", facing=-1),
      M("title", at="Hobart's-0.08", dur=1.4, text="HOBART'S FUNNIES", y=330, size=112, font="cap", gold=GOLD),
      ),
    # ===================================================================== the Americans take one
    L("a1",
      Scene("yard", at="The-0.08", cam=(280, 1620, 1.05)),
      Music("tiptoe", at="The-0.08"),
      TANK("The-0.08", "crab", -260, y=GY - 50, L=460, spin=0.0),
      TANK("The-0.08", "avre", 330, y=GY - 50, L=460),
      TANK("The-0.08", "dd", 900, y=GY - 50, L=460, screen=1.0),
      Actor("us", "usa48", -500, GY - 100, 300, at="The-0.08", hat=M1, hold="papers", pose="hold", expr="suspicious",
            voice="usa", bubble=True, bubble_color=US_C, bubble_name="USA"),
      hob("The-0.08", x=1150, y=GY - 100, size=280, expr="suspicious", pose="cross", facing=-1),
      Do("us", "walk", at="The", x=140, dur=1.0),
      Do("us", "look", at="looked", x=0.4, y=-0.7),
      Do("us", "walk", at="them", x=640, dur=0.9),
      Cam(720, 1620, 1.1, at="looked", dur=1.7, ease="io"),
      Do("us", "expr", at="just", e="happy"), Do("us", "hold", at="one", prop=None), Do("us", "pose", at="one", p="point"),
      Punch(0.05, at="one"),
      ),
    L("a2",
      Cam(820, 1600, 1.3, at="We'll-0.1", dur=0.3, ease="out"),
      Do("us", "expr", at="We'll", e="smug"), Do("us", "look", at="We'll", x=0.9, y=-0.2),
      Do("us", "pose", at="Thanks", p="wave"), Do("us", "hop", at="Thanks"),
      Do("hob", "expr", at="Thanks", e="embarrassed"), Do("hob", "pose", at="Thanks", p="shrug"),
      ),
    # ===================================================================== D-Day
    L("d1",
      Scene("map", at="June-0.12", trans="whip", cam=framed(-0.9, 50.35, 4.4, 900)),
      Music("action", at="June-0.12"),
      CHIP("6 JUNE 1944", "June", dur=2.6, y=230, icon="cal"),
      Cam(*framed(-0.75, 50.0, 3.3, 900), at="June", dur=2.0, ease="lin"),
      M("route", cam=True, at="June", dur=3.0, pts=[(-1.15, 50.7), (-1.0, 50.15), (-0.7, 49.55)], n=5, travel=2.4,
        kinds=["destroyer", "cruiser"], icon_size=0.9),
      M("route", cam=True, at="June+0.2", dur=2.8, pts=[(-0.55, 50.75), (-0.5, 50.2), (-0.45, 49.5)], n=5, travel=2.3,
        kinds=["cruiser", "destroyer"], icon_size=0.9),
      M("route", cam=True, at="June+0.35", dur=2.65, pts=[(0.25, 50.8), (0.05, 50.2), (-0.25, 49.45)], n=4, travel=2.2,
        kinds=["destroyer"], icon_size=0.9),
      Sfx("horn_big", at="sixth", gain=0.35), Sfx("waves", at="June", gain=0.3, dur=2.5),
      Cam(*framed(-0.55, 49.37, 1.2, 900), at="forty-four-0.1", dur=0.9, ease="io"),
      M("label", cam=True, at="forty-four", dur=1.2, lon=-0.45, lat=49.17, text="NORMANDY", size=64, color=WHITE),
      Scene("bunker", at="A-0.1", trans="zoompunch", cam=(520, 1560, 1.15)),
      Cam(470, 1530, 1.3, at="looks", dur=1.0, ease="io"),
      Actor("ger", "fieldgrey", 290, CY - 30, 340, at="A-0.1", hat=STAHL, expr="neutral"),
      Do("ger", "look", at="A", x=0.9, y=-0.4),
      Do("ger", "hold", at="looks", prop="binoculars"), Do("ger", "pose", at="looks", p="binoc"),
      ),
    L("d2",
      Scene("sea", at="Tanks-0.1", cam=(540, 1450, 1.0), dawn=True, wl=2900, coast=False),
      TANK("Tanks-0.1", "dd", 160, x1=260, move=1.0, ease="linear", y=1420 + 54, L=180, screen=1.0, floating=True,
           bob=2, speed=40, water=dict(h=150, col="#6f879b")),
      TANK("Tanks-0.1", "dd", 640, x1=760, move=1.0, ease="linear", y=1530 + 75, L=260, screen=1.0, floating=True,
           bob=3, speed=40, water=dict(h=150, col="#6a8296"), phase=0.6),
      TANK("Tanks-0.1", "dd", 280, x1=420, move=1.0, ease="linear", y=1680 + 110, L=380, screen=1.0, floating=True,
           bob=4, speed=40, water=dict(h=150, col="#627a8f"), phase=1.2),
      M("binoc", at="Tanks-0.1", dur=WT("d2", "Swimming") - WT("d2", "Tanks") + 0.06, r=430, y=900),
      Scene("bunker", at="Swimming-0.06", cam=(295, CY + 20, 1.75)),
      Actor("ger", "fieldgrey", 290, CY - 30, 340, at="Swimming-0.06", hat=STAHL, expr="shock", pose="binoc",
            hold="binoculars"),
      Do("ger", "take", at="Swimming", e="panic"), Do("ger", "hold", at="Swimming+0.25", prop=None),
      Do("ger", "pose", at="Swimming+0.25", p="head_hold"),
      Shake(8, at="Swimming", dur=0.25),
      ),
    L("d3",
      Scene("beach", at="One-0.1", trans="whip", cam=(380, 1640, 1.15), mode="dday"),
      Cam(560, 1650, 1.2, at="One", dur=1.7, ease="lin"),
      TANK("One-0.1", "crab", -200, x1=420, move=1.75, ease="linear", y=GY - 10, L=560, spin=1.0, dust=True),
      TANK("One-0.1", "dd", 1060, y=GY - 130, L=380, screen=0.0, phase=0.4),
      Sfx("flail", at="One-0.1", gain=0.55, dur=1.8), Sfx("tank", at="One-0.1", gain=0.35, dur=1.8),
      Scene("beach", at=A(T_D3M), cam=(300, 1650, 0.95), mode="dday"),
      Cam(780, 1650, 1.0, at="Mines", dur=2.8, ease="lin"),
      TANK(A(T_D3M), "crab", -200, x1=900, move=2.85, ease="linear", y=GY - 10, L=520, spin=1.0, dust=True),
      M("mines", cam=True, at=A(T_D3M), pts=[(x, GY + 14) for x in D3M_X], times=D3M_T, size=88, seed=10),
      *[Sfx("mine", at=A(T_D3M + tm), gain=0.55) for tm in D3M_T],
      Actor("inf3", "uk", -560, GY - 115, 230, at=A(T_D3M), hat=BRODIE, expr="determined", pose="rifle", hold="rifle"),
      Actor("inf4", "uk", -800, GY - 115, 230, at=A(T_D3M), hat=BRODIE, expr="determined", pose="rifle", hold="rifle"),
      Do("inf3", "walk", at="front", x=330, dur=1.6, ease="linear"),
      Do("inf4", "walk", at="front+0.1", x=90, dur=1.6, ease="linear"),
      Sfx("flail", at=A(T_D3M), gain=0.45, dur=2.8),
      ),
    # ===================================================================== the trick (top-down diagram)
    L("k1",
      Scene("paper", at="Here's-0.12", trans="whip", cam=(540, 940, 1.0)),
      Music("tiptoe", at="Here's-0.12"),
      Cam(540, 960, 1.06, at="Here's", dur=6.4, ease="lin"),
      M("fieldplan", cam=True, at="Here's-0.12", rect=(140, 380, 940, 1480), lane=(380, 700), tank_s=170,
        mines=[(560, 1010), (450, 1250), (640, 760), (500, 560), (250, 900), (820, 1200), (840, 600), (260, 1330)],
        xray=[WT("k1", "buried") - T_K1, 0.45, 560, 1010, 150], xray_hold=1.0,
        crab=[WT("k1", "flail") - T_K1, 2.9]),
      M("callout", at="buried+0.3", dur=1.1, tx=560, ty=1000, text="BURIED MINE", lx=790, ly=560, size=56, color=GOLD),
      Sfx("sonar_soft", at="buried", gain=0.4),
      Sfx("flail", at="flail", gain=0.4, dur=2.9),
      *[Sfx("mine", at=A(WT("k1", "flail") + 2.9 * (1480 + 120 - (my + 170)) / (1480 + 120 - 340) + 0.02), gain=0.4)
        for my in (1250, 1010, 760, 560)],
      ),
    # ===================================================================== the Lego analogy
    L("k2",
      Scene("room", at="Ever-0.12", trans="whip", cam=(620, 1640, 1.12), light=0.0),
      Cam(480, 1690, 1.2, at="walked", dur=1.9, ease="lin"),
      Actor("you", "uk", 1000, CY, 300, at="Ever-0.12", expr="nervous", pose="hands_up"),
      Do("you", "walk", at="Ever", x=660, dur=1.5, steps=6, ease="linear"),
      M("bricks", cam=True, at="Ever-0.12", n=26, x0=-60, x1=560, y0=1800, y1=2150, lit=0.3, size=70),
      Sfx("tick", at="dark", gain=0.3),
      Scene("room", at="Lego-0.1", cam=(470, 1850, 1.45), light=0.0),
      M("bricks", cam=True, at="Lego-0.1", n=26, x0=-60, x1=560, y0=1800, y1=2150, lit=1.0, size=70),
      M("torch", cam=True, at="Lego-0.1", x=760, y=1520, ang=150, len=950),
      Actor("you", "uk", 660, CY, 300, at="Lego-0.1", expr="panic", pose="hands_up"),
      Do("you", "take", at="Lego", e="panic"),
      Sfx("bricks", at="Lego", gain=0.5),
      Scene("room", at="You'd-0.1", cam=(560, 1700, 1.05), light=1.0),
      M("bricks", cam=True, at="You'd-0.1", n=26, x0=-60, x1=560, y0=1800, y1=2150, lit=1.0, size=70,
        sweep=[0.25, 1.5, -100, 760]),
      M("sweepfx", cam=True, at="You'd-0.1", sweep=[0.25, 1.5, -100, 760], y=2000),
      Actor("you", "uk", -250, CY, 300, at="You'd-0.1", expr="determined", pose="hold", hold="broom"),
      Do("you", "walk", at="You'd+0.15", x=600, dur=1.5, ease="io"),
      Do("you", "expr", at="floor", e="proud"),
      Sfx("sweep", at="sweep", gain=0.5, dur=1.4), Sfx("bricks", at="sweep+0.3", gain=0.4),
      Scene("beach", at="Same-0.1", trans="whip", cam=(620, 1780, 1.6), mode="range", observers=False),
      TANK("Same-0.1", "crab", 100, x1=180, move=1.2, ease="linear", y=GY - 10, L=560, spin=1.0),
      Sfx("flail", at="Same-0.1", gain=0.5, dur=1.1),
      ),
    # ===================================================================== British and Canadian beaches
    L("k3",
      Scene("map", at="On-0.12", trans="whip", cam=framed(-0.6, 49.4, 1.3, 860)),
      Music("epic", at="On-0.12"),
      Cam(*framed(-0.42, 49.33, 0.72, 860), at="On", dur=1.6, ease="io"),
      M("flagpin", cam=True, at="British", dur=3.3, lon=GOLD_B[0], lat=GOLD_B[1], flag="uk", label="GOLD", side="left",
        size=100),
      M("flagpin", cam=True, at="British+0.15", dur=3.2, lon=SWORD[0], lat=SWORD[1], flag="uk", label="SWORD",
        side="right", size=100),
      M("flagpin", cam=True, at="Canadian", dur=2.7, lon=JUNO[0], lat=JUNO[1], flag="canada44", label="JUNO",
        side="above", size=100),
      Sfx("flag_plant", at="British", gain=0.4), Sfx("flag_plant", at="Canadian", gain=0.4),
      *[M("tankrun", cam=True, at="Funnies-0.15", dur=1.5, pts=[(b[0] + 0.01, 49.43), (b[0], b[1] - 0.004), (b[0] - 0.006, b[1] - 0.08)], n=3,
          travel=1.35, flail=True, size=40, gap=0.075, trail=GOLD, delay=0.08 * i) for i, b in enumerate((GOLD_B, JUNO, SWORD))],
      Sfx("tank", at="Funnies-0.15", gain=0.35, dur=1.4),
      ),
    # ===================================================================== today
    L("x1",
      Scene("modern", at="Today-0.12", trans="whip", cam=(520, 1640, 1.05)),
      Music("military", at="Today-0.12"),
      Cam(565, 1655, 1.08, at="Today", dur=3.0, ease="lin"),
      CHIP("TODAY", "Today", dur=1.8, y=230, icon="clock"),
      M("gap", cam=True, at="Today-0.12", x0=485, x1=715, y=GY + 10, depth=170),
      TANK("Today-0.12", "titan", -300, x1=180, move=1.6, ease="out", y=GY + 10, L=480,
           drop=[WT("x1", "lay") - 0.1 - (WT("x1", "Today") - 0.12), 0.9]),
      Actor("sol", "uk", 925, GY - 95, 190, at="Today-0.12", hat=HELMET, expr="determined", pose="idle", facing=-1),
      Do("sol", "pose", at="bridges", p="salute"),
      Sfx("tank", at="Today-0.12", gain=0.45, dur=2.0), Sfx("girder", at="bridges+0.3", gain=0.45),
      Scene("modern", at="clear-0.1", cam=(420, 1660, 1.1)),
      Cam(560, 1660, 1.12, at="clear", dur=1.3, ease="lin"),
      TANK("clear-0.1", "trojan", -200, x1=420, move=1.4, ease="linear", y=GY + 10, L=600, dust=True,
           dust_col="#8a7a58"),
      M("mines", cam=True, at="clear-0.1", pts=[(760, GY + 16)], times=[(760 - 470 + 200) / 620 * 1.4], size=150),
      Sfx("tank", at="clear-0.1", gain=0.4, dur=1.4), Sfx("mine", at=A(WT("x1", "clear") - 0.1 + (760 - 470 + 200) / 620 * 1.4), gain=0.45),
      ),
    # ===================================================================== callback: back to frame 0 (loop)
    L("x2",
      Scene("yard", at="Not-0.1", trans="whip", cam=(420, 1650, 1.3)),
      Music("military", at="Not-0.1"),
      hob("Not-0.1", hat=SIDE, expr="smug", pose="cross"),
      M("tank", cam=True, at="Not-0.1", **HOOK_CRAB),
      Sfx("flail", at="Not-0.1", gain=0.4, dur=2.6),
      Do("hob", "look", at="Not", x=0.4, y=0.1),
      Cam(*FRAME0, at="lance-0.2", dur=0.9, ease="io"),
      Do("hob", "hat", at="corporal-0.1", dur=0.5, lift=1.0, rot=20, swap=list(GEN)),
      Do("hob", "pose", at="corporal+0.15", p="salute"), Do("hob", "expr", at="corporal+0.15", e="proud"),
      Sfx("ding", at="corporal+0.15", gain=0.4),
      ),
]
