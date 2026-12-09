"""Synthesize music + sound effects for "The Great Stink" and mix them under the voiceover.
Everything is generated with numpy/scipy (no samples). Usage:
  python3 tools/audio.py assets/timing.json assets/vo.wav out_mix.wav
"""
import sys, json, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
rng = np.random.default_rng(7)
timing = json.load(open(sys.argv[1]))
vo, vsr = sf.read(sys.argv[2], dtype='float32')
OUT = sys.argv[3]
D = timing['duration'] + 0.4
N = int(D * SR)

# ------------------------------------------------------------------ timeline (mirrors shots.js)
Ls = [l['s'] for l in timing['lines']]
def word_at(line, k): return [w for w in timing['words'] if w['line'] == line][k]['s']
def cut(i): return 0.0 if i == 0 else Ls[i] - 0.08
T = dict(
    hook=0.0, thames=cut(1), outfall=cut(2), cook=Ls[3], drift=cut(4), hide=cut(5), hideword=word_at(6, 1), curtains=cut(7),
    hanky=Ls[8], disraeli=cut(9), news=cut(10), strange=cut(11), beg=Ls[12], tooexp=Ls[13], stamp=cut(14), slam=word_at(14, 6) + 0.1,
    yousee=cut(15), cholera=Ls[16], mustgo=cut(17), tunnel=cut(18), carry=word_at(18, 12) - 0.1, clean=cut(19), problem=cut(20),
    snow=cut(22), snowlift=Ls[23], snowexit=cut(24), parl=word_at(24, 5) - 0.1, finale=cut(25), wrong=Ls[26], end=timing['duration'],
)

# ------------------------------------------------------------------ dsp helpers
def lp(x, fc, order=2):
    return sosfilt(butter(order, min(fc, SR / 2 - 100) / (SR / 2), 'low', output='sos'), x)
def hp(x, fc, order=2):
    return sosfilt(butter(order, fc / (SR / 2), 'high', output='sos'), x)
def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo / (SR / 2), hi / (SR / 2)], 'band', output='sos'), x)
def t_(dur): return np.arange(int(dur * SR)) / SR
def env(n, a=0.005, r=0.2, hold=0.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4))
    rel = np.exp(-np.maximum(0, t - a - hold) / max(r, 1e-4))
    return e * rel
def midi(m): return 440.0 * 2 ** ((m - 69) / 12)
def noise(dur): return rng.standard_normal(int(dur * SR)).astype(np.float64)

class Bus:
    def __init__(self): self.L = np.zeros(N + SR * 4); self.R = np.zeros(N + SR * 4)
    def add(self, x, at, gain=1.0, pan=0.0):
        i = int(at * SR)
        if i < 0: x = x[-i:]; i = 0
        n = min(len(x), len(self.L) - i)
        if n <= 0: return
        gl = gain * np.cos((pan + 1) * np.pi / 4); gr = gain * np.sin((pan + 1) * np.pi / 4)
        self.L[i:i + n] += x[:n] * gl * 1.414; self.R[i:i + n] += x[:n] * gr * 1.414
    def st(self): return np.stack([self.L[:N], self.R[:N]], 1)

def pluck(f, dur=0.6, bright=0.5, decay=0.996):
    n = int(dur * SR); p = max(2, int(SR / f))
    buf = rng.uniform(-1, 1, p)
    buf = lp(buf, 1500 + bright * 6000, 1)
    out = np.zeros(n); idx = 0
    for i in range(n):
        out[i] = buf[idx]
        nxt = (idx + 1) % p
        buf[idx] = decay * 0.5 * (buf[idx] + buf[nxt])
        idx = nxt
    return out * env(n, 0.002, dur * 0.5)

PLUCK_CACHE = {}
def pz(m, dur=0.5, bright=0.4):
    key = (m, round(dur, 2), bright)
    if key not in PLUCK_CACHE: PLUCK_CACHE[key] = pluck(midi(m), dur, bright)
    return PLUCK_CACHE[key]

def tuba(m, dur=0.45):
    t = t_(dur); f = midi(m)
    x = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) + 0.25 * np.sin(6 * np.pi * f * t) + 0.12 * np.sin(8 * np.pi * f * t)
    return lp(x * env(len(t), 0.025, dur * 0.4, dur * 0.25), 900) * 0.6

