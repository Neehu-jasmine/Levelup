import { useMutation, useQueryClient } from "@tanstack/react-query";
import type { IconName } from "@/components/Icon";
import { call, type Dashboard } from "./api";
import { locale, plural, t } from "./text";

export type Kind = "exercise" | "walking" | "water" | "sleep" | "stretching" | "meditation" | "custom";
export type DayState = "done" | "missed" | "rest" | "open" | "free" | "ahead" | "before";
export type TodaysHabit = {
  id: string;
  category: Kind;
  /** Only a habit of their own has one. */
  name: string | null;
  unit: "workout" | "steps" | "glasses" | "minutes" | "times";
  target: number;
  amount: number;
  state: DayState;
  /** The app sees it by itself, from workouts, counted steps or the Recovery Lab. */
  counted: boolean;
  week: { done: number; need: number; full: boolean };
  fresh_start: boolean;
  /** Yesterday's date, while it can still be filled in. */
  yesterday: string | null;
};
export type Today = { day: string; count: number; today: TodaysHabit[] };
/** Days of the week, Monday is 0, or a number of times a week. */
export type Schedule = { days: number[] | null; times: number | null };
export type Habit = TodaysHabit & Schedule & { history: DayState[]; kept: number };
export type Habits = {
  day: string;
  first: string;
  habits: Habit[];
  most_paid: number;
  xp: number;
  kinds: Record<Kind, { unit: TodaysHabit["unit"]; usual: number; least: number; most: number }>;
  room: boolean;
};
export type Plan = { name: string; target: number; days?: number[]; times?: number };

export const HABITS: { value: Kind; label: string; note: string; icon: IconName }[] = [
  { value: "water", label: "Drink water", note: "Tap once for each glass", icon: "water" },
  { value: "walking", label: "Take a walk", note: "Ticks itself from your counted steps", icon: "steps" },
  { value: "exercise", label: "Exercise", note: "Ticks itself when you finish a mission or a gym workout", icon: "train" },
  { value: "sleep", label: "Sleep enough", note: "Ticks itself from the Recovery Lab", icon: "moon" },
  { value: "stretching", label: "Stretch", note: "A few easy minutes", icon: "stretch" },
  { value: "meditation", label: "Meditate", note: "Sit still and breathe", icon: "calm" },
  { value: "custom", label: "Something of your own", note: "Only you see its name", icon: "pen" },
];
const kindOf = (habit: { category: Kind }) => HABITS.find(({ value }) => value === habit.category)!;
export const iconOf = (habit: { category: Kind }) => kindOf(habit).icon;
/** A name the player wrote is never translated. */
export const nameOf = (habit: { category: Kind; name: string | null }) => habit.name ?? t(kindOf(habit).label);

/** Such as “8 glasses”. Empty when there is nothing to count. */
export function amountOf(unit: TodaysHabit["unit"], n: number) {
  if (unit === "glasses") return plural(n, "{n} glass", "{n} glasses");
  if (unit === "steps") return t("{n} steps", { n: n.toLocaleString(locale()) });
  if (unit === "minutes") return n < 60 ? t("{n} min", { n }) : t("{h} h {m} min", { h: Math.floor(n / 60), m: n % 60 });
  return unit === "times" && n > 1 ? t("{n} times", { n }) : "";
}

const ask = async <T>(path: string, method = "GET", body?: unknown): Promise<T> =>
  (await call(path, { method, ...(body ? { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {}) })).json();

export const getHabits = () => ask<Habits>("/habits");
export const addHabit = (category: Kind, plan: Plan) => ask<Dashboard>("/habits", "POST", { category, ...plan });
export const changeHabit = (id: string, plan: Plan) => ask<Dashboard>(`/habits/${id}`, "PUT", plan);
export const removeHabit = (id: string) => ask<Dashboard>(`/habits/${id}`, "DELETE");

type Tick = { day: string; amount: number };

/** Writes down how much was done on a day. The screen changes at once, so that quick taps add up. */
export function useTick(id: string) {
  const queries = useQueryClient();
  const key = ["tick", id];
  return useMutation({
    mutationKey: key,
    scope: { id: `tick-${id}` },
    mutationFn: (tick: Tick) => ask<Dashboard>(`/habits/${id}/log`, "PUT", tick),
    onMutate: async ({ day, amount }) => {
      await queries.cancelQueries({ queryKey: ["dashboard"] });
      queries.setQueryData<Dashboard>(["dashboard"], (old) => old && {
        ...old,
        habits: {
          ...old.habits,
          today: old.habits.today.map((habit) => habit.id === id && day === old.habits.day
            ? { ...habit, amount, state: amount >= habit.target ? "done" : "open" } : habit),
        },
      });
    },
    onSuccess: (fresh) => {
      // An answer to an earlier tap would undo the later ones for a moment.
      if (queries.isMutating({ mutationKey: key }) > 1) return;
      queries.setQueryData(["dashboard"], fresh);
      return queries.invalidateQueries({ queryKey: ["habits"] });
    },
    onError: () => queries.invalidateQueries({ queryKey: ["dashboard"] }),
  });
}
