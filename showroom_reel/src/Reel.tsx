import React, {useEffect, useState} from 'react';
import {
  AbsoluteFill,
  Easing,
  OffthreadVideo,
  Sequence,
  continueRender,
  delayRender,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import '@fontsource/manrope/600.css';
import '@fontsource/manrope/700.css';
import '@fontsource/manrope/800.css';
import timeline from './timeline.json';

// ---------------------------------------------------------------- brand
const C = {
  ivory: '#F6F1E7',
  gold: '#E6BE6A',
  goldDeep: '#C99A3E',
  teal: '#0E3B3E',
  ink: '#0A1214',
};
const FONT = 'Manrope, sans-serif';
const KZ = 'ӘәҒғҚқҢңӨөҰұҮүҺһІіЁё';
const SAFE_X = 140; // keeps text clear of the TikTok / Reels right rail

const ease = Easing.bezier(0.22, 1, 0.36, 1); // ease-out (expo-ish)
const easeIn = Easing.bezier(0.55, 0, 0.75, 0.2);
const easeInOut = Easing.bezier(0.65, 0, 0.35, 1);

type Shot = (typeof timeline.shots)[number];
type Chunk = (typeof timeline.chunks)[number];
type Gfx = (typeof timeline.gfx)[number] & Record<string, any>;

const sec = (f: number, fps: number) => f / fps;
const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
const prog = (t: number, a: number, d: number, e = ease) => e(clamp01((t - a) / d));

// ---------------------------------------------------------------- fonts
const useFonts = () => {
  const [handle] = useState(() => delayRender('fonts'));
  useEffect(() => {
    Promise.all(
      ['600', '700', '800'].map((w) =>
        document.fonts.load(`${w} 60px Manrope`, `Aa ${KZ} 0123456789`),
      ),
    )
      .then(() => document.fonts.ready)
      .then(() => continueRender(handle));
  }, [handle]);
};

// ---------------------------------------------------------------- footage
const ShotLayer: React.FC<{shot: Shot}> = ({shot}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const dur = shot.t1 - shot.t0;
  const t = sec(frame, fps);
  const p = clamp01(t / dur);
  let scale = 1.06;
  let tx = 0;
  switch (shot.move) {
    case 'push':
      scale = interpolate(easeInOut(p), [0, 1], [1.04, 1.13]);
      break;
    case 'pull':
      scale = interpolate(easeInOut(p), [0, 1], [1.15, 1.05]);
      break;
    case 'drift':
      scale = 1.09;
      tx = interpolate(easeInOut(p), [0, 1], [-28, 28]);
      break;
    case 'punch':
      scale = 1.06 + 0.14 * (1 - prog(t, 0, 0.35)) + 0.04 * p;
      break;
  }
  // beat "settle": every cut lands with a tiny scale-in
  scale += 0.035 * (1 - prog(t, 0, 0.22));
  // whip-in for section changes
  let ty = 0;
  let blur = 0;
  if (shot.whip) {
    const w = prog(t, 0, 0.28, Easing.bezier(0.1, 0.9, 0.2, 1));
    ty = (1 - w) * 260;
    blur = (1 - w) * 22;
  }
  return (
    <AbsoluteFill style={{overflow: 'hidden', backgroundColor: C.ink}}>
      <AbsoluteFill
        style={{
          transform: `translate(${tx}px, ${ty}px) scale(${scale})`,
          transformOrigin: shot.origin,
          filter: blur > 0.3 ? `blur(${blur}px)` : undefined,
        }}
      >
        <OffthreadVideo
          src={staticFile(`clips/${shot.clip}.mp4`)}
          startFrom={Math.round(shot.src * fps)}
          playbackRate={shot.rate}
          muted
          style={{width: '100%', height: '100%', objectFit: 'cover'}}
        />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- look
const Look: React.FC = () => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {/* legibility gradients: top for accents, bottom for captions */}
      <AbsoluteFill
        style={{
          background:
            'linear-gradient(180deg, rgba(5,12,14,0.55) 0%, rgba(5,12,14,0.0) 34%, rgba(5,12,14,0) 52%, rgba(5,12,14,0.55) 82%, rgba(5,12,14,0.7) 100%)',
        }}
      />
      {/* vignette */}
      <AbsoluteFill
        style={{
          background:
            'radial-gradient(ellipse 85% 70% at 50% 48%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.32) 100%)',
        }}
      />
      {/* film grain */}
      <svg width="1080" height="1920" style={{position: 'absolute', opacity: 0.07, mixBlendMode: 'overlay'}}>
        <filter id="g">
          <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed={frame % 24} />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <rect width="100%" height="100%" filter="url(#g)" />
      </svg>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- captions
const CaptionChunk: React.FC<{c: Chunk}> = ({c}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = c.t0 + sec(frame, fps); // absolute time
  const out = prog(t, c.t1 - 0.14, 0.14, easeIn);
  return (
    <div
      style={{
        position: 'absolute',
        left: SAFE_X,
        right: SAFE_X,
        top: 1250,
        height: 270,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        opacity: 1 - out,
        transform: `translateY(${-24 * out}px)`,
      }}
    >
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'center',
          columnGap: 20,
          rowGap: 4,
          fontFamily: FONT,
          fontWeight: 800,
          fontSize: 70,
          lineHeight: 1.12,
          letterSpacing: '-0.015em',
          textAlign: 'center',
        }}
      >
        {c.words.map((w, i) => {
          const a = prog(t, w.t0 - 0.04, 0.24);
          const active = t >= w.t0 - 0.02 && t < w.t1 + 0.05;
          const pop = active ? Math.sin(Math.PI * clamp01((t - w.t0) / Math.max(0.18, w.t1 - w.t0))) : 0;
          const color = w.key ? C.gold : active ? '#FFFFFF' : 'rgba(255,255,255,0.92)';
          return (
            <span
              key={i}
              style={{
                display: 'inline-block',
                color,
                opacity: a,
                transform: `translateY(${(1 - a) * 34}px) scale(${0.92 + 0.08 * a + 0.07 * pop})`,
                filter: a < 1 ? `blur(${(1 - a) * 8}px)` : undefined,
                textShadow:
                  '0 3px 4px rgba(0,0,0,0.45), 0 6px 26px rgba(0,0,0,0.55)',
              }}
            >
              {w.text}
            </span>
          );
        })}
      </div>
    </div>
  );
};

// ---------------------------------------------------------------- icons
const Icon: React.FC<{name: string; size: number; color: string}> = ({name, size, color}) => {
  const s = {width: size, height: size, display: 'block'};
  const st = {fill: 'none', stroke: color, strokeWidth: 2.2, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const};
  switch (name) {
    case 'layers':
      return (
        <svg viewBox="0 0 24 24" style={s}>
          <path d="M12 3 3 8l9 5 9-5-9-5Z" {...st} />
          <path d="m3 12.5 9 5 9-5" {...st} />
          <path d="m3 17 9 5 9-5" {...st} />
        </svg>
      );
    case 'brush':
      return (
        <svg viewBox="0 0 24 24" style={s}>
          <path d="M4 4h12v5H4z" {...st} />
          <path d="M16 6.5h3v5.5h-7v3" {...st} />
          <path d="M11 15h2v6h-2z" {...st} />
        </svg>
      );
    case 'sun':
      return (
        <svg viewBox="0 0 24 24" style={s}>
          <circle cx="12" cy="12" r="4" {...st} />
          <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" {...st} />
        </svg>
      );
    case 'eye':
      return (
        <svg viewBox="0 0 24 24" style={s}>
          <path d="M3 3l18 18" {...st} />
          <path d="M10.6 6.1A9.8 9.8 0 0 1 12 6c5.5 0 9 6 9 6a15 15 0 0 1-2.6 3.2M6.6 6.7C4.1 8.3 3 12 3 12s3.5 6 9 6a8.6 8.6 0 0 0 4-1" {...st} />
          <path d="M9.9 9.9a3 3 0 0 0 4.2 4.2" {...st} />
        </svg>
      );
    case 'check':
      return (
        <svg viewBox="0 0 24 24" style={s}>
          <circle cx="12" cy="12" r="10" {...st} />
          <path d="m7.5 12.2 3 3 6-6.4" {...st} />
        </svg>
      );
    case 'tag':
      return (
        <svg viewBox="0 0 24 24" style={s}>
          <path d="M3 12V3h9l9 9-9 9-9-9Z" {...st} />
          <circle cx="7.5" cy="7.5" r="1.6" {...st} />
        </svg>
      );
    case 'pin':
      return (
        <svg viewBox="0 0 24 24" style={s}>
          <path d="M12 22s7-6.2 7-12a7 7 0 0 0-14 0c0 5.8 7 12 7 12Z" fill={color} />
          <circle cx="12" cy="10" r="2.6" fill={C.ink} />
        </svg>
      );
    case 'arrow':
      return (
        <svg viewBox="0 0 24 24" style={s}>
          <path d="M12 4v15M5.5 12.5 12 19l6.5-6.5" {...st} strokeWidth={2.8} />
        </svg>
      );
    case 'insta':
      return (
        <svg viewBox="0 0 24 24" style={s}>
          <rect x="3" y="3" width="18" height="18" rx="5" {...st} />
          <circle cx="12" cy="12" r="4" {...st} />
          <circle cx="17.3" cy="6.7" r="1" fill={color} />
        </svg>
      );
    default:
      return null;
  }
};

const glass: React.CSSProperties = {
  background: 'linear-gradient(160deg, rgba(16,34,37,0.82), rgba(8,18,20,0.74))',
  border: '1.5px solid rgba(255,255,255,0.16)',
  boxShadow: '0 18px 50px rgba(0,0,0,0.35)',
};

// fixed accent zone under the platform header
const TOP = 300;

// ---------------------------------------------------------------- graphics
const useT = (g: Gfx) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const local = sec(frame, fps);
  return {local, abs: g.t0 + local, dur: g.t1 - g.t0};
};

