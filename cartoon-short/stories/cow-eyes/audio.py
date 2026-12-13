"""Score, sound effects and mix for "Eyes on Their Butts" (Okavango Delta, Botswana).

Music is written as MIDI (mido) and played by FluidSynth with the FluidR3 General MIDI
soundfont: a bright marimba / kalimba / guitar groove for the daytime, sneaky pizzicato and
bassoon for the hunts, low strings and timpani for the night, nylon guitar for the warm
turn, horns and choir for the ending. Sound effects are synthesized with numpy and placed on
the frames where things happen in shots.js. Usage:

  python3 stories/cow-eyes/audio.py stories/cow-eyes/assets/timing.json \
      stories/cow-eyes/assets/vo.wav out_mix.wav
"""
import sys, os, json, subprocess, tempfile
import numpy as np, soundfile as sf
import mido
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
SF2 = '/usr/share/sounds/sf2/FluidR3_GM.sf2'
rng = np.random.default_rng(23)
timing = json.load(open(sys.argv[1]))
vo, vsr = sf.read(sys.argv[2], dtype='float32')
if vo.ndim > 1: vo = vo.mean(1)
OUT = sys.argv[3]
END = timing['duration']
D = END + 1.4   # the picture holds its last frame so the closing chord can ring
N = int(D * SR)

# ------------------------------------------------------------------ timeline (mirrors shots.js)
Ls = [l['s'] for l in timing['lines']]
WORDS = [[w for w in timing['words'] if w['line'] == i] for i in range(len(Ls))]
def wd(i, k): return WORDS[i][k]['s']
def we(i, k): return WORDS[i][k]['e']
def cut(i): return Ls[i] - 0.08
B = [0, cut(1), cut(2), wd(3, 4) - 0.08, cut(4), wd(4, 4) - 0.06, wd(4, 8) - 0.06, cut(5), cut(6), wd(6, 6) - 0.1, cut(7), cut(8), wd(8, 6) - 0.08, cut(9), cut(10),
     wd(11, 3) - 0.08, cut(12), cut(13), cut(14), wd(14, 4) - 0.06, wd(14, 9) - 0.08, wd(14, 16) - 0.06, cut(15), wd(16, 0) - 0.08, cut(17), wd(17, 6) - 0.15,
     cut(18), cut(19), wd(19, 8) - 0.08, cut(20), wd(20, 6) - 0.08, END]
NAMES = ['hook', 'mocker', 'delta', 'night', 'dawn', 'shoot', 'poison', 'vanish', 'neil', 'noticed', 'bino', 'turn', 'stare', 'busted', 'ambush', 'spotted', 'idea',
         'test', 'eyesCow', 'crossCow', 'check', 'plainCow', 'tally', 'zero', 'butt1', 'butt2', 'twist', 'rifle', 'cubs', 'final', 'save']
assert len(B) == len(NAMES) + 1
S = {n: B[i] for i, n in enumerate(NAMES)}
ENDS = {n: B[i + 1] for i, n in enumerate(NAMES)}
LAST = WORDS[-1][-1]['e']

# story events, same formulas as shots.js
tPaint, tBack, tButt0 = wd(0, 4), wd(0, 6) - 0.05, wd(0, 8)
tHa, tPoint, tScared, tButtM = wd(1, 0), wd(1, 3), wd(1, 6), wd(1, 9)
tDelta = wd(3, 2) - 0.12
tLeap = wd(3, 6) - 0.2; tLand = tLeap + 0.42; tEyes = S['night'] + 0.12; tBlink = S['night'] + 0.36
tFought = wd(4, 2)
tBang = wd(4, 5)
tPois = wd(4, 9)
POOFS = [wd(5, 2) - 0.05, wd(5, 3), wd(5, 4) - 0.02, wd(5, 5) + 0.12]
tNeil = wd(6, 4)
tStrange = wd(6, 8)
tPan, tImp = wd(7, 4) - 0.1, wd(7, 6)
tTurn, tAround = wd(8, 3), wd(8, 4)
tRight = wd(8, 7)
tJust, tGave = wd(9, 3), wd(9, 4)
tSur = wd(11, 2)
tSpot, tUs, tQuit = wd(11, 6), wd(11, 8), wd(11, 9)
tLook = wd(12, 6); tIns = wd(12, 7) - 0.05; tDoodleEnd = wd(12, 10)
tTag1, tTag2 = wd(13, 4) - 0.08, wd(13, 7) - 0.08
tCheck, tPaintW = wd(14, 11), wd(14, 15)
tNothing = wd(14, 20)
t15, t4 = wd(15, 0), wd(15, 5)
tZero = wd(16, 2)
tStop = S['butt2'] - 0.45
tButt2 = wd(17, 9)
tTwist = wd(18, 3)
tDown = S['rifle'] + 0.55; tPat = wd(19, 5)
tWink = wd(20, 5) + 0.12
tLions = wd(20, 12)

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

BEAT = 0.5   # 120 bpm; every section starts its own grid on a story beat
EIGHTH = BEAT / 2
MAR, KAL, GTR, BASS, PIZZ, FLT, STR, GLK, TPT, DR, TBN, TUBA, TIMP, XYL, VIB, BSN = range(16)
m = Song()
for ch, p in [(MAR, 12), (KAL, 108), (GTR, 25), (BASS, 33), (PIZZ, 45), (FLT, 75), (STR, 48), (GLK, 9), (TPT, 56), (TBN, 57), (TUBA, 58), (TIMP, 47), (XYL, 13), (VIB, 11), (BSN, 70)]:
    m.prog(ch, p)
for ch in range(16):
    m.cc(ch, 7, 100); m.cc(ch, 91, 40); m.cc(ch, 10, 64); m.cc(ch, 1, 0)
for ch, pan in [(MAR, 46), (KAL, 80), (GTR, 92), (FLT, 72), (XYL, 84), (VIB, 50), (BSN, 56), (TPT, 74), (TBN, 54), (PIZZ, 58), (GLK, 78)]: m.cc(ch, 10, pan)
for ch, rv in [(STR, 80), (VIB, 72), (KAL, 58), (GLK, 66), (FLT, 62), (BSN, 50)]: m.cc(ch, 91, rv)

# root-position triads for arpeggios, and bass roots
CH = {'G': (55, 59, 62), 'C': (60, 64, 67), 'D': (62, 66, 69), 'Em': (52, 55, 59), 'Am': (57, 60, 64), 'Bm': (59, 62, 66)}
RT = {'G': 43, 'C': 48, 'D': 50, 'Em': 40, 'Am': 45, 'Bm': 47}

