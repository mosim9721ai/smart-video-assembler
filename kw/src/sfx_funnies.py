"""Hobart's Funnies SFX: the Pig War set + a tank engine with track clatter, a flail (spinning drum and whipping
chains), a buried mine going off in sand, the Petard's heavy thump, a bridge girder landing, a carpet unrolling,
plastic toy bricks clattering and a broom sweep. All synthesized in code."""
import numpy as np
from .sfx_fork import SR, t_, env_ad, noise, bp, lp, hp, norm, rng
from .sfx_perejil import room
from .sfx_pig import SFX as BASE


def tank(d=None):
    """Diesel/petrol rumble with a slow throb, plus metallic track-link clatter."""
    d = d or 2.0
    t = t_(d)
    n = len(t)
    f0 = 38 + 4 * np.sin(2 * np.pi * 0.7 * t)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    rumble = sum((0.9 ** k) * np.sin(k * ph + k) for k in range(1, 9))
    rumble = lp(rumble * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * t) ** 2), 420)
    grit = lp(noise(n), 260) * 0.8
    clank = np.zeros(n)
    k = 0.0
    while k < d - 0.05:
        i = int(k * SR)
        L = min(n - i, int(0.05 * SR))
        tk = np.arange(L) / SR
        f = 900 + 500 * rng.random()
        clank[i:i + L] += (np.sin(2 * np.pi * f * tk) + 0.6 * np.sin(2 * np.pi * 2.7 * f * tk)) * np.exp(-tk * 90) * 0.35
        k += 0.085 + 0.02 * rng.random()
    env = np.minimum(1, t / 0.25) * np.minimum(1, (d - t) / 0.35)
    return norm(room((rumble * 0.9 + grit + bp(clank, 600, 5000)) * env, 0.5, 0.2), 0.8)


def flail(d=None):
    """Spinning drum: a fast whooshing pulse with chains rattling and slapping the ground."""
    d = d or 2.0
    t = t_(d)
    n = len(t)
    rate = 7.5
    puls = np.sin(np.pi * rate * t) ** 6
    whoosh = bp(noise(n), 300, 2500) * (0.25 + 0.75 * puls)
    rattle = bp(noise(n), 3000, 9000) * (0.4 + 0.6 * np.sin(np.pi * rate * 2 * t + 1) ** 8) * 0.5
    slap = np.zeros(n)
    k = 0.0
    while k < d - 0.05:
        i = int(k * SR)
        L = min(n - i, int(0.07 * SR))
        tk = np.arange(L) / SR
        slap[i:i + L] += lp(noise(L), 900) * np.exp(-tk * 60) * 0.9
        k += 1 / rate + 0.01 * rng.random()
    drone = lp(np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 110 * t), 300) * 0.3
    env = np.minimum(1, t / 0.15) * np.minimum(1, (d - t) / 0.25)
    return norm(room((whoosh + rattle + slap + drone) * env, 0.4, 0.2), 0.75)


def mine(d=None):
    """A buried mine in sand: a deep dull thump, a short crack, then sand raining down."""
    d = d or 1.6
    t = t_(d)
    n = len(t)
    thump = np.sin(2 * np.pi * (48 + 60 * np.exp(-t * 25)) * t) * np.exp(-t * 6) * 1.2
    body = lp(noise(n), 500) * np.exp(-t * 8) * 0.9
    crack = hp(noise(n), 2000) * np.exp(-t * 90) * 0.6
    rain = bp(noise(n), 2000, 8000) * np.clip((t - 0.15) / 0.2, 0, 1) * np.exp(-np.clip(t - 0.35, 0, None) * 3) * 0.25
    return norm(room(thump + body + crack + rain, 1.0, 0.3), 0.95)


def petard(d=None):
    """Spigot mortar: a hollow, very low 'thoomp' (not a sharp gun crack)."""
    d = d or 1.3
    t = t_(d)
    n = len(t)
    thoomp = np.sin(2 * np.pi * (70 * np.exp(-t * 4) + 32) * t) * np.exp(-t * 7) * 1.3
    puff = bp(noise(n), 150, 900) * np.exp(-t * 14) * 0.8
    return norm(room(thoomp + puff, 0.8, 0.3), 0.9)


def girder(d=None):
    """A steel bridge girder landing on concrete: a big clang and a ringing tail."""
    d = d or 1.6
    t = t_(d)
    n = len(t)
    ring = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * dec) for f, a, dec in
               ((180, 1.0, 3.0), (433, 0.6, 4.5), (811, 0.4, 6.0), (1290, 0.25, 9.0)))
    hit = lp(noise(n), 1500) * np.exp(-t * 30)
    return norm(room(ring * 0.8 + hit, 0.7, 0.3), 0.85)


def unroll(d=None):
    """Heavy matting unrolling: a soft flapping thrum."""
    d = d or 1.6
    t = t_(d)
    n = len(t)
    flap = bp(noise(n), 200, 1400) * (0.5 + 0.5 * np.sin(2 * np.pi * 11 * t) ** 2)
    env = np.minimum(1, t / 0.1) * np.minimum(1, (d - t) / 0.3)
    return norm(room(flap * env, 0.3, 0.15), 0.5)


def bricks(d=None):
    """Plastic toy bricks clattering across a wooden floor."""
    d = d or 1.2
    n = int(d * SR)
    out = np.zeros(n)
    k = 0.0
    while k < d - 0.05:
        i = int(k * SR)
        L = min(n - i, int(0.04 * SR))
        tk = np.arange(L) / SR
        f = 2200 + 2600 * rng.random()
        out[i:i + L] += (np.sin(2 * np.pi * f * tk) + 0.5 * np.sin(2 * np.pi * 1.6 * f * tk)) * np.exp(-tk * 160) * (0.3 + 0.5 * rng.random())
        k += 0.025 + 0.06 * rng.random()
    return norm(room(out, 0.3, 0.15), 0.5)


def sweep(d=None):
    """Two broom strokes."""
    d = d or 1.2
    t = t_(d)
    n = len(t)
    st = np.sin(np.pi * np.clip((t % 0.6) / 0.45, 0, 1)) ** 2
    x = bp(noise(n), 1500, 7000) * st
    return norm(room(x, 0.3, 0.15), 0.45)


def splashy(d=None):
    """Tank entering water: a heavy splash and churning propellers."""
    d = d or 1.6
    t = t_(d)
    n = len(t)
    big = bp(noise(n), 200, 3000) * np.exp(-t * 4) * 1.0
    churn = bp(noise(n), 400, 1800) * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * t) ** 2) * 0.35
    env = np.minimum(1, (d - t) / 0.3)
    return norm(room((big + churn) * env, 0.6, 0.25), 0.7)


SFX = dict(BASE)
SFX.update(tank=tank, flail=flail, mine=mine, petard=petard, girder=girder, unroll=unroll, bricks=bricks, sweep=sweep,
           splashy=splashy)
