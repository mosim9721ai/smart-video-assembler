"""mix.py — foley (synthesised by material) + ambience beds + radio-style narration + the score ducked under it
+ a 1930s optical-soundtrack pass → out/mix.wav
Run from the project folder: $LEMO/.venv/bin/python mix.py   (first: node $LEMO/core/render/events.mjs <project> → events.json; music/score.py → music/score.wav)
The voice chain, the optical pass and the film-noise floor follow the Lemo-Opuscar rubber-hose demo's mix (MIT, see CREDITS); every recipe here is this film's."""
import os, sys, json
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from scipy.ndimage import uniform_filter1d
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get('LEMO', os.path.expanduser('~/lemo-opuscar'))
sys.path.insert(0, os.path.join(LIB, 'core/audio'))
import sfx as X
from sfx import SR, t_, env_exp, bp, lp, hp, norm, add

R = np.random.default_rng(1943)
def nz(d): return R.standard_normal(len(t_(d)))
ev = json.load(open(os.path.join(HERE, 'events.json'))); DUR = ev['dur']; E = ev['ev']
N = int(round(DUR * SR))
FX = np.zeros((N, 2)); VOX = np.zeros((N, 2)); AMB = np.zeros((N, 2))
TYPES_DONE = set()

# ———————————————————— foley recipes, by material ————————————————————
def sweep(f0, f1, d, curve=1.0):
    tt = t_(d); f = f0 * (f1 / f0) ** ((tt / d) ** curve); return np.sin(2 * np.pi * np.cumsum(f) / SR)
def partials(fs, d, taus, amps=None):
    tt = t_(d); amps = amps or [1] * len(fs)
    return sum(a * np.sin(2 * np.pi * f * tt + R.random() * 6) * np.exp(-tt / tau) for f, tau, a in zip(fs, taus, amps))
def seq(clips, total):
    out = np.zeros(int(total * SR) + 1)
    for t0, c in clips:
        s0 = int(t0 * SR); n = max(0, min(len(c), len(out) - s0)); out[s0:s0 + n] += c[:n]
    return out
def hann_env(d, a=.01, r=.05):
    tt = t_(d); return np.minimum(1, tt / max(a, 1e-4)) * np.minimum(1, np.maximum(0, d - tt) / max(r, 1e-4))

def chalk(d, hard=False, soft=False, glass=False):
    """chalk on slate: a jittery squeak (a stick-slip tone) over gritty noise; a hard stroke ends with a tap; on glass it sings higher"""
    tt = t_(d); f0 = 4600 if glass else 2700
    f = f0 * (1 + .06 * np.sin(2 * np.pi * 9 * tt) + .03 * R.standard_normal(len(tt)).cumsum() / np.sqrt(len(tt) + 1))
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * (R.random(len(tt)) > .35) ** 0
    am = .5 + .5 * np.abs(np.sin(2 * np.pi * (31 if glass else 23) * tt + np.sin(2 * np.pi * 3 * tt)))
    grit = bp(nz(d), 1800, 7500) * (.9 if not glass else .35)
    x = (tone * (.35 if soft else .6) * (1.3 if glass else 1) + grit) * am * hann_env(d, .015, .04)
    if hard: x = seq([(0, x), (d - .01, hp(nz(.03), 2500) * env_exp(.03, .004) * 1.6)], d + .04)
    return norm(x)
def rubber(d, f0=90, f1=260):
    tt = t_(d); f = f0 * (f1 / f0) ** (tt / d); saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
    return norm(bp(saw, 300, 2500) * (.6 + .4 * np.abs(np.sin(2 * np.pi * 17 * tt))) * np.sin(np.pi * tt / d) ** .5)
