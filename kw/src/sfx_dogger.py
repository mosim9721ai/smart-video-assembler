"""Dogger Bank 1904 SFX: the Goa war set + a carbon-arc searchlight switching on and a ship's alarm bell,
all synthesized in code."""
import numpy as np
from .sfx_fork import SR, t_, env_ad, noise, bp, lp, hp, norm, rng
from .sfx_perejil import room
from .sfx_goa import SFX as BASE


def searchlight(d=None):
    """Heavy contactor clunk, an arc crackle, then a low electrical hum fading."""
    d = d or 1.6
    t = t_(d)
    n = len(t)
    clunk = (np.sin(2 * np.pi * 70 * t) * np.exp(-t * 30) + lp(noise(n), 1200) * np.exp(-t * 45)) * 0.9
    crackle = hp(noise(n), 3000) * env_ad(n, 0.01, 0.25, 9) * (rng.random(n) > 0.93) * 2.0
    hum = (np.sin(2 * np.pi * 100 * t) + 0.5 * np.sin(2 * np.pi * 200 * t) + 0.2 * np.sin(2 * np.pi * 300 * t))
    hum *= np.minimum(1, t / 0.08) * np.minimum(1, (d - t) / 0.6) * 0.22
    return norm(room(clunk + crackle + hum, 0.8, 0.25), 0.8)


def alarm_bell(d=None):
    """A ship's alarm bell rung fast."""
    d = d or 1.8
    n = int(d * SR)
    out = np.zeros(n)
    k = 0
    while k * 0.11 < d - 0.05:
        i = int(k * 0.11 * SR)
        L = min(n - i, int(0.6 * SR))
        tk = np.arange(L) / SR
        ring = sum(a * np.sin(2 * np.pi * f * tk) for f, a in ((1180, 1.0), (2950, 0.5), (4600, 0.25)))
        out[i:i + L] += ring * np.exp(-tk * 9) * 0.5
        k += 1
    return norm(room(out, 0.9, 0.3), 0.55)


SFX = dict(BASE)
SFX.update(searchlight=searchlight, alarm_bell=alarm_bell)
