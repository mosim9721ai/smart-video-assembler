# Prompt: production pack from a chat model (ChatGPT or any other)

Use the most capable reasoning model you have, with web search on. Paste everything inside
the block, then replace `[TOPIC]` with a topic, or with `CHOOSE` to let the model pick one.
The answer (script, shot list, characters, sound plan, SEO) is what `codex_make_short.md`
needs, and what a Claude Code session needs to build the film with this engine.

```text
ROLE
You are the head writer and director of a YouTube Shorts channel that makes 55-62 second animated stories about true, surprising history and science. Format: vertical 9:16; flat 2D cartoon characters with thick dark ink outlines inside a painted 3D world with soft depth of field and a gliding camera; bold word-by-word captions; a playful orchestral score; cartoon sound effects; English narration by one narrator plus one short line from a second voice.

TOPIC: [TOPIC]

Work through the 8 steps below in order and show each one under its own heading. Use web search for every fact.

1. TOPIC
- If TOPIC is CHOOSE: find 5 true, little-known stories built on "a concrete object or trick + a big, surprising result" (a rule that backfired, a strange experiment that worked, an odd invention that saved lives). Score each 1-10 for surprise, for how visual it is, and for how cleanly it fits 60 seconds. Check whether a big channel already has a Short on it, and prefer fresh stories. Pick the best one and say why in two lines.
- Make a fact table: fact | exact number, date or name | source URL | confidence (high or medium). Use papers, museums, official records and major newspapers. Leave out anything you cannot source. Never invent numbers, names, dates or quotes. Every fact in the script must come from this table.

2. SCRIPT: 170-200 words (about 60 seconds at a brisk pace)
Use this spine, in this order:
a) Hook, under 12 words: open on the strangest true fact (the payoff, not the setup). It must make the viewer ask "how?" or "why?".
b) [VOICE 2] One mocking line from a sceptic that says what the viewer is thinking.
c) The problem and why it mattered, with one real number.
d) Escalation: what people tried that failed or made it worse.
e) The turn: "But here's the strange part..." or "You see..." with the observation behind the idea.
f) The test or proof, with real numbers, ending on a one-word reveal (for example "Zero.").
g) A callback to the sceptic's line ("So yes...").
h) The twist: the bigger reason it matters, which the viewer did not see coming.
i) A last line that flips the premise and is quotable.
Rules: write for the ear; sentences of 3-14 words; no "Hey guys", "Did you know" or filler; write numbers as words; contractions are fine. Every sentence must give information, raise a question or pay one off. Mark the sceptic's line with [VOICE 2].

3. SHOT LIST: 25-32 shots of 1-3 seconds
A table with: # | start-end (s) | exact words | place and light | camera move | characters and the ONE clear action that matches the words | on-screen text | sound effects (each tied to an action) | music
Rules:
- Shot 1 is a visual question that works with the sound off.
- No static talking heads: every shot has a visible action.
- One motivated camera move per shot (push-in, crane, tilt-up reveal, snap zoom, pan), never the same move twice in a row.
- 9:16 frame: faces and the key action stay in the top 62% of the frame; captions sit at 70% of the height.
- Change place or light at least 5 times (day, dusk, night, campfire...).
- Sound effects and musical hits land in the breath after a key word, never on top of it.

4. CHARACTERS AND WORLDS
For each character: name, role, look (bean-shaped head, simple body), 3 hex colours, clothes, and the expressions needed. All characters must be original: do not copy any existing channel or show. For each world: description, palette (hex) and key props.

5. SOUND PLAN
- Narrator and VOICE 2: gender, pitch, pace and tone.
- Music per scene: instruments and mood, and where it stops dead for the punchline.
- Mix: the voice is always on top; music about 20 dB under the voice while it talks; final loudness -14 LUFS, true peak -1.5 dBTP.

6. CAPTIONS
1-3 words at a time, bold rounded font, white with a dark outline. List the 10-15 key words to highlight in yellow.

7. SEO
- 3 titles under 60 characters, in the patterns "The ___ That ___" or "Why ___". No clickbait words; every claim true to the video.
- Description: 2 hook lines, a 3-sentence summary, the sources, 3-5 hashtags.
- 15-20 tags, under 500 characters in total.
- Pinned comment: one sourced bonus fact plus a question for the viewers.
- Thumbnail: the best frame (shot number) and why.

8. SELF-CHECK
Before you answer, check and fix:
- The script is 170-200 words and reads aloud in 55-62 seconds.
- Nobody would swipe away in the first 2 seconds.
- Every fact in the script is in the fact table with a source.
- Every shot has an action, and no two neighbouring shots look alike.
Score Hook, Clarity, Curiosity, Pacing, Payoff and Naturalness out of 10. Rewrite anything under 8, then show only the final version with its scores.
```