def boing(f=210, d=.6, depth=.35):
    tt = t_(d); f_ = f * (1 + depth * np.sin(2 * np.pi * 13 * tt) * np.exp(-tt * 4)); ph = 2 * np.pi * np.cumsum(f_) / SR
    return norm((np.sin(ph) + .4 * np.sin(2 * ph) + .2 * np.sin(3 * ph)) * np.exp(-tt * 4.5))
def slide_whistle(f0, f1, d):
    tt = t_(d); f = f0 * (f1 / f0) ** (tt / d) * (1 + .007 * np.sin(2 * np.pi * 6 * tt)); x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    x = x + .14 * np.sin(2 * np.pi * np.cumsum(2 * f) / SR); e = hann_env(d, .03, .06)
    return norm(x * e + bp(nz(d), 1500, 5000) * .04 * e)
def metal(fs, d=.5, taus=None, click=1.0):
    """struck sheet metal: inharmonic partials and a hard click"""
    taus = taus or [d * .35, d * .25, d * .18, d * .12, d * .08][:len(fs)]
    x = partials(fs, d, taus, [1, .8, .6, .45, .3][:len(fs)]); x += hp(nz(d), 2500) * env_exp(d, .003) * click
    return norm(x)
def wood(f=900, d=.1):
    tt = t_(d); x = np.sin(2 * np.pi * f * tt) * np.exp(-tt / .02) + .5 * np.sin(2 * np.pi * f * 1.5 * tt) * np.exp(-tt / .012)
    return norm(x + hp(nz(d), 1800) * env_exp(d, .002) * .4)
def thump(v=1.0, f=70): return X.thump(v, f)
def engine(d, f0=70, f1=None, lpf=900, n=1, beat=3.0):
    """piston engine: pulse-train sawtooth(s) with firing jitter, low-passed; n engines slightly detuned"""
    tt = t_(d); f1 = f1 or f0; out = np.zeros(len(tt))
    for k in range(n):
        f = (f0 + (f1 - f0) * tt / d) * (1 + k * beat / 100) * (1 + .01 * np.sin(2 * np.pi * (.3 + k * .17) * tt))
        ph = np.cumsum(f) / SR; saw = 2 * (ph % 1) - 1; pulse = np.exp(-((ph % 1) * 9)) * 2 - .4
        out += (saw * .4 + pulse) * (1 + .3 * R.standard_normal(len(tt)) * .2)
    return norm(lp(out, lpf, 3) + bp(nz(d), 200, 1200) * .15)
def crowd_shout(d=.9, vowel=(530, 1840, 2480), n=22):
    """a crowd shouting one word: buzzing voices through vowel formants, staggered onsets"""
    out = np.zeros(int((d + .2) * SR))
    for k in range(n):
        f0 = 120 + R.random() * 160; dd = d * (.6 + .4 * R.random()); tt = t_(dd)
        f = f0 * (1 + .08 * np.exp(-tt * 4)) * (1 - .1 * tt / dd); ph = np.cumsum(f) / SR; saw = 2 * (ph % 1) - 1
        v = sum(bp(saw, fc * .85, fc * 1.18) * g for fc, g in zip(vowel, (1, .7, .4))) + bp(R.standard_normal(len(tt)), 300, 3000) * .25
        v *= np.minimum(1, tt / .03) * np.exp(-tt / (dd * .55)); s0 = int(R.random() * .07 * SR); out[s0:s0 + len(v)] += v * (.6 + .4 * R.random())
    return norm(out)
def jingle(d=.9, n=26, f0=3000):
    return norm(seq([(R.random() * d * .7, partials([f0 * (1 + R.random()), f0 * 1.7 * (1 + R.random() * .5)], .25, [.06, .03])) for _ in range(n)], d))
def whizz(d, up=False):
    tt = t_(d); f = (np.linspace(500, 2600, len(tt)) if up else np.linspace(2600, 500, len(tt)))
    x = np.zeros(len(tt)); blk = 512; w = R.standard_normal(len(tt))
    for s0 in range(0, len(tt), blk): x[s0:s0 + blk] = bp(w[max(0, s0 - 2048):s0 + blk], f[s0] * .7, f[s0] * 1.4)[-len(w[s0:s0 + blk]):]
    return norm(x * hann_env(d, .04, .08) * (.6 + .4 * np.sin(2 * np.pi * 28 * tt) ** 2))

