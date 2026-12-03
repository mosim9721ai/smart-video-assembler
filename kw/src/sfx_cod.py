"""Cod Wars SFX: honey/perejil set + sea sounds (all synthesized)."""
import numpy as np
from scipy import signal
from .sfx_fork import SR, t_, env_ad, noise, bp, lp, hp, norm, sweep_filter_noise, rng
from .sfx_perejil import room
from .sfx_honey import SFX as BASE


def crunch(d=None):
    t = t_(1.2)
    thud = np.sin(2 * np.pi * (40 + 60 * np.exp(-t * 14)) * t) * env_ad(len(t), 0.002, 0.6, 4)
    grind = bp(noise(len(t)), 300, 2500) * env_ad(len(t), 0.005, 0.5, 3) * (0.6 + 0.4 * np.sin(2 * np.pi * 37 * t))
    metal = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * dc) for f, a, dc in [(180, 0.5, 4), (412, 0.4, 5), (733, 0.3, 7)])
    return norm(room(thud + 0.7 * grind + 0.6 * metal, 0.9, 0.25), 0.95)


def twang(d=None):
    t = t_(1.0)
    f = 140 * (1 + 0.8 * np.exp(-t * 6))
    x = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) * env_ad(len(t), 0.001, 0.6, 4)
    snap = hp(noise(len(t)), 2500) * env_ad(len(t), 0.0003, 0.02, 6)
    return norm(lp(x, 2500) + snap, 0.85)


def morse(d=None):
    pattern = [0.08, 0.08, 0.24, 0.08, 0.24, 0.24, 0.08]
    out = np.zeros(int(1.6 * SR))
    pos = 0.0
    for k, L in enumerate(pattern):
        tt = t_(L)
        x = np.sin(2 * np.pi * 760 * tt) * np.minimum(1, np.minimum(tt / 0.005, (L - tt) / 0.005))
        i = int(pos * SR)
        out[i:i + len(x)] += x
        pos += L + 0.07
    return norm(out, 0.45)


def foghorn(d=None):
    d = d or 2.0
    t = t_(d)
    f = 82
    x = sum(np.sin(2 * np.pi * f * k * t) / k ** 0.6 for k in range(1, 12))
    e = np.minimum(1, t / 0.12) * np.minimum(1, (d - t) / 0.4)
    return norm(room(lp(x, 900) * e, 1.5, 0.35), 0.85)


def underwater(d=None):
    d = d or 3.0
    n = int(d * SR)
    x = lp(noise(n), 400) * 0.8 + 0.2 * np.sin(2 * np.pi * 55 * np.arange(n) / SR)
    e = np.minimum(1, np.minimum(np.arange(n) / (0.4 * SR), (n - np.arange(n)) / (0.4 * SR)))
    return norm(x * e, 0.45)


def bubbles(d=None):
    d = d or 1.5
    out = np.zeros(int(d * SR))
    for k in range(22):
        st = rng.random() * (d - 0.1)
        tt = t_(0.08)
        f = 500 + 1200 * rng.random()
        x = np.sin(2 * np.pi * f * (1 + tt * 8) * tt) * env_ad(len(tt), 0.002, 0.04, 5)
        i = int(st * SR)
        out[i:i + len(x)] += x[: len(out) - i] * (0.4 + 0.6 * rng.random())
    return norm(out, 0.4)


def sonar_soft(d=None):
    t = t_(1.6)
    x = np.sin(2 * np.pi * 980 * t) * np.exp(-t * 3) * np.minimum(1, t / 0.005)
    return norm(room(x, 1.0, 0.3), 0.45)


SFX = dict(BASE)
SFX.update(crunch=crunch, twang=twang, morse=morse, foghorn=foghorn, underwater=underwater, bubbles=bubbles,
           sonar_soft=sonar_soft)
