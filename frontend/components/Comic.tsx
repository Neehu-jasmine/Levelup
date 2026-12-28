import type { ReactNode } from "react";
import { Figure } from "@/figure/Figure";
import type { Dashboard } from "@/lib/api";
import { t } from "@/lib/text";
import { Icon } from "./Icon";
import { Portrait } from "./Portrait";

const clock = (seconds: number) => (seconds < 60 ? String(seconds) : `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`);

/** The time left, lettered like a comic. It never takes a tap away from what is under it. */
export const ComicTimer = ({ seconds, className = "" }: { seconds: number; className?: string }) => (
  <span role="timer" aria-label={clock(seconds)} className={`comic-number ${className}`}>{clock(seconds)}</span>
);

/** The page as it is now: what is drawn, the panel being drawn, and pencil sketches of what comes next. */
export function ComicStrip({ data, from, to, finished, onPick }: {
  data: Dashboard;
  from: number;
  to: number;
  /** Exercises that were really done. A skipped one stays a sketch. */
  finished: number[];
  onPick?: (index: number) => void;
}) {
  const steps = data.mission.timeline.slice(Math.max(0, from), Math.max(0, to));
  if (steps.length === 0) return null;
  return (
    <div className="comic-strip">
      {steps.map((step, i) => {
        const at = Math.max(0, from) + i;
        const drawn = finished.includes(at);
        return (
          <button key={at} type="button" disabled={!onPick} onClick={() => onPick?.(at)} className={`comic-small ${drawn ? `comic-drawn comic-tone-${at % 3}` : "comic-sketch"}`}>
            <Figure buddy={data.player.buddy} exercise={step.name} moving={false} className="comic-small-figure" />
            <span className="comic-tag">{drawn && <Icon name="check" className="size-4 shrink-0" />}{t(step.name)}</span>
          </button>
        );
      })}
    </div>
  );
}

/** The first panel of a mission: the mentor and today's title. */
export function ComicOpening({ data }: { data: Dashboard }) {
  return (
    <div className="comic-opening">
      <Portrait slug={data.player.universe} className="comic-mentor" />
      <p className="comic-bubble">{data.mission.title}</p>
    </div>
  );
}

/** The big panel. `children` is the caption box under the drawing. */
export function ComicPanel({ figure, name, left, resting, paused = false, children }: {
  figure: ReactNode;
  name: string;
  left: number;
  resting: boolean;
  paused?: boolean;
  children?: ReactNode;
}) {
  return (
    <div className={`comic-panel ${resting ? "comic-panel-rest" : ""}`}>
      <div className="comic-scene stage">
        <span aria-hidden className={`comic-burst ${paused || resting ? "comic-burst-still" : ""}`} />
        {figure}
        <ComicTimer seconds={left} className="comic-clock" />
        <h1 className="comic-name">{resting ? t("Rest. Next: {name}", { name }) : name}</h1>
      </div>
      {children && <div className="comic-caption">{children}</div>}
    </div>
  );
}
