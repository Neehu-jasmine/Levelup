import { useId } from "react";

type State = "idle" | "recording" | "thinking" | "speaking";

const TICKS = Array.from({ length: 60 }, (_, i) => i * 6);
const BARS = [0.45, 0.8, 1, 0.65, 0.9, 0.5];
const arc = (radius: number, from: number, to: number) => {
  const at = (degrees: number) => [80 + radius * Math.sin((degrees * Math.PI) / 180), 80 - radius * Math.cos((degrees * Math.PI) / 180)].map((n) => n.toFixed(2)).join(" ");
  return `M${at(from)}A${radius} ${radius} 0 ${to - from > 180 ? 1 : 0} 1 ${at(to)}`;
};

/** The look of the talk button: a dark glass orb with neon rings. What it does lives in `Mic`. */
export function MicOrb({ state, className = "size-44" }: { state: State; className?: string }) {
  const id = useId();
  const [glass, rim] = [`${id}glass`, `${id}rim`];
  return (
    <span className={`orb orb-${state} relative grid ${className} place-items-center`}>
      <span aria-hidden className="orb-halo absolute inset-0" />
      <span aria-hidden className="orb-ripple absolute inset-6" />
      <span aria-hidden className="orb-ripple orb-ripple-late absolute inset-6" />
      <svg viewBox="0 0 160 160" fill="none" className="relative size-full" aria-hidden>
        <defs>
          <radialGradient id={glass} cx=".5" cy=".22" r=".85">
            <stop stopColor="var(--orb-top)" />
            <stop offset=".62" stopColor="#0d1030" />
            <stop offset="1" stopColor="#060718" />
          </radialGradient>
          <linearGradient id={rim} x1="0" y1="0" x2="1" y2="1">
            <stop stopColor="#fff" />
            <stop offset=".25" stopColor="var(--orb)" />
            <stop offset="1" stopColor="var(--orb-low)" />
          </linearGradient>
        </defs>
        <g className="orb-ticks" stroke="var(--orb)" strokeWidth="1.500">
          {TICKS.map((turn) => (
            <path key={turn} d={turn % 30 ? "M80 7v4" : "M80 5v8"} opacity={turn % 30 ? 0.4 : 0.95} transform={`rotate(${turn} 80 80)`} />
          ))}
        </g>
        <g className="orb-ring" strokeWidth="3" strokeLinecap="round">
          <path d={arc(63, 8, 96)} stroke="var(--orb)" />
          <path d={arc(63, 128, 156)} stroke="var(--orb-side)" />
          <path d={arc(63, 188, 276)} stroke="var(--orb)" />
          <path d={arc(63, 308, 336)} stroke="var(--orb-side)" />
        </g>
        <circle cx="80" cy="80" r="51" fill={`url(#${glass})`} stroke={`url(#${rim})`} strokeWidth="3.500" />
        <circle cx="80" cy="80" r="45" stroke="var(--orb)" strokeOpacity=".22" />
        <path d="M46 64a38 38 0 0 1 68 0c-20-9-48-9-68 0z" fill="#fff" opacity=".1" />
        <g className="orb-sign" fill="var(--orb-sign)">
          {state === "recording" ? (
            BARS.map((tall, i) => (
              <rect key={i} x={52.500 + i * 10} y={80 - 17 * tall} width="5" height={34 * tall} rx="2.500" className="orb-bar" style={{ animationDelay: `${i * -0.17}s` }} />
            ))
          ) : state === "thinking" ? (
            [62, 80, 98].map((x, i) => <circle key={x} cx={x} cy="80" r="5.500" className="orb-dot" style={{ animationDelay: `${i * 0.16}s` }} />)
          ) : (
            <>
              <rect x="70.500" y="54" width="19" height="33" rx="9.500" />
              <path d="M61.500 75.500a18.500 18.500 0 0 0 37 0M80 94v10M70.500 104h19" fill="none" stroke="var(--orb-sign)" strokeWidth="4.500" strokeLinecap="round" />
            </>
          )}
        </g>
      </svg>
    </span>
  );
}