def glock(m, dur=1.0):
    t = t_(dur); f = midi(m)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 3) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 7) + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 12)
    return x * env(len(t), 0.001, 10)

def musicbox(m, dur=1.2):
    t = t_(dur); f = midi(m)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 2.2) + 0.25 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t * 6)
    return x * env(len(t), 0.001, 10)

def pad(ms, dur, cutoff=1200):
    t = t_(dur); x = np.zeros(len(t))
    for m in ms:
        for det in (-0.08, 0.08):
            f = midi(m + det)
            x += (2 * ((f * t) % 1) - 1) * 0.3
    x = lp(x, cutoff, 2)
    a = np.minimum(1, t / 0.8) * np.minimum(1, (dur - t) / 0.8)
    return x * a * 0.25

def shaker(dur=0.05):
    x = hp(noise(dur), 6000); return x * env(len(x), 0.002, 0.02) * 0.4

def woodblock(f=900, dur=0.08):
    t = t_(dur); return np.sin(2 * np.pi * f * t) * np.exp(-t * 60)

def kick(dur=0.25):
    t = t_(dur); f = 110 * np.exp(-t * 18) + 45
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14)

# ------------------------------------------------------------------ MUSIC
mus = Bus()
BPM = 112; beat = 60 / BPM
F, C, Bb, Dm, Gm, A7 = 53, 48, 46, 50, 43, 45  # bass roots (midi)
CH = {  # chord tones for pizzicato (midi)
    'F': [65, 69, 72], 'C7': [64, 67, 70], 'Bb': [62, 65, 70], 'Dm': [62, 65, 69], 'Gm': [62, 67, 70], 'A7': [61, 64, 67], 'C': [64, 67, 72],
}
ROOT = {'F': (41, 48), 'C7': (36, 43), 'Bb': (34, 41), 'Dm': (38, 45), 'Gm': (43, 38), 'A7': (33, 40), 'C': (36, 43)}

def oompah(t0, t1, prog, mel=None, gain=1.0, perc=True, glk=None):
    """bouncy section: tuba on 1&3, pizz chords on 2&4, optional melody (list of (beat_offset, midi, dur_beats))."""
    nbars = int((t1 - t0) / (4 * beat)) + 1
    for b in range(nbars):
        ch = prog[b % len(prog)]
        r1, r5 = ROOT[ch]
        for k in range(4):
            tt = t0 + (b * 4 + k) * beat
            if tt >= t1: break
            if k in (0, 2): mus.add(tuba(r1 if k == 0 else r5, beat * 0.9), tt, 0.55 * gain)
            else:
                for j, m in enumerate(CH[ch]): mus.add(pz(m, 0.35, 0.35), tt + j * 0.004, 0.16 * gain, pan=-0.3 + j * 0.3)
            if perc:
                mus.add(shaker(), tt, 0.12 * gain, 0.4); mus.add(shaker(), tt + beat / 2, 0.08 * gain, 0.4)
                if k in (1, 3): mus.add(woodblock(1200), tt, 0.05 * gain, -0.5)
    if mel:
        L = len(mel); span = mel[-1][0] + mel[-1][2]
        rep = 0
        while True:
            base = t0 + rep * span * beat
            if base >= t1: break
            for (bo, m, db) in mel:
                tt = base + bo * beat
                if tt >= t1: break
                v = glock(m, max(0.4, db * beat * 1.6)) if glk else pz(m, max(0.25, db * beat * 1.2), 0.6)
                mus.add(v, tt, (0.22 if glk else 0.3) * gain, 0.15)
            rep += 1

MEL_A = [(0, 72, 1), (1, 77, 0.5), (1.5, 76, 0.5), (2, 77, 1), (3, 81, 1), (4, 79, 1), (5, 76, 0.5), (5.5, 74, 0.5), (6, 72, 2),
         (8, 70, 1), (9, 74, 0.5), (9.5, 72, 0.5), (10, 70, 1), (11, 69, 1), (12, 72, 1), (13, 76, 0.5), (13.5, 79, 0.5), (14, 77, 2),
         (16, 72, 1), (17, 77, 0.5), (17.5, 76, 0.5), (18, 77, 1), (19, 81, 1), (20, 84, 1), (21, 82, 0.5), (21.5, 81, 0.5), (22, 79, 2),
         (24, 77, 1), (25, 76, 1), (26, 74, 1), (27, 79, 1), (28, 77, 2), (30, 72, 2)]
