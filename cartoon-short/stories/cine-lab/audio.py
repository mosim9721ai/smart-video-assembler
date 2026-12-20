"""Score, sound effects and mix for the cine-lab "scout" demo (no voice-over).

  python3 stories/cine-lab/audio.py stories/cine-lab/assets/timing.json out_mix.wav [hold_seconds]

Music: MIDI played by FluidSynth (nylon guitar, strings, marimba, glockenspiel, timpani).
Sound effects are synthesized with numpy and placed on the frames where things happen in shots.js.
"""
import sys, os, json, subprocess, tempfile
import numpy as np, soundfile as sf, mido
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
SF2 = '/usr/share/sounds/sf2/FluidR3_GM.sf2'
rng = np.random.default_rng(7)
END = json.load(open(sys.argv[1]))['duration']
OUT = sys.argv[2]
HOLD = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
D = END + HOLD
N = int(D * SR)

def lp(x, fc, order=2): return sosfilt(butter(order, min(fc, SR / 2 - 100) / (SR / 2), 'low', output='sos'), x)
def hp(x, fc, order=2): return sosfilt(butter(order, fc / (SR / 2), 'high', output='sos'), x)
def bp(x, lo, hi, order=2): return sosfilt(butter(order, [lo / (SR / 2), min(hi, SR / 2 - 100) / (SR / 2)], 'band', output='sos'), x)
def t_(dur): return np.arange(int(dur * SR)) / SR
def noise(dur): return rng.standard_normal(int(dur * SR))
def env(n, a=0.005, r=0.2, hold=0.0):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a - hold) / max(r, 1e-4))
def fade(x, a=0.01, r=0.05):
    n = len(x); t = np.arange(n) / SR; return x * np.minimum(1, t / a) * np.minimum(1, (n / SR - t) / r)
def mx(*xs):
    out = np.zeros(max(len(x) for x in xs))
    for x in xs: out[:len(x)] += x
    return out

class Bus:
    def __init__(self): self.x = np.zeros((N + SR * 2, 2))
    def add(self, s, at, gain=1.0, pan=0.0):
        s = np.asarray(s, float).copy(); k1, k2 = min(len(s), int(0.002 * SR)), min(len(s), int(0.006 * SR))
        s[:k1] *= np.linspace(0, 1, k1); s[len(s) - k2:] *= np.linspace(1, 0, k2)
        i = int(at * SR); n = min(len(s), len(self.x) - i)
        if n <= 0: return
        g = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * 1.414 * gain
        self.x[i:i + n] += s[:n, None] * g[None, :]
    def out(self): return self.x[:N]

# ------------------------------------------------------------------ music (MIDI -> FluidSynth)
class Song:
    def __init__(self): self.ev = []
    def prog(self, ch, program): self.ev.append((0, 0, mido.Message('program_change', channel=ch, program=program)))
    def cc(self, ch, ctl, val): self.ev.append((0, 0, mido.Message('control_change', channel=ch, control=ctl, value=int(np.clip(val, 0, 127)))))
    def note(self, ch, t, dur, pitch, vel=90):
        if t < 0: return
        self.ev.append((t, 1, mido.Message('note_on', channel=ch, note=int(pitch), velocity=int(np.clip(vel, 1, 127)))))
        self.ev.append((t + max(0.03, dur), -1, mido.Message('note_off', channel=ch, note=int(pitch), velocity=0)))
    def save(self, path):
        mid = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); mid.tracks.append(tr)
        tr.append(mido.MetaMessage('set_tempo', tempo=500000)); last = 0   # 120 bpm: 960 ticks per second
        for t, pri, msg in sorted(self.ev, key=lambda e: (e[0], e[1])):
            tick = int(round(t * 960)); msg.time = max(0, tick - last); last = tick; tr.append(msg)
        mid.save(path)

