"""Original synthesized sound effects (numpy only, no samples). 48 kHz mono float32.

Each entry: name -> fn(dur) returning a numpy array. `dur` is the prop/cue duration hint (seconds) or None.
"""
import numpy as np
from scipy import signal

SR = 48000
rng = np.random.default_rng(1940)


def t_(d):
    return np.arange(int(d * SR)) / SR


def env_ad(n, a=0.005, d=0.2, curve=4.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) * curve / max(d, 1e-4))
    return e


def noise(n):
    return rng.standard_normal(n).astype(np.float32)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def lp(x, f, order=2):
    sos = signal.butter(order, f, btype="low", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def hp(x, f, order=2):
    sos = signal.butter(order, f, btype="high", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) + 1e-9
    return (x / m * peak).astype(np.float32)


def sweep_filter_noise(d, f0, f1, q=3.0, shape=None):
    n = int(d * SR)
    x = noise(n)
    out = np.zeros(n)
    block = 512
    for i in range(0, n, block):
        u = i / max(1, n - 1)
        f = f0 * (f1 / f0) ** u
        lo, hi = max(40, f / (1 + 1 / q)), min(SR / 2 - 100, f * (1 + 1 / q))
        sos = signal.butter(2, [lo, hi], btype="band", fs=SR, output="sos")
        seg = x[max(0, i - 2048): i + block]
        y = signal.sosfilt(sos, seg)[-min(block, n - i):]
        out[i:i + len(y)] = y
    e = shape if shape is not None else np.sin(np.linspace(0, np.pi, n)) ** 1.5
    return norm(out * e)


def whoosh(d=None):
    return sweep_filter_noise(0.42, 500, 3500, q=2.0)


def whoosh_small(d=None):
    return norm(sweep_filter_noise(0.25, 900, 4500, q=2.5), 0.6)


def whoosh_long(d=None):
    return sweep_filter_noise(0.9, 250, 4000, q=1.6)


def pop(d=None):
    t = t_(0.12)
    f = 900 * np.exp(-t * 30) + 300
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(len(t), 0.001, 0.05, 5)
    return norm(x, 0.8)


def pop_soft(d=None):
    t = t_(0.10)
    f = 1500 * np.exp(-t * 40) + 500
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(len(t), 0.001, 0.04, 6)
    return norm(x, 0.45)


def stamp(d=None):
    t = t_(0.45)
    thud = np.sin(2 * np.pi * (70 + 60 * np.exp(-t * 25)) * t) * env_ad(len(t), 0.001, 0.18, 5)
    slap = bp(noise(len(t)), 900, 5000) * env_ad(len(t), 0.0005, 0.03, 6)
    return norm(thud * 0.9 + slap * 0.6, 0.95)


def impact(d=None):
    t = t_(1.4)
    boom = np.sin(2 * np.pi * (45 + 80 * np.exp(-t * 12)) * t) * env_ad(len(t), 0.002, 0.9, 4)
    crack = lp(noise(len(t)), 3000) * env_ad(len(t), 0.001, 0.08, 6)
    return norm(boom + 0.5 * crack, 0.95)


def counter(d=None):
    d = min(max(d or 1.2, 0.5), 1.6)
    out = np.zeros(int(d * SR))
    n_ticks = 16
    for k in range(n_ticks):
        u = k / (n_ticks - 1)
        ti = (1 - (1 - u) ** 2) * (d * 0.75)
        i = int(ti * SR)
        tt = t_(0.03)
        tick = np.sin(2 * np.pi * (1800 + 600 * u) * tt) * env_ad(len(tt), 0.0005, 0.01, 6)
        out[i:i + len(tick)] += tick[: len(out) - i]
    tt = t_(0.35)
    ding = (np.sin(2 * np.pi * 1320 * tt) + 0.5 * np.sin(2 * np.pi * 2640 * tt)) * env_ad(len(tt), 0.002, 0.25, 4)
    i = int(d * 0.8 * SR)
    out[i:i + len(ding)] += ding[: len(out) - i] * 0.8
    return norm(out, 0.6)


def ding(d=None):
    tt = t_(1.0)
    x = sum(a * np.sin(2 * np.pi * f * tt) for f, a in [(880, 1), (1760, 0.4), (2640, 0.2)]) * env_ad(len(tt), 0.002, 0.6, 4)
    return norm(x, 0.6)


def plane(d=None):
    d = d or 4.0
    t = t_(d)
    f0 = 92
    dop = 1 + 0.06 * np.cos(np.linspace(0, np.pi, len(t)))
    ph = 2 * np.pi * np.cumsum(f0 * dop) / SR
    saw = sum(np.sin(k * ph) / k for k in range(1, 14))
    am = 1 + 0.35 * np.sin(ph * 0.5)
    x = lp(saw * am, 1600) + 0.15 * bp(noise(len(t)), 300, 2000)
    e = np.sin(np.linspace(0, np.pi, len(t))) ** 1.2
    return norm(x * e, 0.85)


def crowd(d=None):
    d = d or 4.0
    n = int(d * SR)
    x = np.zeros(n)
    for k in range(10):
        f = 160 + rng.random() * 220
        mod = lp(noise(n), 6) * 25
        ph = 2 * np.pi * np.cumsum(f + mod) / SR
        voice = np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)
        gate = np.clip(lp(noise(n), 3) * 3, 0, 1)
        x += voice * gate
    x = bp(x, 200, 2500) + 0.3 * bp(noise(n), 300, 1500)
    e = np.minimum(1, np.minimum(np.arange(n) / (0.4 * SR), (n - np.arange(n)) / (0.4 * SR)))
    return norm(x * e, 0.5)


