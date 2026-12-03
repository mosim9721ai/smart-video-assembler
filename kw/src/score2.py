"""Procedural score v2: punchy, beat-grid music (all synthesized here; original patterns and melodies).

Sections are placed on one absolute beat grid (tl["bpm"], tl["beat0"]) so every style change stays in time.
Styles: groove, drop, tiptoe, military, build, action, calm, stop.
"""
import math
import numpy as np
from scipy import signal

SR = 48000
rng = np.random.default_rng(124)
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def hz(name):
    n, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((NOTE[n] + (o + 1) * 12 - 69) / 12)


def lp(x, f):
    return signal.sosfilt(signal.butter(2, min(f, SR / 2 - 200), btype="low", fs=SR, output="sos"), x)


def hp(x, f):
    return signal.sosfilt(signal.butter(2, f, btype="high", fs=SR, output="sos"), x)


def bp(x, a, b):
    return signal.sosfilt(signal.butter(2, [a, b], btype="band", fs=SR, output="sos"), x)


def tt(d):
    return np.arange(int(d * SR)) / SR


def place(buf, x, t0):
    i = int(round(t0 * SR))
    if i >= len(buf) or i + len(x) <= 0:
        return
    if i < 0:
        x = x[-i:]; i = 0
    j = min(len(buf), i + len(x))
    buf[i:j] += x[: j - i]


# ------------------------------------------------------------------ drums
def kick(v=1.0):
    t = tt(0.4)
    x = np.sin(2 * np.pi * (45 + 110 * np.exp(-t * 35)) * t) * np.exp(-t * 7.5)
    x += 0.4 * hp(rng.standard_normal(len(t)), 3000) * np.exp(-t * 300)
    return np.tanh(x * 1.6) * v


def clap(v=1.0):
    t = tt(0.35)
    n = bp(rng.standard_normal(len(t)), 900, 5000)
    e = np.zeros(len(t))
    for k, off in enumerate((0.0, 0.011, 0.022)):
        i = int(off * SR)
        e[i:] += np.exp(-np.arange(len(t) - i) / SR * (60 if k < 2 else 16))
    body = np.sin(2 * np.pi * 210 * t) * np.exp(-t * 35) * 0.4
    return (n * e * 0.8 + body) * v


def snare(v=1.0):
    t = tt(0.25)
    return (hp(rng.standard_normal(len(t)), 1800) * np.exp(-t * 24) * 0.75 + np.sin(2 * np.pi * 185 * t) * np.exp(-t * 30) * 0.5) * v


def hat(v=1.0, open_=False):
    t = tt(0.25 if open_ else 0.05)
    return hp(rng.standard_normal(len(t)), 7500) * np.exp(-t * (12 if open_ else 90)) * v


def tom(f=110, v=1.0):
    t = tt(0.4)
    return np.sin(2 * np.pi * f * (1 + 0.6 * np.exp(-t * 18)) * t) * np.exp(-t * 8) * v


def timp(f=hz("A1"), v=1.0):
    t = tt(1.2)
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 1.5 * t)) * np.exp(-t * 3.2) * v


def crash(v=1.0):
    t = tt(1.6)
    return hp(rng.standard_normal(len(t)), 4500) * np.exp(-t * 2.6) * v


def snap(v=1.0):
    t = tt(0.08)
    return bp(rng.standard_normal(len(t)), 1500, 6000) * np.exp(-t * 80) * v


# ------------------------------------------------------------------ tonal
def bass(f, d, v=1.0, cut=900):
    t = tt(d + 0.05)
    x = signal.sawtooth(2 * np.pi * f * t) * 0.6 + np.sin(2 * np.pi * f * t) * 0.8
    env = np.minimum(1, t / 0.004) * np.exp(-t * 4.5)
    env[-int(0.03 * SR):] *= np.linspace(1, 0, int(0.03 * SR))
    return lp(x, cut) * env * v


def b808(f, d, v=1.0, glide=None):
    t = tt(d + 0.1)
    fr = np.full(len(t), f) if glide is None else f * (glide / f) ** np.minimum(1, t / 0.12)
    x = np.sin(2 * np.pi * np.cumsum(fr) / SR)
    env = np.minimum(1, t / 0.003) * np.exp(-t * 2.2)
    env[-int(0.04 * SR):] *= np.linspace(1, 0, int(0.04 * SR))
    return np.tanh(x * 2.2) * env * v


def pluck(f, d=0.25, v=1.0, cut=3200):
    t = tt(d + 0.25)
    x = signal.square(2 * np.pi * f * t, 0.3) * 0.5 + signal.sawtooth(2 * np.pi * f * 1.004 * t) * 0.4
    env = np.minimum(1, t / 0.002) * np.exp(-t * 11)
    return lp(x, cut) * env * v


