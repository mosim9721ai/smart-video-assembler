"""Kokoro (ONNX) voice generation with exact per-word timestamps.

The q8 Kokoro graph is patched (see src/setup_models.py) to also output the duration predictor
("duration": frames per phoneme token). kokoro-onnx turns that into per-phoneme Timing objects;
here they are grouped into words.

Usage: python -m src.tts fork        (run from kw/)
Writes audio/lines/<line>.wav, audio/lines/<line>.words.json, audio/cues_<id>.json
"""
import importlib, json, re, sys, os
from pathlib import Path
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = Path(__file__).resolve().parents[1]
SR = 24000
LEAD_IN = 0.12          # first word starts this long after frame 0


def tts_text(text):
    t = text.replace("…", "...")
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def split_words(text):
    """Spoken words with their display form; punctuation-only tokens dropped."""
    out = []
    for tok in text.replace("…", "… ").split():
        core = re.sub(r"[^\w'\-]", "", tok)
        if core:
            out.append(tok.strip())
    return out


def phoneme_groups(timings):
    """Group Timing objects into words: split on spaces, drop punctuation-only groups.
    Returns lists of letter Timings (one list per phoneme word)."""
    groups, cur = [], []
    for t in timings:
        if t.phoneme == " ":
            if cur:
                groups.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur:
        groups.append(cur)
    punct = set(".,!?;:…—–-\"'()“”")
    real = []
    for g in groups:
        letters = [t for t in g if t.phoneme not in punct and t.phoneme not in "ˈˌ"]
        if letters:
            real.append(letters)
    return real


def align(words, groups, k):
    """espeak only ever fuses words (e.g. 'in the' -> 'ɪnðə'), never splits them.
    DP: each phoneme group covers >=1 consecutive words, minimising length mismatch;
    fused groups are split at the phoneme level, proportional to isolated word lengths."""
    if len(words) == len(groups):
        return [(w, g[0].start, g[-1].end) for w, g in zip(words, groups)]
    lens = []
    for w in words:
        ph = k.tokenizer.phonemize(re.sub(r"[^\w'\- ]", "", w))
        lens.append(max(1, len([c for c in ph if c.strip() and c not in "ˈˌ"])))
    W, G = len(words), len(groups)
    INF = 1e9
    dp = [[INF] * (W + 1) for _ in range(G + 1)]
    bk = [[0] * (W + 1) for _ in range(G + 1)]
    dp[0][0] = 0
    for gi in range(1, G + 1):
        gl = len(groups[gi - 1])
        for wi in range(1, W + 1):
            for n in range(1, min(4, wi) + 1):      # a group fuses at most 4 words
                c = dp[gi - 1][wi - n] + abs(gl - sum(lens[wi - n:wi])) + (n - 1) * 0.5
                if c < dp[gi][wi]:
                    dp[gi][wi], bk[gi][wi] = c, n
    out, wi = [], W
    spans = []
    for gi in range(G, 0, -1):
        n = bk[gi][wi]
        spans.append((gi - 1, wi - n, wi))
        wi -= n
    for gi, a, b in reversed(spans):
        g = groups[gi]
        if b - a == 1:
            out.append((words[a], g[0].start, g[-1].end))
            continue
        tot = sum(lens[a:b]); acc = 0
        for j in range(a, b):
            i0 = int(round(acc / tot * len(g))); acc += lens[j]
            i1 = max(i0 + 1, int(round(acc / tot * len(g))))
            seg = g[i0:min(i1, len(g))] or [g[-1]]
            out.append((words[j], seg[0].start, seg[-1].end))
    print(f"   ~ fused words split ({W} words / {G} phoneme groups)")
    return out


def main(ep_id):
    ep = importlib.import_module(f"episode.{ep_id}_lines")
    k = Kokoro(str(ROOT / "models/kokoro-q8-dur.onnx"), str(ROOT / "models/voices-en.npz"))
    assert k.has_timings, "model must expose the duration output"
    outdir = ROOT / "audio/lines"
    outdir.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[2:])
    cues, t = [], LEAD_IN
    for lid, spk, text, pause in ep.LINES:
        voice, speed = ep.VOICES[spk]
        wav_p = outdir / f"{ep_id}_{lid}.wav"
        words_p = outdir / f"{ep_id}_{lid}.words.json"
        if only and lid not in only and wav_p.exists():
            audio, _ = sf.read(wav_p)
            words = json.loads(words_p.read_text())["words"]
        else:
            audio, sr, spoken = k.create_timed(tts_text(text), voice, speed=speed, lang="en-us",
                                               sentence_pause=0.22, clause_pause=0.08)
            assert sr == SR
            audio = np.asarray(audio, dtype=np.float32)
            # small fade in/out against clicks
            f = int(0.004 * SR)
            audio[:f] *= np.linspace(0, 1, f)
            audio[-f:] *= np.linspace(1, 0, f)
            words = [dict(w=w, s=round(float(s), 3), e=round(float(e), 3))
                     for w, s, e in align(split_words(text), phoneme_groups(spoken), k)]
            sf.write(wav_p, audio, SR, subtype="PCM_16")
            words_p.write_text(json.dumps(dict(id=lid, speaker=spk, text=text, voice=voice, speed=speed,
                                               duration=round(len(audio) / SR, 3), words=words), indent=1))
        dur = len(audio) / SR
        cues.append(dict(id=lid, speaker=spk, start=round(t, 3), end=round(t + dur, 3), pause=pause))
        print(f"{lid:4s} {spk:9s} {dur:5.2f}s  {text[:70]}")
        t += dur + pause
    (ROOT / f"audio/cues_{ep_id}.json").write_text(json.dumps(dict(id=ep_id, total=round(t, 3), cues=cues), indent=1))
    print(f"TOTAL {t:.2f}s  ({int(t // 60)}:{t % 60:04.1f})  words={sum(len(split_words(x[2])) for x in ep.LINES)}")


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    main(sys.argv[1] if len(sys.argv) > 1 else "fork")