const Hook: React.FC<{g: Gfx}> = ({g}) => {
  const {local, dur} = useT(g);
  const out = prog(local, dur - 0.25, 0.25, easeIn);
  const lines = [
    {text: 'БӨЛМЕАРАЛЫҚ', size: 92, color: C.ivory, d: 0.0},
    {text: 'ЕСІКТЕР', size: 168, color: C.gold, d: 0.12},
    {text: 'ҚОЙМАСЫ', size: 92, color: C.ivory, d: 0.24},
  ];
  return (
    <div
      style={{
        position: 'absolute',
        top: TOP + 40,
        left: 0,
        right: 0,
        textAlign: 'center',
        fontFamily: FONT,
        fontWeight: 800,
        lineHeight: 0.98,
        opacity: 1 - out,
        transform: `translateY(${-60 * out}px) scale(${1 - 0.06 * out})`,
        filter: out > 0 ? `blur(${out * 10}px)` : undefined,
      }}
    >
      {lines.map((l, i) => (
        <div key={i} style={{overflow: 'hidden', padding: '0 0 6px'}}>
          <div style={{display: 'inline-block', fontSize: l.size, color: l.color, letterSpacing: '-0.02em', textShadow: '0 8px 30px rgba(0,0,0,0.45)'}}>
            {l.text.split('').map((ch, k) => {
              const a = prog(local, l.d + k * 0.025, 0.45);
              return (
                <span key={k} style={{display: 'inline-block', transform: `translateY(${(1 - a) * 110}%)`, opacity: a}}>
                  {ch}
                </span>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
};

const Badge: React.FC<{g: Gfx}> = ({g}) => {
  const {local, dur} = useT(g);
  const a = prog(local, 0, 0.5);
  const out = prog(local, dur - 0.2, 0.2, easeIn);
  return (
    <div
      style={{
        position: 'absolute',
        top: TOP + 40,
        left: 0,
        right: 0,
        display: 'flex',
        justifyContent: 'center',
        opacity: a * (1 - out),
        transform: `translateY(${(1 - a) * 40 - out * 40}px)`,
      }}
    >
      <div style={{...glass, borderRadius: 34, display: 'flex', alignItems: 'center', gap: 28, padding: '26px 44px 26px 28px', clipPath: `inset(0 ${(1 - a) * 100}% 0 0 round 34px)`}}>
        <div style={{width: 104, height: 104, borderRadius: 26, background: C.gold, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
          <Icon name={g.icon as string} size={60} color={C.ink} />
        </div>
        <div style={{fontFamily: FONT}}>
          <div style={{fontWeight: 600, fontSize: 30, letterSpacing: '0.22em', color: 'rgba(246,241,231,0.75)', textTransform: 'uppercase'}}>{g.sub}</div>
          <div style={{fontWeight: 800, fontSize: 64, color: C.ivory, letterSpacing: '-0.01em', lineHeight: 1.05}}>{g.title}</div>
        </div>
      </div>
    </div>
  );
};

const Colors: React.FC<{g: Gfx}> = ({g}) => {
  const {local, abs, dur} = useT(g);
  const {fps} = useVideoConfig();
  const out = prog(local, dur - 0.2, 0.2, easeIn);
  const a = prog(local, 0, 0.45);
  const sw = (i: number) => spring({frame: (local - 0.08 - i * 0.12) * fps, fps, config: {damping: 11, stiffness: 160}});
  return (
    <div style={{position: 'absolute', top: TOP + 10, left: 0, right: 0, display: 'flex', justifyContent: 'center', opacity: 1 - out}}>
      <div style={{...glass, borderRadius: 38, padding: '30px 46px', opacity: a, transform: `translateY(${(1 - a) * 40}px)`, fontFamily: FONT, color: C.ivory}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 26}}>
          <div style={{fontWeight: 600, fontSize: 30, letterSpacing: '0.22em', color: 'rgba(246,241,231,0.75)', width: 150}}>ТҮСІ</div>
          {['#FAFAF7', '#EADFCB'].map((c, i) => (
            <div key={c} style={{width: 76, height: 76, borderRadius: 38, background: c, border: `4px solid ${C.gold}`, boxShadow: '0 6px 18px rgba(0,0,0,0.35)', transform: `scale(${sw(i)})`}} />
          ))}
        </div>
        <div style={{height: 1.5, background: 'rgba(255,255,255,0.16)', margin: '24px 0'}} />
        <div style={{display: 'flex', alignItems: 'baseline', gap: 26}}>
          <div style={{fontWeight: 600, fontSize: 30, letterSpacing: '0.22em', color: 'rgba(246,241,231,0.75)', width: 150}}>ЕНІ</div>
          {(g.sizes as number[]).map((st, i) => {
            const s = spring({frame: (abs - st + 0.04) * fps, fps, config: {damping: 12, stiffness: 180}});
            return (
              <div key={i} style={{fontWeight: 800, fontSize: 88, lineHeight: 1, color: C.gold, opacity: clamp01(s * 1.5), transform: `translateY(${(1 - s) * 30}px) scale(${0.6 + 0.4 * s})`}}>
                {[60, 70, 90][i]}
              </div>
            );
          })}
          <div style={{fontWeight: 700, fontSize: 44, opacity: prog(abs, (g.sizes as number[])[2] + 0.15, 0.3)}}>см</div>
        </div>
      </div>
    </div>
  );
};

const Title: React.FC<{g: Gfx}> = ({g}) => {
  const {local, dur} = useT(g);
  const out = prog(local, dur - 0.25, 0.25, easeIn);
  return (
    <div style={{position: 'absolute', top: TOP + 30, left: 0, right: 0, textAlign: 'center', fontFamily: FONT, fontWeight: 800, opacity: 1 - out, filter: out ? `blur(${out * 8}px)` : undefined}}>
      {(g.lines as string[]).map((l, i) => {
        const a = prog(local, i * 0.12, 0.6);
        return (
          <div
            key={i}
            style={{
              fontSize: i === 0 ? 120 : 150,
              lineHeight: 1.0,
              color: i === 0 ? C.ivory : C.gold,
              letterSpacing: `${(1 - a) * 0.35 - 0.02}em`,
              opacity: a,
              filter: a < 1 ? `blur(${(1 - a) * 14}px)` : undefined,
              textShadow: '0 8px 30px rgba(0,0,0,0.5)',
            }}
          >
            {l}
          </div>
        );
      })}
    </div>
  );
};

const Chips: React.FC<{g: Gfx}> = ({g}) => {
  const {local, abs, dur} = useT(g);
  const out = prog(local, dur - 0.18, 0.18, easeIn);
  return (
    <div style={{position: 'absolute', top: 1235, left: SAFE_X - 40, right: SAFE_X - 40, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 22, opacity: 1 - out}}>
      {(g.items as any[]).map((it, i) => {
        const a = prog(abs, it.t, 0.45);
        return (
          <div key={i} style={{...glass, borderRadius: 999, display: 'flex', alignItems: 'center', gap: 20, padding: '16px 36px 16px 18px', opacity: a, transform: `translateX(${(1 - a) * -80}px)`}}>
            <div style={{width: 76, height: 76, borderRadius: 38, background: C.gold, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
              <Icon name={it.icon} size={46} color={C.ink} />
            </div>
            <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 52, color: C.ivory, letterSpacing: '-0.01em'}}>{it.text}</div>
          </div>
        );
      })}
    </div>
  );
};

const Stamp: React.FC<{g: Gfx}> = ({g}) => {
  const {local, dur} = useT(g);
  const {fps} = useVideoConfig();
  const s = spring({frame: local * fps, fps, config: {damping: 13, stiffness: 210, mass: 0.9}});
  const out = prog(local, dur - 0.18, 0.18, easeIn);
  const hasIcon = g.icon !== 'none';
  return (
    <div style={{position: 'absolute', top: TOP + 50, left: 0, right: 0, display: 'flex', justifyContent: 'center', opacity: clamp01(s * 3) * (1 - out)}}>
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 22,
          padding: '22px 44px',
          borderRadius: 30,
          background: 'rgba(10,22,24,0.72)',
          border: `5px solid ${C.gold}`,
          transform: `scale(${1.25 - 0.25 * s - 0.08 * out}) rotate(${-4 + 2 * s}deg)`,
          boxShadow: '0 20px 60px rgba(0,0,0,0.4)',
        }}
      >
        {hasIcon && <Icon name={g.icon as string} size={92} color={C.gold} />}
        <div style={{fontFamily: FONT, fontWeight: 800, fontSize: hasIcon ? 84 : 100, color: C.ivory, letterSpacing: '-0.01em', lineHeight: 1}}>{g.text}</div>
      </div>
    </div>
  );
};

const Address: React.FC<{g: Gfx}> = ({g}) => {
  const {local, dur} = useT(g);
  const {fps} = useVideoConfig();
  const a = prog(local, 0, 0.5);
  const n = spring({frame: (local - 0.45) * fps, fps, config: {damping: 12, stiffness: 170}});
  const out = prog(local, dur - 0.25, 0.25, easeIn);
  const pin = spring({frame: local * fps, fps, config: {damping: 9, stiffness: 200}});
  return (
    <div style={{position: 'absolute', top: TOP + 10, left: 0, right: 0, display: 'flex', justifyContent: 'center', opacity: 1 - out}}>
      <div style={{...glass, borderRadius: 40, padding: '30px 50px 34px', display: 'flex', alignItems: 'center', gap: 30, opacity: a, transform: `translateY(${(1 - a) * 50}px)`}}>
        <div style={{transform: `translateY(${(1 - pin) * -60}px)`, opacity: clamp01(pin * 2)}}>
          <Icon name="pin" size={110} color={C.gold} />
        </div>
        <div style={{fontFamily: FONT, color: C.ivory}}>
          <div style={{fontWeight: 600, fontSize: 30, letterSpacing: '0.22em', color: 'rgba(246,241,231,0.75)'}}>МЕКЕНЖАЙЫМЫЗ</div>
          <div style={{fontWeight: 800, fontSize: 60, lineHeight: 1.1}}>Жансүгіров көшесі,</div>
          <div style={{fontWeight: 800, fontSize: 112, lineHeight: 1.0, color: C.gold, transform: `scale(${0.7 + 0.3 * n})`, transformOrigin: 'left center', opacity: clamp01(n * 1.6)}}>
            85/1
          </div>
        </div>
      </div>
    </div>
  );
};

const Cta: React.FC<{g: Gfx}> = ({g}) => {
  const {local, dur} = useT(g);
  const {fps} = useVideoConfig();
  const s = spring({frame: local * fps, fps, config: {damping: 12, stiffness: 170}});
  const out = prog(local, dur - 0.2, 0.2, easeIn);
  const pulse = 1 + 0.025 * Math.sin(local * Math.PI * 2 * 2.05);
  const bob = Math.abs(Math.sin(local * Math.PI * 2.05)) * 14;
  return (
    <div style={{position: 'absolute', top: 1270, left: 0, right: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', opacity: clamp01(s * 2) * (1 - out)}}>
      <div
        style={{
          background: `linear-gradient(180deg, ${C.gold}, ${C.goldDeep})`,
          borderRadius: 999,
          padding: '26px 52px',
          fontFamily: FONT,
          fontWeight: 800,
          fontSize: 50,
          color: C.ink,
          letterSpacing: '-0.01em',
          boxShadow: '0 16px 50px rgba(230,190,106,0.35), 0 6px 18px rgba(0,0,0,0.35)',
          transform: `translateY(${(1 - s) * 60}px) scale(${(0.85 + 0.15 * s) * pulse})`,
          textAlign: 'center',
          lineHeight: 1.1,
        }}
      >
        Төмендегі сілтемені басыңыз
      </div>
      <div style={{marginTop: 18, transform: `translateY(${bob}px)`, opacity: prog(local, 0.3, 0.3)}}>
        <Icon name="arrow" size={70} color={C.ivory} />
      </div>
    </div>
  );
};

const EndCard: React.FC<{g: Gfx}> = ({g}) => {
  const {local} = useT(g);
  const bg = prog(local, 0, 0.5);
  const it = (i: number) => prog(local, 0.15 + i * 0.12, 0.55);
  const line = prog(local, 0.3, 0.6);
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{background: `rgba(8,24,26,${0.62 * bg})`, backdropFilter: `blur(${16 * bg}px)`}} />
      <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', fontFamily: FONT, color: C.ivory, textAlign: 'center', paddingBottom: 120}}>
        <div style={{fontWeight: 600, fontSize: 30, letterSpacing: '0.34em', color: C.gold, opacity: it(0), transform: `translateY(${(1 - it(0)) * 30}px)`}}>
          БӨЛМЕАРАЛЫҚ ЕСІКТЕР ҚОЙМАСЫ
        </div>
        <div style={{fontWeight: 800, fontSize: 118, letterSpacing: '0.02em', lineHeight: 1.0, marginTop: 26, opacity: it(1), transform: `translateY(${(1 - it(1)) * 40}px)`}}>
          INTERIOR
          <br />
          DOORS
        </div>
        <div style={{width: 520 * line, height: 4, background: C.gold, margin: '40px 0 36px', borderRadius: 2}} />
        <div style={{display: 'flex', alignItems: 'center', gap: 16, fontWeight: 700, fontSize: 46, opacity: it(3), transform: `translateY(${(1 - it(3)) * 30}px)`}}>
          <Icon name="pin" size={54} color={C.gold} />
          Жансүгіров көшесі, 85/1
        </div>
        <div style={{display: 'flex', alignItems: 'center', gap: 16, fontWeight: 700, fontSize: 46, marginTop: 22, opacity: it(4), transform: `translateY(${(1 - it(4)) * 30}px)`}}>
          <Icon name="insta" size={52} color={C.gold} />
          @interiordoors.sklad
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const BrandTag: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = sec(frame, fps);
  const a = prog(t, 0, 0.5);
  return (
    <div style={{position: 'absolute', top: 238, left: 0, right: 0, display: 'flex', justifyContent: 'center', opacity: 0.92 * a}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 14, fontFamily: FONT, fontWeight: 700, fontSize: 26, letterSpacing: '0.3em', color: C.ivory, textShadow: '0 2px 10px rgba(0,0,0,0.5)'}}>
        <div style={{width: 12, height: 12, borderRadius: 6, background: C.gold}} />
        INTERIOR DOORS
      </div>
    </div>
  );
};

const GFX: Record<string, React.FC<{g: Gfx}>> = {
  hook: Hook,
  badge: Badge,
  colors: Colors,
  title: Title,
  chips: Chips,
  stamp: Stamp,
  address: Address,
  cta: Cta,
  endcard: EndCard,
};

// ---------------------------------------------------------------- main
const F = (s: number) => Math.round(s * timeline.fps);

export const Reel: React.FC = () => {
  useFonts();
  const hookEnd = timeline.gfx.find((g) => g.kind === 'hook')!.t1;
  const endStart = timeline.gfx.find((g) => g.kind === 'endcard')!.t0;
  return (
    <AbsoluteFill style={{backgroundColor: C.ink}}>
      {timeline.shots.map((s, i) => (
        <Sequence key={`s${i}`} from={F(s.t0)} durationInFrames={F(s.t1) - F(s.t0)} premountFor={30}>
          <ShotLayer shot={s} />
        </Sequence>
      ))}
      <Look />
      <Sequence from={F(hookEnd) - 6} durationInFrames={F(endStart) - F(hookEnd) + 6}>
        <BrandTag />
      </Sequence>
      {timeline.gfx.map((g, i) => {
        const Comp = GFX[g.kind];
        return (
          <Sequence key={`g${i}`} from={F(g.t0)} durationInFrames={Math.max(1, F(g.t1) - F(g.t0))}>
            <Comp g={g as Gfx} />
          </Sequence>
        );
      })}
      {timeline.chunks.map((c, i) => (
        <Sequence key={`c${i}`} from={F(c.t0)} durationInFrames={Math.max(1, F(c.t1) - F(c.t0))}>
          <CaptionChunk c={c} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