def recipe(e):
    ty = e['type']; d = e.get('d', .3)
    if ty == 'chalk': return chalk(d, e.get('hard'), e.get('soft'), e.get('glass')), (.32 if e.get('soft') else .42 if e.get('glass') else .5), -.05
    if ty == 'stretch': return rubber(d, 120, 340), .35, 0
    if ty == 'boing': return boing(210 * e.get('pitch', 1), .5, .4), .35, .1
    if ty == 'flak': return norm(seq([(0, lp(nz(.5), 600) * env_exp(.5, .09)), (0, np.sin(2 * np.pi * 55 * t_(.5)) * env_exp(.5, .12) * .8), (.0, hp(nz(.04), 2000) * env_exp(.04, .006) * .5)], .55)), .35, R.random() * .8 - .4
    if ty == 'sputter': return norm(seq([(k * .085, lp(nz(.06), 900) * env_exp(.06, .015) * (1 - k * .15)) for k in range(5)], .5)), .3, .2
    if ty == 'bounce': return norm(seq([(0, thump(1, 64)), (0, lp(nz(.12), 700) * env_exp(.12, .03) * .6)], .35)), .6 * e.get('g', 1), 0
    if ty == 'squeak' and e.get('g', 1) < .35: return None   # the last little bounce lands on "Holes": thump only
    if ty == 'squeak': d = .14; return norm(np.sin(2 * np.pi * np.cumsum(1750 + 180 * R.standard_normal(len(t_(d)))) / SR) * np.sin(np.pi * t_(d) / d) + bp(nz(d), 2000, 6000) * .3), .28 * e.get('g', 1), .1
    if ty == 'poke': return norm(seq([(0, sweep(320, 900, .06) * env_exp(.06, .025)), (0, bp(nz(.05), 600, 2500) * env_exp(.05, .01) * .4)], .1)), .4, .1
    if ty == 'shimmer': d = .7; tt = t_(d); return norm(partials([2900, 4350, 5800], d, [.4, .3, .25]) * (.6 + .4 * np.sin(2 * np.pi * 7 * tt)) * np.minimum(1, tt / .15)), .16, .2
    if ty == 'creak': return norm(rubber(.45, 160, 105) + metal([420, 690], .45, [.2, .12], .1) * .4), .3, -.1
    if ty == 'slap': return norm(seq([(0, bp(nz(.035), 800, 3500) * env_exp(.035, .005)), (0, wood(260, .18) * .7)], .2)), .55, .15
    if ty == 'foot': return wood(1300 + 300 * ((int(e['t'] * 7)) % 2), .07), .16 * e.get('g', 1) * 2, (-.3 if int(e['t'] * 7) % 2 else .3)
    if ty == 'hammer': return metal([930, 1410, 2260, 3170], .45), .42, .25
    if ty == 'plate': i = e.get('i', 0); return norm(seq([(0, metal([610 - i * 14, 1020 - i * 20, 1730], .3, None, .4)), (0, thump(.8, 90) * .7)], .4)), .17, -.3 + i * .05
    if ty == 'buckle': return norm(seq([(0, boing(95, .7, .5)), (0, metal([300, 520], .5, [.2, .1], .5) * .6)], .75)), .45, 0
    if ty == 'slide': return slide_whistle(1400, 300, d) if e.get('dir', 1) < 0 else slide_whistle(480, 2300, d), .2, .1
    if ty == 'rev': tt = t_(d); return norm(engine(d, 45, 120, 1000) * np.minimum(1, tt / .2) * np.minimum(1, (d - tt) / .2)), .2, .15
    if ty == 'thunk': return norm(seq([(0, thump(1, 52)), (0, wood(180, .25) * .5), (0, metal([240, 410], .4, [.15, .1], .3) * .3)], .45)), .7, 0
    if ty == 'glint': return norm(partials([4200, 6350, 8400], .7, [.25, .15, .08])), .2, .2
    if ty == 'tick': return None   # the glances are on the score's woodblock
    if ty == 'knock': return metal([320, 760, 1240], .2, [.06, .04, .03], .4), .22, .2
    if ty == 'clank': return norm(seq([(0, metal([380, 610, 1150, 1720, 2600], 1.1, [.5, .35, .22, .15, .08])), (0, thump(.8, 80) * .5)], 1.2)), .38, .2
    if ty == 'twinkle': return norm(seq([(k * .09, partials([2600 * 2 ** (k / 5)], .3, [.12])) for k in range(6)], .8)), .2, .1
    if ty == 'tap': return norm(seq([(0, hp(nz(.02), 2500) * env_exp(.02, .003)), (0, wood(1900, .05) * .5)], .06)), .2, -.1 + e.get('i', 0) * .03
    if ty == 'flip': return norm(seq([(0, X.whoosh(.32)), (.24, bp(nz(.06), 500, 3000) * env_exp(.06, .012))], .4)), .38, 0
    if ty == 'iris': tt = t_(d); return norm(bp(nz(d), 300, 1800) * np.sin(np.pi * tt / d) * .5 + seq([(d - .05, metal([1800, 2900], .1, [.03, .02], .3))], d)[:len(tt)]), .25, 0
    if ty == 'yes': return crowd_shout(.9), .55, 0
    if ty == 'jingle': return jingle(1.0), .2, .2
    if ty == 'slam': return norm(seq([(0, thump(1, 58)), (0, wood(140, .3) * .8), (0, bp(nz(.25), 300, 2500) * env_exp(.25, .05) * .6), (.07, seq([(k * .03, metal([900 + k * 40], .05, [.02], .2)) for k in range(5)], .2) * .3)], .5)), .75, 0
    if ty == 'whizz': return whizz(d, e.get('up')), .3, -.15
    if ty == 'thud': return norm(seq([(0, thump(1, 60)), (0, lp(nz(.3), 1500) * env_exp(.3, .06) * .6), (0, wood(200, .2) * .4)], .45)), .7, 0
    if ty == 'pop': return X.pop(), .4, .15
    if ty == 'out': return norm(partials([3100, 4700], .35, [.1, .06])), .14, 0
    raise KeyError(ty)

