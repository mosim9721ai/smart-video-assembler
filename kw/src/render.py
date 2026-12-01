"""Render a frame range of the episode at 2160x3840 and write raw BGRA frames to stdout.

python -m src.render fork <first_frame> <last_frame_exclusive> [scale]
"""
import sys, time
from .stage import Stage, load_timeline


def main():
    ep, f0, f1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    scale = float(sys.argv[4]) if len(sys.argv) > 4 else 2.0
    tl = load_timeline(ep)
    st = Stage(tl, scale)
    out = sys.stdout.buffer
    t0 = time.time()
    for f in range(f0, min(f1, tl["nframes"])):
        out.write(st.frame_bytes(f / tl["fps"]))
        if (f - f0) % 300 == 0:
            el = time.time() - t0
            print(f"[{f0}-{f1}] frame {f} ({(f - f0) / max(el, 1e-6):.2f} fps)", file=sys.stderr, flush=True)
    out.flush()


if __name__ == "__main__":
    main()
