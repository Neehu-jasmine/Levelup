import { call, type Dashboard, type Rarity } from "./api";
import { plural, t } from "./text";

export type Line = "consistency" | "fitness" | "walking" | "hydration" | "recovery" | "quests" | "special";
export type AchievementCard = {
  key: string;
  line: Line;
  milestone: number;
  number: number;
  title: string;
  rarity: Rarity;
  xp: number;
  /** The day, and the level the player had then. `part` is how far into that level, from 0 to 1. */
  unlocked: { on: string; level: number; part: number } | null;
};
export type Collection = { cards: AchievementCard[]; counts: Record<Line, number> };

export const getCollection = async (): Promise<Collection> => (await call("/achievements")).json();
export const cardsSeen = async (keys: string[]): Promise<Dashboard> =>
  (await call("/achievements/seen", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ keys }) })).json();

export const LINES: { value: Line; label: string }[] = [
  { value: "consistency", label: "Habit streak" },
  { value: "fitness", label: "Fitness" },
  { value: "walking", label: "Walking" },
  { value: "hydration", label: "Hydration" },
  { value: "recovery", label: "Recovery" },
  { value: "quests", label: "Complete days" },
  { value: "special", label: "Special challenges" },
];

/** What a line counts. */
export const ruleOf: Record<Line, () => string> = {
  consistency: () => t("Days in a row on which you did something you planned. Rest and days off never break it."),
  fitness: () => t("Days on which you finished at least half of a workout."),
  walking: () => t("Days on which you reached your step goal or kept your walking habit."),
  hydration: () => t("Days on which you kept your water habit."),
  recovery: () => t("Days on which you kept a sleep, stretching or meditation habit."),
  quests: () => t("Days on which you finished every daily quest, three or more. Sleep isn’t needed for it."),
  special: () => t("Weekly bosses, big weekly and monthly challenges, and comebacks you won."),
};

/** The big line on a card. */
export function headlineOf({ line, milestone: n }: AchievementCard): string {
  if (line === "consistency") return n === 1 ? t("Day one") : t("{n}-day streak", { n });
  if (line === "fitness") return t("{n} training days", { n });
  if (line === "walking") return t("{n} walking days", { n });
  if (line === "hydration") return t("{n} water days", { n });
  if (line === "recovery") return t("{n} recovery days", { n });
  if (line === "quests") return t("{n} complete days", { n });
  return plural(n, "{n} challenge won", "{n} challenges won");
}

export function messageOf({ line, milestone: n }: AchievementCard): string {
  if (line === "consistency") return n === 1 ? t("You finished the first day of your story!") : t("You’ve stayed consistent for {n} days!", { n });
  if (line === "fitness") return t("You’ve trained on {n} days!", { n });
  if (line === "walking") return t("You’ve kept your walks on {n} days!", { n });
  if (line === "hydration") return t("You’ve kept your water habit on {n} days!", { n });
  if (line === "recovery") return t("You’ve looked after your recovery on {n} days!", { n });
  if (line === "quests") return t("You’ve finished every quest on {n} days!", { n });
  return plural(n, "You’ve won a real challenge!", "You’ve won {n} challenges!");
}
