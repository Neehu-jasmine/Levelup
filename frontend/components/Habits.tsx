"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import type { Dashboard } from "@/lib/api";
import { longDay, weekdays } from "@/lib/dates";
import { addHabit, amountOf, changeHabit, type DayState, getHabits, type Habit, type Habits as Numbers, HABITS, type Kind, nameOf, type Plan, removeHabit, type TodaysHabit, useTick } from "@/lib/habits";
import { plural, t } from "@/lib/text";
import { AvatarFigure } from "./Avatar";
import { Choices, Ticks } from "./Choices";
import { HabitRow } from "./HabitRow";
import { Icon } from "./Icon";
import { Shell, type Tab } from "./Shell";
import { Stepper } from "./Stepper";

const EVERY_DAY = [0, 1, 2, 3, 4, 5, 6];
const PLANS = [
  { value: "days", label: "On certain days" },
  { value: "times", label: "A number of times a week" },
];
/** What one tap changes, and what the number is called. */
const AMOUNTS: Partial<Record<Numbers["kinds"][Kind]["unit"], { step: number; label: string }>> = {
  steps: { step: 500, label: "Steps a day" },
  glasses: { step: 1, label: "Glasses a day" },
  minutes: { step: 5, label: "Minutes a day" },
  times: { step: 1, label: "Times a day" },
};

/** The player's habits: today, the last four weeks, and adding, changing and removing them. */
export function Habits({ data, onTab, onBack }: { data: Dashboard; onTab: (tab: Tab) => void; onBack: () => void }) {
  const { data: numbers, error, refetch } = useQuery({ queryKey: ["habits"], queryFn: getHabits });
  const [open, setOpen] = useState<Kind | string | null>(null); // a kind to add, or the id of a habit to change
  const close = () => setOpen(null);
  return (
    <Shell data={data} tab="habits" onTab={onTab} onBack={onBack} stage={<AvatarFigure avatar={data.player.avatar} tier={data.progress.tier} />}>
      <div className="relative z-10 -mt-6 grid gap-7 lg:mt-0">
        <section className="slate grid gap-2 p-6">
          <h1 className="font-pixel text-3xl leading-tight font-bold">{t("Habits")}</h1>
          <p className="leading-snug">{t("Small things you want to do most weeks. Miss a day and nothing is lost: your rival never scores here.")}</p>
        </section>
        {!numbers ? (
          <section className="slate grid justify-items-start gap-5 p-6">
            <p role={error ? "alert" : undefined} className="text-lg">{error?.message ?? t("Opening your habits.")}</p>
            {error && <button type="button" onClick={() => refetch()} className="stone-key mx-1 mb-2">{t("Try again")}</button>}
          </section>
        ) : (
          <>
            {numbers.habits.map((habit) => open === habit.id
              ? <PlanForm key={habit.id} numbers={numbers} kind={habit.category} habit={habit} onDone={close} />
              : <Card key={habit.id} habit={habit} today={data.habits.today.find(({ id }) => id === habit.id) ?? habit} numbers={numbers} onTab={onTab} onChange={() => setOpen(habit.id)} />)}
            {numbers.kinds[open as Kind]
              ? <PlanForm key={open} numbers={numbers} kind={open as Kind} onDone={close} />
              : <Add numbers={numbers} onPick={setOpen} />}
            {numbers.habits.length > 0 && <Rules numbers={numbers} />}
          </>
        )}
      </div>
    </Shell>
  );
}