def groove(t0, t1, prog, vel=1.0, grid=None, half=False, mar=True, gtr=True, bass=True, perc=True, kick=False, clave=True, conga=True):
    """the day band: interlocking marimba, off-beat guitar, bouncy bass, shaker / congas / clave."""
    g0 = t0 if grid is None else grid
    k = int(np.ceil((t0 - g0) / EIGHTH - 1e-6))
    while True:
        tt = g0 + k * EIGHTH
        if tt >= t1 - 0.03: break
        bar, e = k // 8, k % 8
        ch = prog[((k // 4) if half else bar) % len(prog)]
        r, th, f = CH[ch]; rt = RT[ch]
        acc = 1.0 if e in (0, 3, 6) else 0.7
        if mar: m.note(MAR, tt, 0.22, [r, f, r + 12, f, th + 12, f, r + 12, f][e], 80 * vel * acc)
        if gtr and e % 2 == 1:
            for p in (th + 12, f + 12, r + 24): m.note(GTR, tt, 0.11, p, 50 * vel)
        if bass:
            bl = {0: (rt, 0.4), 3: (rt + 7, 0.2), 4: (rt, 0.34), 6: (rt + 7, 0.2), 7: (rt + 12, 0.18)}
            if e in bl: m.note(BASS, tt, bl[e][1], bl[e][0], 90 * vel)
        if perc:
            m.note(DR, tt, 0.04, 70, (28 if e % 2 == 0 else 44) * vel)
            if conga:
                cg = {2: (63, 60), 3: (62, 42), 6: (63, 54), 7: (64, 60)}
                if e in cg: m.note(DR, tt, 0.05, cg[e][0], cg[e][1] * vel)
            if clave and e in ((0, 3, 6) if bar % 2 == 0 else (2, 4)): m.note(DR, tt, 0.04, 75, 48 * vel)
            if kick and e in (0, 4): m.note(DR, tt, 0.08, 36, 72 * vel)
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

def gliss(ch, t, notes, step=0.045, vel=80, dur=0.4):
    for i, p in enumerate(notes): m.note(ch, t + i * step, dur, p, vel)
def crash(t, vel=100, note=49): m.note(DR, t, 1.5, note, vel)
def roll(t0, t1, note=38, v0=40, v1=110, rate=0.055, ch=DR):
    k = 0
    while t0 + k * rate < t1:
        f = (k * rate) / max(0.01, t1 - t0); m.note(ch, t0 + k * rate, 0.05, note, v0 + (v1 - v0) * f); k += 1
def chord(ch, t, dur, notes, vel):
    for p in notes: m.note(ch, t, dur, p, vel)

# main theme, G major pentatonic: 4 bars over G D C D
THEME = [(0, 67, 0.5), (0.5, 71, 0.5), (1, 74, 0.5), (1.5, 76, 0.5), (2, 74, 1), (3, 71, 1),
         (4, 69, 0.5), (4.5, 71, 0.5), (5, 74, 0.5), (5.5, 71, 0.5), (6, 69, 1), (7, 67, 1),
         (8, 67, 0.5), (8.5, 71, 0.5), (9, 74, 0.5), (9.5, 76, 0.5), (10, 79, 1), (11, 76, 1),
         (12, 74, 0.5), (12.5, 76, 0.5), (13, 74, 0.5), (13.5, 71, 0.5), (14, 69, 0.5), (14.5, 71, 0.5), (15, 67, 1)]
PROG_T = ['G', 'D', 'C', 'D']
# the tiptoe: walking pizzicato + a bassoon line in E minor
WALK = [40, 43, 45, 47, 48, 47, 45, 43]
SNEAK = [(0, 52, 0.25), (0.5, 52, 0.25), (1, 55, 0.5), (1.5, 54, 0.5), (2, 52, 1), (3, 47, 0.5), (3.5, 50, 0.5),
         (4, 52, 0.25), (4.5, 52, 0.25), (5, 57, 0.5), (5.5, 55, 0.5), (6, 54, 0.5), (6.5, 50, 0.5), (7, 52, 1)]
def sneak(t0, t1, vel=1.0, mel=True, bongo=True):
    k = 0
    while t0 + k * BEAT < t1 - 0.02:
        tt = t0 + k * BEAT
        m.note(PIZZ, tt, 0.2, WALK[k % 8], 82 * vel)
        if bongo:
            m.note(DR, tt + EIGHTH, 0.04, 60 if k % 2 else 61, 40 * vel)
            m.note(DR, tt, 0.03, 70, 22 * vel)
        k += 1
    if mel: melody(BSN, t0 + 0.01, t1, SNEAK, vel=84 * vel)

# ---- 0 HOOK: the band starts on frame 1 with the kalimba tune; it stops dead on "butts"
m.note(DR, 0.0, 0.8, 55, 60)
groove(0.0, tButt0 - 0.03, PROG_T, vel=0.8, gtr=False)
melody(KAL, 0.0, tButt0 - 0.05, THEME, vel=84)
gliss(GLK, tBack - 0.02, [79, 83, 86, 91, 95], 0.04, 56)                 # the pull-back reveal
# no reaction hit on 'butts': the mocker's laugh is the reaction, and a tuba there covered the hook's key word
# ---- 1 MOCKER: a bouncy oompah under the farmer's laugh; it stops for his punchline
t0 = S['mocker'] + 0.06
groove(t0, tButtM - 0.04, ['G', 'C', 'D', 'G'], vel=0.72, bass=False, clave=False)
k = 0
while t0 + k * BEAT < tButtM - 0.06:
    m.note(TUBA, t0 + k * BEAT, 0.22, [43, 50][k % 2], 84); k += 1
# ---- 2 DELTA: timpani swell, then the band opens up over the aerial
roll(S['delta'] - 0.45, S['delta'] - 0.02, 43, 30, 96, 0.05, ch=TIMP)
crash(S['delta'], 92); m.note(TIMP, S['delta'], 0.6, 40, 108)
groove(S['delta'] + 0.02, S['night'] - 0.04, ['Em', 'C', 'G', 'D'], vel=0.85, half=True, kick=True)
for i, (ch, notes) in enumerate([('Em', (52, 59, 64)), ('C', (52, 60, 67)), ('G', (55, 62, 67))]):
    chord(STR, S['delta'] + 0.02 + i * 1.0, 1.0 if i < 2 else S['night'] - S['delta'] - 2.05, notes, 70)
melody(FLT, S['delta'] + 0.04, S['night'] - 0.05, [(0, 76, 1), (1, 74, 0.5), (1.5, 71, 0.5), (2, 72, 1.5), (3.5, 71, 0.5), (4, 67, 1)], vel=60)
gliss(GLK, tDelta + 0.02, [91, 95, 98], 0.05, 60)
# ---- 3 NIGHT: the band drops out: low strings, a heartbeat, two eyes glint... the leap, the brawl
chord(STR, S['night'], tLeap - S['night'] + 0.1, (40, 47), 70)
for k, dt in enumerate([0.05, 0.2, 0.55, 0.7]): m.note(TIMP, S['night'] + dt, 0.25, 40, 60 if k % 2 == 0 else 46)
m.note(VIB, tEyes + 0.02, 0.8, 83, 64); m.note(VIB, tEyes + 0.1, 0.8, 88, 56)
chord(STR, tLeap, 0.18, (40, 47, 52), 104)   # short and low: it lands on 'kept'
m.note(TIMP, tLeap, 0.4, 40, 118)   # no cymbal: it would sit on 'kept'
k = 0
while tLand + k * 0.045 < S['dawn'] - 0.06:
    m.note(XYL, tLand + k * 0.045, 0.05, 72 + (k * 7) % 17, 44); k += 1
roll(tLand, S['dawn'] - 0.06, 38, 36, 62, 0.05)
for tt in (tLand, tLand + 0.3, tLand + 0.55): m.note(DR, tt, 0.3, 57, 78)
# ---- 4 DAWN: a sad little 'wah' at the empty bell... then he gets angry: war drums
m.note(TBN, S['dawn'] + 0.06, 0.24, 58, 58); m.note(TBN, S['dawn'] + 0.32, 0.38, 57, 56)
tMad = tFought + 0.05
m.note(TIMP, tMad, 0.35, 40, 112); m.note(TUBA, tMad, 0.3, 28, 104); m.note(TUBA, tMad, 0.3, 40, 90)
chord(STR, tMad, 0.25, (52, 59, 64), 72)   # 'fought back' is spoken over it
for dt, p in [(0.13, 41), (0.25, 41), (0.38, 43), (0.5, 41)]: m.note(DR, tMad + dt, 0.1, p, 50)
roll(S['shoot'] - 0.02, tBang - 0.03, 38, 40, 108, 0.05)
# ---- 5 SHOOT: BANG. A stab, then she bolts (the xylophone tumbles down)
crash(tBang, 100); m.note(TIMP, tBang, 0.5, 40, 127); m.note(TBN, tBang, 0.3, 40, 112); m.note(TUBA, tBang, 0.3, 28, 112)
for i, p in enumerate(range(84, 58, -2)): m.note(XYL, tBang + 0.22 + i * 0.03, 0.05, p, 78)
# ---- 6 POISON: a villain bassoon creeping down; a sickly vibraphone shimmer when it glows
m.note(STR, S['poison'], S['vanish'] - S['poison'], 40, 54)
for i, p in enumerate([52, 51, 50, 49]): m.note(BSN, S['poison'] + 0.08 + i * 0.26, 0.24, p, 70)
m.note(PIZZ, S['poison'] + 0.08, 0.2, 40, 66); m.note(PIZZ, S['poison'] + 0.34, 0.2, 40, 58)
tGlow = tPois + 0.15
for dt, p, v in [(0, 70, 62), (0.05, 76, 56), (0.35, 70, 48), (0.4, 76, 42)]: m.note(VIB, tGlow + dt, 0.8, p, v)
# ---- 7 VANISH: every lion poofs on a falling kalimba note; the cub left alone gets a sad oboe
chord(STR, S['vanish'], S['neil'] - S['vanish'] - 0.05, (52, 59, 66), 52)
for tt, p in zip(POOFS, [83, 79, 76, 71]): m.note(KAL, tt, 0.6, p, 84)
m.prog(BSN, 68, S['vanish'] + 0.2)
for dt, p, d in [(0.0, 67, 0.2), (0.19, 66, 0.2), (0.37, 64, 0.3)]: m.note(BSN, POOFS[3] + 0.16 + dt, d, p, 78)
m.prog(BSN, 70, S['neil'] + 0.3)
# ---- 8 NEIL: bright again: the theme, a little fanfare for his name
groove(S['neil'] + 0.04, S['noticed'] - 0.04, PROG_T, vel=0.8)
melody(KAL, S['neil'] + 0.04, S['noticed'] - 0.06, THEME, vel=88)
tTagN = tNeil - 0.1
gliss(GLK, tTagN + 0.3, [91, 95, 98], 0.05, 44)   # a trumpet ta-da here covered his name
# ---- 9 NOTICED: tiptoe pizzicato; "strange" gets a wobbly augmented chord
k = 0
while S['noticed'] + 0.04 + k * BEAT < tStrange - 0.05:
    tt = S['noticed'] + 0.04 + k * BEAT; m.note(PIZZ, tt, 0.15, [55, 62, 59, 62][k % 4], 64); m.note(DR, tt + EIGHTH, 0.03, 70, 26); k += 1
gliss(GLK, S['noticed'] + 0.1, [86, 91], 0.05, 52)
chord(VIB, tStrange, 1.0, (67, 71, 75), 72); m.note(PIZZ, tStrange, 0.3, 40, 82)
# ---- 10-11 BINO + TURN: the sneak... stops dead when the impala lifts its head
sneak(S['bino'] + 0.02, tTurn - 0.04, vel=0.9)
chord(STR, tTurn, tRight - tTurn, (71, 76), 48)
for k in range(int((tRight - tTurn - 0.1) / 0.5)):
    tt = tTurn + 0.05 + k * 0.5; m.note(TIMP, tt, 0.2, 40, 56 + k * 5); m.note(TIMP, tt + 0.16, 0.2, 40, 42 + k * 5)
# ---- 12 STARE: the crash zoom lands on a big low DUN
tDun = tRight + 0.1
# short, so it is gone before "at it."
m.note(TIMP, tDun, 0.3, 40, 92); m.note(TUBA, tDun, 0.3, 28, 108); m.note(TBN, tDun, 0.24, 40, 100); m.note(TPT, tDun, 0.22, 52, 84)
m.note(STR, tDun + 0.15, tGave - tDun - 0.15, 76, 26)
# ---- 13 BUSTED: hold... then a sad trombone as she gives up
m.note(STR, S['busted'], tGave - S['busted'], 71, 28)
# wah-wah-wah softly under "gave up.", then the long waaah in the breath after it
tUp = we(9, 5)
for i, p in enumerate([55, 54, 53]): m.note(TBN, tGave + 0.02 + i * 0.17, 0.15, p, 56)
m.note(TBN, tUp + 0.02, 0.3, 52, 88); m.cc(TBN, 1, 90, tUp + 0.08); m.cc(TBN, 1, 0, tUp + 0.45)
# ---- 14 AMBUSH: "You see" - the explainer sneak; "surprise" is a pizzicato stab and a bongo flam
sneak(S['ambush'] + 0.04, tSur - 0.03, vel=0.85)
chord(PIZZ, tSur, 0.2, (52, 55, 59, 64), 104); m.note(DR, tSur, 0.05, 60, 88); m.note(DR, tSur + 0.03, 0.05, 61, 78)
# ---- 15 SPOTTED: she peeks (soft sneak) -> SPOTLIGHT stab -> she sinks: tuba bwomp
sneak(S['spotted'] + 0.04, tSpot - 0.04, vel=0.6, mel=False)
chord(STR, tSpot, 0.35, (52, 58, 64), 114); chord(TPT, tSpot, 0.3, (70, 76), 98)
m.note(TIMP, tSpot, 0.4, 40, 114); crash(tSpot, 78)
chord(STR, tSpot + 0.3, tQuit - tSpot - 0.3, (58, 64), 44)
m.note(TUBA, tQuit + 0.04, 0.12, 40, 92); m.note(TUBA, tQuit + 0.17, 0.12, 35, 88)   # done before 'So what if...'
# ---- 16 IDEA: campfire. Vibraphone ripples; the bulb lights with a glockenspiel run; "what if..." on kalimba
k = 0
ARP = [55, 59, 62, 66, 62, 59]
tArp = we(12, 0) + 0.02   # the ripples start after "So"
while tArp + k * EIGHTH < tLook - 0.12:
    m.note(VIB, tArp + k * EIGHTH, 0.5, ARP[k % 6] + 12, 50); k += 1
tBulb = tLook - 0.1
gliss(GLK, tBulb, [79, 83, 86, 91, 95, 98], 0.045, 58)
chord(STR, tBulb, S['test'] - tBulb, (55, 62, 71), 50)
for dt, p, d in [(0.0, 74, 0.35), (0.38, 76, 0.35), (0.76, 79, 0.6)]: m.note(KAL, tIns + 0.05 + dt, d, p, 76)
chord(VIB, tIns + 0.05, 0.9, (60, 64, 67, 71), 46)
chord(VIB, tDoodleEnd, 0.8, (62, 66, 69), 48)
# ---- 17-21 TEST + LINE-UP: the full band and the theme (montage), lighter for the line-up
t0 = S['test'] + 0.02
crash(t0, 84); m.note(TIMP, t0, 0.4, 43, 98)
groove(t0, S['eyesCow'] - 0.02, PROG_T, vel=0.82)
melody(KAL, t0, S['eyesCow'] - 0.05, THEME, vel=88)
m.note(GLK, tTag1, 0.4, 91, 70); m.note(GLK, tTag2, 0.4, 95, 70)
groove(S['eyesCow'], tNothing - 0.03, PROG_T, vel=0.78, grid=t0, gtr=True, kick=False)
melody(KAL, S['eyesCow'] + 0.02, tNothing - 0.05, [(0, 79, 0.5), (1, 74, 0.5), (2, 76, 0.5), (3, 71, 0.5)], vel=58)
for i in range(3): m.note(GLK, S['eyesCow'] + 0.15 + i * 0.1, 0.4, 91 + i * 4, 64)
m.note(VIB, tCheck, 0.4, 71, 60); m.note(VIB, tCheck + 0.12, 0.4, 75, 56)
m.note(GLK, tPaintW, 0.4, 91, 48)
m.note(PIZZ, tNothing + 0.06, 0.3, 40, 96)                           # deadpan plunk... then crickets
# ---- 22 TALLY: a counting pulse; each number lands on a low stab
k = 0
while S['tally'] + 0.02 + k * EIGHTH < tZero - 1.2:
    m.note(PIZZ, S['tally'] + 0.02 + k * EIGHTH, 0.1, 52 if k % 4 else 40, 46 + (k % 2) * 10); k += 1
chord(STR, S['tally'], tZero - S['tally'] - 0.8, (40, 47), 46)
t15n, t4n = t15 + 0.75, t4 + 0.3
chord(STR, t15n, 0.3, (40, 52, 55, 59), 92); m.note(TIMP, t15n, 0.4, 40, 100)
chord(STR, t4n, 0.25, (47, 59, 62), 80); m.note(TIMP, t4n, 0.3, 47, 88)
m.note(VIB, t4 + 0.4, 0.6, 71, 52); m.note(VIB, t4 + 0.45, 0.6, 75, 48)
# ---- 23 ZERO: a snare roll under "With eyes?"; it stops for "Zero." and the band hits in the breath after it
tZ1 = we(16, 2) + 0.02
roll(tZero - 1.15, tZero - 0.06, 38, 24, 72)
m.note(TIMP, tZ1, 0.25, 43, 104)   # the hit has 0.45 s before 'So yes.'
chord(TPT, tZ1, 0.24, (67, 71, 74, 79), 108); chord(TBN, tZ1, 0.24, (55, 62), 104); m.note(TUBA, tZ1, 0.24, 31, 106)
gliss(GLK, tZ1 + 0.04, [86, 91, 95, 98, 103], 0.035, 54, 0.25)
# ---- 24-25 BUTT1/2: night creep -> she freezes (stab) -> trembling strings -> "butt": bwah
sneak(we(17, 1) + 0.02, tStop - 0.03, vel=0.65, mel=False)   # after "So yes."
chord(STR, tStop, 0.22, (64, 70), 104)
chord(STR, tStop + 0.2, tButt2 - tStop - 0.2, (64, 70), 42)
tBwah = we(17, 9) + 0.02
m.note(TIMP, tBwah, 0.4, 40, 108); m.note(TUBA, tBwah, 0.3, 40, 98); m.note(TBN, tBwah, 0.3, 52, 94)
# ---- 26 TWIST: letterbox... a low drone and a timpani swell. Under "twist" itself only a sub-bass DOOM;
#      the brass stab lands in the breath after the word and is gone before "Every cow..."
tTw1 = we(18, 3) + 0.02
chord(STR, S['twist'] + 0.02, tTw1 - S['twist'] + 0.15, (40, 47), 60)
roll(tTwist - 0.6, tTwist - 0.02, 40, 20, 90, 0.05, ch=TIMP)
m.note(TIMP, tTwist, 0.5, 40, 104); m.note(TUBA, tTwist, 0.4, 28, 110)
chord(TBN, tTw1, 0.2, (40, 47, 52), 114); chord(TPT, tTw1, 0.17, (55, 59), 98); m.note(TUBA, tTw1, 0.22, 40, 112); m.note(TIMP, tTw1, 0.3, 40, 112)
# ---- 27-28 RIFLE + CUBS: warm. Nylon guitar picking, strings, a kalimba tune; twinkles for the cubs
m.prog(GTR, 24, S['twist'])
WARM = ['G', 'D', 'Em', 'C']
t0 = S['rifle'] + 0.02
k = 0
while t0 + k * EIGHTH < S['final'] - 0.03:
    ch = WARM[(k // 4) % 4]; r, th, f = CH[ch]
    m.note(GTR, t0 + k * EIGHTH, 0.6, [RT[ch], th, f, r + 12][k % 4], 66 if k % 4 == 0 else 52)
    if k % 4 == 0: chord(STR, t0 + k * EIGHTH, 1.0, CH[ch], 50)
    k += 1
melody(KAL, t0, S['final'] - 0.02, [(0, 71, 1), (1, 69, 0.5), (1.5, 67, 0.5), (2, 74, 1.5), (3.5, 71, 0.5), (4, 76, 1), (5, 74, 1), (6, 72, 1)], vel=74)
m.note(GLK, tPat + 0.35, 0.4, 91, 62); m.note(GLK, tPat + 0.43, 0.5, 96, 56)
for i, p in enumerate([86, 91, 88, 93]): m.note(GLK, S['cubs'] + 0.15 + i * 0.25, 0.4, p, 42)
# ---- 29-30 FINAL + SAVE: the theme comes home and climbs to a high G on "lions"; horns and choir join
tEnd = we(20, 12) + 0.02          # the closing chord waits for the last word, "lions.", to finish
G0 = tEnd - 6.5 * BEAT
END_MEL = [(0, 67, 0.5), (0.5, 71, 0.5), (1, 74, 0.5), (1.5, 76, 0.5), (2, 79, 1), (3, 76, 1), (4, 74, 0.5), (4.5, 76, 0.5), (5, 72, 0.5)]
for b, p, d in END_MEL:
    m.note(KAL, G0 + b * BEAT, d * BEAT, p, 76)
    if G0 + b * BEAT > S['save']: m.note(FLT, G0 + b * BEAT, d * BEAT, p + 12, 36)   # the high doubling waits for the last shot
groove(max(G0, S['final'] + 0.01), tEnd - 0.03, ['G', 'Em', 'C', 'D'], vel=0.9, grid=G0, half=True, kick=False)
m.prog(TPT, 60, S['save'] - 0.01); m.prog(FLT, 52, S['save'] - 0.01)
groove(S['save'], tEnd - 0.03, ['G', 'Em', 'C', 'D'], vel=0.4, grid=G0, half=True, mar=False, gtr=False, bass=False, kick=True, clave=False)
for b, p, d, v in [(4, 64, 1.5, 70), (5.5, 66, 0.25, 44)]: m.note(TPT, G0 + b * BEAT, d * BEAT, p, v)
for b, p, d, v in [(4, 48, 1.5, 66), (5.5, 50, 0.25, 44)]: m.note(TBN, G0 + b * BEAT, d * BEAT, p, v)
chord(FLT, G0 + 4 * BEAT, 1.5 * BEAT, (60, 64, 67), 56); chord(FLT, G0 + 5.5 * BEAT, 0.25 * BEAT, (62, 66, 69), 40)
chord(STR, G0 + 4 * BEAT, 1.5 * BEAT, (48, 60, 64, 67), 58); chord(STR, G0 + 5.5 * BEAT, 0.25 * BEAT, (50, 62, 66, 69), 42)   # a quick pickup, clear of 'lions.'
roll(tEnd - 0.55, tEnd - 0.02, 43, 20, 50, 0.05, ch=TIMP)
RING = D - tEnd - 0.1
chord(STR, tEnd, RING, (43, 55, 59, 62, 67, 71), 92); chord(FLT, tEnd, RING, (59, 62, 67, 71), 90)
chord(TPT, tEnd, RING * 0.8, (55, 62, 67), 98); chord(TUBA, tEnd, RING * 0.8, (31, 43), 100); m.note(BASS, tEnd, 1.2, 31, 100)
m.note(KAL, tEnd, 1.6, 79, 100); m.note(TIMP, tEnd, 1.0, 43, 120); crash(tEnd, 96)
gliss(GLK, tEnd + 0.05, [79, 83, 86, 91, 95, 98], 0.05, 72, 0.8)
tBtn = D - 0.95
m.note(KAL, tBtn, 0.4, 79, 86); m.note(KAL, tBtn + 0.14, 0.6, 86, 90); m.note(PIZZ, tBtn + 0.14, 0.3, 43, 90); m.note(DR, tBtn + 0.14, 0.05, 75, 60)

MUS = render_midi(m, 0.55)

# ================================================================== SFX
def lp(x, fc, order=2): return sosfilt(butter(order, min(fc, SR / 2 - 100) / (SR / 2), 'low', output='sos'), x)
def hp(x, fc, order=2): return sosfilt(butter(order, fc / (SR / 2), 'high', output='sos'), x)
def bp(x, lo, hi, order=2): return sosfilt(butter(order, [lo / (SR / 2), min(hi, SR / 2 - 100) / (SR / 2)], 'band', output='sos'), x)
def t_(dur): return np.arange(int(dur * SR)) / SR
def mx(*xs):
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
def pad(x, sec): return np.concatenate([np.zeros(int(sec * SR)), x])

class Bus:
    def __init__(self): self.x = np.zeros((N + SR * 4, 2))
    def add(self, s, at, gain=1.0, pan=0.0):
        s = np.asarray(s, float).copy(); k1, k2 = min(len(s), int(0.002 * SR)), min(len(s), int(0.006 * SR))
        s[:k1] *= np.linspace(0, 1, k1); s[len(s) - k2:] *= np.linspace(1, 0, k2)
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

# --- the palette
def ching(f=2350, dur=0.9):
    t = t_(dur); x = np.zeros(len(t))
    for r, a, d in [(1, 1, 7), (2.32, 0.6, 10), (3.95, 0.45, 13), (5.6, 0.25, 18)]: x += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d)
    x2 = np.zeros_like(x); k = int(0.07 * SR); x2[k:] = x[:-k] * 0.6
    return (x + x2) * 0.5
def ding(f=1760, dur=1.0): return ching(f, dur) * 0.8
def click(f=3500, dur=0.03): return bp(noise(dur), f * 0.6, f * 1.5) * env(int(dur * SR), 0.0005, 0.006)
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
def pop(f0=320, f1=1100, dur=0.07):
    return mx(sweep(f0, f1, dur) * env(int(dur * SR), 0.001, 0.025), click(2500, 0.01) * 0.5)
def boing(f0=180, dur=0.55, up=1.0):
    t = t_(dur); f = f0 * (1 + up * 0.9 * (t / dur)) * (1 + 0.28 * np.sin(2 * np.pi * 14 * t) * np.exp(-t * 4))
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * env(len(t), 0.003, dur * 0.4) * 0.6
def whoosh(dur=0.5, lo=300, hi=3000):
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
def rustle(dur=0.4):
    x = hp(noise(dur), 2200); t = t_(dur)
    return x * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 9 * t))) * np.sin(np.pi * t / dur) * 0.5
def grass_step(dur=0.3):   # a paw pushing through dry grass: softer, lower than rustle
    x = bp(noise(dur), 900, 6000); t = t_(dur)
    return x * (0.3 + 0.7 * np.abs(np.sin(2 * np.pi * 7 * t))) * np.sin(np.pi * t / dur) ** 1.5 * 0.45
def tap(f=1100, gain=1.0):
    return (bp(noise(0.06), f * 0.6, f * 1.7) * env(int(0.06 * SR), 0.001, 0.014) * 1.6 + thud(0.06) * 0.15) * gain
def whistle_tune(bus, t0, notes, gain=0.12, pan=0.2):
    for bo, p, d in notes:
        t = t_(d); f = 440 * 2 ** ((p - 69) / 12) * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t))
        bus.add(fade(np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.05 * lp(noise(d), 4000), 0.03, 0.05), t0 + bo, gain, pan)