PROG_A = ['F', 'C7', 'F', 'Bb', 'F', 'C7', 'Bb', 'F']
# A: setup + escalation (0 -> strange part)
oompah(0.0, T['strange'], PROG_A, MEL_A, gain=1.0)
# mystery: ticking pizz + low pad (strange -> slam)
for k in range(int((T['slam'] - T['strange']) / (beat / 2))):
    tt = T['strange'] + k * beat / 2
    mus.add(pz(84 if k % 2 == 0 else 79, 0.15, 0.7), tt, 0.09, 0.5)
mus.add(pad([50, 57, 62], T['slam'] - T['strange'] + 0.3, 700), T['strange'], 0.5)
for k in range(int((T['slam'] - T['strange']) / (beat * 2))):
    mus.add(tuba(38 if k % 2 == 0 else 37, beat * 1.6), T['strange'] + k * beat * 2, 0.35)
# fanfare sting on the stamp
for j, m in enumerate([65, 69, 72, 77]): mus.add(pz(m, 0.9, 0.7), T['slam'] + j * 0.06, 0.28)
mus.add(glock(84, 1.5), T['slam'] + 0.24, 0.25); mus.add(tuba(41, 0.8), T['slam'], 0.6)
# B: "you see" — mysterious D minor, half-time walking pizz bass + glock
walk = [38, 41, 45, 43, 38, 41, 46, 45, 43, 46, 50, 48, 45, 49, 52, 49]
for k in range(int((T['mustgo'] - T['yousee']) / beat)):
    tt = T['yousee'] + k * beat
    mus.add(pz(walk[k % len(walk)], 0.5, 0.25), tt, 0.38, -0.1)
    if k % 2 == 1: mus.add(shaker(), tt, 0.06, 0.4)
melB = [(0, 74), (1.5, 77), (2, 76), (4, 74), (5, 69), (6, 70), (8, 69), (9.5, 73), (10, 76), (12, 74), (14, 69)]
for rep in range(3):
    for bo, m in melB:
        tt = T['yousee'] + (rep * 16 + bo) * beat
        if tt < T['mustgo'] - 0.2: mus.add(glock(m, 1.4), tt, 0.16, 0.25)
mus.add(pad([50, 53, 57], T['mustgo'] - T['yousee'], 900), T['yousee'], 0.45)
# stinger on "had to go"
mus.add(kick(), T['mustgo'] + 0.05, 0.5)
# C: heroic build (mustgo -> problem), brighter oom-pah with kick
oompah(T['mustgo'], T['problem'], ['F', 'Bb', 'C7', 'F', 'Dm', 'Bb', 'C', 'C7'], MEL_A[16:], gain=1.05, glk=True)
for k in range(int((T['problem'] - T['mustgo']) / beat)):
    tt = T['mustgo'] + k * beat
    if k % 2 == 0: mus.add(kick(), tt, 0.22)
mus.add(pad([65, 69, 72], T['problem'] - T['clean'], 2000), T['clean'], 0.35)
# D: night — slow music box, low pad, ironic ending
mb = [(0, 74), (1, 77), (2, 81), (3, 79), (4, 77), (6, 76), (7, 74), (8, 73), (10, 74), (12, 70), (13, 74), (14, 77), (16, 76), (18, 72), (19, 74), (20, 77), (22, 74)]
nb = 60 / 76
for bo, m in mb:
    tt = T['problem'] + 1.1 + bo * nb
    if tt < T['wrong'] - 0.3: mus.add(musicbox(m, 2.0), tt, 0.2, 0.2)
mus.add(pad([38, 45, 50], T['end'] - T['problem'] + 0.5, 500), T['problem'] + 0.4, 0.45)
# final ironic pizzicato "plink-plonk" + glock on the very last word
endw = timing['words'][-1]['e']
mus.add(pz(77, 0.5, 0.6), endw + 0.05, 0.35); mus.add(pz(72, 0.5, 0.6), endw + 0.22, 0.35)
mus.add(pz(65, 0.9, 0.5), endw + 0.42, 0.4); mus.add(tuba(41, 0.7), endw + 0.42, 0.55)

