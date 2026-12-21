"""Score, sound effects and mix for "The Dog That Found the World Cup" (Pickles, London 1966).

Music is written as MIDI (mido) and played by FluidSynth with the FluidR3 General MIDI soundfont:
a swinging 1960s London caper band (jazz kit, walking bass, jazz guitar, clarinet), a samba
batucada for Brazil, creeping pizzicato and muted trumpet for the heists, choir and horns for
the reveal, and a lonely oboe for the empty cabinet. Sound effects are synthesized with numpy
and placed on the frames where things happen in the shots (stories/pickles/shots_*.js).

  python3 stories/pickles/audio.py stories/pickles/assets/timing.json \
      stories/pickles/assets/vo.wav out_mix.wav
"""
import sys, os, json, subprocess, tempfile
import numpy as np, soundfile as sf
import mido
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
SF2 = '/usr/share/sounds/sf2/FluidR3_GM.sf2'
rng = np.random.default_rng(66)
timing = json.load(open(sys.argv[1]))
vo, vsr = sf.read(sys.argv[2], dtype='float32')
if vo.ndim > 1: vo = vo.mean(1)
OUT = sys.argv[3]
END = timing['duration']
D = END + 1.4   # the picture holds its last frame so the closing chord can ring
N = int(D * SR)

# ------------------------------------------------------------------ timeline (mirrors shots_a/b/c.js)
Ls = [l['s'] for l in timing['lines']]
WORDS = [[w for w in timing['words'] if w['line'] == i] for i in range(len(Ls))]
def wd(i, k, txt=None):
    w = WORDS[i][k]
    if txt: assert txt in w['w'].lower(), (i, k, w['w'], txt)
    return w['s']
def we(i, k, txt=None):
    w = WORDS[i][k]
    if txt: assert txt in w['w'].lower(), (i, k, w['w'], txt)
    return w['e']

NAMES = ['hero', 'dog_hook', 'london', 'hall', 'theft', 'police', 'ransom', 'money', 'stakeout', 'arrest', 'empty', 'calendar', 'walk', 'pickles', 'sniff', 'parcel',
         'tear', 'reveal', 'england', 'star', 'strange', 'again', 'brazil70', 'forever', 'rio', 'rio_in', 'nodog', 'end']
B = [0, 2.72, 4.45, 7.92, 11.12, 13.31, 15.95, 18.40, 20.365, 21.84, 24.02, 25.72, 27.83, 31.15, 32.94, 34.70, 36.38, 38.30, 39.90, 41.43, 43.56, 45.50, 48.34,
     51.60, 54.09, 55.80, 57.58, 60.38, 64.56]
assert len(B) == len(NAMES) + 1 and abs(B[-1] - END) < 0.02, (B[-1], END)
S = {n: B[i] for i, n in enumerate(NAMES)}
ENDS = {n: B[i + 1] for i, n in enumerate(NAMES)}
def T(name, lt): return S[name] + lt          # a shot's local time -> film time