SKIP = {'vo', 'shot', 'cap', 'bed', 'drone', 'stop'}
for e in E:
    if e['type'] in SKIP: continue
    r = recipe(e); TYPES_DONE.add(e['type'])
    if r is None: continue
    x, g, pan = r
    add(FX, np.asarray(x, np.float64), e['t'], g, pan)

# the drone: a squadron of tired engines arrives under shot 3 (J-cut), passes over the sky shot, and lands
for e in E:
    if e['type'] != 'drone': continue
    d = e['t1'] - e['t'] + .6; tt = t_(d); x = engine(d, 74, 66, 700, n=4, beat=2.2)
    env = np.minimum(1, tt / 1.6) ** 1.5 * np.minimum(1, np.maximum(0, d - tt) / 2.4) ** 1.5   # gone by the inserts
    add(FX, x * env, e['t'], .2, 0); TYPES_DONE.add('drone')

# ———————————————————— ambience beds ————————————————————
def bed(kind, d):
    tt = t_(d)
    if kind == 'hangar':   # a big tin room: low air, a far-off hum, rare clinks
        x = lp(R.standard_normal(len(tt)).cumsum() * .002, 260) + bp(nz(d), 150, 900) * .05 + np.sin(2 * np.pi * 100 * tt) * .006
        for _ in range(int(d / 3)): add_mono(x, metal([1200 + R.random() * 800, 2100], .4, [.15, .08], .2) * .05, R.random() * d)
        return x, .5
    if kind in ('airfield', 'evening'):   # wind; at dusk a single far bird
        w = bp(nz(d), 200, 1400) * (.6 + .4 * np.sin(2 * np.pi * .13 * tt + 1) ** 2)
        if kind == 'evening':
            for t0 in (.7, 2.4): add_mono(w, seq([(k * .16, sweep(3200, 4100, .09) * hann_env(.09, .01, .03)) for k in range(3)], .5) * .25, t0)
        return w, (.22 if kind == 'airfield' else .14)
    if kind == 'ballroom':   # murmur: many voices at syllable rate, glasses
        m = np.zeros(len(tt))
        for k in range(10): m += bp(nz(d), 300 + k * 60, 1600 + k * 90) * (.5 + .5 * np.sin(2 * np.pi * (3.5 + R.random() * 2.5) * tt + R.random() * 6)) ** 2
        for _ in range(int(d * 1.2)): add_mono(m, partials([2800 + R.random() * 1500], .2, [.05]) * .3, R.random() * d)
        return m, .1
    if kind == 'rain':   # rain on a street: hiss plus drops
        r = hp(nz(d), 1500) * .5 + bp(nz(d), 400, 1500) * .3
        for _ in range(int(d * 40)): add_mono(r, hp(R.standard_normal(200), 3000) * np.exp(-np.arange(200) / 30) * (.2 + R.random() * .4), R.random() * d)
        return r, .2
    raise KeyError(kind)