# ------------------------------------------------------------------ SFX
sfx = Bus()
def whoosh(dur=0.6, lo=300, hi=3000):
    n = int(dur * SR); x = noise(dur); t = np.arange(n) / SR
    fc = lo + (hi - lo) * np.sin(np.pi * t / dur) ** 2
    out = np.zeros(n); y = 0.0
    a = np.exp(-2 * np.pi * fc / SR)
    for i in range(n): y = a[i] * y + (1 - a[i]) * x[i]; out[i] = y
    return out * np.sin(np.pi * t / dur) ** 1.5 * 3
def buzz(dur, seed=0):
    t = t_(dur); r = np.random.default_rng(seed)
    f = 210 + 25 * np.sin(2 * np.pi * 0.7 * t + seed) + 15 * np.sin(2 * np.pi * 3.1 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sign(np.sin(ph)) * 0.5 + np.sin(2 * ph) * 0.3
    am = 0.5 + 0.5 * np.sin(2 * np.pi * (0.4 + 0.3 * seed) * t) ** 2
    return bp(x, 300, 3000) * am * np.minimum(1, t / 0.3) * np.minimum(1, (dur - t) / 0.3)
def splash(dur=0.5, fc=2500):
    x = lp(noise(dur), fc) * env(int(dur * SR), 0.005, dur * 0.3); return x
def plop(f0=500):
    t = t_(0.15); f = f0 * (1 + 2.5 * t / 0.15); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30)
def blip(f0=900, f1=300, dur=0.12):
    t = t_(dur); f = f0 + (f1 - f0) * t / dur; return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 18)
def slide(f0, f1, dur, vib=6):
    t = t_(dur); f = f0 * (f1 / f0) ** (t / dur) * (1 + 0.02 * np.sin(2 * np.pi * vib * t))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR); return x * np.minimum(1, t / 0.03) * np.minimum(1, (dur - t) / 0.08)
def thud(dur=0.5):
    t = t_(dur); f = 90 * np.exp(-t * 10) + 38
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) + lp(noise(dur), 600) * np.exp(-t * 25) * 0.6
    return x
def tap(f=1800):
    return bp(noise(0.05), f * 0.6, f * 1.6) * env(int(0.05 * SR), 0.001, 0.012)
def clink(f=2400):
    t = t_(0.6); return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.7 * t)) * np.exp(-t * 9)
def bell(f=220, dur=4.0):
    t = t_(dur); x = np.zeros(len(t))
    for ratio, amp, dec in [(0.5, 0.6, 0.8), (1, 1, 1.2), (1.19, 0.5, 1.6), (1.5, 0.4, 2), (2, 0.35, 2.5), (2.74, 0.25, 3.5), (3.76, 0.15, 4.5)]:
        x += amp * np.sin(2 * np.pi * f * ratio * t) * np.exp(-t * dec)
    return x * env(len(t), 0.003, 10)
def chirp_bird(t0):
    out = []
    for k in range(3):
        t = t_(0.07); f = 3200 + 1800 * np.sin(np.pi * t / 0.07)
        out.append(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / 0.07)); out.append(np.zeros(int(0.04 * SR)))
    return np.concatenate(out)
def crickets(dur):
    t = t_(dur); car = np.sin(2 * np.pi * 4700 * t)
    gate = (np.sin(2 * np.pi * 28 * t) > 0.3) * (np.sin(2 * np.pi * 1.6 * t) > -0.1)
    return car * lp(gate.astype(float), 200) * 0.5
def wind(dur):
    x = noise(dur); t = np.arange(len(x)) / SR
    y = bp(x, 200, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * t)) + bp(x, 900, 2500) * 0.15 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.41 * t))
    return y * np.minimum(1, t / 1.0) * np.minimum(1, (dur - t) / 0.6)
def water_flow(dur, fc=1200):
    x = lp(noise(dur), fc); t = np.arange(len(x)) / SR
    return x * (0.7 + 0.3 * np.sin(2 * np.pi * 0.9 * t)) * np.minimum(1, t / 0.3) * np.minimum(1, (dur - t) / 0.3)
def rustle(dur=0.4):
    x = hp(noise(dur), 2500); t = np.arange(len(x)) / SR
    return x * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 9 * t))) * np.sin(np.pi * t / dur)