def render_midi(song, gain=0.55):
    with tempfile.TemporaryDirectory() as td:
        mp, wp = os.path.join(td, 's.mid'), os.path.join(td, 's.wav'); song.save(mp)
        subprocess.run(['fluidsynth', '-ni', '-q', '-g', str(gain), '-r', str(SR), '-F', wp, SF2, mp], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        x, sr = sf.read(wp, dtype='float64')
    out = np.zeros((N + SR * 2, 2)); n = min(len(out), len(x)); out[:n] = x[:n]; return out

GTR, STR, MAR, GLK, PIZZ, TIMP, BASS, HRN, VIB = range(9)
m = Song()
for ch, p in [(GTR, 24), (STR, 48), (MAR, 12), (GLK, 9), (PIZZ, 45), (TIMP, 47), (BASS, 32), (HRN, 60), (VIB, 11)]: m.prog(ch, p); m.cc(ch, 7, 100); m.cc(ch, 91, 45)
for ch, pan in [(GTR, 40), (MAR, 82), (GLK, 90), (PIZZ, 56), (VIB, 50), (HRN, 70)]: m.cc(ch, 10, pan)
for ch, rv in [(STR, 85), (GLK, 70), (VIB, 75), (HRN, 70)]: m.cc(ch, 91, rv)
CH = {'D': (62, 66, 69), 'Bm': (59, 62, 66), 'G': (55, 59, 62), 'A': (57, 61, 64)}
RT = {'D': 38, 'Bm': 35, 'G': 43, 'A': 45}
E8 = 0.15
# warm walking groove: nylon-guitar arpeggios, one chord per 1.2 s
for k, name in enumerate(['D', 'Bm', 'G', 'A']):
    t0 = k * 1.2; c = CH[name]; seq = [c[0], c[1], c[2], c[0] + 12, c[2], c[1], c[2], c[1]]
    if t0 > 3.5: seq = seq[:5]
    for i, p in enumerate(seq): m.note(GTR, t0 + i * E8, 0.35, p, 70 + (8 if i % 4 == 0 else 0))
    m.note(BASS, t0, 1.1, RT[name], 78)
    if t0 < 3.5: m.note(STR, t0, 1.25, c[0] - 12, 46); m.note(STR, t0, 1.25, c[1], 40); m.note(STR, t0, 1.25, c[2], 40)
# a small marimba tune once he has stopped walking
for t, p, d in [(1.35, 78, 0.28), (1.65, 81, 0.28), (1.95, 83, 0.4), (2.4, 81, 0.28), (2.7, 78, 0.28), (3.0, 76, 0.5)]: m.note(MAR, t, d, p, 66)
# suspense while the binoculars scan: low tremolo strings and a timpani roll into the fright
for i in range(32):
    t = 3.45 + i * 0.03; m.note(TIMP, t, 0.05, 38, 24 + int(i * 2.4)) if i % 1 == 0 else None
for p in (50, 53, 56): m.note(STR, 3.5, 1.0, p, 52)
# THE FRIGHT (4.5): diminished stab, timpani, then a held breath
for p in (49, 52, 55, 58): m.note(STR, 4.4, 0.28, p, 118)
for p in (61, 64, 67, 70): m.note(PIZZ, 4.4, 0.3, p, 110)
m.note(TIMP, 4.4, 0.8, 38, 120); m.note(TIMP, 4.4, 0.8, 50, 100)
# relief and a bright resolve
for i, p in enumerate([81, 79, 78, 74]): m.note(MAR, 5.0 + i * 0.09, 0.25, p, 70)
for i, p in enumerate([50, 57, 62, 66, 69, 74]): m.note(GTR, 5.45 + i * 0.07, 0.8, p, 88)
for i, p in enumerate([74, 78, 81, 86]): m.note(GLK, 5.85 + i * 0.07, 1.6, p, 86)
for p in (50, 57, 62, 66, 69): m.note(STR, 5.85, 2.4, p, 78)
m.note(HRN, 5.85, 2.2, 62, 84); m.note(HRN, 5.85, 2.2, 69, 74); m.note(TIMP, 5.85, 0.9, 38, 96); m.note(VIB, 5.85, 2.2, 74, 74)
MUSIC = render_midi(m)

def reverb(x, rt=1.3, wet=0.22, seed=1):
    r = np.random.default_rng(seed); n = int(rt * SR); t = np.arange(n) / SR
    ir = r.standard_normal(n) * np.exp(-t * 6.9 / rt); ir = lp(ir, 5000); ir /= np.sqrt(np.sum(ir ** 2))
    return np.stack([x[:, c] * (1 - wet) + fftconvolve(x[:, c], ir)[:len(x)] * wet for c in range(2)], 1)
MUSIC = reverb(MUSIC)

# ------------------------------------------------------------------ sound effects
def grass_step(dur=0.26):
    x = bp(noise(dur), 900, 6500); t = t_(dur)
    thump = np.sin(2 * np.pi * (95 * np.exp(-t * 14) + 55) * t) * np.exp(-t * 22) * 0.5
    return x * (0.3 + 0.7 * np.abs(np.sin(2 * np.pi * 8 * t))) * np.sin(np.pi * t / dur) ** 1.4 * 0.5 + thump
def rustle(dur=0.4, g=1.0):
    x = hp(noise(dur), 2200); t = t_(dur)
    return x * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 9 * t))) * np.sin(np.pi * t / dur) * 0.5 * g
