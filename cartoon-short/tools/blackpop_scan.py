#!/usr/bin/env python3
"""Find one-frame black blocks (NaN/Inf poisoning from the bloom chain, or any other single-frame dropout).

A block is a "pop" in frame f when it is (near) exact black in f but clearly brighter in BOTH f-1 and f+1.
Designed dark areas (night shots, vignette, fades) are dark in the neighbours too, so they never count; a cut
puts the same dark block in f and f+1, so it does not count either. A frame is flagged when the pop blocks
form ONE connected region of at least --min-blocks blocks: a NaN blot is a solid region, while sparkle fields
on a dark set and thin moving silhouettes only give scattered single blocks.

  python3 tools/blackpop_scan.py film.mp4 [--min-blocks 12] [--json out.json]

Frames are decoded at quarter size (270x480 for a 1080x1920 film) and compared in 8x8 blocks, which is
32x32 px of the real frame. One Inf pixel in the bloom pyramid blots out 200+ px (>= ~30 blocks); the real
glitch in the Pickles film was a 490-block rectangle. Exit status 1 when anything is flagged.
"""
import argparse, json, subprocess, sys
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('video')
ap.add_argument('--w', type=int, default=270)
ap.add_argument('--h', type=int, default=480)
ap.add_argument('--block', type=int, default=8)
ap.add_argument('--dark', type=float, default=4, help='block max luma (0-255) at or below this counts as black (NaN blots are exactly 0)')
ap.add_argument('--drop', type=float, default=28, help='neighbours must be this much brighter (block mean)')
ap.add_argument('--min-blocks', type=int, default=12, help='size of the largest connected pop region that gets a frame flagged')
ap.add_argument('--json')
a = ap.parse_args()

cmd = ['ffmpeg', '-v', 'error', '-i', a.video, '-vf', f'scale={a.w}:{a.h}:flags=area,format=gray', '-f', 'rawvideo', '-']
p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
fs = a.w * a.h
B = a.block
bw, bh = a.w // B, a.h // B

def blocks(g):
    g = g[:bh * B, :bw * B].reshape(bh, B, bw, B)
    return g.max(axis=(1, 3)).astype(np.float32), g.mean(axis=(1, 3)).astype(np.float32)

def largest_region(mask):
    """size and bbox of the biggest 4-connected region of True cells (the grid is only ~34x60)"""
    h, w = mask.shape
    seen = np.zeros_like(mask, bool)
    best = (0, None)
    for y0 in range(h):
        for x0 in range(w):
            if not mask[y0, x0] or seen[y0, x0]:
                continue
            stack = [(y0, x0)]; seen[y0, x0] = True
            cells = []
            while stack:
                y, x = stack.pop(); cells.append((y, x))
                for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not seen[yy, xx]:
                        seen[yy, xx] = True; stack.append((yy, xx))
            if len(cells) > best[0]:
                ys = [c[0] for c in cells]; xs = [c[1] for c in cells]
                best = (len(cells), (min(xs), min(ys), max(xs) + 1, max(ys) + 1))
    return best

prev = cur = None
n = 0
hits = []
while True:
    raw = p.stdout.read(fs)
    if len(raw) < fs:
        break
    nxt = blocks(np.frombuffer(raw, np.uint8).reshape(a.h, a.w))
    if prev is not None:
        mx, mean = cur
        pop = (mx <= a.dark) & (np.minimum(prev[1], nxt[1]) - mean >= a.drop)
        if int(pop.sum()) >= a.min_blocks:
            k, bb = largest_region(pop)
            if k >= a.min_blocks:
                sc = B * 1080 // a.w          # block -> pixels of the real frame
                hits.append({'frame': n - 1, 'blocks': k, 'bbox_px': [int(v * sc) for v in bb]})
    prev, cur = cur, nxt
    n += 1
p.stdout.close(); p.wait()

print(f'{n} frames scanned, {len(hits)} flagged (connected black region of >= {a.min_blocks} blocks of {B}x{B} at {a.w}x{a.h}, bright in both neighbours)')
for h in hits:
    print(f"  f{h['frame']:<5} t={h['frame'] / 30:6.2f}s  blocks={h['blocks']:<4} bbox(1080p px)={h['bbox_px']}")
if a.json:
    json.dump({'frames': n, 'hits': hits}, open(a.json, 'w'), indent=1)
sys.exit(1 if hits else 0)
