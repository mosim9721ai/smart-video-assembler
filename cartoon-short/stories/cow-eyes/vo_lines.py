# Narration for "Eyes on Their Butts" (Okavango Delta, Botswana). Caption text per line.
# A plain string is the narrator; (text, voice, speed) is a character speaking.
# SUBS maps a caption word (stripped of punctuation) to what the TTS should say.
MOCKER = "am_onyx"
LINES = [
 "In Botswana, scientists started painting eyes on cows' butts.",
 ("Ha! So the lion's gonna be scared of a butt?", MOCKER, 1.05),
 "Here's the problem.",
 "In the Okavango Delta, lions kept eating cattle.",
 "So farmers fought back. They shot the lions. They poisoned them.",
 "And the lions started to disappear.",
 "Then a biologist named Neil Jordan noticed something strange.",
 "A lion was sneaking up on an impala.",
 "Then the impala turned around... and looked right at it.",
 "And the lion just... gave up.",
 "You see, lions are ambush hunters.",
 "They need surprise. Once they've been spotted, they usually quit.",
 "So what if a cow could look back... all the time?",
 "They tested it for four years, on fourteen herds.",
 "Some cows got eyes. Some got a plain cross, just to check it wasn't the paint. And the rest got nothing.",
 "Fifteen plain cows were killed. Four with crosses.",
 "With eyes? Zero.",
 "So yes. The lions really were scared of a butt.",
 "But here's the twist.",
 "Every cow that survives is one less reason to shoot a lion.",
 "The eyes were painted on cows. But they were there to save lions.",
]
SUBS = {}
# pause after each line (seconds); longer at beat changes
PAUSE = {0: 0.12, 1: 0.3, 2: 0.05, 4: 0.1, 5: 0.35, 7: 0.05, 9: 0.3, 11: 0.1, 12: 0.3, 14: 0.2, 15: 0.35, 16: 0.45, 17: 0.3, 18: 0.3, 19: 0.15}
DEFAULT_PAUSE = 0.08
