// A YouTube Short (1080x1920) on how Smart Video Assembler works. Every time comes from the narration:
// at(key, i) is when bracket i of line `key` is spoken, word(key, w) when a given word starts.
import React from 'react';
import {Arrow, Box, C, Formula, Pointer, Section, TL, Text, alpha, at, bump, done, line, ramp, starts, useTime} from './kit';

const W = TL.width;
const MID = W / 2;

/** When the n-th occurrence of a word (as written, punctuation ignored) starts in a line. */
const word = (key: string, w: string, n = 0): number => {
  const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9']/g, '');
  const hits = line(key).words.filter(x => norm(x.w) === norm(w));
  if (!hits[n]) throw new Error(`no word "${w}" (#${n}) in line ${key}`);
  return hits[n].start;
};

/** Opacity of an element shown from a, faded at out, dropped to 35% at dim. */
const useShow = (a: number, out?: number, dim?: number, dur = 0.4) => {
  const now = useTime();
  const o = Math.min(ramp(now, a, dur), out === undefined ? 1 : 1 - ramp(now, out, 0.35));
  const d = dim === undefined ? 1 : 1 - 0.65 * ramp(now, dim, 0.4);
  return {now, o: o * d, pop: ramp(now, a, 0.5), visible: o > 0.001};
};

// ---------- small pictures ----------
const TONES = [C.blue, C.good, C.bad, C.accent, C.blue];

/** A picture: a little landscape in a rounded frame, with its number in a gold badge. */
const Tile: React.FC<{x: number; y: number; w?: number; h?: number; n: number; at: number; out?: number; dim?: number;
  hot?: number[]; ghost?: boolean; label?: string}> = ({x, y, w = 190, h = 160, n, at: a, out, dim, hot = [], ghost, label}) => {
  const {now, o, pop, visible} = useShow(a, out, dim);
  if (!visible) return null;
  const tone = TONES[(n - 1) % TONES.length];
  const glow = Math.max(0, ...hot.map(t => bump(now, t)));
  const r = Math.min(w, h);
  return (
    <div data-box={label ?? `image ${n}${ghost ? ' (held)' : ''}`} style={{position: 'absolute', left: x - w / 2, top: y - h / 2,
      width: w, height: h, opacity: o * (ghost ? 0.6 : 1), transform: `scale(${(0.9 + 0.1 * pop) * (1 + 0.06 * glow)})`}}>
      <svg width={w} height={h} style={{overflow: 'visible'}}>
        <rect x={2} y={2} width={w - 4} height={h - 4} rx={16} fill={alpha(tone, 0.16)}
          stroke={glow > 0.05 ? C.accent : ghost ? C.accent : C.line} strokeWidth={glow > 0.05 ? 6 : 3}
          strokeDasharray={ghost ? '12 9' : undefined}/>
        <circle cx={w * 0.72} cy={h * 0.32} r={r * 0.11} fill={tone}/>
        <polygon points={`${w * 0.06},${h - 8} ${w * 0.36},${h * 0.42} ${w * 0.58},${h - 8}`} fill={alpha(tone, 0.85)}/>
        <polygon points={`${w * 0.38},${h - 8} ${w * 0.64},${h * 0.55} ${w * 0.94},${h - 8}`} fill={alpha(tone, 0.55)}/>
        <circle cx={30} cy={30} r={22} fill={C.accent}/>
        <text x={30} y={41} textAnchor="middle" fontSize={30} fontWeight={700} fill={C.on_accent} fontFamily={C.font}>{n}</text>
      </svg>
    </div>
  );
};

/** An audio waveform, alive while it is on screen. */
const Wave: React.FC<{w: number; h: number; bars?: number; color?: string}> = ({w, h, bars = 34, color = C.accent}) => {
  const now = useTime();
  const bw = w / bars;
  return (
    <svg width={w} height={h}>
      {Array.from({length: bars}, (_, i) => {
        const env = 0.35 + 0.65 * Math.abs(Math.sin(i * 0.37 + 0.6));
        const v = 0.25 + 0.75 * env * Math.abs(Math.sin(i * 1.7 + now * 7));
        const bh = Math.max(6, v * h);
        return <rect key={i} x={i * bw + bw * 0.2} y={(h - bh) / 2} width={bw * 0.6} height={bh} rx={bw * 0.3} fill={color}/>;
      })}
    </svg>
  );
};