def crickets(dur, f=4700, seed=0):
    t = t_(dur); r = np.random.default_rng(seed); car = np.sin(2 * np.pi * f * t)
    gate = (np.sin(2 * np.pi * 29 * t) > 0.3) * (np.sin(2 * np.pi * (1.4 + r.uniform(0, 0.4)) * t + r.uniform(0, 6)) > -0.1)
    return fade(car * lp(gate.astype(float), 200) * 0.5, 0.3, 0.3)
def chirp_bird():
    out = []
    for k in range(rng.integers(2, 5)):
        d = rng.uniform(0.05, 0.09); t = t_(d); f = rng.uniform(2800, 3600) + 1600 * np.sin(np.pi * t / d)
        out.append(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d)); out.append(np.zeros(int(rng.uniform(0.03, 0.06) * SR)))
    return np.concatenate(out) * 0.5
def munch(dur):
    x = np.zeros(int(dur * SR)); k = 0
    while k * 0.11 < dur - 0.08:
        i = int((k * 0.11 + rng.uniform(0, 0.02)) * SR); s = bp(noise(0.05), 1500, 6000) * env(int(0.05 * SR), 0.001, 0.015) * rng.uniform(0.5, 1); x[i:i + len(s)] += s; k += 1
    return x
def snore(dur=1.2):
    t = t_(dur); f = 90 + 20 * np.sin(np.pi * t / dur)
    x = bp(noise(dur), 200, 900) * 0.5 + np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.15
    return lp(x, 900) * np.sin(np.pi * t / dur) ** 2 * 0.5