def marimba(f, v=1.0):
    t = tt(0.6)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 8) + 0.35 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 28)) * np.minimum(1, t / 0.002) * v


def pizz(f, v=1.0):
    t = tt(0.4)
    x = sum((0.55 ** k) * np.sin(2 * np.pi * f * (k + 1) * t) * np.exp(-t * (14 + 6 * k)) for k in range(4))
    return x * np.minimum(1, t / 0.002) * v


def stab(freqs, d=0.2, v=1.0):
    t = tt(d + 0.15)
    x = sum(signal.sawtooth(2 * np.pi * f * t) + signal.sawtooth(2 * np.pi * f * 1.006 * t) for f in freqs) / (2 * len(freqs))
    fe = 900 + 3500 * np.exp(-t * 14)
    y = np.zeros(len(t))
    for i in range(0, len(t), 512):
        sos = signal.butter(2, min(fe[i], SR / 2 - 200), btype="low", fs=SR, output="sos")
        y[i:i + 512] = signal.sosfilt(sos, x[max(0, i - 1024):i + 512])[-len(x[i:i + 512]):]
    env = np.minimum(1, t / 0.005) * np.exp(-t * 6)
    return y * env * v


def pad(freqs, d, v=1.0, cut=1600):
    t = tt(d + 0.4)
    x = sum(signal.sawtooth(2 * np.pi * f * (1 + det) * t + rng.random() * 6) for f in freqs for det in (-0.004, 0, 0.004))
    x = lp(x / (3 * len(freqs)), cut)
    env = np.minimum(1, t / 0.25) * np.minimum(1, np.maximum(0, (d + 0.4 - t) / 0.4))
    return x * env * v


def chord(root, kind="maj", octv=4):
    r = NOTE[root] + (octv + 1) * 12
    iv = {"maj": [0, 4, 7], "min": [0, 3, 7], "sus": [0, 5, 7], "dom7": [0, 4, 7, 10]}[kind]
    return [440.0 * 2 ** ((r + i - 69) / 12) for i in iv]


PROG = [("C", "maj"), ("G", "maj"), ("A", "min"), ("F", "maj")]
PROG_MIL = [("A", "min"), ("F", "maj"), ("G", "maj"), ("E", "maj")]
# catchy 2-bar lead motif (16th steps: note or None)
MOTIF = ["C5", None, "E5", "G5", None, "E5", "D5", "C5", "A4", None, "C5", "E5", None, "D5", "C5", "G4",
         "C5", None, "E5", "G5", None, "A5", "G5", "E5", "F5", None, "E5", "D5", None, "C5", "D5", None]


# ------------------------------------------------------------------ style step functions
# each gets (buf, beat_index, t_beat, beat_len, sec_pos(0..1), sec) and places events for that beat
def st_groove(buf, b, tb, B, pos, sec, heavy=False):
    bar, bi = divmod(b, 4)
    root, kind = PROG[bar % 4]
    rootf = chord(root, kind, 2)[0]
    if bi in (0, 2):
        place(buf, kick(0.95), tb)
    if bi == 3 and bar % 2 == 1:
        place(buf, kick(0.6), tb + B * 0.5)
    if bi in (1, 3):
        place(buf, clap(0.7 if not heavy else 0.85), tb)
    for k in range(2):
        place(buf, hat(0.22 if k else 0.3), tb + k * B / 2)
    if bar % 4 == 3 and bi == 3:
        for k in range(4):
            place(buf, hat(0.18), tb + k * B / 4)
    # bass: 8ths with octave jump
    for k in range(2):
        f = rootf * (2 if (k == 1 and bi % 2 == 1) else 1)
        if heavy and k == 0 and bi == 0:
            place(buf, b808(rootf / 2 * 2, B * 1.6, 0.9, glide=rootf), tb)
        else:
            place(buf, bass(f, B * 0.45, 0.55 if not heavy else 0.6), tb + k * B / 2)
    # lead motif (16th steps)
    for k in range(4):
        step = ((bar % 2) * 16 + bi * 4 + k)
        n = MOTIF[step]
        if n:
            place(buf, pluck(hz(n) * (2 if heavy else 1) / (1 if heavy else 1), 0.2, 0.30), tb + k * B / 4)
    # off-beat marimba comp
    cf = chord(root, kind, 4)
    place(buf, marimba(cf[(bi + bar) % 3], 0.22), tb + B / 2)
    if heavy and bi == 0 and bar % 4 == 0:
        place(buf, crash(0.35), tb)


def st_drop(buf, b, tb, B, pos, sec):
    st_groove(buf, b, tb, B, pos, sec, heavy=True)


