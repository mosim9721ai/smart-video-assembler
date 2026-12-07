"""Compile lines + word timings + episode direction into a frame-accurate timeline pickle.

Usage (from kw/): python -m src.compile fork
"""
import importlib, json, math, pickle, re, sys
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
FPS = 60
TAIL = 1.2          # seconds of picture after the last line ends


def norm(w):
    return re.sub(r"[^\w'\-]", "", w).lower()


class Ctx:
    def __init__(self, ep_id):
        self.ep_id = ep_id
        sys.path.insert(0, str(ROOT))
        self.ep = importlib.import_module(f"episode.{ep_id}_lines")
        self.cues = {c["id"]: c for c in json.loads((ROOT / f"audio/cues_{ep_id}.json").read_text())["cues"]}
        self.words = {}
        for lid in self.cues:
            d = json.loads((ROOT / f"audio/lines/{self.ep_id}_{lid}.words.json").read_text())
            self.words[lid] = d["words"]

    def resolve(self, at, line):
        """Absolute time for an 'at' spec relative to line."""
        base = self.cues[line]["start"]
        if isinstance(at, str) and at.startswith("abs:"):
            return float(at[4:])
        if isinstance(at, (int, float)):
            return base + float(at)
        s = str(at).strip()
        off = 0.0
        while not re.match(r"^-?\d+(\.\d+)?$", s):
            m = re.match(r"^(.*?[^+\-eE\d.].*?|.*?[A-Za-z].*?)([+-]\d+(?:\.\d+)?)$", s)
            if not m:
                break
            s, off = m.group(1), off + float(m.group(2))
        if re.match(r"^-?\d+(\.\d+)?$", s):
            return base + float(s) + off
        ln = line
        if ":" in s:
            ln, s = s.split(":", 1)
            base = self.cues[ln]["start"]
        if s == "end":
            return self.cues[ln]["end"] + off
        if s == "start":
            return self.cues[ln]["start"] + off
        use_end = s.endswith(".end")
        if use_end:
            s = s[:-4]
        nth = 1
        if "#" in s:
            s, n = s.split("#"); nth = int(n)
        k = 0
        for w in self.words[ln]:
            if norm(w["w"]) == norm(s):
                k += 1
                if k == nth:
                    return self.cues[ln]["start"] + (w["e"] if use_end else w["s"]) + off
        raise KeyError(f"word '{s}' (#{nth}) not in line {ln}: {[w['w'] for w in self.words[ln]]}")


