"""Sound for «How a Black Hole Bends Time» (Farend, 60 s, vertical): voice-over + an original sampled score + foley.

Every time comes from events.json (exported from index.html by events.mjs): the voice lines, each person's claps
(their own clock, their rate and depth), the actions, the cue grid. The score runs on the film clock, 120 BPM, 2 s bars,
in G with a Lydian colour (the C#), and follows the treatment's cue map:
  hook 0–6        pizzicato G pedal, marimba ticks, the kalimba "time" motif (B C# D F# A) when you land on the shelf
  rule 6–10       a breath: bass and glockenspiel only; rising blips as the three pop up
  claps 10–14     the motif returns; five people clap in unison on beats 1 and 3: the clap is the drum
  the well 14–20  a harp falls into the well, a low airy drone (the black hole); every clap pitched and slowed by depth
  head 20–26      lighter: glockenspiel and pizz; a tick for the head, a lower one for the feet
  descent 26–31   tape-stop: the whole score and the drone slow and sink with your clock; your last clap swells and never lands
  silence         31.25–32.0, room tone only (and the dive's breath)
  your view 32–42 a soft low hit; inside, the motif at normal speed and your own claps; outside, a sped-up glittering chatter
  return 42–48    a harp sweep up for the leap rings over the landing (L-cut); a marimba tally of ten; the clasp tap
  quiet           48.05–48.9, room tone and the clasp's kalimba ringing
  end 48.9–60     a warm Gmaj7#11 (vibraphone + strings), one kalimba note on FAREND, the motif once more, resolving
Voice: compressed, ~10 dB (RMS) above the music; the music gives way 300 Hz–4 kHz and ducks under each line.
Run:  LIB=/path/to/lemo-opuscar $LIB/.venv/bin/python mix.py   → out/mix.wav, out/instruments.txt
"""
import json, os, sys
import numpy as np, soundfile as sf, soxr
LIB = os.environ.get('LIB') or '/root/lemo-opuscar'
sys.path.insert(0, LIB)
from core.audio import sampler as S
from core.audio import pluck as P
from core.audio.sfx import SR, bp, lp, hp, add, compress, limit, click, whoosh, pop, thump

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, 'events.json')))
DUR = float(D['dur']); N = int(round(DUR * SR))
EV = D['ev']
rng = np.random.default_rng(23)
MAKEUP = float(os.environ.get("MAKEUP", 6.4))          # dB before the final limiter (tuned so the mix lands near −14.5 LUFS)
first = lambda typ: [e for e in EV if e['type'] == typ]
one = lambda typ: first(typ)[0]
tt = lambda n: np.arange(n) / SR

# ---------------- helpers ----------------
def stretch(x, f):
    """resample by factor f (f < 1: slower and lower, like a tape)"""
    if abs(f - 1) < 1e-3: return x
    return soxr.resample(x.astype(np.float64), SR, int(round(SR / f))).astype(np.float32)
def env_ad(n, a, d):
    e = np.ones(n); ka = max(1, int(a * SR)); kd = max(1, int(d * SR))
    e[:ka] = np.linspace(0, 1, ka) ** 2; e[-kd:] *= np.linspace(1, 0, kd) ** 2; return e
def noise(d): return rng.standard_normal(int(round(d * SR)))
def kal(pitch, vel=.6, dur=2.0): return P.pluck('kalimba', pitch, dur, vel=vel)
def mbox(pitch, vel=.5, dur=.6): return P.pluck('music_box', pitch, dur, vel=vel)

# ================= score =================
K = {e['name']: e['t'] for e in first('cue')}
FREEZE = one('freeze')['t']; SIL0 = one('silence')['t']; SIL1 = SIL0 + one('silence')['d']
SC = one('slowcurve'); S0, PW = SC['s0'], SC['p']
evA, evB = [], []                       # A: before the silence (goes through the tape-stop) · B: after it
def E(t, inst, pitch, dur, vel, pan=0, gain=.6, **kw):
    (evA if t < SIL0 else evB).append(dict(t=t, inst=inst, pitch=pitch, dur=dur, vel=vel, pan=pan, gain=gain, **kw))