def click(f=3500, dur=0.03): return bp(noise(dur), f * 0.6, f * 1.5) * env(int(dur * SR), 0.0005, 0.006)
def whoosh(dur=0.5, lo=300, hi=2400):
    n = int(dur * SR); x = noise(dur); t = np.arange(n) / SR; fc = lo + (hi - lo) * np.sin(np.pi * t / dur) ** 2
    edges = np.geomspace(max(60, lo * 0.6), min(18000, hi * 1.6), 5); out = np.zeros(n)
    for a, b in zip(edges[:-1], edges[1:]):
        c = np.sqrt(a * b); w = np.exp(-((np.log(fc) - np.log(c)) ** 2) / (2 * 0.6 ** 2)); out += bp(x, a, b, 2) * w
    return out * np.sin(np.pi * t / dur) ** 1.5 * 2.2
def boing(f0=180, dur=0.5, up=1.0):
    t = t_(dur); f = f0 * (1 + up * 0.9 * (t / dur)) * (1 + 0.28 * np.sin(2 * np.pi * 14 * t) * np.exp(-t * 4))
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * env(len(t), 0.003, dur * 0.4) * 0.6
def ching(f=2350, dur=0.9):
    t = t_(dur); x = np.zeros(len(t))
    for r, a, d in [(1, 1, 7), (2.32, 0.6, 10), (3.95, 0.45, 13), (5.6, 0.25, 18)]: x += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d)
    x2 = np.zeros_like(x); k = int(0.07 * SR); x2[k:] = x[:-k] * 0.6
    return (x + x2) * 0.5
def thud(dur=0.5):
    t = t_(dur); f = 85 * np.exp(-t * 10) + 40
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) + lp(noise(dur), 700) * np.exp(-t * 28) * 0.7
def gasp(dur=0.3):
    t = t_(dur); x = bp(noise(dur), 700, 3800); return x * (t / dur) ** 1.2 * np.exp(-np.maximum(0, t - dur * 0.8) * 60) * 0.9
def exhale(dur=0.55):
    t = t_(dur); return lp(noise(dur), 2200) * np.sin(np.pi * np.minimum(1, t / dur) ** 0.6) * np.exp(-t * 3.0) * 0.6
def bird(f0, dur=0.11):
    t = t_(dur); f = f0 * (1 + 0.35 * np.sin(np.pi * t / dur)) * (1 + 0.04 * np.sin(2 * np.pi * 40 * t))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / dur) ** 0.8 * 0.4
def wind(dur):
    t = t_(dur); x = lp(noise(dur), 700) + 0.5 * bp(noise(dur), 900, 2400) * 0.4
    return x * (0.45 + 0.55 * np.sin(2 * np.pi * 0.18 * t + 1.2) ** 2) * 0.35

S = Bus()
S.add(wind(D), 0.0, 0.5)
for k, tt in enumerate([0.0, 0.43, 0.86, 1.29, 1.72, 2.15]):                    # heel strikes of the walk cycle (phase = t / 0.86)
    S.add(grass_step(), tt + 0.02, 0.55 * (1 - 0.5 * (tt > 2.0)), pan=-0.15 if k % 2 else 0.15)
for tt, f in [(0.9, 3900), (1.05, 4300), (3.1, 3600), (3.22, 4100), (6.1, 3800), (6.22, 4400)]: S.add(bird(f), tt, 0.35, pan=0.5)
S.add(rustle(0.35, 0.8), 2.5, 0.7); S.add(click(2800, 0.02), 2.86, 0.8)                # grabs the binoculars
S.add(whoosh(0.55, 200, 1400), 2.78, 0.35)                                             # raises them
for tt in (3.55, 4.0): [S.add(click(2200, 0.012), tt + i * 0.04, 0.45) for i in range(4)]  # turning the focus ring
S.add(gasp(), 4.18, 0.9); S.add(thud(0.4), 4.4, 0.55); S.add(boing(260, 0.4), 4.42, 0.55)  # the fright
S.add(whoosh(0.3, 400, 3000), 4.35, 0.35); S.add(click(2800, 0.02), 4.9, 0.6)           # binoculars drop to the chest
S.add(exhale(), 5.0, 0.7)
S.add(click(1800, 0.02), 5.42, 0.4)
S.add(rustle(0.3, 0.8), 5.55, 0.6); S.add(ching(2350, 1.0), 5.85, 0.5)                  # tips his hat
SFX = S.out()

mix = MUSIC[:N] * 0.9 + SFX * 1.0
mix[int((D - 0.35) * SR):] *= np.linspace(1, 0, N - int((D - 0.35) * SR))[:, None]
sf.write(OUT, np.clip(mix, -1, 1).astype('float32'), SR)
print('wrote', OUT, f'{D:.2f}s')
