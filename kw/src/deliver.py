"""Deliverables: SRT (word timings, speaker names), cover PNG, final encode, spot checks.

python -m src.deliver fork srt|cover|encode|check|all
"""
import importlib, json, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from .stage import Stage, load_timeline
from .draw import ROOT

COVER_T = 2.6


def ts(t):
    t = max(0.0, t)
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)) % 1000:03d}"


def build_srt(ep_id):
    sys.path.insert(0, str(ROOT))
    ep = importlib.import_module(f"episode.{ep_id}_lines")
    tl = load_timeline(ep_id)
    # caption tokens already carry alias merging (1940, 746, Reykjavík...)
    by_line = {}
    for ch in tl["captions"]:
        by_line.setdefault(ch["line"], []).extend(ch["words"])
    out, k = [], 1
    for lid, spk, text, pause in ep.LINES:
        toks = by_line[lid]
        prefix = f"[{ep.SPEAKERS[spk][0]}] " if spk != "N" else ""
        # clauses at punctuation, packed into cues of <= 42 characters (long clauses split near the middle)
        clauses, cur = [], []
        for w in toks:
            cur.append(w)
            if re.search(r"[.,!?…;:]$", w["w"]):
                clauses.append(cur); cur = []
        if cur:
            clauses.append(cur)
        L = lambda g: len(" ".join(x["w"] for x in g))
        pieces = []
        for cl in clauses:
            while L(cl) > 42:
                best = min(range(1, len(cl)), key=lambda i: abs(L(cl[:i]) - L(cl) / 2))
                pieces.append(cl[:best]); cl = cl[best:]
            pieces.append(cl)
        groups = []
        for pc in pieces:
            if groups and L(groups[-1]) + 1 + L(pc) <= 42:
                groups[-1] = groups[-1] + pc
            else:
                groups.append(list(pc))
        for gi, g in enumerate(groups):
            t0 = g[0]["s"]
            t1 = groups[gi + 1][0]["s"] - 0.02 if gi + 1 < len(groups) else g[-1]["e"] + 0.25
            txt = " ".join(w["w"] for w in g)
            out.append(f"{k}\n{ts(t0)} --> {ts(t1)}\n{prefix if gi == 0 else ''}{txt}\n")
            k += 1
    p = ROOT / "out" / f"{ep.TITLE}_English.srt"
    p.write_text("\n".join(out), encoding="utf-8")
    print("wrote", p, f"({k - 1} cues)")
    return p


def cover(ep_id):
    ep = importlib.import_module(f"episode.{ep_id}_lines")
    tl = load_timeline(ep_id)
    tl["captions"], tl["speakers"] = [], []          # clean cover: no caption words
    st = Stage(tl, 2.0)
    p = ROOT / "out" / f"{ep.TITLE}_cover.png"
    tmod = importlib.import_module(f"episode.{ep_id}_timeline")
    st.save_png(getattr(tmod, "COVER_T", COVER_T), p)
    print("wrote", p)
    return p


def encode(ep_id):
    ep = importlib.import_module(f"episode.{ep_id}_lines")
    v = ROOT / f"build/{ep_id}_4k/video.mp4"
    a = ROOT / f"out/mix_{ep_id}.m4a"
    o = ROOT / "out" / f"{ep.TITLE}_4K60.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-stats", "-i", str(v), "-i", str(a), "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-profile:v", "high",
           "-level", "5.2", "-c:a", "copy", "-shortest", "-movflags", "+faststart", str(o)]
    subprocess.run(cmd, check=True)
    print("wrote", o)
    return o


def check(ep_id):
    ep = importlib.import_module(f"episode.{ep_id}_lines")
    o = ROOT / "out" / f"{ep.TITLE}_4K60.mp4"
    pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size,bit_rate:stream=codec_name,width,height,r_frame_rate,profile,level,sample_rate,channels",
                         "-of", "json", str(o)], capture_output=True, text=True).stdout
    info = json.loads(pr)
    print(json.dumps(info, indent=1))
    lo = subprocess.run(["ffmpeg", "-nostats", "-i", str(o), "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    summ = lo[lo.rfind("Summary:"):]
    print(summ)
    dur = float(info["format"]["duration"])
    qa = ROOT / "build/qa"
    qa.mkdir(parents=True, exist_ok=True)
    times = [0.0] + [round(dur * k / 10, 2) for k in range(1, 10)] + [round(dur - 0.3, 2)]
    ims = []
    for t in times:
        f = qa / f"final_{t:07.2f}.png"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(t), "-i", str(o), "-frames:v", "1",
                        "-vf", "scale=432:768", str(f)], check=True)
        ims.append((t, Image.open(f).convert("RGB")))
    w, h = ims[0][1].size
    font = ImageFont.truetype(str(ROOT / "fonts/Montserrat-800.ttf"), 30)
    for si in range(0, len(ims), 6):
        chunk = ims[si:si + 6]
        sheet = Image.new("RGB", (w * 6 + 70, h + 20), (25, 25, 25))
        for k, (t, im) in enumerate(chunk):
            x = 10 + k * (w + 10)
            sheet.paste(im, (x, 10))
            ImageDraw.Draw(sheet).text((x + 8, 14), f"{t:.1f}s", fill=(255, 255, 0), font=font)
        sheet.save(qa / f"final_sheet_{si // 6}.png")
    for f in qa.glob("final_0*.png"):
        f.unlink()
    print("spot-check sheets in", qa)


if __name__ == "__main__":
    ep_id, what = sys.argv[1], sys.argv[2]
    sys.path.insert(0, str(ROOT))
    if what in ("srt", "all"):
        build_srt(ep_id)
    if what in ("cover", "all"):
        cover(ep_id)
    if what in ("encode", "all"):
        encode(ep_id)
    if what in ("check", "all"):
        check(ep_id)