G_, AG, Em, D_, Bm = (43, [67, 71, 74]), (43, [69, 73, 76]), (40, [64, 67, 71]), (38, [66, 69, 74]), (35, [66, 71, 74])
def bar(t0, root, tri, ticks=True, vel=.17, walk=False, bass=.55):
    E(t0, 'contrabass_pizz', root, .8, bass, -.05, .85)
    if walk:
        for i, st in enumerate([7, 12, 7]): E(t0 + .5 * (i + 1), 'contrabass_pizz', root + st, .45, bass * .75, -.05, .7)
    else: E(t0 + 1.0, 'contrabass_pizz', root + 7, .8, bass * .8, -.05, .75)
    if ticks:
        for i, k in enumerate([0, 2, 1, 2, 0, 2, 1, 2]):
            E(t0 + i * .25, 'marimba', tri[k] + (12 if i == 6 else 0), .3, vel + .05 * (i % 4 == 0), .25 * (-1) ** i, .45)
MOTIF = [71, 73, 74, 78, 81]            # B C# D F# … A: the "time" figure, rising
motif_ev = []                           # kalimba notes (synthesised, mixed separately)
def motif(t0, step=.25, up=0, vel=.55, pan=0, last=1.6, notes=MOTIF):
    for i, p in enumerate(notes): motif_ev.append((t0 + i * step, p + up, vel * (1 + .08 * (i == 4)), pan, last if i == 4 else .9))

# hook
for b, ch in enumerate([G_, AG, Em]): bar(b * 2.0, *ch, vel=.15 + .02 * b)
for e in first('num'):
    if e['n'] == 'hour': E(e['t'], 'vibraphone', 78, 1.2, .45, -.25, .5); E(e['t'] + .01, 'vibraphone', 66, 1.2, .35, -.25, .4)
    if e['n'] == 'years': E(e['t'], 'vibraphone', 74, 1.4, .45, .25, .5); E(e['t'] + .01, 'vibraphone', 62, 1.4, .35, .25, .4)
oh = one('openhit')['t']
for i, p in enumerate([91, 86, 83, 79, 74, 71, 67, 62, 59, 55]): E(oh + .02 + i * .07, 'harp', p, .9, .42 - .015 * i, .4 - .09 * i, .45)
motif(one('landshelf')['t'], vel=.5, pan=-.3)
# rule: a breath, bass and glockenspiel only
E(6.0, 'contrabass_pizz', 38, 1.0, .5, -.05, .8); E(8.0, 'contrabass_pizz', 43, 1.0, .5, -.05, .8)
st = one('statement')['t']
for i, p in enumerate([86, 83, 91]): E(st + i * .5, 'glockenspiel', p, .8, .3, .2 - .2 * i, .3)
for i, e in enumerate(first('pop')): E(e['t'], 'glockenspiel', [83, 86, 90][i], .5, .33, .1 + .2 * i, .3)
# claps: the motif returns over a walking bass; claps are the drum
for b, ch in enumerate([G_, AG]): bar(10.0 + b * 2.0, *ch, vel=.15, walk=True)
motif(12.0, vel=.45, pan=-.2)
# the well
dr = one('drop')
for i, p in enumerate([93, 90, 88, 85, 83, 81, 79, 76, 74, 71, 69, 67, 64, 62, 59, 55]):
    E(dr['t'] + i * dr['d'] / 16, 'harp', p, 1.0, .45 - .012 * i, .5 - .06 * i, .45)
for b, ch in enumerate([G_, Em, G_]): bar(14.0 + b * 2.0, *ch, ticks=False, bass=.5)
E(16.0, 'cellos', 43, 4.2, .3, -.1, .22, attack=1.0); E(16.0, 'violas', 50, 4.2, .26, .1, .18, attack=1.2)
# head and feet: lighter
for b, ch in enumerate([G_, D_, Em]):
    bar(20.0 + b * 2.0, *ch, ticks=False, bass=.45)
    for i, p in enumerate([79, 83, 86, 83]): E(20.0 + b * 2 + i * .5, 'glockenspiel', p + (2 if b == 1 else 0), .5, .22, .3 - .2 * i, .22)