def waves(d=None):
    d = d or 6.0
    n = int(d * SR)
    x = lp(noise(n), 900)
    swell = 0.5 + 0.5 * np.sin(2 * np.pi * np.arange(n) / SR / 3.2) ** 2
    e = np.minimum(1, np.minimum(np.arange(n) / (0.6 * SR), (n - np.arange(n)) / (0.6 * SR)))
    return norm(x * swell * e, 0.45)


def wind(d=None):
    d = d or 6.0
    n = int(d * SR)
    x = sweep_filter_noise(d, 300, 500, q=1.2, shape=np.ones(n))
    gust = 0.6 + 0.4 * lp(noise(n), 0.8) * 4
    e = np.minimum(1, np.minimum(np.arange(n) / (0.6 * SR), (n - np.arange(n)) / (0.6 * SR)))
    return norm(x * np.clip(gust, 0.2, 1.5) * e, 0.4)


def gulls(d=None):
    d = d or 3.0
    out = np.zeros(int(d * SR))
    for k in range(4):
        st = rng.random() * (d - 0.6)
        tt = t_(0.45)
        f = 1400 + 700 * np.sin(np.linspace(0, np.pi, len(tt))) - 500 * np.linspace(0, 1, len(tt))
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(len(tt), 0.02, 0.3, 3)
        x = x + 0.3 * np.sin(2 * 2 * np.pi * np.cumsum(f) / SR) * env_ad(len(tt), 0.02, 0.3, 3)
        i = int(st * SR)
        out[i:i + len(x)] += x[: len(out) - i]
    return norm(out, 0.35)


def fire(d=None):
    d = d or 3.0
    n = int(d * SR)
    base = lp(noise(n), 500) * 0.5
    crk = np.zeros(n)
    for k in range(int(d * 25)):
        i = rng.integers(0, n - 400)
        crk[i:i + 300] += bp(noise(300), 2000, 8000) * env_ad(300, 0.0003, 0.002, 6) * rng.random()
    e = np.minimum(1, np.minimum(np.arange(n) / (0.3 * SR), (n - np.arange(n)) / (0.4 * SR)))
    return norm((base + crk) * e, 0.6)


def paper(d=None):
    d = d or 0.6
    n = int(d * SR)
    x = bp(noise(n), 1500, 7000) * np.clip(lp(noise(n), 30) * 4, 0, 1)
    return norm(x * np.sin(np.linspace(0, np.pi, n)), 0.5)


def march(d=None):
    d = d or 2.0
    out = np.zeros(int(d * SR))
    step = 0.36
    k = 0
    while k * step < d - 0.1:
        tt = t_(0.12)
        x = np.sin(2 * np.pi * 110 * tt) * env_ad(len(tt), 0.001, 0.04, 6) + 0.5 * bp(noise(len(tt)), 500, 3000) * env_ad(len(tt), 0.0005, 0.02, 6)
        i = int(k * step * SR)
        out[i:i + len(x)] += x[: len(out) - i] * (0.8 + 0.2 * (k % 2))
        k += 1
    return norm(out, 0.6)


def horn(d=None):
    d = d or 1.6
    t = t_(d)
    f = 110
    x = sum(np.sin(2 * np.pi * f * k * t) / k ** 0.8 for k in range(1, 10))
    e = np.minimum(1, t / 0.08) * np.minimum(1, (d - t) / 0.3)
    return norm(lp(x, 1200) * e, 0.8)


def radio(d=None):
    d = d or 1.0
    n = int(d * SR)
    x = bp(noise(n), 800, 5000) * (0.5 + 0.5 * np.clip(lp(noise(n), 20) * 5, 0, 1))
    t = t_(d)
    tune = np.sin(2 * np.pi * np.cumsum(600 + 500 * np.sin(t * 7)) / SR) * 0.3
    e = np.minimum(1, np.minimum(t / 0.05, (d - t) / 0.2))
    return norm((x + tune) * e, 0.45)


def slide_down(d=None):
    t = t_(0.9)
    f = 1200 * np.exp(-t * 2.2) + 200
    vib = 1 + 0.02 * np.sin(2 * np.pi * 7 * t)
    x = np.sin(2 * np.pi * np.cumsum(f * vib) / SR) * np.minimum(1, t / 0.02) * np.minimum(1, (0.9 - t) / 0.1)
    return norm(x, 0.55)


def slide_up(d=None):
    t = t_(0.5)
    f = 300 * np.exp(t * 3.0)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / 0.02) * np.minimum(1, (0.5 - t) / 0.08)
    return norm(x, 0.5)


