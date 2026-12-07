"""Narration for a YouTube Short (vertical, about 50 s) on how Smart Video Assembler works.

Spoken form, not screen form. [Brackets] mark the words each animation plays on; they are not spoken.
Facts come from app.py and index.html in this repository (see assembler-short_cheatsheet.md).
    python3 <skill>/scripts/make_narration.py explainers/assembler-short/narration.py
    python3 <skill>/scripts/remotion.py render explainers/assembler-short
"""

VOICE = "af_heart"
THEME = "dark"
SIZE = (1080, 1920)  # vertical, for YouTube Shorts
FPS = 30

# a Short moves fast: tighter gaps than the 16:9 default
GAP = 0.3     # between lines
PAUSE = 0.35  # extra between sections
LEAD = 0.25   # title alone before a section's first line
TAIL = 1.6

SECTIONS = {
    "h1": "Audio + SRT + Images",
    "u1": "1 · Three uploads",
    "s1": "2 · The sync rule",
    "e1": "3 · Never breaks",
    "f1": "4 · Phone stays light",
    "c1": "Smart Video Assembler",
}

LINES = {
    "h1": "[Audio.] [Subtitles.] [A pile of pictures.] <0.3> What if [one tap] turned them into [a video, "
          "perfectly in sync]?",
    "u1": "That's [Smart Video Assembler.] Upload [your voice track], [an S R T file], and [a zip of numbered "
          "images].",
    "s1": "[The rule is simple.] [Subtitle one] gets [image one]. [Subtitle two] gets [image two].",
    "s2": "[Each image] stays on screen [exactly as long as its subtitle.] [Two point four seconds in the file] means "
          "[two point four seconds on screen.]",
    "e1": "[Too many images?] [The extras are skipped.] [Too few?] [The last one is held], so the video [never "
          "breaks.]",
    "f1": "[F F mpeg] does the heavy work [on the server], so [your phone] only uploads, then [downloads the "
          "M P 4.]",
    "c1": "[Write it. Voice it. Picture it.] <0.3> [Let the video build itself.]",
}
