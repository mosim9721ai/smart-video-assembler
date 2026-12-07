"""score.py — original score for «The Missing Holes»: a 1930s hot band in G minor (144 BPM, 4/4, 36 bars = 60.0 s).
Run from the project folder: $LEMO/.venv/bin/python music/score.py   (LEMO = the Lemo-Opuscar library, default ~/lemo-opuscar)
Instruments: sampled VSCO 2 CE / VCSL instruments through core/audio/sampler.py (trumpet, muted trumpet, trombone, clarinet,
tuba, upright piano, xylophone, glockenspiel, snare, bass drum, cymbals, woodblock), a physically modelled banjo (core/audio/pluck.py)
and a kazoo synthesised here. Slide whistles, boings and every other sound effect are foley, made in mix.py, not here.
Times are beats on story.js's grid: T(n) = n beats from the start (0-based), one beat = 10 frames at 24 fps.
Output: music/score.wav (48 kHz stereo) and music/score.json (cues, hit points, self-check, instrument credits)."""
import os, sys, json
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get('LEMO', os.path.expanduser('~/lemo-opuscar'))
sys.path.insert(0, LIB)
from core.audio import sampler as S      # noqa: E402
from core.audio import pluck as PL       # noqa: E402
from core.audio.sfx import SR, add, limit  # noqa: E402

BPM = 144; BEAT = 60 / BPM
def T(n): return n * BEAT
DUR = T(144); N = int(round(DUR * SR))
S.seed(1943)

STEMS = ['brass', 'reeds', 'piano', 'rhythm', 'drums', 'mallets', 'kazoo']
band = {k: np.zeros((N, 2), np.float32) for k in STEMS}   # the band up to the door slam (muffled through the wall after the pull-back)
post = {k: np.zeros((N, 2), np.float32) for k in STEMS}   # the title card and the ending (never muffled)
HITS = {}
CUR = band

# attack compensation: brass and reed samples speak 10–30 ms late, so they are placed early to land on the beat
LEAD = {'tuba_stac': .022, 'tuba': .025, 'trumpet': .018, 'trumpet_stac': .012, 'trumpet_mute': .02, 'trombone': .02, 'trombone_stac': .015, 'clarinet': .015, 'clarinet_stac': .008}
class Note(np.ndarray): pass
def put(stem, x, t, gain=1.0, pan=0.0):
    t = t - getattr(x, 'lead', 0.0)
    add(CUR[stem], np.asarray(x, np.float32), max(0.0, t), gain, pan)
def nt(inst, pitch, dur, vel=.7, **kw):
    x = S.note(inst, pitch, dur, vel, **kw).view(Note); x.lead = LEAD.get(inst, 0.0); return x
def up(p, k=12): return S.name(S.midi(p) + k)

# ——— harmony ———
CH = {  # (bass root, bass fifth, middle-register voicing, guide tone for the trombone)
    'Gm': ('G2', 'D2', ['Bb3', 'D4', 'G4'], 'Bb3'), 'D7': ('D2', 'A1', ['F#3', 'C4', 'D4'], 'F#3'), 'Cm': ('C2', 'G1', ['Eb3', 'G3', 'C4'], 'Eb3'),
    'Eb': ('Eb2', 'Bb1', ['G3', 'Bb3', 'Eb4'], 'G3'), 'Bb': ('Bb1', 'F2', ['F3', 'Bb3', 'D4'], 'D3'), 'F7': ('F2', 'C2', ['A3', 'Eb4', 'F4'], 'A3'),
    'C7': ('C2', 'G1', ['E3', 'Bb3', 'C4'], 'E3'), 'G': ('G2', 'D2', ['B3', 'D4', 'G4'], 'B3'), 'G6': ('G2', 'D2', ['B3', 'E4', 'G4'], 'B3'),
    'A7': ('A1', 'E2', ['G3', 'C#4', 'E4'], 'C#4'), 'Gm6': ('G2', 'D2', ['Bb3', 'E4', 'G4'], 'Bb3'),
}
def bass(p): return up(p) if S.midi(p) < 36 else p