def add_mono(x, c, t0):
    s0 = int(t0 * SR); n = max(0, min(len(c), len(x) - s0)); x[s0:s0 + n] += c[:n]
for e in E:
    if e['type'] != 'bed': continue
    d = e['t1'] - e['t']; x, g = bed(e['kind'], d); x = norm(x) * hann_env(d, .5, .5)
    add(AMB, x, e['t'], g, 0); TYPES_DONE.add('bed:' + e['kind'])

# the two silences: only hiss, crackle and the projector gate (beds and foley are cut, with short fades)
STOPS = [(e['t'], e['t1']) for e in E if e['type'] == 'stop']
for t0, t1 in STOPS:
    a, b = int((t0 + .14) * SR), int((t1 - .004) * SR); f = int(.06 * SR)
    for B in (FX, AMB):
        B[a - f:a] *= np.linspace(1, 0, f)[:, None]; B[a:b] = 0
    TYPES_DONE.add('stop')

# ———————————————————— narration: a radio microphone ————————————————————
def room_ir(d=.26):
    tt = t_(d); ir = R.standard_normal(len(tt)) * np.exp(-tt / .055); ir[0] = 1; return ir / np.abs(ir).sum() * 6
IR = room_ir(); vo_mask = np.zeros(N)
for e in E:
    if e['type'] != 'vo': continue
    y, sr = sf.read(os.path.join(HERE, 'voice', e['id'] + '.wav'))
    if y.ndim > 1: y = y.mean(1)
    y = resample_poly(y, SR, sr); y = hp(y, 260, 3); y = lp(y, 4600, 3)
    y = np.tanh(y / (np.abs(y).max() + 1e-9) * 2.2) / np.tanh(2.2)
    y = y + np.convolve(y, IR)[:len(y)] * .12
    y = X.compress(norm(y), .3, 3.0)
    add(VOX, norm(y), e['t'], 1.0); TYPES_DONE.add('vo')
    s = int(e['t'] * SR); vo_mask[max(0, s - 2400): s + len(y) + 4800] = 1

