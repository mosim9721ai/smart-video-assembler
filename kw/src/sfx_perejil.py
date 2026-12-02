"""Perejil SFX: everything from the base library plus a richer, punchier set (all synthesized, no samples)."""
import numpy as np
from scipy import signal
from .sfx_fork import (SFX as BASE, SR, t_, env_ad, noise, bp, lp, hp, norm, sweep_filter_noise, rng)


def _fade(x, a=0.003, r=0.02):
    n = len(x)
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] = np.minimum(e[-nr:], np.linspace(1, 0, nr))
    return x * e


def room(x, decay=0.5, wet=0.25):
    n = int(decay * SR)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 6 / decay)
    ir = lp(ir, 6000)
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    y = signal.fftconvolve(np.concatenate([x, np.zeros(n)]), ir)[: len(x) + n]
    return np.concatenate([x, np.zeros(n)]) * (1 - wet) + y * wet


def slam(d=None):
    t = t_(0.9)
    sub = np.sin(2 * np.pi * (40 + 120 * np.exp(-t * 18)) * t) * env_ad(len(t), 0.001, 0.5, 4)
    snap = hp(noise(len(t)), 1500) * env_ad(len(t), 0.0003, 0.04, 6)
    body = bp(noise(len(t)), 150, 900) * env_ad(len(t), 0.001, 0.12, 5)
    return norm(room(sub + 0.7 * snap + 0.6 * body, 0.6, 0.2), 0.95)


def boom(d=None):
    t = t_(1.8)
    sub = np.sin(2 * np.pi * (32 + 70 * np.exp(-t * 8)) * t) * env_ad(len(t), 0.002, 1.2, 3.5)
    crack = lp(noise(len(t)), 4000) * env_ad(len(t), 0.001, 0.1, 6)
    return norm(room(sub + 0.45 * crack, 1.0, 0.25), 0.95)


def vs_hit(d=None):
    t = t_(1.2)
    ring = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * dc) for f, a, dc in [(523, 0.5, 3), (1250, 0.3, 4), (2100, 0.2, 6)])
    return norm(slam()[: len(t)] + 0.4 * ring, 0.95)


def tada(d=None):
    t = t_(1.3)
    x = np.zeros(len(t))
    for f in (523.25, 659.25, 783.99, 1046.5):
        ph = 2 * np.pi * f * t
        x += signal.sawtooth(ph) * 0.25 + np.sin(ph) * 0.4
    x = lp(x, 3500) * env_ad(len(t), 0.01, 0.9, 2.5)
    first = np.zeros(len(t))
    tt = t_(0.12)
    for f in (392.0, 523.25):
        first[: len(tt)] += np.sin(2 * np.pi * f * tt) * env_ad(len(tt), 0.005, 0.08, 4)
    y = np.concatenate([first[: int(0.13 * SR)], x])[: len(t) + int(0.13 * SR)]
    return norm(room(y, 0.6, 0.2), 0.7)


def swoosh_up(d=None):
    t = t_(0.55)
    tone = np.sin(2 * np.pi * np.cumsum(300 * np.exp(t * 3.5)) / SR) * np.sin(np.linspace(0, np.pi, len(t))) * 0.3
    return norm(sweep_filter_noise(0.55, 400, 6000, q=2.5) + tone, 0.6)


def punch_whoosh(d=None):
    w = sweep_filter_noise(0.25, 600, 5000, q=2.0) * 0.7
    h = slam()[: int(0.5 * SR)] * 0.8
    return norm(np.concatenate([w, h]), 0.9)


def glitch(d=None):
    n = int(0.35 * SR)
    x = np.zeros(n)
    pos = 0
    while pos < n:
        L = int(SR * (0.01 + 0.03 * rng.random()))
        kind = rng.integers(0, 3)
        seg = np.arange(L) / SR
        if kind == 0:
            s = signal.square(2 * np.pi * (200 + 1800 * rng.random()) * seg)
        elif kind == 1:
            s = noise(L)
        else:
            s = np.zeros(L)
        x[pos:pos + L] = s[: n - pos] * 0.6
        pos += L
    x = np.round(x * 6) / 6
    return norm(_fade(x), 0.55)


def phone_ring(d=None):
    out = []
    for k in range(2):
        t = t_(0.9)
        tone = (np.sin(2 * np.pi * 440 * t) + np.sin(2 * np.pi * 480 * t)) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 20 * t)))
        out.append(_fade(tone, 0.01, 0.05)); out.append(np.zeros(int(0.25 * SR)))
    bell = np.concatenate(out)
    return norm(bp(bell, 300, 3000), 0.55)


def type_(d=None):
    d = d or 1.0
    out = np.zeros(int(d * SR))
    k = 0
    while k * 0.055 < d - 0.05:
        tt = t_(0.03)
        x = hp(noise(len(tt)), 2000) * env_ad(len(tt), 0.0002, 0.006, 6) + np.sin(2 * np.pi * 1800 * tt) * env_ad(len(tt), 0.0002, 0.004, 6) * 0.3
        i = int((k * 0.055 + 0.01 * rng.random()) * SR)
        out[i:i + len(x)] += x[: len(out) - i] * (0.6 + 0.4 * rng.random())
        k += 1
    return norm(out, 0.45)