def scratch(d=None):
    t = t_(0.5)
    f = 300 + 900 * np.abs(np.sin(2 * np.pi * 3 * t))
    x = bp(noise(len(t)), 300, 4000) * 0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(f) / SR)
    return norm(x * env_ad(len(t), 0.003, 0.35, 3), 0.7)


def knock(d=None):
    out = np.zeros(int(0.7 * SR))
    for k in range(3):
        tt = t_(0.09)
        x = np.sin(2 * np.pi * 180 * tt) * env_ad(len(tt), 0.0005, 0.03, 6) + 0.4 * bp(noise(len(tt)), 400, 2500) * env_ad(len(tt), 0.0005, 0.01, 6)
        i = int(k * 0.18 * SR)
        out[i:i + len(x)] += x
    return norm(out, 0.8)


def coins(d=None):
    d = d or 1.2
    out = np.zeros(int(d * SR))
    for k in range(18):
        st = rng.random() * (d - 0.25)
        tt = t_(0.2)
        f = 3000 + rng.random() * 3500
        x = np.sin(2 * np.pi * f * tt) * env_ad(len(tt), 0.0005, 0.08, 5)
        i = int(st * SR)
        out[i:i + len(x)] += x * (0.5 + 0.5 * rng.random())
    return norm(out, 0.45)


def bell(d=None):
    tt = t_(1.6)
    x = sum(a * np.sin(2 * np.pi * f * tt) * np.exp(-tt * dcy) for f, a, dcy in [(660, 1, 2.5), (1585, 0.5, 4), (2140, 0.3, 6)])
    return norm(x, 0.6)


def boing(d=None):
    t = t_(0.4)
    f = 220 + 160 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 6)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(len(t), 0.002, 0.3, 4)
    return norm(x, 0.55)


def thud(d=None):
    t = t_(0.3)
    x = np.sin(2 * np.pi * (60 + 50 * np.exp(-t * 30)) * t) * env_ad(len(t), 0.001, 0.12, 5)
    return norm(x, 0.8)


def drumroll(d=None):
    d = d or 1.0
    n = int(d * SR)
    x = bp(noise(n), 200, 3000) * (0.6 + 0.4 * np.sin(2 * np.pi * 28 * np.arange(n) / SR) ** 2)
    e = np.linspace(0.3, 1, n)
    return norm(x * e, 0.5)


def hammer(d=None):
    d = d or 2.0
    out = np.zeros(int(d * SR))
    k = 0
    while k * 0.42 < d - 0.1:
        tt = t_(0.1)
        x = np.sin(2 * np.pi * 900 * tt) * env_ad(len(tt), 0.0003, 0.02, 6) + 0.5 * bp(noise(len(tt)), 1500, 6000) * env_ad(len(tt), 0.0003, 0.01, 6)
        i = int((k * 0.42 + 0.03 * rng.random()) * SR)
        out[i:i + len(x)] += x[: len(out) - i]
        k += 1
    return norm(out, 0.5)


def cheer(d=None):
    d = d or 1.5
    n = int(d * SR)
    x = bp(noise(n), 500, 3500) * np.clip(np.sin(np.linspace(0, np.pi, n)) * 1.4, 0, 1)
    return norm(x + 0.3 * crowd(d)[:n], 0.5)


def splash(d=None):
    t = t_(0.8)
    x = lp(noise(len(t)), 2500) * env_ad(len(t), 0.005, 0.4, 4)
    return norm(x, 0.7)


def sizzle(d=None):
    d = d or 1.5
    n = int(d * SR)
    x = hp(noise(n), 4000) * np.exp(-np.arange(n) / SR * 1.5)
    return norm(x, 0.35)


def tick(d=None):
    tt = t_(0.05)
    return norm(np.sin(2 * np.pi * 2500 * tt) * env_ad(len(tt), 0.0003, 0.01, 6), 0.4)


def engine(d=None):
    d = d or 4.0
    t = t_(d)
    ph = 2 * np.pi * np.cumsum(np.full(len(t), 48.0)) / SR
    x = lp(sum(np.sin(k * ph) / k for k in range(1, 8)), 300) + 0.2 * lp(noise(len(t)), 200)
    e = np.minimum(1, np.minimum(t / 0.5, (d - t) / 0.5))
    return norm(x * e, 0.5)


SFX = dict(whoosh=whoosh, whoosh_small=whoosh_small, whoosh_long=whoosh_long, pop=pop, pop_soft=pop_soft,
           stamp=stamp, impact=impact, counter=counter, ding=ding, plane=plane, crowd=crowd, waves=waves,
           wind=wind, gulls=gulls, fire=fire, paper=paper, march=march, horn=horn, radio=radio,
           slide_down=slide_down, slide_up=slide_up, scratch=scratch, knock=knock, coins=coins, bell=bell,
           boing=boing, thud=thud, drumroll=drumroll, hammer=hammer, cheer=cheer, splash=splash, sizzle=sizzle,
           tick=tick, engine=engine)