# ——— theme A (G minor, 4 bars, syncopated; original) ———
THEME = [
    (0, .5, 'D5'), (.5, .5, 'G5'), (1, .5, 'Bb5'), (1.5, 1, 'A5'), (2.5, .5, 'G5'), (3, .5, 'F#5'), (3.5, .5, 'G5'),     # Gm
    (4, .5, 'A5'), (4.5, .5, 'F#5'), (5, 1, 'D5'), (6, .5, 'C5'), (6.5, .5, 'A4'), (7, 1, 'F#4'),                         # D7
    (8, .5, 'G4'), (8.5, .5, 'Bb4'), (9, .5, 'D5'), (9.5, 1, 'G5'), (10.5, .5, 'Eb5'), (11, .5, 'C5'), (11.5, .5, 'Eb5'), # Gm Cm
    (12, .5, 'D5'), (12.5, .5, 'C5'), (13, .5, 'Bb4'), (13.5, .5, 'A4'), (14, 2, 'G4'),                                   # D7 Gm
]
THEME_CH = [('Gm', 'Gm'), ('D7', 'D7'), ('Gm', 'Cm'), ('D7', 'Gm')]
GHM = ['G', 'A', 'Bb', 'C', 'D', 'Eb', 'F#']   # G harmonic minor, for the clarinet's thirds below
def third_below(p):
    m = S.midi(p); pcs = [S.midi(n + '4') % 12 for n in GHM]
    deg = min(range(7), key=lambda i: (m - pcs[i]) % 12)
    tgt = pcs[(deg - 2) % 7]; d = (m - tgt) % 12 or 12
    return S.name(m - d)
def part(notes, lo, hi): return [(o - lo, d, p) for o, d, p in notes if lo <= o < hi]
def stretch(notes, k): return [(o * k, d * k, p) for o, d, p in notes]

def mel(inst, b0, notes, vel=.72, pan=0., stem='reeds', legato=.95, gain=1.0, shift=0, fn=None):
    """notes = [(beats after beat b0, duration in beats, pitch)]"""
    for off, d, p in notes:
        if p is None: continue
        pp = fn(p) if fn else (up(p, shift) if shift else p)
        put(stem, nt(inst, pp, d * BEAT * legato, vel), T(b0 + off), gain, pan)

def comp(beats, chord_at, vel=.6, piano=True, tuba=True, banjo=True):
    """Two-beat comping on absolute beats: tuba + piano bass on beats 1 & 3, piano chord + banjo on 2 & 4. chord_at(beat) → chord name"""
    for bt in beats:
        c = chord_at(bt); root, fifth, tri, _ = CH[c]; t = T(bt); onbeat = int(round(bt)) % 4 in (0, 2)
        if onbeat:
            p = root if int(round(bt)) % 4 == 0 else fifth
            if tuba: put('rhythm', nt('tuba_stac', bass(p), BEAT * .6, vel), t, 1.2, -.1)
            if piano: put('piano', nt('upright', p, BEAT * .8, vel * .9), t, .8, -.15); put('piano', nt('upright', up(p), BEAT * .8, vel * .75), t, .6, -.15)
        else:
            if piano:
                for q in tri: put('piano', nt('upright', q, BEAT * .35, vel * .78), t, .5, .1)
            if banjo: put('rhythm', PL.strum('banjo', [up(q) for q in tri] + [up(tri[0], 24)], BEAT * .5, vel * .85, spread=.012), t - .012, .5, .35)

def brush(beats, vel=.45):
    rng = np.random.default_rng(int(beats[0] * 7) + 3)
    for bt in beats:
        n = int(BEAT * .9 * SR); w = sosfilt(butter(2, [1800, 7000], 'band', fs=SR, output='sos'), rng.standard_normal(n))
        e = np.linspace(0, 1, n) ** .5 * np.exp(-np.linspace(0, 4, n)); put('drums', (w * e * .05 * vel).astype(np.float32), T(bt), 1, .05)
        if int(round(bt)) % 2 == 1: put('drums', S.hit('snare2', 'taps', vel * .7), T(bt), .9, 0)

def backbeat(beats, vel=.6):
    for bt in beats:
        k = int(round(bt)) % 4
        if k in (1, 3): put('drums', S.hit('snare', 'on', vel), T(bt), .75, 0)
        else: put('drums', S.hit('bass_drum', None, vel * .8), T(bt), .9, 0)