def envelope(ep_id, lid):
    a, sr = sf.read(ROOT / f"audio/lines/{ep_id}_{lid}.wav")
    hop = sr // FPS
    n = len(a) // hop + 1
    a = np.pad(a, (0, n * hop - len(a) + hop))
    win = int(0.03 * sr)
    e = np.array([np.sqrt(np.mean(a[max(0, i * hop - win // 2): i * hop + win // 2] ** 2) + 1e-12) for i in range(n)])
    e = e / (np.percentile(e, 95) + 1e-9)
    e = np.clip((e - 0.10) / 0.85, 0, 1) ** 0.8
    # light smoothing
    k = np.array([0.25, 0.5, 0.25])
    e = np.convolve(e, k, mode="same")
    return e.astype(np.float32)


def caption_chunks(ctx, max_words=3, max_chars=15):
    aliases = getattr(ctx.ep, "CAPTION_ALIASES", [])
    keys = getattr(ctx.ep, "KEYWORDS", set())
    out = []
    for lid, spk, text, pause in ctx.ep.LINES:
        cue = ctx.cues[lid]
        ws = ctx.words[lid]
        toks = []
        i = 0
        while i < len(ws):
            hit = None
            for seq, disp in aliases:
                n = len(seq)
                if [norm(w["w"]) for w in ws[i:i + n]] == [x.lower() for x in seq]:
                    trail = re.sub(r"[\w'\-]", "", ws[i + n - 1]["w"])
                    hit = (n, disp + trail); break
            if hit:
                n, disp = hit
                toks.append(dict(w=disp, s=cue["start"] + ws[i]["s"], e=cue["start"] + ws[i + n - 1]["e"]))
                i += n
            else:
                toks.append(dict(w=ws[i]["w"], s=cue["start"] + ws[i]["s"], e=cue["start"] + ws[i]["e"]))
                i += 1
        for t in toks:
            t["key"] = norm(t["w"]) in keys
            t["w"] = t["w"].replace("…", "…")
        # chunk: <=3 words, <=17 chars, break after punctuation
        chunk = []
        chunks = []
        for t in toks:
            chunk.append(t)
            txt = " ".join(x["w"] for x in chunk)
            brk = r"[.!?…;:]$" if max_words > 3 else r"[.,!?…;:]$"
            if len(chunk) >= max_words or len(txt) >= max_chars or re.search(brk, t["w"]):
                chunks.append(chunk); chunk = []
        if chunk:
            chunks.append(chunk)
        for ci, ch in enumerate(chunks):
            t0 = ch[0]["s"] - 0.04
            t1 = chunks[ci + 1][0]["s"] - 0.04 if ci + 1 < len(chunks) else cue["end"] + min(0.25, pause)
            out.append(dict(line=lid, speaker=spk, t0=t0, t1=t1, words=ch))
    return out


def build(ep_id):
    ctx = Ctx(ep_id)
    tl_mod = importlib.import_module(f"episode.{ep_id}_timeline")
    sfx_mod = importlib.import_module(f"src.sfx_{ep_id}")
    total = max(c["end"] for c in ctx.cues.values()) + TAIL
    events = []
    for blk in tl_mod.TIMELINE:
        line = blk["line"]
        for c in blk["cmds"]:
            e = dict(c)
            e["t"] = ctx.resolve(c.get("at", 0.0), line)
            e["line"] = line
            events.append(e)
    events.sort(key=lambda e: (e["t"], 0 if e["kind"] == "scene" else 1))
    # ---- shots
    scenes = [e for e in events if e["kind"] == "scene"]
    if not scenes or scenes[0]["t"] > 1e-6:
        raise ValueError("first Scene must be at t=0 (frame 0 needs a strong image)")
    shots = []
    for i, s in enumerate(scenes):
        t0 = max(0.0, s["t"])
        t1 = scenes[i + 1]["t"] if i + 1 < len(scenes) else total
        shots.append(dict(i=i, kind=s["scene"], params=s["params"], t0=t0, t1=t1, trans=s["trans"],
                          tdur=s["tdur"] if s["tdur"] is not None else dict(cut=0, whip=0.32, flash=0.25, zoom=0.6,
                                                                            fade=0.45, none=0).get(s["trans"], 0),
                          cams=[], actors={}, props=[]))

    def shot_at(t):
        for sh in reversed(shots):
            if t >= sh["t0"] - 1e-6:
                return sh
        return shots[0]

    hud, sfx, shakes, fxs, music, punches = [], [], [], [], [], []
    for e in events:
        k, t = e["kind"], e["t"]
        if k == "scene":
            continue
        if k == "cam":
            shot_at(t)["cams"].append(dict(t=t, x=e["x"], y=e["y"], z=e["z"], dur=e["dur"] or 0.0,
                                           ease=e["ease"], rot=e["rot"]))
        elif k == "actor":
            sh = shot_at(t)
            a = dict(name=e["name"], ball=e["ball"], x=e["x"], y=e["y"], size=e["size"], hat=e["hat"],
                     facing=e["facing"], layer=e["layer"], voice=e["voice"], expr=e["expr"], pose=e["pose"],
                     hold=e["hold"], t_spawn=t, enter=e["enter"], **e["extra"])
            sh["actors"][e["name"]] = dict(a=a, ev=[])
        elif k == "do":
            sh = shot_at(t)
            if e["name"] not in sh["actors"]:
                raise KeyError(f"Do on unknown actor '{e['name']}' in shot {sh['i']} ({sh['kind']}) at line {e['line']}")
            sh["actors"][e["name"]]["ev"].append(dict(t=t, action=e["action"], dur=e["dur"], **e["args"]))
        elif k == "prop":
            d = e["dur"]
            pr = dict(kind=e["prop"], t0=t, p=e["p"], line=e["line"])
            if e["cam"]:
                sh = shot_at(t)
                pr["t1"] = t + d if d else sh["t1"]
                sh["props"].append(pr)
            else:
                pr["t1"] = t + (d if d else 2.2)
                hud.append(pr)
            pr["instant"] = t <= 1e-6
        elif k == "sfx":
            sfx.append(dict(t=t, name=e["name"], gain=e["gain"], dur=e.get("dur")))
        elif k == "shake":
            shakes.append(dict(t=t, dur=e["dur"], amp=e["amp"]))
        elif k == "fx":
            fxs.append(dict(t=t, dur=e["dur"], fx=e["fx"], p=e["p"]))
        elif k == "music":
            music.append(dict(t=t, style=e["style"], gain=e["gain"]))
        elif k == "punch":
            punches.append(dict(t=t, amt=e["amt"]))
    # ---- automatic SFX for graphics + fast camera moves
    auto = {"stamp": "stamp", "burst": "pop", "chip": "pop_soft", "counter": "counter", "poll": "ding",
            "nameplate": "pop_soft", "title": "impact", "focus": "whoosh_small", "versus": "impact",
            "slam": "slam", "impact": "boom", "confetti": "tada", "vs": "vs_hit", "callout": "swoosh_up",
            "phone": "phone_ring", "bigcount": "counter", "emoji": "pop", "typetext": "type", "wipe_bar": "whoosh",
            "rays": "none"}
    auto.update(getattr(tl_mod, "AUTO_SFX", {}))
    # camera punches on hits (unless disabled per prop)
    hit_punch = {"slam": 0.05, "stamp": 0.045, "impact": 0.06, "vs": 0.04, "title": 0.03, "bigcount": 0.035}
    if getattr(tl_mod, "AUTO_PUNCH", False):
        for pr in hud:
            amt = pr["p"].get("punch", hit_punch.get(pr["kind"], 0))
            if amt and not pr["instant"]:
                punches.append(dict(t=pr["t0"] + (0.1 if pr["kind"] in ("slam", "stamp") else 0.0), amt=amt))
    for pr in hud + [p for sh in shots for p in sh["props"]]:
        snd = pr["p"].get("sfx", auto.get(pr["kind"]))
        if snd and snd != "none" and not pr["instant"]:
            sfx.append(dict(t=pr["t0"], name=snd, gain=pr["p"].get("sfx_gain", 0.8), dur=pr["t1"] - pr["t0"],
                            auto=True))
    trans_sfx = {"whip": ("whoosh", -0.12), "zoom": ("whoosh_long", -0.3), "zoompunch": ("punch_whoosh", -0.05),
                 "iris": ("swoosh_up", 0.0), "stripes": ("whoosh", -0.05), "glitch": ("glitch", 0.0),
                 "flash": ("impact", 0.0)}
    for sh in shots:
        if sh["trans"] in trans_sfx and sh["i"] > 0 and sh["params"].get("trans_sfx", True):
            nm, off = trans_sfx[sh["trans"]]
            sfx.append(dict(t=sh["t0"] + off, name=nm, gain=0.85, auto=True))
        for c in sh["cams"]:
            if 0 < c["dur"] <= 0.45 and c["t"] > sh["t0"] + 0.05:
                sfx.append(dict(t=c["t"], name="whoosh_small", gain=0.7, auto=True))
    # dedupe: same sound within 0.15 s -> keep the first (no doubled stamps/clocks)
    sfx.sort(key=lambda s: s["t"])
    ded = []
    for s in sfx:
        if any(d["name"] == s["name"] and abs(d["t"] - s["t"]) < 0.15 for d in ded[-8:]):
            continue
        ded.append(s)
    sfx = [s for s in ded if s["t"] < total]
    missing = sorted({s["name"] for s in sfx} - set(sfx_mod.SFX))
    if missing:
        raise KeyError(f"unmapped SFX names (would be silent): {missing}")
    # ---- speakers / captions / envelopes
    mw, mc = getattr(tl_mod, "CAPTION_CHUNK", (3, 15))
    caps = caption_chunks(ctx, mw, mc)
    speakers = []
    for lid, spk, text, pause in ctx.ep.LINES:
        if spk != "N":
            name, role = ctx.ep.SPEAKERS[spk]
            cue = ctx.cues[lid]
            speakers.append(dict(line=lid, speaker=spk, name=name, role=role, t0=cue["start"] - 0.08, t1=cue["end"] + 0.12))
    env = {lid: envelope(ep_id, lid) for lid in ctx.cues}
    # lines spoken through an on-screen speech bubble are not captioned twice
    bubble_lines = set()
    for sh in shots:
        voices = {ent["a"].get("voice") for ent in sh["actors"].values() if ent["a"].get("bubble")}
        for lid, spk, text, pause in ctx.ep.LINES:
            cue = ctx.cues[lid]
            if spk in voices and sh["t0"] - 0.25 <= cue["start"] < sh["t1"]:
                bubble_lines.add(lid)
    speaker_names = {k: v[0] for k, v in getattr(ctx.ep, "SPEAKERS", {}).items()}
    tl = dict(bpm=getattr(tl_mod, "BPM", None), beat0=getattr(tl_mod, "BEAT0", 0.0),
              caption_style=getattr(tl_mod, "CAPTION_STYLE", "classic"), handheld=getattr(tl_mod, "HANDHELD", 0.0),
              punches=sorted(punches, key=lambda p: p["t"]),
              id=ep_id, fps=FPS, total=total, nframes=int(math.ceil(total * FPS)), shots=shots, hud=hud,
              sfx=sfx, shakes=shakes, fx=fxs, music=music, captions=caps, speakers=speakers,
              cues=list(ctx.cues.values()), env=env, words=ctx.words, bubble_lines=bubble_lines,
              speaker_names=speaker_names, caption_size=getattr(tl_mod, "CAPTION_SIZE", 78),
              caption_accent=tuple(w.upper() for w in getattr(tl_mod, "CAPTION_ACCENT", ())),
              lines={l[0]: dict(speaker=l[1], text=l[2]) for l in ctx.ep.LINES})
    out = ROOT / f"build/{ep_id}_timeline.pkl"
    out.parent.mkdir(parents=True, exist_ok=True)
    pickle.dump(tl, open(out, "wb"))
    print(f"timeline: {len(shots)} shots, {len(hud)} hud props, {sum(len(s['props']) for s in shots)} cam props, "
          f"{sum(len(s['actors']) for s in shots)} actor instances, {len(sfx)} sfx, {len(caps)} caption chunks, "
          f"{tl['nframes']} frames ({total:.2f}s)")
    return tl


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "fork")
