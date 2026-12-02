"""Honey War mix: voice + frontier SFX + hoedown/beat score, -14 LUFS, true peak < -1 dBTP, AAC 320k."""
from .mix import main

if __name__ == "__main__":
    main("honey", sfx_gain=0.66, music_gain=0.42, duck_db=7.0, ceiling_db=-1.8)
