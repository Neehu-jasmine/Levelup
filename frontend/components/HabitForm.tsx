"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import type { Dashboard } from "@/lib/api";
import { weekdays } from "@/lib/dates";
import { addHabit, amountOf, changeHabit, difficultyOf, type Habit, type Habits, HABITS, type Kind, nameOf, type Part, PARTS, type Picture, PICTURES, type Plan } from "@/lib/habits";
import { useReminders } from "@/lib/reminders";
import { t } from "@/lib/text";
import { Choices, Ticks } from "./Choices";
import { DifficultyTag, QuestPicture } from "./QuestCard";
import { Stepper } from "./Stepper";

const EVERY_DAY = [0, 1, 2, 3, 4, 5, 6];
const PLANS = [
  { value: "days", label: "On certain days" },
  { value: "times", label: "A number of times a week" },
];
/** What one tap changes, and what the number is called. */
const AMOUNTS: Partial<Record<Habits["kinds"][Kind]["unit"], { step: number; label: string }>> = {
  steps: { step: 500, label: "Steps a day" },
  glasses: { step: 1, label: "Glasses a day" },
  minutes: { step: 5, label: "Minutes a day" },
  times: { step: 1, label: "Times a day" },
};
const USUAL_TIME: Record<Part, string> = { morning: "07:30", afternoon: "13:00", evening: "20:00" };

