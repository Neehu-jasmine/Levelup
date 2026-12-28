"use client";

import type { ReactNode } from "react";
import { amountOf, iconOf, nameOf, type TodaysHabit, useTick } from "@/lib/habits";
import { t } from "@/lib/text";
import { Icon, type IconName } from "./Icon";
import type { Tab } from "./Shell";

/** Where the things that tick themselves are done. */
export const DONE_AT: Partial<Record<TodaysHabit["category"], Tab>> = { exercise: "train", walking: "steps", sleep: "recovery" };

/** The square at the end of a line: a tick, a moon on a rest day, or nothing yet. */
export function Mark({ done, rest = false }: { done: boolean; rest?: boolean }) {
  return (
    <span aria-hidden className={`grid size-11 shrink-0 place-items-center ${done ? "bg-[var(--accent)] text-[var(--on-accent)]" : "bg-[#0006]"} shadow-[inset_0_0_0_2px_var(--edge)]`}>
      {done ? <Icon name="check" /> : rest ? <Icon name="moon" className="size-5 opacity-70" /> : null}
    </span>
  );
}

export function Line({ icon, title, note, children }: { icon: IconName; title: string; note?: ReactNode; children: ReactNode }) {
  return (
    <span className="flex items-center gap-3 py-2 text-left">
      <Icon name={icon} className="size-6 shrink-0 text-[var(--accent)]" />
      <span className="grid min-w-0 grow">
        <span className="leading-tight font-bold break-words">{title}</span>
        {note && <span className="text-sm leading-snug text-[var(--soft)]">{note}</span>}
      </span>
      {children}
    </span>
  );
}

/** One habit today, with the way to tick it off. */
export function HabitRow({ habit, day, onGo }: { habit: TodaysHabit; day: string; onGo: (tab: Tab) => void }) {
  const tick = useTick(habit.id);
  const { unit, target, amount, state } = habit;
  const name = nameOf(habit);
  const done = state === "done";
  const rest = state === "rest";
  const counting = unit === "glasses" || (unit === "times" && target > 1);
  const whole = amountOf(unit, target);
  const note = rest ? t("Rest day, so nothing is asked of you")
    : habit.fresh_start ? t("A fresh start today. One small step is enough.")
      : counting || (habit.counted && amount > 0 && unit !== "workout") ? t("{done} of {total}", { done: unit === "minutes" ? amountOf(unit, amount) : amount, total: whole })
        : whole;
  const line = (end: ReactNode) => <Line icon={iconOf(habit)} title={name} note={note}>{end}</Line>;
  const set = (next: number) => tick.mutate({ day, amount: next });

  const place = DONE_AT[habit.category];
  const row = place ? (
    <button type="button" onClick={() => onGo(place)} className="w-full">
      {line(<Mark done={done} rest={rest} />)}
      <span className="sr-only">{done ? t("Done for today") : t("Not done yet")}</span>
    </button>
  ) : counting ? line(
    <span role="group" aria-label={name} className="flex shrink-0 items-center gap-1.5">
      <button type="button" aria-label={t("Less")} disabled={amount === 0} onClick={() => set(amount - 1)} className="size-11 bg-[#0006] font-pixel text-2xl font-bold shadow-[inset_0_0_0_2px_var(--edge)] disabled:opacity-30">−</button>
      <button type="button" aria-label={t("More")} disabled={amount >= 100} onClick={() => set(amount + 1)} className={`grid size-11 place-items-center font-pixel text-2xl font-bold shadow-[inset_0_0_0_2px_var(--edge)] ${done ? "bg-[var(--accent)] text-[var(--on-accent)]" : "bg-[#fff2]"}`}>
        {done ? <Icon name="check" /> : "+"}
      </button>
    </span>,
  ) : (
    <button type="button" aria-pressed={done} onClick={() => set(done ? 0 : target)} className="w-full">{line(<Mark done={done} rest={rest} />)}</button>
  );
  return (
    <>
      {row}
      <p role="alert" className="font-bold empty:hidden">{tick.error?.message}</p>
    </>
  );
}