def heli(d=None):
    d = d or 3.0
    n = int(d * SR)
    t = np.arange(n) / SR
    rate = 13.5
    chop = (0.5 + 0.5 * np.cos(2 * np.pi * rate * t)) ** 6
    thump = lp(noise(n), 260) * chop * 2.2
    blade = bp(noise(n), 600, 2400) * chop * 0.5
    turbine = np.sin(2 * np.pi * 2200 * t + 3 * np.sin(2 * np.pi * 0.7 * t)) * 0.04
    e = np.minimum(1, np.minimum(t / 0.5, (d - t) / 0.6))
    return norm((thump + blade + turbine) * e, 0.8)


def sonar(d=None):
    t = t_(2.2)
    ping = np.sin(2 * np.pi * 1180 * t) * np.exp(-t * 2.4) * np.minimum(1, t / 0.004)
    echo = np.zeros(len(t)); k = int(0.55 * SR)
    echo[k:] = ping[:-k] * 0.35
    return norm(room(ping + echo, 1.2, 0.3), 0.6)


def horn_big(d=None):
    d = d or 1.8
    t = t_(d)
    f = 72
    x = sum(np.sin(2 * np.pi * f * k * t + 0.3 * np.sin(2 * np.pi * 0.5 * t)) / k ** 0.7 for k in range(1, 14))
    e = np.minimum(1, t / 0.15) * np.minimum(1, (d - t) / 0.35)
    return norm(room(lp(x, 1400) * e, 1.2, 0.3), 0.85)


def goat(d=None):
    t = t_(0.85)
    f0 = 330 * (1 + 0.06 * np.sin(2 * np.pi * 7.5 * t)) * (1.05 - 0.15 * t)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    src = signal.sawtooth(ph) * (0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 7.5 * t)))
    x = 0.0
    for fc, bw, g in [(550, 120, 1.0), (1800, 250, 0.6), (2600, 300, 0.3)]:
        x = x + bp(src, fc - bw, fc + bw) * g
    e = env_ad(len(t), 0.03, 0.7, 1.6) * np.minimum(1, (0.85 - t) / 0.1)
    return norm(x * e, 0.6)


def rimshot(d=None):
    out = np.zeros(int(1.4 * SR))
    for k, (f, tt0) in enumerate([(210, 0.0), (150, 0.16)]):
        tt = t_(0.18)
        x = np.sin(2 * np.pi * f * tt * (1 + 0.5 * np.exp(-tt * 30))) * env_ad(len(tt), 0.001, 0.08, 5)
        out[int(tt0 * SR):int(tt0 * SR) + len(tt)] += x
    tt = t_(1.0)
    cym = hp(noise(len(tt)), 5000) * env_ad(len(tt), 0.001, 0.8, 3)
    out[int(0.34 * SR):int(0.34 * SR) + len(tt)] += cym * 0.8
    return norm(out, 0.7)


def riser(d=None):
    d = d or 1.6
    t = t_(d)
    x = sweep_filter_noise(d, 300, 9000, q=1.5, shape=(t / d) ** 2)
    tone = np.sin(2 * np.pi * np.cumsum(200 * np.exp(t / d * 2.5)) / SR) * (t / d) ** 2 * 0.35
    return norm(x + tone, 0.7)


def downlifter(d=None):
    return riser(1.2)[::-1].copy() * 0.8


def shutter(d=None):
    out = np.zeros(int(0.25 * SR))
    for k in (0.0, 0.07):
        tt = t_(0.04)
        x = hp(noise(len(tt)), 2500) * env_ad(len(tt), 0.0002, 0.01, 6)
        out[int(k * SR):int(k * SR) + len(tt)] += x
    return norm(out, 0.6)


def gasp(d=None):
    t = t_(1.0)
    x = np.zeros(len(t))
    for v in range(8):
        f0 = 160 + 140 * rng.random()
        ph = 2 * np.pi * np.cumsum(f0 * (1 + 0.15 * t)) / SR
        src = signal.sawtooth(ph)
        x += bp(src, 380, 520) + 0.6 * bp(src, 750, 950)
    x += 0.3 * bp(noise(len(t)), 400, 1500)
    e = env_ad(len(t), 0.08, 0.7, 2.2)
    return norm(x * e, 0.5)


def buzzer(d=None):
    t = t_(0.6)
    x = signal.square(2 * np.pi * 110 * t) * 0.6 + signal.square(2 * np.pi * 116 * t) * 0.4
    return norm(lp(x, 2000) * np.minimum(1, (0.6 - t) / 0.05), 0.5)


def wind_gust(d=None):
    d = d or 2.5
    n = int(d * SR)
    t = np.arange(n) / SR
    x = sweep_filter_noise(d, 250, 900, q=1.0, shape=np.ones(n))
    g = 0.5 + 0.5 * np.sin(np.pi * t / d) * (0.7 + 0.3 * np.sin(2 * np.pi * 1.3 * t))
    return norm(x * g, 0.55)


