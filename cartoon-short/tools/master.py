"""Master a mix to a loudness target with a true-peak ceiling.

  python3 tools/master.py in.wav out.wav [--lufs -14] [--tp -1.5]

Integrated loudness follows ITU-R BS.1770-4 (K-weighting, 400 ms blocks, absolute and
relative gates). Peaks are found on a 4x oversampled copy, so the short clicks and
cracks that hide between samples (a gunshot, a glockenspiel hit) are caught too. The
limiter looks ahead, so it turns down before a peak instead of clipping it. Gain is
plain and constant everywhere else: no dynamic loudness riding, no pumping.
"""
import argparse
import numpy as np, soundfile as sf
from scipy.signal import lfilter, resample_poly
from scipy.ndimage import minimum_filter1d


def k_weight(x, sr):
    # BS.1770 pre-filter (high shelf) + RLB high-pass, designed for any sample rate
    f0, G, Q = 1681.974450955533, 3.999843853973347, 0.7071752369554196
    K = np.tan(np.pi * f0 / sr); Vh = 10 ** (G / 20); Vb = Vh ** 0.4996667741545416
    a0 = 1 + K / Q + K * K
    b1 = [(Vh + Vb * K / Q + K * K) / a0, 2 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0]
    a1 = [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0]
    f0, Q = 38.13547087602444, 0.5003270373238773
    K = np.tan(np.pi * f0 / sr)
    a2 = [1, 2 * (K * K - 1) / (1 + K / Q + K * K), (1 - K / Q + K * K) / (1 + K / Q + K * K)]
    return lfilter([1, -2, 1], a2, lfilter(b1, a1, x, axis=0), axis=0)


def integrated_lufs(x, sr):
    y = k_weight(x, sr)
    blk, hop = int(0.4 * sr), int(0.1 * sr)
    z = np.array([np.mean(np.sum(y[i:i + blk] ** 2, axis=1)) for i in range(0, len(y) - blk + 1, hop)])
    l = -0.691 + 10 * np.log10(z + 1e-15)
    z = z[l > -70]
    rel = -0.691 + 10 * np.log10(np.mean(z)) - 10
    z = z[(-0.691 + 10 * np.log10(z)) > rel]
    return -0.691 + 10 * np.log10(np.mean(z))


def true_peak_db(x):
    return 20 * np.log10(np.abs(resample_poly(x, 4, 1, axis=0)).max() + 1e-12)


def limit(x, sr, ceiling_db, look_ms=1.5, release_ms=80):
    """look-ahead peak limiter working on the 4x oversampled signal"""
    up = resample_poly(x, 4, 1, axis=0); fs = sr * 4
    c = 10 ** (ceiling_db / 20)
    need = np.minimum(1.0, c / (np.abs(up).max(1) + 1e-12))
    la = max(1, int(look_ms * 1e-3 * fs))
    g = minimum_filter1d(need, 2 * la + 1)                 # reach full reduction before the peak arrives
    a = np.exp(-1 / (release_ms * 1e-3 * fs))
    out = np.ones_like(g)
    tail = int(np.log(1e-4) / np.log(a))                   # samples for the release to settle
    act = np.flatnonzero(g < 1.0)
    if len(act):                                           # instant attack, smooth release: run only where it is working
        breaks = np.flatnonzero(np.diff(act) > tail)
        for s0, s1 in zip(np.r_[act[0], act[breaks + 1]], np.r_[act[breaks], act[-1]]):
            cur = 1.0
            for i in range(s0, min(len(g), s1 + tail)):
                cur = g[i] if g[i] < cur else a * cur + (1 - a) * g[i]
                out[i] = cur
    out = np.convolve(out, np.ones(la) / la, mode='same')
    out = np.minimum(out, minimum_filter1d(need, la))      # smoothing must never undo a needed reduction
    return resample_poly(up * out[:, None], 1, 4, axis=0)[:len(x)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--lufs', type=float, default=-14.0); ap.add_argument('--tp', type=float, default=-1.5)
    a = ap.parse_args()
    x, sr = sf.read(a.src, dtype='float64')
    if x.ndim == 1: x = x[:, None]
    gain = a.lufs - integrated_lufs(x, sr)
    for _ in range(4):
        y = limit(x * 10 ** (gain / 20), sr, a.tp - 0.4)
        L = integrated_lufs(y, sr)
        if abs(L - a.lufs) < 0.05: break
        gain += a.lufs - L
    tp = true_peak_db(y)
    if tp > a.tp: y *= 10 ** ((a.tp - tp) / 20)           # last safety trim
    sf.write(a.dst, y.astype(np.float32), sr, subtype='PCM_24')
    print('in %.2f LUFS -> out %.2f LUFS, true peak %.2f dBTP, gain %+.2f dB' % (integrated_lufs(x, sr), integrated_lufs(y, sr), true_peak_db(y), gain))


if __name__ == '__main__':
    main()