def steam(dur=0.8): return fade(hp(noise(dur), 3000) * 0.25, 0.02, 0.3)
def sparkle(n=4, f=5200):
    x = np.zeros(int((0.08 * n + 0.5) * SR))
    for k in range(n):
        i = int(k * 0.07 * SR); s = ching(f * (1 + 0.12 * k), 0.4) * 0.35; x[i:i + len(s)] += s
    return x
def drip(f0=None):
    f0 = f0 or rng.uniform(700, 1300); t = t_(0.12); f = f0 * (1 + 2.2 * t / 0.12)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 32)
def gasp(dur=0.35):
    n = int(dur * SR); x = bp(noise(dur), 900, 4500); return x * np.linspace(0.3, 1, n) * env(n, 0.12, 0.06) * 0.6

# new for this film
def moo(dur=0.8, f0=118, bend=0.35, bright=1.0):
    """cartoon cow: a nasal 'mmm' opening into 'ooo', the pitch rising then sagging"""
    t = t_(dur); u = t / dur
    f = f0 * (1 + bend * np.sin(np.pi * np.minimum(1, u * 1.25)) - 0.12 * u) * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t))
    ph = np.cumsum(f) / SR; src = 2 * (ph % 1) - 1
    closed = lp(src, 350, 2)
    opened = bp(src, 260, 520, 2) + bp(src, 600, 1100, 2) * 0.55 * bright + bp(src, 2300, 3200, 2) * 0.06 * bright
    op = np.clip((u - 0.08) / 0.25, 0, 1)
    return (closed * (1 - op) + opened * op) * env(len(t), 0.05, dur * 0.25, hold=dur * 0.5) * 0.9
