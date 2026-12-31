import type { CSSProperties } from "react";

/** Two rows of clouds over the line where one section meets the next. `front` puts them before the pictures of both. */
export function Seam({ front = false, dim = 1, flip = false }: { front?: boolean; dim?: number; flip?: boolean }) {
  return (
    <div aria-hidden style={{ "--dim": dim } as CSSProperties} className={`seam ${front ? "seam-front" : ""} ${flip ? "-scale-x-100" : ""}`}>
      <i className="seam-row seam-far" />
      <i className="seam-row" />
    </div>
  );
}

const pick = (i: number, step: number, from: number, to: number) => from + ((i * step) % 100) / 100 * (to - from);

/** Paper lanterns that rise over the evening village. */
export function Lanterns() {
  return (
    <div aria-hidden className="sky-life">
      {Array.from({ length: 9 }, (_, i) => (
        <i key={i} className="lantern" style={{ left: `${pick(i, 61.8, 3, 95)}%`, "--size": `${pick(i, 37, 12, 26)}px`, animationDuration: `${pick(i, 43, 22, 38)}s`, animationDelay: `${-i * 5.3}s` } as CSSProperties} />
      ))}
    </div>
  );
}

/** Now and then a star falls. */
export function ShootingStars({ count = 3 }: { count?: number }) {
  return (
    <div aria-hidden className="sky-life">
      {Array.from({ length: count }, (_, i) => (
        <i key={i} className="falling-star" style={{ left: `${pick(i, 38, 30, 98)}%`, top: `${pick(i, 27, 4, 45)}%`, animationDelay: `${i * 3.1 + 1}s` }} />
      ))}
    </div>
  );
}

export function NightStars({ count = 26, low = 60 }: { count?: number; low?: number }) {
  return (
    <div aria-hidden className="sky-life">
      {Array.from({ length: count }, (_, i) => (
        <i key={i} className="night-star" style={{ left: `${pick(i, 61.8, 1, 99)}%`, top: `${pick(i, 23.7, 2, low)}%`, width: i % 4 ? 3 : 5, animationDelay: `${-i * 0.7}s` }} />
      ))}
    </div>
  );
}

/** A few pixel birds on their way across the morning. */
export function Birds() {
  return (
    <div aria-hidden className="sky-life">
      {[[8, 0, 1], [13, -1.6, .7], [18, -2.9, .8], [6, -21, .6], [11, -22.5, .75]].map(([top, delay, size]) => (
        <span key={delay} className="bird" style={{ top: `${top}%`, animationDelay: `${delay}s`, "--size": size } as CSSProperties}>
          <i /><i />
        </span>
      ))}
    </div>
  );
}
