"""Procedural music score (numpy synthesis). Section styles:
comic, sneaky, tension, sad, calm, march, anthem, victory, stop (silence for comic beats).
All original: simple synthesized instruments, chord progressions written here.
"""
import math
import numpy as np
from scipy import signal

SR = 48000
BPM = 112
BEAT = 60.0 / BPM
rng = np.random.default_rng(10)

A4 = 440.0
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def hz(name):
    """'C4', 'F#3' -> Hz"""
    n, o = name[:-1], int(name[-1])
    k = NOTE[n] + (o + 1) * 12
    return A4 * 2 ** ((k - 69) / 12)


def chord(root, kind="maj", octave=4):
    r = NOTE[root] + (octave + 1) * 12
    iv = {"maj": [0, 4, 7], "min": [0, 3, 7], "sus": [0, 5, 7], "dim": [0, 3, 6], "maj7": [0, 4, 7, 11],
          "min7": [0, 3, 7, 10], "dom7": [0, 4, 7, 10]}[kind]
    return [A4 * 2 ** ((r + i - 69) / 12) for i in iv]


def env(n, a, d, s, r, sus_len):
    a, d, r = int(a * SR), int(d * SR), int(r * SR)
    sl = max(0, int(sus_len * SR) - a - d)
    e = np.concatenate([np.linspace(0, 1, max(1, a)), np.linspace(1, s, max(1, d)), np.full(sl, s),
                        np.linspace(s, 0, max(1, r))])
    if len(e) < n:
        e = np.pad(e, (0, n - len(e)))
    return e[:n]


def lp(x, f):
    sos = signal.butter(2, min(f, SR / 2 - 100), btype="low", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def hp(x, f):
    sos = signal.butter(2, f, btype="high", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


# ------------------------------------------------------------------ instruments
def pluck(f, dur, vel=1.0, bright=0.5):
    n = int((dur + 0.4) * SR)
    t = np.arange(n) / SR
    x = sum((0.6 ** k) * np.sin(2 * np.pi * f * (k + 1) * t) * np.exp(-t * (6 + 5 * k) * (1.2 - bright)) for k in range(5))
    return x * np.minimum(1, t / 0.003) * vel


def marimba(f, dur, vel=1.0):
    n = int((dur + 0.5) * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 7) + 0.35 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 25)
    return x * np.minimum(1, t / 0.002) * vel


def pad(freqs, dur, vel=1.0, cutoff=1800, a=0.4, r=0.6):
    n = int((dur + r) * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.11):
            ff = f * 2 ** (det / 12)
            ph = rng.random() * 6.28
            x += signal.sawtooth(2 * np.pi * ff * t + ph) * 0.33
    x = lp(x / max(1, len(freqs)), cutoff)
    return x * env(n, a, 0.3, 0.85, r, dur) * vel


def brass(freqs, dur, vel=1.0):
    n = int((dur + 0.2) * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for f in freqs:
        x += signal.sawtooth(2 * np.pi * f * t) + 0.4 * signal.sawtooth(2 * np.pi * f * 1.003 * t)
    fe = 600 + 2400 * np.exp(-t * 6)
    y = np.zeros(n)
    # crude time-varying LP via blocks
    blk = 1024
    for i in range(0, n, blk):
        sos = signal.butter(2, min(fe[i], SR / 2 - 100), btype="low", fs=SR, output="sos")
        y[i:i + blk] = signal.sosfilt(sos, x[max(0, i - 2048):i + blk])[-len(x[i:i + blk]):]
    return y / max(1, len(freqs)) * env(n, 0.03, 0.2, 0.75, 0.15, dur) * vel


def kick(vel=1.0):
    t = np.arange(int(0.35 * SR)) / SR
    return np.sin(2 * np.pi * (50 + 90 * np.exp(-t * 30)) * t) * np.exp(-t * 9) * vel


def snare(vel=1.0):
    t = np.arange(int(0.25 * SR)) / SR
    nz = hp(rng.standard_normal(len(t)), 1500) * np.exp(-t * 22)
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30)
    return (0.7 * nz + 0.5 * tone) * vel


def hat(vel=1.0):
    t = np.arange(int(0.06 * SR)) / SR
    return hp(rng.standard_normal(len(t)), 7000) * np.exp(-t * 70) * vel


def timp(f=hz("C2"), vel=1.0):
    t = np.arange(int(1.2 * SR)) / SR
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 1.5 * t)) * np.exp(-t * 3.5) * vel


