"""Offline speech check for this film (stand-in for core/tts/asr_check.py, whose Whisper download from Hugging Face is
blocked here). Same contract: python asr_sherpa.py lines.json voices_dir  → exit 0 when every line transcribes back word for
word, 1 otherwise; writes voices_dir/words.json with per-word start/end times.

  · text check: Whisper base.en (sherpa-onnx export, k2-fsa GitHub release), English normalised exactly like asr_check.py
  · word times: Zipformer transducer (sherpa-onnx, token timestamps), aligned to the script words
Models: $ASR_MODELS (default ~/tools) with sherpa-onnx-whisper-base.en/ and sherpa-onnx-zipformer-en-2023-06-26/.
Run with the venv that has sherpa-onnx (~/tools/asr-venv/bin/python). Also: --file x.wav --text "..." checks one file (≤ 30 s); --file final.wav --events events.json voice/lines.json checks every line inside the final mix.
"""
import sys, os, json, re, difflib, argparse
import numpy as np, soundfile as sf

M = os.environ.get('ASR_MODELS', os.path.expanduser('~/tools'))
_ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
_TENS = 'x x twenty thirty forty fifty sixty seventy eighty ninety'.split()


def num_words(n):
    out = []
    if n >= 100: out += [_ONES[n // 100], 'hundred']; n %= 100
    if n >= 20: out.append(_TENS[n // 10]); n %= 10
    if n or not out: out.append(_ONES[n])
    return out


def norm_en(s):
    out = []
    for raw in s.lower().replace("'", '').replace('’', '').replace('-', ' ').replace('—', ' ').split():
        w = re.sub(r'[^a-z0-9]', '', raw)
        if not w: continue
        if re.fullmatch(r'0|[1-9]\d{0,2}', w): out += num_words(int(w))
        elif w == 'and' and out and out[-1] == 'hundred': pass
        elif w == 'ii' and out and out[-1] == 'war': out.append('two')   # Whisper writes "World War II"
        else: out.append(w)
    return out


def load16k(path, pad=0.6):
    a, sr = sf.read(path, dtype='float32', always_2d=True)
    a = a.mean(1)
    if sr != 16000:
        import soxr
        a = soxr.resample(a, sr, 16000).astype(np.float32)
    z = np.zeros(int(pad * 16000), np.float32)
    return np.concatenate([z, a, z]), pad


def recognizers():
    import sherpa_onnx as so
    w = os.path.join(M, 'sherpa-onnx-whisper-base.en')
    z = os.path.join(M, 'sherpa-onnx-zipformer-en-2023-06-26')
    wh = so.OfflineRecognizer.from_whisper(encoder=f'{w}/base.en-encoder.onnx', decoder=f'{w}/base.en-decoder.onnx',
                                           tokens=f'{w}/base.en-tokens.txt', language='en', task='transcribe', num_threads=4)
    zp = so.OfflineRecognizer.from_transducer(encoder=f'{z}/encoder-epoch-99-avg-1.onnx', decoder=f'{z}/decoder-epoch-99-avg-1.onnx',
                                              joiner=f'{z}/joiner-epoch-99-avg-1.onnx', tokens=f'{z}/tokens.txt', num_threads=4,
                                              decoding_method='modified_beam_search')
    return wh, zp


def run(rec, a):
    s = rec.create_stream(); s.accept_waveform(16000, a); rec.decode_stream(s); return s.result


def word_times(zp, a, pad, script_words, dur):
    r = run(zp, a)
    toks, ts = list(r.tokens), list(r.timestamps)
    heard, starts = [], []
    for tok, t in zip(toks, ts):
        if tok.startswith((' ', '▁')) or not heard:
            heard.append(tok.lstrip(' ▁').lower()); starts.append(t - pad)
        else:
            heard[-1] += tok.lower()
    heard = [re.sub(r"[^a-z0-9]", '', h) for h in heard]
    sw = [re.sub(r'[^a-z0-9]', '', w.lower().replace("'", '')) for w in script_words]
    st = [None] * len(sw)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, sw, heard, autojunk=False).get_opcodes():
        if tag == 'equal' or (tag == 'replace' and i2 - i1 == j2 - j1):
            for k in range(i2 - i1): st[i1 + k] = starts[j1 + k]
        elif tag == 'replace':
            for k in range(i2 - i1): st[i1 + k] = starts[j1] + (starts[j2 - 1] - starts[j1]) * k / max(1, i2 - i1 - 1) if j2 > j1 else None
    # fill gaps by interpolation, keep monotone
    known = [(i, t) for i, t in enumerate(st) if t is not None]
    if not known: st = [dur * i / len(sw) for i in range(len(sw))]
    else:
        for i in range(len(st)):
            if st[i] is None:
                prev = max([k for k in known if k[0] < i], default=(-1, 0.0), key=lambda k: k[0])
                nxt = min([k for k in known if k[0] > i], default=(len(sw), dur), key=lambda k: k[0])
                st[i] = prev[1] + (nxt[1] - prev[1]) * (i - prev[0]) / (nxt[0] - prev[0])
    st = [max(0.0, min(dur, t)) for t in st]
    for i in range(1, len(st)): st[i] = max(st[i], st[i - 1] + 0.02)
    out = []
    for i, w in enumerate(script_words):
        end = st[i + 1] - 0.02 if i + 1 < len(st) else dur
        out.append({'w': w, 't0': round(st[i], 3), 't1': round(max(st[i] + 0.05, end), 3)})
    return out, ' '.join(heard)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('lines', nargs='?'); ap.add_argument('voices', nargs='?')
    ap.add_argument('--file'); ap.add_argument('--text'); ap.add_argument('--events')
    o = ap.parse_args()
    wh, zp = recognizers()
    if o.file and o.events:                      # the final mix, line by line: each voice line's window, heard over the music
        a, pad = load16k(o.file, pad=0)
        L = json.load(open(o.lines)); L = {x['id']: x for x in L} if isinstance(L, list) else L; D = json.load(open(os.path.join(os.path.dirname(o.lines), 'dur.json')))
        bad = 0
        for e in [e for e in json.load(open(o.events))['ev'] if e['type'] == 'vo']:
            exp = L[e['id']]['text'] if isinstance(L[e['id']], dict) else L[e['id']]
            seg = a[int((e['t'] - .15) * 16000):int((e['t'] + D[e['id']] + .35) * 16000)]
            seg = np.concatenate([np.zeros(9600, np.float32), seg, np.zeros(9600, np.float32)])
            got = run(wh, seg).text; r = difflib.SequenceMatcher(None, norm_en(exp), norm_en(got)).ratio()
            bad += r < .9; print(('OK ' if r >= .9 else 'BAD'), e['id'], f'{r:.2f}', '|', got.strip())
        sys.exit(1 if bad else 0)
    if o.file:
        a, pad = load16k(o.file)
        got = run(wh, a).text
        exp, hw = norm_en(o.text or ''), norm_en(got)
        ratio = difflib.SequenceMatcher(None, exp, hw).ratio()
        print(f'heard: {got.strip()}\nword similarity to script: {ratio:.3f}')
        sys.exit(0 if ratio >= 0.9 else 1)
    lines = json.load(open(o.lines))
    words, bad = {}, 0
    for L in lines:
        p = os.path.join(o.voices, f"{L['id']}.wav")
        a, pad = load16k(p)
        dur = len(a) / 16000 - 2 * pad
        got = run(wh, a).text.strip()
        exp = norm_en(L.get('asr', L['text']))
        ok = norm_en(got) == exp
        bad += not ok
        print(f"{'✓' if ok else '✗'} {L['id']}: {got}" + ('' if ok else f"\n    expected: {' '.join(exp)}\n    heard:    {' '.join(norm_en(got))}"))
        script_words = [w for w in re.split(r'\s+', L['text'].strip()) if re.search(r'[A-Za-z0-9]', w)]
        words[L['id']], zh = word_times(zp, a, pad, script_words, dur)
    json.dump(words, open(os.path.join(o.voices, 'words.json'), 'w'), indent=1)
    print(f'{len(lines) - bad}/{len(lines)} lines pass; word times → {os.path.join(o.voices, "words.json")}')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