def roar(dur=0.6, f0=110, rough=1.0):
    t = t_(dur); u = t / dur
    f = f0 * (0.75 + 0.55 * np.sin(np.pi * np.minimum(1, u * 1.1)))
    ph = np.cumsum(f) / SR; saw = 2 * (ph % 1) - 1
    am = 1 + 0.7 * rough * np.sin(2 * np.pi * 33 * t + 2.5 * np.sin(2 * np.pi * 9 * t))
    x = (bp(saw, 140, 1100) * 0.9 + bp(noise(dur), 250, 2600) * 0.55 * rough) * am
    return x * np.sin(np.pi * np.minimum(1, u * 1.15)) ** 0.5 * 0.7
def gunshot():
    d = 1.4; t = t_(d)
    crack = hp(noise(0.018), 2000) * env(int(0.018 * SR), 0.0002, 0.004) * 2.0
    f = 70 * np.exp(-t * 9) + 38
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)
    body = lp(noise(d), 2200) * np.exp(-t * 12)
    x = mx(crack, boom * 1.3 + body * 0.9)
    x = mx(x, pad(lp(x, 1000) * 0.2, 0.38)[:len(x)])      # one slap-back echo off the trees
    y = reverb(x, 1.1, 0.22, 5)
    # the crack and its first 40 ms stay bright; the tail goes dark, because "shot the lions" is spoken over it
    w = np.clip((np.arange(len(y)) / SR - 0.04) / 0.05, 0, 1)
    return y * (1 - w) + lp(y, 1100) * w
def flutter(dur=0.9, n=8):
    x = np.zeros(int(dur * SR))
    for b in range(n):
        rate = rng.uniform(11, 16); t0 = rng.uniform(0, 0.15); amp = rng.uniform(0.4, 1); k = 0
        while t0 + k / rate < dur - 0.05:
            tt = t0 + k / rate; i = int(tt * SR); s = bp(noise(0.035), 400, 2200) * env(int(0.035 * SR), 0.002, 0.012)
            x[i:i + len(s)] += s * amp * (1 - tt / dur); k += 1
    return x * 0.8
def squawk():
    d = rng.uniform(0.12, 0.2); t = t_(d); f = rng.uniform(1800, 2600) * (1 - 0.35 * t / d)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR); x = np.sign(x) * np.abs(x) ** 0.4
    return bp(x, 1200, 6000) * np.sin(np.pi * t / d) * 0.35
def yelp(f0=700):
    d = 0.26; t = t_(d); f = f0 * (1 + 0.6 * np.sin(np.pi * t / d))
    x = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * (1 + 0.4 * np.sin(2 * np.pi * 40 * t))
    return bp(x, 300, 4000) * env(len(t), 0.01, 0.1, hold=0.08) * 0.5
def glug(n=4, gap=0.12):
    x = np.zeros(int((n * gap + 0.3) * SR))
    for k in range(n):
        s = mx(sweep(160 + k * 15, 520, 0.09) * env(int(0.09 * SR), 0.004, 0.03), lp(noise(0.06), 900) * env(int(0.06 * SR), 0.002, 0.02) * 0.4)
        i = int((k * gap + rng.uniform(0, 0.02)) * SR); x[i:i + len(s)] += s
    return x * 0.7
def bubbles(dur, rate=9):
    x = np.zeros(int(dur * SR))
    for _ in range(int(dur * rate)):
        f = rng.uniform(500, 1300); s = sweep(f, f * 2.2, 0.05) * env(int(0.05 * SR), 0.002, 0.015) * rng.uniform(0.3, 0.8)
        i = int(rng.uniform(0, dur - 0.06) * SR); x[i:i + len(s)] += s
    return fade(x, 0.1, 0.2) * 0.5
def fizz(dur=0.9):
    x = hp(noise(dur), 4000); t = t_(dur)
    crackle = (rng.uniform(0, 1, len(t)) < 0.004) * rng.uniform(0.5, 2, len(t))
    return fade(x * (0.15 + lp(crackle, 600) * 8), 0.05, 0.3) * 0.3
def poof(f=600):
    d = 0.45; t = t_(d)
    puff = bp(noise(d), 200, 1800) * env(len(t), 0.004, 0.12)
    tone = sweep(f, f * 0.45, 0.3) * env(int(0.3 * SR), 0.003, 0.09) * 0.35
    return lp(mx(puff, tone), 1400) * 0.8
def mew(f0=850):
    d = 0.2; t = t_(d); f = f0 * (1 + 0.5 * np.sin(np.pi * t / d))
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.2 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * np.sin(np.pi * t / d) * 0.35
def scribble(dur, rate=7.0):
    t = t_(dur); x = bp(noise(dur), 2500, 7000)
    am = np.abs(np.sin(np.pi * rate * t + 1.3 * np.sin(2 * np.pi * 1.7 * t))) ** 1.5
    return fade(x * (0.25 + 0.75 * am), 0.03, 0.05) * 0.35
def marker(dur=0.05):
    t = t_(dur); sq = np.sin(2 * np.pi * rng.uniform(2200, 2900) * t) * 0.15
    return (bp(noise(dur), 1500, 6000) * 0.5 + sq) * np.sin(np.pi * t / dur) * 0.6
def cowbell(f=560, dur=0.45):
    t = t_(dur); x = np.zeros(len(t))
    for r, a, dcy in [(1, 1, 9), (1.505, 0.7, 11), (2.0, 0.25, 14), (2.9, 0.18, 18)]: x += a * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6)) * np.exp(-t * dcy)
    return (x + bp(noise(dur), 1500, 5000) * np.exp(-t * 60) * 0.5) * 0.45
def binoc_clack(): return mx(click(1600, 0.03) * 1.2, pad(click(2600, 0.02) * 0.8, 0.035))
def whir(dur=0.5, f=850):
    t = t_(dur); ff = f * (1 + 0.15 * t / dur)
    x = (np.sin(2 * np.pi * np.cumsum(ff) / SR) * 0.5 + np.sin(4 * np.pi * np.cumsum(ff) / SR) * 0.25) * (0.7 + 0.3 * np.sign(np.sin(2 * np.pi * 55 * t)))
    return fade(bp(x, 500, 4000), 0.04, 0.08) * 0.25
def spotlight():
    d = 1.1; t = t_(d)
    hum = (np.sin(2 * np.pi * 60 * t) * 0.6 + np.sin(2 * np.pi * 120 * t) * 0.4 + np.sin(2 * np.pi * 180 * t) * 0.2) * np.exp(-t * 2.2) * np.minimum(1, t / 0.02)
    return mx(lp(thud(0.45), 900) * 1.1, click(900, 0.05) * 1.6, clank(240, 0.5, 0.3) * 0.25, bp(hum, 50, 1000) * 0.35)
def gulp():
    d = 0.16; t = t_(d)
    return mx(sweep(520, 170, d) * env(len(t), 0.004, 0.05) * 0.8, pad(click(700, 0.02) * 0.6, 0.07))
def plip(): return drip(1500) * 0.6
def zip_(dur=0.16): return whoosh(dur, 900, 7000)
def rev_cym(dur=0.6):
    t = t_(dur); return hp(noise(dur), 3000) * (t / dur) ** 3 * 0.8
def stamp(): return mx(pop(300, 900, 0.07), lp(thud(0.25), 900) * 0.6)
def paper(): return mx(whoosh(0.35, 900, 5000) * 0.7, rustle(0.3) * 0.6)
def heart_bloop(): return mx(sweep(480, 980, 0.09) * env(int(0.09 * SR), 0.004, 0.04) * 0.7, ding(2093, 0.8) * 0.5)
def wood_clack(): return mx(tap(1300, 1.2), clank(1000, 0.25, 0.4) * 0.25)
def brawl(dur):
    x = np.zeros(int(dur * SR)); tt = 0.0
    while tt < dur - 0.1:
        c = rng.integers(0, 5)
        s = [slap(0.08, 2500) * 0.8, lp(thud(0.15), 1200), boing(rng.uniform(250, 450), 0.18) * 0.5, squeak(rng.uniform(1500, 2500), 0.08) * 0.6, whoosh(0.12, 800, 4000) * 0.6][c]
        i = int(tt * SR); n = min(len(s), len(x) - i); x[i:i + n] += s[:n]
        tt += rng.uniform(0.05, 0.1)
    for k in range(2):
        s = roar(0.25, rng.uniform(150, 200), 0.8) * 0.5; i = int((0.15 + k * 0.4) * SR); n = min(len(s), len(x) - i); x[i:i + n] += s[:n]
    return fade(x + lp(noise(dur), 300) * 0.5, 0.01, 0.15) * 0.8