def place(buf, x, t0):
    i = int(t0 * SR)
    if i >= len(buf) or i + len(x) <= 0:
        return
    if i < 0:
        x = x[-i:]; i = 0
    j = min(len(buf), i + len(x))
    buf[i:j] += x[: j - i]


# ------------------------------------------------------------------ styles (render dur seconds)
PROG_MAJ = [("C", "maj"), ("A", "min"), ("F", "maj"), ("G", "maj")]
PROG_MIN = [("A", "min"), ("F", "maj"), ("D", "min"), ("E", "maj")]


def style_comic(dur, fast=False):
    buf = np.zeros(int((dur + 1) * SR))
    bars = int(dur / (4 * BEAT)) + 1
    for b in range(bars):
        root, kind = PROG_MAJ[b % 4]
        cf = chord(root, kind, 4)
        bass = chord(root, kind, 2)[0]
        t0 = b * 4 * BEAT
        for k in range(4):
            place(buf, pluck(bass if k % 2 == 0 else bass * 1.5, BEAT * 0.5, 0.9), t0 + k * BEAT)
        for k in range(8):
            if (b + k) % 3 != 2:
                place(buf, marimba(cf[k % 3] * (2 if k % 4 == 3 else 1), BEAT * 0.4, 0.45), t0 + k * BEAT / 2)
        for k in range(8):
            place(buf, hat(0.25 if k % 2 else 0.12), t0 + k * BEAT / 2)
        place(buf, kick(0.5), t0); place(buf, snare(0.25), t0 + 2 * BEAT)
    return buf


