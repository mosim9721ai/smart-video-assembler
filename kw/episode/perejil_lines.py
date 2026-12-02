"""The Battle for Parsley Island (Perejil Island crisis, July 2002). Sourcing: research/perejil_facts.md

- Perejil = parsley. About 15 ha, 250 m off Morocco, 8 km from Ceuta. Only goats grazed there.
- 11 Jul 2002: a dozen Moroccan soldiers landed with tents, a radio and a flag; later six marines held it.
- Morocco said it was monitoring illegal immigration. EU and NATO backed Spain; the Arab League backed Morocco.
- Spain deployed a frigate, three corvettes and a submarine. Defence Minister Trillo: "Al alba y con tiempo duro
  de levante". 28 commandos landed by helicopter (Operation Romeo-Sierra). No resistance, not a shot.
- Prisoners flown to Ceuta, then taken to the Moroccan border.
- Colin Powell spent his Saturday on the phone, at least 14 calls, and reportedly called it "a stupid little island".
- Deal: everyone leaves; the island stays unoccupied, claimed by both.
"""

ID = "perejil"
TITLE = "The_Battle_of_Parsley_Island"

LINES = [
    ("h1",  "N",      "Spain sent warships. Helicopters. Even a submarine…", 0.10),
    ("h2",  "N",      "…to capture this. A rock with six soldiers… and some goats.", 0.30),
    ("t1",  "N",      "This is the battle for Parsley Island. Yes… parsley.", 0.30),
    ("c1",  "N",      "Perejil is Spanish for parsley. It's a tiny rock, just two hundred and fifty metres off Morocco.", 0.15),
    ("c2",  "N",      "Spain controls it. Morocco claims it. Nobody lives there… except goats.", 0.25),
    ("c3",  "N",      "July eleventh, two thousand and two. A dozen Moroccan soldiers land, with tents, a radio… and a flag.", 0.15),
    ("c4",  "guard",  "Wait… is that a flag?!", 0.15),
    ("c5",  "moro",   "Relax! We're just watching for illegal migrants.", 0.25),
    ("e1",  "N",      "Spain did not relax.", 0.20),
    ("e2",  "N",      "Europe backed Spain. The Arab League backed Morocco. All over one rock.", 0.15),
    ("e3",  "N",      "Spain sent a frigate, three corvettes, and a submarine. For an island you can cross in minutes.", 0.15),
    ("e3b", "N",      "And ran the whole thing from an amphibious assault ship.", 0.15),
    ("e4",  "N",      "Then the defence minister announced the plan.", 0.10),
    ("e5",  "trillo", "At dawn, with harsh easterly winds!", 0.25),
    ("e6",  "N",      "Helicopters roared in. Twenty-eight elite commandos. Operation Romeo-Sierra!", 0.15),
    ("e6b", "N",      "Against six marines… and their tents.", 0.20),
    ("e7",  "N",      "They stormed the island at full speed…", 0.05),
    ("e8",  "moro",   "Okay, okay! We give up!", 0.25),
    ("e9",  "N",      "Not a single shot. The Moroccans got a helicopter ride to Ceuta… and a lift back to the border.", 0.20),
    ("e10", "N",      "Spain had won. The goats were not impressed.", 0.35),
    ("e11", "N",      "But two countries were still furious. Over parsley.", 0.15),
    ("e12", "N",      "So the US Secretary of State, Colin Powell, spent his whole Saturday on the phone.", 0.10),
    ("e13", "N",      "At least fourteen calls… for a rock.", 0.20),
    ("e14", "N",      "He reportedly called it… a stupid little island.", 0.35),
    ("e15", "N",      "The deal? Everybody leaves. Nobody gets the island.", 0.20),
    ("e15b", "N",     "Spanish troops pulled out. Moroccan troops stayed away.", 0.15),
    ("e16", "N",      "Today, it's still empty. And still claimed by both sides.", 0.20),
    ("e17", "N",      "Which means the real winners… were the goats.", 0.30),
    ("e18", "N",      "Would you send a submarine… for parsley?", 0.70),
]

CAPTION_ALIASES = [
    (("two", "hundred", "and", "fifty"), "250"),
    (("two", "thousand", "and", "two"), "2002"),
    (("Twenty-eight",), "28"),
    (("fourteen",), "14"),
]

KEYWORDS = {
    "spain", "warships", "helicopters", "submarine", "rock", "goats", "parsley", "perejil", "morocco",
    "tiny", "250", "2002", "flag", "relax", "migrants", "europe", "arab", "league", "frigate", "corvettes",
    "dawn", "winds", "28", "commandos", "romeo-sierra", "storm", "stormed", "give", "up", "shot", "ceuta",
    "border", "won", "impressed", "furious", "powell", "phone", "14", "stupid", "little", "island",
    "nobody", "empty", "winners", "minutes", "soldiers", "amphibious", "assault", "ship", "tents", "marines",
}

SPEAKERS = {
    "guard":  ("Guardia Civil officer", "Spain"),
    "moro":   ("Moroccan marine", "Morocco"),
    "trillo": ("Federico Trillo", "Defence Minister of Spain"),
}

VOICES = {
    "N":      ("af_heart",  1.12),
    "guard":  ("am_puck",   1.12),
    "moro":   ("am_eric",   1.10),
    "trillo": ("bm_george", 1.00),
}
