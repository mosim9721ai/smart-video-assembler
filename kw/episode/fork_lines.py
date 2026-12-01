"""Operation Fork: the friendliest invasion of World War Two (10 May 1940).

Fact notes (full sourcing in research/fork_facts.md):
- 9 Apr 1940: Germany occupies Denmark, which ran Iceland's foreign affairs.
- Iceland was neutral, had no army (Wikipedia infobox: 60 police; 300 reservists) and declined Britain's
  invitation to join the Allies.
- Force Sturges: 746 Royal Marines (Col. Robert Sturges); cruisers Berwick and Glasgow, destroyers Fearless
  and Fortune; left Greenock 04:00, 8 May 1940. Inexperienced, partly trained, most of them seasick.
- The Walrus scout plane circled Reykjavik and alerted everyone, including German consul Werner Gerlach,
  who burned his papers in the bathtub.
- About 05:00, Fearless (about 400 marines) approached the harbour, where a crowd had gathered.
  Consul Gerald Shepherd: "Would you mind getting the crowd to stand back a bit so that the soldiers can get
  off the destroyer?" Policeman: "Certainly." (Spectator, Hakai Magazine)
- No resistance. Gerlach insisted Iceland was neutral and was reminded that Denmark had been too.
- That evening the government protested a "flagrant violation" of neutrality; PM Hermann Jonasson asked
  people on the radio to treat the troops as guests.
- 7 Jul 1941: US forces took over, months before the US entered the war (Dec 1941).
- The occupation built roads, harbours and airfields; "Bretavinnan" ended unemployment; some call it
  "blessad stridid", the blessed war. Iceland was a founding member of NATO in 1949 and still has no army.
"""

ID = "fork"
TITLE = "The_Friendliest_Invasion"

# (id, speaker, spoken text, pause after in seconds)
LINES = [
    ("h1",  "N",        "May nineteen forty. British warships invade a neutral country.", 0.22),
    ("h2",  "N",        "And the local police politely hold back the crowd… so the invaders can get off the boat.", 0.40),
    ("t1",  "N",        "This is the friendliest invasion of World War Two.", 0.35),
    ("c1",  "N",        "April nineteen forty. Germany occupies Denmark, which ran Iceland's foreign affairs.", 0.30),
    ("c2",  "N",        "Suddenly, Iceland was alone. No army. Just a few dozen police officers.", 0.25),
    ("c3",  "N",        "Britain feared Germany would grab it first, and asked Iceland to join the Allies.", 0.22),
    ("c4",  "jonasson", "No thanks. We're neutral.", 0.35),
    ("e1",  "N",        "So Britain sent two cruisers, two destroyers, and seven hundred and forty-six Royal Marines.", 0.22),
    ("e2",  "N",        "Most were barely trained… and spent the voyage seasick.", 0.30),
    ("e3",  "sturges",  "Remember, men. Total surprise!", 0.30),
    ("e4",  "N",        "Then their own scout plane circled over Reykjavik, and alerted everyone. Even the German consul.", 0.18),
    ("e5",  "gerlach",  "British ships?! Burn everything!", 0.25),
    ("e6",  "N",        "He rushed home and burned his secret papers… in the bathtub.", 0.38),
    ("e7",  "N",        "Around five in the morning, a destroyer full of marines reached the harbour. A crowd was waiting.", 0.25),
    ("e8",  "shepherd", "Would you mind getting the crowd to stand back a bit, so the soldiers can get off?", 0.25),
    ("e9",  "police",   "Certainly.", 0.40),
    ("e10", "N",        "And that was the entire battle.", 0.38),
    ("e11", "N",        "Then the marines reached the German consulate.", 0.15),
    ("e12", "gerlach",  "This is outrageous! Iceland is neutral!", 0.20),
    ("e13", "officer",  "So was Denmark.", 0.40),
    ("e14", "N",        "That evening, Prime Minister Hermann Jonasson went on the radio.", 0.18),
    ("e15", "jonasson", "We protest this flagrant violation of our neutrality. But please… treat the soldiers as guests.", 0.35),
    ("e16", "N",        "In nineteen forty-one, American troops took over… months before the US even joined the war.", 0.25),
    ("e17", "N",        "Their bases brought roads, harbours, airfields and jobs. Some Icelanders even call it the blessed war.", 0.30),
    ("e18", "N",        "Today, Iceland is a founding member of NATO… and still has no army.", 0.30),
    ("e19", "N",        "And the whole invasion began with one polite word…", 0.15),
    ("e20", "police",   "Certainly.", 0.40),
    ("e21", "N",        "If an army showed up at your harbour… would you say certainly?", 0.60),
]

# Caption display: spoken word runs that show as a single token on screen.
CAPTION_ALIASES = [
    (("nineteen", "forty-one"), "1941"),
    (("nineteen", "forty"), "1940"),
    (("seven", "hundred", "and", "forty-six"), "746"),
    (("Reykjavik",), "Reykjavík"),
    (("Jonasson",), "Jónasson"),
]

# Words highlighted yellow in captions (lower-case, punctuation stripped).
KEYWORDS = {
    "neutral", "police", "politely", "invaders", "friendliest", "invasion", "denmark", "alone", "army",
    "germany", "allies", "746", "seasick", "surprise", "plane", "consul", "bathtub", "destroyer",
    "crowd", "certainly", "entire", "battle", "outrageous", "flagrant", "guests", "american",
    "blessed", "nato", "1940", "1941", "burn", "everything", "reykjavík", "jónasson", "iceland",
    "iceland's", "marines", "war",
}

# Speaker tag (name + role) shown under captions on character lines.
SPEAKERS = {
    "jonasson": ("Hermann Jónasson", "Prime Minister of Iceland"),
    "sturges":  ("Col. Robert Sturges", "Royal Marines"),
    "gerlach":  ("Werner Gerlach", "German consul"),
    "shepherd": ("Gerald Shepherd", "British consul"),
    "police":   ("Reykjavík policeman", "Iceland"),
    "officer":  ("British officer", "Royal Marines"),
}

# Kokoro voices: narrator warm + energetic; each character clearly different.
VOICES = {
    "N":        ("af_heart",  1.10),
    "jonasson": ("am_michael", 0.94),
    "sturges":  ("bm_fable",  1.02),
    "gerlach":  ("am_fenrir", 1.14),
    "shepherd": ("bm_lewis",  0.95),
    "police":   ("am_onyx",   0.88),
    "officer":  ("bm_george", 0.98),
}
