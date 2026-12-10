"""Score, sound effects and mix for "The Rat Tail Bounty".

Music is written as MIDI (mido) and played by FluidSynth with the FluidR3 General MIDI
soundfont, so the instruments are real samples (koto, pizzicato strings, clarinet, bassoon,
tuba, trumpet, timpani, shanai...). Sound effects are synthesized with numpy and placed on
the exact frames where things happen in shots.js. Usage:

  python3 stories/rat-bounty/audio.py stories/rat-bounty/assets/timing.json \
      stories/rat-bounty/assets/vo.wav out_mix.wav
"""
import sys, os, json, subprocess, tempfile
import numpy as np, soundfile as sf
import mido
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
SF2 = '/usr/share/sounds/sf2/FluidR3_GM.sf2'
rng = np.random.default_rng(11)
timing = json.load(open(sys.argv[1]))
vo, vsr = sf.read(sys.argv[2], dtype='float32')
if vo.ndim > 1: vo = vo.mean(1)
OUT = sys.argv[3]
END = timing['duration']
D = END + 1.4   # the picture holds its last frame for a beat so the button can ring out
N = int(D * SR)

# ------------------------------------------------------------------ timeline (mirrors shots.js)
Ls = [l['s'] for l in timing['lines']]
WORDS = [[w for w in timing['words'] if w['line'] == i] for i in range(len(Ls))]
def wd(i, k): return WORDS[i][k]['s']
def cut(i): return Ls[i] - 0.08
B = [0, cut(1), cut(2), wd(2, 10) - 0.1, cut(3), cut(4), cut(5), cut(6), cut(7), wd(7, 5) - 0.06, cut(8), wd(8, 6) - 0.06, wd(8, 10) - 0.1, cut(9), cut(10),
     wd(10, 5) - 0.08, cut(11), wd(11, 5) - 0.08, cut(12), cut(13), cut(14), wd(14, 8) - 0.08, cut(15), cut(16), cut(17), cut(18), cut(19), cut(20), cut(21), END]
NAMES = ['hook', 'hanoi', 'proud', 'cutaway', 'prouder', 'buffet', 'toilet', 'plague', 'war', 'onrats', 'descend', 'hunt', 'pile', 'tally', 'swarm',
         'clever', 'poster', 'coin', 'counter', 'strange', 'spotting', 'notail', 'once', 'babies', 'snip', 'farm', 'cancel', 'cobra', 'ending']
S = {n: B[i] for i, n in enumerate(NAMES)}
LAST = WORDS[-1][-1]['e']

# ================================================================== MUSIC (MIDI -> FluidSynth)
class Song:
    def __init__(self): self.ev = []
    def prog(self, ch, program, t=0.0): self.ev.append((t, 0, mido.Message('program_change', channel=ch, program=program)))
    def cc(self, ch, ctl, val, t=0.0): self.ev.append((t, 0, mido.Message('control_change', channel=ch, control=ctl, value=int(np.clip(val, 0, 127)))))
    def note(self, ch, t, dur, pitch, vel=90):
        if t < 0: return
        self.ev.append((t, 1, mido.Message('note_on', channel=ch, note=int(pitch), velocity=int(np.clip(vel, 1, 127)))))
        self.ev.append((t + max(0.03, dur), -1, mido.Message('note_off', channel=ch, note=int(pitch), velocity=0)))
    def save(self, path):
        mid = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); mid.tracks.append(tr)
        tr.append(mido.MetaMessage('set_tempo', tempo=500000))  # 120 bpm -> 960 ticks per second
        last = 0
        for t, pri, msg in sorted(self.ev, key=lambda e: (e[0], e[1])):
            tick = int(round(t * 960)); msg.time = max(0, tick - last); last = tick; tr.append(msg)
        mid.save(path)

