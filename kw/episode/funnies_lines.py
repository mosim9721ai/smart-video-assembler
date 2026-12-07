"""Hobart's Funnies: a sacked tank general becomes a Home Guard lance corporal, then builds D-Day's strangest tanks.
Story format modelled on a reference Short (absurd hook -> pushback -> "it gets weirder" -> nickname -> sceptic ->
enemy POV -> diagram -> everyday analogy -> payoff -> callback). Sourcing: research/funnies_facts.md
"""

ID = "funnies"
TITLE = "Hobarts_Funnies"

LINES = [
    ("h1",  "N",        "He was a British tank general. Then, at the start of World War Two, he became a lance corporal.", 0.10),
    ("h2",  "official", "Your ideas are too strange, General. Retire.", 0.12),
    ("h3",  "N",        "So Percy Hobart went home, and joined his village Home Guard.", 0.06),
    ("h4",  "N",        "Until Winston Churchill heard about it.", 0.04),
    ("h5",  "churchill", "Bring that man back!", 0.20),
    ("w1",  "N",        "In nineteen forty-three, he got a strange job: crack Hitler's beach defences.", 0.08),
    ("w2",  "N",        "So he built a tank that swims.", 0.12),
    ("w3",  "N",        "And it gets weirder. A tank that whips the ground with spinning chains, blowing up mines before anyone steps on them.", 0.10),
    ("w4",  "N",        "A tank that rolls out its own carpet. One that drops a bridge.", 0.06),
    ("w5",  "N",        "And one that fires a forty-pound bomb, nicknamed the flying dustbin.", 0.14),
    ("w6",  "N",        "Soldiers called them Hobart's Funnies.", 0.12),
    ("a1",  "N",        "The Americans looked at them, and took just one.", 0.04),
    ("a2",  "usa",      "We'll take the swimming one. Thanks.", 0.22),
    ("d1",  "N",        "June sixth, nineteen forty-four. A German gunner looks out of his bunker.", 0.06),
    ("d2",  "german",   "Tanks? Swimming?!", 0.10),
    ("d3",  "N",        "One is whipping the sand. Mines go off in front of it, one after another.", 0.18),
    ("k1",  "N",        "Here's the trick. You can't see a buried mine. The flail doesn't need to. It hits every inch of ground first.", 0.12),
    ("k2",  "N",        "Ever walked barefoot into a dark room full of Lego? You'd sweep the floor first. Same idea.", 0.18),
    ("k3",  "N",        "On the British and Canadian beaches, the Funnies led the way.", 0.14),
    ("x1",  "N",        "Today, the British Army still has tanks that lay bridges and clear mines.", 0.30),
    ("x2",  "N",        "Not bad for a lance corporal.", 0.70),
]

CAPTION_ALIASES = [
    (("nineteen", "forty-three"), "1943"),
    (("nineteen", "forty-four"), "1944"),
    (("forty-pound",), "40-pound"),
    (("sixth",), "6th"),
]

KEYWORDS = set()

SPEAKERS = {
    "official":  ("War Office", "London"),
    "churchill": ("Winston Churchill", "Prime Minister"),
    "usa":       ("USA", "1944"),
    "german":    ("German gunner", "Atlantic Wall"),
}

VOICES = {
    "N":         ("am_michael", 1.12),
    "official":  ("bm_daniel",  1.02),
    "churchill": ("bm_lewis",   0.92),
    "usa":       ("am_puck",    1.06),
    "german":    ("am_fenrir",  1.04),
}
