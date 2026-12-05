"""Dogger Bank 1904: Russia's Baltic Fleet fires on British trawlers, then sails 18,000 miles to Tsushima.
Sourcing: research/dogger_facts.md

- 1904 Russo-Japanese War; Pacific fleet besieged at Port Arthur. Baltic Fleet (Rozhestvensky) leaves Libau 15 Oct 1904.
- 21 Oct: repair ship Kamchatka reports being "attacked on all sides by torpedo boats". Night 21/22 Oct: battleships fire
  on Hull trawlers on the Dogger Bank. Crane sinks; skipper and third hand killed; a third fisherman dies May 1905.
  Russian ships hit each other (Aurora): a sailor and a priest die.
- Britain: 28 battleships ordered to prepare; cruisers shadow the fleet. Inquiry (Paris, report 26 Feb 1905): no torpedo
  boats; Russia pays compensation (figure disputed, not shown).
- Around Africa; Nosy Be ~2 months; Port Arthur fell 2 Jan 1905. Tsushima 27-28 May 1905: fleet destroyed;
  4,000+ Russian dead (4,380-5,045 by source), Japan lost 3 torpedo boats. Admiral wounded and captured. Russia lost.
- Today: statue of skipper George Henry Smith in Hull (1906).
"""

ID = "dogger"
TITLE = "Dogger_Bank_1904"

LINES = [
    ("h1",  "uk",        "You fired on our fishing boats!", 0.08),
    ("h2",  "russia",    "They were Japanese torpedo boats!", 0.08),
    ("h3",  "uk",        "In the North Sea?!", 0.25),
    ("h4",  "N",         "Japan was on the other side of the world. This is the Voyage of the Damned.", 0.30),
    ("c1",  "N",         "Nineteen-oh-four. Russia's Pacific fleet is trapped by Japan at Port Arthur.", 0.12),
    ("c2",  "N",         "So Russia sends its Baltic Fleet to the rescue, eighteen thousand miles away.", 0.15),
    ("c3",  "N",         "Its admiral, Rozhestvensky, fears Japanese torpedo boats everywhere. Even in Europe.", 0.25),
    ("e1",  "N",         "October twenty-first, North Sea. A slow repair ship, Kamchatka, falls behind. Then it radios:", 0.08),
    ("e2",  "kamchatka", "We're attacked on all sides by torpedo boats!", 0.25),
    ("e3",  "N",         "That night, the battleships spot small boats in the dark. Searchlights. Open fire!", 0.25),
    ("e4",  "N",         "They were British fishing trawlers from Hull.", 0.35),
    ("e5",  "N",         "The trawler Crane sank. Two fishermen were killed. A third died months later.", 0.35),
    ("e6",  "N",         "Russian ships even hit each other. A sailor and a priest died.", 0.35),
    ("b1",  "N",         "Britain exploded. Twenty-eight battleships got ready for war.", 0.10),
    ("b2",  "uk",        "Explain yourself!", 0.08),
    ("b3",  "russia",    "Torpedo boats were hiding among your fishermen!", 0.20),
    ("b4",  "N",         "British cruisers shadowed the Russian fleet across the Bay of Biscay.", 0.12),
    ("b5",  "N",         "An inquiry found no torpedo boats at all. Russia paid compensation.", 0.25),
    ("v1",  "N",         "The big ships crawled around Africa, then waited two months in Madagascar.", 0.12),
    ("v2",  "N",         "There, they learned Port Arthur had fallen. The fleet they came to save was gone.", 0.25),
    ("v3",  "N",         "They sailed on anyway. Seven months later, they met Japan's navy at Tsushima.", 0.12),
    ("v4",  "togo",      "The Empire's fate depends on this battle.", 0.25),
    ("v5",  "N",         "Almost the entire Russian fleet was sunk or captured.", 0.20),
    ("v6",  "N",         "More than four thousand Russian sailors died. Japan lost three torpedo boats.", 0.30),
    ("v7",  "N",         "The admiral was wounded and captured. Russia lost the war.", 0.25),
    ("x1",  "N",         "Today, a statue of the Crane's skipper stands in Hull.", 0.30),
    ("x2",  "N",         "Eighteen thousand miles to fight Japan… and its first target was British fishermen.", 0.30),
    ("cta", "N",         "Who was to blame: the admiral, or the rumours? Tell me in the comments.", 0.70),
]

CAPTION_ALIASES = [
    (("nineteen-oh-four",), "1904"),
    (("eighteen", "thousand"), "18,000"),
    (("twenty-first",), "21st"),
    (("twenty-eight",), "28"),
    (("four", "thousand"), "4,000"),
]

KEYWORDS = set()

SPEAKERS = {
    "uk": ("Britain", "1904"),
    "russia": ("Russia", "Baltic Fleet"),
    "kamchatka": ("Kamchatka", "Repair ship"),
    "togo": ("Admiral Tōgō", "Japan"),
}

VOICES = {
    "N": ("am_michael", 1.10),
    "uk": ("bm_george", 1.06),
    "russia": ("am_fenrir", 1.00),
    "kamchatka": ("am_puck", 1.18),
    "togo": ("am_onyx", 0.90),
}
