"""The Cod Wars (Iceland vs UK, 1958-1976). Sourcing: research/cod_facts.md

- 1958: Iceland 4 -> 12 nm; Royal Navy protects trawlers; Iceland has a handful of small coast guard ships; 1961 UK accepts.
- 1972: 50 nm; net cutters snap trawl cables; rammings. 1973: one Icelandic engineer killed (only death).
- Nov 1975: 200 nm; rammings; Iceland threatens to leave NATO / close Keflavik; Feb 1976 ties cut; June 1976 UK accepts.
- UK fishing towns (Hull, Grimsby) devastated, thousands of jobs lost. 1982 UNCLOS: 200-nm zones become the standard.
"""

ID = "cod"
TITLE = "The_Cod_Wars"

LINES = [
    ("h1",  "N",       "A country with no army took on the Royal Navy… three times.", 0.12),
    ("h2",  "N",       "Its secret weapon? Giant clippers… for fishing nets.", 0.35),
    ("t1",  "N",       "These are the Cod Wars. Iceland versus Britain… over fish.", 0.30),
    ("c1",  "N",       "Iceland lived from the sea. And British trawlers fished right off its coast.", 0.15),
    ("c2",  "N",       "So in nineteen fifty-eight, Iceland pushed its fishing limit from four miles… to twelve.", 0.15),
    ("c3",  "admiral", "Twelve miles? Never!", 0.25),
    ("c4",  "N",       "Britain sent the Royal Navy to guard its trawlers. Iceland had a handful of small coast guard ships.", 0.15),
    ("c5",  "N",       "Three years later, Britain gave in. Twelve miles it was.", 0.30),
    ("e1",  "N",       "In nineteen seventy-two, Iceland went further. Fifty miles.", 0.15),
    ("e2",  "N",       "And this time, it had a new weapon: net cutters.", 0.10),
    ("e3",  "N",       "Towed behind coast guard ships, they snapped the trawlers' cables… and the nets were lost.", 0.15),
    ("e4",  "skipper", "Oi! That was my net!", 0.30),
    ("e5",  "N",       "Ships rammed each other like bumper cars.", 0.25),
    ("e6",  "N",       "In nineteen seventy-three, an Icelandic engineer died repairing damage after a collision. The only death of the Cod Wars.", 0.40),
    ("e7",  "N",       "Another deal followed. Then, in nineteen seventy-five… two hundred miles.", 0.20),
    ("e8",  "N",       "Britain sent frigates. The ramming got worse.", 0.15),
    ("e9",  "N",       "So Iceland played its trump card: NATO.", 0.10),
    ("e10", "N",       "Iceland hosted a key NATO base, right in the middle of the North Atlantic.", 0.10),
    ("e11", "iceland", "Leave our fish… or we leave NATO.", 0.30),
    ("e12", "N",       "In February nineteen seventy-six, Iceland cut diplomatic ties with Britain.", 0.15),
    ("e13", "N",       "Four months later, Britain accepted the two-hundred-mile zone.", 0.30),
    ("e14", "N",       "For British fishing towns like Hull and Grimsby, it was a disaster. Thousands lost their jobs.", 0.35),
    ("e15", "N",       "But Iceland's idea went global. Since nineteen eighty-two, every coastal country can claim two hundred miles of sea.", 0.15),
    ("e16", "N",       "This is the world's ocean map today.", 0.25),
    ("e17", "N",       "A tiny country with no army… helped redraw the oceans of the world.", 0.30),
    ("e18", "N",       "Who was right: Iceland… or Britain?", 0.70),
]

CAPTION_ALIASES = [
    (("nineteen", "fifty-eight"), "1958"),
    (("nineteen", "seventy-two"), "1972"),
    (("nineteen", "seventy-three"), "1973"),
    (("nineteen", "seventy-five"), "1975"),
    (("nineteen", "seventy-six"), "1976"),
    (("nineteen", "eighty-two"), "1982"),
    (("two", "hundred"), "200"),
    (("two-hundred-mile",), "200-mile"),
]

# Premium captions: no per-keyword colours (single accent on the active word only).
KEYWORDS = set()

SPEAKERS = {
    "admiral": ("Royal Navy admiral", "United Kingdom"),
    "skipper": ("British trawler skipper", "Hull"),
    "iceland": ("Government of Iceland", "1976"),
}

VOICES = {
    "N":       ("af_heart",  1.12),
    "admiral": ("bm_george", 1.00),
    "skipper": ("bm_lewis",  1.10),
    "iceland": ("am_onyx",   0.94),
}