def render_midi(song, gain=0.5):
    with tempfile.TemporaryDirectory() as td:
        mp, wp = os.path.join(td, 's.mid'), os.path.join(td, 's.wav')
        song.save(mp)
        subprocess.run(['fluidsynth', '-ni', '-q', '-g', str(gain), '-r', str(SR), '-F', wp, SF2, mp], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        x, sr = sf.read(wp, dtype='float64')
    assert sr == SR, sr
    out = np.zeros((N, 2)); n = min(N, len(x)); out[:n] = x[:n]
    return out

BEAT = 0.5  # 120 bpm everywhere: every section restarts its own grid on a story beat
# channels
PIZZ, KOTO, CLAR, BSN, TUBA, TPT, STR, TIMP, XYL, DR, GLK, VIB, SHAN, TBN, FLT, MAR = range(16)
m = Song()
for ch, p in [(PIZZ, 45), (KOTO, 107), (CLAR, 71), (BSN, 70), (TUBA, 58), (TPT, 56), (STR, 44), (TIMP, 47), (XYL, 13), (GLK, 9), (VIB, 11), (SHAN, 111), (TBN, 57), (FLT, 73), (MAR, 12)]:
    m.prog(ch, p)
for ch in range(16):
    m.cc(ch, 7, 100); m.cc(ch, 91, 38); m.cc(ch, 10, 64)
m.cc(KOTO, 10, 50); m.cc(FLT, 10, 80); m.cc(CLAR, 10, 76); m.cc(MAR, 10, 44); m.cc(XYL, 10, 84); m.cc(TPT, 10, 70); m.cc(GLK, 10, 78)
m.cc(STR, 91, 70); m.cc(VIB, 91, 70); m.cc(SHAN, 91, 60)

# chords and roots (D major / D minor worlds)
CH = {'D': (62, 66, 69), 'G': (62, 67, 71), 'A': (61, 64, 69), 'Bm': (62, 66, 71), 'Em': (64, 67, 71),
      'Dm': (62, 65, 69), 'Gm': (62, 67, 70), 'A7': (61, 64, 67), 'C': (60, 64, 67), 'Bb': (62, 65, 70), 'F': (60, 65, 69)}
RT = {'D': (38, 45), 'G': (43, 38), 'A': (45, 40), 'Bm': (47, 42), 'Em': (40, 47), 'Dm': (38, 45), 'Gm': (43, 38), 'A7': (45, 40), 'C': (36, 43), 'Bb': (46, 41), 'F': (41, 36)}

def oompah(t0, t1, prog, vel=1.0, perc=True, bass_ch=PIZZ, beats_per_chord=4):
    """bouncy bed: bass on 1 & 3, off-beat chords on 2 & 4, claves + shaker."""
    k = 0
    while True:
        tt = t0 + k * BEAT
        if tt >= t1 - 0.02: break
        ch = prog[(k // beats_per_chord) % len(prog)]
        r1, r5 = RT[ch]
        b = k % 4
        if b in (0, 2): m.note(bass_ch, tt, BEAT * 0.8, r1 if b == 0 else r5, 92 * vel)
        else:
            for p in CH[ch]: m.note(PIZZ, tt, BEAT * 0.5, p, 64 * vel)
        if perc:
            m.note(DR, tt, 0.05, 70, 40 * vel)                      # maracas on every beat
            m.note(DR, tt + BEAT / 2, 0.05, 70, 28 * vel)
            if b in (1, 3): m.note(DR, tt, 0.05, 75, 58 * vel)        # claves on 2 & 4
        k += 1

def melody(ch, t0, t1, notes, vel=88, transpose=0, length=1.0):
    span = max(b + d for b, p, d in notes)
    rep = 0
    while True:
        base = t0 + rep * span * BEAT
        if base >= t1: break
        for b, p, d in notes:
            tt = base + b * BEAT
            if tt >= t1 - 0.05: break
            m.note(ch, tt, d * BEAT * length, p + transpose, vel)
        rep += 1

# main theme, D major pentatonic (D E F# A B) = "Hanoi 1902" (4 bars of 4/4)
THEME = [(0, 74, 0.5), (0.5, 74, 0.5), (1, 78, 0.5), (1.5, 81, 0.5), (2, 83, 0.75), (2.75, 81, 0.25), (3, 78, 1),
         (4, 76, 0.5), (4.5, 78, 0.5), (5, 81, 0.5), (5.5, 78, 0.5), (6, 76, 1), (7, 74, 1),
         (8, 74, 0.5), (8.5, 74, 0.5), (9, 78, 0.5), (9.5, 81, 0.5), (10, 86, 0.75), (10.75, 83, 0.25), (11, 81, 1),
         (12, 83, 0.5), (12.5, 81, 0.5), (13, 78, 0.5), (13.5, 76, 0.5), (14, 74, 2)]
PROG_T = ['D', 'A', 'Bm', 'G', 'D', 'A', 'G', 'D']

def gliss(ch, t, notes, step=0.045, vel=80, dur=0.4):
    for i, p in enumerate(notes): m.note(ch, t + i * step, dur, p, vel)

def gong(t, vel=100):
    m.note(DR, t, 2.0, 52, vel); m.note(TIMP, t, 1.5, 38, vel * 0.9)

def crash(t, vel=100): m.note(DR, t, 1.5, 49, vel)

def roll(t0, t1, note=38, v0=40, v1=110, rate=0.055, ch=DR):
    k = 0
    while t0 + k * rate < t1:
        f = (k * rate) / max(0.01, t1 - t0); m.note(ch, t0 + k * rate, 0.05, note, v0 + (v1 - v0) * f); k += 1

PENTA_UP = [62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86]

# ---- A1 hook (0 -> hanoi): theme on koto right away, pizz bed
oompah(0.0, S['hanoi'], PROG_T, vel=0.95)
melody(KOTO, 0.0, S['hanoi'] - 0.1, THEME, vel=92)
m.note(DR, 0.0, 0.5, 55, 70)                                         # splash on the very first frame
gliss(KOTO, S['hanoi'] - 0.38, PENTA_UP[3:], 0.035, 70)              # flourish into the city
# ---- A2 hanoi + ribbon (hanoi -> cutaway)
tCut = wd(2, 8) + 0.02
gong(S['hanoi'], 88)
oompah(S['hanoi'], tCut, PROG_T, vel=1.0)
melody(KOTO, S['hanoi'], S['proud'], THEME, vel=90)
melody(FLT, S['proud'], tCut - 0.05, THEME[:13], vel=78, transpose=12)
melody(KOTO, S['proud'], tCut - 0.05, THEME[:13], vel=84)
roll(tCut - 0.9, tCut - 0.02, 38, 30, 95)                            # drum roll before the snip
for i, p in enumerate([62, 66, 69, 74]): m.note(TPT, tCut + i * 0.09, 0.25 if i < 3 else 0.9, p + 12, 100)   # ta-ta-ta-DAAA
crash(tCut, 105); m.note(TIMP, tCut, 0.8, 38, 105)
# ---- A3 cutaway: keep going, then dive underground with a xylophone run
tUnder = wd(2, 15)
oompah(S['cutaway'], tUnder - 0.2, ['D', 'G', 'A', 'D'], vel=0.9)
melody(FLT, S['cutaway'], tUnder - 0.25, THEME[13:], vel=74, transpose=12)
for i, p in enumerate(reversed(PENTA_UP)): m.note(XYL, tUnder - 0.25 + i * 0.06, 0.2, p + 12, 85 - i * 3)
oompah(tUnder + 0.45, S['prouder'], ['Bm', 'Em', 'Bm', 'Em'], vel=0.7, perc=False, bass_ch=TUBA)
melody(BSN, tUnder + 0.45, S['prouder'] - 0.1, [(0, 59, 1), (1, 62, 0.5), (1.5, 64, 0.5), (2, 66, 1), (3, 64, 1)], vel=82)
# ---- prouder: pompous mock fanfare on "prouder"
tP = WORDS[3][4]['e'] + 0.02   # land the fanfare right after "prouder"
m.note(TUBA, S['prouder'] + 0.05, 0.4, 38, 96); m.note(TUBA, S['prouder'] + 0.45, 0.4, 45, 96)
for p in (50, 57, 62): m.note(TBN, tP, 1.2, p, 100)
for p in (62, 66, 69, 74): m.note(TPT, tP, 1.1, p + 12, 92)
m.note(TIMP, tP, 0.8, 38, 110); crash(tP, 95)
gliss(GLK, tP + 0.05, [86, 90, 93, 98], 0.06, 70, 1.0)
# ---- buffet: dark / warm / food
tWarm, tFood = wd(4, 2) - 0.12, wd(4, 5) - 0.12
m.note(CLAR, S['buffet'], tWarm - S['buffet'], 50, 70); m.note(STR, S['buffet'], tWarm - S['buffet'] + 0.2, 38, 60)
for p in (62, 66, 69, 73): m.note(VIB, tWarm, tFood - tWarm + 0.4, p, 70)
oompah(tFood, S['toilet'], ['D', 'G'], vel=0.9, beats_per_chord=2)
melody(MAR, tFood, S['toilet'], [(0, 74, 0.5), (0.5, 76, 0.5), (1, 78, 0.5), (1.5, 81, 0.5)], vel=85)
# ---- toilet: rattling suspense, POP, scream stab
tPop, tSee, tJump = wd(5, 3), wd(5, 9) + 0.12, wd(5, 10) + 0.05
k = 0
while S['toilet'] + k * 0.125 < tPop - 0.05:
    m.note(PIZZ, S['toilet'] + k * 0.125, 0.1, 50 if k % 2 == 0 else 51, 70); k += 1
crash(tPop, 90); m.note(TIMP, tPop, 0.5, 45, 100)
oompah(tPop + 0.25, tSee - 0.05, ['D', 'A'], vel=0.75, beats_per_chord=2)
for p in (50, 56, 62, 68): m.note(STR, tSee, 0.5, p, 120)            # dissonant stab on the scream
m.prog(STR, 55, tSee - 0.01); m.note(STR, tSee, 0.4, 62, 110); m.prog(STR, 44, tSee + 0.6)
roll(tSee + 0.05, S['plague'] - 0.05, 77, 50, 70, 0.09)             # frantic wood block
# ---- plague: tremolo strings, timpani pulse, low clarinet line (D minor)
m.note(STR, S['plague'], S['war'] - S['plague'] + 0.2, 38, 70); m.note(STR, S['plague'], S['war'] - S['plague'] + 0.2, 50, 62); m.note(STR, S['plague'] + 0.9, S['war'] - S['plague'] - 0.7, 53, 58)
for k in range(int((S['war'] - S['plague']) / BEAT)):
    m.note(TIMP, S['plague'] + k * BEAT, 0.3, 38 if k % 4 != 3 else 37, 62 + k * 3)
melody(CLAR, S['plague'] + 0.25, S['war'] - 0.1, [(0, 62, 1), (1, 65, 1), (2, 64, 0.5), (2.5, 62, 0.5), (3, 61, 1.5)], vel=80)
# ---- war: snare roll, SLAM, poster hit; "On rats." = tiny plink
tSlam, tWar = wd(7, 3), wd(7, 4)
roll(S['war'] + 0.05, tSlam - 0.03, 38, 35, 100)
m.note(TIMP, tSlam, 0.6, 38, 120); m.note(DR, tSlam, 0.3, 36, 120); crash(tSlam, 100)
m.prog(BSN, 55, tWar - 0.02)                                          # borrow a channel for the orchestra hit
for p in (50, 57, 62, 65): m.note(BSN, tWar, 0.6, p, 120)
m.prog(BSN, 70, tWar + 0.9)
m.note(TIMP, tWar, 0.8, 38, 120); crash(tWar, 120)
m.note(PIZZ, S['onrats'] + 0.22, 0.2, 86, 80); m.note(PIZZ, S['onrats'] + 0.42, 0.25, 81, 70)
# ---- hunt march (descend -> swarm): snare + tuba + trumpet, D minor, picardy major on 20,114
MARCH = [(0, 62, 0.75), (0.75, 62, 0.25), (1, 65, 0.5), (1.5, 69, 0.5), (2, 74, 1), (3, 72, 0.5), (3.5, 69, 0.5),
         (4, 70, 0.75), (4.75, 69, 0.25), (5, 67, 0.5), (5.5, 65, 0.5), (6, 64, 1), (7, 69, 1)]
tLand = wd(9, 9) + 0.15
t0 = S['descend']
k = 0
while t0 + k * BEAT < tLand - 0.02:
    tt = t0 + k * BEAT; b = k % 4
    if b in (0, 2): m.note(TUBA, tt, 0.35, 38 if b == 0 else 45, 92)
    m.note(DR, tt, 0.05, 38, 70 if b == 0 else 48); m.note(DR, tt + 0.25, 0.05, 38, 34); m.note(DR, tt + 0.375, 0.05, 38, 30)
    if b in (1, 3):
        for p in CH['Dm' if (k // 8) % 2 == 0 else 'A7']: m.note(PIZZ, tt, 0.2, p, 60)
    k += 1
melody(TPT, t0 + 0.02, S['hunt'], MARCH, vel=82)
m.cc(STR, 91, 90, S['hunt'] - 0.05)
melody(CLAR, S['hunt'], S['tally'], MARCH, vel=78, transpose=-12)        # in the sewer the tune goes low
melody(TPT, S['tally'], tLand - 0.05, MARCH, vel=86)
melody(FLT, S['tally'], tLand - 0.05, MARCH, vel=60, transpose=12)
roll(tLand - 0.8, tLand - 0.02, 38, 40, 110)
for p in (50, 57, 62, 66, 69, 74): m.note(TPT if p > 60 else TBN, tLand, 1.3, p + (12 if p > 60 else 0), 110)
m.note(TIMP, tLand, 1.0, 38, 120); crash(tLand, 115)
gliss(GLK, tLand + 0.1, [86, 90, 93, 98, 102], 0.05, 75, 1.0)
# ---- swarm: panic runs, then CLEVER tiptoe and idea ding
tSw = S['swarm'] + 0.25
for k in range(int((S['clever'] - tSw) / 0.07)):
    m.note(XYL, tSw + k * 0.07, 0.08, 72 + (k * 5) % 19, 80)
m.note(STR, tSw, S['clever'] - tSw, 50, 90); m.note(STR, tSw, S['clever'] - tSw, 56, 85)
roll(tSw, S['clever'] - 0.05, 38, 60, 100, 0.06)
tIdea = wd(10, 9) - 0.05
for k, p in enumerate([62, 66, 69, 66, 62, 66, 69, 74]):
    tt = S['clever'] + 0.1 + k * 0.25
    if tt < tIdea - 0.05: m.note(PIZZ, tt, 0.15, p, 74)
gliss(GLK, tIdea, [81, 86, 90, 93], 0.07, 85, 1.2)
# ---- bounty market (poster -> strange): the theme, busy and bright
oompah(S['poster'], S['strange'] - 0.03, PROG_T, vel=1.05)
for k in range(int((S['strange'] - S['poster']) / 0.25)):
    m.note(DR, S['poster'] + k * 0.25, 0.04, 69, 34 + (k % 2) * 16)    # cabasa 16ths
melody(KOTO, S['poster'], S['strange'] - 0.05, THEME, vel=94)
melody(TPT, S['coin'], S['strange'] - 0.05, THEME[:13], vel=70, transpose=0, length=0.6)
melody(MAR, S['poster'] + 4 * BEAT, S['strange'] - 0.05, [(0, 86, 0.5), (0.5, 81, 0.5), (1, 83, 0.5), (1.5, 78, 0.5)], vel=60)
crash(S['poster'] + 0.18, 85)
# ---- STRANGE: record scratch (sfx), silence, then a mystery motif on vibraphone
tStop = wd(13, 3)
tMy = S['strange'] + 0.55
MYST = [(0, 62, 1), (1, 69, 1), (2, 65, 1), (3, 64, 1), (4, 62, 2), (6, 61, 2)]
melody(VIB, tMy, S['once'], MYST, vel=70)
k = 0
while tMy + k * BEAT < S['once'] - 0.02:
    if k % 2 == 0: m.note(PIZZ, tMy + k * BEAT, 0.3, 38 if (k // 4) % 2 == 0 else 37, 72)
    k += 1
m.note(STR, S['spotting'], S['once'] - S['spotting'], 50, 46); m.note(STR, S['spotting'] + 1.0, S['once'] - S['spotting'] - 1.0, 57, 40)
m.note(CLAR, S['notail'] + 0.3, 1.2, 65, 70); m.note(CLAR, S['notail'] + 0.9, 0.6, 64, 70)
# ---- YOU SEE -> babies -> snip: sneaky groove (bassoon + walking pizz)
WALK = [38, 41, 43, 45, 46, 45, 43, 41]
SNEAK = [(0, 50, 0.5), (0.5, 53, 0.5), (1, 55, 0.5), (1.5, 56, 0.25), (1.75, 57, 0.75), (3, 53, 0.5), (3.5, 50, 0.5),
         (4, 48, 0.5), (4.5, 50, 0.5), (5, 53, 1), (6, 50, 2)]
tGroove = S['once']
k = 0
while tGroove + k * BEAT < S['farm'] - 0.02:
    tt = tGroove + k * BEAT
    m.note(PIZZ, tt, 0.35, WALK[k % 8], 84)
    m.note(DR, tt, 0.05, 42, 36 + (k % 2) * 14); m.note(DR, tt + 0.25, 0.05, 42, 22)
    if k % 4 == 2: m.note(DR, tt, 0.06, 37, 52)                         # side stick
    k += 1
melody(BSN, tGroove + 0.02, S['babies'], SNEAK, vel=88)
tBab, tTailB, tNew = wd(16, 5) - 0.1, wd(16, 9), wd(16, 12)
melody(GLK, S['babies'], S['snip'], [(0, 86, 1), (1, 90, 1), (2, 93, 1), (3, 90, 1)], vel=48)
for i in range(4): m.note(GLK, tTailB + i * 0.22, 0.8, [86, 90, 93, 98][i], 90)
for p in (74, 78, 81, 86): m.note(TPT, tNew, 0.5, p, 80)
melody(BSN, S['snip'], S['farm'] - 0.05, SNEAK, vel=86)
tSnip = wd(17, 3)
for p in CH['D']: m.note(PIZZ, tSnip, 0.15, p + 12, 110)
# ---- farm: rustic theme on koto + flute, marimba, claves
oompah(S['farm'], S['cancel'] - 0.05, ['D', 'G', 'A', 'D'], vel=0.9)
melody(KOTO, S['farm'], S['cancel'] - 0.1, THEME, vel=88)
melody(FLT, S['farm'] + 8 * BEAT, S['cancel'] - 0.1, THEME[13:], vel=70, transpose=12)
melody(MAR, S['farm'], S['cancel'] - 0.1, [(0, 62, 0.5), (0.5, 69, 0.5), (1, 66, 0.5), (1.5, 69, 0.5)], vel=56)
# ---- cancel: choke, trombone wah-wah
tRip = wd(19, 2) + 0.05
m.note(DR, S['cancel'], 0.1, 55, 60)
for i, (p, d) in enumerate([(57, 0.35), (56, 0.35), (55, 0.35), (54, 1.0)]):
    m.note(TBN, tRip + 0.12 + i * 0.36, d, p, 100)
# ---- cobra: low drone + timpani swell, snake-charmer phrase on shanai on "Cobra"
tCobra = wd(20, 5)
m.note(STR, S['cobra'], S['ending'] - S['cobra'] + 0.3, 38, 66); m.note(STR, S['cobra'], S['ending'] - S['cobra'] + 0.3, 45, 60)
roll(S['cobra'] + 0.4, tCobra - 0.03, 45, 25, 105, 0.06, ch=TIMP)
m.note(TIMP, tCobra, 0.8, 38, 115); m.note(DR, tCobra, 1.5, 52, 90)
CHARM = [(74, 0.18), (75, 0.18), (78, 0.18), (79, 0.36), (78, 0.18), (75, 0.18), (74, 0.6)]   # snake-charmer phrase
tt = tCobra + 0.05
for p, d in CHARM: m.note(SHAN, tt, d, p, 96); tt += d
# ---- ending: theme reprise, full band; "Not fewer rats" hit; button
tNot = wd(21, 10)
oompah(S['ending'], tNot - 0.12, PROG_T, vel=1.1)
melody(KOTO, S['ending'], tNot - 0.15, THEME, vel=96)
melody(TPT, S['ending'], tNot - 0.15, THEME, vel=74)
melody(FLT, S['ending'], tNot - 0.15, THEME, vel=62, transpose=12)
m.note(PIZZ, tNot + 0.12, 0.12, 50, 70)                                # one tiny pluck as he jumps; then silence for the punchline
tHit = LAST + 0.03
for p in (50, 57, 62, 66): m.note(TBN if p < 60 else TPT, tHit, 0.45, p + (12 if p > 60 else 0), 112)
crash(tHit, 110); m.note(TIMP, tHit, 0.6, 38, 118)
for k in range(7): m.note(XYL, tHit + 0.1 + k * 0.06, 0.08, 86 - k * 2, 70)
m.note(PIZZ, tHit + 0.55, 0.3, 86, 100); m.note(PIZZ, tHit + 0.73, 0.3, 81, 100)
m.note(PIZZ, tHit + 0.93, 0.5, 74, 110); m.note(TUBA, tHit + 0.93, 0.6, 38, 110); m.note(DR, tHit + 0.93, 0.3, 75, 90)

MUS = render_midi(m, 0.55)

# ================================================================== SFX
def lp(x, fc, order=2): return sosfilt(butter(order, min(fc, SR / 2 - 100) / (SR / 2), 'low', output='sos'), x)
def hp(x, fc, order=2): return sosfilt(butter(order, fc / (SR / 2), 'high', output='sos'), x)
def bp(x, lo, hi, order=2): return sosfilt(butter(order, [lo / (SR / 2), min(hi, SR / 2 - 100) / (SR / 2)], 'band', output='sos'), x)
def t_(dur): return np.arange(int(dur * SR)) / SR
def mx(*xs):
    """sum sounds of different lengths"""
    out = np.zeros(max(len(x) for x in xs))
    for x in xs: out[:len(x)] += x
    return out
def env(n, a=0.005, r=0.2, hold=0.0):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a - hold) / max(r, 1e-4))
def noise(dur): return rng.standard_normal(int(dur * SR))
def fade(x, a=0.01, r=0.05):
    n = len(x); t = np.arange(n) / SR; return x * np.minimum(1, t / a) * np.minimum(1, (n / SR - t) / r)
def sweep(f0, f1, dur, curve='exp'):
    t = t_(dur); f = f0 * (f1 / f0) ** (t / dur) if curve == 'exp' else f0 + (f1 - f0) * t / dur
    return np.sin(2 * np.pi * np.cumsum(f) / SR)

class Bus:
    def __init__(self): self.x = np.zeros((N + SR * 4, 2))
    def add(self, s, at, gain=1.0, pan=0.0):
        s = np.asarray(s, float).copy(); k1, k2 = min(len(s), int(0.002 * SR)), min(len(s), int(0.006 * SR))
        s[:k1] *= np.linspace(0, 1, k1); s[len(s) - k2:] *= np.linspace(1, 0, k2)   # no clicks at sound edges
        i = int(at * SR)
        if i < 0: s = s[-i:]; i = 0
        n = min(len(s), len(self.x) - i)
        if n <= 0: return
        g = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * 1.414 * gain
        self.x[i:i + n] += s[:n, None] * g[None, :]
    def out(self): return self.x[:N]

def reverb(x, rt=1.2, wet=0.3, seed=1):
    r = np.random.default_rng(seed); n = int(rt * SR); t = np.arange(n) / SR
    ir = r.standard_normal(n) * np.exp(-t * 6.9 / rt); ir = lp(ir, 5000); ir /= np.sqrt(np.sum(ir ** 2))
    return x * (1 - wet) + fftconvolve(x, ir)[:len(x)] * wet

# --- the sound palette
def ching(f=2350, dur=0.9):      # coin
    t = t_(dur); x = np.zeros(len(t))
    for r, a, d in [(1, 1, 7), (2.32, 0.6, 10), (3.95, 0.45, 13), (5.6, 0.25, 18)]: x += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d)
    x2 = np.zeros_like(x); k = int(0.07 * SR); x2[k:] = x[:-k] * 0.6
    return (x + x2) * 0.5
def kaching():                   # cash register: bell + coin rattle
    x = mx(ching(2900, 1.0), np.pad(ching(2100, 0.9), (int(0.05 * SR), 0)))
    rat = np.zeros(len(x))
    for k in range(8):
        i = int((0.02 + k * 0.025 + rng.uniform(0, 0.01)) * SR); s = ching(rng.uniform(3000, 4200), 0.12) * 0.3; rat[i:i + len(s)] += s[:len(rat) - i]
    return x * 0.7 + rat
def click(f=3500, dur=0.03): return bp(noise(dur), f * 0.6, f * 1.5) * env(int(dur * SR), 0.0005, 0.006)
def snip():
    a = click(4200, 0.04) * 1.2; b = (hp(noise(0.07), 3500) * env(int(0.07 * SR), 0.001, 0.02))
    x = np.zeros(int(0.18 * SR)); x[:len(a)] += a; i = int(0.05 * SR); x[i:i + len(b)] += b * 1.4
    j = int(0.06 * SR); s = sweep(5200, 3600, 0.1) * env(int(0.1 * SR), 0.001, 0.04) * 0.3; x[j:j + len(s)] += s
    return x
def slap(dur=0.18, fc=2600):
    x = lp(noise(dur), fc) * env(int(dur * SR), 0.001, 0.03); t = t_(dur)
    return x * 1.3 + np.sin(2 * np.pi * (140 * np.exp(-t * 20) + 60) * t) * np.exp(-t * 25) * 0.6
def thud(dur=0.5):
    t = t_(dur); f = 85 * np.exp(-t * 10) + 40
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) + lp(noise(dur), 700) * np.exp(-t * 28) * 0.7
def squeak(f0=None, dur=None, up=True):
    f0 = f0 or rng.uniform(2600, 3600); dur = dur or rng.uniform(0.07, 0.13); t = t_(dur)
    f = f0 * (1 + (0.35 if up else -0.25) * np.sin(np.pi * t / dur * 0.9)) * (1 + 0.04 * np.sin(2 * np.pi * 38 * t))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.25 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return x * np.sin(np.pi * t / dur) ** 0.7 * 0.5
def scurry(dur, rate=40, gain=1.0, squeaks=0.0):
    x = np.zeros(int(dur * SR))
    for _ in range(int(dur * rate)):
        i = int(rng.uniform(0, dur - 0.03) * SR); c = click(rng.uniform(1800, 5000), 0.02) * rng.uniform(0.3, 1); x[i:i + len(c)] += c
    for _ in range(int(dur * squeaks)):
        i = int(rng.uniform(0, max(0.01, dur - 0.15)) * SR); s = squeak() * rng.uniform(0.2, 0.6); x[i:i + len(s)] += s[:len(x) - i]
    return fade(x, 0.05, 0.1) * gain
def pop(f0=320, f1=1100, dur=0.07):
    return mx(sweep(f0, f1, dur) * env(int(dur * SR), 0.001, 0.025), click(2500, 0.01) * 0.5)
def boing(f0=180, dur=0.55, up=1.0):
    t = t_(dur); f = f0 * (1 + up * 0.9 * (t / dur)) * (1 + 0.28 * np.sin(2 * np.pi * 14 * t) * np.exp(-t * 4))
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * env(len(t), 0.003, dur * 0.4) * 0.6
def whoosh(dur=0.5, lo=300, hi=3000):
    """air rush whose brightness follows a smooth arc: three noise bands cross-faded by a moving centre"""
    n = int(dur * SR); x = noise(dur); t = np.arange(n) / SR
    fc = lo + (hi - lo) * np.sin(np.pi * t / dur) ** 2
    edges = np.geomspace(max(60, lo * 0.6), min(18000, hi * 1.6), 5)
    out = np.zeros(n)
    for a, b in zip(edges[:-1], edges[1:]):
        c = np.sqrt(a * b); w = np.exp(-((np.log(fc) - np.log(c)) ** 2) / (2 * 0.6 ** 2))
        out += bp(x, a, b, 2) * w
    return out * np.sin(np.pi * t / dur) ** 1.5 * 2.2
def slide_whistle(f0, f1, dur):
    t = t_(dur); f = f0 * (f1 / f0) ** (t / dur) * (1 + 0.012 * np.sin(2 * np.pi * 6 * t))
    return fade(np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.04 * hp(noise(dur), 3000), 0.02, 0.06) * 0.5
def clank(f=420, dur=0.7, bright=1.0):
    t = t_(dur); x = np.zeros(len(t))
    for r, a, d in [(1, 1, 6), (2.71, 0.7, 8), (4.53, 0.5 * bright, 11), (6.8, 0.3 * bright, 15), (9.1, 0.15 * bright, 20)]: x += a * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6)) * np.exp(-t * d)
    return (x * 0.5 + bp(noise(dur), 1500, 6000) * np.exp(-t * 40) * 0.5)
def rattle(dur, rate=22, f=520):
    x = np.zeros(int(dur * SR))
    for k in range(int(dur * rate)):
        i = int((k / rate + rng.uniform(0, 0.01)) * SR); c = clank(f * rng.uniform(0.95, 1.05), 0.12, 0.6) * rng.uniform(0.4, 0.8); x[i:i + len(c)] += c[:len(x) - i]
    return x
def rip(dur=0.45):
    x = bp(noise(dur), 900, 6000); t = t_(dur)
    crackle = (rng.uniform(0, 1, len(t)) < 0.02) * rng.uniform(0.5, 2.0, len(t))
    am = lp(crackle, 400) * 12 + 0.25
    return x * am * np.sin(np.pi * t / dur) ** 0.5 * 0.6
def chalk(dur=0.35):
    x = bp(noise(dur), 2500, 9000); t = t_(dur)
    sq = np.sin(2 * np.pi * rng.uniform(1700, 2600) * t + 3 * np.sin(2 * np.pi * 9 * t)) * 0.12
    return (x * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * rng.uniform(5, 9) * t))) + sq) * np.sin(np.pi * t / dur) * 0.35
