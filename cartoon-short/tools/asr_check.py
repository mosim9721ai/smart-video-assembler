"""Whisper check: how much of the script survives the mix.

  python3 tools/asr_check.py audio.wav stories/<name>/assets/timing.json [--models models]

Transcribes every line of the script in its own window from timing.json (sherpa-onnx
Whisper base.en, installed by tools/setup.sh) and prints the lines that differ and the
word error rate. Run it on the dry voice (assets/vo.wav) and on the final film: the film
should be within about 0.5% of the dry voice. A word lost in the film but not in the dry
voice is being covered: tools/mask_check.py says by what.
"""
import argparse, json, os, re
from math import gcd
import numpy as np, soundfile as sf, sherpa_onnx
from scipy.signal import resample_poly

ap = argparse.ArgumentParser()
ap.add_argument('audio'); ap.add_argument('timing')
ap.add_argument('--models', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'models'))
a = ap.parse_args()
M = os.path.join(a.models, 'sherpa-onnx-whisper-base.en')
rec = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=f'{M}/base.en-encoder.int8.onnx', decoder=f'{M}/base.en-decoder.int8.onnx',
                                                 tokens=f'{M}/base.en-tokens.txt', num_threads=4)
x, sr = sf.read(a.audio, dtype='float32')
if x.ndim > 1: x = x.mean(1)
g = gcd(sr, 16000); x16 = resample_poly(x, 16000 // g, sr // g).astype(np.float32)
norm = lambda s: re.sub(r"[^a-z0-9 ]", " ", s.lower()).split()
tot = err = 0
for l in json.load(open(a.timing))['lines']:
    i, j = int(max(0, l['s'] - 0.1) * 16000), int((l['e'] + 0.15) * 16000)
    st = rec.create_stream(); st.accept_waveform(16000, x16[i:j]); rec.decode_stream(st)
    hyp = st.result.text.strip(); ref, h = norm(l['text']), norm(hyp)
    d = np.zeros((len(ref) + 1, len(h) + 1), int); d[:, 0] = range(len(ref) + 1); d[0, :] = range(len(h) + 1)
    for p in range(1, len(ref) + 1):
        for q in range(1, len(h) + 1):
            d[p, q] = min(d[p - 1, q] + 1, d[p, q - 1] + 1, d[p - 1, q - 1] + (ref[p - 1] != h[q - 1]))
    tot += len(ref); err += d[-1, -1]
    if d[-1, -1]: print('L%d  ref: %s\n     hyp: %s' % (l['i'], l['text'], hyp))
print('WER %.1f%% (%d/%d)' % (100 * err / tot, err, tot))
