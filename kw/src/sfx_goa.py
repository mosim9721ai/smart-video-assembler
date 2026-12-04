"""Goa 1961 SFX: the Cod Wars set + war sounds (jets, bombs, gunfire, naval guns), all synthesized in code."""
import numpy as np
from scipy import signal
from .sfx_fork import SR, t_, env_ad, noise, bp, lp, hp, norm, rng
from .sfx_perejil import room
from .sfx_cod import SFX as BASE


def jet(d=None):
    """Low jet fly-over: filtered noise roar with a Doppler sweep and a whine."""
    d = d or 2.6
    t = t_(d)
    n = len(t)
    c = 0.45 * d
    prox = 1 / (1 + ((t - c) / (0.22 * d)) ** 2)
    roar = lp(noise(n), 1800) * 0.8 + bp(noise(n), 1500, 5000) * 0.35 * prox
    f = 1900 * (1 + 0.35 * np.tanh(-(t - c) / (0.12 * d)))
    whine = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.12
    x = (roar + whine) * (0.15 + 0.85 * prox)
    x *= np.minimum(1, t / 0.2) * np.minimum(1, (d - t) / 0.4)
    return norm(room(x, 1.2, 0.3), 0.9)


def bomb_whistle(d=None):
    d = d or 1.1
    t = t_(d)
    f = 1600 * np.exp(-t * 1.1) + 300
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.03)
    return norm(x * 0.6 + 0.08 * hp(noise(len(t)), 3000), 0.55)


def blast(d=None):
    """Big explosion: sub thump + crackling debris tail."""
    t = t_(2.6)
    n = len(t)
    sub = np.sin(2 * np.pi * (34 + 80 * np.exp(-t * 9)) * t) * env_ad(n, 0.002, 1.2, 3.0)
    body = lp(noise(n), 900) * env_ad(n, 0.003, 1.4, 2.6)
    crack = hp(noise(n), 2000) * env_ad(n, 0.001, 0.12, 8)
    debris = np.zeros(n)
    for k in range(40):
        st = int((0.15 + rng.random() * 1.6) * SR)
        L = int(0.02 * SR)
        if st + L < n:
            debris[st:st + L] += hp(noise(L), 1500) * np.hanning(L) * (0.2 + 0.5 * rng.random()) * np.exp(-st / SR * 1.5)
    return norm(room(sub * 1.2 + body * 0.8 + crack * 0.5 + debris, 1.6, 0.35), 0.98)


def rifles(d=None):
    """Scattered rifle fire (distant, not graphic)."""
    d = d or 1.6
    n = int(d * SR)
    out = np.zeros(n)
    tt = 0.0
    while tt < d - 0.1:
        L = int(0.18 * SR)
        i = int(tt * SR)
        tk = np.arange(L) / SR
        shot = (hp(noise(L), 700) * np.exp(-tk * 40) + 0.6 * np.sin(2 * np.pi * 90 * tk) * np.exp(-tk * 30))
        out[i:i + L] += shot[: n - i] * (0.4 + 0.6 * rng.random())
        tt += 0.07 + 0.25 * rng.random()
    return norm(room(out, 1.0, 0.35), 0.8)


def mg(d=None):
    """Machine-gun burst."""
    d = d or 1.0
    n = int(d * SR)
    out = np.zeros(n)
    for k in range(int(d / 0.075)):
        L = int(0.06 * SR)
        i = int(k * 0.075 * SR)
        tk = np.arange(L) / SR
        shot = hp(noise(L), 900) * np.exp(-tk * 60) + 0.5 * np.sin(2 * np.pi * 110 * tk) * np.exp(-tk * 45)
        if i + L < n:
            out[i:i + L] += shot * (0.7 + 0.3 * rng.random())
    return norm(room(out, 0.8, 0.3), 0.8)


def cannon(d=None):
    """Naval gun: sharp crack + deep boom."""
    t = t_(1.8)
    n = len(t)
    boom = np.sin(2 * np.pi * (48 + 60 * np.exp(-t * 12)) * t) * env_ad(n, 0.001, 0.9, 3.5)
    crack = hp(noise(n), 1200) * env_ad(n, 0.0005, 0.05, 10)
    rumble = lp(noise(n), 300) * env_ad(n, 0.01, 1.2, 2.5)
    return norm(room(boom + 0.7 * crack + 0.5 * rumble, 1.8, 0.4), 0.95)


def splash_shell(d=None):
    t = t_(1.2)
    n = len(t)
    x = bp(noise(n), 300, 4000) * env_ad(n, 0.005, 0.8, 3.5) + 0.4 * np.sin(2 * np.pi * 70 * t) * env_ad(n, 0.002, 0.3, 6)
    return norm(room(x, 1.0, 0.3), 0.8)


def telegraph(d=None):
    """Telegraph key clicks (Salazar's telegram)."""
    pattern = [0.06, 0.18, 0.06, 0.06, 0.18, 0.06, 0.18, 0.18, 0.06, 0.06]
    out = np.zeros(int(1.9 * SR))
    pos = 0.0
    for L in pattern:
        tt = t_(L)
        x = np.sin(2 * np.pi * 820 * tt) * np.minimum(1, np.minimum(tt / 0.004, (L - tt) / 0.004))
        click = hp(noise(int(0.01 * SR)), 2500) * np.hanning(int(0.01 * SR))
        i = int(pos * SR)
        out[i:i + len(x)] += x * 0.7
        out[i:i + len(click)] += click * 0.5
        pos += L + 0.06
    return norm(out, 0.5)


def siren(d=None):
    d = d or 2.4
    t = t_(d)
    f = 520 + 260 * (0.5 - 0.5 * np.cos(2 * np.pi * t / 1.2))
    x = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR, 0.5)
    x = lp(x, 2200) * np.minimum(1, t / 0.3) * np.minimum(1, (d - t) / 0.4)
    return norm(room(x, 1.5, 0.4), 0.5)


def heartbeat(d=None):
    d = d or 2.0
    n = int(d * SR)
    out = np.zeros(n)
    for k in range(int(d / 0.9) + 1):
        for off, a in ((0.0, 1.0), (0.22, 0.7)):
            i = int((k * 0.9 + off) * SR)
            L = int(0.18 * SR)
            tk = np.arange(L) / SR
            b = np.sin(2 * np.pi * 52 * tk) * np.exp(-tk * 22) * a
            if i + L < n:
                out[i:i + L] += b
    return norm(out, 0.7)


def flag_plant(d=None):
    t = t_(0.7)
    n = len(t)
    thunk = np.sin(2 * np.pi * (70 + 120 * np.exp(-t * 30)) * t) * env_ad(n, 0.001, 0.25, 6)
    flap = bp(noise(n), 500, 3000) * env_ad(n, 0.05, 0.5, 4) * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * t))
    return norm(thunk + 0.4 * flap, 0.85)


def veto(d=None):
    t = t_(1.4)
    n = len(t)
    low = np.sin(2 * np.pi * 55 * t) * env_ad(n, 0.002, 1.0, 3)
    hit = lp(noise(n), 1200) * env_ad(n, 0.001, 0.2, 9)
    gong = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * dc) for f, a, dc in [(110, 0.6, 2), (233, 0.35, 3), (377, 0.2, 4)])
    return norm(room(low + hit + gong, 1.6, 0.4), 0.95)


SFX = dict(BASE)
SFX.update(jet=jet, bomb_whistle=bomb_whistle, blast=blast, rifles=rifles, mg=mg, cannon=cannon,
           splash_shell=splash_shell, telegraph=telegraph, siren=siren, heartbeat=heartbeat,
           flag_plant=flag_plant, veto=veto)