def rustle(dur=0.4):
    x = hp(noise(dur), 2200); t = t_(dur)
    return x * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 9 * t))) * np.sin(np.pi * t / dur) * 0.5
def tap(f=1100, gain=1.0):
    return (bp(noise(0.06), f * 0.6, f * 1.7) * env(int(0.06 * SR), 0.001, 0.014) * 1.6 + thud(0.06) * 0.15) * gain
def steps(t0, n, interval, f=1000, gain=1.0, pan=0.0, bus=None):
    for k in range(n): (bus or sfx).add(tap(f * (1 + (k % 2) * 0.15), gain), t0 + k * interval + rng.uniform(-0.01, 0.01), 1.0, pan)
def hiss(dur=0.9):
    x = bp(noise(dur), 3500, 11000); t = t_(dur)
    return x * np.minimum(1, t / 0.08) * np.exp(-np.maximum(0, t - dur * 0.5) * 5) * 0.7
def ref_whistle(dur=0.45):
    t = t_(dur); f = 2900 * (1 + 0.03 * np.sign(np.sin(2 * np.pi * 32 * t)))
    return fade(np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.6 + bp(noise(dur), 2500, 4000) * 0.3, 0.01, 0.05)
def whistle_tune(t0, notes, gain=0.12, pan=0.2):
    for bo, p, d in notes:
        t = t_(d); f = 440 * 2 ** ((p - 69) / 12) * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t))
        sfx.add(fade(np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.05 * lp(noise(d), 4000), 0.03, 0.05), t0 + bo, gain, pan)
