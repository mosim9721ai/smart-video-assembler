"""Honey War SFX: perejil set + frontier sounds (all synthesized)."""
import numpy as np
from scipy import signal
from .sfx_fork import SR, t_, env_ad, noise, bp, lp, hp, norm, sweep_filter_noise, rng
from .sfx_perejil import SFX as BASE, room


def buzz(d=None):
    d = d or 2.0
    t = t_(d)
    out = np.zeros(len(t))
    for k in range(6):
        f0 = 190 + 70 * rng.random()
        vib = 1 + 0.04 * np.sin(2 * np.pi * (5 + 4 * rng.random()) * t + rng.random() * 6)
        ph = 2 * np.pi * np.cumsum(f0 * vib) / SR
        out += signal.sawtooth(ph) * (0.5 + 0.5 * np.sin(2 * np.pi * (0.7 + rng.random()) * t + k) ** 2)
    out = bp(out, 180, 3200)
    e = np.minimum(1, np.minimum(t / 0.2, (d - t) / 0.3))
    return norm(out * e, 0.45)


def chop(d=None):
    t = t_(0.35)
    knock = np.sin(2 * np.pi * (150 + 80 * np.exp(-t * 40)) * t) * env_ad(len(t), 0.0005, 0.1, 5)
    crack = bp(noise(len(t)), 1200, 6000) * env_ad(len(t), 0.0003, 0.02, 6)
    return norm(room(knock + 0.8 * crack, 0.4, 0.2), 0.85)


def timber(d=None):
    t = t_(2.2)
    creak = np.sin(2 * np.pi * np.cumsum(120 + 60 * np.sin(2 * np.pi * 3 * t)) / SR) * np.exp(-((t - 0.4) * 2.5) ** 2) * 0.5
    whoosh = sweep_filter_noise(2.2, 300, 1200, q=1.2, shape=np.exp(-((t - 0.9) * 3) ** 2))
    i = int(1.15 * SR)
    crash = np.zeros(len(t))
    tt = t_(1.0)
    c = (lp(noise(len(tt)), 2500) + np.sin(2 * np.pi * (45 + 50 * np.exp(-tt * 10)) * tt) * 1.5) * env_ad(len(tt), 0.002, 0.6, 3.5)
    crash[i:i + len(tt)] = c[: len(crash) - i]
    return norm(room(creak + whoosh * 0.6 + crash, 0.8, 0.25), 0.95)


def clang(d=None):
    t = t_(1.4)
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * dc) for f, a, dc in [(310, 1, 3), (743, 0.6, 4), (1210, 0.4, 6), (1890, 0.25, 8)])
    hit = hp(noise(len(t)), 2000) * env_ad(len(t), 0.0003, 0.02, 6)
    return norm(room(x + hit, 0.7, 0.25), 0.85)


def gavel(d=None):
    out = np.zeros(int(0.9 * SR))
    for k, ti in enumerate((0.0, 0.32)):
        tt = t_(0.25)
        x = np.sin(2 * np.pi * (230 + 90 * np.exp(-tt * 50)) * tt) * env_ad(len(tt), 0.0003, 0.07, 5) + 0.6 * bp(noise(len(tt)), 800, 4000) * env_ad(len(tt), 0.0003, 0.015, 6)
        i = int(ti * SR)
        out[i:i + len(tt)] += x
    return norm(room(out, 0.9, 0.3), 0.9)


def gallop(d=None):
    d = d or 2.0
    out = np.zeros(int(d * SR))
    beat = 0.42
    pattern = (0.0, 0.09, 0.2)
    k = 0
    while k * beat < d - 0.2:
        for off in pattern:
            tt = t_(0.07)
            x = np.sin(2 * np.pi * 140 * tt) * env_ad(len(tt), 0.0005, 0.03, 6) + 0.5 * bp(noise(len(tt)), 400, 2500) * env_ad(len(tt), 0.0003, 0.01, 6)
            i = int((k * beat + off) * SR)
            out[i:i + len(tt)] += x[: len(out) - i]
        k += 1
    return norm(out, 0.6)


def crickets(d=None):
    d = d or 2.5
    t = t_(d)
    out = np.zeros(len(t))
    for k in range(3):
        f = 4200 + 500 * k
        chirp = np.sin(2 * np.pi * f * t) * (np.sin(2 * np.pi * 30 * t) > 0.3)
        gate = (np.sin(2 * np.pi * (1.6 + 0.3 * k) * t + k) > 0.55)
        out += chirp * gate * 0.4
    e = np.minimum(1, np.minimum(t / 0.2, (d - t) / 0.3))
    return norm(out * e, 0.35)


def banjo(d=None):
    """Short banjo-like twang sting (G - B - D - G)."""
    out = np.zeros(int(1.4 * SR))
    for k, f in enumerate((392.0, 493.9, 587.3, 784.0)):
        tt = t_(0.7)
        x = sum((0.6 ** m) * np.sin(2 * np.pi * f * (m + 1) * tt) * np.exp(-tt * (9 + 6 * m)) for m in range(5))
        x = x * np.minimum(1, tt / 0.001) + 0.15 * hp(noise(len(tt)), 3000) * np.exp(-tt * 200)
        i = int(k * 0.09 * SR)
        out[i:i + len(tt)] += x[: len(out) - i]
    return norm(out, 0.6)


def cork(d=None):
    t = t_(0.15)
    f = 900 * np.exp(-t * 25) + 300
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(len(t), 0.0005, 0.05, 5) + 0.3 * hp(noise(len(t)), 2000) * env_ad(len(t), 0.0003, 0.01, 6), 0.6)


def slurp(d=None):
    t = t_(0.6)
    f = 300 + 500 * t
    x = bp(noise(len(t)), 400, 1500) * (0.5 + 0.5 * np.sin(2 * np.pi * 18 * t)) + 0.3 * np.sin(2 * np.pi * np.cumsum(f) / SR)
    return norm(x * env_ad(len(t), 0.05, 0.4, 2), 0.45)


SFX = dict(BASE)
SFX.update(buzz=buzz, chop=chop, timber=timber, clang=clang, gavel=gavel, gallop=gallop, crickets=crickets,
           banjo=banjo, cork=cork, slurp=slurp)
