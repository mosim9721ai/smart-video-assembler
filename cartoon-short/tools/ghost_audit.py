#!/usr/bin/env python3
"""Find frames where sub-frame motion blur will show as stepped "ghost" copies.

The cine renderer averages K sub-frames spread over `shutter` of a frame. If something moves `v` pixels per frame, neighbouring
copies are v*shutter/K pixels apart. Up to ~3-4 px that reads as smooth blur; beyond ~6 px you see separate copies.

    node tools/ghost_looks.mjs --story pickles > looks.json
    python3 tools/ghost_audit.py film.mp4 looks.json [--thr 5] [--top 40] [--sheet out.jpg]

v is measured with dense optical flow on the rendered film (99th percentile over the frame, scaled to 1080 px wide), so it is the
speed of the fastest 1% of the picture. Frames with a camera-only blur (`fill` > 0) are listed but their gap is mostly filled.
The ranking score is the share of the frame (in %) that has a strong edge AND a gap above --thr: small fast specks (a spark, a
page corner) barely count, a bus or a crowd crossing the frame counts a lot.
"""
import json, subprocess, sys, argparse
import numpy as np, cv2

ap = argparse.ArgumentParser()
ap.add_argument('film'); ap.add_argument('looks')
ap.add_argument('--thr', type=float, default=5.0, help='flag gaps above this many 1080p pixels')
ap.add_argument('--top', type=int, default=40)
ap.add_argument('--min', type=float, default=1.0, help='flag frames whose score (%% of the frame) is above this')
ap.add_argument('--sheet', default=None, help='write a contact sheet of the worst frames')
ap.add_argument('--w', type=int, default=270); ap.add_argument('--h', type=int, default=480)
a = ap.parse_args()

looks = {r['f']: r for r in json.load(open(a.looks))}
W, H = a.w, a.h
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', a.film, '-vf', f'scale={W}:{H}:flags=area,format=gray', '-f', 'rawvideo', '-'],
                     capture_output=True, check=True).stdout
frames = np.frombuffer(raw, np.uint8).reshape(-1, H, W)
scale = 1080.0 / W
res = []
prev = None
for f in range(len(frames)):
    L = looks.get(f)
    if L is None or f == 0:
        prev = frames[f]; continue
    P = looks.get(f - 1)
    if P is None or P['shot'] != L['shot']:        # the pair crosses a cut: no flow to measure
        prev = frames[f]; continue
    flow = cv2.calcOpticalFlowFarneback(prev, frames[f], None, 0.5, 5, 25, 4, 7, 1.5, 0)
    mag = np.hypot(flow[..., 0], flow[..., 1]).ravel() * scale
    v = float(np.percentile(mag, 99)); v50 = float(np.percentile(mag, 90))
    K, sh = L['K'], L['shutter']
    gap = v * sh / K if K > 1 else 0.0
    gx = cv2.Sobel(frames[f], cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(frames[f], cv2.CV_32F, 0, 1, ksize=3)
    edge = np.hypot(gx, gy).ravel() > 60
    score = 100.0 * float(np.mean(edge & (mag * sh / K > a.thr))) if K > 1 else 0.0
    res.append((f, L['shot'], L['lt'], K, sh, L['fill'], v, v50, gap, score))
    prev = frames[f]

bad = [r for r in res if r[9] > a.min]
print(f'{len(res)} frames measured, {len(bad)} with more than {a.min:.1f}% of the frame in stepped blur (gap > {a.thr:.0f} px)')
print('frame  shot        lt     K  shutter fill  v99(px/f) v90   gap99  score%')
for r in sorted(res, key=lambda r: -r[9])[:a.top]:
    mark = ' *' if r[9] > a.min else ''
    print(f'{r[0]:5d}  {r[1]:10s} {r[2]:5.2f}  {r[3]:2d}  {r[4]:5.2f}  {r[5]:4.1f}  {r[6]:8.0f} {r[7]:5.0f}  {r[8]:6.1f}  {r[9]:6.2f}{mark}')
by = {}
for r in bad: by.setdefault(r[1], []).append(r)
print('\nshots with flagged frames:')
for s, rs in by.items():
    print(f'  {s:10s} {len(rs):3d} frames  worst score {max(x[9] for x in rs):5.2f}%  worst gap {max(x[8] for x in rs):5.1f} px  (frames {rs[0][0]}-{rs[-1][0]}, t {rs[0][0]/30:.2f}-{rs[-1][0]/30:.2f}s)')
if a.sheet:
    pick = [r[0] for r in sorted(res, key=lambda r: -r[9])[:12]]
    pick.sort()
    ims = []
    for f in pick:
        im = subprocess.run(['ffmpeg', '-v', 'error', '-i', a.film, '-vf', f'select=eq(n\\,{f}),scale=360:640', '-vframes', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'],
                            capture_output=True, check=True).stdout
        img = cv2.imdecode(np.frombuffer(im, np.uint8), cv2.IMREAD_COLOR)
        cv2.putText(img, f'f{f} {looks[f]["shot"]}', (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        ims.append(img)
    rows = [np.hstack(ims[i:i + 6]) for i in range(0, len(ims), 6)]
    rows = [np.hstack([r, np.zeros((640, 360 * 6 - r.shape[1], 3), np.uint8)]) if r.shape[1] < 360 * 6 else r for r in rows]
    cv2.imwrite(a.sheet, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print('sheet ->', a.sheet)
