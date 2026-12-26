import type { Challenge } from "@/lib/api";
import { locale, numbered } from "@/lib/text";

/** One square for each step, or a plain bar when there are too many to count. */
export function Meter({ challenge: { done, target, objective } }: { challenge: Pick<Challenge, "done" | "target" | "objective"> }) {
  return (
    <div className="flex items-center gap-4">
      <div role="meter" aria-label={numbered(objective)} aria-valuemin={0} aria-valuemax={target} aria-valuenow={done} className="flex h-5 grow gap-1">
        {target <= 12 ? (
          Array.from({ length: target }, (_, n) => <span key={n} className={`grow shadow-[0_0_0_2px_#0009] ${n < done ? "bg-[var(--accent)]" : "bg-[#0007]"}`} />)
        ) : (
          <span className="grow bg-[#0007] p-[3px] shadow-[0_0_0_2px_#0009]">
            <span className="block h-full bg-[var(--accent)]" style={{ width: `${(done / target) * 100}%` }} />
          </span>
        )}
      </div>
      <p className="shrink-0 font-bold tabular-nums">{done.toLocaleString(locale())} / {target.toLocaleString(locale())}</p>
    </div>
  );
}