hl = [e for e in first('label')][2]['t']
E(hl + .45, 'glockenspiel', 98, .5, .38, -.2, .3); E(hl + .6, 'glockenspiel', 86, .9, .36, -.2, .3)
# descent (all of this goes through the tape-stop)
bar(26.0, *AG, vel=.14); bar(28.0, *D_, vel=.13)
E(26.0, 'violins', 69, 4.0, .3, .2, .2, attack=.8); E(26.0, 'cellos', 43, 4.0, .32, -.2, .22, attack=.6)
motif(26.0, step=.3, vel=.42, pan=-.1)
# your view (inside: normal speed, close)
for b, ch in enumerate([G_, AG, Em, D_, G_]): bar(32.0 + b * 2.0, *ch, ticks=b > 0, vel=.12, bass=.42)
E(32.6, 'vibraphone', 71, 2.5, .3, -.2, .3); E(32.62, 'vibraphone', 74, 2.5, .28, 0, .28)
motif(34.0, vel=.5, pan=-.25); motif(38.0, vel=.45, pan=-.25)
for i, e in enumerate(first('year')): E(e['t'], 'glockenspiel', [79, 81, 83, 85, 86, 88, 90, 91, 93, 95][i], .5, .3 + .02 * i, .45, .28)
# return
la = one('launch')
for i, p in enumerate([55, 59, 62, 64, 67, 71, 73, 74, 78, 79, 83, 85, 86, 90, 91]):
    E(la['t'] + i * (la['d'] * .85) / 15, 'harp', p, 1.6, .38 + .01 * i, -.4 + .06 * i, .45)
ld = one('land')['t']
bar(ld, *G_, vel=.13, bass=.5); bar(ld + 2.0, *Em, vel=.12, bass=.45)
for i, p in enumerate([67, 71, 74, 78]): E(ld + i * .02, 'vibraphone', p, 1.8, .35, -.2 + .13 * i, .35)
for e in first('num'):
    if e['n'] == 'hour2':
        for i in range(10): E(e['t'] + .45 + i * .06, 'marimba', [67, 69, 71, 73, 74, 76, 78, 79, 81, 83][i], .25, .3, .4 - .08 * i, .4)
# end: a warm Gmaj7#11, the FAREND note, the motif once more
q1 = one('quiet')['t'] + one('quiet')['d']
for p, inst, pan, gain in [(43, 'cellos', -.3, .26), (50, 'cellos', -.15, .22), (59, 'violas', 0, .2), (66, 'violins', .15, .18), (73, 'violins', .3, .16)]:
    E(q1 - .05, inst, p, 59.2 - q1, .33, pan, gain, attack=.9)
for i, p in enumerate([71, 74, 78, 81]): E(q1 + i * .04, 'vibraphone', p, 3.0, .36, -.2 + .13 * i, .34)
E(q1, 'contrabass_pizz', 31 + 12, 1.5, .5, 0, .7)
et = one('endtext')['t']; E(et, 'harp', 55, 2.5, .4, -.1, .45); E(et + .03, 'harp', 67, 2.5, .35, .1, .4)
em = one('endmark')['t']
motif(55.0, step=.5, vel=.42, pan=0, last=3.5, notes=[71, 73, 74, 78, 79])   # …and home, to G
E(57.0, 'vibraphone', 79, 2.5, .3, 0, .3); E(57.02, 'harp', 43, 2.5, .4, 0, .45)

S.seed(5)
musA = S.render(evA, dur=SIL0 + 6, master=False)
musB = S.render(evB, dur=DUR + 4, master=False)
# kalimba (modelled) for the motif + the claps' marimba-like taps are in the score
kalA = np.zeros((int((SIL0 + 6) * SR), 2), np.float32); kalB = np.zeros((int((DUR + 4) * SR), 2), np.float32)
for t, p, v, pan, d in motif_ev: add(kalA if t < SIL0 else kalB, kal(p, v, d) * .32, t if t < SIL0 else t, 1.0, pan)
add(kalB, kal(79, .62, 4.0) * .4, em, 1.0, 0); add(kalB, kal(67, .5, 4.0) * .3, em + .01, 1.0, 0)
fc = [e for e in first('clasp') if e.get('final')][0]['t']
add(kalA if fc < SIL0 else kalB, kal(86, .55, 3.0) * .34, fc, 1.0, .1)
musA += kalA; musB += kalB

# ---------------- the drone (the black hole): low air + a held low G, rising in the descent ----------------
d0, d1 = 13.6, SIL0                     # J-cut: in on "Now drop in a black hole", before the ground opens
n = int((d1 - d0) * SR); t = tt(n) + d0
br = hp(np.cumsum(rng.standard_normal(n)), 30); br /= np.abs(br).max() + 1e-9
lvl = np.interp(t, [d0, 15.0, 25.5, 30.0, d1], [0, .55, .6, 1.0, 1.0])
air = lp(br, 380) * lvl * .11
low = S.note('contrabass', 31, d1 - d0, .45, attack=1.2)[:n] * .28
low = np.pad(low, (0, max(0, n - len(low))))[:n] * np.interp(t, [d0, 15.5, 25.5, 30.0, d1], [0, .7, .7, 1.0, 1.0])
drone = np.stack([air + low, np.roll(air, 331) + low], 1).astype(np.float32)
musA[int(d0 * SR):int(d0 * SR) + n] += drone