def scratch():
    t = t_(0.5); f = 1100 * (1 - t / 0.5) ** 2 + 110
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5 + bp(noise(0.5), 900, 5000) * 0.7
    return x * np.exp(-t * 3.5)
def claps(dur, n=10, rate=4.5):
    x = np.zeros(int(dur * SR))
    for c in range(n):
        ph = rng.uniform(0, 1 / rate); fc = rng.uniform(900, 2200); k = 0
        while ph + k / rate < dur - 0.05:
            i = int((ph + k / rate + rng.uniform(-0.015, 0.015)) * SR); s = bp(noise(0.03), fc * 0.6, fc * 2) * env(int(0.03 * SR), 0.0008, 0.007)
            x[i:i + len(s)] += s * rng.uniform(0.5, 1); k += 1
    t = np.arange(len(x)) / SR
    return x * np.minimum(1, t / 0.15) * np.minimum(1, (dur - t) / 0.6) * 0.5
def crickets(dur, f=4700, seed=0):
    t = t_(dur); r = np.random.default_rng(seed); car = np.sin(2 * np.pi * f * t)
    gate = (np.sin(2 * np.pi * 29 * t) > 0.3) * (np.sin(2 * np.pi * (1.4 + r.uniform(0, 0.4)) * t + r.uniform(0, 6)) > -0.1)
    return fade(car * lp(gate.astype(float), 200) * 0.5, 0.5, 0.5)