def st_tiptoe(buf, b, tb, B, pos, sec):
    bar, bi = divmod(b, 4)
    line = ["A2", "C3", "D3", "D#3", "E3", "D3", "C3", "B2"]
    place(buf, pizz(hz(line[b % 8]), 0.75), tb)
    if bi in (1, 3):
        place(buf, snap(0.55), tb)
    if bi == 3:
        place(buf, marimba(hz("E5") if bar % 2 else hz("D#5"), 0.25), tb + B / 2)
    place(buf, hat(0.08), tb + B / 2)


def st_military(buf, b, tb, B, pos, sec):
    bar, bi = divmod(b, 4)
    root, kind = PROG_MIL[bar % 4]
    place(buf, kick(0.8), tb)
    if bi == 0:
        place(buf, timp(chord(root, kind, 1)[0], 0.6), tb)
        place(buf, stab(chord(root, kind, 3), 0.35, 0.5), tb)
        place(buf, pad(chord(root, kind, 3), 4 * B, 0.25, cut=1100), tb)
    if bi == 2:
        place(buf, stab(chord(root, kind, 3), 0.18, 0.35), tb + B / 2)
    for k, v in enumerate([0.5, 0.2, 0.35, 0.25]):
        place(buf, snare(v), tb + k * B / 4)
    place(buf, bass(chord(root, kind, 2)[0], B * 0.4, 0.5, cut=600), tb)