def scratch():
    t = t_(0.45); f = 900 * (1 - t / 0.45) ** 2 + 120
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5 + bp(noise(0.45), 1000, 5000) * 0.6
    return x * np.exp(-t * 4)
def whistle_tune(t0, notes):
    for k, (bo, m, d) in enumerate(notes):
        t = t_(d); f = midi(m) * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t))
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.05 * lp(noise(d), 4000)
        sfx.add(x * np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.05), t0 + bo, 0.11, 0.3)
def reverb(x, rt=1.2, wet=0.3):
    n = int(rt * SR); t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t * 6.9 / rt); ir = lp(ir, 5000); ir /= np.sqrt(np.sum(ir ** 2))
    return x * (1 - wet) + fftconvolve(x, ir)[:len(x)] * wet

# day river ambience
sfx.add(water_flow(T['drift'] + 3 - 0, 500), 0.0, 0.12)
# hook
sfx.add(bp(noise(0.18), 800, 4000) * env(int(0.18 * SR), 0.06, 0.05), 0.35, 0.18); sfx.add(bp(noise(0.18), 800, 4000) * env(int(0.18 * SR), 0.06, 0.05), 0.62, 0.18)  # sniffs
sfx.add(whoosh(1.4, 120, 900), 0.6, 0.35, -0.4)  # stink rolls in
sfx.add(slide(950, 260, 1.1), 1.45, 0.16)          # flower wilts
sfx.add(blip(300, 120, 0.25), 1.3, 0.3)             # gulp
for i, (a, b) in enumerate([(0.8, T['thames']), (T['thames'], T['outfall']), (T['outfall'], T['drift'])]):
    sfx.add(buzz(b - a, i + 1), a, 0.07, [-0.4, 0.3, 0.5][i])
# thames oars
for k in range(5):
    tt = T['thames'] + 0.5 + k * (2 * np.pi / 3.2)
    if tt < T['outfall']: sfx.add(splash(0.45, 1800), tt, 0.25, 0.2)
# outfall pour + bubbles + fish
sfx.add(water_flow(T['drift'] - T['outfall'], 2200), T['outfall'], 0.35, 0.3)
for k in range(14):
    tt = T['cook'] - 0.4 + k * 0.17 + rng.uniform(0, 0.08)
    if tt < T['drift']: sfx.add(plop(rng.uniform(350, 700)), tt, 0.22, rng.uniform(-0.5, 0.5))
sfx.add(blip(1400, 500, 0.2), T['cook'] + 0.35, 0.18)
# drift: ominous swell + whoosh
sfx.add(whoosh(2.6, 100, 700), T['drift'], 0.4, -0.3); sfx.add(pad([29, 36], 3.0, 300) * 2, T['drift'], 0.5)
# hide: ducking pops
for k in range(12):
    late = 0.55 if k == 0 else k * 0.035
    sfx.add(blip(1100 - k * 30, 350, 0.09), T['hideword'] + late, 0.22, rng.uniform(-0.6, 0.6))
# curtains: slosh, drips
sfx.add(splash(0.7, 3500) + 0.5 * lp(noise(0.7), 600) * env(int(0.7 * SR), 0.01, 0.25), T['curtains'] + 0.45, 0.45, 0.4)
for k in range(10): sfx.add(plop(rng.uniform(900, 1500)) * 0.6, T['curtains'] + 0.9 + k * 0.22, 0.12, 0.5)
# disraeli: running footsteps + papers
for k in range(int((T['news'] - T['disraeli']) * 4.1)):
    tt = T['disraeli'] + 0.1 + k / 4.1
    sfx.add(tap(900 + (k % 2) * 200) * 2, tt, 0.25, (k % 2) * 0.2 - 0.1); sfx.add(kick(0.08) * 0.3, tt, 0.25)
for k in range(4): sfx.add(rustle(0.35), T['disraeli'] + 0.5 + k * 1.1, 0.12, 0.3)
# newspaper
sfx.add(rustle(0.5), T['news'] + 0.15, 0.2, 0.3); sfx.add(bell(1300, 1.2) * 0.4, T['news'] + 0.05, 0.12, 0.4)
# plans
sfx.add(rustle(0.6), T['strange'] + 0.2, 0.18)
sfx.add(slide(330, 300, 0.32, 4) * 0.8, T['tooexp'] + 0.35, 0.18); sfx.add(slide(300, 260, 0.32, 4) * 0.8, T['tooexp'] + 0.7, 0.18); sfx.add(slide(260, 200, 0.7, 5) * 0.8, T['tooexp'] + 1.05, 0.18)  # wah-wah
# stamp: page flicks + thud
k = 0
while T['stamp'] + 0.1 + k * 0.065 < T['slam'] - 0.15:
    sfx.add(rustle(0.05), T['stamp'] + 0.1 + k * 0.065, 0.12, -0.3); k += 1