def ssf(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def trapf(u, a=0.15, d=0.25):
    u = min(1.0, max(0.0, u)); v = 1 / (1 - a / 2 - d / 2)
    if u < a: return v * u * u / (2 * a)
    if u < 1 - d: return v * (a / 2 + (u - a))
    w = 1 - u; return 1 - v * w * w / (2 * d)
def walk_phase(s, stride, st=0.58): return s * st / (2 * stride)
def dog_phase(dist, run=0.5): return dist * 0.55 / (2 * (0.1 + 0.07 * run))
def steps_of(phi, name, a, b, per=2, gate=None, dt=0.001):
    """film times at which a foot lands: floor(per * phase) increases; phi(lt) is the shot's own phase function"""
    ts = np.arange(a, b, dt); v = np.floor(per * np.array([phi(t) for t in ts]) + 1e-9)
    idx = np.where(np.diff(v) > 0)[0] + 1
    return [S[name] + float(ts[i]) for i in idx if gate is None or gate(float(ts[i])) > 0.3]

# ---- story events (film time), same formulas as the shots
# 01 hero: the lamp flickers, the lights cut on "stole", the cup is gone
tFlick, tBlack, tSpark0 = T('hero', 1.15), T('hero', 1.40), T('hero', 1.46)
# 02 dog_hook: the cup pops back onto its pedestal beside the dog
tDogPop = T('dog_hook', 1.31)
# 03 london: a bus and a cab drive past, the tag is typed, the camera tilts up to the sky
tBus, tCab, tLTag = T('london', 0.24), T('london', 1.75), T('london', 0.5)
tTilt0, tTilt1 = T('london', 1.55), T('london', 3.25)
# 04 hall: a glint on the glass of the case
tGlint = T('hall', 1.43)
# 05 theft: the lid lifts, the grab, the cup disappears into the coat, the wink, the walk-off
tLid0, tLid1 = T('theft', 0.15), T('theft', 0.60)
tGrab0, tGrab1 = T('theft', 0.62), T('theft', 0.95)
tGone, tWink = T('theft', 1.24), T('theft', 1.58)
tTurn0, tOff = T('theft', 1.72), T('theft', 1.95)
tTagTheft = T('theft', 0.25)
# 06 police: bin lid, boot, whip-pan to the post box, shrug
tLidB, tBootUp, tToss, tLand = T('police', 0.14), T('police', 0.95), T('police', 1.2), T('police', 1.5)
tPan0, tPan1, tBend, tShrug = T('police', 1.12), T('police', 1.55), T('police', 1.35), T('police', 1.88)
# 07 ransom: envelope, letter, shock
tEnv, tLetter, tShock = T('ransom', 0.72), T('ransom', 0.95), T('ransom', 1.58)
# 08 money: the sack falls for 0.62 s and lands on "pounds"
tFall, tBag = T('money', 0.79), T('money', 1.41)
# 10 arrest: burst out of hiding, freeze, drop, grab, cuffs, the sack held up
tBurst, tFreeze, tSackLand, tCuffs, tShow = T('arrest', 0.08), T('arrest', 0.5), T('arrest', 0.915), T('arrest', 1.1), T('arrest', 1.45)
# 11 empty: the pat-down and "cup."
tPat0, tPat1, tCupV = T('empty', 0.0), T('empty', 0.62), T('empty', 1.085)
# 12 calendar: seven pages, whip to the phone, the fly
tFlip0, dFlip = T('calendar', 0.22), 0.125
tCal0, tCal1, tFly, tSlump = T('calendar', 0.95), T('calendar', 1.5), T('calendar', 1.25), T('calendar', 1.2)
# 13-15 walk / pickles / sniff
tWTag, tCorb = T('walk', 0.1), T('walk', 1.25)
tPSit, tPBadge = T('pickles', 0.78), T('pickles', 1.05)
tSkid, tSniff = T('sniff', 0.66), T('sniff', 0.82)
# 16 parcel: three nose bumps, the paw scratch, the bark
tBumps = [T('parcel', 0.42), T('parcel', 0.68), T('parcel', 0.94)]
tScr0, tScr1, tBark = T('parcel', 1.0), T('parcel', 1.3), T('parcel', 1.52)
# 17 tear: the rip, the glow, the gasp, "there it was"
tRip, tGlow0, tGasp, tThere = T('tear', 0.5), T('tear', 0.55), T('tear', 1.35), T('tear', 1.47)
# 18 reveal: the cup is thrust up, bloom pulse
tHit = T('reveal', 0.525)
# 19 england: the cheer and "won"
tEngTag, tCheer, tWon = T('england', 0.2), T('england', 1.0), T('england', 1.14)
# 20 star: the camera flashes (same hash as the shot) and the star on "star"
def _R(n):
    s = np.sin(n * 91.7) * 43758.5453; return s - np.floor(s)
FLASH = sorted([(T('star', 0.08 + _R(i + 31) * 2.0), i % 3 == 0) for i in range(16)])
tStar = T('star', 1.394)
# 22 again: four newspapers fly in, the last one slams
tPapers = [T('again', x) for x in (0.08, 0.6, 1.1, 1.7)]
tSlam = T('again', 1.7 + 0.55)
# 23 brazil70: the tag, the cheer, three stars on "third"
tMTag, tBCheer, tThird = T('brazil70', 0.2), T('brazil70', 0.7), T('brazil70', 2.22)
# 24 forever: the cleaner wipes the glass, the chain drops, the padlock snaps shut
tChain, tLock = T('forever', 1.15), T('forever', 1.73)
# 25-26 rio: the tag, the crowbar swing and strike, the glass breaks, the grab
tRTag = T('rio', 0.15)
tSwing0, tSwing1, tBreak, tGrabR, tPullR = T('rio_in', 0.25), T('rio_in', 0.62), T('rio_in', 0.82), T('rio_in', 1.32), T('rio_in', 1.37)
# 27 nodog: the leash is lifted, the empty collar swings, a scratch, a shrug
tLift, tDogW, tScratch0, tShrug2 = T('nodog', 1.0), T('nodog', 1.25), T('nodog', 1.55), T('nodog', 2.05)
# 28 end: the cup appears, dissolves, the dog's head tilts, the "?"
tApp, tVan, tConf, tQ = T('end', 0.54), T('end', 2.0), T('end', 2.9), T('end', 3.2)


# ================================================================== MUSIC (MIDI -> FluidSynth)
class Song:
    def __init__(self): self.ev = []
    def prog(self, ch, program, t=0.0): self.ev.append((max(0.0, t), 0, mido.Message('program_change', channel=ch, program=program)))
    def cc(self, ch, ctl, val, t=0.0): self.ev.append((max(0.0, t), 0, mido.Message('control_change', channel=ch, control=ctl, value=int(np.clip(val, 0, 127)))))
    def note(self, ch, t, dur, pitch, vel=90):
        if t < 0 or pitch < 0 or pitch > 127: return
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

BEAT = 0.5       # 120 bpm: every section runs its own grid, anchored on a story beat
EIGHTH = BEAT / 2
SIX = BEAT / 4
SW = 0.6 * BEAT  # a swung off-beat eighth lands 60 % of the way through the beat
CLR, KEY, GTR, BASS, PIZZ, WW, STR, GLK, TPT, DR, TBN, TUBA, TIMP, XYL, VIB, BSN = range(16)
CHN = dict(CLR=CLR, KEY=KEY, GTR=GTR, BASS=BASS, PIZZ=PIZZ, WW=WW, STR=STR, GLK=GLK, TPT=TPT, DR=DR, TBN=TBN, TUBA=TUBA, TIMP=TIMP, XYL=XYL, VIB=VIB, BSN=BSN)
m = Song()
for ch, p in [(CLR, 71), (KEY, 8), (GTR, 26), (BASS, 32), (PIZZ, 45), (WW, 73), (STR, 48), (GLK, 9), (TPT, 56), (TBN, 57), (TUBA, 58), (TIMP, 47), (XYL, 13), (VIB, 11), (BSN, 70)]:
    m.prog(ch, p)
m.prog(DR, 32)    # the jazz kit
for ch in range(16):
    m.cc(ch, 7, 100); m.cc(ch, 91, 40); m.cc(ch, 10, 64); m.cc(ch, 1, 0)
for ch, pan in [(CLR, 78), (KEY, 84), (GTR, 92), (BASS, 52), (PIZZ, 56), (WW, 70), (XYL, 82), (VIB, 50), (BSN, 54), (TPT, 74), (TBN, 54), (GLK, 76), (TUBA, 56)]: m.cc(ch, 10, pan)
for ch, rv in [(STR, 80), (VIB, 72), (KEY, 62), (GLK, 66), (WW, 64), (CLR, 46), (TPT, 52), (BSN, 50), (TBN, 44)]: m.cc(ch, 91, rv)

def P(t, **kw):
    """switch instruments just before a section starts (only on channels that are silent then)"""
    for name, prog in kw.items(): m.prog(CHN[name], prog, t - 0.02)

def ramp(ch, ctl, t0, t1, v0, v1, step=0.05):
    n = max(1, int((t1 - t0) / step))
    for i in range(n + 1): m.cc(ch, ctl, v0 + (v1 - v0) * i / n, t0 + (t1 - t0) * i / n)
def melody(ch, t0, t1, notes, vel=88, transpose=0, length=1.0, loop=False):
    span = max(b + d for b, p, d in notes); rep = 0
    while True:
        base = t0 + rep * span * BEAT
        if base >= t1: break
        for b, p, d in notes:
            tt = base + b * BEAT
            if tt >= t1 - 0.05: break
            m.note(ch, tt, d * BEAT * length, p + transpose, vel)
        rep += 1
        if not loop: break
def gliss(ch, t, notes, step=0.045, vel=80, dur=0.4):
    for i, p in enumerate(notes): m.note(ch, t + i * step, dur, p, vel)
def crash(t, vel=100, note=49): m.note(DR, t, 1.5, note, vel)
def roll(t0, t1, note=38, v0=40, v1=110, rate=0.055, ch=DR):
    k = 0
    while t0 + k * rate < t1:
        f = (k * rate) / max(0.01, t1 - t0); m.note(ch, t0 + k * rate, 0.05, note, v0 + (v1 - v0) * f); k += 1
def chord(ch, t, dur, notes, vel):
    for p in notes: m.note(ch, t, dur, p, vel)

KIND = {'maj': (0, 4, 7), 'min': (0, 3, 7), 'dom7': (0, 4, 7, 10), 'maj7': (0, 4, 7, 11), 'min7': (0, 3, 7, 10), '6': (0, 4, 7, 9), 'dim': (0, 3, 6), 'sus2': (0, 2, 7)}
def voice(root, kind, lo=55, hi=72):
    ps = []
    for i in KIND[kind]:
        p = root + i
        while p < lo: p += 12
        while p >= hi: p -= 12
        ps.append(p)
    return sorted(set(ps))
def bpc(pc): return 33 + ((pc - 33) % 12)      # a pitch class in the bass register A1..G#2

def walk_bass(t0, t1, prog, cl=2, vel=82, grid=None, dur=0.42, ch=None):
    """walking quarter notes: root / third / fifth / chromatic approach (cl = beats per chord)"""
    ch = BASS if ch is None else ch; g0 = t0 if grid is None else grid
    k = int(np.ceil((t0 - g0) / BEAT - 1e-6))
    while True:
        tt = g0 + k * BEAT
        if tt >= t1 - 0.03: break
        ci = (k // cl) % len(prog); pos = k % cl
        pc, kind = prog[ci]; npc = prog[(ci + 1) % len(prog)][0]; iv = KIND[kind]
        pcs = [pc, pc + iv[1], pc + iv[2], npc - 1] if cl == 4 else ([pc, npc - 1] if cl == 2 else [pc] * cl)
        m.note(ch, tt, dur, bpc(pcs[pos]), vel * (1.0 if pos == 0 else 0.88)); k += 1
def jazz_drums(t0, t1, vel=1.0, grid=None, kick=True, hat=True):
    g0 = t0 if grid is None else grid
    k = int(np.ceil((t0 - g0) / BEAT - 1e-6))
    while True:
        tt = g0 + k * BEAT
        if tt >= t1 - 0.03: break
        bt = k % 4
        m.note(DR, tt, 0.2, 51, (64 if bt in (0, 2) else 56) * vel)
        if bt in (1, 3):
            m.note(DR, tt + SW, 0.1, 51, 42 * vel)
            if hat: m.note(DR, tt, 0.05, 44, 58 * vel)
        if kick and bt in (0, 2): m.note(DR, tt, 0.08, 36, 46 * vel)
        k += 1
def comp(t0, t1, prog, cl=2, vel=60, grid=None, ch=None, dur=0.16, lo=55, hi=72):
    """chord stabs on beats 2 and 4"""
    ch = GTR if ch is None else ch; g0 = t0 if grid is None else grid
    k = int(np.ceil((t0 - g0) / BEAT - 1e-6))
    while True:
        tt = g0 + k * BEAT
        if tt >= t1 - 0.05: break
        if k % 2 == 1:
            pc, kind = prog[(k // cl) % len(prog)]
            for p in voice(48 + pc, kind, lo, hi): m.note(ch, tt, dur, p, vel)
        k += 1
def tiptoe(t0, t1, walk, mel=None, vel=1.0, bongo=True, root=52):
    """pizzicato tiptoe: one plucked note per beat, a bongo on the off-beat, and a bassoon line"""
    k = 0
    while t0 + k * BEAT < t1 - 0.02:
        tt = t0 + k * BEAT
        m.note(PIZZ, tt, 0.2, walk[k % len(walk)], 82 * vel)
        if bongo: m.note(DR, tt + EIGHTH, 0.04, 60 if k % 2 else 61, 40 * vel); m.note(DR, tt, 0.03, 75, 22 * vel)
        k += 1
    if mel: melody(BSN, t0 + 0.01, t1, mel, vel=84 * vel)

# ------------------------------------------------------------------ 01 hero: a celesta motif under the spotlight; it stutters and dies with the lights
P(0.02, KEY=8, STR=48)
for dt, p, d, v in [(0.05, 79, 0.45, 60), (0.42, 84, 0.45, 58), (0.78, 88, 0.5, 56), (1.02, 91, 0.3, 52)]: m.note(KEY, dt, d, p, v)
chord(STR, 0.0, tBlack - 0.04, (48, 55, 64, 67), 44)
for i in range(6): m.note(KEY, tFlick + i * 0.04, 0.035, 91 + (i % 2) * 2, 64 - i * 6)       # the nervous flicker
m.note(TIMP, tBlack, 0.8, 36, 114); m.note(TUBA, tBlack, 0.4, 28, 84)                           # power-down: a deep thud, below the voice
P(tBlack + 0.04, STR=44)
chord(STR, tBlack + 0.06, S['dog_hook'] - tBlack - 0.1, (38, 45, 53, 61), 46); ramp(STR, 11, tBlack + 0.06, S['dog_hook'], 60, 118, 0.1)
for dt, v in [(0.55, 60), (0.72, 44), (1.25, 66), (1.42, 48), (1.95, 76), (2.12, 54)]: m.note(TIMP, tBlack + dt, 0.2, 38, v)   # a heartbeat
roll(S['dog_hook'] - 0.28, S['dog_hook'] - 0.03, 38, 30, 96, 0.045)

# ------------------------------------------------------------------ 02 dog_hook: a cheeky pizzicato bounce; the cup pops back on its pedestal
t0 = S['dog_hook']; g = tDogPop - 2 * BEAT
P(t0, STR=48, TPT=59, CLR=71)
for i, p in enumerate([43, 45, 47]): m.note(PIZZ, t0 + i * 0.1, 0.08, p, 66)                      # a quick pickup
for k, p in enumerate([36, 43, 36]): m.note(BASS, g + k * BEAT, 0.34, p, 86)
for b, p, d in [(0, 72, 0.5), (0.5, 76, 0.5), (1, 79, 0.5), (1.5, 76, 0.5)]: m.note(CLR, g + b * BEAT, d * BEAT, p, 80)
m.note(CLR, tDogPop + 0.005, 0.4, 72, 76)
m.note(DR, g, 0.05, 37, 52); m.note(DR, g + BEAT, 0.05, 37, 52)
gliss(GLK, tDogPop + 0.02, [84, 88, 91, 96], 0.04, 50)
tTaDa = S['london'] - 0.17
chord(TPT, tTaDa, 0.13, (72, 76, 79), 84); m.note(KEY, tTaDa, 0.4, 96, 66); m.note(DR, tTaDa, 0.1, 51, 70)

# ------------------------------------------------------------------ 03 london: a swinging 1960s street groove; the tilt up to the sky is a harp-like rise
t0, t1 = S['london'], S['hall']
PROG_LON = [(0, '6'), (9, 'min7'), (2, 'min7'), (7, 'dom7')]
P(t0, WW=73, GTR=26, KEY=8, STR=48)
jazz_drums(t0, t1 - 0.02, 0.9); walk_bass(t0, t1 - 0.02, PROG_LON, 2, 84); comp(t0, t1 - 0.02, PROG_LON, 2, 58)
melody(WW, t0 + 0.02, t1 - 0.04, [(0, 79, 0.5), (0.5, 81, 0.5), (1, 84, 1), (2, 81, 0.5), (2.5, 79, 0.5), (3, 76, 1), (4, 77, 0.5), (4.5, 79, 0.5), (5, 81, 1), (6, 83, 0.5), (6.5, 81, 0.5), (7, 79, 1)], vel=76)
m.note(KEY, tLTag, 0.5, 84, 58)                                                                 # the title card
chord(STR, tTilt0, t1 - tTilt0 - 0.04, (60, 64, 67, 72), 60); ramp(STR, 11, tTilt0, t1 - 0.04, 50, 112, 0.08)
gliss(KEY, tTilt0 + 0.1, [76, 79, 83, 86, 91, 95], 0.07, 46, 0.5)

# ------------------------------------------------------------------ 04 hall: a calm, curious celesta arpeggio in the stamp-show hall; a glint on the glass
t0, t1 = S['hall'], S['theft']
PROG_HALL = [(9, 'min7'), (5, 'maj7'), (0, '6'), (7, 'dom7')]
P(t0, KEY=8, STR=48, WW=73)
k = 0
while t0 + k * EIGHTH < t1 - 0.3:
    pc, kind = PROG_HALL[(k // 4) % 4]; ch4 = voice(48 + pc, kind, 72, 92)
    m.note(KEY, t0 + k * EIGHTH, 0.4, ch4[[0, 1, 2, 1][k % 4]], 44 + (8 if k % 4 == 0 else 0)); k += 1
for j in range(7):
    pc, kind = PROG_HALL[(j // 2) % 4]; m.note(PIZZ, t0 + j * BEAT, 0.3, bpc(pc) + (7 if j % 2 else 0) + 12, 56)
for j in range(0, 7, 2): m.note(DR, t0 + j * BEAT + BEAT, 0.05, 44, 26)
chord(STR, t0, t1 - t0 - 0.2, (45, 52, 57, 64), 30); ramp(STR, 11, t0, t1, 60, 100, 0.1)
gliss(GLK, tGlint, [91, 95, 98, 103], 0.05, 52)
melody(WW, t0 + 1.2, t0 + 3.0, [(0, 76, 1), (1, 77, 0.5), (1.5, 76, 0.5), (2, 72, 1.5)], vel=52)

# ------------------------------------------------------------------ 05 theft: D minor heist: tremolo strings, creeping pizzicato, vibraphone; a muted trumpet wink
t0, t1 = S['theft'], S['police']
P(t0, STR=44, TPT=59, VIB=11)
chord(STR, t0, t1 - t0 - 0.06, (38, 45, 50, 53), 38); ramp(STR, 11, t0, tGone, 60, 108, 0.1)
bl = [50, 50, 53, 52, 50, 50, 57, 56]
for k in range(40):
    tt = t0 + 0.1 + k * EIGHTH
    if tt > t1 - 0.25: break
    m.note(PIZZ, tt, 0.11, bl[k % 8], 56 + (6 if k % 4 == 0 else 0))
for i, p in enumerate([57, 60, 62, 65, 69]): m.note(VIB, tLid0 + i * 0.09, 0.4, p, 46 + i * 5)      # the glass lifts: a rising shiver
chord(VIB, t0 + 0.9, 0.9, (62, 65, 69, 73), 40)
gliss(GLK, tGone + 0.04, [96, 93, 91, 88, 84], 0.06, 50)                                         # poof
m.note(TPT, tWink, 0.22, 69, 72); m.note(TPT, tWink + 0.2, 0.34, 66, 66); m.note(GLK, tWink, 0.3, 98, 50)
m.note(TIMP, t1 - 0.14, 0.3, 38, 70)

# ------------------------------------------------------------------ 06 police: a keystone oompah: tuba and 'pah' chords, a chromatic clarinet search, comic hits for the boot
t0, t1 = S['police'], S['ransom']
P(t0, CLR=71, BSN=70, TPT=56)
k = 0
while t0 + k * BEAT < t1 - 0.45:
    tt = t0 + k * BEAT
    if k % 2 == 0: m.note(TUBA, tt, 0.24, [36, 43][(k // 2) % 2], 80)
    else: chord(PIZZ, tt, 0.14, (55, 60, 64), 62); m.note(DR, tt, 0.05, 37, 50)
    k += 1
melody(CLR, t0 + 0.02, tToss - 0.05, [(0, 67, 0.25), (0.5, 66, 0.25), (1, 65, 0.25), (1.5, 64, 0.25), (2, 63, 0.25), (2.5, 62, 0.25), (3, 60, 0.5)], vel=70)
gliss(XYL, tBootUp, [60, 64, 67, 72, 76, 79, 84], 0.03, 66, 0.1)                                 # the boot comes up out of the bin
for i, p in enumerate([50, 48, 47, 45, 43, 41]): m.note(DR, tToss + 0.02 + i * 0.05, 0.1, p, 66)   # tumbling toms
m.note(TUBA, tLand, 0.2, 31, 92); m.note(DR, tLand, 0.08, 77, 70)                               # it lands
m.note(BSN, tBend, 0.25, 48, 74); m.note(BSN, tBend + 0.3, 0.25, 47, 70)                         # 'hmm' at the post box
for i, p in enumerate([58, 57, 56]): m.note(TBN, tShrug + 0.02 + i * 0.16, 0.14, p, 52)           # wah-wah-wah, softly, under "Nothing."
tN = we(4, 6, 'nothing') + 0.02
m.note(TBN, tN, 0.32, 55, 86); m.cc(TBN, 1, 90, tN + 0.08); m.cc(TBN, 1, 0, tN + 0.4); m.note(TUBA, tN, 0.3, 31, 76)

# ------------------------------------------------------------------ 07 ransom: G minor dread; the stab lands on the shock, a clarinet 'uh-oh' under "ransom demand"
t0, t1 = S['ransom'], S['money']
P(t0, STR=44, CLR=71, TPT=59)
chord(STR, t0, tShock - t0 - 0.03, (43, 50, 55, 58), 36); ramp(STR, 11, t0, tShock, 50, 100, 0.08)
for k in range(5): m.note(PIZZ, t0 + 0.2 + k * 0.5, 0.15, 43, 44)
m.note(XYL, tEnv, 0.1, 79, 56); m.note(XYL, tLetter, 0.1, 74, 56)
chord(STR, tShock, 0.26, (43, 49, 55, 61), 102); m.note(TIMP, tShock, 0.5, 43, 110); m.note(TUBA, tShock, 0.22, 31, 86)
chord(STR, tShock + 0.3, t1 - tShock - 0.32, (43, 50, 55, 58), 44)
m.note(CLR, tShock + 0.6, 0.3, 62, 62); m.note(CLR, tShock + 0.92, 0.6, 58, 62)

# ------------------------------------------------------------------ 08 money: a timpani roll and a climbing pizzicato count under "fifteen thousand"; the sack lands on a low thud
t0, t1 = S['money'], S['stakeout']
roll(t0 + 0.05, tBag - 0.04, 43, 26, 104, 0.05, ch=TIMP)
for i in range(9): m.note(PIZZ, t0 + 0.34 + i * 0.125, 0.09, 43 + i, 50 + i * 5)
m.note(TIMP, tBag, 0.8, 36, 124); m.note(TUBA, tBag, 0.36, 28, 108)
tP = we(5, 10, 'pounds') + 0.01
chord(TPT, tP, 0.12, (62, 67, 71), 82); chord(TBN, tP, 0.12, (50, 55, 59), 78); crash(tP, 62)

# ------------------------------------------------------------------ 09 stakeout: E minor tiptoe
t0, t1 = S['stakeout'], S['arrest']
tiptoe(t0, t1 - 0.4, [40, 43, 47, 43, 45, 43, 40, 38], mel=[(0, 64, 0.5), (1, 67, 0.5), (2, 66, 0.5), (3, 64, 1)], vel=0.95)
roll(t1 - 0.4, t1 - 0.02, 38, 30, 102, 0.05)

# ------------------------------------------------------------------ 10 arrest: a mad dash (xylophone zip, 16th-note gallop), a freeze, a thud, cuffs
t0, t1 = S['arrest'], S['empty']
P(t0, XYL=13, TPT=56)
gliss(XYL, t0 + 0.04, [72, 74, 76, 77, 79, 81, 83, 84, 86, 88], 0.045, 78, 0.07)
k = 0
while t0 + 0.5 + k * SIX < tFreeze - 0.02:
    m.note(PIZZ, t0 + 0.5 + k * SIX, 0.07, [48, 55, 52, 55][k % 4], 68 + (8 if k % 4 == 0 else 0)); k += 1
roll(t0 + 0.04, tFreeze - 0.03, 38, 32, 96, 0.05)
m.note(XYL, tFreeze, 0.12, 100, 82); m.note(TUBA, tFreeze + 0.04, 0.26, 31, 82)                  # eek, then a gulp
for i, p in enumerate([43, 43, 45, 47]): m.note(PIZZ, tFreeze + 0.3 + i * 0.12, 0.08, p, 60)     # tiptoeing back
chord(PIZZ, tSackLand, 0.12, (36, 43), 100); m.note(DR, tSackLand, 0.06, 77, 76)
m.note(DR, tCuffs, 0.4, 81, 70); m.note(DR, tCuffs + 0.1, 0.1, 75, 70)
chord(KEY, tShow, 0.6, (84, 88, 91), 64); m.note(GLK, tShow, 0.4, 96, 60)
tCo = we(6, 11, 'collect') + 0.02
chord(TPT, tCo, 0.1, (72, 76, 79), 86); chord(TBN, tCo, 0.1, (55, 60, 64), 82); m.note(TUBA, tCo, 0.1, 36, 86)

# ------------------------------------------------------------------ 11 empty: the band tiptoes behind the whistling prisoner, then drops dead on "cup" and walks down
t0, t1 = S['empty'], S['calendar']; tM = tCupV - 0.03
PROG_E = [(0, 'maj'), (9, 'min7'), (2, 'min7'), (7, 'dom7')]
P(t0, GTR=26, TBN=57)
jazz_drums(t0, tM, 0.7); walk_bass(t0, tM, PROG_E, 2, 76); comp(t0, tM, PROG_E, 2, 48)
tC = we(7, 5, 'cup') + 0.03
for i, (dt, p, d) in enumerate([(0.0, 58, 0.11), (0.12, 57, 0.11), (0.24, 56, 0.11), (0.36, 55, 0.24)]):
    m.note(TBN, tC + dt, d, p, 80); m.note(TUBA, tC + dt, d, p - 24, 74)

# ------------------------------------------------------------------ 12 calendar: a marimba climbs a step for every page; a clock ticks; a clarinet sighs
t0, t1 = S['calendar'], S['walk']
P(t0, KEY=12, CLR=71)
for n in range(7): m.note(KEY, tFlip0 + n * dFlip, 0.14, [72, 74, 76, 77, 79, 81, 83][n], 62 + n * 4)
m.note(KEY, tFlip0 + 7 * dFlip, 0.6, 84, 88)
for k in range(5): m.note(BASS, t0 + 0.05 + k * BEAT, 0.2, 36 if k % 2 == 0 else 43, 70)
for dt, p, d in [(0.0, 79, 0.3), (0.3, 76, 0.3), (0.6, 72, 0.9)]: m.note(CLR, T('calendar', 1.3) + dt, d, p, 56)
gliss(GLK, t1 - 0.28, [79, 83, 86, 91, 95], 0.06, 46)

# ------------------------------------------------------------------ 13-14 walk + pickles: a sunny swing stroll, then the theme starts over on the badge
t0 = S['walk']; g0 = tPBadge - 8 * BEAT; t1 = tPBadge - 0.02
PROG_W = [(0, 'maj'), (7, 'dom7')]
P(t0, GTR=26, CLR=71, KEY=8)
for i, p in enumerate([48, 52, 55]): m.note(PIZZ, t0 + 0.04 + i * 0.12, 0.1, p, 66)
jazz_drums(g0, t1, 0.85, grid=g0); walk_bass(t0 + 0.4, t1, PROG_W, 4, 84, grid=g0); comp(t0 + 0.4, t1, PROG_W, 4, 56, grid=g0)
melody(CLR, g0, t1, [(0, 64, 0.5), (0.5, 67, 0.5), (1, 72, 1), (2, 67, 0.5), (2.5, 64, 0.5), (3, 67, 1), (4, 62, 0.5), (4.5, 65, 0.5), (5, 71, 1), (6, 67, 0.5), (6.5, 65, 0.5), (7, 62, 1)], vel=82)
# the badge pops on the downbeat: a bright C chord and the theme again
TH = [(0, 64, 0.5), (0.5, 67, 0.5), (1, 72, 1), (2, 67, 0.5), (2.5, 64, 0.5), (3, 67, 1)]
chord(GTR, tPBadge, 0.3, (60, 64, 67, 72), 70); m.note(BASS, tPBadge, 0.4, 36, 92); m.note(GLK, tPBadge, 0.4, 96, 54)
melody(CLR, tPBadge + 0.01, S['sniff'] + 0.45, TH, vel=84)

# ------------------------------------------------------------------ 15 sniff: a gallop, a skid, then a curious bassoon creeping up the scale
t0, t1 = S['sniff'], S['parcel']
P(t0, BSN=70, XYL=13)
for k in range(6): m.note(PIZZ, t0 + k * 0.125, 0.08, 48 + k, 62 + k * 4)
m.note(TUBA, tSkid, 0.15, 36, 84)
for k in range(8):
    tt = tSniff + 0.06 + k * 0.22
    if tt > t1 - 0.12: break
    m.note(BSN, tt, 0.1, 52 + k // 2, 74); m.note(XYL, tt + 0.1, 0.06, 76 + (k % 2) * 3, 44)
m.note(CLR, t1 - 0.34, 0.3, 67, 54)

# ------------------------------------------------------------------ 16 parcel: tremolo strings creep up; plucks on each nose bump; wood-block scratching; the bark cuts it dead
t0, t1 = S['parcel'], S['tear']
P(t0, STR=44)
chord(STR, t0, tBark - t0 - 0.02, (43, 49, 55, 58), 36); ramp(STR, 11, t0, tBark, 46, 112, 0.06)
for k in range(3): m.note(PIZZ, tBumps[k], 0.18, [50, 53, 56][k], 90)
k = 0
while tScr0 + k * 0.075 < tScr1: m.note(DR, tScr0 + k * 0.075, 0.04, 76 + (k % 2), 56); k += 1
for k in range(4): m.note(TIMP, t0 + 0.12 + k * 0.45, 0.2, 38, 50 + k * 8); m.note(TIMP, t0 + 0.27 + k * 0.45, 0.2, 38, 38 + k * 8)

# ------------------------------------------------------------------ 17 tear: silence for the rip, then a harp rises with the glow; a choir joins; the gasp
t0, t1 = S['tear'], S['reveal']
P(t0, KEY=46, WW=52, STR=48)
for i, p in enumerate([60, 64, 67, 72, 76, 79, 84, 88]): m.note(KEY, tRip + 0.14 + i * 0.1, 0.5, p, 54 + i * 3)
chord(WW, tRip + 0.2, t1 - tRip - 0.22, (60, 64, 67, 72), 80); ramp(WW, 11, tRip + 0.2, tThere + 0.2, 30, 118, 0.06)
chord(STR, tThere, t1 - tThere - 0.03, (48, 55, 60, 64, 67), 64)
m.note(GLK, tGasp, 0.5, 100, 54)

# ------------------------------------------------------------------ 18 reveal: a timpani roll and a choir under "the World Cup", a sparkle on "World", a brass fanfare after "Cup"
t0, t1 = S['reveal'], S['england']
P(t0, WW=52, STR=48, TPT=56, TBN=57)
chord(WW, t0, t1 - t0 - 0.03, (48, 55, 60, 64, 67, 72), 84); chord(STR, t0, t1 - t0 - 0.03, (36, 48, 55, 60, 64, 67), 70)
roll(t0 + 0.05, tHit - 0.04, 43, 30, 92, 0.05, ch=TIMP)
gliss(GLK, tHit - 0.02, [84, 88, 91, 96, 100, 103], 0.04, 58); m.note(TIMP, tHit, 0.4, 36, 96)
tFan = we(12, 10, 'cup') + 0.04
chord(TPT, tFan, 0.3, (72, 76, 79), 104); chord(TBN, tFan, 0.3, (55, 60, 64), 100); m.note(TUBA, tFan, 0.3, 36, 100); crash(tFan, 88); m.note(TIMP, tFan, 0.4, 36, 118)

# ------------------------------------------------------------------ 19 england: a marching band
t0, t1 = S['england'], S['star']
P(t0, TPT=56, TBN=57)
k = 0
while t0 + k * EIGHTH < t1 - 0.03:
    tt = t0 + k * EIGHTH
    m.note(DR, tt, 0.05, 38, 38 + (22 if k % 2 == 0 else 0))
    if k % 2 == 0: m.note(TUBA, tt, 0.22, [36, 43][(k // 2) % 2], 80)
    k += 1
melody(TPT, t0 + 0.02, t1 - 0.03, [(0, 72, 0.5), (0.5, 72, 0.25), (0.75, 72, 0.25), (1, 79, 1), (2, 76, 0.5), (2.5, 72, 0.5), (3, 79, 1.5)], vel=84)
chord(TPT, t1 - 0.12, 0.12, (72, 76, 79), 96); m.note(DR, t1 - 0.12, 0.2, 49, 74)

# ------------------------------------------------------------------ 20 star: a big-band swing; brass stabs; a rising run into the star
t0, t1 = S['star'], S['strange']
P(t0, GTR=26, BSN=66, TPT=56, TBN=57)
PROG_S = [(0, 'maj'), (5, 'maj'), (7, 'dom7'), (0, 'maj')]
jazz_drums(t0, t1 - 0.03, 1.0); walk_bass(t0, t1 - 0.03, PROG_S, 2, 86); comp(t0, t1 - 0.03, PROG_S, 2, 54)
for b in (1.5, 3.5):
    chord(TPT, t0 + b * BEAT, 0.12, (76, 79, 84), 80); chord(TBN, t0 + b * BEAT, 0.12, (60, 64, 67), 76); chord(BSN, t0 + b * BEAT, 0.12, (67, 72), 72)
melody(BSN, t0 + 0.02, tStar - 0.1, [(0, 79, 0.5), (0.5, 81, 0.5), (1, 84, 1), (2, 81, 0.5), (2.5, 79, 0.5), (3, 76, 0.5)], vel=70)
gliss(GLK, tStar - 0.02, [84, 88, 91, 96, 100], 0.04, 52)
tSt = we(13, 9, 'star') + 0.02
chord(TPT, tSt, 0.1, (79, 83, 86), 88); chord(TBN, tSt, 0.1, (55, 59, 62), 84)

# ------------------------------------------------------------------ 21 strange: a stacked tritone drone, vibraphone pings, a tuba pedal, a drum roll into the next page
t0, t1 = S['strange'], S['again']
P(t0, STR=44, VIB=11)
chord(STR, t0 + 0.02, t1 - t0 - 0.06, (30, 36, 42, 48), 44); ramp(STR, 11, t0, t1, 60, 124, 0.08)
m.note(TUBA, t0 + 0.02, 1.9, 30, 70)
for dt, p in [(0.4, 90), (0.75, 84), (1.15, 90), (1.5, 84)]: m.note(VIB, t0 + dt, 0.8, p, 46)
roll(t1 - 0.4, t1 - 0.03, 38, 20, 84, 0.05)

# ------------------------------------------------------------------ 22 again: a newsroom pizzicato ostinato; a snare hit and a timpani thump as each page lands; a roll into the slam
t0, t1 = S['again'], S['brazil70']
P(t0, STR=48)
k = 0
while t0 + 0.04 + k * EIGHTH < tSlam - 0.04:
    m.note(PIZZ, t0 + 0.04 + k * EIGHTH, 0.1, [50, 50, 57, 50, 53, 50, 57, 50][k % 8], 54 + (8 if k % 2 == 0 else 0) + k); k += 1
for tp in tPapers[:3]: m.note(DR, tp + 0.48, 0.1, 38, 84); m.note(TIMP, tp + 0.48, 0.3, 38, 82)
roll(tPapers[3] + 0.08, tSlam - 0.03, 38, 40, 112, 0.045)
m.note(TIMP, tSlam, 0.7, 36, 124); m.note(TUBA, tSlam, 0.4, 28, 110)

# ------------------------------------------------------------------ 23 brazil70: a samba batucada: surdo, agogo, tamborim, shaker, congas, cuica, brass and a nylon guitar
SAMBA = [(7, 'maj'), (2, 'dom7')]
AGO = {0: 68, 2: 67, 4: 68, 5: 67, 7: 68, 9: 67, 11: 68, 12: 67}
TAM = (0, 3, 4, 6, 8, 11, 12, 14)
def samba(t0, t1, g0, vel=1.0, brass=True, cuica=True):
    k = int(np.ceil((t0 - g0) / SIX - 1e-6))
    while True:
        tt = g0 + k * SIX
        if tt >= t1 - 0.03: break
        s = k % 16; pc, kind = SAMBA[(k // 8) % 2]
        if s in (0, 8): m.note(DR, tt, 0.2, 86, 82 * vel)
        if s in (4, 12): m.note(DR, tt, 0.25, 87, 98 * vel)
        m.note(DR, tt, 0.04, 70, (46 if s % 4 == 0 else 30) * vel)
        if s in AGO: m.note(DR, tt, 0.1, AGO[s], 62 * vel)
        if s in TAM: m.note(DR, tt, 0.04, 76 if s % 2 else 77, 56 * vel)
        if s in (6, 14): m.note(DR, tt, 0.08, 63, 66 * vel)
        if s in (3, 11): m.note(DR, tt, 0.08, 64, 58 * vel)
        if s == 0: m.note(BASS, tt, 0.34, bpc(pc), 90 * vel)
        if s == 6: m.note(BASS, tt, 0.2, bpc(pc) + 7, 80 * vel)
        if s == 8: m.note(BASS, tt, 0.34, bpc(pc) + 12, 84 * vel)
        if s == 14: m.note(BASS, tt, 0.2, bpc(pc) + 7, 78 * vel)
        if s in (2, 6, 10, 14):
            for p in voice(48 + pc, kind, 57, 74): m.note(GTR, tt, 0.1, p, 54 * vel)
        if brass and s in (2, 6, 11):
            for p in voice(60 + pc, kind, 67, 86): m.note(TPT, tt, 0.1, p, 78 * vel)
            for p in voice(48 + pc, kind, 55, 68): m.note(TBN, tt, 0.1, p, 70 * vel)
        if cuica and s == 15 and (k // 16) % 2 == 1: m.note(DR, tt, 0.12, 79, 72 * vel)
        k += 1
t0, t1 = S['brazil70'], S['forever']; g0 = tThird - 4 * BEAT
P(t0, GTR=24, TPT=56, TBN=57)
for dt, n, d in [(0.0, 71, 0.1), (0.16, 71, 0.1), (0.32, 72, 0.3)]: m.note(DR, t0 + dt, d, n, 72)       # the apito: tweet tweet tweeet
k = 0
while t0 + 0.12 + k * SIX < g0 - 0.01: m.note(DR, t0 + 0.12 + k * SIX, 0.04, 76 + (k % 2), 40 + k * 3); k += 1   # tamborim fill
samba(g0, t1, g0, 0.95)

# ------------------------------------------------------------------ 24 forever: the samba goes quiet while the cleaner wipes; it stops dead on the chain; a cold low chord; the lock
t0, t1 = S['forever'], S['rio']
samba(t0, tChain - 0.03, g0, 0.8, brass=False, cuica=False)
P(tChain + 0.1, STR=48)
chord(STR, tChain + 0.1, t1 - tChain - 0.12, (31, 38, 46, 50), 54); ramp(STR, 11, tChain + 0.1, t1, 50, 120, 0.08)
m.note(TIMP, tLock + 0.04, 0.6, 31, 96); m.note(TUBA, tLock + 0.04, 0.5, 28, 80)

# ------------------------------------------------------------------ 25 rio: E minor night noir: muted trumpet, vibraphone, creeping bass
t0, t1 = S['rio'], S['rio_in']
PROG_R = [(4, 'min7'), (9, 'min7'), (2, 'dom7'), (4, 'min7')]
P(t0, TPT=59, VIB=11, GTR=26, STR=44)
walk_bass(t0, t1 - 0.02, PROG_R, 2, 78)
for k in range(4): m.note(DR, t0 + k * BEAT, 0.05, 37 if k % 2 else 42, 44)
comp(t0, t1 - 0.02, PROG_R, 2, 44)
melody(TPT, t0 + 0.04, t1 - 0.04, [(0, 71, 0.5), (1, 74, 0.5), (2, 72, 1), (3, 71, 0.5)], vel=62)
chord(VIB, t0 + 0.3, 1.4, (64, 67, 71, 74), 40)
chord(STR, t0, t1 - t0 - 0.04, (40, 47, 52), 30)

# ------------------------------------------------------------------ 26 rio_in: a timpani roll and tremolo strings build under the crowbar; the break is an orchestral hit; a sneaky exit
t0, t1 = S['rio_in'], S['nodog']
P(t0, STR=44, TPT=59)
roll(t0, tBreak - 0.04, 43, 28, 112, 0.05, ch=TIMP)
chord(STR, t0, tBreak - t0 - 0.03, (40, 47, 52, 56), 48); ramp(STR, 11, t0, tBreak, 40, 120, 0.06)
for i, p in enumerate([52, 54, 56, 58, 60, 62]): m.note(VIB, tSwing0 + i * 0.06, 0.2, p + 12, 48 + i * 4)
chord(STR, tBreak, 0.28, (40, 46, 52, 58), 112); m.note(TIMP, tBreak, 0.5, 40, 118); chord(TPT, tBreak, 0.2, (64, 70), 88); crash(tBreak, 70)
k = 0
while tBreak + 0.34 + k * EIGHTH < t1 - 0.05:
    m.note(PIZZ, tBreak + 0.34 + k * EIGHTH, 0.1, [52, 55, 59, 55][k % 4], 64); k += 1
m.note(XYL, tGrabR, 0.2, 91, 66); m.note(GLK, tGrabR, 0.4, 98, 56)

# ------------------------------------------------------------------ 27 nodog: a lonely oboe over soft strings; a harp pluck for the leash; a bassoon 'huh'; a tuba shrug
t0, t1 = S['nodog'], S['end']
P(t0, WW=68, STR=48, KEY=46, BSN=70)
chord(STR, t0, t1 - t0 - 0.04, (45, 52, 57, 60), 40); ramp(STR, 11, t0, t1, 60, 100, 0.1)
for b, p, d in [(0, 76, 2), (2, 74, 1), (3, 72, 1), (4, 71, 1.4)]: m.note(WW, t0 + 0.1 + b * BEAT, d * BEAT * 0.95, p, 66)
gliss(KEY, tLift, [57, 60, 64, 69], 0.12, 56, 0.9)
m.note(BSN, tScratch0 + 0.1, 0.3, 45, 76); m.note(BSN, tScratch0 + 0.45, 0.3, 43, 72)
m.note(TUBA, tShrug2 + 0.28, 0.4, 33, 82)

# ------------------------------------------------------------------ 28 end: the cup returns to a warm theme, dissolves to a falling harp, the dog tilts its head: an open question
t0 = S['end']
P(t0, KEY=8, WW=46, STR=48, CLR=71)
m.note(KEY, t0 + 0.1, 0.8, 88, 40); m.note(KEY, t0 + 0.5, 0.8, 84, 38)
chord(STR, t0 + 0.04, tVan - t0 - 0.06, (48, 55, 60, 64, 67), 50); ramp(STR, 11, t0, tVan, 50, 100, 0.1)
gliss(KEY, tApp + 0.05, [72, 76, 79, 84, 88, 91], 0.06, 56, 0.6)
melody(CLR, tApp + 0.3, tVan - 0.02, [(0, 64, 0.5), (0.5, 67, 0.5), (1, 72, 1), (2, 69, 1.5)], vel=70)
P(tVan, STR=48)
gliss(WW, tVan, [96, 91, 88, 84, 79, 76, 72], 0.07, 62, 0.7)
chord(STR, tVan + 0.04, tQ - tVan - 0.06, (41, 53, 56, 60, 63), 52)                              # the colour drops to a bittersweet minor
for dt, p in [(0.12, 84), (0.6, 80), (1.1, 77)]: m.note(KEY, tVan + dt, 0.8, p, 46)
m.note(CLR, tQ, 0.16, 67, 70); m.note(CLR, tQ + 0.2, 0.7, 72, 74); m.note(PIZZ, tQ, 0.12, 60, 70)  # the '?' pops: a rising two-note question
tRing = tQ + 0.15; RING = D - tRing - 0.05
chord(STR, tRing, RING, (36, 43, 50, 55, 62), 66); ramp(STR, 11, tRing, D, 70, 118, 0.1)
m.note(TIMP, tRing, 0.9, 36, 70)
tTw = D - 0.8
m.note(KEY, tTw, 0.6, 91, 58); m.note(KEY, tTw + 0.14, 0.8, 98, 62)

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

WSE = np.array([(w['s'], w['e']) for w in timing['words']])
DUCK = 0.5   # an effect that falls on a word is turned down by up to this fraction (a hit marked keep=True is left alone)
def speech_cov(a, b):
    """fraction of [a, b] that has a spoken word in it"""
    if b <= a: return 0.0
    ov = np.clip(np.minimum(WSE[:, 1], b) - np.maximum(WSE[:, 0], a), 0, None)
    return float(min(1.0, ov.sum() / (b - a)))
def auto_under(at, dur, keep=False):
    return 1.0 if keep else 1.0 - DUCK * speech_cov(at, at + min(dur, 0.4))
class Bus:
    def __init__(self): self.x = np.zeros((N + SR * 4, 2))
    def add(self, s, at, gain=1.0, pan=0.0, keep=False):
        gain = gain * auto_under(at, len(s) / SR, keep)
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
def addat(x, s, i):
    """x[i:] += s, clipped to the buffer (an event that starts past the end is dropped instead of raising)"""
    i = int(i)
    if i < 0 or i >= len(x): return
    n = min(len(s), len(x) - i); x[i:i + n] += s[:n]
def under(tt, d):   # texture sounds (brush strokes, bell clanks) sit 4 dB lower where they fall on a word
    return 0.6 if talking(tt, tt + d) else 1.0



# ------------------------------------------------------------------ new for this film
def stereo(x, p0, p1=None):
    """pan a mono sound (-1 left .. +1 right); with p1 the pan sweeps from p0 to p1. returns (L, R)"""
    n = len(x); p = np.full(n, float(p0)) if p1 is None else np.linspace(p0, p1, n)
    return x * np.cos((p + 1) * np.pi / 4) * 1.414, x * np.sin((p + 1) * np.pi / 4) * 1.414
def _add2(self, L, R, at, gain=1.0, keep=False):
    gain = gain * auto_under(at, len(L) / SR, keep)
    i = int(at * SR)
    for c, s in enumerate((L, R)):
        s = np.asarray(s, float).copy(); k1, k2 = min(len(s), int(0.002 * SR)), min(len(s), int(0.006 * SR))
        s[:k1] *= np.linspace(0, 1, k1); s[len(s) - k2:] *= np.linspace(1, 0, k2)
        j = i
        if j < 0: s = s[-j:]; j = 0
        n = min(len(s), len(self.x) - j)
        if n > 0: self.x[j:j + n, c] += s[:n] * gain
Bus.add2 = _add2

def powerdown(dur=1.0):
    """the spotlight is cut: a falling hum, a heavy thump and a relay clunk"""
    t = t_(dur); f = 190 * np.exp(-t * 6.0) + 30
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.0)
    return mx(tone * 0.9, lp(noise(dur), 220) * np.exp(-t * 12) * 1.2, click(900, 0.04) * 1.4)
def lamp_buzz(dur=0.27):
    t = t_(dur); gate = (np.sin(2 * np.pi * 14 * t + 3 * np.sin(2 * np.pi * 4 * t)) > -0.1).astype(float)
    hum = np.sin(2 * np.pi * 120 * t) + 0.5 * np.sin(2 * np.pi * 240 * t) + 0.25 * np.sin(2 * np.pi * 360 * t)
    return fade(lp(hum * lp(gate, 200), 3500) * 0.35 + bp(noise(dur), 2000, 6000) * 0.1 * gate, 0.01, 0.02)
def bus_pass(dur=1.7, peak=0.14, wid=0.3):
    """a double-decker diesel passing: chugging engine, a rush of air, loudest at `peak` (fraction of dur)"""
    t = t_(dur); u = t / dur; app = np.exp(-((u - peak) / wid) ** 2); f = 44 * (1.2 - 0.3 * u)
    eng = lp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + np.sin(2 * np.pi * np.cumsum(2 * f) / SR) * 0.35, 520) * (0.65 + 0.35 * np.sin(2 * np.pi * 23 * t))
    return (eng + lp(noise(dur), 2200) * 0.45 + bp(noise(dur), 400, 1500) * 0.35) * app
def taxi_horn():
    def one(d=0.2):
        t = t_(d); x = np.sign(np.sin(2 * np.pi * 370 * t)) * 0.45 + np.sin(2 * np.pi * 740 * t) * 0.25 + np.sin(2 * np.pi * 555 * t) * 0.2
        return lp(x, 2600) * env(len(t), 0.004, 0.06, hold=0.1) * 0.8
    return np.concatenate([one(0.2), np.zeros(int(0.09 * SR)), one(0.3)])
def type_tick(): return mx(click(2600, 0.012) * 0.8, lp(thud(0.03), 500) * 0.25)
def glass_slide(dur=0.45):
    t = t_(dur); f = 1900 + 500 * np.sin(2 * np.pi * 7 * t)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * t)) * 0.18 + bp(noise(dur), 2500, 6500) * 0.22
    return fade(x * np.sin(np.pi * t / dur), 0.04, 0.1)
def glass_wipe(dur=0.9, rate=9.0):
    """a cloth squeaking across a pane: noise strokes and a squeak at every reversal"""
    t = t_(dur); stroke = np.abs(np.sin(rate / 2 * t)) ** 0.8
    x = bp(noise(dur), 2600, 7000) * (0.15 + 0.85 * stroke) * 0.35
    k = 0
    while (k + 1) * np.pi / (rate / 2) < dur - 0.2:
        s = squeak(rng.uniform(2800, 3600), 0.16, bool(k % 2)) * 0.4; i = int((k + 1) * np.pi / (rate / 2) * SR - 0.04 * SR); addat(x, s, i); k += 1
    return fade(x, 0.05, 0.1)
def glass_break():
    d = 1.3; t = t_(d)
    crack = hp(noise(0.03), 2500) * env(int(0.03 * SR), 0.0003, 0.006) * 2.2
    pings = np.zeros(int(d * SR))
    for _ in range(70):
        tt = rng.uniform(0, 0.9) ** 1.6; f = rng.uniform(2500, 8500); ln = int(0.07 * SR * rng.uniform(0.5, 1.5))
        s = np.sin(2 * np.pi * f * np.arange(ln) / SR) * np.exp(-np.arange(ln) / SR * rng.uniform(40, 90)) * rng.uniform(0.2, 1) * (1 - tt / 1.1); i = int(tt * SR)
        addat(pings, s, i)
    body = lp(noise(d), 3500) * np.exp(-t * 14) * 0.9
    out = mx(crack, pings * 0.5, body, pad(lp(thud(0.4), 500) * 0.6, 0.0))
    w = np.clip((t - 0.05) / 0.08, 0, 1)                    # the crack stays bright for 50 ms, the tail goes dark (a word is spoken over it)
    return out[:len(t)] * (1 - w) + lp(out[:len(t)], 2800) * w
def bin_clang():
    return mx(clank(300, 0.9, 1.0) * 0.8, pad(clank(520, 0.5, 0.8) * 0.4, 0.08), bp(noise(0.3), 800, 5000) * np.exp(-t_(0.3) * 14) * 0.4, lp(thud(0.3), 500) * 0.4)
def boot_squelch():
    d = 0.4; t = t_(d); x = bp(noise(d), 200, 900) * np.sin(np.pi * t / d) ** 2 * 0.8
    for k in range(4): x = mx(x, pad(sweep(180 + 90 * k, 650 + 60 * k, 0.05) * env(int(0.05 * SR), 0.002, 0.016) * 0.4, 0.06 + k * 0.07)[:len(t)])
    return x[:len(t)]
def boot_thud(): return mx(lp(thud(0.3), 700) * 1.0, rustle(0.12) * 0.4, pad(lp(thud(0.15), 500) * 0.4, 0.14))
def paper_rip(dur=0.45):
    t = t_(dur); n = hp(noise(dur), 1400)
    return n * (0.35 + 0.65 * np.abs(np.sin(2 * np.pi * 55 * t + 3 * np.sin(2 * np.pi * 7 * t)))) * np.exp(-t * 3.6) * np.minimum(1, t / 0.005) * 0.9
def paper_flick():
    d = 0.07; t = t_(d); return bp(noise(d), 1800, 7000) * env(len(t), 0.002, 0.02) * np.sin(np.pi * t / d) * 0.8
def paper_slap(): return mx(slap(0.09, 3000) * 0.7, lp(thud(0.12), 600) * 0.4, rustle(0.15) * 0.3)
def crumple(dur=0.4):
    x = np.zeros(int(dur * SR))
    for _ in range(int(dur * 60)):
        i = int(rng.uniform(0, dur - 0.03) ** 1.3 / dur ** 0.3 * SR); s = bp(noise(0.02), 1500, 7000) * env(int(0.02 * SR), 0.0005, 0.006) * rng.uniform(0.2, 1); addat(x, s, i)
    return fade(x * 0.6, 0.01, 0.1)
def scratch_paper(dur=0.3):
    t = t_(dur); return fade(bp(noise(dur), 1200, 6500) * (0.2 + 0.8 * np.abs(np.sin(2 * np.pi * 10 * t))) * 0.5, 0.01, 0.05)
def coins(n=8, spread=0.45):
    x = np.zeros(int((spread + 0.5) * SR))
    for k in range(n):
        tt = rng.uniform(0, spread) ** 1.2 / spread ** 0.2; s = ching(rng.uniform(3000, 5600), 0.3) * rng.uniform(0.2, 0.6) * (1 - 0.5 * tt / spread); i = int(tt * SR); addat(x, s, i)
    return x
def sack_thump(): return mx(lp(thud(0.4), 450) * 1.1, rustle(0.2) * 0.5, pad(coins(3, 0.08) * 0.3, 0.02)[:int(0.4 * SR)])
def cuff_click():
    return mx(click(3200, 0.012) * 1.2, pad(click(3600, 0.012) * 1.2, 0.05), pad(click(4000, 0.012) * 1.2, 0.1), pad(clank(1200, 0.35, 0.6) * 0.5, 0.16))
def shoe(kind='pave', amp=1.0):
    if kind == 'grav':
        d = 0.16; t = t_(d); x = mx(bp(noise(d), 700, 5500) * env(len(t), 0.002, 0.05) * (0.5 + 0.5 * np.abs(lp(noise(d), 80) * 5)) * 0.8, lp(thud(0.1), 400) * 0.3)[:len(t)]
    elif kind == 'soft':
        d = 0.12; t = t_(d); x = lp(noise(d), 900) * env(len(t), 0.002, 0.03) * 0.5 + np.sin(2 * np.pi * (100 * np.exp(-t * 50) + 55) * t) * np.exp(-t * 40) * 0.6
    elif kind == 'run':
        d = 0.07; t = t_(d); x = bp(noise(d), 1500, 6000) * env(len(t), 0.0008, 0.01) * 0.8 + np.sin(2 * np.pi * (130 * np.exp(-t * 60) + 80) * t) * np.exp(-t * 50) * 0.5
    else:
        d = 0.09; t = t_(d); x = bp(noise(d), 1400, 5200) * env(len(t), 0.0008, 0.012) * 0.9 + np.sin(2 * np.pi * (120 * np.exp(-t * 60) + 70) * t) * np.exp(-t * 45) * 0.7
    return x * amp
def paw():
    d = 0.04; t = t_(d); return bp(noise(d), 2500, 7000) * env(len(t), 0.0005, 0.007) * 0.8 + np.sin(2 * np.pi * 90 * t) * np.exp(-t * 80) * 0.25
def collar(n=1):
    x = np.zeros(int(0.4 * SR))
    for k in range(n):
        s = ching(rng.uniform(3000, 4600), 0.22) * rng.uniform(0.5, 1.0); i = int(rng.uniform(0, 0.12) * SR) + int(k * 0.05 * SR); addat(x, s, i)
    return x * 0.5
def clink(f=3300): return mx(ching(f, 0.5) * 0.6, clank(1800, 0.25, 0.5) * 0.15)
def pant(dur=1.0):
    t = t_(dur); gate = np.clip(np.sin(2 * np.pi * 4.5 * t), 0, 1) ** 1.5
    return fade(bp(noise(dur), 900, 4200) * gate * 0.4, 0.1, 0.15)
def sniffs(n=8, gap=0.1):
    x = np.zeros(int((n * gap + 0.3) * SR)); tt = 0.0
    for k in range(n):
        d = 0.06 + rng.uniform(0, 0.02); t = t_(d); s = bp(noise(d), 1200, 6000) * np.sin(np.pi * t / d) ** 1.5 * rng.uniform(0.6, 1.0)
        i = int(tt * SR); addat(x, s, i); tt += gap * (1.7 if k % 3 == 2 else 1.0)
    return x * 0.55
def bark(f0=500, d=0.17):
    t = t_(d); f = f0 * (1.15 - 0.45 * t / d); ph = np.cumsum(f) / SR; src = np.sign(np.sin(2 * np.pi * ph)) * 0.5 + (2 * (ph % 1) - 1) * 0.5
    v = bp(src, 380, 900) * 1.0 + bp(src, 1100, 2300) * 0.6 + bp(noise(d), 700, 3500) * 0.3
    return v * env(len(t), 0.004, d * 0.45) * 0.9
def whimper():
    d = 0.32; t = t_(d); f = 430 + 160 * np.sin(np.pi * np.minimum(1, t / d * 1.1)) + 14 * np.sin(2 * np.pi * 8 * t)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.25 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * np.sin(np.pi * t / d) ** 0.8 * 0.35
def cheer(dur=2.0, seed=1):
    """a stadium roar: a swell of band-limited noise with moving vowel formants and a 6 Hz ripple"""
    r = np.random.default_rng(seed); t = t_(dur); u = t / dur
    swell = np.minimum(1, u / 0.16) * np.exp(-np.maximum(0, u - 0.35) * 1.6)
    body = bp(noise(dur), 300, 3200) * (0.75 + 0.25 * np.sin(2 * np.pi * 6 * t + r.uniform(0, 6)))
    form = sum(bp(noise(dur), fc * 0.88, fc * 1.22) * a * (0.55 + 0.45 * np.sin(2 * np.pi * (0.45 + 0.27 * i) * t + r.uniform(0, 6))) for i, (fc, a) in enumerate([(520, 0.9), (1300, 0.7), (2700, 0.35)]))
    return (body * 0.7 + form * 0.6) * swell
def crowd(dur, seed=0):
    r = np.random.default_rng(seed); t = t_(dur)
    return bp(noise(dur), 200, 2600) * (0.62 + 0.22 * np.sin(2 * np.pi * 0.31 * t + r.uniform(0, 6)) + 0.16 * np.sin(2 * np.pi * 0.83 * t + r.uniform(0, 6))) * 0.5
def applause(dur=1.5, dens=110):
    x = np.zeros(int(dur * SR))
    for _ in range(int(dur * dens)):
        i = int(rng.uniform(0, dur - 0.02) * SR); s = bp(noise(0.012), 1500, 6500) * env(int(0.012 * SR), 0.0004, 0.004) * rng.uniform(0.2, 1.0); addat(x, s, i)
    return fade(lp(x, 7000) * 0.5, 0.15, 0.2)
def rattle(dur=0.9):
    """a wooden football rattle: a fast ratchet that slows as it dies"""
    x = np.zeros(int(dur * SR)); tt = 0.0; step = 0.028
    while tt < dur - 0.03:
        s = bp(noise(0.02), 1200, 4200) * env(int(0.02 * SR), 0.0004, 0.006) * rng.uniform(0.5, 1.0) * (1 - 0.3 * tt / dur) * (1.0 if int(tt / 0.115) % 2 == 0 else 0.55)
        i = int(tt * SR); addat(x, s, i); tt += step * (1 + 0.8 * tt / dur)
    return fade(x * 0.9, 0.01, 0.2)
def flashbulb():
    popz = lp(noise(0.02), 3000) * env(int(0.02 * SR), 0.0003, 0.006) * 1.4; z = t_(0.25)
    return mx(popz, pad(hp(noise(0.25), 3500) * np.exp(-z * 18) * 0.25, 0.01), lp(thud(0.1), 400) * 0.3)
def shutter_click(): return mx(click(3600, 0.01), pad(click(2400, 0.01), 0.03))
def rec_scratch(dur=0.36):
    t = t_(dur); u = t / dur; f = 140 * (1 + 5 * np.abs(np.sin(np.pi * 3.5 * u ** 0.7)))
    src = (2 * ((np.cumsum(f) / SR) % 1) - 1) * 0.6 + noise(dur) * 0.35
    return fade(bp(src, 350, 4800) * np.minimum(1, t / 0.01) * np.exp(-np.maximum(0, u - 0.7) * 8), 0.005, 0.04) * 0.9
def soft_pulse(f=330, d=0.24):
    t = t_(d); return np.sin(2 * np.pi * f * t) * np.exp(-t * 9) * np.minimum(1, t / 0.01) * 0.6 + lp(thud(d), 200) * 0.35
def chain_drop():
    d = 1.1; x = np.zeros(int(d * SR)); tt = 0.0
    for k in range(18):
        s = clank(rng.uniform(1500, 3800), 0.22, 1.0) * rng.uniform(0.2, 0.7) * (1 - k / 22); i = int(tt * SR); addat(x, s, i); tt += rng.uniform(0.012, 0.05) * (1 + k * 0.12)
    return mx(x * 0.6, lp(thud(0.35), 350) * 1.0)
def padlock(): return mx(click(2600, 0.012) * 1.3, pad(clank(1400, 0.35, 0.5) * 0.6, 0.012), pad(lp(thud(0.2), 700) * 0.7, 0.02))
def torch_click(): return mx(click(1800, 0.02) * 1.2, pad(tap(900, 0.5), 0.03))
def fly_buzz(dur, w=16.0):
    t = t_(dur); f = 190 + 25 * np.sin(2 * np.pi * 3.1 * t)
    x = bp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + np.sin(2 * np.pi * np.cumsum(2 * f) / SR) * 0.3, 150, 1100) * (0.75 + 0.25 * np.sin(w * t))
    p = 0.7 * np.cos(w * t); return fade(x, 0.08, 0.1) * np.cos((p + 1) * np.pi / 4) * 1.414, fade(x, 0.08, 0.1) * np.sin((p + 1) * np.pi / 4) * 1.414
def clock_ticks(dur, period=1.0, f=3400):
    x = np.zeros(int(dur * SR)); k = 0
    while k * period / 2 < dur - 0.05:
        s = mx(click(f * (1.0 if k % 2 == 0 else 0.8), 0.012) * 0.6, lp(thud(0.04), 700) * 0.15); i = int(k * period / 2 * SR); addat(x, s, i); k += 1
    return x
def vanish_fx():
    return mx(whoosh(0.8, 300, 5000) * 0.35, sparkle(8, 3800), pad(sparkle(5, 5200) * 0.7, 0.25))
def reverbed(x, rt=0.9, wet=0.45, seed=3): return reverb(np.concatenate([x, np.zeros(int(rt * SR))]), rt, wet, seed)
def type_ticks(bus, t0, n, gain=0.09, cps=22):
    for k in range(n):
        tt = t0 + k / cps; bus.add(type_tick(), tt, gain * under(tt, 0.03), 0.0)

# ---- ambience beds, one per run of shots in the same place and light
def bed_of(kind, dur, seed):
    t = t_(dur)
    if kind == 'stage': return lp(noise(dur), 260) * 0.7 + np.sin(2 * np.pi * 120 * t) * 0.03 + wind(dur, 300, 0.3, seed) * 0.4
    if kind == 'city': return wind(dur, 500, 0.5, seed) + lp(noise(dur), 130) * (0.6 + 0.3 * np.sin(2 * np.pi * 0.4 * t + seed)) * 1.2 + birdsong(dur, 0.5, seed) * 0.12
    if kind == 'hall': return wind(dur, 900, 0.3, seed) * 0.55 + bp(noise(dur), 250, 700) * 0.14 * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 0.37 * t))) + lp(noise(dur), 160) * 0.3
    if kind == 'theftroom': return lp(noise(dur), 240) * 0.5 + clock_ticks(dur, 1.0) * 0.4 + wind(dur, 350, 0.3, seed) * 0.4
    if kind == 'office': return lp(noise(dur), 260) * 0.45 + clock_ticks(dur, 1.0) * 0.55 + wind(dur, 400, 0.3, seed) * 0.25
    if kind == 'park': return birdsong(dur, 1.8, seed) * 0.55 + wind(dur, 600, 0.4, seed) * 0.6
    if kind == 'suburb': return birdsong(dur, 2.8, seed) * 0.7 + wind(dur, 500, 0.4, seed) * 0.5
    if kind == 'stadium': return crowd(dur, seed) * 1.0 + lp(noise(dur), 140) * 0.4
    if kind == 'press': return crowd(dur, seed) * 0.8 + applause(dur, 70) * 0.6
    if kind == 'azteca': return crowd(dur, seed) * 1.0 + lp(noise(dur), 140) * 0.4 + cicadas(dur, 6800) * 0.12
    if kind == 'cabinet': return lp(noise(dur), 220) * 0.5 + wind(dur, 700, 0.3, seed) * 0.3 + clock_ticks(dur, 1.0, 2800) * 0.18
    if kind == 'rio': return crickets(dur, 4300, seed) * 0.55 + cicadas(dur, 5200) * 0.3 + water(dur) * 0.3 + wind(dur, 400, 0.4, seed) * 0.3
    return wind(dur, 400, 0.3, seed)


sfx = Bus()
amb = Bus()
A = sfx.add

# ---- ambience beds
GROUPS = [(['hero', 'dog_hook'], 'stage'), (['london'], 'city'), (['hall'], 'hall'), (['theft'], 'theftroom'), (['police'], 'city'), (['ransom', 'money'], 'office'),
          (['stakeout', 'arrest', 'empty'], 'park'), (['calendar'], 'office'), (['walk', 'pickles', 'sniff', 'parcel', 'tear', 'reveal'], 'suburb'), (['england'], 'stadium'),
          (['star'], 'press'), (['strange', 'again'], 'stage'), (['brazil70'], 'azteca'), (['forever'], 'cabinet'), (['rio', 'rio_in'], 'rio'), (['nodog'], 'cabinet'), (['end'], 'stage')]
assert [n for g, _ in GROUPS for n in g] == NAMES
BED_GAIN = {'stage': 0.9, 'city': 1.0, 'hall': 1.0, 'theftroom': 0.9, 'office': 0.95, 'park': 1.0, 'suburb': 1.0, 'stadium': 1.2, 'press': 1.1, 'azteca': 1.2, 'cabinet': 0.9, 'rio': 1.0}
for gi, (names, kind) in enumerate(GROUPS):
    a, b = S[names[0]], (D if names[-1] == 'end' else ENDS[names[-1]])
    s = bed_of(kind, b - a + 0.12, gi + 1)
    s = s / (np.sqrt(np.mean(s ** 2)) + 1e-9) * 0.1 * BED_GAIN[kind]
    amb.add(fade(s, 0.05, 0.08), a - 0.04, 1.0, keep=True)

# ---- 01 hero: the spotlight hums on; the lamp flickers; the lights are cut on "stole" and the cup is gone
A(ding(2093, 0.9), 0.04, 0.12)
A(lamp_buzz(tBlack - tFlick - 0.02), tFlick, 0.3, 0.1)
A(powerdown(1.0), tBlack - 0.01, 0.7)
A(whoosh(0.4, 300, 3000), tSpark0 - 0.02, 0.1, 0.2); A(sparkle(5, 4200), tSpark0, 0.18, -0.1)
# ---- 02 dog_hook: panting; the cup pops back on its pedestal (on "it")
A(pant(1.2), S['dog_hook'] + 0.45, 0.1, 0.2)
A(mx(pop(300, 1200, 0.08), boing(300, 0.3, 0.6) * 0.5), tDogPop, 0.26)
A(sparkle(6, 4800), tDogPop + 0.03, 0.18); A(ding(3136, 0.9), tDogPop + 0.05, 0.1)
# ---- 03 london: a bus and a taxi pass, the taxi honks, the title is typed
L_, R_ = stereo(bus_pass(1.6, 0.12, 0.28), -0.75, 0.9); sfx.add2(L_, R_, S['london'] - 0.02, 0.33)
L_, R_ = stereo(bus_pass(3.2, 0.5, 0.2), -0.9, 0.95); sfx.add2(L_, R_, S['london'] + 0.4, 0.2)
A(taxi_horn(), tCab - 0.42, 0.14, -0.3)
type_ticks(sfx, tLTag, 19, 0.1)
# ---- 04 hall: a far-off visitor strolls past on the marble; a glint on the glass
for tt in steps_of(lambda lt: walk_phase(1.15 * lt, 0.2), 'hall', 0, 3.2):
    p = 0.55 - 1.1 * (tt - S['hall']) / 3.2; A(reverbed(shoe('pave', 0.5), 1.0, 0.55), tt, 0.1, p)
A(rustle(0.25) * 0.8, T('hall', 0.4), 0.1, 0.5)
A(sparkle(1, 6200), tGlint, 0.16, -0.2); A(ding(3951, 0.5), tGlint + 0.02, 0.1)
# ---- 05 theft: soft creeping steps, the glass lid slides up, a grab, the cup disappears into the coat, a wink, a sneaky walk-off
th_phase = lambda lt: walk_phase(0.85 * ssf(0, 0.45, lt) + max(0, lt - 1.95) * 1.1, 0.2)
th_walk = lambda lt: ssf(0, 0.08, lt) * (1 - ssf(0.38, 0.45, lt)) + ssf(1.95, 2.05, lt)
for tt in steps_of(th_phase, 'theft', 0, 2.19, 2, th_walk): A(reverbed(shoe('soft', 0.6), 0.7, 0.4), tt, 0.28, 0.0)
type_ticks(sfx, tTagTheft, 22, 0.09)
A(glass_slide(tLid1 - tLid0 + 0.05), tLid0, 0.22, 0.1)
A(rustle(0.3), tGrab0 + 0.04, 0.22, 0.1); A(rustle(0.35), T('theft', 0.95), 0.22, 0.0)
A(sparkle(4, 5200), tGone, 0.14, 0.0); A(poof(500), tGone, 0.14)
A(ding(3951, 0.4), tWink, 0.1, 0.2)
# ---- 06 police: the bin lid clangs open, a boot comes out with a squelch and is tossed away, a whip-pan to the post box, a knock, a shrug
A(bin_clang(), tLidB, 0.5, -0.35)
A(boot_squelch(), tBootUp, 0.3, -0.4)
L_, R_ = stereo(whoosh(0.3, 250, 1800), -0.2, -0.8); sfx.add2(L_, R_, tToss + 0.05, 0.2)
A(boot_thud(), tLand, 0.45, -0.75)
L_, R_ = stereo(whoosh(0.42, 300, 2500), -0.7, 0.7); sfx.add2(L_, R_, tPan0, 0.16)
A(mx(tap(1500, 0.8) * 0.6, clank(700, 0.3, 0.3) * 0.2), tBend + 0.32, 0.22, 0.4)
A(rustle(0.3), tShrug + 0.02, 0.2, 0.3)
# ---- 07 ransom: the envelope, the letter, a gasp
A(paper(), tEnv, 0.3, 0.0); A(rustle(0.4), tLetter, 0.3, 0.0)
A(gasp(0.3), tShock - 0.03, 0.32, 0.0)
# ---- 08 money: a slide-whistle fall and a thump on "pounds"; coins roll out
A(slide_whistle(2400, 800, tBag - tFall), tFall, 0.08, 0.0)
A(sack_thump(), tBag, 0.6, 0.0); A(coins(10, 0.5), tBag + 0.04, 0.2, 0.0); A(sparkle(5, 5000), tBag + 0.06, 0.1, 0.0)
# ---- 09 stakeout: the go-between's steps on the path, newsprint crinkles
for tt in steps_of(lambda lt: walk_phase(1.5 * lt, 0.22), 'stakeout', 0, 1.475):
    A(shoe('grav', 0.55), tt, 0.28, 0.6 - 0.4 * (tt - S['stakeout']) / 1.475)
A(rustle(0.3) * 0.7, T('stakeout', 0.35), 0.1, -0.5)
# ---- 10 arrest: the paper is flung, three men run, the freeze (eek!), the sack thumps down, the grab, cuffs, the sack held up
A(paper(), tBurst + 0.02, 0.3, -0.5)
for tt in steps_of(lambda lt: walk_phase(1.1 * min(lt, 0.5), 0.22), 'arrest', 0, 0.56, 2, lambda lt: 1 - ssf(0.46, 0.56, lt)): A(shoe('grav', 0.5), tt, 0.2, 0.2)
def _run(L, off, lo, hi): return lambda lt: walk_phase(L * trapf((lt - lo) / hi, 0.15, 0.25), 0.36)
for tt in steps_of(_run(4.77, 0, 0.08, 0.92), 'arrest', 0.08, 1.0, 2, lambda lt: ssf(0.08, 0.12, lt) * (1 - ssf(0.9, 1.0, lt))): A(shoe('run', 0.55), tt, 0.2, -0.45)
for tt in steps_of(_run(5.69, 0, 0.0, 0.96), 'arrest', 0.0, 0.96, 2, lambda lt: ssf(0.0, 0.04, lt) * (1 - ssf(0.86, 0.96, lt))): A(shoe('run', 0.55), tt, 0.2, 0.45)
A(gasp(0.25), tFreeze - 0.04, 0.22, 0.1); A(squeak(3300, 0.16, True), tFreeze + 0.02, 0.2, 0.1); A(boing(240, 0.4, 0.8), tFreeze + 0.02, 0.2, 0.1)
A(rustle(0.3), T('arrest', 0.86), 0.25, 0.0)
A(sack_thump(), tSackLand, 0.55, -0.1); A(coins(5, 0.2), tSackLand + 0.02, 0.1, -0.1)
A(cuff_click(), tCuffs, 0.5, 0.0)
A(rustle(0.3), T('arrest', 1.3), 0.2, -0.5); A(ding(3136, 0.5), tShow, 0.1, -0.3)
# ---- 11 empty: he whistles a jaunty tune while he is patted down; the music dies on "cup"; a record scratch, the face-palm
whistle_tune(sfx, tPat0 + 0.05, [(0, 79, 0.17), (0.21, 76, 0.17), (0.42, 79, 0.17), (0.63, 81, 0.17), (0.84, 79, 0.17)], 0.1, 0.0)
for j in range(3): A(tap(520, 0.7) * 0.7, tPat0 + 0.12 + j * 0.21, 0.12, 0.45); A(tap(480, 0.6) * 0.7, tPat0 + 0.2 + j * 0.21, 0.1, 0.5)
A(whoosh(0.3, 300, 1500), T('empty', 0.74), 0.08, 0.4)
A(lp(boing(240, 0.45, 0.8), 1800), tCupV + 0.01, 0.1, -0.3)
A(rec_scratch(0.33), tC - 0.04, 0.42)
A(slap(0.1, 1000) * 0.5, T('empty', 1.4), 0.2, -0.3)
# ---- 12 calendar: seven pages flick over; a whip to the phone; a fly circles; a chin in the hand
for n in range(7): A(paper_flick(), tFlip0 + n * dFlip, 0.2 * under(tFlip0 + n * dFlip, 0.07), -0.1 + 0.03 * n)
L_, R_ = stereo(whoosh(0.5, 200, 1800), -0.3, 0.6); sfx.add2(L_, R_, tCal0, 0.14)
fl_dur = S['walk'] - tFly - 0.03; L_, R_ = fly_buzz(fl_dur); sfx.add2(L_, R_, tFly, 0.13)
A(lp(thud(0.1), 500) * 0.5, T('calendar', 1.55), 0.1, 0.0)
# ---- 13 walk: the typed tag, his footsteps and Pickles' paws, a collar jingle, the name badge pops
type_ticks(sfx, tWTag, 29, 0.09)
for tt in steps_of(lambda lt: walk_phase(1.25 * lt, 0.21), 'walk', 0, 3.32): A(shoe('pave', 0.55), tt, 0.22, 0.05)
for tt in steps_of(lambda lt: dog_phase(1.25 * lt, 0.8), 'walk', 0, 3.32, 4): A(paw(), tt, 0.14, 0.25)
for tt in steps_of(lambda lt: dog_phase(1.25 * lt, 0.8), 'walk', 0, 3.32, 1): A(collar(1), tt + 0.03, 0.12, 0.25)
A(pop(500, 1500, 0.06), tCorb, 0.2, 0.0); A(sparkle(2, 5600), tCorb + 0.02, 0.1, 0.0)
# ---- 14 pickles: he trots in, sits with a jingle; the badge pops on his name
pk_f = lambda lt: trapf(lt / 0.85, 0.2, 0.45)
for tt in steps_of(lambda lt: dog_phase(1.65 * pk_f(lt), 0.8), 'pickles', 0, 0.9, 4, lambda lt: ssf(0, 0.04, lt) * (1 - ssf(0.62, 0.84, lt))): A(paw(), tt, 0.1 + 0.12 * (tt - S['pickles']) / 0.8, 0.0)
A(lp(thud(0.12), 500) * 0.5, tPSit, 0.14, 0.0); A(collar(3), tPSit, 0.14, 0.0)
A(pop(), tPBadge, 0.24, 0.0); A(ding(2637, 0.6), tPBadge + 0.01, 0.1, 0.0)
A(pant(1.0), S['pickles'] + 0.8, 0.08, 0.0)
# ---- 15 sniff: the dash, a gravel skid, then sniffing
sn_f = lambda lt: trapf(lt / 0.8, 0.12, 0.5); sn_mv = lambda lt: ssf(0, 0.03, lt) * (1 - ssf(0.62, 0.82, lt))
for tt in steps_of(lambda lt: dog_phase(1.6 * sn_f(lt), 0.9), 'sniff', 0, 0.85, 4, sn_mv): A(paw(), tt, 0.16, 0.0)
gap_ = lambda lt: 1.55 - 0.45 * ssf(0.75, 1.45, lt)
for tt in steps_of(lambda lt: walk_phase(1.6 * sn_f(lt) + 1.55 - gap_(lt), 0.3), 'sniff', 0, 1.5, 2, lambda lt: ssf(0, 0.03, lt) * (1 - ssf(1.3, 1.5, lt))): A(shoe('pave', 0.5), tt, 0.16, 0.3)
A(mx(lp(noise(0.22), 2500) * env(int(0.22 * SR), 0.01, 0.08), rustle(0.2) * 0.5), tSkid, 0.22, 0.0)
A(sniffs(9, 0.1), tSniff + 0.02, 0.14, 0.0)
# ---- 16 parcel: the nose bumps the paper three times, a paw scratches it, a bark
A(sniffs(4, 0.09), S['parcel'] + 0.05, 0.1, 0.0)
for tt in tBumps: A(mx(lp(thud(0.1), 500) * 0.4, rustle(0.12) * 0.7), tt, 0.28, 0.0)
A(scratch_paper(tScr1 - tScr0), tScr0, 0.28, 0.0)
A(bark(520, 0.17), tBark, 0.55, 0.0); A(lp(bark(470, 0.15), 3000), tBark + 0.0, 0.0, 0.0)
# ---- 17 tear: the newspaper rips; scraps burst; a warm shimmer swells; a gasp
A(paper_rip(0.45), tRip - 0.05, 0.5, 0.0); A(crumple(0.4), tRip + 0.08, 0.2, 0.0)
A(whoosh(1.0, 300, 3200), tRip + 0.3, 0.07, 0.0); A(sparkle(7, 5000), tRip + 0.55, 0.1, 0.1)
A(gasp(0.25), tGasp - 0.03, 0.3, 0.0); A(pant(0.6), tThere + 0.05, 0.08, 0.4)
# ---- 18 reveal: he hoists it; a sparkle burst and a bright ding on "World"
A(whoosh(0.5, 200, 2500), S['reveal'] + 0.02, 0.14, 0.0)
A(sparkle(8, 4800), tHit, 0.22, 0.0); A(ding(3951, 1.2), tHit + 0.02, 0.1, 0.0)
# ---- 19 england: Wembley: the typed tag, football rattles, a roar on "won"
type_ticks(sfx, tEngTag, 19, 0.08)
A(whoosh(0.4, 200, 1800), T('england', 0.75), 0.1, 0.0)
A(cheer(2.2, 1), tCheer - 0.3, 0.55, 0.0)
for dt, p in [(-0.15, -0.5), (0.1, 0.5), (0.35, -0.2)]: A(rattle(0.7), tCheer + dt, 0.1, p)
A(sparkle(8, 5000), tWon, 0.12, 0.0)
# ---- 20 star: a storm of old flashbulbs, applause, a medal 'ting', stars on "star"
A(ding(2093, 0.9), S['star'] + 0.05, 0.1, 0.0)
for tt, big in FLASH:
    p = rng.uniform(-0.75, 0.75); A(flashbulb(), tt, 0.4 if big else 0.2, p); A(shutter_click(), tt + 0.02, 0.07, p)
A(applause(1.9), S['star'] + 0.1, 0.22, 0.0)
A(sparkle(6, 5200), tStar, 0.16, 0.0); A(ding(3951, 1.0), tStar + 0.02, 0.1, 0.0)
# ---- 21 strange: a needle scratch at the cut; the red and blue lights pulse left and right; a drone
A(rec_scratch(0.36), S['strange'] - 0.03, 0.45)
for n in range(5):
    for lt, f, p in [(0.104 + n * 0.4167, 330, -0.6), (0.3125 + n * 0.4167, 247, 0.6)]:
        on = ssf(0.05, 0.4, lt)
        if lt < 1.9: A(soft_pulse(f), T('strange', lt), 0.16 * on, p)
A(lp(whoosh(1.9, 80, 700), 600), S['strange'] + 0.02, 0.12, 0.0)
# ---- 22 again: each newspaper whooshes in and slaps down; the last one slams
for i, tp in enumerate(tPapers):
    d = 1 if i % 2 == 0 else -1; L_, R_ = stereo(whoosh(0.5, 400, 3500), 0.7 * d, 0.0); sfx.add2(L_, R_, tp, 0.2)
    A(paper_slap(), tp + 0.47, 0.34, -0.15 * d)
A(lp(thud(0.9), 350) * 1.4, tSlam, 0.7); A(stamp(), tSlam, 0.25)
# ---- 23 brazil70: the typed tag, a roar, three dings as the stars land on "third"
type_ticks(sfx, tMTag, 18, 0.08)
A(whoosh(1.6, 150, 900), S['brazil70'] + 0.3, 0.07, 0.0)
A(cheer(2.2, 2), tBCheer - 0.25, 0.45, 0.0)
for i, f in enumerate([2349, 2637, 3136]): A(ding(f, 0.9), tThird + i * 0.3, 0.1, -0.2 + 0.2 * i); A(sparkle(4, 5000 + 400 * i), tThird + i * 0.3, 0.1, -0.2 + 0.2 * i)
# ---- 24 forever: the cleaner squeaks across the glass; the chain drops; the padlock snaps shut
A(glass_wipe(0.95), S['forever'] + 0.05, 0.2, 0.2)
A(chain_drop(), tChain, 0.5, 0.0)
A(padlock(), tLock, 0.42, 0.0); A(sparkle(3, 5200), tLock + 0.02, 0.08, 0.0)
# ---- 25 rio: the typed tag; two thieves creep on gravel
type_ticks(sfx, tRTag, 21, 0.09)
rio_ph = lambda lt: walk_phase(1.2 * lt / 1.71, 0.17)
for tt in steps_of(rio_ph, 'rio', 0, 1.71): A(shoe('grav', 0.45), tt, 0.16, -0.15)
for tt in steps_of(lambda lt: rio_ph(lt) + 0.5, 'rio', 0, 1.71): A(shoe('grav', 0.45), tt, 0.16, 0.15)
# ---- 26 rio_in: torch click, the crowbar swings and strikes: glass shatters; the cup is snatched
A(torch_click(), S['rio_in'] + 0.03, 0.25, 0.3)
A(whoosh(0.3, 250, 2200), T('rio_in', 0.52), 0.26, 0.1)
A(clank(1100, 0.4, 1.0) * 0.5, tBreak - 0.02, 0.25, 0.0)
A(glass_break(), tBreak, 0.72, 0.0)
A(clank(900, 0.3, 0.6) * 0.5, tGrabR, 0.18, 0.0); A(rustle(0.25), tGrabR, 0.2, 0.0)
# ---- 27 nodog: he drags a leash in; the empty collar swings and clinks; a scratch; a shrug
nd_d = lambda lt: 1.72 * (1 - (1 - min(1.0, max(0.0, lt / 1.0))) ** 3)
for tt in steps_of(lambda lt: walk_phase(nd_d(lt), 0.15), 'nodog', 0, 1.1, 2, lambda lt: 1 - ssf(0.85, 1.05, lt)): A(shoe('soft', 0.55), tt, 0.22, 0.0)
A(lp(noise(1.0), 1800) * 0.25 * env(int(1.0 * SR), 0.15, 0.4), S['nodog'] + 0.02, 0.12, -0.2)
A(rustle(0.35), tLift + 0.02, 0.2, 0.0)
for n in range(7): A(clink(3300 - 90 * (n % 2)), tLift + 0.2 + n * np.pi / 9, 0.3 * np.exp(-1.5 * n * np.pi / 9), 0.1)
A(scratch_paper(0.45) * 0.8, tScratch0 + 0.05, 0.12, 0.0); A(rustle(0.4), tShrug2 + 0.1, 0.18, 0.0)
# ---- 28 end: the cup pops back, dissolves in a rising glitter, the dog whimpers a small "hmm?"
A(pop(), tApp + 0.05, 0.22, 0.0); A(sparkle(7, 4900), tApp + 0.1, 0.16, 0.0)
A(vanish_fx(), tVan, 0.26, 0.0)
A(whimper(), tQ - 0.14, 0.1, 0.2)
A(mx(pop(), boing(330, 0.3, 0.6) * 0.4), tQ, 0.24, 0.0)
A(collar(2), D - 1.2, 0.07, 0.1)

# soft whooshes on cuts that have no hard sound of their own
for n in ['london', 'hall', 'theft', 'ransom', 'stakeout', 'calendar', 'walk', 'sniff', 'parcel', 'tear', 'reveal', 'england', 'again', 'forever', 'rio', 'nodog', 'end']:
    if not talking(S[n] - 0.12, S[n] + 0.18): A(whoosh(0.3, 700, 3800), S[n] - 0.12, 0.08, 0.0)

# ================================================================== MIX
vo48 = np.interp(np.arange(int(len(vo) * SR / vsr)) / SR, np.arange(len(vo)) / vsr, vo)
v = np.zeros(N); v[:min(N, len(vo48))] = vo48[:N]
v = hp(v, 75, 2)
v = v + bp(v, 2500, 5000) * 0.26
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
M = MUS.copy(); M[:, 0] = hp(M[:, 0], 60, 2); M[:, 1] = hp(M[:, 1], 60, 2); M = carve(M, ((1000, 5200, 0.56), (300, 1000, 0.32)))
M = M * duck[:, None]
X = sfx.out(); X[:, 0] = hp(X[:, 0], 40, 2); X[:, 1] = hp(X[:, 1], 40, 2); X = carve(X, ((300, 1000, 0.34), (1000, 4000, 0.76), (4000, 8000, 0.6)))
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

# ---- spectral masking compensator (a sidechained dynamic EQ): wherever the voice has energy in a speech band, the music, effects and
# ambience are turned down in that band (and only there, and only for that moment) until the voice sits TARGET dB above all of them.
# Between words everything is wide open again; below 200 Hz and above 8 kHz nothing is touched, so thumps and sparkle keep their size.
from scipy.signal import stft, istft
from scipy.ndimage import minimum_filter1d, uniform_filter1d
TARGET = float(os.environ.get('MASK_TARGET', 9.0)); MAXCUT = float(os.environ.get('MASK_MAXCUT', 24.0))
def _follow(g, rel=8):
    out = np.empty_like(g); cur = 1.0
    for i, x in enumerate(g):
        cur = x if x < cur else cur + (x - cur) / rel
        out[i] = cur
    return out
def masker_notch(voice, stems, target=TARGET, max_cut=MAXCUT):
    nper, nov = 1024, 768
    f, _, Zv = stft(voice, SR, nperseg=nper, noverlap=nov)
    Pv = np.abs(Zv) ** 2
    Zs = [[stft(s[:, c], SR, nperseg=nper, noverlap=nov)[2] for c in range(2)] for s in stems]
    Pr = sum(np.abs(z) ** 2 for zz in Zs for z in zz)
    G = np.ones_like(Pv); k = np.ones(3) / 3
    for lo, hi, span in ((200, 1000, 24), (1000, 4000, 24), (4000, 8000, 12)):
        idx = np.where((f >= lo) & (f < hi))[0]
        ev = np.convolve(Pv[idx].sum(0), k, 'same'); er = np.convolve(Pr[idx].sum(0), k, 'same')
        rel_db = 10 * np.log10(ev / np.percentile(ev, 99) + 1e-12)
        present = np.clip((rel_db + span + 6) / 6, 0, 1)                      # 1 where the voice really has energy in this band
        need = np.sqrt(np.minimum(1.0, ev * 10 ** (-target / 10) / (er + 1e-12)))
        g = np.maximum(1 - present * (1 - need), 10 ** (-max_cut / 20))
        G[idx] = _follow(minimum_filter1d(g, 5), 8)[None, :]
    G = uniform_filter1d(G, 5, axis=0)
    out = []
    for zz in Zs:
        ch = []
        for z in zz:
            y = istft(z * G, SR, nperseg=nper, noverlap=nov)[1]
            ch.append(np.pad(y, (0, max(0, N - len(y))))[:N])
        out.append(np.stack(ch, 1))
    return out
if os.environ.get('MASK_OFF') != '1':
    M, X, A = masker_notch(V[:, 0], [M, X, A])
    print('masking compensator on: voice kept %.0f dB above the rest in the speech bands (max cut %.0f dB)' % (TARGET, MAXCUT))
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