export function useSaved<T = void>(send: (value: T) => Promise<Dashboard>, onDone: () => void) {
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

/** The parts of the day in which this kind can still be added. What the app counts fits only once. */
export function freeParts(numbers: Habits, kind: Kind, but?: string) {
  if (kind === "custom") return PARTS;
  const taken = numbers.habits.filter(({ category, id }) => category === kind && id !== but);
  if (numbers.kinds[kind].counted) return taken.length ? [] : PARTS;
  return PARTS.filter(({ value }) => !taken.some(({ part }) => part === value));
}

/** Makes a quest, or changes one. */
export function HabitForm({ numbers, kind, habit, onDone }: { numbers: Habits; kind: Kind; habit?: Habit; onDone: () => void }) {
  const rules = numbers.kinds[kind];
  const { unit, usual, least, most } = rules;
  const parts = freeParts(numbers, kind, habit?.id);
  const [name, setName] = useState(habit?.name ?? "");
  const [icon, setIcon] = useState<Picture>(habit?.icon ?? "star");
  const [part, setPart] = useState<Part>(habit?.part ?? (parts.find(({ value }) => value === rules.part) ?? parts[0]).value);
  const [note, setNote] = useState(habit?.note ?? "");
  const [by, setBy] = useState(habit?.times ? "times" : "days");
  const [days, setDays] = useState(habit?.days ?? EVERY_DAY);
  const [times, setTimes] = useState(habit?.times ?? 3);
  const [target, setTarget] = useState(habit?.target ?? usual);
  const [remind, setRemind] = useState(habit?.remind_at ?? null);
  const save = useSaved((plan: Plan) => (habit ? changeHabit(habit.id, plan) : addHabit(kind, plan)), onDone);
  const amount = AMOUNTS[unit];
  // One minute can be a start too, so below five the steps are smaller.
  const step = kind === "sleep" ? 30 : unit === "minutes" && target < 5 ? 1 : amount?.step;
  const missing = kind === "custom" && !name.trim() ? t("Give your habit a name.") : by === "days" && !days.length ? t("Pick at least one day.") : "";
  const level = difficultyOf(rules, target);

  function submit(event: FormEvent) {
    event.preventDefault();
    save.mutate({ name: kind === "custom" ? name : "", target, part, note, icon, remind_at: remind || null, ...(by === "days" ? { days } : { times }) });
  }
  return (
    <form onSubmit={submit} aria-label={nameOf({ category: kind, name: null })} className="slate grid gap-6 p-5 sm:p-6">
      <h2 className="flex items-center gap-4 font-pixel text-2xl leading-tight font-bold">
        <span className="quest-slot grid size-16 shrink-0 place-items-center"><QuestPicture habit={{ category: kind, icon }} /></span>
        {habit ? nameOf(habit) : t(HABITS.find(({ value }) => value === kind)!.label)}
      </h2>
      {kind === "custom" && (
        <>
          <label className="grid gap-2 text-lg font-bold">
            {t("What do you want to do?")}
            <input autoFocus value={name} onChange={(event) => setName(event.target.value)} maxLength={40} autoComplete="off" className="field" />
          </label>
          <fieldset>
            <legend className="mb-2 text-lg font-bold">{t("Pick a picture")}</legend>
            <div className="flex flex-wrap gap-3">
              {PICTURES.map((one) => (
                <label key={one.value} className="grid">
                  <input type="radio" name="icon" aria-label={t(one.label)} className="peer sr-only" checked={one.value === icon} onChange={() => setIcon(one.value)} />
                  <span className="chip pick grid size-14 place-items-center peer-focus-visible:outline-3 peer-focus-visible:outline-offset-4"><QuestPicture habit={{ category: "custom", icon: one.value }} className="size-10" /></span>
                </label>
              ))}
            </div>
          </fieldset>
        </>
      )}
      <Choices legend={t("Time of day")} name="part" options={parts} value={part} onChange={setPart} columns={3} />
      <label className="grid gap-2 text-lg font-bold">
        {t("Description, if you like")}
        <textarea value={note} onChange={(event) => setNote(event.target.value)} maxLength={200} rows={2} className="field py-3 leading-snug" />
        <span className="text-sm font-normal text-[var(--soft)]">{t("Your mentor never sees a name or description you write.")}</span>
      </label>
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
      <section aria-label={t("Reward")} className="quest-slot grid gap-1.5 p-4">
        <p className="flex flex-wrap items-center gap-2 text-lg font-bold">{t("Reward")} <DifficultyTag level={level} /> {!rules.counted && <span className="quest-tag quest-paid">+{numbers.quest_xp[level]} XP</span>}</p>
        <p className="text-sm leading-snug text-[var(--soft)]">
          {kind === "sleep" ? t("Sleep earns no XP, so there’s no reason to be anything but honest.")
            : rules.counted ? t("This already earns XP from your workouts and steps.")
              : t("The game sets the reward from the amount, so it’s fair for everybody.")}
        </p>
      </section>
      <RemindMe time={remind} usual={USUAL_TIME[part]} onChange={setRemind} />
      <div className="flex flex-wrap items-center gap-6">
        <button disabled={Boolean(missing) || save.isPending} className="gold-key gold-key-small mx-1 mb-2 disabled:opacity-60">{save.isPending ? t("Saving") : habit ? t("Save changes") : t("Start this habit")}</button>
        <button type="button" onClick={onDone} className="min-h-11 font-bold underline underline-offset-4">{t("Cancel")}</button>
      </div>
      {habit && <p className="-mt-3 text-sm leading-snug text-[var(--soft)]">{t("Changes count from today. The days before stay as they were.")}</p>}
      <p role="alert" className="font-bold empty:hidden">{missing && name ? missing : by === "days" && !days.length ? missing : save.error?.message}</p>
    </form>
  );
}

/** The time of one habit's reminder, and a way to allow notifications when this device has none yet. */
function RemindMe({ time, usual, onChange }: { time: string | null; usual: string; onChange: (time: string | null) => void }) {
  const { data: plan, able, here, turnOn } = useReminders();
  return (
    <section aria-label={t("Reminder")} className="grid gap-3">
      <label className="flex min-h-11 items-center gap-3 text-lg font-bold">
        <input type="checkbox" checked={time !== null} onChange={(event) => onChange(event.target.checked ? usual : null)} className="size-6 accent-[#ffc53d]" />
        {t("Remind me about this quest")}
      </label>
      {time !== null && (
        <>
          <input type="time" required aria-label={t("Reminder time")} value={time} onChange={(event) => onChange(event.target.value)} className="field max-w-48" />
          <p className="text-sm leading-snug text-[var(--soft)]">{t("It comes only on days when this quest is open. Never once it’s done, and never on a rest day.")}</p>
          {plan && !here && able === "yes" && (
            <div className="grid justify-items-start gap-2">
              <p className="leading-snug">{t("Notifications are off on this device. Turning them on also brings your mentor’s workout reminders, which you can change in Settings.")}</p>
              <button type="button" disabled={turnOn.isPending} onClick={() => turnOn.mutate(plan.hour)} className="stone-key mx-1 mb-2">{t("Turn notifications on")}</button>
              <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{turnOn.error?.message}</p>
            </div>
          )}
          {able && able !== "yes" && <p className="leading-snug">{t("This browser can’t show notifications right now. Settings says what to do.")}</p>}
        </>
      )}
    </section>
  );
}
