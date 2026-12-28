import { useMutation, useQueryClient } from "@tanstack/react-query";
import type { IconName } from "@/components/Icon";
import { call, type Dashboard } from "./api";
import { locale, plural, t } from "./text";

export type Kind = "exercise" | "walking" | "water" | "sleep" | "stretching" | "meditation" | "custom";
export type Part = "morning" | "afternoon" | "evening";
export type Difficulty = "easy" | "medium" | "hard";
export type Picture = "star" | "book" | "food" | "sun" | "brush" | "music" | "heart" | "leaf" | "phone" | "broom" | "coin";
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
  part: Part;
  icon: Picture;
  difficulty: Difficulty;
  /** What ticking it off is worth. The app works it out from the amount. */
  xp: number;
  /** Such as 07:30. */
  remind_at: string | null;
  week: { done: number; need: number; full: boolean };
  fresh_start: boolean;
  /** Yesterday's date, while it can still be filled in. */
  yesterday: string | null;
};
export type Today = { day: string; count: number; today: TodaysHabit[]; /** XP for single days, such as {"2026-12-28-<habit>": 5}, and “all” for a complete day. */ earned: Record<string, number> };
/** Days of the week, Monday is 0, or a number of times a week. */
export type Schedule = { days: number[] | null; times: number | null };
export type Habit = TodaysHabit & Schedule & { history: DayState[]; kept: number; note: string };
export type KindRules = { unit: TodaysHabit["unit"]; usual: number; least: number; most: number; part: Part; medium: number; hard: number | null; counted: boolean };
export type Habits = {
  day: string;
  first: string;
  habits: Habit[];
  most_paid: number;
  xp: number;
  quest_xp: Record<Difficulty, number>;
  most_quests: number;
  full_day: { quests: number; xp: number };
  kinds: Record<Kind, KindRules>;
  room: boolean;
};
export type Plan = { name: string; target: number; days?: number[]; times?: number; part: Part; note: string; icon: Picture; remind_at: string | null };
export type MonthDay = {
  day: string;
  state: "done" | "partial" | "missed" | "rest" | "open" | "ahead" | "free";
  done: number;
  asked: number;
  xp: number;
  quests: { id: string; state: DayState }[];
};
export type Month = {
  /** Such as 2026-12. `first` is the month the player joined. */
  month: string;
  first: string;
  today: string;
  days: MonthDay[];
  habits: { id: string; category: Kind; name: string | null; icon: Picture; part: Part }[];
  kept: number;
  asked: number;
  full_days: number;
};
export type Detail = {
  created_on: string;
  days_done: number;
  done: number;
  asked: number;
  best_run: number;
  run: number;
  xp: number;
  weeks: { from: string; done: number; need: number; full: boolean }[];
};

export const PARTS: { value: Part; label: string }[] = [
  { value: "morning", label: "Morning" },
  { value: "afternoon", label: "Afternoon" },
  { value: "evening", label: "Evening" },
];
/** Small letters, because “Easy” already says how a workout felt. The tag starts with a big one. */
export const DIFFICULTY: Record<Difficulty, string> = {
  easy: "easy",
  medium: "medium",
  hard: "hard",
};
export const PICTURES: { value: Picture; label: string }[] = [
  { value: "star", label: "Star" },
  { value: "book", label: "Book" },
  { value: "food", label: "Apple" },
  { value: "sun", label: "Sun" },
  { value: "brush", label: "Toothbrush" },
  { value: "music", label: "Music" },
  { value: "heart", label: "Heart" },
  { value: "leaf", label: "Leaf" },
  { value: "phone", label: "Less phone" },
  { value: "broom", label: "Broom" },
  { value: "coin", label: "Coin" },
];
const DRAWN: Partial<Record<Kind, string>> = { water: "card-drop", walking: "card-shoe", exercise: "card-dumbbell", sleep: "card-moon", stretching: "quest-stretching", meditation: "quest-meditation" };
/** The pixel picture of a quest, from public/art. */
export const pictureOf = (habit: { category: Kind; icon: Picture }) => `/art/${DRAWN[habit.category] ?? `quest-${habit.icon}`}.webp`;

/** The same rule as on the server, for the form. */
export function difficultyOf(rules: KindRules, target: number): Difficulty {
  if (rules.hard && target >= rules.hard) return "hard";
  return target >= rules.medium ? "medium" : "easy";
}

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
export const getMonth = (month: string) => ask<Month>(`/habits/calendar/${month}`);
export const getDetail = (id: string) => ask<Detail>(`/habits/${id}`);
export const addHabit = (category: Kind, plan: Plan) => ask<Dashboard>("/habits", "POST", { category, ...plan });
export const changeHabit = (id: string, plan: Plan) => ask<Dashboard>(`/habits/${id}`, "PUT", plan);
export const removeHabit = (id: string) => ask<Dashboard>(`/habits/${id}`, "DELETE");

type Tick = { day: string; amount: number };
/** True once taps on two habits were under way together, because their answers can come in any order. */
let mixed = false;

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
      // An answer to an earlier tap would undo the later ones, so the last one asks for everything again.
      if (queries.isMutating({ mutationKey: ["tick"] }) > 1) {
        mixed = true;
        return;
      }
      if (mixed) void queries.invalidateQueries({ queryKey: ["dashboard"] });
      else queries.setQueryData(["dashboard"], fresh);
      mixed = false;
      return queries.invalidateQueries({ queryKey: ["habits"] });
    },
    onError: () => queries.invalidateQueries({ queryKey: ["dashboard"] }),
  });
}