sfx.add(thud(0.7), T['slam'], 0.9)
# miasma: wind + eerie drone
sfx.add(wind(T['mustgo'] - T['yousee'] + 0.3), T['yousee'], 0.5)
sfx.add(slide(110, 95, T['mustgo'] - T['cholera'], 0.3) * 0.5, T['cholera'], 0.12)
# mustgo: fist pounding, whoosh of the fleeing cloud
for k in range(7): sfx.add(thud(0.25), T['mustgo'] + 0.15 + k * 0.17, 0.18, rng.uniform(-0.5, 0.5))
sfx.add(whoosh(0.9, 400, 4000), T['mustgo'] + 1.0, 0.35, -0.6); sfx.add(slide(800, 1600, 0.5), T['mustgo'] + 1.0, 0.07, -0.6)
# tunnel: flow, pick clinks, drips (reverberant)
tun = Bus()
dur_t = T['clean'] - T['tunnel']
tun.add(water_flow(dur_t, 900), 0, 0.35)
for k in range(int((T['carry'] - T['tunnel']) * 0.8)):
    tun.add(clink(2600 + (k % 2) * 300), 0.4 + k / 0.8, 0.12, 0.3)
for k in range(6): tun.add(plop(rng.uniform(700, 1200)), rng.uniform(0, dur_t), 0.1, rng.uniform(-0.6, 0.6))
tl = reverb(tun.L[:int(dur_t * SR)], 1.6, 0.45); tr = reverb(tun.R[:int(dur_t * SR)], 1.7, 0.45)
sfx.add(tl, T['tunnel'], 1.0, -1); sfx.add(tr, T['tunnel'], 1.0, 1)
for k in range(8): sfx.add(tap(700) * 1.5, T['tunnel'] + 0.15 + k * 0.48, 0.2)  # footsteps
sfx.add(whoosh(0.8, 300, 2500), T['carry'] - 0.2, 0.3, 0.5)
# clean street: birds + chime
for k in range(5): sfx.add(chirp_bird(0), T['clean'] + 0.3 + k * 0.6, 0.08, rng.uniform(-0.7, 0.7))
sfx.add(glock(88, 1.2), T['clean'] + 0.05, 0.12)
# night: record scratch, crickets, innocent whistle
sfx.add(scratch(), T['problem'], 0.45)
sfx.add(crickets(T['end'] + 0.4 - T['problem']), T['problem'] + 0.3, 0.035, 0.5)
sfx.add(crickets(T['end'] + 0.4 - T['problem']) [::-1], T['problem'] + 0.5, 0.03, -0.5)
whistle_tune(T['problem'] + 1.4, [(0, 84, 0.25), (0.3, 88, 0.25), (0.6, 86, 0.4), (1.1, 83, 0.25), (1.4, 84, 0.5)])
# snow: pump squeak, glass clink
for k in range(4): sfx.add(slide(1100, 1500, 0.22, 20) * 0.5, T['snow'] + 0.3 + k * 1.25, 0.06, -0.4)
sfx.add(clink(3000), T['snowlift'] + 0.1, 0.12, -0.2)
# snowexit: footsteps fading + a single distant bell
for k in range(5): sfx.add(tap(600), T['snowexit'] + 0.1 + k * 0.48, 0.18 * (1 - k / 5))
sfx.add(lp(bell(196, 5.0), 3000), T['snowexit'] + 0.2, 0.22)
# finale: whistle callback when the cloud appears
whistle_tune(T['wrong'] + 0.35, [(0, 84, 0.2), (0.25, 88, 0.2), (0.5, 86, 0.35)])
# ---- v2 action cues (match the restaged animation in shots.js)
def gag_snd():   # short throaty "hurk"
    n = int(0.22 * SR)
    return (blip(240, 110, 0.22) * 0.8 + bp(noise(0.22), 300, 1400) * 0.5) * env(n, 0.01, 0.12)
