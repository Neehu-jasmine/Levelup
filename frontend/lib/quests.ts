import { call, type Challenge, type Dashboard } from "./api";

export type EffectKey = "fireflies" | "petals" | "embers" | "aurora";
export type Effect = { key: EffectKey; name: string; stars: number; earned: boolean };
/** Stars from every quest that was ever won, and what they unlocked. */
export type Collection = {
  stars: number;
  effect: EffectKey | "none";
  effects: Effect[];
  /** Won since the player last looked. */
  won: { title: string; xp: number }[];
  /** Effects that these wins unlocked. */
  unlocked: string[];
};
export type Quest = Omit<Challenge, "period"> & { period: "day" | "week" | "month" };
export type Board = Collection & { quests: Quest[]; resting: boolean };

export const getQuests = async (): Promise<Board> => (await call("/quests")).json();
export const questsSeen = async (): Promise<Dashboard> => (await call("/quests/seen", { method: "POST" })).json();
export const wearEffect = async (effect: EffectKey | "none"): Promise<Dashboard> =>
  (await call("/quests/effect", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ effect }) })).json();