def chirp_bird():
    out = []
    for k in range(rng.integers(2, 5)):
        d = rng.uniform(0.05, 0.09); t = t_(d); f = rng.uniform(2800, 3600) + 1600 * np.sin(np.pi * t / d)
        out.append(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d)); out.append(np.zeros(int(rng.uniform(0.03, 0.06) * SR)))
    return np.concatenate(out) * 0.5
def water_flow(dur, fc=1100):
    x = lp(noise(dur), fc); t = np.arange(len(x)) / SR
    return fade(x * (0.7 + 0.3 * np.sin(2 * np.pi * 0.9 * t)), 0.4, 0.4)
def drip(f0=None):
    f0 = f0 or rng.uniform(700, 1300); t = t_(0.12); f = f0 * (1 + 2.2 * t / 0.12)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 32)
def room_tone(dur, hum=58):
    t = t_(dur); x = lp(noise(dur), 500) * 0.4 + np.sin(2 * np.pi * hum * t) * 0.05 + np.sin(2 * np.pi * 2 * hum * t) * 0.03
    fan = 0.75 + 0.25 * np.sin(2 * np.pi * 3.2 * t)   # ceiling fan blade pulse
    return fade(x * fan, 0.2, 0.2)
def street(dur):
    t = t_(dur); x = bp(noise(dur), 200, 1400) * 0.35 * (0.7 + 0.3 * np.sin(2 * np.pi * 0.17 * t))
    return fade(x, 0.3, 0.3)
def creak(dur=0.4, f=180):
    t = t_(dur); ff = f * (1 + 0.3 * np.sin(np.pi * t / dur)); saw = 2 * ((np.cumsum(ff) / SR) % 1) - 1
    am = (np.sin(2 * np.pi * 34 * t) > 0) * 1.0
    return bp(saw * lp(am, 300), 400, 2500) * np.sin(np.pi * t / dur) * 0.4