def herd(dur, cows=7):
    """hooves on dry ground (clip-clop pairs) and the odd far bell, spread across the stereo field: returns (L, R)"""
    L = np.zeros(int(dur * SR)); R = np.zeros_like(L)
    for c in range(cows):
        pan = -0.8 + 1.6 * c / (cows - 1); gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        tt = rng.uniform(0, 0.4); f = rng.uniform(650, 950)
        while tt < dur - 0.1:
            for dt in (0.0, 0.11):
                s = tap(f * (1.12 if dt else 1.0), rng.uniform(0.4, 0.8)); i = int((tt + dt) * SR); n = min(len(s), len(L) - i)
                if n > 0: L[i:i + n] += s[:n] * gl; R[i:i + n] += s[:n] * gr
            tt += rng.uniform(0.42, 0.5)
    return L, R

def wind(dur, fc=600, depth=0.4, seed=0):
    r = np.random.default_rng(seed); t = t_(dur)
    gust = 0.6 + depth * np.sin(2 * np.pi * 0.13 * t + r.uniform(0, 6)) * np.sin(2 * np.pi * 0.07 * t + r.uniform(0, 6))
    return lp(noise(dur), fc) * gust
def grass_wind(dur):
    t = t_(dur); return bp(noise(dur), 500, 3000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 0.21 * t))) * 0.5
def cicadas(dur, f=6200):
    t = t_(dur); x = bp(noise(dur), f * 0.8, f * 1.25)
    return x * (0.55 + 0.45 * np.sin(2 * np.pi * 48 * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.5 * t)) * 0.4
def reed_frogs(dur, rate=4.5, seed=3):
    r = np.random.default_rng(seed); x = np.zeros(int(dur * SR)); tt = 0.1
    while tt < dur - 0.15:
        f = r.uniform(2600, 3500); s = np.sin(2 * np.pi * f * t_(0.03)) * env(int(0.03 * SR), 0.002, 0.012)
        i = int(tt * SR); x[i:i + len(s)] += s * r.uniform(0.3, 1)
        if r.uniform() < 0.4: j = i + int(0.09 * SR); x[j:j + len(s)] += s * 0.6
        tt += r.exponential(1 / rate)
    return x * 0.5
def fire(dur):
    t = t_(dur); x = lp(noise(dur), 350) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.8 * t)) * 0.6
    for _ in range(int(dur * 14)):
        i = int(rng.uniform(0, dur - 0.02) * SR); c = click(rng.uniform(1500, 6000), 0.012) * rng.uniform(0.2, 1); x[i:i + len(c)] += c
    return x
def birdsong(dur, rate=2.5, seed=5):
    r = np.random.default_rng(seed); x = np.zeros(int(dur * SR)); tt = 0.1
    while tt < dur - 0.4:
        s = chirp_bird(); i = int(tt * SR); n = min(len(s), len(x) - i); x[i:i + n] += s[:n] * r.uniform(0.3, 1)
        tt += r.exponential(1 / rate)
    return x
def water(dur): t = t_(dur); return lp(noise(dur), 1100) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.9 * t))

def strokes(a, b, rate=9.0):
    """brush stroke times for brushAt(): the tip moves fastest at T = k*pi/rate"""
    k0 = int(np.ceil(a * rate / np.pi)); out = []
    while k0 * np.pi / rate < b: out.append(k0 * np.pi / rate); k0 += 1
    return out
def brush():
    d = 0.16; t = t_(d); return bp(noise(d), 1800, 7000) * np.sin(np.pi * t / d) ** 1.5 * 0.5
def talking(a, b): return any(w['s'] < b and w['e'] > a for w in timing['words'])
def under(tt, d):   # texture sounds (brush strokes, bell clanks) sit 4 dB lower where they fall on a word
    return 0.6 if talking(tt, tt + d) else 1.0

sfx = Bus()
amb = Bus()

# ---- ambience beds, one per run of shots in the same place and light
GROUPS = [(['hook', 'mocker'], 'day'), (['delta'], 'delta'), (['night'], 'night'), (['dawn', 'shoot'], 'dawn'), (['poison', 'vanish'], 'dusk'),
          (['neil', 'noticed', 'bino', 'turn', 'stare', 'busted', 'ambush', 'spotted'], 'gold'), (['idea'], 'fire'),
          (['test', 'eyesCow', 'crossCow', 'check', 'plainCow', 'tally', 'zero'], 'day'), (['butt1', 'butt2'], 'night'), (['twist', 'rifle'], 'day'),
          (['cubs'], 'gold'), (['final', 'save'], 'dusk')]
BED_GAIN = {'day': 1.0, 'delta': 1.15, 'night': 0.95, 'fire': 1.05, 'dawn': 1.0, 'dusk': 0.85, 'gold': 0.95}
def bed_of(kind, dur, seed):
    if kind == 'day': return wind(dur, 700, seed=seed) + birdsong(dur, 1.2, seed) * 0.3
    if kind == 'delta': return wind(dur, 900, 0.5, seed) + water(dur) * 0.6 + birdsong(dur, 2.0, seed) * 0.5
    if kind == 'night': return crickets(dur, 4700, seed) * 0.8 + crickets(dur, 5200, seed + 1) * 0.6 + reed_frogs(dur, 4.5, seed) * 0.9 + wind(dur, 400, seed=seed) * 0.3
    if kind == 'fire': return bed_of('night', dur, seed) * 0.8 + fire(dur) * 1.2
    if kind == 'dawn': return birdsong(dur, 4.0, seed) * 0.8 + wind(dur, 600, seed=seed) * 0.5
    if kind == 'dusk': return crickets(dur, 4500, seed) * 0.4 + wind(dur, 500, seed=seed) * 0.6 + birdsong(dur, 0.6, seed) * 0.25
    return grass_wind(dur) * 0.8 + cicadas(dur) * 0.6 + birdsong(dur, 0.8, seed) * 0.3   # gold
for gi, (names, kind) in enumerate(GROUPS):
    a, b = S[names[0]], (D if names[-1] == 'save' else ENDS[names[-1]])
    s = bed_of(kind, b - a + 0.12, gi + 1)
    s = s / (np.sqrt(np.mean(s ** 2)) + 1e-9) * 0.1 * BED_GAIN[kind]
    amb.add(fade(s, 0.05, 0.08), a - 0.04, 1.0)

# ---- 0 hook: the brush paints the eyes; pull back; '?'
for tt in strokes(0.25, tBack - 0.12): sfx.add(brush(), tt - 0.05, 0.3 * under(tt - 0.05, 0.16), -0.1)
sfx.add(whoosh(0.5, 150, 900), tBack - 0.05, 0.12)
sfx.add(pop(), tButt0 + 0.05, 0.16, 0.2)
# ---- 1 mocker: Neil keeps painting through the laughing; the cow answers the joke
for tt in strokes(S['mocker'] + 0.05, tPoint) + strokes(we(1, 9) + 0.05, S['delta'] - 0.1): sfx.add(brush(), tt - 0.05, 0.25 * under(tt - 0.05, 0.16), 0.3)
sfx.add(moo(0.4, 112, 0.4), we(1, 9) + 0.03, 0.6, 0.15)
# ---- 2 delta: up and over; the title tag lands; far-off cattle
sfx.add(lp(whoosh(1.2, 150, 900), 700), S['delta'] - 0.1, 0.14)
sfx.add(stamp(), tDelta + 0.02, 0.3)
for i in range(2): sfx.add(lp(moo(0.7, 105, 0.3), 1400), S['delta'] + 1.4 + i * 0.5, 0.08, -0.4 + i * 0.6)
# ---- 3 night: munching, two eyes glint and blink, the leap (roar), the brawl
sfx.add(munch(tLeap - S['night']), S['night'] + 0.05, 0.25, -0.3)
sfx.add(mx(pop(1400, 2200, 0.05), pad(pop(1400, 2200, 0.05), 0.06)), tEyes + 0.05, 0.25, 0.4)
sfx.add(click(2200, 0.02), tBlink - 0.03, 0.3, 0.4); sfx.add(click(2200, 0.02), tBlink + 0.04, 0.3, 0.4)
# "lions kept eating cattle" runs right through the attack: keep the roar, the landing and the brawl, all under the voice band
sfx.add(lp(roar(0.4, 115), 1500), tLeap - 0.02, 0.4, 0.35)
sfx.add(lp(moo(0.28, 190, 0.7, 1.0), 1800), tLeap + 0.08, 0.22, -0.3)
sfx.add(lp(thud(0.5), 1200) * 1.3, tLand - 0.02, 0.8)
bw = brawl(S['dawn'] - tLand + 0.06);   # ends with the picture's cut, before 'So farmers...'
lo = lp(bw, 1300, 4); tb = np.arange(len(bw)) / SR + tLand
open_ = (tb - we(3, 7) + 0.05) / 0.1
bw = lo * np.clip(open_, 0.6, 1.0) + (bw - lo) * np.clip(open_, 0.2, 1.0)   # it opens up only once 'cattle' is out
sfx.add(bw, tLand, 0.4)
# ---- 4 dawn: the empty bell clonks; anger puff; he shakes the bell
sfx.add(pop(), tFought + 0.05, 0.3, 0.3); sfx.add(steam(0.5) * 1.5, tFought + 0.07, 0.35, 0.3)
# the bell swings as 0.6 + sin(18 T) * 0.5: the clapper hits at each end of the swing
k = int(np.ceil(((tFought - 0.05) * 18 - np.pi / 2) / np.pi))
while (np.pi / 2 + k * np.pi) / 18 < S['shoot'] - 0.04:
    tt = (np.pi / 2 + k * np.pi) / 18
    sfx.add(cowbell(rng.uniform(540, 590), 0.25), tt, 0.1 * under(tt, 0.12), 0.3); k += 1
