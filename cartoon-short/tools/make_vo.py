"""Generate narration with Kokoro TTS line by line, then get word timings by aligning
an ASR transcript (sherpa-onnx zipformer token timestamps) to the known script."""
import sys, json, re, difflib, numpy as np, soundfile as sf
sys.path.insert(0, sys.argv[4])
from vo_lines import LINES, SUBS, PAUSE, DEFAULT_PAUSE
from kokoro_onnx import Kokoro
import sherpa_onnx

M, OUT, VOICE = sys.argv[1], sys.argv[2], sys.argv[3]
SPEED = float(sys.argv[5]) if len(sys.argv) > 5 else 1.3
k = Kokoro(f"{M}/kokoro-v1.0.onnx", f"{M}/voices-v1.0.bin")
Z = f"{M}/sherpa-onnx-zipformer-en-2023-06-26"
rec = sherpa_onnx.OfflineRecognizer.from_transducer(
    encoder=f"{Z}/encoder-epoch-99-avg-1.onnx", decoder=f"{Z}/decoder-epoch-99-avg-1.onnx",
    joiner=f"{Z}/joiner-epoch-99-avg-1.onnx", tokens=f"{Z}/tokens.txt", num_threads=4)

def norm(w): return re.sub(r"[^a-z0-9']", "", w.lower())

SR = 24000
lead = 0.15
audio = [np.zeros(int(lead * SR), np.float32)]
t = lead
words_out, lines_out = [], []
for i, entry in enumerate(LINES):
    # a line is plain text (narrator), or (text, voice[, speed]) for a character's line
    if isinstance(entry, (tuple, list)):
        line, lvoice = entry[0], entry[1]; lspeed = entry[2] if len(entry) > 2 else SPEED
    else:
        line, lvoice, lspeed = entry, VOICE, SPEED
    cap_words = line.split()
    tts_words = []  # (caption index, tts word)
    for ci, w in enumerate(cap_words):
        core = re.sub(r"[^\w']", "", w)
        rep = SUBS.get(core)
        if rep:
            punct = w[len(w.rstrip(",.!?")):]
            parts = (rep + punct).split()
            for p in parts: tts_words.append((ci, p))
        else:
            tts_words.append((ci, w))
    text = " ".join(w for _, w in tts_words)
    s, sr = k.create(text, voice=lvoice, speed=lspeed, lang="en-us")
    assert sr == SR
    # trim leading/trailing silence
    env = np.abs(s) > 0.01
    idx = np.where(env)[0]
    a0 = max(0, idx[0] - int(0.02 * SR)); a1 = min(len(s), idx[-1] + int(0.06 * SR))
    s = s[a0:a1].astype(np.float32)
    dur = len(s) / SR
    # ASR on this line (16k)
    s16 = np.interp(np.arange(0, len(s), SR / 16000), np.arange(len(s)), s).astype(np.float32)
    st = rec.create_stream(); st.accept_waveform(16000, s16); rec.decode_stream(st)
    toks, tss = st.result.tokens, st.result.timestamps
    # group BPE tokens into words
    asr_words = []
    for tok, ts in zip(toks, tss):
        if tok.startswith("▁") or not asr_words:
            asr_words.append([tok.replace("▁", ""), ts])
        else:
            asr_words[-1][0] += tok
    asr_norm = [norm(w) for w, _ in asr_words]
    tts_norm = [norm(w) for _, w in tts_words]
    # Expand hyphenated tts words for matching (fifty-eight -> fifty eight)
    sm = difflib.SequenceMatcher(a=tts_norm, b=asr_norm, autojunk=False)
    start = [None] * len(tts_words)
    for a, b, n in sm.get_matching_blocks():
        for j in range(n): start[a + j] = asr_words[b + j][1]
    # fill gaps by interpolation weighted on length
    lens = [max(2, len(x)) for x in tts_norm]
    if start[0] is None: start[0] = 0.0
    known = [(j, start[j]) for j in range(len(start)) if start[j] is not None]
    for j in range(len(start)):
        if start[j] is None:
            prev = max((kk for kk in known if kk[0] < j), key=lambda x: x[0])
            nxt = [kk for kk in known if kk[0] > j]
            if nxt:
                n0 = min(nxt, key=lambda x: x[0])
                tot = sum(lens[prev[0]:n0[0]]); part = sum(lens[prev[0]:j])
                start[j] = prev[1] + (n0[1] - prev[1]) * part / tot
            else:
                tot = sum(lens[prev[0]:]); part = sum(lens[prev[0]:j])
                start[j] = prev[1] + (dur - prev[1]) * part / tot
    start = [max(0.0, x - 0.03) for x in start]
    start[0] = 0.0
    # caption words: start of their first tts word
    cap_start = {}
    for (ci, _), st0 in zip(tts_words, start):
        cap_start.setdefault(ci, st0)
    for ci, w in enumerate(cap_words):
        s0 = t + cap_start[ci]
        e0 = t + (cap_start[ci + 1] if ci + 1 < len(cap_words) else dur)
        words_out.append({"w": w, "s": round(s0, 3), "e": round(e0, 3), "line": i, "spk": "n" if lvoice == VOICE else lvoice})
    lines_out.append({"i": i, "text": line, "voice": lvoice, "s": round(t, 3), "e": round(t + dur, 3),
                      "asr": " ".join(w for w, _ in asr_words)})
    print(f"{i:2d} {t:6.2f}-{t+dur:6.2f} | {line}\n    ASR: {' '.join(w for w,_ in asr_words)}", flush=True)
    audio.append(s)
    gap = PAUSE.get(i, DEFAULT_PAUSE)
    audio.append(np.zeros(int(gap * SR), np.float32))
    t += dur + gap
audio.append(np.zeros(int(0.6 * SR), np.float32))
full = np.concatenate(audio)
full = full / max(1e-6, np.abs(full).max()) * 0.89
sf.write(f"{OUT}/vo.wav", full, SR)
json.dump({"duration": round(len(full) / SR, 3), "words": words_out, "lines": lines_out},
          open(f"{OUT}/timing.json", "w"), indent=1)
print("TOTAL", len(full) / SR, "words", len(words_out), "wps", len(words_out) / t)
