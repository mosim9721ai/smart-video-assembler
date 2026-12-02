"""Shared mixer: voice (compressed, presence EQ) + SFX (pitch variation, room reverb) + music (ducked under voice
and big hits) -> master -14 LUFS integrated, true peak < -1 dBTP -> WAV + AAC 320k."""
import importlib, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
import pyloudnorm as pyln
from scipy import signal
from scipy.ndimage import minimum_filter1d

ROOT = Path(__file__).resolve().parents[1]
SR = 48000
AMBIENT = {"waves", "crowd", "wind", "gulls", "fire", "hammer", "engine", "plane", "sizzle", "march", "paper",
           "heli", "wind_gust", "boat_motor", "flag_flap", "chew", "type", "radio_chatter"}
NO_VARY = {"stamp", "impact", "counter", "ding", "scratch", "rimshot", "phone_ring", "goat", "tada", "dun",
           "horn_big", "sonar", "boom", "slam", "vs_hit", "heli"}
HITS = {"slam", "boom", "vs_hit", "stamp", "impact", "punch_whoosh", "dun"}


def true_peak_db(x):
    up = signal.resample_poly(x, 4, 1, axis=0)
    return 20 * np.log10(np.max(np.abs(up)) + 1e-12)


def limiter(x, ceiling_db=-1.3, look=0.004, release=0.08):
    ceil = 10 ** (ceiling_db / 20)
    peak = np.max(np.abs(signal.resample_poly(x, 4, 1, axis=0)), axis=1).reshape(-1, 4).max(1)[: len(x)]
    if len(peak) < len(x):
        peak = np.pad(peak, (0, len(x) - len(peak)))
    gain = np.minimum(1.0, ceil / (peak + 1e-12))
    g = minimum_filter1d(gain, size=2 * int(look * SR) + 1, mode="nearest")
    # one-pole release, vectorised via lfilter on the "attenuation" signal
    a = np.exp(-1 / (release * SR))
    att = 1 - g
    sm = signal.lfilter([1 - a], [1, -a], att)
    out = 1 - np.maximum(att, sm)
    return x * out[:, None]


def compress(x, thresh_db=-22, ratio=3.0, attack=0.005, release=0.12):
    env = np.abs(x)
    a_att, a_rel = np.exp(-1 / (attack * SR)), np.exp(-1 / (release * SR))
    sm = signal.lfilter([1 - a_rel], [1, -a_rel], env)
    db = 20 * np.log10(sm + 1e-9)
    over = np.maximum(0, db - thresh_db)
    gain_db = -over * (1 - 1 / ratio)
    return x * 10 ** (gain_db / 20)


def presence(x):
    x = signal.sosfilt(signal.butter(2, 80, btype="high", fs=SR, output="sos"), x)
    hi = signal.sosfilt(signal.butter(2, 3000, btype="high", fs=SR, output="sos"), x)
    return x + 0.35 * hi


def room_ir(decay=0.7, seed=3):
    r = np.random.default_rng(seed)
    n = int(decay * SR)
    ir = r.standard_normal((n, 2)) * np.exp(-np.arange(n) / SR * 6 / decay)[:, None]
    ir = signal.sosfilt(signal.butter(2, 5000, btype="low", fs=SR, output="sos"), ir, axis=0)
    ir[: int(0.012 * SR)] = 0
    return ir / (np.sqrt(np.sum(ir ** 2, axis=0)) + 1e-9)


def main(ep, sfx_gain=0.62, music_gain=0.32, duck_db=8.0, ceiling_db=-1.8):
    from .stage import load_timeline
    tl = load_timeline(ep)
    sfx_mod = importlib.import_module(f"src.sfx_{ep}")
    total = tl["total"]
    n = int((total + 0.5) * SR)
    meter = pyln.Meter(SR)
    voice = np.zeros(n)
    for c in tl["cues"]:
        a, sr = sf.read(ROOT / f"audio/lines/{ep}_{c['id']}.wav")
        if sr != SR:
            a = signal.resample_poly(a, SR // 8000, sr // 8000)
        try:
            ld = meter.integrated_loudness(np.pad(a, (0, max(0, int(0.5 * SR) - len(a)))))
            a = a * 10 ** ((-17.0 - ld) / 20)
        except Exception:
            pass
        i = int(c["start"] * SR)
        voice[i:i + len(a)] += a[: n - i]
    voice = presence(compress(voice))
    venv = signal.sosfilt(signal.butter(2, 6, btype="low", fs=SR, output="sos"), np.abs(voice))
    venv = np.clip(venv / (np.percentile(venv[venv > 1e-4], 90) + 1e-9), 0, 1)
    # SFX bus
    sfx = np.zeros((n, 2))
    hitenv = np.zeros(n)
    rng = np.random.default_rng(7)
    for k, s in enumerate(tl["sfx"]):
        x = np.asarray(sfx_mod.SFX[s["name"]](s.get("dur")), dtype=np.float64)
        if s["name"] not in NO_VARY:
            f = rng.uniform(0.9, 1.12)
            x = signal.resample(x, max(16, int(len(x) / f)))
        g = s.get("gain", 1.0) * (0.55 if s["name"] in AMBIENT else 0.9)
        pan = 0.0 if s["name"] in NO_VARY else rng.uniform(-0.4, 0.4)
        L, R = np.cos((pan + 1) * np.pi / 4) * 1.41, np.sin((pan + 1) * np.pi / 4) * 1.41
        i = int(s["t"] * SR)
        if i >= n or i + len(x) <= 0:
            continue
        if i < 0:
            x = x[-i:]; i = 0
        x = x[: n - i]
        sfx[i:i + len(x), 0] += x * g * L
        sfx[i:i + len(x), 1] += x * g * R
        if s["name"] in HITS:
            hitenv[i:i + int(0.35 * SR)] = np.maximum(hitenv[i:i + int(0.35 * SR)], np.linspace(1, 0, len(hitenv[i:i + int(0.35 * SR)])))
    ir = room_ir()
    wet = np.stack([signal.fftconvolve(sfx[:, ch], ir[:, ch])[:n] for ch in range(2)], 1)
    sfx = sfx * 0.85 + wet * 0.22
    # music
    if tl.get("bpm"):
        from . import score2 as sc
    else:
        from . import score as sc
    mus = sc.render(tl)[:n]
    mus = np.pad(mus, (0, n - len(mus)))
    duck = 10 ** (-(duck_db * venv + 5.0 * hitenv) / 20)
    mus = mus * duck
    d = int(0.011 * SR)
    music = np.stack([mus, np.concatenate([np.zeros(d), mus[:-d]]) * 0.9 + mus * 0.1], 1)
    mix = np.stack([voice, voice], 1) + sfx * sfx_gain + music * music_gain
    for _ in range(4):
        ld = meter.integrated_loudness(mix)
        mix = mix * 10 ** ((-14.0 - ld) / 20)
        mix = limiter(mix, ceiling_db)
    ld, tp = meter.integrated_loudness(mix), true_peak_db(mix)
    print(f"master: {ld:.2f} LUFS, true peak {tp:.2f} dBTP, {len(mix) / SR:.2f}s")
    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    wav = out / f"mix_{ep}.wav"
    sf.write(wav, mix.astype(np.float32), SR, subtype="PCM_24")
    m4a = out / f"mix_{ep}.m4a"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "aac", "-b:a", "320k", str(m4a)], check=True)
    print("wrote", m4a)