/** `today` comes from the home screen's numbers, which change at the first tap. */
function Card({ habit, today, numbers, onTab, onChange }: { habit: Habit; today: TodaysHabit; numbers: Numbers; onTab: (tab: Tab) => void; onChange: () => void }) {
  const tick = useTick(habit.id);
  const { week, yesterday } = habit;
  return (
    <section aria-label={nameOf(habit)} className="slate grid gap-4 p-5">
      <HabitRow habit={today} day={numbers.day} onGo={onTab} />
      {yesterday && (
        <button type="button" disabled={tick.isPending} onClick={() => tick.mutate({ day: yesterday, amount: habit.target })} className="min-h-11 justify-self-start font-bold underline underline-offset-4">{t("I did it yesterday too")}</button>
      )}
      <History habit={habit} numbers={numbers} />
      <p className="leading-snug">
        <span className="font-bold">{t("This week: {done} of {need}.", { done: week.done, need: week.need })}</span>{" "}
        {week.full ? t("You kept it.") : ""} <span className="text-[var(--soft)]">{planOf(habit)}</span>
      </p>
      <div className="flex flex-wrap items-center gap-x-6">
        <button type="button" onClick={onChange} className="min-h-11 font-bold underline underline-offset-4">{t("Change this habit")}</button>
        <Remove habit={habit} />
      </div>
      <p role="alert" className="font-bold empty:hidden">{tick.error?.message}</p>
    </section>
  );
}

