"""Dogger Bank 1904 mix: voice + naval SFX + score, -14 LUFS, true peak < -1 dBTP, AAC 320k."""
from .mix import main

if __name__ == "__main__":
    main("dogger", sfx_gain=0.58, music_gain=0.36, duck_db=7.5, ceiling_db=-1.8)
