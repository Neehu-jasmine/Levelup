"use client";

import { useQuery } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import type { Dashboard } from "@/lib/api";
import { longDay, shortDay, weekdays } from "@/lib/dates";
import { amountOf, type DayState, getDetail, type Habit, type Habits, nameOf, PARTS, removeHabit } from "@/lib/habits";
import { clock } from "@/lib/reminders";
import { plural, t } from "@/lib/text";
import { useSaved } from "./HabitForm";
import { Icon } from "./Icon";
import { DifficultyTag, QuestPicture } from "./QuestCard";

/** Everything about one quest, in a window over the page. */
export function HabitDetail({ data, habit, numbers, onEdit, onClose }: { data: Dashboard; habit: Habit; numbers: Habits; onEdit: () => void; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const { data: facts, error } = useQuery({ queryKey: ["habits", "detail", habit.id], queryFn: () => getDetail(habit.id) });
  useEffect(() => dialog.current!.showModal(), []);
  const { week } = habit;
  const name = nameOf(habit);
  const goal = amountOf(habit.unit, habit.target);
  return (
    <dialog
      ref={dialog}
      data-world={data.player.universe}
      aria-labelledby="quest"
      onClose={onClose}
      onClick={(event) => event.target === event.currentTarget && event.currentTarget.close()}
      className="slate m-auto max-h-[94dvh] min-h-0! w-[min(31rem,calc(100vw-1.5rem))] backdrop:bg-black/80"
    >
      <div className="grid gap-6 p-5 sm:p-7">
        <header className="flex items-start gap-4">
          <span className="quest-slot grid size-20 shrink-0 place-items-center"><QuestPicture habit={habit} className="size-15" /></span>
          <div className="grid min-w-0 grow gap-2">
            <h2 id="quest" className="font-pixel text-2xl leading-tight font-bold break-words">{name}</h2>
            <p className="flex flex-wrap gap-1.5">
              <span className="quest-tag">{t(PARTS.find(({ value }) => value === habit.part)!.label)}</span>
              <DifficultyTag level={habit.difficulty} />
              {habit.xp > 0 && <span className="quest-tag">+{habit.xp} XP</span>}
            </p>
          </div>
          <button type="button" autoFocus aria-label={t("Close")} onClick={() => dialog.current!.close()} className="quest-key shrink-0 font-pixel text-2xl">×</button>
        </header>
        {habit.note && <p className="text-lg leading-snug break-words">{habit.note}</p>}
        <section className="grid gap-2">
          <h3 className="font-pixel text-xl font-bold">{t("This week")}</h3>
          <span aria-hidden className="flex gap-1.5">{Array.from({ length: week.need }, (_, n) => <i key={n} className={`stone grow ${n < week.done ? "stone-lit" : ""}`} />)}</span>
          <p className="leading-snug">
            <span className="font-bold">{t("This week: {done} of {need}.", { done: week.done, need: week.need })}</span>{" "}
            {week.full ? t("You kept it.") : ""} <span className="text-[var(--soft)]">{planOf(habit)} {goal}</span>
          </p>
        </section>
        {facts ? (
          <>
            <dl className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
              <Fact label={t("Consistency")} value={facts.asked ? `${Math.round((facts.done / facts.asked) * 100)}%` : "–"} />
              <Fact label={t("Days in a row")} value={facts.run} />
              <Fact label={t("Best run")} value={facts.best_run} />
              <Fact label={t("XP earned")} value={facts.xp} />
            </dl>
            <p className="-mt-3 text-sm leading-snug text-[var(--soft)]">{plural(facts.days_done, "Done on {n} day since {date}.", "Done on {n} days since {date}.", { date: longDay(facts.created_on) })} {t("Rest days never lower these numbers.")}</p>
            {facts.weeks.length > 1 && (
              <section className="grid gap-2">
                <h3 className="font-pixel text-xl font-bold">{t("Week by week")}</h3>
                <ul className="flex h-28 items-end gap-2">
                  {facts.weeks.map((one) => (
                    <li key={one.from} aria-label={`${longDay(one.from)}: ${t("{done} of {total}", { done: one.done, total: one.need })}`} className="grid h-full min-w-0 flex-1 grid-rows-[1fr_auto] gap-1 text-center">
                      <span className="stone relative !h-full"><i className={`absolute inset-x-0 bottom-0 ${one.full ? "bg-[var(--accent)]" : "bg-[var(--edge)]"}`} style={{ height: `${one.need ? (one.done / one.need) * 100 : 0}%` }} /></span>
                      <span className="truncate text-[.7rem] text-[var(--soft)]">{shortDay(one.from)}</span>
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </>
        ) : <p role={error ? "alert" : undefined}>{error?.message ?? t("Counting your days.")}</p>}
        <section className="grid gap-2">
          <h3 className="font-pixel text-xl font-bold">{t("The last four weeks")}</h3>
          <History habit={habit} numbers={numbers} />
        </section>
        <p className="flex items-center gap-2.5 leading-snug"><Icon name="phone" className="size-5 shrink-0 text-[var(--accent)]" />{habit.remind_at ? t("Reminder at {time}", { time: clock(habit.remind_at) }) : t("No reminder")}</p>
        <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
          <button type="button" onClick={onEdit} className="gold-key gold-key-small mx-1 mb-2">{t("Change this habit")}</button>
          <Remove habit={habit} onDone={() => dialog.current?.close()} />
        </div>
      </div>
    </dialog>
  );
}

const Fact = ({ label, value }: { label: string; value: string | number }) => (
  <div className="quest-slot flex flex-col-reverse justify-end px-2 py-2.5 text-center">
    <dt className="text-xs leading-tight text-[var(--soft)]">{label}</dt>
    <dd className="font-pixel text-2xl leading-tight font-bold">{value}</dd>
  </div>
);

export function planOf({ days, times }: Habit) {
  if (times) return plural(times, "Planned once a week.", "Planned {n} times a week.");
  if (days!.length === 7) return t("Planned for every day.");
  const names = weekdays();
  return t("Planned for {days}.", { days: days!.map((day) => names[day]).join(", ") });
}

const LOOKS: Record<DayState, string> = {
  done: "bg-[var(--accent)] text-[var(--on-accent)]",
  open: "shadow-[inset_0_0_0_3px_var(--accent)]",
  missed: "bg-[#fff2]",
  rest: "bg-[#0006]",
  free: "bg-[#0004]",
  ahead: "shadow-[inset_0_0_0_1px_#fff2]",
  before: "shadow-[inset_0_0_0_1px_#fff2]",
};

/** Four weeks from Monday to Sunday, this week last. */
function History({ habit, numbers }: { habit: Habit; numbers: Habits }) {
  return (
    <div role="img" aria-label={t("{name}: done on {n} of the days since {date}", { name: nameOf(habit), n: habit.kept, date: longDay(numbers.first) })} className="grid grid-cols-7 gap-1.5 text-center">
      {weekdays().map((day) => <span key={day} className="truncate text-xs text-[var(--soft)]">{day}</span>)}
      {habit.history.map((state, n) => (
        <span key={n} className={`grid h-7 place-items-center ${LOOKS[state]}`}>
          {state === "done" ? <Icon name="check" className="size-4" /> : state === "rest" ? <Icon name="moon" className="size-4 opacity-70" /> : null}
        </span>
      ))}
    </div>
  );
}

function Remove({ habit, onDone }: { habit: Habit; onDone: () => void }) {
  const [sure, setSure] = useState(false);
  const { mutate, isPending, error } = useSaved(() => removeHabit(habit.id), onDone);
  if (!sure) return <button type="button" onClick={() => setSure(true)} className="min-h-11 text-[var(--soft)] underline underline-offset-4">{t("Remove this habit")}</button>;
  return (
    <span role="group" aria-label={t("Remove this habit")} className="flex flex-wrap items-center gap-x-5">
      <button type="button" disabled={isPending} onClick={() => mutate()} className="min-h-11 font-bold text-[#ffb3a3] underline underline-offset-4">{t("Yes, remove it")}</button>
      <button type="button" autoFocus onClick={() => setSure(false)} className="min-h-11 font-bold underline underline-offset-4">{t("Keep it")}</button>
      <span role="alert" className="font-bold empty:hidden">{error?.message}</span>
    </span>
  );
}