def roll(t0, t1, v0=.3, v1=.8, gain=1.0):
    d = t1 - t0; x = S.hit('snare', 'roll', .8)
    if len(x) < d * SR: x = np.concatenate([x] * int(np.ceil(d * SR / len(x) + 1)))
    x = x[:int(d * SR)].copy(); x *= np.linspace(v0, v1, len(x), dtype=np.float32); x[-240:] *= np.linspace(1, 0, 240)
    put('drums', x, t0, gain, 0)

def crash(t, vel=.8, gain=.75): put('drums', S.hit('crash', None, vel), t - .012, gain, .1)
def choke(t, gain=.9): put('drums', S.hit('clash', 'short'), t - .01, gain, .1)
def wood(t, vel=.6, v='c', pan=.25): put('drums', S.hit('woodblock', v, vel), t, 1.0, pan)

def stab(t, chord, vel=.85, gain=1.0, low=True, horns=1.0):
    """A tutti stop-time hit: horns, piano, tuba and bass drum on one chord (horns < 1 under a voice line: the low end carries the hit)"""
    root, fifth, tri, gd = CH[chord]
    put('brass', S.chord('trumpet_stac', [up(q) for q in tri], BEAT * .45, vel), t - .012, .9 * gain * horns, .2)
    put('brass', nt('trombone_stac', gd, BEAT * .45, vel * .9), t, .6 * gain * horns, -.05)
    put('reeds', nt('clarinet_stac', up(tri[-1], 12), BEAT * .4, vel * .8), t, .55 * gain * horns, -.25)
    put('piano', S.chord('upright', [root, up(root)] + tri, BEAT * .5, vel * .9), t, .7 * gain, 0)
    if low:
        put('rhythm', nt('tuba_stac', bass(root), BEAT * .5, vel), t, 1.2 * gain, -.1)
        put('drums', S.hit('bass_drum', None, vel), t, .9 * gain, 0)

def bend(x, semis, curve=1.0):
    """Glide the pitch of a rendered note by `semis` semitones over its length (variable-rate read)"""
    n = len(x); u = (np.arange(n) / n) ** curve; r = 2 ** (semis * u / 12); pos = np.cumsum(r); pos = pos[pos < n - 1]
    i0 = pos.astype(int); fr = (pos - i0).astype(np.float32)
    return (x[i0] * (1 - fr) + x[i0 + 1] * fr).astype(np.float32)

def kazoo(p, dur, vel=.7):
    """A kazoo: a buzzing sawtooth voice through three mouth formants, with a little delayed vibrato and breath"""
    f0 = S.hz(p); n = int((dur + .05) * SR); tt = np.arange(n) / SR
    vib = 1 + .012 * np.sin(2 * np.pi * 5.6 * tt) * np.clip((tt - .12) / .15, 0, 1)
    ph = np.cumsum(f0 * vib) / SR; saw = 2 * (ph % 1) - 1
    x = np.tanh(saw * 2.2 + .35 * np.sin(2 * np.pi * ph * 2))
    rng = np.random.default_rng(int(f0))
    x = x * (1 + .25 * sosfilt(butter(2, [80, 240], 'band', fs=SR, output='sos'), rng.standard_normal(n)))   # the membrane rattles
    y = sum(g * sosfilt(butter(2, [fc * .8, fc * 1.25], 'band', fs=SR, output='sos'), x) for fc, g in [(560, 1.0), (1150, .8), (2500, .55), (3600, .25)])
    y = y + .02 * sosfilt(butter(2, [2000, 6000], 'band', fs=SR, output='sos'), rng.standard_normal(n))
    env = np.minimum(1, tt / .018) * np.minimum(1, np.maximum(0, (dur + .05 - tt)) / .05)
    y = y * env; return (y / (np.abs(y).max() + 1e-9) * vel).astype(np.float32)

