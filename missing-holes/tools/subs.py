"""events.json (the caption phrases the page shows) → subtitles_en.srt, with the style's hold check:
every phrase stays up ≥ max(1.8 s, its speech + 0.6 s), unless the next phrase takes over (then it must at least outlast its speech).
Run: python3 tools/subs.py   (after events.mjs). Exits 1 if a phrase is held too short."""
import json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ev = json.load(open(os.path.join(HERE, 'events.json')))['ev']
caps = sorted([e for e in ev if e['type'] == 'cap'], key=lambda e: e['t'])
def fmt(s):
    ms = int(round(max(0, s) * 1000)); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
bad = 0; out = []
for k, c in enumerate(caps):
    t0, t1 = c['t'], c['t1']
    if k + 1 < len(caps): t1 = min(t1, caps[k + 1]['t'])
    need = max(1.8, c['se'] - t0 + .6); nxt = k + 1 < len(caps) and caps[k + 1]['t'] - .03 <= t1
    ok = (t1 - t0) >= need - 1e-3 or (nxt and t1 >= c['se'] - 1e-3)   # se is rounded to ms, t to 0.1 ms
    if not ok: bad += 1
    print(('OK ' if ok else 'BAD'), f"{t0:6.2f}–{t1:6.2f}  held {t1 - t0:4.2f}s  need {need:4.2f}s{'  (next phrase follows on)' if nxt and (t1 - t0) < need else ''}  {c['text']}")
    out.append(f"{k + 1}\n{fmt(t0)} --> {fmt(t1)}\n{c['text']}\n")
open(os.path.join(HERE, 'subtitles_en.srt'), 'w', encoding='utf-8').write('\n'.join(out))
print('subtitles_en.srt:', len(out), 'phrases'); sys.exit(1 if bad else 0)