# ———————————————————— score, ducked ~8 dB under every line, then set 10 dB below the voice ————————————————————
mus, msr = sf.read(os.path.join(HERE, 'music', 'score.wav'))
if mus.ndim == 1: mus = np.stack([mus, mus], 1)
mus = mus[:N]; mus = np.pad(mus, ((0, N - len(mus)), (0, 0)))
duck = uniform_filter1d(vo_mask, int(.12 * SR)); mus = mus * (1 - .6 * duck)[:, None]
def rms(x): return np.sqrt(np.mean(x ** 2) + 1e-20)
def db(x): return 20 * np.log10(rms(x) + 1e-12)
m = vo_mask > 0
mg = 10 ** ((db(VOX[m]) - 10 - db(mus[m])) / 20); mus *= mg

# ———————————————————— the 1930s optical soundtrack: band limit, wow and flutter, saturation ————————————————————
def optical(x):
    y = np.stack([hp(lp(x[:, c], 6200, 2), 110, 2) for c in range(2)], 1)
    tt = np.arange(N) / SR; dl = (.00035 * np.sin(2 * np.pi * .6 * tt) + .00008 * np.sin(2 * np.pi * 7 * tt)) * SR
    idx = np.clip(np.arange(N) - 40 + dl, 0, N - 1); i0 = idx.astype(int); fr = idx - i0; i1 = np.minimum(i0 + 1, N - 1)
    y = y[i0] * (1 - fr)[:, None] + y[i1] * fr[:, None]
    return np.tanh(y * 1.4) / np.tanh(1.4)
FXg = 10 ** ((db(VOX[m]) - 13 - db(FX[m] + 1e-9)) / 20) if rms(FX[m]) > 0 else 1.0   # foley sits ~3 dB under the music bed under the voice
FXg = float(np.clip(FXg, .3, 3))
fduck = (1 - .37 * duck)[:, None]   # ~4 dB under every line
bus = optical(mus + (FX + AMB) * FXg * fduck)
# film noise: hiss + crackle + the projector's 24 Hz gate — always there, and the only sound inside the two silences
hiss = bp(R.standard_normal(N), 800, 6000) * .0035
crk = np.zeros(N)
for p in (R.random(int(DUR * 9)) * (N - 200)).astype(int): L_ = R.integers(8, 60); crk[p:p + L_] += R.standard_normal(L_) * np.exp(-np.arange(L_) / 10) * (.02 + R.random() * .05)
crk = hp(crk, 900)
proj = np.zeros(N); per = SR / 24
for k in range(int(DUR * 24)): s = int(k * per); c = hp(R.standard_normal(200), 1500) * np.exp(-np.arange(200) / 30); proj[s:s + 200] += c[:max(0, min(200, N - s))] * .012
proj += np.sin(2 * np.pi * 50 * np.arange(N) / SR) * .002 + lp(R.standard_normal(N), 180) * .006
NOISE = np.stack([hiss + crk + proj, hiss * .9 + crk + proj * .95], 1)
mix = bus + VOX + NOISE
for c in range(2): mix[:, c] = X.limit(mix[:, c], .95)
mix = mix / np.abs(mix).max() * .89
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
sf.write(os.path.join(HERE, 'out', 'mix.wav'), mix.astype(np.float32), SR)

# ———————————————————— self-check ————————————————————
want = {e['type'] for e in E if e['type'] not in ('shot', 'cap', 'bed')} | {'bed:' + e['kind'] for e in E if e['type'] == 'bed'}
missing = sorted(want - TYPES_DONE)
sil = {f'{t0:.2f}-{t1:.2f}': round(db(np.asarray(mix[int((t0 + .2) * SR):int((t1 - .05) * SR)])), 1) for t0, t1 in STOPS}
print('out/mix.wav', DUR, 's | VO', round(db(VOX[m]), 1), 'dB | music under VO', round(db(mus[m]), 1), '| music alone', round(db(mus[~m]), 1),
      '| foley gain', round(FXg, 2), '| silences (dB, noise floor only):', sil, '| sound-table rows not in the mix:', missing or 'none')
