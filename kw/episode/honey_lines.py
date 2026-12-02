"""The Honey War (Missouri vs Iowa Territory, 1839). Sourcing: research/honey_facts.md

- Missouri's border ended at "the rapids of the river Des Moines". Sullivan's 1816 line crossed no rapids on the Des
  Moines River; the famous rapids were on the Mississippi. Brown's 1837 survey moved Missouri's claim ~9.5 miles north.
- 1839: Missouri sheriff Uriah "Sandy" Gregory tried to collect taxes in the strip; settlers refused.
- Legend: a Missourian cut down three bee trees and took the honey (NPS says four).
- Iowa sheriff Henry Heffleman arrested Gregory ("usurpation of authority").
- Governors Boggs (Missouri) and Lucas (Iowa Territory) sent militia; ~1,200 Iowans answered, no more than ~500 reached
  camp; each brought his own gun and uniform. Lucas had already been Ohio's governor in the Toledo War.
- Iowa's peace delegation found the Missouri troops had already gone home. Nobody was killed.
- 1849: Missouri v. Iowa, 9-0, Sullivan line; iron markers every 10 miles. Iowa got the strip.
"""

ID = "honey"
TITLE = "The_Honey_War"

LINES = [
    ("h1",  "N",       "Eighteen thirty-nine. Two American armies march to the border… ready for war.", 0.10),
    ("h2",  "N",       "The reason? Three trees… full of honey.", 0.35),
    ("t1",  "N",       "This is the Honey War. Missouri… versus Iowa.", 0.30),
    ("c1",  "N",       "It started with one word in Missouri's border law: rapids.", 0.15),
    ("c2",  "N",       "The border ended at the rapids of the river Des Moines. But which rapids?", 0.15),
    ("c3",  "N",       "Missouri picked rapids up north. Iowa said the rapids were on the Mississippi.", 0.15),
    ("c4",  "N",       "That left a strip of land nine and a half miles wide… claimed by both.", 0.25),
    ("e1",  "N",       "So a Missouri sheriff rode north to collect taxes.", 0.10),
    ("e2",  "gregory", "Tax time, folks! Pay up!", 0.20),
    ("e3",  "N",       "The settlers refused. And legend says a Missourian chopped down three bee trees… and took the honey.", 0.15),
    ("e4",  "settler", "Our honey?!", 0.30),
    ("e5",  "N",       "Then Iowa's sheriff arrested Missouri's sheriff.", 0.10),
    ("e6",  "heff",    "You're under arrest… for being in Iowa.", 0.30),
    ("e6b", "N",       "The official charge? Usurpation of authority.", 0.25),
    ("e7",  "N",       "Missouri called out its militia. Iowa answered with its own.", 0.10),
    ("e7b", "N",       "Over a thousand Iowans answered the call. About five hundred actually made it to camp.", 0.15),
    ("e8",  "N",       "Each Iowan brought his own gun… and his own uniform. Whatever he had.", 0.25),
    ("e9",  "N",       "Iowa's governor, Robert Lucas, had done this before. As governor of Ohio, he'd fought Michigan.", 0.10),
    ("e10", "lucas",   "Not another border war…", 0.30),
    ("e11", "N",       "Hundreds of men camped near the border. Iowa sent a peace delegation south…", 0.10),
    ("e12", "N",       "…and found the Missouri army had already gone home.", 0.20),
    ("e13", "delegate","Hello? Anybody?", 0.35),
    ("e14", "N",       "No battle. Not one person killed. The only casualties? Three bee trees.", 0.30),
    ("e14b", "N",      "And Sheriff Gregory? Set free, once the armies went home.", 0.25),
    ("e15", "N",       "Both sides let the Supreme Court decide.", 0.10),
    ("e16", "N",       "In eighteen forty-nine, the judges voted nine to zero… for Iowa.", 0.20),
    ("e17", "N",       "The border got iron markers every ten miles. Iowa kept the honey land.", 0.25),
    ("e18", "N",       "Two states. Same country. Same flag. Almost a war… over honey.", 0.25),
    ("e19", "N",       "Team Missouri… or Team Iowa? Which side are you on?", 0.70),
]

CAPTION_ALIASES = [
    (("five", "hundred"), "500"),
    (("Eighteen", "thirty-nine"), "1839"),
    (("eighteen", "forty-nine"), "1849"),
]

KEYWORDS = {
    "1839", "1849", "armies", "border", "war", "honey", "trees", "missouri", "iowa", "rapids", "des", "moines",
    "mississippi", "strip", "nine", "miles", "sheriff", "taxes", "refused", "legend", "bee", "arrested", "militia",
    "gun", "uniform", "lucas", "ohio", "michigan", "delegation", "home", "battle", "killed", "casualties",
    "supreme", "court", "zero", "iron", "markers", "same", "flag", "team", "side", "american", "usurpation",
    "authority", "thousand", "hundred", "camp", "free",
}

SPEAKERS = {
    "gregory":  ("Sheriff Uriah Gregory", "Clark County, Missouri"),
    "settler":  ("Iowa settler", "Iowa Territory"),
    "heff":     ("Sheriff Henry Heffleman", "Van Buren County, Iowa"),
    "lucas":    ("Gov. Robert Lucas", "Iowa Territory"),
    "delegate": ("Iowa peace delegate", "Iowa Territory"),
}

VOICES = {
    "N":        ("af_heart",   1.12),
    "gregory":  ("am_fenrir",  1.08),
    "settler":  ("am_puck",    1.10),
    "heff":     ("am_onyx",    0.96),
    "lucas":    ("am_michael", 0.92),
    "delegate": ("am_eric",    1.00),
}