# ---- 5 shoot: BANG; dirt kick; she yelps, hops and scrambles off; birds burst out of the acacia
sfx.add(gunshot(), tBang - 0.03, 0.85, 0.1)
sfx.add(mx(lp(noise(0.25), 1500) * env(int(0.25 * SR), 0.002, 0.08), click(800, 0.03)), tBang + 0.02, 0.45, 0.35)
sfx.add(lp(yelp(820), 1500), tBang + 0.07, 0.3, 0.35); sfx.add(boing(220, 0.35), tBang + 0.08, 0.2, 0.35)
for k in range(8): sfx.add(tap(600 + (k % 2) * 120, 0.8 - k * 0.07), tBang + 0.2 + k * 0.065, 0.55, 0.4 + k * 0.05)
sfx.add(whoosh(0.5, 250, 1300), tBang + 0.22, 0.2, 0.5)
sfx.add(lp(flutter(0.9, 10), 2000), tBang + 0.05, 0.3, 0.45)
for i in range(4):   # four draws keep the random stream the same for everything after; only two are heard
    sq, tt, pn = squawk(), tBang + 0.12 + i * 0.13 + rng.uniform(0, 0.05), 0.3 + rng.uniform(0, 0.4)
    if i % 2 == 0: sfx.add(sq, tt, 0.12, pn)
# ---- 6 poison: cork, glugs, then it fizzes and bubbles green
sfx.add(click(1800, 0.03) * 0.8, tPois - 0.2, 0.1, 0.2)
sfx.add(glug(4, 0.12), tPois - 0.08, 0.55, 0.15)
sfx.add(bubbles(S['vanish'] - tPois - 0.2), tPois + 0.2, 0.45, 0.1); sfx.add(fizz(0.9), tPois + 0.18, 0.3, 0.1)
# ---- 7 vanish: four poofs, each lower; the cub left alone
for i, tt in enumerate(POOFS): sfx.add(poof(700 - i * 90), tt - 0.02, 0.28, [0.5, -0.5, 0.25, -0.2][i])   # camera looks down -x: low z is screen right
sfx.add(mew(), POOFS[3] + 0.42, 0.3, 0.0)
# ---- 8 neil: pencil on the notebook; the name tag; the aide walks past with a can
sfx.add(scribble(tNeil - 0.15 - S['neil']), S['neil'] + 0.05, 0.2, 0.1)
for k in range(3): sfx.add(tap(900, 0.5), S['neil'] + 0.3 + k * 0.62, 0.2, 0.5)
sfx.add(stamp(), tNeil - 0.08, 0.2); sfx.add(sparkle(3), tNeil - 0.05, 0.1)
# ---- 9 noticed: arms up, binoculars clack; '?'
sfx.add(rustle(0.3), S['noticed'] + 0.02, 0.35)
sfx.add(binoc_clack(), S['noticed'] + 0.22, 0.45)
sfx.add(pop(), tStrange + 0.02, 0.35, 0.2)
# ---- 10 bino: focus whir, distant grass, a whip-pan, the impala grazing
sfx.add(whir(0.45), S['bino'] + 0.05, 0.4)
for k in range(4): sfx.add(grass_step(0.35), S['bino'] + 0.2 + k * 0.42, 0.18, -0.3)
sfx.add(whoosh(0.4, 250, 1200), tPan - 0.05, 0.12, 0.3)
sfx.add(munch(0.5) * 0.5, tImp + 0.1, 0.15, 0.3)
# ---- 11 turn: her paws in the grass; the impala's head comes up; she freezes
for k in range(400):   # gait phase = 6 T: a paw lands every pi/6 s
    tt = k * np.pi / 6
    if S['turn'] + 0.05 < tt < tTurn - 0.05: sfx.add(grass_step(0.32), tt - 0.05, 0.3, -0.3)
sfx.add(rustle(0.25), tTurn - 0.05, 0.2, 0.35)
sfx.add(click(1200, 0.03), tTurn + 0.02, 0.2, -0.3)
# ---- 12 stare: crash zoom
sfx.add(lp(zip_(0.16), 1800) * 1.2, tRight - 0.06, 0.5); sfx.add(lp(thud(0.5), 1000), tRight + 0.1, 0.5)
# ---- 13 busted: sweat, gulp, she pads away whistling
sfx.add(plip(), S['busted'] + 0.16, 0.35, 0.3)
sfx.add(gulp(), tJust + 0.2, 0.45, 0.2)   # in the pause after 'just...'
for k in range(2): sfx.add(tap(700, 0.5), tGave + 0.2 + k * 0.3, 0.1, 0.2 - k * 0.1)
whistle_tune(sfx, we(9, 5), [(0, 88, 0.09), (0.1, 91, 0.09)], 0.05, -0.2)
# ---- 14 ambush: tiptoeing through the grass; she drops low on "surprise"
for k in range(400):   # gait phase = 7 T
    tt = k * np.pi / 7
    if S['ambush'] + 0.1 < tt < tSur - 0.08: sfx.add(grass_step(0.3), tt - 0.05, 0.28, -0.2 + (k % 3) * 0.15)
sfx.add(rustle(0.4), tSur - 0.05, 0.35)
# ---- 15 spotted: she rises; CLUNK goes the spotlight; '!'; sweat; she sinks (slide whistle)
sfx.add(rustle(0.4), S['spotted'] + 0.02, 0.3)
sfx.add(spotlight(), tSpot - 0.04, 0.7)
sfx.add(pop(), tSpot + 0.02, 0.3, 0.3); sfx.add(plip(), tSpot + 0.32, 0.3, 0.3)
sfx.add(slide_whistle(900, 280, 0.32), tQuit + 0.02, 0.15); sfx.add(lp(rustle(0.3), 1500), tQuit + 0.04, 0.12)
# ---- 16 idea: pencil, the bulb (click + ding), the page slides up, the doodle draws itself
sfx.add(scribble(tLook - 0.1 - we(12, 0) - 0.02), we(12, 0) + 0.02, 0.15, 0.1)
sfx.add(click(3000, 0.02), tLook - 0.12, 0.25); sfx.add(ding(1760, 0.6), tLook - 0.1, 0.2); sfx.add(sparkle(4), tLook - 0.05, 0.1)
sfx.add(paper(), tIns, 0.4)
sfx.add(scribble(tDoodleEnd + 0.4 - tIns - 0.15, rate=10), tIns + 0.15, 0.3)
# ---- 17 test: the herd on the move, a bell or two, a moo; the tags stamp in
hl, hr = herd(S['eyesCow'] - S['test'] + 0.2)
sfx.add(hl, S['test'], 0.28, -1.0); sfx.add(hr, S['test'], 0.28, 1.0)
for i in range(3): sfx.add(cowbell(rng.uniform(600, 700), 0.35) * 0.5, S['test'] + 0.3 + i * 0.8, 0.15, -0.5 + i * 0.5)
sfx.add(lp(moo(0.8, 105, 0.35), 2500), S['test'] + 0.6, 0.18, -0.4)
sfx.add(stamp(), tTag1 + 0.02, 0.4, -0.1); sfx.add(stamp(), tTag2 + 0.02, 0.4, 0.1)
# ---- 18-21 line-up: sparkles, brush strokes for the cross, '?', '!', '?'... and crickets for "nothing"
for i in range(3): sfx.add(sparkle(1, 5200 + i * 400), S['eyesCow'] + 0.15 + i * 0.1, 0.25, -0.3 + i * 0.2)
for tt in strokes(S['crossCow'] + 0.05, S['check'] - 0.2): sfx.add(brush(), tt - 0.05, 0.15 * under(tt - 0.05, 0.16), 0.2)
sfx.add(pop(), tCheck + 0.02, 0.18, 0.3); sfx.add(pop(600, 1500, 0.06), tPaintW + 0.02, 0.18, 0.3)
sfx.add(pop(), tNothing + 0.12, 0.3, 0.4)
sfx.add(crickets(0.55, 4700, 9), tNothing + 0.3, 0.12, 0.2)
# ---- 22 tally: fifteen quick marker strokes, the number stamps in; then four
for i in range(15): sfx.add(marker(0.045), t15 + i * 0.05, 0.3, -0.2)
sfx.add(stamp(), t15 + 0.75, 0.45, -0.2)
for i in range(4): sfx.add(marker(0.06), t4 + i * 0.075, 0.3, 0.0)
sfx.add(stamp(), t4 + 0.3, 0.4); sfx.add(pop(800, 1600, 0.05), t4 + 0.4, 0.25, 0.3)
# ---- 23 zero: the big 0 lands, sparkles, fist pump
sfx.add(lp(thud(0.6), 300) * 1.2, tZero, 0.6)   # the 0 lands on the word: only a low thump there
sfx.add(sparkle(5, 4800), tZ1 + 0.03, 0.28); sfx.add(whoosh(0.3, 800, 4000), tZ1 + 0.05, 0.2, 0.3)
# ---- 24-25 butt1/2: creeping, the cow chews on, she freezes (gasp)... snap zoom, gulp, sweat
k = 0
while S['butt1'] + 0.1 + k * 0.4 < tStop - 0.1: sfx.add(grass_step(0.3) * 0.8, S['butt1'] + 0.1 + k * 0.4, 0.22, -0.3); k += 1
sfx.add(munch(0.8) * 0.6, S['butt1'] + 0.2, 0.15, 0.3)
sfx.add(gasp(0.3), tStop + 0.02, 0.3, -0.2)
sfx.add(plip(), S['butt2'] + 0.1, 0.3, 0.3)
sfx.add(hp(zip_(0.16), 3000), tButt2 - 0.04, 0.3); sfx.add(gulp(), we(17, 9) + 0.03, 0.5); sfx.add(plip(), we(17, 9) + 0.02, 0.3, -0.3)
# ---- 26 twist: the bars slide in; reverse cymbal into the hit
sfx.add(lp(whoosh(0.4, 150, 700), 600), S['twist'] + 0.02, 0.12)
sfx.add(rev_cym(0.55), tTwist - 0.55, 0.25); sfx.add(lp(thud(0.9), 400) * 1.3, tTwist, 0.5)
# ---- 27 rifle: rifle against the post; pat pat pat; heart
sfx.add(wood_clack(), tDown, 0.5, -0.3)
# the patting hand follows -2.0 + |sin(7 T)| * 0.12: it lands on her back when |sin| = 1 (plus a little spring lag)
for k in range(400):
    tt = (np.pi / 2 + k * np.pi) / 7 + 0.03
    if tPat - 0.12 < tt < S['cubs'] - 0.05: sfx.add(slap(0.09, 1100) * 0.6, tt, 0.45, 0.2)
