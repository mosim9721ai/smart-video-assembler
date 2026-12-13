"""Find words that the music or the effects cover up.

  python3 tools/mask_check.py mix.wav mix_voice.wav timing.json [--snr 6] [--stems music.wav sfx.wav ...]

`mix_voice.wav` is the voice alone at the same scale as the mix (audio.py writes it).
For every word, the voice is compared with everything else (mix minus voice) in the
three bands that carry speech: 200 Hz-1 kHz (vowels), 1-4 kHz (consonants) and
4-8 kHz (sibilants: s, t, ch). A word is flagged when the voice is less than --snr dB
above the rest in any band it actually uses. Whisper tells you a word got lost; this
tells you which sound is to blame and by how much, and it does not flip on noise the
way an ASR model does. With --stems (each at the mix's scale), every flagged word also
names the stem that covers it most.

Each band is judged only on the 10 ms frames where the voice has real energy in that
band: within 24 dB of the voice's loudest frames in the band (99th percentile over the
whole track; 12 dB for sibilants, so that only real s/sh/z/t sounds count, not the faint
top of a vowel) and within 25 dB of the word's own loudest frame there. So a /t/ burst
is judged on sibilants and not on vowels, and an aligner window that holds only a pause
is not judged at all.
"""
import argparse, json
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt

ap = argparse.ArgumentParser()
ap.add_argument('mix'); ap.add_argument('voice'); ap.add_argument('timing')
ap.add_argument('--snr', type=float, default=6.0)
ap.add_argument('--stems', nargs='*', default=[])
a = ap.parse_args()


def mono(path):
    x, sr = sf.read(path, dtype='float64')
    return (x.mean(1) if x.ndim > 1 else x), sr


mix, sr = mono(a.mix); voi, sr2 = mono(a.voice)
assert sr == sr2 and sr % 100 == 0
n = min(len(mix), len(voi)); mix, voi = mix[:n], voi[:n]
rest = mix - voi
BANDS = [(200, 1000, 'vowels'), (1000, 4000, 'consonants'), (4000, 8000, 'sibilants')]
filt = {b: butter(4, [b[0] / (sr / 2), b[1] / (sr / 2)], 'band', output='sos') for b in BANDS}
vb = {b: sosfiltfilt(filt[b], voi) for b in BANDS}
rb = {b: sosfiltfilt(filt[b], rest) for b in BANDS}
stems = []
for path in a.stems:
    x, _ = mono(path); x = x[:n]
    stems.append((path.rsplit('_', 1)[-1].replace('.wav', ''), {b: sosfiltfilt(filt[b], x) for b in BANDS}))

hop = sr // 100
nf = n // hop


def energy(x):  # mean power of each 10 ms frame
    return np.mean(x[:nf * hop].reshape(nf, hop) ** 2, axis=1)


VE = {b: energy(vb[b]) for b in BANDS}
RE = {b: energy(rb[b]) for b in BANDS}
SE = [(nm, {b: energy(sb[b]) for b in BANDS}) for nm, sb in stems]
db = lambda e: 10 * np.log10(e + 1e-14)
FLOOR = {}
for b in BANDS:
    lv = db(VE[b]); FLOOR[b] = np.percentile(lv[lv > -90], 99) - (12 if b[2] == 'sibilants' else 24)

words = json.load(open(a.timing))['words']
bad = skipped = 0
for w in words:
    f0, f1 = int(round(w['s'] * 100)), min(nf, int(round(w['e'] * 100)))
    if f1 - f0 < 4:
        continue
    row, kept = [], []
    for b in BANDS:
        lv = db(VE[b][f0:f1])
        k = np.nonzero(lv > max(FLOOR[b], lv.max() - 25))[0] + f0
        kept.append(k)
        row.append(None if len(k) < 3 else db(VE[b][k].mean()) - db(RE[b][k].mean()))
    judged = [(r, i) for i, r in enumerate(row) if r is not None]
    if not judged:
        skipped += 1
        continue
    worst, wi = min(judged)
    if worst >= a.snr:
        continue
    bad += 1
    blame = ''
    if SE:
        b, k = BANDS[wi], kept[wi]
        share = [(nm, se[b][k].mean()) for nm, se in SE]
        tot = sum(e for _, e in share) + 1e-14
        blame = '  <- ' + ', '.join('%s %d%%' % (nm, round(100 * e / tot))
                                    for nm, e in sorted(share, key=lambda z: -z[1]) if e / tot > 0.1)
    cells = '  '.join('%s %s' % (nm[:5], '  --   ' if r is None else '%+5.1f dB' % r)
                      for (_, _, nm), r in zip(BANDS, row))
    print('%6.2f-%6.2f  %-14s %s%s' % (w['s'], w['e'], w['w'], cells, blame))
print('%d of %d words under %+.0f dB in a band they use (%d not judged: no speech inside the aligner\'s window)'
      % (bad, len(words), a.snr, skipped))
