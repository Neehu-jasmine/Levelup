import type { Challenge, Dashboard } from "@/lib/api";
import { shortDay, weekday } from "@/lib/dates";
import { Icon } from "./Icon";
import { numbered, t } from "@/lib/text";

export function Challenges({ data }: { data: Dashboard }) {
  const groups = [
    { period: "week", title: t("This week") },
    { period: "month", title: t("This month") },
  ] as const;
  return (
    <div className="grid gap-9">
      {groups.map(({ period, title }) => {
        const items = data.challenges.filter((challenge) => challenge.period === period);
        return (
          <section key={period} aria-label={title}>
            <div className="mb-5 flex flex-wrap items-baseline justify-between gap-x-6">
              <h2 className="font-pixel text-2xl font-bold">{title}</h2>
              <p className="text-[var(--soft)]">{t("Ends on {day}", { day: period === "week" ? weekday(items[0].ends) : shortDay(items[0].ends) })}</p>
            </div>
            <ul className="grid gap-6 md:grid-cols-2">
              {items.map((challenge) => (
                <li key={challenge.key} className="slate grid gap-3.5 p-6">
                  <div className="flex items-start justify-between gap-4">
                    <h3 className="font-pixel text-xl leading-tight font-bold">{challenge.title}</h3>
                    <p className={`plate shrink-0 font-pixel font-semibold tabular-nums ${challenge.complete ? "plate-gold" : ""}`}>
                      {challenge.complete ? t("Won {xp} XP", { xp: challenge.xp }) : `${challenge.xp} XP`}
                    </p>
                  </div>
                  <p className="leading-snug">{numbered(challenge.objective)}</p>
                  <Meter challenge={challenge} />
                </li>
              ))}
            </ul>
          </section>
        );
      })}
      <p className="max-w-2xl leading-relaxed text-[var(--soft)]">
        {t("Targets come from the training days you chose. A day of rest for pain or illness lowers them. If one runs out, you lose nothing and a new one begins.")}
      </p>
    </div>
  );
}

/** One square for each step, or a plain bar when there are too many to count. */
function Meter({ challenge: { done, target, objective } }: { challenge: Challenge }) {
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
      <p className="shrink-0 font-bold tabular-nums">{done} / {target}</p>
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
      <span className="leading-snug">{challenge.complete ? t("Won for this week. See your other challenges.") : t("{objective} for {xp} XP", { objective: numbered(challenge.objective), xp: challenge.xp })}</span>
      <Meter challenge={challenge} />
    </button>
  );
}