def style_sneaky(dur):
    buf = np.zeros(int((dur + 1) * SR))
    line = ["A2", "C3", "D3", "D#3", "E3", "D3", "C3", "B2"]
    steps = int(dur / (BEAT / 2)) + 1
    for k in range(steps):
        t0 = k * BEAT / 2
        if k % 2 == 0:
            place(buf, pluck(hz(line[(k // 2) % 8]), BEAT * 0.3, 0.9, bright=0.3), t0)
        if k % 4 == 3:
            place(buf, marimba(hz("E5") if (k // 4) % 2 else hz("D#5"), 0.2, 0.25), t0)
        place(buf, hat(0.12), t0)
    return buf


def style_tension(dur):
    buf = np.zeros(int((dur + 1) * SR))
    place(buf, pad(chord("A", "min", 2) + [hz("E3")], dur, 0.55, cutoff=900, a=0.6), 0)
    steps = int(dur / (BEAT / 2)) + 1
    for k in range(steps):
        place(buf, pluck(hz("A1") if (k // 8) % 2 == 0 else hz("A#1"), BEAT * 0.4, 0.8, bright=0.2), k * BEAT / 2)
    for k in range(int(dur / (2 * BEAT)) + 1):
        place(buf, timp(hz("A1"), 0.35), k * 2 * BEAT)
    return buf


def style_sad(dur):
    buf = np.zeros(int((dur + 1) * SR))
    prog = [("A", "min"), ("F", "maj"), ("C", "maj"), ("G", "maj")]
    bar = 4 * BEAT
    for b in range(int(dur / bar) + 1):
        root, kind = prog[b % 4]
        place(buf, pad(chord(root, kind, 3), bar, 0.45, cutoff=1200, a=0.8, r=1.0), b * bar)
        for k, f in enumerate(chord(root, kind, 4)):
            place(buf, pluck(f, 1.0, 0.25, bright=0.2), b * bar + k * BEAT * 0.75)
    return buf


def style_calm(dur):
    buf = np.zeros(int((dur + 1) * SR))
    prog = [("F", "maj7"), ("C", "maj"), ("A", "min7"), ("G", "sus")]
    bar = 4 * BEAT
    for b in range(int(dur / bar) + 1):
        root, kind = prog[b % 4]
        place(buf, pad(chord(root, kind, 3), bar, 0.4, cutoff=1500, a=0.5), b * bar)
        for k in range(4):
            place(buf, marimba(chord(root, kind, 5)[k % 3], 0.4, 0.18), b * bar + k * BEAT)
    return buf


def style_march(dur):
    buf = np.zeros(int((dur + 1) * SR))
    prog = [("C", "maj"), ("G", "maj"), ("C", "maj"), ("F", "maj")]
    bar = 4 * BEAT
    for b in range(int(dur / bar) + 1):
        root, kind = prog[b % 4]
        t0 = b * bar
        place(buf, brass(chord(root, kind, 3), BEAT * 0.8, 0.55), t0)
        place(buf, brass(chord(root, kind, 3), BEAT * 0.4, 0.4), t0 + 2.5 * BEAT)
        bass = chord(root, kind, 2)[0]
        for k in range(4):
            place(buf, pluck(bass if k % 2 == 0 else bass * 1.5, BEAT * 0.5, 0.8), t0 + k * BEAT)
        for k, v in enumerate([1, 0, 0.5, 0.4, 1, 0, 0.6, 0.5]):
            if v:
                place(buf, snare(0.35 * v), t0 + k * BEAT / 2)
        place(buf, kick(0.6), t0); place(buf, kick(0.5), t0 + 2 * BEAT)
    return buf


def style_anthem(dur, bright=False):
    buf = np.zeros(int((dur + 1) * SR))
    prog = [("C", "maj"), ("G", "maj"), ("A", "min"), ("F", "maj")]
    bar = 4 * BEAT
    mel = ["E5", "G5", "C6", "B5", "A5", "G5", "F5", "E5"] if bright else ["E5", "D5", "C5", "D5", "E5", "G5", "E5", "D5"]
    for b in range(int(dur / bar) + 1):
        root, kind = prog[b % 4]
        t0 = b * bar
        place(buf, pad(chord(root, kind, 3) + [chord(root, kind, 4)[1]], bar, 0.4, cutoff=2200, a=0.3), t0)
        place(buf, brass(chord(root, kind, 4), BEAT * 1.5, 0.35), t0)
        place(buf, kick(0.45), t0); place(buf, kick(0.35), t0 + 2 * BEAT)
        for k in range(2):
            place(buf, marimba(hz(mel[(b * 2 + k) % 8]), BEAT * 1.5, 0.35), t0 + k * 2 * BEAT)
        if bright:
            for k in range(8):
                place(buf, hat(0.2), t0 + k * BEAT / 2)
    return buf


STYLES = dict(comic=style_comic, sneaky=style_sneaky, tension=style_tension, sad=style_sad, calm=style_calm,
              march=style_march, anthem=style_anthem, victory=lambda d: style_anthem(d, bright=True))
LEVEL = dict(comic=0.8, sneaky=0.85, tension=0.8, sad=0.7, calm=0.7, march=0.8, anthem=0.8, victory=0.85)


def render(tl):
    total = tl["total"]
    out = np.zeros(int((total + 1) * SR))
    secs = sorted(tl["music"], key=lambda m: m["t"])
    for i, m in enumerate(secs):
        t0 = max(0.0, m["t"])
        t1 = secs[i + 1]["t"] if i + 1 < len(secs) else total + 0.5
        if m["style"] == "stop" or t1 <= t0:
            continue
        dur = t1 - t0
        x = STYLES[m["style"]](dur + 0.3)[: int((dur + 0.25) * SR)]
        n = len(x)
        fade_in = int(0.03 * SR)
        fade_out = int(0.2 * SR)
        e = np.ones(n)
        e[:fade_in] = np.linspace(0, 1, fade_in)
        e[-fade_out:] = np.linspace(1, 0, fade_out)
        # a "stop" right after: cut hard (record-scratch silence)
        if i + 1 < len(secs) and secs[i + 1]["style"] == "stop":
            k = int(dur * SR)
            e[k - int(0.02 * SR):] = 0
        x = x * e * LEVEL.get(m["style"], 0.8) * m.get("gain", 1.0)
        place(out, x, t0)
    # gentle bus processing
    out = lp(out, 9000)
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.8
    return out[: int(total * SR) + SR]
