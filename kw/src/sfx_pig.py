"""The Pig War SFX: the Dogger Bank set + pig grunts and a squeal, a black-powder musket shot, a flag halyard
squeaking through its pulley and handcuffs clinking. All synthesized in code."""
import numpy as np
from .sfx_fork import SR, t_, env_ad, noise, bp, lp, hp, norm, rng
from .sfx_perejil import room
from .sfx_dogger import SFX as BASE


def _grunt(d, f0, f1, pulse=24.0):
    t = t_(d)
    n = len(t)
    f = f0 + (f1 - f0) * (t / d)
    ph = 2 * np.pi * np.cumsum(f) / SR
    buzz = sum((1.0 / k) * np.sign(np.sin(k * ph)) * 0.6 + (1.0 / k) * np.sin(k * ph) for k in range(1, 7))
    am = 0.55 + 0.45 * np.sin(2 * np.pi * pulse * t) ** 2
    nasal = bp(buzz * am, 380, 1500) + 0.4 * bp(buzz * am, 1800, 2600)
    snort = bp(noise(n), 600, 2400) * 0.35 * am
    env = np.minimum(1, t / 0.02) * np.minimum(1, (d - t) / 0.06)
    return (nasal + snort) * env


def oink(d=None):
    """Two short nasal pig grunts."""
    a = _grunt(0.22, 150, 120)
    b = _grunt(0.30, 170, 110)
    gap = np.zeros(int(0.07 * SR))
    return norm(room(np.concatenate([a, gap, b]), 0.35, 0.15), 0.7)


def squeal(d=None):
    """A rising-then-falling pig squeal."""
    d = d or 0.7
    t = t_(d)
    n = len(t)
    f = 700 + 900 * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.7 + 40 * np.sin(2 * np.pi * 9 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum((0.8 ** k) * np.sin(k * ph) for k in range(1, 8))
    x = bp(x, 600, 5000) + 0.15 * hp(noise(n), 2500)
    x *= np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.12)
    return norm(room(x, 0.4, 0.18), 0.6)


def musket(d=None):
    """Black-powder shot: a sharp crack, a dull boom, a rolling tail."""
    d = d or 1.6
    t = t_(d)
    n = len(t)
    crack = hp(noise(n), 2500) * np.exp(-t * 160) * 1.4
    boom = (lp(noise(n), 700) * np.exp(-t * 9) + np.sin(2 * np.pi * (55 + 40 * np.exp(-t * 20)) * t) * np.exp(-t * 7)) * 1.1
    tail = lp(noise(n), 400) * np.exp(-t * 2.5) * 0.25
    return norm(room(crack + boom + tail, 1.2, 0.35), 0.95)


def rope(d=None):
    """Halyard running through a pulley: squeaky chirps over rope hiss."""
    d = d or 1.6
    n = int(d * SR)
    out = bp(noise(n), 1500, 6000) * 0.06
    k = 0.0
    while k < d - 0.12:
        i = int(k * SR)
        L = min(n - i, int(0.07 * SR))
        tk = np.arange(L) / SR
        f = 1500 + 600 * rng.random() + 900 * tk / 0.07
        out[i:i + L] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tk / 0.07) * 0.35
        k += 0.16 + 0.05 * rng.random()
    return norm(room(out, 0.4, 0.2), 0.45)


def cuffs(d=None):
    """Handcuffs: three metallic clinks."""
    n = int(0.9 * SR)
    out = np.zeros(n)
    for k, at in enumerate((0.0, 0.18, 0.31)):
        i = int(at * SR)
        L = n - i
        tk = np.arange(L) / SR
        ring = sum(a * np.sin(2 * np.pi * f * (1 + 0.02 * k) * tk) for f, a in ((2310, 1.0), (3870, 0.6), (5420, 0.4), (7600, 0.2)))
        out[i:] += ring * np.exp(-tk * 22) * 0.5
    return norm(room(out, 0.4, 0.2), 0.5)


SFX = dict(BASE)
SFX.update(oink=oink, squeal=squeal, musket=musket, rope=rope, cuffs=cuffs)