def dun(d=None):
    out = np.zeros(int(2.2 * SR))
    for k, (f, t0, L) in enumerate([(98, 0.0, 0.3), (98, 0.35, 0.3), (73.4, 0.7, 1.4)]):
        tt = t_(L)
        x = sum(signal.sawtooth(2 * np.pi * f * m * tt) / m for m in (1, 2, 3)) * env_ad(len(tt), 0.01, L * 0.9, 2)
        x = lp(x, 900) + 0.6 * np.sin(2 * np.pi * f / 2 * tt) * env_ad(len(tt), 0.005, L, 2)
        out[int(t0 * SR):int(t0 * SR) + len(tt)] += x
    return norm(room(out, 1.0, 0.25), 0.85)


def splash_big(d=None):
    t = t_(1.4)
    x = lp(noise(len(t)), 3500) * env_ad(len(t), 0.01, 0.8, 3)
    bubbles = sum(np.sin(2 * np.pi * (500 + 900 * rng.random()) * (1 + t * 2) * t) * np.exp(-((t - rng.random()) * 12) ** 2) for _ in range(12)) * 0.1
    return norm(x + bubbles, 0.8)


def ding_ding(d=None):
    out = np.zeros(int(1.0 * SR))
    for k, f in enumerate((1318.5, 1760)):
        tt = t_(0.6)
        x = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)) * env_ad(len(tt), 0.002, 0.4, 4)
        out[int(k * 0.12 * SR):int(k * 0.12 * SR) + len(tt)] += x
    return norm(out, 0.55)


def run_patter(d=None):
    d = d or 1.0
    out = np.zeros(int(d * SR))
    k = 0
    while k * 0.09 < d - 0.05:
        tt = t_(0.05)
        x = np.sin(2 * np.pi * (500 + 120 * (k % 2)) * tt) * env_ad(len(tt), 0.0005, 0.02, 6)
        i = int(k * 0.09 * SR)
        out[i:i + len(x)] += x[: len(out) - i]
        k += 1
    return norm(out, 0.5)


def flag_flap(d=None):
    d = d or 1.5
    n = int(d * SR)
    t = np.arange(n) / SR
    x = bp(noise(n), 300, 2500) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 6 * t + np.sin(2 * np.pi * 1.1 * t) * 3)))
    return norm(x * np.minimum(1, np.minimum(t / 0.1, (d - t) / 0.3)), 0.4)


def radio_chatter(d=None):
    d = d or 1.2
    n = int(d * SR)
    x = bp(noise(n), 600, 3500) * 0.3
    beep = np.sin(2 * np.pi * 1450 * t_(0.12)) * 0.6
    x[: len(beep)] += beep
    gate = np.clip(lp(noise(n), 9) * 6, 0, 1)
    voice = bp(signal.sawtooth(2 * np.pi * np.cumsum(140 + 40 * lp(noise(n), 3) * 20) / SR), 400, 2500) * gate * 0.5
    return norm(x + voice, 0.45)


def boat_motor(d=None):
    d = d or 3.0
    t = t_(d)
    ph = 2 * np.pi * np.cumsum(np.full(len(t), 62.0) * (1 + 0.02 * np.sin(2 * np.pi * 0.4 * t))) / SR
    x = lp(signal.sawtooth(ph) + 0.3 * signal.sawtooth(2 * ph), 700) + 0.2 * bp(noise(len(t)), 800, 3000)
    return norm(x * np.minimum(1, np.minimum(t / 0.4, (d - t) / 0.4)), 0.5)


def pop_hi(d=None):
    t = t_(0.09)
    f = 2200 * np.exp(-t * 45) + 700
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(len(t), 0.0005, 0.03, 6), 0.55)


def chew(d=None):
    d = d or 1.0
    out = np.zeros(int(d * SR))
    k = 0
    while k * 0.22 < d - 0.1:
        tt = t_(0.07)
        x = bp(noise(len(tt)), 1200, 4000) * env_ad(len(tt), 0.002, 0.03, 5)
        out[int(k * 0.22 * SR):int(k * 0.22 * SR) + len(tt)] += x[: len(out) - int(k * 0.22 * SR)]
        k += 1
    return norm(out, 0.35)


SFX = dict(BASE)
SFX.update(slam=slam, boom=boom, vs_hit=vs_hit, tada=tada, swoosh_up=swoosh_up, punch_whoosh=punch_whoosh,
           glitch=glitch, phone_ring=phone_ring, type=type_, heli=heli, sonar=sonar, horn_big=horn_big, goat=goat,
           rimshot=rimshot, riser=riser, downlifter=downlifter, shutter=shutter, gasp=gasp, buzzer=buzzer,
           wind_gust=wind_gust, dun=dun, splash_big=splash_big, ding_ding=ding_ding, run_patter=run_patter,
           flag_flap=flag_flap, radio_chatter=radio_chatter, boat_motor=boat_motor, pop_hi=pop_hi, chew=chew)
