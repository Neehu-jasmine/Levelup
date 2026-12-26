import { call, type Dashboard } from "./api";
import type { Muscle } from "./gym";

export type Advice = "ready" | "easy" | "rest";
export type Sore = Partial<Record<Muscle, 1 | 2>>;
export type Cost =
  | { reason: "sleep"; points: number; minutes: number }
  | { reason: "fatigue"; points: number; fatigue: number }
  | { reason: "sore"; points: number; muscles: Muscle[] }
  | { reason: "hard"; points: number }
  | { reason: "no_break"; points: number; days: number };
export type Pattern =
  | { kind: "short_nights" | "tired_days" | "no_rest_day" | "all_hard"; n: number; of: number }
  | { kind: "always_sore"; n: number; of: number; muscle: Muscle }
  | { kind: "sleep_helps"; bad: number; good: number };
export type RecoveryDay = { day: string; score: number | null; sleep: number | null; fatigue: number | null; effort: number | null; rested: boolean };
export type Recovery = {
  checked: boolean;
  /** Out of 100. Null until the player checks in. */
  score: number | null;
  advice: Advice | null;
  resting: boolean;
  costs: Cost[];
  today: { sleep: number | null; from_phone: boolean; fatigue: number | null; sore: Sore };
  /** Minutes, over the nights of the last week that are known. */
  average_sleep: number | null;
  nights: number;
  trained: number;
  last_rest: number | null;
  patterns: Pattern[];
  /** The last fourteen days, today last. */
  days: RecoveryDay[];
  phone_sleep: string | null;
};
/** What is still theirs when somebody comes back, and the minutes of the three days that lead back in. */
export type Welcome = { last_day: string | null; missions: number; workouts: number; minutes: number; records: number; badges: number; plan: number[] };

const ask = async <T>(path: string, method = "GET", body?: unknown): Promise<T> =>
  (await call(path, { method, ...(body ? { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {}) })).json();

export const getRecovery = () => ask<Recovery>("/recovery");
export const checkIn = (feeling: { sleep_minutes: number | null; fatigue: number; sore: Sore }) => ask<Recovery>("/recovery", "PUT", feeling);
export const forgetRecovery = () => ask<Recovery>("/recovery", "DELETE");
export const lightenMission = () => ask<Dashboard>("/recovery/mission", "POST");
export const getWelcome = () => ask<Welcome>("/comeback");
export const welcomeSeen = () => ask<Dashboard>("/comeback/seen", "POST");