function planOf({ days, times }: Habit) {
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
function History({ habit, numbers }: { habit: Habit; numbers: Numbers }) {
  return (
    <div className="grid gap-1.5">
      <div role="img" aria-label={t("{name}: done on {n} of the days since {date}", { name: nameOf(habit), n: habit.kept, date: longDay(numbers.first) })} className="grid grid-cols-7 gap-1.5 text-center">
        {weekdays().map((day) => <span key={day} className="truncate text-xs text-[var(--soft)]">{day}</span>)}
        {habit.history.map((state, n) => (
          <span key={n} className={`grid h-7 place-items-center ${LOOKS[state]}`}>
            {state === "done" ? <Icon name="check" className="size-4" /> : state === "rest" ? <Icon name="moon" className="size-4 opacity-70" /> : null}
          </span>
        ))}
      </div>
    </div>
  );
}

function Remove({ habit }: { habit: Habit }) {
  const [sure, setSure] = useState(false);
  const { mutate, isPending, error } = useSaved(() => removeHabit(habit.id), () => {});
  if (!sure) return <button type="button" onClick={() => setSure(true)} className="min-h-11 text-[var(--soft)] underline underline-offset-4">{t("Remove this habit")}</button>;
  return (
    <span role="group" aria-label={t("Remove this habit")} className="flex flex-wrap items-center gap-x-5">
      <button type="button" disabled={isPending} onClick={() => mutate()} className="min-h-11 font-bold text-[#ffb3a3] underline underline-offset-4">{t("Yes, remove it")}</button>
      <button type="button" autoFocus onClick={() => setSure(false)} className="min-h-11 font-bold underline underline-offset-4">{t("Keep it")}</button>
      <span role="alert" className="font-bold empty:hidden">{error?.message}</span>
    </span>
  );
}

function useSaved<T = void>(send: (value: T) => Promise<Dashboard>, onDone: () => void) {
  const queries = useQueryClient();
  return useMutation({
    mutationFn: send,
    onSuccess: async (fresh) => {
      queries.setQueryData(["dashboard"], fresh);
      await queries.invalidateQueries({ queryKey: ["habits"] });
      onDone();
    },
  });
}

function Add({ numbers, onPick }: { numbers: Numbers; onPick: (kind: Kind) => void }) {
  if (!numbers.room) return null;
  const free = HABITS.filter(({ value }) => value === "custom" || !numbers.habits.some(({ category }) => category === value));
  return (
    <section aria-labelledby="add" className="slate grid gap-4 p-6">
      <h2 id="add" className="font-pixel text-2xl leading-tight font-bold">{numbers.habits.length ? t("Add another habit") : t("Pick your first habit")}</h2>
      <div className="grid gap-3.5 sm:grid-cols-2">
        {free.map(({ value, label, note, icon }) => (
          <button key={value} type="button" onClick={() => onPick(value)} className="chip flex min-h-16 items-center gap-3 px-4 py-2.5 text-left">
            <Icon name={icon} className="size-6 shrink-0 text-[var(--accent)]" />
            <span className="grid"><span className="leading-tight font-bold">{t(label)}</span><span className="text-sm leading-snug text-[var(--soft)]">{t(note)}</span></span>
          </button>
        ))}
      </div>
    </section>
  );
}

function PlanForm({ numbers, kind, habit, onDone }: { numbers: Numbers; kind: Kind; habit?: Habit; onDone: () => void }) {
  const { unit, usual, least, most } = numbers.kinds[kind];
  const [name, setName] = useState(habit?.name ?? "");
  const [by, setBy] = useState(habit?.times ? "times" : "days");
  const [days, setDays] = useState(habit?.days ?? EVERY_DAY);
  const [times, setTimes] = useState(habit?.times ?? 3);
  const [target, setTarget] = useState(habit?.target ?? usual);
  const save = useSaved((plan: Plan) => (habit ? changeHabit(habit.id, plan) : addHabit(kind, plan)), onDone);
  const amount = AMOUNTS[unit];
  // One minute can be a start too, so below five the steps are smaller.
  const step = kind === "sleep" ? 30 : unit === "minutes" && target < 5 ? 1 : amount?.step;
  const missing = kind === "custom" && !name.trim() ? t("Give your habit a name.") : by === "days" && !days.length ? t("Pick at least one day.") : "";

  function submit(event: FormEvent) {
    event.preventDefault();
    save.mutate({ name: kind === "custom" ? name : "", target, ...(by === "days" ? { days } : { times }) });
  }
  return (
    <form onSubmit={submit} aria-label={nameOf({ category: kind, name: null })} className="slate grid gap-6 p-6">
      <h2 className="font-pixel text-2xl leading-tight font-bold">{habit ? nameOf(habit) : t(HABITS.find(({ value }) => value === kind)!.label)}</h2>
      {kind === "custom" && (
        <label className="grid gap-2 text-lg font-bold">
          {t("What do you want to do?")}
          <input autoFocus value={name} onChange={(event) => setName(event.target.value)} maxLength={40} autoComplete="off" className="field" />
          <span className="text-sm font-normal text-[var(--soft)]">{t("Your mentor never sees this name.")}</span>
        </label>
      )}
      <Choices legend={t("When?")} name="by" options={PLANS} value={by} onChange={setBy} columns={2} />
      {by === "days" ? (
        <fieldset>
          <legend className="mb-2 text-lg font-bold">{t("Which days?")}</legend>
          <Ticks className="flex flex-wrap gap-3.5" options={weekdays().map((label, day) => ({ value: day, label }))} value={days} onChange={setDays} />
        </fieldset>
      ) : <Stepper label={t("Times a week")} value={times} onChange={setTimes} min={1} max={7} />}
      {amount && (
        <div className="grid gap-2">
          <Stepper label={t(amount.label)} value={target} onChange={setTarget} step={step} min={least} max={most} />
          {kind === "sleep" && <p className="text-[var(--soft)]">{amountOf("minutes", target)}</p>}
        </div>
      )}
      <div className="flex flex-wrap items-center gap-6">
        <button disabled={Boolean(missing) || save.isPending} className="gold-key gold-key-small mx-1 mb-2 disabled:opacity-60">{save.isPending ? t("Saving") : habit ? t("Save changes") : t("Start this habit")}</button>
        <button type="button" onClick={onDone} className="min-h-11 font-bold underline underline-offset-4">{t("Cancel")}</button>
      </div>
      {habit && <p className="-mt-3 text-sm leading-snug text-[var(--soft)]">{t("Changes count from today. The days before stay as they were.")}</p>}
      <p role="alert" className="font-bold empty:hidden">{missing && name ? missing : by === "days" && !days.length ? missing : save.error?.message}</p>
    </form>
  );
}

const Rules = ({ numbers }: { numbers: Numbers }) => (
  <section className="grid gap-2 px-1 leading-snug text-[var(--soft)]">
    <p>{t("A habit you keep for a whole week, on three days or more, earns {xp} XP, for up to {n} habits a week.", { xp: numbers.xp, n: numbers.most_paid })}</p>
    <p>{t("Exercise and walking already earn XP from the workout and the steps. Sleep earns none, so there’s no reason to be anything but honest.")}</p>
    <p>{t("Your mentor knows your habits, but never sees a name you wrote yourself.")}</p>
  </section>
);