def st_build(buf, b, tb, B, pos, sec):
    n = 2 if pos < 0.4 else 4 if pos < 0.75 else 8
    for k in range(n):
        u = pos + k / n * (1 / max(1, sec["nbeats"]))
        place(buf, snare(0.2 + 0.55 * u), tb + k * B / n)
    place(buf, kick(0.5 + 0.4 * pos), tb)
    if b % 4 == 0:
        root, kind = PROG[(b // 4) % 4]
        place(buf, pad(chord(root, kind, 3), 4 * B, 0.2 + 0.2 * pos, cut=600 + 3000 * pos), tb)


def st_action(buf, b, tb, B, pos, sec):
    bar, bi = divmod(b, 4)
    root, kind = PROG_MIL[bar % 4]
    rootf = chord(root, kind, 2)[0]
    place(buf, kick(0.95), tb)
    if bi in (1, 3):
        place(buf, clap(0.7), tb)
    for k in range(4):
        place(buf, hat(0.22 if k % 2 else 0.12), tb + k * B / 4)
        place(buf, bass(rootf * (2 if k % 2 else 1), B * 0.22, 0.5), tb + k * B / 4)
    if bi == 0:
        place(buf, stab(chord(root, kind, 4), 0.25, 0.4), tb)
    if bar % 2 == 1 and bi == 3:
        for k, f in enumerate((220, 180, 140, 110)):
            place(buf, tom(f, 0.5), tb + k * B / 4)


def st_calm(buf, b, tb, B, pos, sec):
    bar, bi = divmod(b, 4)
    root, kind = [("F", "maj"), ("C", "maj"), ("A", "min"), ("G", "sus")][bar % 4]
    if bi == 0:
        place(buf, pad(chord(root, kind, 3), 4 * B, 0.35, cut=1400), tb)
    cf = chord(root, kind, 5)
    place(buf, marimba(cf[bi % 3], 0.16), tb)
    if bi % 2 == 1:
        place(buf, hat(0.06), tb)


def banjo_pluck(f, v=1.0):
    t = tt(0.45)
    x = sum((0.6 ** k) * np.sin(2 * np.pi * f * (k + 1) * t) * np.exp(-t * (10 + 7 * k)) for k in range(5))
    return x * np.minimum(1, t / 0.001) * v


PROG_HOE = [("G", "maj"), ("C", "maj"), ("G", "maj"), ("D", "maj")]
ROLL = [0, 1, 2, 0, 1, 2, 0, 2]          # forward roll over chord tones (8ths)
FIDDLE = ["D5", "B4", "G4", "B4", "D5", "E5", "D5", "B4", "C5", "E5", "G5", "E5", "D5", "B4", "A4", "G4"]


def st_hoedown(buf, b, tb, B, pos, sec, heavy=False):
    """Frontier boom-chick: bass on 1 & 3 (root/fifth), chord chick on 2 & 4, banjo roll, fiddle-ish lead."""
    bar, bi = divmod(b, 4)
    root, kind = PROG_HOE[bar % 4]
    cf = chord(root, kind, 3)
    bf = chord(root, kind, 2)
    place(buf, bass(bf[0] if bi in (0, 1) else bf[2], B * 0.45, 0.6, cut=700), tb)
    if bi in (1, 3):
        place(buf, stab([f * 2 for f in cf], 0.12, 0.28), tb)
        place(buf, snap(0.35), tb)
    if bi in (0, 2):
        place(buf, kick(0.7 if heavy else 0.55), tb)
    hi = chord(root, kind, 4)
    for k in range(2):
        idx = ROLL[(bi * 2 + k) % 8]
        place(buf, banjo_pluck(hi[idx], 0.26), tb + k * B / 2)
    n = FIDDLE[(bar % 4) * 4 + bi]
    if (bar + bi) % 2 == 0 or heavy:
        place(buf, pluck(hz(n), 0.35, 0.22, cut=2600), tb)
    if heavy:
        for k in range(2):
            place(buf, hat(0.18), tb + k * B / 2 + B / 4)


def st_hoedown_drop(buf, b, tb, B, pos, sec):
    st_hoedown(buf, b, tb, B, pos, sec, heavy=True)


def st_somber(buf, b, tb, B, pos, sec):
    """Serious beats: soft minor pads + sparse piano-like plucks, no drums."""
    bar, bi = divmod(b, 4)
    root, kind = [("A", "min"), ("F", "maj"), ("C", "maj"), ("E", "min")][bar % 4]
    if bi == 0:
        place(buf, pad(chord(root, kind, 3), 4 * B, 0.32, cut=1100), tb)
    if bi in (0, 2):
        place(buf, marimba(chord(root, kind, 4)[bi // 2 % 3] * 0.5, 0.16), tb)


def st_epic(buf, b, tb, B, pos, sec):
    """Cinematic drive: big kick on 1 and 3, toms, low stabs, rising pad (map montages)."""
    bar, bi = divmod(b, 4)
    root, kind = [("D", "min"), ("A#", "maj"), ("F", "maj"), ("C", "maj")][bar % 4]
    place(buf, kick(0.95 if bi in (0, 2) else 0.5), tb)
    if bi in (1, 3):
        place(buf, clap(0.55), tb)
    for k in range(2):
        place(buf, hat(0.16), tb + k * B / 2 + B / 4)
    place(buf, bass(chord(root, kind, 2)[0], B * 0.45, 0.55, cut=600), tb)
    place(buf, bass(chord(root, kind, 2)[0], B * 0.2, 0.4, cut=600), tb + B / 2)
    if bi == 0:
        place(buf, pad(chord(root, kind, 3) + [chord(root, kind, 4)[0]], 4 * B, 0.3, cut=1600 + 900 * (bar % 2)), tb)
        place(buf, stab(chord(root, kind, 3), 0.3, 0.42), tb)
    if bar % 2 == 1 and bi == 3:
        for k, f in enumerate((196, 165, 147, 123)):
            place(buf, tom(f, 0.45), tb + k * B / 4)


STYLES = dict(somber=st_somber, epic=st_epic, hoedown=st_hoedown, hoedown_drop=st_hoedown_drop, groove=st_groove, drop=st_drop, tiptoe=st_tiptoe, military=st_military, build=st_build,
              action=st_action, calm=st_calm)
LEVEL = dict(somber=0.55, epic=0.9, hoedown=0.85, hoedown_drop=0.9, groove=0.85, drop=0.9, tiptoe=0.8, military=0.85, build=0.8, action=0.9, calm=0.7)


def render(tl):
    bpm = tl["bpm"]
    B = 60.0 / bpm
    b0 = tl.get("beat0", 0.0)
    total = tl["total"]
    out = np.zeros(int((total + 2) * SR))
    secs = sorted(tl["music"], key=lambda m: m["t"])
    for i, m in enumerate(secs):
        t0 = max(0.0, m["t"])
        t1 = secs[i + 1]["t"] if i + 1 < len(secs) else total + 0.6
        if m["style"] == "stop" or t1 <= t0:
            continue
        fn = STYLES[m["style"]]
        buf = np.zeros_like(out)
        first = math.ceil((t0 - b0) / B - 1e-6)
        last = math.floor((t1 - b0) / B - 1e-6)
        nb = max(1, last - first + 1)
        sec = dict(nbeats=nb)
        for b in range(first, last + 1):
            tb = b0 + b * B
            fn(buf, b, tb, B, (b - first) / nb, sec)
        # hard gate to the section window (tiny fades)
        i0, i1 = int(t0 * SR), min(len(out), int(t1 * SR))
        g = np.zeros(len(out))
        g[i0:i1] = 1.0
        f = int(0.008 * SR)
        g[i0:i0 + f] = np.linspace(0, 1, f)
        tail = int(0.12 * SR) if (i + 1 < len(secs) and secs[i + 1]["style"] != "stop") else int(0.012 * SR)
        g[i1:i1 + tail] = np.linspace(1, 0, len(g[i1:i1 + tail]))
        out += buf * g * LEVEL.get(m["style"], 0.85) * m.get("gain", 1.0)
    out = np.tanh(out * 1.3) / 1.3
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.85
    return out[: int(total * SR) + SR]