/** A check mark in a green circle, drawn in at t. */
const Check: React.FC<{x: number; y: number; at: number; r?: number}> = ({x, y, at: a, r = 34}) => {
  const now = useTime();
  const p = ramp(now, a, 0.45);
  if (p <= 0) return null;
  return (
    <svg style={{position: 'absolute', left: x - r, top: y - r}} width={2 * r} height={2 * r}>
      <circle cx={r} cy={r} r={r - 3} fill="none" stroke={C.good} strokeWidth={5} opacity={p}/>
      <path d={`M ${r * 0.55} ${r * 1.02} L ${r * 0.88} ${r * 1.35} L ${r * 1.48} ${r * 0.7}`} fill="none" stroke={C.good}
        strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray="1" strokeDashoffset={1 - p}/>
    </svg>
  );
};

/** A red cross over a spot, drawn in at t. */
const Cross: React.FC<{x: number; y: number; at: number; s?: number}> = ({x, y, at: a, s = 70}) => {
  const now = useTime();
  const p = ramp(now, a, 0.35), q = ramp(now, a + 0.2, 0.35);
  if (p <= 0) return null;
  return (
    <svg style={{position: 'absolute', left: x - s / 2, top: y - s / 2}} width={s} height={s}>
      <line x1={6} y1={6} x2={6 + (s - 12) * p} y2={6 + (s - 12) * p} stroke={C.bad} strokeWidth={9} strokeLinecap="round"/>
      <line x1={s - 6} y1={6} x2={s - 6 - (s - 12) * q} y2={6 + (s - 12) * q} stroke={C.bad} strokeWidth={9} strokeLinecap="round"/>
    </svg>
  );
};

/** A phone outline; children are drawn on its screen (coordinates inside the screen). */
const Phone: React.FC<{x: number; y: number; w: number; h: number; at: number; out?: number; hot?: number[];
  children?: React.ReactNode}> = ({x, y, w, h, at: a, out, hot = [], children}) => {
  const {now, o, pop, visible} = useShow(a, out);
  if (!visible) return null;
  const glow = Math.max(0, ...hot.map(t => bump(now, t)));
  return (
    <div data-box="phone" style={{position: 'absolute', left: x - w / 2, top: y - h / 2, width: w, height: h, opacity: o,
      transform: `scale(${(0.9 + 0.1 * pop) * (1 + 0.04 * glow)})`, borderRadius: 48, boxSizing: 'border-box',
      border: `6px solid ${glow > 0.05 ? C.accent : C.fg}`, background: C.panel, overflow: 'hidden',
      boxShadow: glow > 0.05 ? `0 0 ${40 * glow}px ${C.accent}88` : undefined}}>
      <div style={{position: 'absolute', left: w / 2 - 50, top: 14, width: 100, height: 16, borderRadius: 8, background: C.line,
        opacity: 0.8}}/>
      {children}
    </div>
  );
};

/** Inside a phone: pictures playing one after another, with a progress bar. */
const Playing: React.FC<{w: number; h: number; from: number; every?: number}> = ({w, h, from, every = 0.7}) => {
  const now = useTime();
  if (now < from) return null;
  const n = (Math.floor((now - from) / every) % 3) + 1;
  const prog = ((now - from) % (3 * every)) / (3 * every);
  return <>
    <div style={{position: 'absolute', left: 0, top: 50, width: w}}>
      <PlainTile w={w - 12} h={h - 130} n={n}/>
    </div>
    <div style={{position: 'absolute', left: 24, right: 24, bottom: 40, height: 10, borderRadius: 5, background: alpha(C.fg, 0.25)}}>
      <div style={{width: `${prog * 100}%`, height: '100%', borderRadius: 5, background: C.accent}}/>
    </div>
  </>;
};
const PlainTile: React.FC<{w: number; h: number; n: number}> = ({w, h, n}) => {
  const tone = TONES[(n - 1) % TONES.length];
  return (
    <svg width={w} height={h} style={{marginLeft: 6}}>
      <rect x={0} y={0} width={w} height={h} rx={10} fill={alpha(tone, 0.18)}/>
      <circle cx={w * 0.7} cy={h * 0.28} r={Math.min(w, h) * 0.12} fill={tone}/>
      <polygon points={`0,${h} ${w * 0.35},${h * 0.45} ${w * 0.62},${h}`} fill={alpha(tone, 0.85)}/>
      <polygon points={`${w * 0.38},${h} ${w * 0.68},${h * 0.58} ${w},${h}`} fill={alpha(tone, 0.55)}/>
      <circle cx={36} cy={36} r={24} fill={C.accent}/>
      <text x={36} y={47} textAnchor="middle" fontSize={30} fontWeight={700} fill={C.on_accent} fontFamily={C.font}>{n}</text>
    </svg>
  );
};

