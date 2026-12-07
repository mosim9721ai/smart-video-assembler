# SPEC — "Seconds Ka Safar"

GOAL:    the viewer feels the gap between million, billion and trillion, and repeats one line:
         "3 zero ka farak = 31 saal".
OUTPUT:  HyperFrames, 1080 x 1920, 30 fps, YouTube Shorts (9:16).
TIME:    31.2 s x 30 = 936 frames. No music bed; SFX clock the cuts.

FACTS (all arithmetic, 1 year = 365.25 days):
  10^6 s  = 11.574 days  -> "11 DIN +13 ghante"   (recap: 11.5 DIN)
  10^9 s  = 31.688 years -> "31 SAAL +8 mahine"   (recap: 31.7 SAAL)
  10^12 s = 31,688 years -> "31,700 SAAL"         (recap: 31,700 SAAL)
  Landmarks as of 2026 (rounded, marked "~"): Taj Mahal completed 1653 (~370 y),
  Great Pyramid ~2560 BCE (~4,500 y), farming begins ~10,000 BCE (~12,000 y).
  31,700 years ago = last glacial period; woolly mammoths alive.

LOOK:    grounds are flat signal fields, no gradients: yellow #FFC83D (hook, million, recap),
         tomato #FF5533 (billion), glacier ice #CFEAF2 -> deep glacier #0F3B52 (trillion).
         Ink #121214 everywhere; tomato is the one accent (the ",000" stamp, stop dots,
         the "31 SAAL" box). Display: League Gothic 400, numerals 170-560 px, tracking 0.
         Lines: Archivo Black 34-96 px. Medium: a charcoal split-flap board (#17181B housing,
         #222327 flaps, #F4EFE2 glyphs, 3 px seam) and paper (calendar page #FBF8F1,
         0 18px 0 rgba(18,18,20,.18) hard shadow). No blur shadows, no grain, no glow.
SAFE:    all words inside x 120-780 / y 288-1248 (Shorts UI), action rail on the right.
OBJECTS: tear-off calendar (tomato binding strip, two ink rings, paper pages, big day number);
         tally marks (5-bar gates, 12 px ink strokes, round caps); a vertical timeline ruler
         (6 px ink spine, minor tick every 100 px = 100 years, major every 1,000);
         a cave-painting mammoth (ochre #F0A93B line art, 9 px round strokes);
         the split-flap board (cells 56 x 88, League Gothic 70 px glyphs).
MOTION:  enter expo.out / power4.out 0.35-0.65 s; camera & floods power2.inOut / power3.inOut;
         exits & zoom-through power3.in, 40-50% shorter than entrances; stamps back.out(1.6);
         word staggers 0.067 s; flap 0.055 s per character, cells 0.035 s apart.
SHOTS:
  S1 0.0-3.6   hook. Frame 0 = thumbnail. 0.30 tomato stamp under ",000" (pop).
               1.70 blur swap "Farak sirf 3 zero ka?" -> "Seconds mein gino."
               3.15 zoom THROUGH the hole of a "0" (scale 1->110, power3.in, whoosh) -> yellow.
  S2 3.6-9.8   million. Header lands large and settles. Calendar pad rises (0.3).
               10 pages tear, accelerating (1.05-2.94, a tick each). "11" stamps (pop),
               "+13 ghante", "Bas ek lambi chhutti." Iris in tomato from the "11" (5.8).
  S3 9.8-15.8  billion. Header per-word blur. "31" rolls on a number wheel while 31 tally
               marks draw on the same ease (typing). Lands with ping, "+8 mahine",
               "Janam se 31st birthday tak." Ice panel whips up (5.62, whoosh).
  S4 15.8-25.8 trillion = PAYOFF. Header arrives from below, blurred -> sharp. Board plate
               drops (2.2). Dive down the ruler with station stops: Taj 370 (3.2),
               Pyramids 4,500 (4.45), Kheti 12,000 (5.75), then the rush to 31,700 (7.4).
               Riser crests and cuts on the landing + bass impact. Deep-glacier flood rises,
               "ICE AGE", mammoth painted on, "Mammoth abhi zinda the."
               9.53 plate grows into the recap board while yellow floods down.
  S5 25.8-31.2 recap board flips row by row (typing). Callback lands:
               "3 ZERO KA FARAK / = 31 SAAL" (pop). Holds ~2.7 s on the answer.
BANNED:  dark void with small floating things; glow, bloom, particles; purple/blue gradients;
         glass cards; cream paper + serif + mono labels; everything centred; fade-and-slide-up
         on every element; titles that drift after landing; corner labels / HUD decoration;
         three cards in a row; docked logo; emoji as icons; synthesized music.
QA:      0.0 (thumbnail reads alone), 3.5 (all yellow = clean zoom-through), 6.8 ("11" page),
         12.4 ("31" + 31 tallies), 19.2 (Taj stop), 23.3 (landing), 24.8 (Ice Age),
         25.85 (board seam S4->S5 matches), 30.9 (end hold).