def gasp(dur=0.35):
    n = int(dur * SR); x = bp(noise(dur), 900, 4500); return x * np.linspace(0.3, 1, n) * env(n, 0.12, 0.06) * 0.6
def munch(dur):
    x = np.zeros(int(dur * SR)); k = 0
    while k * 0.11 < dur - 0.08:
        i = int((k * 0.11 + rng.uniform(0, 0.02)) * SR); s = bp(noise(0.05), 1500, 6000) * env(int(0.05 * SR), 0.001, 0.015) * rng.uniform(0.5, 1); x[i:i + len(s)] += s; k += 1
    return x
def snore(dur=1.2):
    t = t_(dur); f = 90 + 20 * np.sin(np.pi * t / dur)
    x = bp(noise(dur), 200, 900) * 0.5 + np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.15
    return lp(x, 900) * np.sin(np.pi * t / dur) ** 2 * 0.5
def steam(dur=0.8): return fade(hp(noise(dur), 3000) * 0.25, 0.2, 0.3)
def sparkle(n=4, f=5200):
    x = np.zeros(int((0.08 * n + 0.5) * SR))
    for k in range(n):
        i = int(k * 0.07 * SR); s = ching(f * (1 + 0.12 * k), 0.4) * 0.35; x[i:i + len(s)] += s
    return x
def ding(f=1760, dur=1.0): return ching(f, dur) * 0.8
def eek(dur=0.45):   # cartoon "EEEK": a shrill rising slide with a fast vibrato
    t = t_(dur); f = 1100 * (1.9 ** (np.minimum(1, t / 0.12))) * (1 + 0.035 * np.sin(2 * np.pi * 17 * t))
    return fade(np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.4 + 0.12 * np.sin(4 * np.pi * np.cumsum(f) / SR), 0.01, 0.1)
def plunk(f=160):
    t = t_(0.35); return mx(np.sin(2 * np.pi * np.cumsum(f * (1 + 0.5 * np.exp(-t * 30))) / SR) * np.exp(-t * 12), click(900, 0.02) * 0.4) * 0.8

sfx = Bus()
amb = Bus()

# ---- ambience beds (sit under everything, scene by scene)
def bed(fn, a, b, gain, **kw):
    s = fn(b - a + 0.5, **kw); amb.add(fade(s, 0.15, 0.35), a - 0.1, gain)
office_scenes = [('hook', 'hanoi'), ('plague', 'onrats'), ('tally', 'swarm'), ('coin', 'strange'), ('cancel', 'ending'), ('ending', None)]
for a, b in office_scenes:
    tb = S[b] if b else END + 0.4
    bed(room_tone, S[a], tb, 0.10)
for a, b in [('hanoi', 'cutaway'), ('cutaway', 'prouder'), ('war', 'onrats'), ('descend', 'hunt'), ('pile', 'tally'), ('swarm', 'clever'), ('poster', 'coin')]:
    bed(street, S[a], S[b] if b != 'prouder' else wd(2, 15), 0.10)
for a, b in [('prouder', 'toilet'), ('hunt', 'pile'), ('onrats', 'descend')]:
    s = water_flow(S[b] - S[a] + 0.4, 900); amb.add(reverb(s, 1.4, 0.4), S[a] - 0.05, 0.16)
for i in range(4): amb.add(reverb(drip(), 1.4, 0.5), S['prouder'] + 0.3 + i * 0.6 + rng.uniform(0, 0.2), 0.12, rng.uniform(-0.6, 0.6))
for i in range(5): amb.add(chirp_bird(), S['hanoi'] + 0.4 + i * 0.55 + rng.uniform(0, 0.2), 0.10, rng.uniform(-0.7, 0.7))
for i in range(6): amb.add(chirp_bird(), S['farm'] + 0.3 + i * 0.6 + rng.uniform(0, 0.2), 0.10, rng.uniform(-0.7, 0.7))
night = (S['strange'], S['farm'])
amb.add(crickets(night[1] - night[0] + 0.4, 4700, 1), night[0] + 0.6, 0.035, 0.5)
amb.add(crickets(night[1] - night[0] + 0.4, 5100, 2), night[0] + 0.9, 0.03, -0.5)

# ---- hook
take, drop = 0.7, 1.25
tPay = wd(0, 4); tPeople = wd(0, 5); tSo = wd(0, 9) - 0.06; tFarm = wd(0, 12)
sfx.add(click(3000, 0.04), take, 0.5, -0.2)                          # tongs grab the tail
sfx.add(rustle(0.25), take + 0.1, 0.3, -0.2)
sfx.add(mx(drip(500) * 0.8, click(1200, 0.03) * 0.5), drop + 0.08, 0.5, -0.3)  # tail plops into the jar
sfx.add(ching(), tPay + 0.15, 0.5, 0.1); sfx.add(sparkle(3), tPay + 0.15, 0.25, 0.1)
sfx.add(whoosh(0.6, 400, 2500), tPeople + 0.1, 0.25, -0.4)            # pull back to the queue
sfx.add(whoosh(0.35, 600, 3500), tSo - 0.12, 0.2, 0)
sfx.add(rattle(0.35, 26, 900), tSo + 0.1, 0.18, -0.3)                  # bamboo cage rattles
sfx.add(squeak(3200), tFarm + 0.1, 0.35, -0.3); sfx.add(ding(2637, 0.8), tFarm + 0.25, 0.3, -0.3)  # wink ting
sfx.add(kaching(), tFarm + 0.12, 0.25, 0.3)
# ---- hanoi
sfx.add(clank(1700, 0.5, 0.3) * 0.6, S['hanoi'] + 0.55, 0.22, 0.4); sfx.add(clank(1700, 0.5, 0.3) * 0.6, S['hanoi'] + 0.72, 0.18, 0.4)  # rickshaw bell
for k in range(10): sfx.add(tap(700, 0.6), S['hanoi'] + 0.2 + k * 0.24, 0.35, 0.3)   # puller's feet
sfx.add(creak(1.6, 130) * 0.5, S['hanoi'] + 0.3, 0.15, 0.3)                           # wheels
# ---- proud: snip of the ribbon, confetti, applause
sfx.add(snip(), tCut, 0.8, 0.1); sfx.add(pop(400, 1400, 0.08), tCut + 0.02, 0.35)
sfx.add(sparkle(6, 4500), tCut + 0.05, 0.25, 0.2)
sfx.add(claps(S['cutaway'] - tCut + 0.6, 12), tCut + 0.08, 0.55)
# ---- cutaway: the camera dives underground
sfx.add(whoosh(1.2, 200, 1500), tUnder - 0.3, 0.4, 0)
sfx.add(lp(thud(0.8), 400), tUnder + 0.75, 0.25)
tEyes = S['prouder'] - 0.75
sfx.add(pop(800, 1600, 0.05), tEyes, 0.25); sfx.add(pop(800, 1600, 0.05), tEyes + 0.06, 0.2)
sfx.add(click(2200, 0.02), S['prouder'] - 0.3, 0.3); sfx.add(click(2200, 0.02), S['prouder'] - 0.24, 0.3)  # blink
# ---- prouder
for i in range(3): sfx.add(squeak(2600 + i * 300, 0.12, up=False), S['prouder'] + 0.25 + i * 0.2, 0.25, -0.2 + i * 0.25)
sfx.add(sparkle(5), tP + 0.05, 0.3)
# ---- buffet
sfx.add(pop(1400, 2200, 0.05), S['buffet'] + 0.15, 0.22); sfx.add(pop(1400, 2200, 0.05), S['buffet'] + 0.2, 0.2)  # eyes glint
sfx.add(steam(tFood - tWarm + 0.2), tWarm, 0.35, 0.3); sfx.add(snore(0.9), tWarm + 0.05, 0.4, 0.2)
for i in range(3):
    land = tFood + 0.12 + i * 0.1
    sfx.add(boing(260 + i * 60, 0.3), land - 0.3, 0.3, -0.3 + i * 0.3); sfx.add(squeak(), land - 0.25, 0.25, -0.3 + i * 0.3)