# ---------------- tape-stop: part A plays at your clock's speed from the slow-down to the freeze ----------------
def eio(x): x = np.clip(x, 0, 1); return np.where(x < .5, 4 * x ** 3, 1 - (-2 * x + 2) ** 3 / 2)
nA = len(musA); tA = tt(nA)
s_you = np.where(tA < S0, 1.0, (1 - eio((tA - S0) / (FREEZE - S0))) ** PW)
s_you[tA >= FREEZE] = 0
sp = np.sqrt(s_you)                                     # the music sinks a little slower than your clock
tau = np.concatenate([[0], np.cumsum(sp[:-1]) / SR])
warp = np.stack([np.interp(tau * SR, np.arange(nA), musA[:, c]) for c in range(2)], 1)
warp *= (s_you ** .3)[:, None]
warp[tA >= FREEZE] = 0
music = np.zeros((N, 2), np.float32)
music[:min(N, nA)] += warp[:min(N, nA)]
music[int(SIL0 * SR):] *= 0                             # nothing of part A after the silence starts
music += musB[:N]
music = S.room(music, size=.3, mix=.16)

# ================= foley =================
fx = np.zeros((N, 2))
def clap_s(var='solo', vel=.7): return S.hit('claps', var, vel)
def tap(pitch=.42, v=.12): return lp(click(pitch=pitch), 2600) * v
# claps: unison → one group clap; otherwise each person's own, slower and lower with depth; marimba-like pitch by depth
PITCH = {'friend': 79, 'f2': 76, 'f3': 74, 'f4': 71, 'you': 67}
claps = sorted(first('clap'), key=lambda e: e['t']); used = set()
for i, e in enumerate(claps):
    if i in used: continue
    grp = [j for j in range(i, len(claps)) if claps[j]['t'] - e['t'] < .02 and claps[j]['rate'] > .99]
    if len(grp) >= 3:
        for j in grp: used.add(j)
        add(fx, clap_s('group', .75) * .5, e['t'], 1.0, 0); add(fx, clap_s('solo', .6) * .18, e['t'] + .004, 1.0, -.2)
        continue
    if e['rate'] > 2.5: continue                        # the fast ones are the chatter below
    if e['who'] != 'you' and 29.3 < e['t'] < SIL1: continue   # the edge belongs to you: the others fall away
    f = .62 + .38 * min(1, e['rate']); g = .3 * (1 if e['vis'] else .35)
    if e['who'] == 'you': g *= 1.15
    add(fx, stretch(clap_s('solo', .55 + .1 * (e['who'] == 'you')), f) * g, e['t'], 1.0, e['pan'] * .6)
    if 14.5 < e['t'] < SIL0:                            # the phasing: each depth its own note
        x = S.note('marimba', PITCH[e['who']], .4, .4) * .22 * (1 if e['vis'] else .4)
        add(fx, x, e['t'], 1.0, e['pan'] * .6)
