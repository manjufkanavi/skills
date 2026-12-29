import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

// Master Teacher Color Palette (Classic 3B1B + Modern Low Eye-Strain)
export const C = {
  BG: "#1C1C1C",
  CYAN: "#58C4DD",
  GREEN: "#83C167",
  YELLOW: "#FFFF00",
  RED: "#FF6B6B",
  LIGHT: "#EEEEEE",
  MIDGRAY: "#BBBBBB",
  DIM: "#555555",
} as const;

export const MONO = "Menlo, Monaco, 'Courier New', monospace";

export type Timing = {start: number; end: number; text: string};
export type SceneProps = {timings?: Timing[]};

/** Current scene time in seconds (frame-local to this scene's composition). */
export const useSec = (): number => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return frame / fps;
};

/** 0->1 reveal once scene time passes t0 (seconds), over dur seconds. */
export const reveal = (t: number, t0: number, dur = 0.5): number =>
  interpolate(t, [t0, t0 + dur], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

/** Spring pop-in scale starting at t0 seconds. Returns {scale, opacity}. */
export const usePop = (t0: number): {scale: number; opacity: number} => {
  const t = useSec();
  const {fps} = useVideoConfig();
  const s = spring({
    frame: Math.max(0, Math.round((t - t0) * fps)),
    fps,
    config: {damping: 200},
  });
  return {scale: 0.6 + 0.4 * s, opacity: reveal(t, t0, 0.3)};
};

/** Start (seconds) of narration line i, with a safe fallback. */
export const lineStart = (props: SceneProps, i: number, fallbackStep = 4): number =>
  props.timings?.[i]?.start ?? i * fallbackStep;

/** Full-screen scene container: dark bg + slow ambient drift (never a dead frame). */
export const SceneShell: React.FC<{children?: React.ReactNode}> = ({children}) => {
  const t = useSec();
  const dx = Math.sin(t * 0.35) * 50;
  const dy = Math.cos(t * 0.22) * 35;
  return (
    <AbsoluteFill style={{backgroundColor: C.BG, fontFamily: MONO}}>
      <AbsoluteFill
        style={{
          background: `radial-gradient(600px 400px at 30% 20%, rgba(88,196,221,0.06), transparent 70%)`,
          transform: `translate(${dx}px, ${dy}px)`,
        }}
      />
      {children}
    </AbsoluteFill>
  );
};

/** Bordered panel with optional accent border color. */
export const Card: React.FC<{
  color?: string;
  style?: React.CSSProperties;
  children?: React.ReactNode;
}> = ({color = C.DIM, style, children}) => (
  <div
    style={{
      border: `2px solid ${color}`,
      borderRadius: 12,
      padding: "20px 28px",
      backgroundColor: "rgba(255,255,255,0.03)",
      ...style,
    }}
  >
    {children}
  </div>
);

/** Pill badge for keywords / symbols. */
export const Chip: React.FC<{
  color?: string;
  style?: React.CSSProperties;
  children?: React.ReactNode;
}> = ({color = C.YELLOW, style, children}) => (
  <span
    style={{
      display: "inline-block",
      border: `2px solid ${color}`,
      borderRadius: 999,
      padding: "6px 18px",
      color,
      fontWeight: 700,
      fontSize: 24,
      backgroundColor: `${color}22`,
      ...style,
    }}
  >
    {children}
  </span>
);

/** Monospace code block. Lines render as given; keep <= ~48 chars per line. */
export const CodeCard: React.FC<{
  color?: string;
  style?: React.CSSProperties;
  children?: React.ReactNode;
}> = ({color = C.CYAN, style, children}) => (
  <pre
    style={{
      fontFamily: MONO,
      fontSize: 26,
      lineHeight: 1.55,
      color: C.LIGHT,
      border: `2px solid ${color}`,
      borderRadius: 12,
      padding: "22px 30px",
      margin: 0,
      backgroundColor: "rgba(0,0,0,0.35)",
      whiteSpace: "pre",
      ...style,
    }}
  >
    {children}
  </pre>
);

/** Scene heading. */
export const Heading: React.FC<{
  color?: string;
  style?: React.CSSProperties;
  children?: React.ReactNode;
}> = ({color = C.CYAN, style, children}) => (
  <div
    style={{
      fontFamily: MONO,
      fontSize: 40,
      fontWeight: 700,
      color,
      ...style,
    }}
  >
    {children}
  </div>
);