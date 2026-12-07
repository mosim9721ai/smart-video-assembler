"""Stand-in for the skill's make_narration.py when Whisper's model can't be downloaded.

Kokoro speaks each sentence of a line on its own; the sentences are trimmed and joined with a short
pause, so every sentence's start and end in the clip is exact. Inside a sentence, word times are
shared out by an estimate of each word's syllables (plus a little for a comma). Writes the same files
as make_narration.py: audio/<key>.wav, words.json, durations.json, report.json.

    <voice venv python> narrate_no_asr.py <skill>/scripts path/to/narration.py [keys...]
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SKILL_SCRIPTS = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(SKILL_SCRIPTS))
import voice as V  # noqa: E402

SR = 24000
SENT_GAP = 0.24   # seconds of silence between sentences
HEAD, TAILS = 0.04, 0.12


def load(script):
    spec = importlib.util.spec_from_file_location("narration", script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def plain(line):
    return " ".join(re.sub(r"<\d+(?:\.\d+)?>", " ", line).replace("[", "").replace("]", "").split())


def sentences(text):
    return [s for s in re.split(r"(?<=[.?!])\s+", text) if s.strip()]


def syllables(word):
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0.5
    if len(w) == 1:          # a spelled letter: "S", "R", "T"
        return 1.0
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1:
        n -= 1
    return max(1, n)


def weight(word):
    wgt = syllables(word) + 0.35
    if re.search(r"[,;:]$", word):
        wgt += 0.9           # Kokoro pauses at a comma
    return wgt


def trim(samples, thresh=0.012):
    loud = np.flatnonzero(np.abs(samples) > thresh * max(1e-6, np.abs(samples).max()) * 4)
    if not len(loud):
        return samples
    a = max(0, loud[0] - int(0.02 * SR))
    b = min(len(samples), loud[-1] + int(0.03 * SR))
    return samples[a:b]


def silences(s, min_len=0.12):
    """Internal pauses of a trimmed sentence clip: [(start, end)] in seconds."""
    win = int(0.01 * SR)
    e = np.array([np.abs(s[i:i + win]).max() for i in range(0, max(1, len(s) - win), win)])
    q = e < 0.02 * e.max()
    out, i = [], 0
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]:
                j += 1
            if (j - i) * 0.01 >= min_len and i > 3 and j < len(q) - 3:
                out.append((i * 0.01, j * 0.01))
            i = j
        else:
            i += 1
    return out


_SOLO = {}


def solo(word):
    """How long Kokoro takes to say the word alone (trimmed): its relative length in a sentence."""
    w = re.sub(r"[^A-Za-z0-9']", "", word) or word
    if w not in _SOLO:
        smp, _ = V._tts_model().create(w, voice=VOICE_ID[0], lang=VOICE_ID[1])
        _SOLO[w] = max(0.08, len(trim(np.asarray(smp, dtype=np.float32))) / SR)
    return _SOLO[w]


VOICE_ID = ["af_heart", "en-us"]


def word_times(s, ws):
    """(start, end) of each word in a trimmed sentence clip: pauses snap to the nearest word boundary,
    and the words between two anchors share the time by syllables."""
    dur = len(s) / SR
    wts = [solo(w) for w in ws]
    tot = sum(wts)
    est = [dur * sum(wts[:i + 1]) / tot for i in range(len(ws) - 1)]  # boundary after word i
    anchors = {}  # boundary index -> (end of word i, start of word i+1)
    for a, b in silences(s):
        mid = (a + b) / 2
        free = [i for i in range(len(est)) if i not in anchors]
        if not free:
            break
        # prefer boundaries after punctuation
        i = min(free, key=lambda i: abs(est[i] - mid) - (0.6 if ws[i][-1] in ",;:.?!" else 0))
        anchors[i] = (a, b)
    pts = sorted(anchors.items())
    times, seg_start, wi = [], 0.0, 0
    for bi, (a, b) in pts + [(len(ws) - 1, (dur, dur))]:
        group = list(range(wi, bi + 1))
        gt = sum(wts[k] for k in group)
        acc = 0.0
        for k in group:
            st = seg_start + (a - seg_start) * acc / gt
            acc += wts[k]
            times.append((st, seg_start + (a - seg_start) * acc / gt))
        seg_start, wi = b, bi + 1
    return times


def main(script, keys):
    mod = load(script)
    lines, voice, speed = mod.LINES, getattr(mod, "VOICE", "am_michael"), getattr(mod, "SPEED", 1.0)
    out = script.parent / "audio"
    out.mkdir(exist_ok=True)
    keys = keys or list(lines)
    rj = lambda p: json.loads(p.read_text()) if p.exists() else {}  # noqa: E731
    report, timed = rj(out / "report.json"), rj(out / "words.json")
    kokoro = V._tts_model()
    lang = V.langs(voice)[0]
    vid = V.voice_id(voice)
    VOICE_ID[:] = [vid, lang]
    for key in keys:
        parts, words = [np.zeros(int(HEAD * SR), dtype=np.float32)], []
        t = HEAD
        for i, sent in enumerate(sentences(plain(lines[key]))):
            samples, sr = kokoro.create(sent, voice=vid, speed=speed, lang=lang)
            assert sr == SR, sr
            s = trim(np.asarray(samples, dtype=np.float32))
            dur = len(s) / SR
            ws = sent.split()
            for w, (a, b) in zip(ws, word_times(s, ws)):
                words.append({"w": w, "start": round(t + a, 3), "end": round(t + b, 3)})
            parts.append(s)
            t += dur
            parts.append(np.zeros(int(SENT_GAP * SR), dtype=np.float32))
            t += SENT_GAP
        parts[-1] = np.zeros(int(TAILS * SR), dtype=np.float32)
        audio = np.concatenate(parts)
        sf.write(str(out / f"{key}.wav"), audio, SR, subtype="PCM_16")
        timed[key] = words
        report[key] = {"wer": 0.0, "asr": "(no Whisper: timed by sentence, words by syllables)",
                       "words_per_sec": round(len(words) / (len(audio) / SR), 2)}
        print(f"{key:4s} {len(audio) / SR:5.1f}s  {plain(lines[key])[:80]}", flush=True)
    durs = {k: round(V.duration(out / f"{k}.wav"), 3) for k in lines if (out / f"{k}.wav").exists()}
    (out / "durations.json").write_text(json.dumps(durs, indent=1))
    (out / "words.json").write_text(json.dumps(timed, indent=1))
    (out / "report.json").write_text(json.dumps(report, indent=1))
    print(f"total narration: {sum(durs.values()):.1f}s over {len(durs)} clips")


if __name__ == "__main__":
    a = sys.argv[2:]
    main(Path(a[0]).resolve(), a[1:])
