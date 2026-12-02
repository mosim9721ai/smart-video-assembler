"""Perejil mix: voice + punchy SFX + 124 BPM score, mastered to -14 LUFS / < -1 dBTP, AAC 320k.

Usage (from kw/): python -m src.audio_perejil
"""
from .mix import main

if __name__ == "__main__":
    main("perejil", sfx_gain=0.66, music_gain=0.42, duck_db=7.0)