// ---------- 0 · the hook ----------
const Hook: React.FC = () => {
  const tap = at('h1', 3), vid = at('h1', 4);
  const now = useTime();
  const ripple = (k: number) => {
    const p = ramp(now, tap + 0.25 + k * 0.25, 0.8);
    return p > 0 && p < 1 ? <div key={k} style={{position: 'absolute', left: MID - 300 - 120 * p, top: 760 - 75 - 120 * p,
      width: 600 + 240 * p, height: 150 + 240 * p, borderRadius: 999, border: `4px solid ${C.accent}`, opacity: 1 - p}}/> : null;
  };
  const btn = useShow(tap, vid - 0.15);
  return <>
    <Box x={MID} y={440} w={880} h={230} title="Audio" size={44} at={at('h1', 0)} out={tap - 0.2}>
      <div style={{marginTop: 14}}><Wave w={700} h={80}/></div>
    </Box>
    <Box x={MID} y={730} w={880} h={230} title="Subtitles" size={44} at={at('h1', 1)} out={tap - 0.2}>
      <div style={{marginTop: 12, fontFamily: C.mono, fontSize: 30, color: C.dim, lineHeight: 1.35}}>
        00:00:01,200 --&gt; 00:00:03,600<br/>Hello, and welcome!
      </div>
    </Box>
    <Tile x={MID - 220} y={1040} n={1} w={200} h={170} at={at('h1', 2)} out={tap - 0.2}/>
    <Tile x={MID} y={1040} n={2} w={200} h={170} at={at('h1', 2) + 0.15} out={tap - 0.2}/>
    <Tile x={MID + 220} y={1040} n={3} w={200} h={170} at={at('h1', 2) + 0.3} out={tap - 0.2}/>
    {btn.visible && <>
      {[0, 1, 2].map(ripple)}
      <div data-box="generate button" style={{position: 'absolute', left: MID - 300, top: 760 - 75, width: 600, height: 150,
        borderRadius: 999, background: C.accent, color: C.on_accent, fontSize: 60, fontWeight: 700, display: 'flex',
        alignItems: 'center', justifyContent: 'center', opacity: btn.o,
        transform: `scale(${(0.85 + 0.15 * btn.pop) * (1 - 0.08 * bump(now, tap + 0.2, 0.3))})`}}>GENERATE</div>
    </>}
    <Phone x={MID} y={770} w={430} h={760} at={vid} hot={[vid + 0.6]}>
      <Playing w={418} h={748} from={vid + 0.2}/>
    </Phone>
  </>;
};

