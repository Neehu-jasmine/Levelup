import type { Challenge, Dashboard } from "@/lib/api";
import { Icon } from "./Icon";
import { locale, numbered, t } from "@/lib/text";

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

/** On the home screen: this week's training challenge, and the way to the rest. */
export function ChallengeStrip({ data, onOpen }: { data: Dashboard; onOpen: () => void }) {
  const challenge = data.challenges[0];
  return (
    <button type="button" onClick={onOpen} className="slate group grid gap-3 p-5 text-left">
      <span className="flex items-center justify-between gap-4">
        <span className="font-pixel text-xl leading-tight font-bold">{challenge.title}</span>
        <Icon name="send" className="size-5 shrink-0 transition-transform group-hover:translate-x-1" />
      </span>
      <span className="leading-snug">{challenge.complete ? t("Won for this week. See the rest of the Quest Board.") : t("{objective} for {xp} XP", { objective: numbered(challenge.objective), xp: challenge.xp })}</span>
      <Meter challenge={challenge} />
    </button>
  );
}