def inhale(dur=0.5):
    n = int(dur * SR); x = bp(noise(dur), 900, 5000)
    return x * np.linspace(0.2, 1, n) * env(n, 0.15, 0.08)
for tt in [0.12, 0.58, 1.12]: sfx.add(tap(1000) * 1.3, tt, 0.15, -0.1)      # hook: strolling steps
sfx.add(slide(420, 1250, 0.14, 0) * 0.8, 1.24, 0.14)                          # hook: shock "boing"
for g in [3.25, 4.05]: sfx.add(gag_snd(), g - 0.06, 0.3, 0.1)                 # hook: gags behind the hanky
for i in range(5): sfx.add(glock(95 + (i % 3) * 2, 0.5), word_at(4, 6) + i * 0.07, 0.1, -0.5 + i * 0.25)  # drift: "shiny" sparkles
sfx.add(slide(1400, 500, 0.35, 10) * 0.6, T['drift'] + 2.25, 0.08)          # drift: sparkles fizzle
sfx.add(blip(1600, 1200, 0.08), T['problem'] + 0.6, 0.18)                     # problem: cloud freezes
sfx.add(glock(91, 1.2) + glock(96, 1.2) * 0.6, Ls[21], 0.16)                 # problem: halo "ding"
for k in range(3): sfx.add(slide(1900, 2500, 0.07, 30) * 0.6, word_at(22, 3) - 0.25 + k * 0.12, 0.07, -0.3)  # snow: germs appear
sfx.add(inhale(0.5), T['finale'] + 0.15, 0.12); sfx.add(lp(noise(0.6), 1500) * env(int(0.6 * SR), 0.05, 0.4), T['finale'] + 0.7, 0.1)  # finale: deep breath
# camera-cut whooshes (soft)
for key in ['outfall', 'drift', 'hide', 'disraeli', 'news', 'yousee', 'tunnel', 'clean']:
    sfx.add(whoosh(0.35, 500, 3500), T[key] - 0.12, 0.08, 0)

# ------------------------------------------------------------------ MIX
vo48 = np.interp(np.arange(int(len(vo) * SR / vsr)) / SR, np.arange(len(vo)) / vsr, vo)
vo_full = np.zeros(N); vo_full[:min(N, len(vo48))] = vo48[:N]
vo_full = hp(vo_full, 70, 2)
# sidechain envelope for ducking
e = np.abs(vo_full); win = int(0.05 * SR)
e = np.convolve(e, np.ones(win) / win, mode='same')
duck = 1 - 0.6 * np.clip(e / 0.03, 0, 1)
duck = np.convolve(duck, np.ones(int(0.12 * SR)) / int(0.12 * SR), mode='same')
MS = mus.st(); XS = sfx.st()
MS = np.stack([hp(MS[:, 0], 75, 3), hp(MS[:, 1], 75, 3)], 1)
XS = np.stack([hp(XS[:, 0], 45, 2), hp(XS[:, 1], 45, 2)], 1)
M = MS * duck[:, None]
X = XS * (0.6 + 0.4 * duck[:, None])
V = np.stack([vo_full, vo_full], 1)
def rms(x): return np.sqrt(np.mean(x ** 2) + 1e-12)
speech = e > 0.01
# target levels relative to the voice during speech: music -17 dB, sfx -13 dB
vr = rms(V[speech]); mr = rms(M[speech]); xr = rms(X[speech])
M *= (vr * 10 ** (-17 / 20)) / mr
X *= (vr * 10 ** (-13 / 20)) / xr
print('rel levels dB  music %.1f  sfx %.1f' % (20 * np.log10(rms(M[speech]) / vr), 20 * np.log10(rms(X[speech]) / vr)))
print('music in gaps dB vs voice %.1f' % (20 * np.log10(rms(M[~speech]) / vr)))
mix = V + M + X
mix = mix / max(np.max(np.abs(mix)), 1e-6) * 0.9
sf.write(OUT, mix.astype(np.float32), SR)
print('wrote', OUT, mix.shape[0] / SR, 's')
sf.write(OUT.replace('.wav', '_music.wav'), (M / max(1e-6, np.max(np.abs(M)))).astype(np.float32) * 0.9, SR)