// ---------- 1 · three uploads ----------
const Upload: React.FC<{y: number; at: number; icon: React.ReactNode; name: string; kind: string}> = ({y, at: a, icon, name, kind}) => {
  const {now, o, pop, visible} = useShow(a);
  if (!visible) return null;
  const prog = ramp(now, a + 0.2, 0.9);
  return <>
    <div data-box={name} style={{position: 'absolute', left: MID - 440, top: y - 90, width: 880, height: 180, opacity: o,
      transform: `translateX(${(1 - pop) * 40}px)`, border: `3px solid ${C.line}`, borderRadius: 18, background: C.panel,
      boxSizing: 'border-box'}}>
      <div style={{position: 'absolute', left: 22, top: 22, width: 132, height: 132, borderRadius: 14,
        border: `2px solid ${alpha(C.line, 0.5)}`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{icon}</div>
      <div style={{position: 'absolute', left: 184, top: 26, fontFamily: C.mono, fontSize: 44}}>{name}</div>
      <div style={{position: 'absolute', left: 184, top: 88, fontSize: 32, color: C.dim}}>{kind}</div>
      <div style={{position: 'absolute', left: 184, top: 140, width: 520, height: 10, borderRadius: 5, background: alpha(C.fg, 0.2)}}>
        <div style={{width: `${prog * 100}%`, height: '100%', borderRadius: 5, background: C.accent}}/>
      </div>
    </div>
    <Check x={MID + 360} y={y} at={a + 1.05}/>
  </>;
};

const Uploads: React.FC = () => {
  const now = useTime();
  const t = at('u1', 0);
  return <>
    <Text x={MID} y={350} size={70} weight={700} at={t}>Smart Video Assembler</Text>
    <div style={{position: 'absolute', left: MID - 380, top: 410, width: 760 * ramp(now, t + 0.3, 0.7), height: 8,
      borderRadius: 4, background: C.accent}}/>
    <Upload y={600} at={at('u1', 1)} name="voice.mp3" kind="your voice track" icon={<Wave w={110} h={80} bars={9}/>}/>
    <Upload y={830} at={at('u1', 2)} name="captions.srt" kind="the subtitles, with times"
      icon={<div style={{fontFamily: C.mono, fontSize: 38, fontWeight: 700, color: C.ink}}>SRT</div>}/>
    <Upload y={1060} at={at('u1', 3)} name="images.zip" kind="1.jpg, 2.jpg, 3.jpg …" icon={
      <svg width={110} height={100}>
        {[0, 1, 2].map(i => <rect key={i} x={8 + i * 16} y={8 + i * 14} width={70} height={56} rx={8}
          fill={alpha(TONES[i], 0.6)} stroke={C.line} strokeWidth={2}/>)}
      </svg>}/>
  </>;
};

// ---------- 2 · the sync rule ----------
const Rule: React.FC = () => {
  const swap = starts('s2') - 0.3;
  const row = (i: number) => 610 + i * 230;
  const cue = (i: number, a: number, dim?: number) =>
    <Box key={`c${i}`} x={280} y={row(i)} w={420} h={180} title={`Subtitle ${i + 1}`} size={48} at={a} out={swap} dim={dim}
      sub={['00:01.2 → 00:03.6', '00:03.6 → 00:05.1', '00:05.1 → 00:07.0'][i]} hot={dim ? [] : [a + 0.1]}/>;
  return <>
    <Text x={MID} y={330} size={60} weight={700} at={at('s1', 0)} out={swap}>1 subtitle → 1 image</Text>
    <Text x={280} y={460} size={36} color={C.dim} at={at('s1', 0) + 0.3} out={swap}>SRT file</Text>
    <Text x={810} y={460} size={36} color={C.dim} at={at('s1', 0) + 0.3} out={swap}>images.zip</Text>
    {cue(0, at('s1', 1))}
    <Arrow from={[500, row(0)]} to={[690, row(0)]} color={C.ink} width={6} at={at('s1', 2)} out={swap}/>
    <Tile x={810} y={row(0)} n={1} at={at('s1', 2) + 0.2} out={swap} hot={[at('s1', 2) + 0.5]}/>
    {cue(1, at('s1', 3))}
    <Arrow from={[500, row(1)]} to={[690, row(1)]} color={C.ink} width={6} at={at('s1', 4)} out={swap}/>
    <Tile x={810} y={row(1)} n={2} at={at('s1', 4) + 0.2} out={swap} hot={[at('s1', 4) + 0.5]}/>
    {cue(2, done('s1', 4) + 0.1, done('s1', 4) + 0.1)}
    <Arrow from={[500, row(2)]} to={[690, row(2)]} color={alpha(C.ink, 0.4)} width={6} at={done('s1', 4) + 0.2} out={swap}/>
    <Tile x={810} y={row(2)} n={3} at={done('s1', 4) + 0.3} out={swap} dim={done('s1', 4) + 0.3}/>
  </>;
};

const Timing: React.FC = () => {
  const now = useTime();
  const a0 = at('s2', 0), a1 = at('s2', 1), a2 = at('s2', 2), a3 = at('s2', 3);
  // the timeline axis: 0 to 4 seconds
  const X0 = 110, PX = 215, Y = 1120;
  const X = (s: number) => X0 + s * PX;
  const axis = useShow(a3);
  const grow = ramp(now, a3, 0.9);
  const play = 0.6 + 3.4 * ramp(now, a3 + 0.6, 1.6);  // playhead: 0.6 s -> 4 s
  const inBlock = play >= 1.2 && play <= 3.6 && now > a3 + 0.6;
  return <>
    <Tile x={MID} y={400} n={1} w={250} h={200} at={a0} hot={[a1 + 0.2, ...(inBlock ? [now - 0.45] : [])]}/>
    <Box x={MID} y={660} w={940} h={190} at={a1} title={<span style={{fontFamily: C.mono, fontSize: 42}}>
      00:00:01,200 --&gt; 00:00:03,600</span>} sub="subtitle 1 in the SRT file" size={50} hot={[a2 + 1.6]} label="srt cue"/>
    <Pointer moves={[{at: a2, x: MID, y: 660, sweep: 740}, {at: a3, hide: true}]}/>
    <Formula x={MID} y={870} size={72} tex={'3.6 - 1.2 = 2.4\\,\\text{s}'} at={a2 + 1.2} hot={[a3 + 0.3]}/>
    {axis.visible && <div data-box="timeline" style={{position: 'absolute', left: 0, top: Y - 70, width: W, height: 170,
      opacity: axis.o}}>
      <svg width={W} height={170} style={{overflow: 'visible'}}>
        <line x1={X0} y1={110} x2={X(4)} y2={110} stroke={C.fg} strokeWidth={4}/>
        {[0, 1, 2, 3, 4].map(s => <g key={s}>
          <line x1={X(s)} y1={100} x2={X(s)} y2={120} stroke={C.fg} strokeWidth={3}/>
          <text x={X(s)} y={160} textAnchor="middle" fill={C.dim} fontSize={30} fontFamily={C.font}>{s} s</text>
        </g>)}
        <rect x={X(1.2)} y={20} width={(X(3.6) - X(1.2)) * grow} height={80} rx={10} fill={C.accent}/>
        <text x={(X(1.2) + X(3.6)) / 2} y={72} textAnchor="middle" fill={C.on_accent} fontSize={36} fontWeight={700}
          fontFamily={C.font} opacity={grow > 0.9 ? 1 : 0}>image 1 · 2.4 s</text>
        {now > a3 + 0.6 && <line x1={X(play)} y1={0} x2={X(play)} y2={125} stroke={C.pointer} strokeWidth={5}/>}
      </svg>
    </div>}
    <Text x={MID} y={1290} size={40} color={C.ink} at={a3 + 1.0}>on screen for exactly 2.4 s</Text>
  </>;
};

// ---------- 3 · never breaks ----------
const Edges: React.FC = () => {
  const a0 = at('e1', 0), a1 = at('e1', 1), a2 = at('e1', 2), a3 = at('e1', 3), a4 = at('e1', 4);
  const top = (i: number) => 140 + i * 200;
  const bot = (i: number) => 165 + i * 250;
  return <>
    <Text x={MID} y={330} size={44} weight={700} at={a0}>3 subtitles, 5 images</Text>
    {[0, 1, 2].map(i => <Box key={`t${i}`} x={top(i)} y={440} w={170} h={90} title={`S${i + 1}`} size={40} at={a0 + i * 0.1}/>)}
    {[0, 1, 2, 3, 4].map(i => <Tile key={`ti${i}`} x={top(i)} y={590} w={170} h={140} n={i + 1} at={a0 + 0.3 + i * 0.1}
      dim={i > 2 ? a1 : undefined}/>)}
    <Cross x={top(3)} y={590} at={a1 + 0.1}/>
    <Cross x={top(4)} y={590} at={a1 + 0.3}/>
    <Text x={(top(3) + top(4)) / 2} y={710} size={36} color={C.bad} at={a1 + 0.4}>skipped</Text>

    <Text x={MID} y={830} size={44} weight={700} at={a2}>4 subtitles, 2 images</Text>
    {[0, 1, 2, 3].map(i => <Box key={`b${i}`} x={bot(i)} y={940} w={200} h={90} title={`S${i + 1}`} size={40} at={a2 + i * 0.1}/>)}
    {[0, 1].map(i => <Tile key={`bi${i}`} x={bot(i)} y={1095} w={200} h={150} n={i + 1} at={a2 + 0.3 + i * 0.1}
      hot={i === 1 ? [a3] : []}/>)}
    <Tile x={bot(2)} y={1095} w={200} h={150} n={2} at={a3 + 0.3} ghost/>
    <Tile x={bot(3)} y={1095} w={200} h={150} n={2} at={a3 + 0.6} ghost/>
    <Text x={(bot(2) + bot(3)) / 2} y={1205} size={36} color={C.ink} at={a3 + 0.7}>last image held</Text>
    <Check x={MID - 230} y={1300} at={a4} r={30}/>
    <Text x={MID + 30} y={1300} size={44} color={C.good} at={a4}>video never breaks</Text>
  </>;
};

// ---------- 4 · phone stays light ----------
const Server: React.FC = () => {
  const now = useTime();
  const a0 = at('f1', 0), a1 = at('f1', 1), a2 = at('f1', 2), a3 = at('f1', 3);
  const up = word('f1', 'uploads');
  const box = useShow(a0);
  const frame = ramp(now, a1, 0.5);
  const busy = ramp(now, a1 + 0.3, 2.6);
  // the MP4 travelling down to the phone
  const fly = ramp(now, a3 + 0.3, 0.9);
  return <>
    {box.visible && <div data-box="server" style={{position: 'absolute', left: MID - 330, top: 290, width: 660, height: 290,
      opacity: box.o, borderRadius: 22, boxSizing: 'border-box', border: `3px ${frame > 0 ? 'solid' : 'dashed'} ${alpha(C.line, 0.3 + 0.7 * frame)}`,
      background: alpha(C.panel, frame)}}>
      <div style={{position: 'absolute', left: 0, right: 0, top: 22, textAlign: 'center', fontSize: 34, color: C.dim,
        opacity: frame}}>server</div>
      <div style={{position: 'absolute', left: 140, top: 78, width: 380, height: 110,
        borderRadius: 14, background: C.accent, color: C.on_accent, fontFamily: C.mono, fontSize: 60, fontWeight: 700,
        display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${0.9 + 0.1 * box.pop})`}}>FFmpeg</div>
      <div style={{position: 'absolute', left: 90, top: 222, width: 480, height: 14, borderRadius: 7, background: alpha(C.fg, 0.2),
        opacity: frame}}>
        <div style={{width: `${busy * 100}%`, height: '100%', borderRadius: 7, background: C.accent}}/>
      </div>
    </div>}
    <Phone x={MID} y={1040} w={300} h={500} at={a2} hot={[a2 + 0.2]}>
      <Playing w={288} h={488} from={a3 + 1.2}/>
    </Phone>
    <Arrow from={[400, 780]} to={[400, 600]} color={C.fg} width={6} at={up}/>
    <Text x={250} y={690} size={36} color={C.dim} at={up + 0.1}>upload</Text>
    <Arrow from={[680, 600]} to={[680, 780]} color={C.ink} width={6} at={a3}/>
    {fly > 0 && fly < 1 && <div style={{position: 'absolute', left: 700, top: 560 + 330 * fly, padding: '6px 16px',
      borderRadius: 10, background: C.accent, color: C.on_accent, fontFamily: C.mono, fontSize: 34, fontWeight: 700}}>MP4</div>}
    <Text x={850} y={690} size={36} color={C.ink} at={a3 + 0.1}>MP4</Text>
  </>;
};

// ---------- the close ----------
const Close: React.FC = () => {
  const now = useTime();
  const a1 = at('c1', 1);
  const t = [at('c1', 0), word('c1', 'Voice'), word('c1', 'Picture')];
  const end = useShow(a1);
  return <>
    <Text x={MID} y={330} size={44} color={C.dim} at={starts('c1')}>Smart Video Assembler</Text>
    <div style={{position: 'absolute', left: 285, top: 520 - 55}}><SrtGlyph at={t[0]}/></div>
    <Text x={385} y={520} size={84} weight={700} align="left" at={t[0]}>Write it.</Text>
    <div style={{position: 'absolute', left: 275, top: 700 - 40, opacity: ramp(now, t[1], 0.4)}}><Wave w={100} h={80} bars={7}/></div>
    <Text x={385} y={700} size={84} weight={700} align="left" at={t[1]}>Voice it.</Text>
    <Tile x={325} y={880} w={110} h={95} n={3} at={t[2]} label="picture icon"/>
    <Text x={385} y={880} size={84} weight={700} align="left" at={t[2]}>Picture it.</Text>
    {end.visible && <div data-box="end card" style={{position: 'absolute', left: MID - 440, top: 1050, width: 880, height: 190,
      borderRadius: 26, background: C.accent, color: C.on_accent, display: 'flex', alignItems: 'center', justifyContent: 'center',
      gap: 28, opacity: end.o, transform: `scale(${0.9 + 0.1 * end.pop})`, boxShadow: `0 0 ${30 * bump(now, a1 + 0.3, 1.2)}px ${C.accent}`}}>
      <svg width={80} height={80}><circle cx={40} cy={40} r={37} fill={C.on_accent}/>
        <polygon points="31,22 31,58 60,40" fill={C.accent}/></svg>
      <div style={{fontSize: 56, fontWeight: 700, lineHeight: 1.1}}>Let the video<br/>build itself.</div>
    </div>}
  </>;
};
const SrtGlyph: React.FC<{at: number}> = ({at: a}) => {
  const now = useTime();
  return <div style={{width: 80, height: 100, borderRadius: 10, border: `4px solid ${C.ink}`, opacity: ramp(now, a, 0.4),
    display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: C.mono, fontSize: 26, fontWeight: 700,
    color: C.ink}}>SRT</div>;
};

// ---------- captions: a few words at a time, the spoken word in gold ----------
type Chunk = {start: number; end: number; words: {w: string; start: number}[]};
const CHUNKS: Chunk[] = (() => {
  const out: Chunk[] = [];
  for (const l of TL.lines) {
    // the spoken "S R T", "F F mpeg", "M P 4." are shown as SRT, FFmpeg, MP4.
    const ws: {w: string; start: number; end: number}[] = [];
    for (const w of l.words) {
      const prev = ws[ws.length - 1];
      if (prev && /^[A-Z]+$/.test(prev.w) && (/^[A-Z][.,?!]?$/.test(w.w) || /^(mpeg|\d)/.test(w.w))) {
        prev.w += w.w; prev.end = w.end;
      } else ws.push({w: w.w, start: w.start, end: w.end});
    }
    let cur: {w: string; start: number; end: number}[] = [];
    const flush = () => {
      if (cur.length) out.push({start: cur[0].start, end: cur[cur.length - 1].end + 0.25, words: cur});
      cur = [];
    };
    for (const w of ws) {
      if (cur.length && (cur.map(x => x.w).join(' ').length + w.w.length > 18 || cur.length >= 4)) flush();
      cur.push(w);
      if (/[.?!,]$/.test(w.w)) flush();
    }
    flush();
  }
  for (let i = 0; i + 1 < out.length; i++) out[i].end = Math.min(out[i].end, out[i + 1].start);
  return out;
})();

const Captions: React.FC = () => {
  const now = useTime();
  const c = CHUNKS.find(k => now >= k.start && now < k.end);
  if (!c) return null;
  const pop = ramp(now, c.start, 0.15);
  return (
    <div data-box="captions" style={{position: 'absolute', left: 70, width: W - 140, top: 1385, display: 'flex',
      justifyContent: 'center', flexWrap: 'wrap', gap: '0 18px', fontSize: 64, fontWeight: 700, lineHeight: 1.25,
      transform: `scale(${0.92 + 0.08 * pop})`, textShadow: `0 4px 14px ${C.bg}`}}>
      {c.words.map((w, i) => {
        const next = c.words[i + 1]?.start ?? c.end;
        const on = now >= w.start && now < next;
        return <span key={i} style={{padding: '0 10px', borderRadius: 10, background: on ? C.accent : 'transparent',
          color: on ? C.on_accent : C.fg}}>{w.w}</span>;
      })}
    </div>
  );
};

export const Scenes: React.FC = () => <>
  <Section id="h1" header={false}><Hook/></Section>
  <Section id="u1"><Uploads/></Section>
  <Section id="s1"><Rule/><Timing/></Section>
  <Section id="e1"><Edges/></Section>
  <Section id="f1"><Server/></Section>
  <Section id="c1" header={false}><Close/></Section>
  <Captions/>
</>;
