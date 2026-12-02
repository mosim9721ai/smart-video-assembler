"""Mix voice + SFX + ambience + procedural music; master to -14 LUFS, true peak < -1 dBTP; AAC 320k.

Usage (from kw/): python -m src.audio_fork
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
import soundfile as sf
import pyloudnorm as pyln
from scipy import signal

from .stage import load_timeline
from . import score
from .sfx_fork import SFX

ROOT = Path(__file__).resolve().parents[1]
SR = 48000
EP = "fork"
AMBIENT = {"waves", "crowd", "wind", "gulls", "fire", "hammer", "engine", "plane", "sizzle", "march", "paper"}


def true_peak_db(x):
    up = signal.resample_poly(x, 4, 1, axis=0)
    return 20 * np.log10(np.max(np.abs(up)) + 1e-12)


def limiter(x, ceiling_db=-1.2, look=0.004, release=0.08):
    """Look-ahead peak limiter on the 4x-oversampled envelope (stereo-linked)."""
    ceil = 10 ** (ceiling_db / 20)
    peak = np.max(np.abs(signal.resample_poly(x, 4, 1, axis=0)), axis=1).reshape(-1, 4).max(1)
    peak = peak[: len(x)]
    if len(peak) < len(x):
        peak = np.pad(peak, (0, len(x) - len(peak)))
    gain = np.minimum(1.0, ceil / (peak + 1e-12))
    la = int(look * SR)
    from scipy.ndimage import minimum_filter1d
    g = minimum_filter1d(gain, size=2 * la + 1, mode="nearest")      # gain drops before the peak arrives
    # smooth release
    out = np.empty_like(g)
    a = np.exp(-1 / (release * SR))
    cur = 1.0
    for i in range(len(g)):
        cur = g[i] if g[i] < cur else a * cur + (1 - a) * g[i]
        out[i] = cur
    return x * out[:, None]


def main():
    tl = load_timeline(EP)
    total = tl["total"]
    n = int((total + 0.5) * SR)
    voice = np.zeros(n)
    meter = pyln.Meter(SR)
    for c in tl["cues"]:
        a, sr = sf.read(ROOT / f"audio/lines/{EP}_{c['id']}.wav")
        a = signal.resample_poly(a, SR // 8000 * 1, sr // 8000) if sr != SR else a
        try:
            ld = meter.integrated_loudness(np.pad(a, (0, max(0, int(0.5 * SR) - len(a)))))
            a = a * 10 ** ((-17.0 - ld) / 20)
        except Exception:
            pass
        i = int(c["start"] * SR)
        voice[i:i + len(a)] += a[: n - i]
    # voice envelope for ducking
    venv = np.abs(voice)
    venv = signal.sosfilt(signal.butter(2, 6, btype="low", fs=SR, output="sos"), venv)
    venv = np.clip(venv / (np.percentile(venv[venv > 1e-4], 90) + 1e-9), 0, 1)
    # SFX bus (stereo, slight random pan)
    sfx = np.zeros((n, 2))
    rng = np.random.default_rng(5)
    for s in tl["sfx"]:
        fn = SFX[s["name"]]
        x = fn(s.get("dur"))
        g = s.get("gain", 1.0) * (0.55 if s["name"] in AMBIENT else 0.85)
        pan = 0.0 if s["name"] in ("stamp", "impact", "counter", "ding", "scratch") else rng.uniform(-0.35, 0.35)
        L, R = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        i = int(s["t"] * SR)
        if i >= n:
            continue
        x = x[: n - i]
        sfx[i:i + len(x), 0] += x * g * L * 1.41
        sfx[i:i + len(x), 1] += x * g * R * 1.41
    # music: duck under voice
    mus = score.render(tl)[:n]
    mus = np.pad(mus, (0, n - len(mus)))
    duck = 1 - 0.62 * venv
    mus = mus * duck
    d = int(0.011 * SR)
    music = np.stack([mus, np.concatenate([np.zeros(d), mus[:-d]]) * 0.92 + mus * 0.08], 1)
    mix = np.stack([voice, voice], 1) * 1.0 + sfx * 0.55 + music * 0.30
    # master: loudness -> limiter -> re-check
    target = -14.0
    for _ in range(4):
        ld = meter.integrated_loudness(mix)
        mix = mix * 10 ** ((target - ld) / 20)
        mix = limiter(mix, -1.3)
    ld = meter.integrated_loudness(mix)
    tp = true_peak_db(mix)
    print(f"master: {ld:.2f} LUFS, true peak {tp:.2f} dBTP, {len(mix) / SR:.2f}s")
    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    wav = out / f"mix_{EP}.wav"
    sf.write(wav, mix.astype(np.float32), SR, subtype="PCM_24")
    m4a = out / f"mix_{EP}.m4a"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "aac", "-b:a", "320k", str(m4a)], check=True)
    print("wrote", m4a)


if __name__ == "__main__":
    main()