def theme_chord(b0):   # the chord under theme A started at beat b0
    def f(bt):
        k = int((bt - b0) // 2) % 8; return THEME_CH[k // 2][k % 2]
    return f

# ═══════════════ 1 Hook, b0–b10: the hot band states theme A; the chalk strokes ring on the xylophone ═══════════════
mel('trumpet', 0, part(THEME, 0, 8), .8, .2, 'brass')
mel('clarinet', 0, part(THEME, 0, 8), .62, -.25, 'reeds', fn=third_below, gain=.6)
for i, (a, z) in enumerate([(0, 2), (2, 4), (4, 6), (6, 8)]): put('brass', nt('trombone', CH[THEME_CH[i // 2][i % 2]][3], (z - a) * BEAT * .92, .55), T(a), .4, -.05)
comp(np.arange(0, 8), theme_chord(0), .62); backbeat(np.arange(0, 8), .55)
put('mallets', nt('xylophone', 'G6', .5, .9), T(.5), 1.0, .15); put('mallets', nt('xylophone', 'A6', .5, .9), T(1.5), 1.0, .15); HITS['chalk_x'] = [T(.5), T(1.5)]
tb = nt('trombone', 'D4', BEAT * 1.3, .8); put('brass', bend(tb, -9, 1.6), T(3.5), 1.0, -.1); HITS['jaw_smear'] = T(3.5)   # the jaws drop: a trombone smear down
stab(T(9), 'Gm'); choke(T(9)); HITS['hook_stop'] = T(9)   # after "weren't"
roll(T(9.25), T(10), .2, .75); crash(T(10), .7)

# ═══════════════ 2 Holes, b10–b26: second strain in B-flat; the bounces on the tuba, the inserts on the xylophone ═══════════════
S2 = [(0, 1, 'G5'), (1, .5, 'F5'), (1.5, .5, 'Eb5'), (2, .5, 'Bb4'), (2.5, 1, 'G4'), (3.5, .5, 'Bb4'),
      (4, .5, 'D5'), (4.5, .5, 'F5'), (5, 1.5, 'Bb5'), (6.5, .5, 'A5'), (7, 1, 'F5'),
      (8, .5, 'E5'), (8.5, .5, 'G5'), (9, 1, 'Bb5'), (10, .5, 'A5'), (10.5, .5, 'F5'), (11, 1, 'C5'),
      (12, 1.5, 'D5'), (13.5, .5, 'F5'), (14, .5, 'F#5'), (14.5, .5, 'A5'), (15, 1, 'C6')]
S2_CH = [('Eb', 'Eb'), ('Bb', 'Bb'), ('C7', 'F7'), ('Bb', 'D7')]
s2 = lambda bt: S2_CH[int((bt - 10) // 4) % 4][int(((bt - 10) % 4) // 2)]
mel('clarinet', 10, part(S2, 0, 8), .55, -.2, 'reeds', shift=-12, gain=.8)          # low and light under "World War Two…"
mel('trumpet', 10, part(S2, 8, 11), .82, .2, 'brass', gain=.95)                       # the trumpet takes the gap between the lines
mel('clarinet', 10, part(S2, 11, 16), .55, -.2, 'reeds', shift=-12, gain=.8)
comp([bt for bt in np.arange(10, 26) if not (18 <= bt < 21)], s2, .55, banjo=True); brush(list(np.arange(10, 26)), .4)
for i, t in enumerate([18, 19, 19.5]): put('rhythm', nt('tuba_stac', ['Bb2', 'F2', 'D2'][i], BEAT * .45, .85 - i * .12), T(t), 1.5, -.1)   # (the 4th bounce, on "Holes", is foley only)
HITS['bounces'] = [T(t) for t in (18, 19, 19.5, 20)]
for t, p in [(21, 'Bb6'), (22.5, 'D7'), (24, 'F7')]: put('mallets', nt('xylophone', p, .6, .8), T(t), .7, .15)
HITS['inserts'] = [T(21), T(22.5), T(24)]

# ═══════════════ 3 The obvious answer, b26–b41: stop-time; the hammering is foley between the hits ═══════════════
for t, c in [(26, 'Gm'), (28, 'Gm'), (32, 'Cm'), (34, 'Gm'), (40, 'D7')]: stab(T(t), c, .8, .85, horns=.3)
stab(T(29), 'Eb', .9, 1.0, horns=.45); choke(T(29), .45); HITS['easy_hit'] = T(29)
brush(list(np.arange(26, 41)), .32)
put('brass', bend(nt('trombone', 'G3', BEAT * 2.2, .7), -7, 1.3), T(36), .45, -.1); HITS['sag_smear'] = T(36)      # the plane sags
put('rhythm', nt('tuba', 'D2', BEAT * 1.2, .9), T(39), 1.6, -.1); put('drums', S.hit('bass_drum', None, 1.0), T(39), 1.1, 0); HITS['thunk'] = T(39)

# ═══════════════ 4 Wald walks in, b41–b53: stride piano and brushes; every step a piano note; the glances on the woodblock ═══════════════
WALD_CH = lambda bt: ['Gm', 'D7', 'Gm', 'D7'][int((bt - 40) // 4) % 4]
for bt in np.arange(41, 53):
    c = WALD_CH(bt); root, fifth, tri, _ = CH[c]; k = int(round(bt)) % 4
    if k in (0, 2): p = root if k == 0 else fifth; put('piano', nt('upright', p, BEAT * .8, .55), T(bt), .85, -.15); put('piano', nt('upright', up(p), BEAT * .8, .45), T(bt), .65, -.15)
    else:
        for q in tri: put('piano', nt('upright', q, BEAT * .35, .45), T(bt), .5, .1)
brush(list(np.arange(41, 53)), .3)
for i, t in enumerate([41.5, 42.5, 43.5, 44.5, 45.5]): put('piano', nt('upright', ['G4', 'A4', 'Bb4', 'C5', 'D5'][i], BEAT * .3, .6), T(t), .8, .2)
put('piano', S.chord('upright', ['D4', 'F#4', 'A4', 'D5'], BEAT * .5, .6), T(46), .7, .1); HITS['steps'] = [T(t) for t in (41.5, 42.5, 43.5, 44.5, 45.5)]
for i, t in enumerate([48, 48.5, 49.5, 50, 51, 51.5, 52]): wood(T(t), .5, 'c' if i % 2 == 0 else 'b', .3 if i % 2 == 0 else -.3)
HITS['glances'] = [T(t) for t in (48, 48.5, 49.5, 50, 51, 51.5, 52)]
stab(T(53), 'D7', .7, .7, low=False, horns=.7); choke(T(53), .7); HITS['stop1'] = T(53)

# ═══════════════ 5 "No.", b55–b61: one low clarinet note under the line ═══════════════
put('reeds', nt('clarinet', 'G3', BEAT * 4.6, .5, release=.3), T(55.2), .9, -.1); HITS['no_clarinet'] = T(55.2)
roll(T(60), T(61), .15, .6, .8)

# ═══════════════ 6 Laughter, b61–b71: the band is back; the trombone laughs, the muted trumpet says wah-wah ═══════════════
crash(T(61), .75, .7)
mel('clarinet', 60, [n for n in THEME if 1 <= n[0] < 8], .5, -.25, 'reeds', gain=.42, shift=-12)   # the theme picks up mid-phrase, as if it never stopped
comp(np.arange(61, 69), theme_chord(60), .55); backbeat(np.arange(61, 69), .4)
for i, (t, p) in enumerate([(61.0, 'F4'), (61.25, 'E4'), (61.5, 'Eb4'), (61.75, 'D4')]):   # ha-ha-ha-haa, finished before "The officers laugh"
    x = nt('trombone_stac', p, BEAT * (.22 if i < 3 else .5), .85); put('brass', bend(x, -1.5 if i < 3 else -5, 1.2), T(t), 1.0, -.1)
HITS['guffaw'] = T(61.0)
for i, (t, p, d) in enumerate([(70, 'C5', .45), (70.5, 'Bb4', .5)]):                       # wah-wah after "scratch!" (a plunger opening and closing)
    x = nt('trumpet_mute', p, d * BEAT, .8, release=.1); n = len(x); cut = 350 + 2300 * np.sin(np.pi * np.clip(np.arange(n) / (SR * d * BEAT), 0, 1)) ** .7
    y = np.zeros(n, np.float32); zi = np.zeros((1, 2))
    for s0 in range(0, n, 256):
        y[s0:s0 + 256], zi = sosfilt(butter(1, float(cut[s0]), 'low', fs=SR, output='sos'), x[s0:s0 + 256], zi=zi)
    put('brass', y, T(t), 2.0, .15)
HITS['wah'] = [T(70), T(70.5)]
stab(T(69), 'Cm', .9, 1.0, horns=.3); choke(T(69), .5); HITS['clank'] = T(69)

# ═══════════════ 7 The question, b71–b80: a walking tuba alone, brushes, thinning out ═══════════════
WALK = ['G2', 'A2', 'Bb2', 'B2', 'C3', 'C#3', 'D3', 'D2', 'G2']
for i, p in enumerate(WALK): put('rhythm', nt('tuba_stac', p, BEAT * .7, .7 - i * .035), T(71 + i), 1.4, -.1)
brush(list(np.arange(71, 79)), .28)
HITS['walk_last'] = T(79)

# ═══════════════ 8 The missing planes, b83–b101: a muted-trumpet solo; the dots land on the glockenspiel ═══════════════
solo = stretch(part(THEME, 0, 6), 2)                                                 # theme A, half-time
mel('trumpet_mute', 86.5, solo, .62, .1, 'brass', legato=.97, gain=1.6); HITS['solo'] = T(86.5)
for t, c in [(88, 'Gm'), (92, 'D7'), (96, 'Gm')]:
    root, fifth, tri, _ = CH[c]; put('rhythm', nt('tuba', bass(root), BEAT * 3, .45), T(t), .9, -.1); put('piano', S.chord('upright', tri, BEAT * 3.5, .3, strum=.03), T(t), .45, 0)
GL = ['G5', 'Bb5', 'C6', 'D6', 'F6', 'G6', 'Bb6', 'C7', 'D7']
for i, t in enumerate([90, 90.5, 91, 91.5, 92, 92.5, 93, 93.5, 94]): put('mallets', nt('glockenspiel', GL[i], .7, .75), T(t), .9, -.15 + i * .04)
HITS['lands'] = [T(90 + i * .5) for i in range(9)]
for i, p in enumerate(['G5', 'A5', 'Bb5', 'C6', 'D6', 'Eb6', 'F#6', 'G6']): put('mallets', nt('xylophone', p, .25, .6), T(94) + i * BEAT / 8, .7, .15)   # the flip: a run up
sw = S.hit('crash', None, .7)[::-1].copy(); put('drums', sw[-int(BEAT * .5 * SR):] * np.linspace(0, 1, int(BEAT * .5 * SR), dtype=np.float32), T(94), .45, .1)
crash(T(94.5), .6, .55); HITS['morph'] = T(94.5)
mel('trumpet', 98.3, [(0, .25, 'G4'), (.25, .25, 'D5'), (.5, 1.5, 'G5')], .7, .2, 'brass', gain=.45); HITS['thumbs'] = T(98.3)   # the thumbs-up: an open trumpet lift
put('mallets', nt('glockenspiel', 'G6', 1.2, .55), T(100.3), .6, 0); put('mallets', nt('glockenspiel', 'D7', 1.0, .45), T(100.8), .5, 0)

# ═══════════════ 9 The lottery room, b101–b116: theme A as a Charleston — kazoo, banjo, tuba, brushes ═══════════════
def charleston(b0, c1, c2, vel=.7):
    """One bar of Charleston: the hits on 1 and the and-of-2 (chord c1), then the second half on chord c2"""
    r1, f1, t1, _ = CH[c1]; r2, f2, t2, _ = CH[c2]
    put('rhythm', nt('tuba_stac', bass(r1), BEAT * .55, vel), T(b0), 1.3, -.1); put('rhythm', nt('tuba_stac', bass(r2), BEAT * .45, vel * .9), T(b0 + 2), 1.1, -.1)
    for o, tri in ((0, t1), (1.5, t1), (3, t2)): put('rhythm', PL.strum('banjo', [up(q) for q in tri] + [up(tri[0], 24)], BEAT * .4, vel * (.95 if o < 3 else .7), spread=.01), T(b0 + o) - .01, .55, .35)
    for o in (0, 1.5): put('piano', S.chord('upright', t1, BEAT * .35, vel * .8), T(b0 + o), .55, .1)
    put('drums', S.hit('snare', 'on', vel * .7), T(b0 + 1.5), .6, 0); put('drums', S.hit('bass_drum', None, vel * .7), T(b0), .8, 0)
CHARL_START = 101
for k in range(5):   # bars b101, b105, b109, b113, b117 (the last one heard through the door)
    b0 = CHARL_START + 4 * k; ch = THEME_CH[k % 4]
    charleston(b0, ch[0], ch[1])
    brush(list(np.arange(b0, b0 + 4)), .35)
def kz(b0, notes, vel=.7, gain=1.0):
    for o, d, p in notes: put('kazoo', kazoo(p, d * BEAT * .85, vel), T(b0 + o), gain, -.05)
kz(CHARL_START, THEME, .7, .9)                                    # the full theme on the kazoo, b101–b117
mel('trumpet_stac', CHARL_START, [(o, d, up(p, -12)) for o, d, p in THEME if o in (1.5, 5, 9.5)], .6, .2, 'brass', gain=.6)   # the trumpet answers on the long notes
kz(CHARL_START + 16, part(THEME, 0, 4), .65, .8)                   # b117–b121: it starts again, behind the door
# "YES!" — the whole band on a G major chord (the only major chord so far) and a crash; the world dances ×3
stab(T(114.5), 'G', 1.0, 1.25); crash(T(114.5), .95, .9); HITS['yes'] = T(114.5)
for t in (115, 115.5, 116): put('drums', S.hit('bass_drum', None, .9), T(t), 1.0, 0); put('rhythm', nt('tuba_stac', 'G2', BEAT * .35, .9), T(t), 1.3, -.1)

# ═══════════════ the band stops at the door slam (b120); tails are kept until b121.5, muffled ═══════════════
for k in STEMS: band[k][int(T(121.5) * SR):] = 0

# ═══════════════ 10–11 The backdrop falls (roll b121–b122), lands on b122; stop-time hits under the title ═══════════════
CUR = post
roll(T(121), T(122), .2, .9)
stab(T(122), 'Gm', .95, 1.1, horns=.6); crash(T(122), .85, .8); HITS['title_land'] = T(122)
for t, c in [(124, 'Cm'), (126, 'D7'), (128, 'Gm')]: stab(T(t), c, .75, .8, horns=.4)
for bt in np.arange(123, 130): put('mallets', nt('xylophone', ['D6', 'G6'][int(bt) % 2], .25, .45), T(bt), .5, .15)   # the letters hop on the beat
put('reeds', nt('clarinet', 'D4', BEAT * 3.6, .4, release=.4), T(128.2), .7, -.15)

# ═══════════════ 12 Echo and end, b132–b144: solo stride piano, theme A once, slower, alone; the last note at b143 ═══════════════
K_ = 11 / 8
for o, d, p in stretch(part(THEME, 0, 8), K_): put('piano', nt('upright', p, d * BEAT * .95, .5), T(132 + o), .9, .1)
for i in range(8):
    c = THEME_CH[i // 4][(i // 2) % 2]; root, fifth, tri, _ = CH[c]; t = T(132 + i * K_)
    if i % 2 == 0: put('piano', nt('upright', root if i % 4 == 0 else fifth, BEAT * K_ * .9, .42), t, .8, -.15)
    else:
        for q in tri: put('piano', nt('upright', q, BEAT * K_ * .4, .32), t, .45, 0)
put('piano', S.chord('upright', ['G2', 'D3', 'B3', 'E4', 'G4'], 1.2, .5, strum=.02), T(143), .9, 0); HITS['last_note'] = T(143)

# ═══════════════ reverb, the muffled pull-back, the silences, balance ═══════════════
for buf in (band, post):
    for k in STEMS: buf[k] = S.room(buf[k], size=.22, mix=.14, damp=.6)
GAIN = {'brass': 1.0, 'reeds': 1.0, 'piano': 1.2, 'rhythm': .95, 'drums': .8, 'mallets': .9, 'kazoo': .55}
mixb = sum(band[k] * GAIN[k] for k in STEMS); mixp = sum(post[k] * GAIN[k] for k in STEMS)

# the camera leaves the room (b116→b120): the band dulls and drops; the door slams (b120): only a thump through the wall is left
a0, a1, a2 = int(T(116) * SR), int(T(120) * SR), int(T(121.5) * SR)
seg = mixb[a0:a2].copy(); n = len(seg); tt = np.arange(n) / SR + T(116)
cut = np.where(tt < T(120), 6000 * (900 / 6000) ** np.clip((tt - T(116)) / (T(120) - T(116)), 0, 1), 260.0)
gain = np.where(tt < T(120), 10 ** (-7 * np.clip((tt - T(116)) / (T(120) - T(116)), 0, 1) / 20), 10 ** (-17 / 20) * np.clip(1 - (tt - T(120)) / (T(121.5) - T(120)), 0, 1))
out = np.zeros_like(seg); zi = [np.zeros((1, 2)), np.zeros((1, 2))]
for s0 in range(0, n, 256):
    sos = butter(2, float(cut[s0]), 'low', fs=SR, output='sos')
    for c in range(2): out[s0:s0 + 256, c], zi[c] = sosfilt(sos, seg[s0:s0 + 256, c], zi=zi[c])
mixb[a0:a2] = out * gain[:, None]

mix = mixb + mixp
GATES = [(T(53) + .14, T(55) - .003, .06), (T(80), T(83) - .003, .08)]   # the two real silences (tails cut)
for t0, t1, f in GATES:
    a, b_ = int(t0 * SR), int(t1 * SR); fs = int(f * SR); mix[a - fs:a] *= np.linspace(1, 0, fs, dtype=np.float32)[:, None]; mix[a:b_] = 0
e0 = int((DUR - .18) * SR); mix[e0:] *= np.linspace(1, 0, N - e0, dtype=np.float32)[:, None]
g = .84 / float(np.quantile(np.abs(mix), .9999)); mix *= g
if np.abs(mix).max() > .89: mix = np.stack([limit(mix[:, 0], .89), limit(mix[:, 1], .89)], 1).astype(np.float32)
for t0, t1, f in GATES: mix[int(t0 * SR):int(t1 * SR)] = 0
sf.write(os.path.join(HERE, 'score.wav'), mix.astype(np.float32), SR, subtype='PCM_24')

# ——— self-check ———
m = mix.mean(1)
def db(x): return float(round(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9), 1))
INST = ['trumpet', 'trumpet_stac', 'trumpet_mute', 'trombone', 'trombone_stac', 'clarinet', 'clarinet_stac', 'tuba', 'tuba_stac', 'upright', 'xylophone', 'glockenspiel', 'snare', 'snare2', 'bass_drum', 'crash', 'clash', 'woodblock']
out = {'bpm': BPM, 'dur': DUR, 'sr': SR,
       'hits': {k: (round(v, 4) if isinstance(v, float) else [round(x, 4) for x in v]) for k, v in HITS.items()},
       'cues': {'hook': [0, T(10)], 'holes': [T(10), T(26)], 'stop_time': [T(26), T(41)], 'wald_stride': [T(41), T(53)], 'silence1': [T(53), T(55)],
                'no': [T(55), T(61)], 'laughter': [T(61), T(71)], 'walking_tuba': [T(71), T(80)], 'silence2': [T(80), T(83)], 'solo': [T(83), T(101)],
                'charleston': [T(101), T(116)], 'muffled': [T(116), T(121.5)], 'title': [T(121), T(132)], 'piano_end': [T(132), DUR]},
       'gates_silent_peak': {f'{t0:.3f}-{t1:.3f}': float(np.abs(mix[int(t0 * SR) + 10:int(t1 * SR) - 10]).max()) for t0, t1, f in GATES},
       'rms_per_bar_db': [db(m[int(T(4 * i) * SR):int(T(4 * i + 4) * SR)]) for i in range(36)],
       'peak_dbfs': float(round(20 * np.log10(np.abs(mix).max() + 1e-9), 2)),
       'instruments': INST + ['banjo (core/audio/pluck.py, physical model)', 'kazoo (synthesised in score.py)'],
       'credits': S.credits(INST)}
json.dump(out, open(os.path.join(HERE, 'score.json'), 'w'), indent=1, ensure_ascii=False)
print('score.wav', round(DUR, 3), 's | peak', out['peak_dbfs'], 'dBFS | silences', out['gates_silent_peak'])
print('rms/bar', out['rms_per_bar_db'])
