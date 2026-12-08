# Narration lines: caption text. SUBS maps a caption word (stripped of punctuation) to what the TTS should say.
LINES = [
 "In 1858, the worst smell in London's history ended up saving thousands of lives.",
 "It's a scorching summer, and the River Thames is basically one giant open toilet.",
 "Every sewer in the city empties straight into it.",
 "And the heat is cooking it.",
 "The stench drifts right into the shiny new Houses of Parliament.",
 "So the most powerful men in Britain do what they do best.",
 "They hide.",
 "They soak the curtains in bleach.",
 "They hold handkerchiefs to their faces.",
 "One of them, Benjamin Disraeli, runs out of a meeting, clutching a handkerchief to his nose.",
 "The newspapers call it the Great Stink.",
 "But here's the strange part.",
 "For years, engineers had begged them to fix the sewers.",
 "Too expensive, they said.",
 "Now, the law passes in just eighteen days.",
 "You see, back then, everyone believed disease traveled through bad air.",
 "Cholera, they thought, floated on the smell itself.",
 "So if the stink could kill them, the stink had to go.",
 "An engineer named Joseph Bazalgette builds over a thousand miles of tunnels, carrying the filth far away from the city.",
 "And wherever his sewers reach, cholera stops coming back.",
 "There's just one problem.",
 "The smell was never killing anyone.",
 "Cholera lives in dirty drinking water.",
 "A doctor named John Snow had proved it four years earlier.",
 "He died that same summer, while Parliament was busy holding its nose.",
 "London got it right.",
 "For completely the wrong reason.",
]
SUBS = {"1858": "eighteen fifty-eight", "Bazalgette": "Bazzle-jet", "Thames": "Temz"}
# pause after each line (seconds); longer at beat changes
PAUSE = {3: 0.18, 4: 0.12, 6: 0.22, 10: 0.2, 11: 0.12, 14: 0.25, 17: 0.18, 19: 0.3, 21: 0.15, 24: 0.3, 25: 0.25}
DEFAULT_PAUSE = 0.06
