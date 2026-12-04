"""Goa 1961: India vs Portugal (Operation Vijay). Sourcing: research/goa_facts.md

- 1510 Portugal seizes Goa; capital of Portugal's empire in Asia. 1947 Britain leaves India; 1954 France hands over Pondicherry.
- Portugal: "overseas province", refuses. 1955 satyagraha: police fire on unarmed protesters (no death toll on screen).
- Nov 1961 Portuguese troops fire on the passenger ship Sabarmati. 14 Dec Salazar: no surrender.
- 18-19 Dec 1961 Operation Vijay: 30,000+ vs ~3,500, three sides, air + sea. Frigate beached. UN draft vetoed by USSR.
  Britain stays out. Governor surrenders 19 Dec (~36 hours). 1974 Portugal recognises. 19 Dec = Goa Liberation Day.
"""

ID = "goa"
TITLE = "Goa_1961"

LINES = [
    ("h1",  "uk",       "India… you're free.", 0.10),
    ("h2",  "france",   "Pondicherry? Take it back.", 0.10),
    ("h3",  "portugal", "Goa? Never. Goa is Portugal!", 0.20),
    ("h4",  "N",        "Portugal ruled Goa for four hundred and fifty-one years. India ended it in thirty-six hours.", 0.30),
    ("c1",  "N",        "In fifteen-ten, a Portuguese fleet seized Goa, on India's west coast.", 0.10),
    ("c2",  "N",        "It became the capital of Portugal's empire in Asia.", 0.20),
    ("c3",  "N",        "In nineteen forty-seven, Britain left India. In nineteen fifty-four, France handed over Pondicherry.", 0.15),
    ("c4",  "N",        "But Portugal's dictator, Salazar, refused. Goa, he said, was not a colony. It was Portugal itself.", 0.20),
    ("c5",  "N",        "In nineteen fifty-five, thousands of unarmed protesters marched into Goa.", 0.10),
    ("c6",  "N",        "Portuguese police opened fire. Unarmed protesters were killed.", 0.45),
    ("c7",  "N",        "India cut ties and blockaded Goa. For fourteen years, India tried talking.", 0.15),
    ("c8",  "N",        "Then, in November nineteen sixty-one, Portuguese troops fired on an Indian passenger ship.", 0.10),
    ("c9",  "india",    "Enough.", 0.25),
    ("w1",  "N",        "On the eighteenth of December, India struck. Operation Vijay.", 0.10),
    ("w2",  "N",        "Over thirty thousand troops poured in from three sides. Portugal had about three and a half thousand.", 0.10),
    ("w3",  "N",        "Jets knocked out Goa's radio station and bombed the airfield's runway.", 0.10),
    ("w4",  "N",        "At sea, three Indian frigates took on Portugal's warship. It was hit… and ran aground.", 0.15),
    ("w5",  "N",        "In Lisbon, Salazar sent his orders.", 0.05),
    ("w6",  "salazar",  "No surrender. Fight to the last man!", 0.20),
    ("w7",  "N",        "Portugal turned to its oldest ally, Britain. Britain stayed out.", 0.15),
    ("w8",  "N",        "At the UN, America, Britain and France demanded India withdraw. The Soviet Union vetoed it.", 0.20),
    ("w9",  "N",        "In Goa, the governor saw it was hopeless. He ignored Salazar.", 0.10),
    ("w10", "governor", "We surrender.", 0.30),
    ("e1",  "N",        "Dozens died on both sides. After thirty-six hours, four hundred and fifty-one years of Portuguese rule were over.", 0.35),
    ("e2",  "N",        "Portugal refused to accept it until nineteen seventy-four, when a revolution toppled its dictatorship.", 0.15),
    ("e3",  "N",        "Today, Goa is an Indian state. December nineteenth is Liberation Day.", 0.25),
    ("e4",  "N",        "Britain left. France left. Portugal… had to be pushed.", 0.30),
    ("e5",  "N",        "Could Goa have been freed without a war? Tell me in the comments.", 0.70),
]

CAPTION_ALIASES = [
    (("four", "hundred", "and", "fifty-one"), "451"),
    (("thirty-six",), "36"),
    (("fifteen-ten",), "1510"),
    (("nineteen", "forty-seven"), "1947"),
    (("nineteen", "fifty-four"), "1954"),
    (("nineteen", "fifty-five"), "1955"),
    (("nineteen", "sixty-one"), "1961"),
    (("nineteen", "seventy-four"), "1974"),
    (("thirty", "thousand"), "30,000"),
    (("fourteen",), "14"),
    (("eighteenth",), "18th"),
    (("nineteenth",), "19th"),
]

KEYWORDS = set()

SPEAKERS = {
    "uk":       ("United Kingdom", "1947"),
    "france":   ("France", "1954"),
    "portugal": ("Portugal", ""),
    "india":    ("India", "1961"),
    "salazar":  ("Salazar", "Lisbon"),
    "governor": ("Governor-General", "Goa"),
}

VOICES = {
    "N":        ("am_michael", 1.10),
    "uk":       ("bm_george",  1.00),
    "france":   ("bm_daniel",  1.02),
    "portugal": ("am_fenrir",  1.00),
    "india":    ("am_onyx",    0.92),
    "salazar":  ("bm_lewis",   0.96),
    "governor": ("bm_fable",   0.92),
}