sfx.add(heart_bloop(), tPat + 0.35, 0.35, 0.25)
# ---- 28 cubs: mum snoring; a cub pounces on the other
sfx.add(snore(1.1), S['cubs'], 0.3, -0.1)
sfx.add(lp(roar(0.28, 330, 0.6), 1500) * 0.5, S['cubs'] + 0.15, 0.18, -0.2); sfx.add(whoosh(0.4, 200, 1100), S['cubs'] + 0.2, 0.2)
sfx.add(mx(lp(thud(0.2), 900), slap(0.06, 1500) * 0.4), S['cubs'] + 0.62, 0.35, 0.2); sfx.add(lp(mew(950), 1800), S['cubs'] + 0.66, 0.09, 0.25)
# ---- 29-30 final + save: the wink; the heart over the lion family
sfx.add(ding(4186, 0.3), tWink, 0.12)   # a tiny high 'ting', above the words
# (the heart over the lions pops on the word itself, so it stays silent; the closing chord answers it)
# soft whooshes on cuts that have no hard sound of their own
for n in ['mocker', 'neil', 'noticed', 'bino', 'turn', 'idea', 'eyesCow', 'crossCow', 'check', 'plainCow', 'tally', 'butt1', 'rifle', 'cubs', 'final', 'save']:
    if not talking(S[n] - 0.12, S[n] + 0.18): sfx.add(whoosh(0.3, 700, 3800), S[n] - 0.12, 0.1)

# ================================================================== MIX
vo48 = np.interp(np.arange(int(len(vo) * SR / vsr)) / SR, np.arange(len(vo)) / vsr, vo)
v = np.zeros(N); v[:min(N, len(vo48))] = vo48[:N]
v = hp(v, 75, 2)
v = v + bp(v, 2500, 5000) * 0.18
e = np.abs(v); win = int(0.03 * SR); e = np.convolve(e, np.ones(win) / win, mode='same')
thr = np.percentile(e[e > 1e-4], 85)
g = np.where(e > thr, (thr / np.maximum(e, 1e-9)) ** (1 - 1 / 2.5), 1.0)
g = np.convolve(g, np.ones(int(0.02 * SR)) / int(0.02 * SR), mode='same')
v = v * g
V = np.stack([v, v], 1)
e = np.abs(v); win = int(0.05 * SR); e = np.convolve(e, np.ones(win) / win, mode='same')
speech = e > np.percentile(e, 40) * 0.6 + 1e-4
duck = 1 - 0.55 * np.clip(e / (np.percentile(e[e > 1e-4], 60) + 1e-9), 0, 1)
from scipy.ndimage import maximum_filter1d
gate = maximum_filter1d(speech.astype(float), int(0.3 * SR))
gate = np.convolve(gate, np.ones(int(0.08 * SR)) / int(0.08 * SR), mode='same')
duck = np.minimum(duck, 1 - 0.45 * gate)
duck = np.convolve(duck, np.ones(int(0.15 * SR)) / int(0.15 * SR), mode='same')
act = np.convolve(speech.astype(float), np.ones(int(0.08 * SR)) / int(0.08 * SR), mode='same')
def carve(x, bands=((1800, 5200, 0.44),)):
    out = x.copy()
    for c in range(2):
        for lo_, hi_, depth in bands:
            out[:, c] = out[:, c] - bp(x[:, c], lo_, hi_, 2) * depth * act
    return out
M = MUS.copy(); M[:, 0] = hp(M[:, 0], 60, 2); M[:, 1] = hp(M[:, 1], 60, 2); M = carve(M, ((1000, 5200, 0.44), (300, 1000, 0.3)))
M = M * duck[:, None]
X = sfx.out(); X[:, 0] = hp(X[:, 0], 40, 2); X[:, 1] = hp(X[:, 1], 40, 2); X = carve(X, ((300, 1000, 0.3), (1000, 4000, 0.6), (4000, 8000, 0.5)))
X = X * (0.55 + 0.45 * duck[:, None])
A = amb.out() * (0.75 + 0.25 * duck[:, None])
def rms(x): return np.sqrt(np.mean(x ** 2) + 1e-12)
vr = rms(V[speech])
def bed_level(x, mask, win=int(0.4 * SR)):
    # median loudness of the 400 ms windows that are mostly speech: taking a hit off a word lowers that word,
    # instead of making the normalizer turn the whole bed up to make up for it
    vals = [rms(x[i:i + win]) for i in range(0, len(x) - win, win // 2) if mask[i:i + win].mean() > 0.8]
    return np.median(vals)
M *= (vr * 10 ** (-19.5 / 20)) / bed_level(M, speech)
X *= (vr * 10 ** (-13 / 20)) / rms(X)   # effects are events: level them on the whole film, not on what sits under words
A *= (vr * 10 ** (-27 / 20)) / max(1e-9, rms(A[speech]))
print('levels vs voice (mean under speech):  music %.1f dB  sfx %.1f dB  amb %.1f dB' % tuple(20 * np.log10(rms(x[speech]) / vr) for x in (M, X, A)))
print('music bed under speech (median) %.1f dB, sfx over the whole film %.1f dB' % (20 * np.log10(bed_level(M, speech) / vr), 20 * np.log10(rms(X) / vr)))
print('music in gaps vs voice: %.1f dB' % (20 * np.log10(rms(M[~speech]) / vr)))
mix = V + M + X + A
fo = int(0.35 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
PEAK = max(np.max(np.abs(mix)), 1e-6)
mix = mix / PEAK * 0.9
sf.write(OUT, mix.astype(np.float32), SR)
# stems at the mix's own scale: mix = voice + music + sfx + amb (before the end fade)
sf.write(OUT.replace('.wav', '_music.wav'), (M / PEAK * 0.9).astype(np.float32), SR)
sf.write(OUT.replace('.wav', '_sfx.wav'), (X / PEAK * 0.9).astype(np.float32), SR)
sf.write(OUT.replace('.wav', '_amb.wav'), (A / PEAK * 0.9).astype(np.float32), SR)
sf.write(OUT.replace('.wav', '_nomusic.wav'), ((V + X + A) / PEAK * 0.9).astype(np.float32), SR)
sf.write(OUT.replace('.wav', '_voice.wav'), (V / PEAK * 0.9).astype(np.float32), SR)   # same scale as the mix, for tools/mask_check.py
print('wrote', OUT, '%.2f s' % (len(mix) / SR))