# your last clap: it swells and never lands (a reversed, stretched clap cut at the freeze)
x = stretch(clap_s('solo', .7), .22)[::-1][:-int(.07 * SR)]; x = x[-int(1.6 * SR):] * np.linspace(.2, 1, min(len(x), int(1.6 * SR))) ** 2 * .35
add(fx, lp(x, 3000), FREEZE - len(x) / SR, 1.0, .1)
for e in EV:
    t, typ = e['t'], e['type']
    if typ == 'sag':                                    # the ground bends: a soft low bend
        n = int(e['d'] * SR); f = np.interp(tt(n), [0, e['d']], [95, 52]); ph = 2 * np.pi * np.cumsum(f) / SR
        add(fx, np.sin(ph) * np.sin(np.pi * tt(n) / e['d']) ** 2 * .1, t, 1.0, .2)
    elif typ == 'letgo':
        x = tap(.5, .1)[::-1]; add(fx, x, t - len(x) / SR + .02, 1.0, .25); add(fx, lp(whoosh(.25), 2500) * .025, t, 1.0, .2)
    elif typ == 'openhit': add(fx, lp(thump(1.0, 58), 500) * .2, t, 1.0, 0)
    elif typ == 'slide':                                # follows you down, right to left
        n = int(e['d'] * SR); w = lp(whoosh(e['d']), 2400) * .07
        for k in range(0, n, 2400): add(fx, w[k:k + 2400], t + k / SR, 1.0, .15 - .7 * k / n)
    elif typ == 'landshelf': add(fx, lp(thump(1.0, 85), 900) * .1, t, 1.0, -.5)
    elif typ == 'flatten': add(fx, lp(whoosh(e['d']), 2000)[::-1] * .06, t, 1.0, 0)
    elif typ in ('statement', 'label', 'endtext'): add(fx, hp(click(pitch=.9), 1500) * .02, t, 1.0, -.3)
    elif typ == 'pop': add(fx, lp(pop(1.0), 3500) * .09, t, 1.0, -.2 + .2 * e['i']); add(fx, hp(click(pitch=.7), 1200) * .02, t + .03, 1.0, 0)
    elif typ in ('ready', 'reach', 'crouch'):          # a breath
        d = .32 if typ != 'crouch' else .4; n = int(d * SR)
        add(fx, bp(noise(d), 500, 2500) * np.sin(np.pi * tt(n) / d) ** 2 * .018, t, 1.0, -.3)
    elif typ == 'drop':
        n = int(1.3 * SR); f = np.interp(tt(n), [0, 1.3], [80, 38]); ph = 2 * np.pi * np.cumsum(f) / SR
        add(fx, np.sin(ph) * np.sin(np.pi * tt(n) / 1.3) * .12, t, 1.0, 0); add(fx, lp(thump(1.0, 50), 400) * .12, t + e['d'], 1.0, 0)
    elif typ == 'pushin': add(fx, lp(whoosh(e['d']), 1600) * .045, t, 1.0, .2)
    elif typ == 'crane':
        n = int(e['d'] * SR); w = whoosh(e['d']); w = np.concatenate([lp(w[:n // 2], 1800), lp(w[n // 2:], 700)]) * .05
        add(fx, w, t, 1.0, 0)
    elif typ == 'dive':                                 # the dive's breath, barely above the room
        d = SIL1 - (t + .15); n = int(d * SR); add(fx, bp(noise(d), 300, 3000) * (tt(n) / d) ** 3 * .03, t + .15, 1.0, 0)
    elif typ == 'divehit': add(fx, lp(thump(1.0, 52), 380) * .26, t, 1.0, 0); add(fx, lp(thump(1.0, 104), 900) * .06, t, 1.0, 0)
    elif typ == 'pop2': add(fx, hp(lp(pop(1.0), 6000), 900)[::2] * .06, t, 1.0, .5)
    elif typ == 'clasp':
        if e.get('final'): add(fx, tap(.4, .16), t, 1.0, .1); add(fx, tap(.36, .08), t + .006, 1.0, .1)
        else: add(fx, hp(tap(.6, .07), 700), t, 1.0, .5)
    elif typ == 'launch': add(fx, lp(whoosh(.55), 2600) * .07, t - .05, 1.0, -.2)
    elif typ == 'land': add(fx, lp(thump(1.0, 80), 800) * .14, t, 1.0, -.2)
    elif typ == 'turn':
        d = .22; n = int(d * SR); add(fx, bp(noise(d), 1500, 6000) * np.sin(np.pi * tt(n) / d) * .008, t, 1.0, .3 + .15 * e['i'])

# ---------------- the outside, on fast-forward: their claps and the motif, sped up and an octave higher ----------------
ch = one('chatter'); c0, c1 = ch['t'], ch['t'] + ch['d']
ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
ff0 = K['ff']
def boost(T): return 1 + 3.2 * ss((T - ff0) / 3.2)
small = [stretch(hp(clap_s('solo', .5), 900), 1.6 + .25 * k) for k in range(4)]
for k, (who, base, pan) in enumerate([('friend', 3.03, .55), ('f2', 2.42, .35), ('f3', 1.82, .25), ('f4', 1.27, .15)]):
    T = c0 + .07 * k
    while T < c1:
        r = min(14, base * boost(T)); lvl = .055 * min(1, (T - c0) / .6) * min(1, (c1 - T) / .5) * (.6 + .4 * min(1, r / 6))
        add(fx, small[k] * lvl, T, 1.0, pan + .1 * rng.standard_normal())
        T += 1 / r
T = c0 + .3; i = 0
while T < c1 - .3:
    b = boost(T); p = MOTIF[i % 5] + 12; lvl = .05 * min(1, (T - c0) / .8) * min(1, (c1 - T) / .6)
    add(fx, hp(mbox(p, .5, .5), 600) * lvl, T, 1.0, .45)
    i += 1; T += (.25 if i % 5 else .75) / b
# ---------------- room tone (everywhere, the silences included) ----------------
room = lp(rng.standard_normal(N), 380, 2) * .0035
fx += np.stack([room, np.roll(room, 977)], 1)

# ================= voice =================
voice = np.zeros((N, 2)); vmask = np.zeros(N)
for e in first('vo'):
    x, sr = sf.read(os.path.join(HERE, 'voice', e['id'] + '.wav'), dtype='float32')
    if x.ndim > 1: x = x.mean(1)
    if sr != SR: x = soxr.resample(x, sr, SR)
    x = hp(x, 80)
    x = compress(x / (np.abs(x).max() + 1e-9) * .8, thr=.25, ratio=3.0, att=.003, rel=.12)
    s = int(round(e['t'] * SR)); e_ = min(N, s + len(x))
    voice[s:e_, 0] += x[:e_ - s]; voice[s:e_, 1] += x[:e_ - s]; vmask[s:e_] = 1

# ================= bus =================
bus = music * .9 + fx
dip = np.stack([bp(bus[:, 0], 300, 4000), bp(bus[:, 1], 300, 4000)], 1)
k = int(.25 * SR); cs = np.concatenate([[0], np.cumsum(vmask)]); idx = np.arange(N)
duck = (cs[np.clip(idx + k // 2, 0, N)] - cs[np.clip(idx - k // 2, 0, N)]) / k
bus = bus - dip * (.3 + .3 * duck[:, None])
bus = bus * (1 - .3 * duck[:, None])
rv = np.sqrt(np.mean(voice[vmask > 0] ** 2)); rm = np.sqrt(np.mean(bus[vmask > 0] ** 2)) + 1e-9
voice *= (rm * 10 ** (10 / 20)) / (rv + 1e-9)          # voice ≈ 10 dB above the music, by RMS while it speaks
mix = bus + voice
f = np.clip((DUR - tt(N)) / .8, 0, 1) ** 1.3; mix *= f[:, None]   # the last breath fades with the picture
mix = np.stack([compress(mix[:, 0], thr=.35, ratio=2.2), compress(mix[:, 1], thr=.35, ratio=2.2)], 1)
# make-up gain into a linked look-ahead limiter (both channels share one gain, so the image stays put); the mux then
# only nudges the loudness to −14 LUFS with a linear gain
from scipy.ndimage import minimum_filter1d, maximum_filter1d, uniform_filter1d
def linked_limit(x, ceil_db=-2.6, look=.004):
    c = 10 ** (ceil_db / 20); w = max(3, int(look * SR) | 1)
    pk = maximum_filter1d(np.abs(x).max(1), w)
    g = np.minimum(1.0, c / (pk + 1e-12))
    g = uniform_filter1d(minimum_filter1d(g, 2 * w + 1), w)
    return x * g[:, None]
mix = linked_limit(mix * 10 ** (MAKEUP / 20))
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
sf.write(os.path.join(HERE, 'out', 'mix.wav'), mix.astype(np.float32), SR)
used = ['contrabass_pizz', 'contrabass', 'marimba', 'glockenspiel', 'harp', 'vibraphone', 'violins', 'violas', 'cellos', 'claps']
open(os.path.join(HERE, 'out', 'instruments.txt'), 'w').write('\n'.join(S.credits(used)))
print('voice over music (RMS, while speaking): %.1f dB' % (20 * np.log10(np.sqrt(np.mean(voice[vmask > 0] ** 2)) / (np.sqrt(np.mean(bus[vmask > 0] ** 2)) + 1e-9))))
def rms(a, b): x = mix[int(a * SR):int(b * SR)]; return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
print('silence %.2f–%.2f: %.1f dBFS RMS · quiet %.2f–%.2f: %.1f dBFS RMS · overall %.1f' % (SIL0, SIL1 - .05, rms(SIL0 + .02, SIL1 - .05),
      one('quiet')['t'], q1, rms(one('quiet')['t'] + .1, q1 - .05), rms(0, DUR)))
print('mix', mix.shape, 'peak', round(float(np.abs(mix).max()), 3))
