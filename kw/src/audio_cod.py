"""Cod Wars mix: voice + sea SFX + cinematic score, -14 LUFS, true peak < -1 dBTP, AAC 320k."""
from .mix import main

if __name__ == "__main__":
    main("cod", sfx_gain=0.64, music_gain=0.40, duck_db=7.5, ceiling_db=-1.8)
