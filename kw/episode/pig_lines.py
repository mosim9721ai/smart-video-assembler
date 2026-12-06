"""The Pig War, San Juan Island 1859: an American farmer shoots a British company's pig; two empires face off.
Sourcing: research/pig_facts.md

- 1846 Oregon Treaty never named the channel: US claims Haro Strait, Britain Rosario Strait; both claim San Juan Island.
- 15 Jun 1859: Lyman Cutlar shoots a Hudson's Bay Company pig in his potato patch. Offers $10; company wants $100.
  British officials threaten to arrest him. Late July: Capt. George Pickett lands with 64 soldiers; proclamation;
  refuses to withdraw. HMS Tribune and more warships; guns aimed at his camp.
- By 31 Aug: 461 Americans, 14 cannons vs 5 British warships, 2,140 men. Rear Adm. Baynes refuses to attack
  ("a squabble about a pig"). Gen. Winfield Scott; joint occupation, ~100 men each, 12 years, no battles.
- 1871 Treaty of Washington -> Kaiser Wilhelm I arbitrates; 21 Oct 1872: Haro Strait, islands to the US.
  Royal Marines leave 25 Nov 1872. Only casualty: the pig. Today rangers raise the Union flag at English Camp daily.
"""

ID = "pig"
TITLE = "The_Pig_War_1859"

LINES = [
    ("h1",  "cutlar",   "Your pig was eating my potatoes!", 0.06),
    ("h2",  "griffin",  "So you shot it?! That'll be one hundred dollars!", 0.06),
    ("h3",  "cutlar",   "Ten dollars. Not a cent more!", 0.22),
    ("h4",  "N",        "One dead pig. Weeks later, warships and cannons were aimed at each other. This is the Pig War.", 0.30),
    ("c1",  "N",        "Eighteen fifty-nine. San Juan Island, right between America and British Vancouver Island.", 0.14),
    ("c2",  "N",        "A treaty split the land, but never said which channel was the border. So both sides claimed the island.", 0.25),
    ("e1",  "N",        "June fifteenth. Farmer Lyman Cutlar found a pig digging up his potatoes. He shot it.", 0.22),
    ("e2",  "N",        "The pig belonged to the British Hudson's Bay Company. Soon, British officials came to his farm.", 0.10),
    ("e3",  "official", "Pay, or we arrest you!", 0.25),
    ("e4",  "N",        "Then the US Army sent Captain George Pickett, with sixty-four soldiers.", 0.08),
    ("p1",  "pickett",  "This island belongs to the United States!", 0.20),
    ("b1",  "N",        "Britain sent warships. Their guns pointed straight at his camp.", 0.08),
    ("b2",  "pickett",  "We are not leaving!", 0.22),
    ("b3",  "N",        "By late August: four hundred sixty-one Americans and fourteen cannons, against five British warships and over two thousand men.", 0.25),
    ("t1",  "N",        "But the British admiral, Robert Baynes, refused to attack.", 0.08),
    ("t2",  "baynes",   "Two great nations at war over a squabble about a pig? No!", 0.25),
    ("t3",  "N",        "America sent General Winfield Scott. Both sides agreed to share the island, about a hundred soldiers each.", 0.18),
    ("t4",  "N",        "For twelve years, two armies shared one island. And there were no battles.", 0.25),
    ("v1",  "N",        "Finally, both agreed to let a judge decide: the German Kaiser, Wilhelm the First.", 0.18),
    ("v2",  "N",        "October, eighteen seventy-two. The border would run through Haro Strait. The islands were American.", 0.12),
    ("v3",  "usa",      "Told you so!", 0.08),
    ("v4",  "uk",       "Fine. We accept.", 0.22),
    ("v5",  "N",        "A month later, the Royal Marines sailed away.", 0.25),
    ("x1",  "N",        "Total casualties of the Pig War: one pig.", 0.35),
    ("x2",  "N",        "And today, American park rangers still raise the British flag at English Camp. Every single day.", 0.30),
    ("cta", "N",        "Ten dollars or a hundred: who was right? Tell me in the comments.", 0.70),
]

CAPTION_ALIASES = [
    (("one", "hundred", "dollars"), "$100"),
    (("ten", "dollars"), "$10"),
    (("eighteen", "fifty-nine"), "1859"),
    (("fifteenth",), "15th"),
    (("sixty-four",), "64"),
    (("four", "hundred", "sixty-one"), "461"),
    (("fourteen",), "14"),
    (("two", "thousand"), "2,000"),
    (("twelve",), "12"),
    (("eighteen", "seventy-two"), "1872"),
]

KEYWORDS = set()

SPEAKERS = {
    "cutlar":   ("Lyman Cutlar", "American farmer"),
    "griffin":  ("Charles Griffin", "Hudson's Bay Co."),
    "official": ("British official", "Vancouver Island"),
    "pickett":  ("Capt. George Pickett", "US Army"),
    "baynes":   ("Rear Adm. Robert Baynes", "Royal Navy"),
    "usa":      ("USA", "1872"),
    "uk":       ("Britain", "1872"),
}

VOICES = {
    "N":        ("am_michael", 1.10),
    "cutlar":   ("am_puck",    1.08),
    "griffin":  ("bm_george",  1.08),
    "official": ("bm_daniel",  1.00),
    "pickett":  ("am_fenrir",  1.00),
    "baynes":   ("bm_fable",   0.94),
    "usa":      ("am_puck",    1.04),
    "uk":       ("bm_george",  0.96),
}