sfx.add(munch(S['toilet'] - tFood - 0.4), tFood + 0.45, 0.35, 0.1)
# ---- toilet
sfx.add(rattle(tPop - S['toilet'] - 0.05, 18, 700), S['toilet'] + 0.08, 0.45, 0.25)
sfx.add(pop(220, 700, 0.12) * 1.3, tPop, 0.8, 0.2); sfx.add(clank(380, 0.6, 0.5), tPop + 0.02, 0.4, 0.2)
sfx.add(drip(900), tPop + 0.05, 0.3, 0.2); sfx.add(drip(1200), tPop + 0.12, 0.25, 0.2)
sfx.add(squeak(3000, 0.15), tPop + 0.25, 0.4, 0.2)
tWide = wd(5, 8) - 0.05
sfx.add(whoosh(0.35, 600, 3500), tWide - 0.12, 0.2)
sfx.add(eek(0.55), tSee, 0.4, -0.2)
sfx.add(boing(170, 0.5), tJump, 0.4, -0.2); sfx.add(creak(0.45, 210), tJump + 0.34, 0.45, -0.2)
sfx.add(squeak(3400, 0.1), tSee + 0.35, 0.3, 0.3); sfx.add(squeak(3600, 0.1), tSee + 0.55, 0.25, 0.3)
# ---- plague
tSpread, tTerr = wd(6, 3), wd(6, 6) - 0.05
sfx.add(rustle(0.5), S['plague'] - 0.12, 0.2, 0.2)
for k in range(6): sfx.add(lp(drip(rng.uniform(300, 500)), 1500), tSpread + k * 0.22, 0.2, rng.uniform(-0.3, 0.3))   # ink blots
sfx.add(squeak(3100, 0.12), tTerr - 0.3, 0.35, 0.3); sfx.add(boing(300, 0.3), tTerr + 0.05, 0.3, 0.3)
sfx.add(gasp(0.4), tTerr + 0.12, 0.45, -0.1); sfx.add(rustle(0.4), tTerr + 0.1, 0.3)
# ---- war
sfx.add(thud(0.7) * 1.4, tSlam, 0.9); sfx.add(rattle(0.25, 30, 1500) * 0.5, tSlam + 0.02, 0.3, 0.3)
sfx.add(slap(0.2, 3500), tWar, 0.6, 0.3); sfx.add(boing(200, 0.45), tWar + 0.02, 0.35, 0.3)
sfx.add(squeak(2400, 0.2, up=True), S['onrats'] + 0.15, 0.4)
# ---- descend
tSend, tDown = wd(8, 1), wd(8, 5)
sfx.add(ref_whistle(0.4), tSend, 0.25, -0.3)
steps(S['descend'] + 0.15, 9, 0.21, 900, 0.8, -0.3)
sfx.add(slide_whistle(1400, 420, 0.55), tDown - 0.05, 0.16, 0.1); sfx.add(clank(300, 0.4, 0.4), tDown + 0.45, 0.18, 0.1)
# ---- hunt (reverberant sewer)
hb = Bus()
dur_h = S['pile'] - S['hunt'] + 0.6
hb.add(whoosh(0.35, 500, 3000), 0.1, 0.35); hb.add(whoosh(0.35, 500, 3000), 0.95, 0.45)
hb.add(scurry(dur_h, 40, 0.7, squeaks=5), 0, 0.45)
h = hb.out()[:int(dur_h * SR)]
sfx.add(reverb(h[:, 0], 1.5, 0.45, 3), S['hunt'], 0.7, -0.6); sfx.add(reverb(h[:, 1], 1.6, 0.45, 4), S['hunt'], 0.7, 0.6)
# ---- pile: a rat tossed every 0.42 s, landing with a soft thud and a squeak
k = 0
while S['pile'] + 0.3 + k / 2.4 < S['tally'] - 0.1:
    tt = S['pile'] + 0.3 + k / 2.4
    sfx.add(mx(lp(thud(0.18), 900) * 0.8, slap(0.08, 1800) * 0.4), tt, 0.35, rng.uniform(-0.3, 0.3))
    if k % 2 == 0: sfx.add(squeak(), tt + 0.02, 0.18, rng.uniform(-0.4, 0.4))
    k += 1
sfx.add(gasp(0.3), S['pile'] + 0.8, 0.25, 0.4)
# ---- tally: chalk writing, the big number lands
for k in range(int((tLand - S['tally'] - 0.3) / 0.38)):
    sfx.add(chalk(rng.uniform(0.2, 0.32)), S['tally'] + 0.25 + k * 0.38, 0.4, -0.2)
