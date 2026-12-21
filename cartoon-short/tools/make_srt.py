"""Write an .srt subtitle file from a story's word timings (assets/timing.json).

  python3 tools/make_srt.py stories/<name>/assets/timing.json out.srt [max_chars]

A caption is at most 42 characters (one line on a phone). It never crosses a sentence
line, ends at punctuation where it can, and a long clause is cut into balanced parts,
never right after a small word like "the" or "to". Each caption stays on screen
a little past its last word, but never overlaps the next one.
"""
import json, sys

src, dst = sys.argv[1], sys.argv[2]
MAX = int(sys.argv[3]) if len(sys.argv) > 3 else 42
t = json.load(open(src))
words = t['words']


def stamp(x):
    ms = int(round(x * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return '%02d:%02d:%02d,%03d' % (h, m, s, ms)


WEAK = {'a', 'an', 'the', 'to', 'of', 'on', 'in', 'at', 'for', 'with', 'and', 'but', 'or', 'named', 'so', 'is', 'were', 'was', 'be', 'got', 'one', 'very',
        'from', 'their', 'his', 'her', 'its', 'our', 'your', 'my', 'that', 'who', 'which', 'than', 'as', 'if', 'when'}
# a caption is easiest to read when the next one opens a new phrase: 'a glass case | at a London stamp show', not 'a glass | case at ...'
STARTERS = {'at', 'in', 'on', 'with', 'from', 'to', 'for', 'that', 'who', 'which', 'because', 'when', 'so', 'and', 'but', 'or', 'as', 'after', 'before', 'while', 'by', 'into'}


def clauses(ws):
    """split a sentence line at punctuation into clauses"""
    out, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w)
        if w['w'][-1] in '.,?!;:' and i + 1 < len(ws): out.append(cur); cur = []
    if cur: out.append(cur)
    return out


def length(ws): return len(' '.join(x['w'] for x in ws))


def best_split(ws):
    """cut a clause that is too long into balanced parts, never after a weak word"""
    if length(ws) <= MAX + 3 or len(ws) < 2: return [ws]
    n = -(-length(ws) // MAX)
    best = None
    def rec(start, parts_left, acc):
        nonlocal best
        if parts_left == 1:
            parts = acc + [ws[start:]]
            if any(length(p) > MAX for p in parts): return
            ideal = length(ws) / len(parts)
            cost = sum((length(p) - ideal) ** 2 for p in parts)
            cost += sum(400 for p in parts[:-1] if p[-1]['w'].lower().strip(',.') in WEAK)
            cost -= sum(300 for q in parts[1:] if q[0]['w'].lower().strip(',.') in STARTERS)
            cost += sum(400 for p, q in zip(parts, parts[1:]) if p[-1]['w'][:1].isupper() and q[0]['w'][:1].isupper())   # keep names whole
            if best is None or cost < best[0]: best = (cost, parts)
            return
        for cut in range(start + 1, len(ws) - parts_left + 2):
            rec(cut, parts_left - 1, acc + [ws[start:cut]])
    while best is None and n <= len(ws):
        rec(0, n, []); n += 1
    return best[1] if best else [ws]


chunks = []
for line in sorted({w['line'] for w in words}):
    ws = [w for w in words if w['line'] == line]
    # whole line if it fits, else clause by clause (short neighbours merged), each clause balanced
    if length(ws) <= MAX: chunks.append(ws); continue
    merged = []
    for c in clauses(ws):
        if merged and length(merged[-1]) < 6: merged[-1] = merged[-1] + c          # a lone 'Ha!' is too quick to read
        elif merged and length(merged[-1]) + 1 + length(c) <= MAX and length(merged[-1]) < 14: merged[-1] = merged[-1] + c
        else: merged.append(c)
    for c in merged: chunks.extend(best_split(c))

with open(dst, 'w') as f:
    for i, c in enumerate(chunks):
        a = c[0]['s']; b = c[-1]['e'] + 0.3
        if i + 1 < len(chunks): b = min(b, chunks[i + 1][0]['s'] - 0.02)
        f.write('%d\n%s --> %s\n%s\n\n' % (i + 1, stamp(a), stamp(b), ' '.join(x['w'] for x in c)))
print('wrote', dst, len(chunks), 'captions')