sfx.add(chalk(0.6), tLand + 0.1, 0.4, -0.2)                       # circling the number
sfx.add(ding(2093, 1.2), tLand, 0.25)
# ---- swarm
tSwPop = S['swarm'] + 0.25
sfx.add(lp(clank(350, 0.9, 0.8), 2500) * 1.2, tSwPop, 0.4); sfx.add(whoosh(0.6, 300, 2000), tSwPop, 0.22)
sfx.add(lp(scurry(S['clever'] - tSwPop + 0.3, 80, 1.0, squeaks=6), 3500), tSwPop + 0.05, 0.45)
sfx.add(boing(160, 0.5), tSwPop + 0.1, 0.35, 0.3); sfx.add(eek(0.35) * 0.6, tSwPop + 0.15, 0.25, 0.3)
# ---- clever
for k in range(4): sfx.add(click(1400, 0.02), S['clever'] + 0.2 + k * 0.32, 0.2)   # thinking ticks
sfx.add(mx(ding(1568, 1.2), ding(2349, 1.0) * 0.6), tIdea, 0.35); sfx.add(sparkle(4), tIdea + 0.05, 0.2)
# ---- poster: slap it up, the crowd runs in
tSlapP = S['poster'] + 0.18
sfx.add(slap(0.2, 3000), tSlapP, 0.7, -0.3); sfx.add(rustle(0.3), tSlapP + 0.05, 0.3, -0.3)
for c in range(6): steps(S['poster'] + 0.35 + c * 0.07, 6, 0.18, rng.uniform(800, 1300), 0.5, rng.uniform(-0.6, 0.6))
sfx.add(whoosh(0.7, 400, 3000), S['poster'] + 0.4, 0.25, 0.4)
# ---- coin
tLandC = wd(11, 9)
sfx.add(whoosh(0.45, 900, 5000), tLandC - 0.45, 0.25, -0.2)
sfx.add(ching(2500), tLandC, 0.6); sfx.add(pop(500, 1500, 0.07), tLandC + 0.06, 0.3); sfx.add(kaching(), tLandC + 0.2, 0.3, 0.2)
# ---- counter
tSlapC, tPush, tSign, tTail, tDrop = S['counter'] + 0.25, wd(12, 3), wd(12, 8) - 0.1, wd(12, 10), wd(12, 11) + 0.1
sfx.add(slap(0.22, 2000) * 1.3, tSlapC, 0.8, -0.1)
sfx.add(creak(0.5, 300) * 0.6 + rustle(0.5) * 0.4, tPush + 0.25, 0.4, 0.1)            # stick shoves the rat
sfx.add(boing(220, 0.5), tSign, 0.35, 0.2); sfx.add(clank(900, 0.3, 0.3) * 0.4, tSign, 0.2, 0.2)
sfx.add(click(3000, 0.04), tTail - 0.2, 0.4); sfx.add(drip(520) * 0.8, tDrop, 0.4, -0.3); sfx.add(ching(2700, 0.6), tDrop + 0.1, 0.3)
# ---- strange: scratch, whistle, stop
sfx.add(scratch(), S['strange'], 0.55)
whistle_tune(S['strange'] + 0.1, [(0, 84, 0.22), (0.26, 88, 0.22), (0.52, 86, 0.3)], 0.12)
sfx.add(click(700, 0.05) * 1.5, tStop, 0.4); steps(S['strange'] + 0.1, 3, 0.32, 800, 0.6, 0.2)
# ---- spotting / notail
tAll = wd(14, 4); tNo = wd(14, 9)
for i in range(5): sfx.add(squeak(rng.uniform(2800, 3800), 0.1), S['spotting'] + 0.6 + i * 0.45, 0.22, rng.uniform(-0.6, 0.6))
sfx.add(gasp(0.35), tAll + 0.45, 0.35, 0.2)
sfx.add(squeak(3300, 0.18), S['notail'] + 0.1, 0.4)                                     # "hi!"
sfx.add(whoosh(0.4, 600, 3500), tNo - 0.1, 0.3); sfx.add(boing(320, 0.35), tNo + 0.25, 0.35)
# ---- once
tOnce = wd(15, 7)
sfx.add(ching(2350, 0.9), tOnce - 0.05, 0.45); sfx.add(pop(600, 1200, 0.06), tOnce + 0.25, 0.25)
# ---- babies
tMom = wd(16, 2) - 0.05
sfx.add(pop(300, 900, 0.08), tMom, 0.4, -0.2)
for i in range(4): sfx.add(pop(500 + i * 150, 1300 + i * 250, 0.06), tBab + i * 0.12, 0.35, -0.3 + i * 0.2)
for i in range(4): sfx.add(boing(300 + i * 70, 0.3, up=1.2), tTailB + i * 0.22, 0.28, -0.3 + i * 0.2); sfx.add(sparkle(2, 5000 + i * 300), tTailB + i * 0.22, 0.15, -0.3 + i * 0.2)
sfx.add(kaching(), tNew + 0.05, 0.4, 0.1)
# ---- snip
tLet, tGo = wd(17, 7), wd(17, 10)
sfx.add(snip(), tSnip, 0.85); sfx.add(squeak(3600, 0.12), tSnip + 0.05, 0.35)
sfx.add(scurry(0.7, 30, 0.8, squeaks=2), tLet + 0.25, 0.45, 0.3)
sfx.add(plunk(140), tGo + 0.25, 0.45, 0.4); sfx.add(squeak(3000, 0.1), tGo, 0.25, 0.4)
# ---- farm
tSkip, tFarmC = wd(18, 1), wd(18, 7) - 0.1
sfx.add(whoosh(0.7, 300, 2200), tSkip, 0.35, 0.2); sfx.add(lp(thud(0.3), 800), tSkip + 0.75, 0.3, 0.4)
sfx.add(whoosh(1.2, 200, 1200), tFarmC, 0.2)
sfx.add(rattle(1.4, 10, 1100) * 0.5, tFarmC + 0.4, 0.2, 0.3)
for i in range(7): sfx.add(squeak(), tFarmC + 0.5 + i * 0.18 + rng.uniform(0, 0.1), 0.16, rng.uniform(-0.6, 0.6))
# ---- cancel
sfx.add(lp(rip(0.5), 3500), tRip, 0.25); sfx.add(rustle(0.4), tRip + 0.45, 0.3, -0.3); sfx.add(rustle(0.4), tRip + 0.5, 0.3, 0.3)
# ---- cobra: chalk, hiss on "Cobra"
for k in range(int((tCobra - S['cobra'] - 0.3) / 0.4)): sfx.add(chalk(rng.uniform(0.2, 0.3)), S['cobra'] + 0.2 + k * 0.4, 0.35, 0.2)
sfx.add(hiss(1.0), tCobra + 0.1, 0.5, -0.1)
# ---- ending
tTails, tGet, tWink = wd(21, 4), wd(21, 8), wd(21, 12) + 0.15
sfx.add(rustle(0.5), tTails - 0.3, 0.3); sfx.add(rustle(0.6), tGet, 0.4)
for k in range(5): sfx.add(drip(rng.uniform(450, 650)) * 0.6, tGet + 0.1 + k * 0.09, 0.25, rng.uniform(-0.4, 0.4))   # tails spill out
sfx.add(scurry(D - LAST - 0.2, 110, 1.0, squeaks=10), LAST + 0.05, 0.7)     # the flood once the line has landed
sfx.add(lp(boing(170, 0.5), 1200), tNot + 0.15, 0.2, -0.2); sfx.add(eek(0.4) * 0.7, LAST + 0.1, 0.25, -0.2)
sfx.add(ding(2637, 0.9), tWink, 0.35, 0.3)
# camera-cut whooshes (soft), skipping cuts that already have a hard sound
for n in ['hanoi', 'cutaway', 'buffet', 'plague', 'descend', 'tally', 'poster', 'coin', 'counter', 'spotting', 'notail', 'once', 'babies', 'snip', 'farm', 'cobra', 'ending']:
    sfx.add(whoosh(0.3, 700, 3800), S[n] - 0.12, 0.10, 0)

# ================================================================== MIX
vo48 = np.interp(np.arange(int(len(vo) * SR / vsr)) / SR, np.arange(len(vo)) / vsr, vo)
v = np.zeros(N); v[:min(N, len(vo48))] = vo48[:N]
v = hp(v, 75, 2)
# gentle presence lift + de-ess-free compression of the narration
v = v + bp(v, 2500, 5000) * 0.18
e = np.abs(v); win = int(0.03 * SR); e = np.convolve(e, np.ones(win) / win, mode='same')
thr = np.percentile(e[e > 1e-4], 85)
g = np.where(e > thr, (thr / np.maximum(e, 1e-9)) ** (1 - 1 / 2.5), 1.0)
g = np.convolve(g, np.ones(int(0.02 * SR)) / int(0.02 * SR), mode='same')
v = v * g
V = np.stack([v, v], 1)
# sidechain ducking from the narration
e = np.abs(v); win = int(0.05 * SR); e = np.convolve(e, np.ones(win) / win, mode='same')
speech = e > np.percentile(e, 40) * 0.6 + 1e-4
duck = 1 - 0.55 * np.clip(e / (np.percentile(e[e > 1e-4], 60) + 1e-9), 0, 1)
duck = np.convolve(duck, np.ones(int(0.15 * SR)) / int(0.15 * SR), mode='same')
M = MUS.copy(); M[:, 0] = hp(M[:, 0], 60, 2); M[:, 1] = hp(M[:, 1], 60, 2)
M = M * duck[:, None]
X = sfx.out(); X[:, 0] = hp(X[:, 0], 40, 2); X[:, 1] = hp(X[:, 1], 40, 2)
X = X * (0.55 + 0.45 * duck[:, None])
A = amb.out() * (0.75 + 0.25 * duck[:, None])
def rms(x): return np.sqrt(np.mean(x ** 2) + 1e-12)
vr = rms(V[speech])
M *= (vr * 10 ** (-16 / 20)) / rms(M[speech])
X *= (vr * 10 ** (-12 / 20)) / rms(X[speech])
A *= (vr * 10 ** (-27 / 20)) / max(1e-9, rms(A[speech]))
print('levels vs voice (speech):  music %.1f dB  sfx %.1f dB  amb %.1f dB' % tuple(20 * np.log10(rms(x[speech]) / vr) for x in (M, X, A)))
print('music in gaps vs voice: %.1f dB' % (20 * np.log10(rms(M[~speech]) / vr)))
mix = V + M + X + A
fo = int(0.35 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix = mix / max(np.max(np.abs(mix)), 1e-6) * 0.9
sf.write(OUT, mix.astype(np.float32), SR)
sf.write(OUT.replace('.wav', '_music.wav'), (M / max(1e-6, np.max(np.abs(M))) * 0.9).astype(np.float32), SR)
sf.write(OUT.replace('.wav', '_sfx.wav'), ((X + A) / max(1e-6, np.max(np.abs(X + A))) * 0.9).astype(np.float32), SR)
print('wrote', OUT, '%.2f s' % (len(mix) / SR))
