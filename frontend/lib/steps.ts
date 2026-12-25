import { call } from "./api";

export type StepDay = { day: string; count: number; goal: number; met: boolean; rested: boolean };
export type Steps = {
  count: number;
  /** Zero until the player picks one. */
  goal: number;
  met: boolean;
  /** Resting today, so nothing is asked for. */
  paused: boolean;
  /** The number was typed in, so it earns nothing. */
  typed: boolean;
  suggested: number;
  goal_tomorrow: number | null;
  km: number;
  kcal: number;
  xp: number;
  streak: number;
  best_streak: number;
  walk: { done: number; target: number; xp: number };
  week: { done: number; target: number; complete: boolean; xp: number };
  /** The last thirty days, today last. */
  days: StepDay[];
  average: number;
  goals_met: number;
  phone: { linked_at: string; last_sync: string | null; problem: "permission" | "unavailable" | "update" | "failed" | null } | null;
};

const ask = async <T>(path: string, method = "GET", body?: unknown): Promise<T> =>
  (await call(`/steps${path}`, { method, ...(body ? { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {}) })).json();

export const getSteps = () => ask<Steps>("");
export const setGoal = (goal: number) => ask<Steps>("/goal", "PUT", { goal });
export const typeSteps = (count: number) => ask<Steps>("/typed", "PUT", { count });
export const startWalk = async () => (await ask<{ id: string }>("/walk", "POST")).id;
export const endWalk = (id: string, count: number) => ask<Steps>(`/walk/${id}`, "POST", { count });
export const getCode = async () => (await ask<{ code: string }>("/code", "POST")).code;
export const unlinkPhone = () => ask<Steps>("/phone", "DELETE");
export const forgetSteps = () => ask<Steps>("", "DELETE");

const FASTEST = 280;
const SLOWEST = 1500;
const RHYTHM = 6;
const PUSH = 1.1;

/**
 * Finds steps in what the motion sensor feels. A step is a push well above gravity, and pushes only
 * count once six of them come one after another, so picking the phone up is not a walk.
 */
export class StepCounter {
  count = 0;
  private gravity = 9.81;
  private smooth = 0;
  private raised = false;
  private last = -Infinity;
  private row = 0;

  /** Takes the acceleration with gravity in m/s², and the time in milliseconds. */
  feel(x: number, y: number, z: number, at: number) {
    const force = Math.hypot(x, y, z);
    this.gravity += (force - this.gravity) * 0.02;
    this.smooth += (force - this.gravity - this.smooth) * 0.35;
    if (this.smooth < 0.2) this.raised = false;
    if (this.raised || this.smooth < PUSH) return;
    this.raised = true;
    const since = at - this.last;
    if (since < FASTEST) return;
    this.last = at;
    this.row = since > SLOWEST ? 1 : this.row + 1;
    if (this.row === RHYTHM) this.count += RHYTHM;
    else if (this.row > RHYTHM) this.count += 1;
  }
}

type AsksFirst = { requestPermission?: () => Promise<"granted" | "denied"> };

/** iPhones ask before a page may feel movement. Call it inside a tap. */
export async function mayFeel(): Promise<boolean> {
  if (typeof DeviceMotionEvent === "undefined") return false;
  const { requestPermission } = DeviceMotionEvent as unknown as AsksFirst;
  if (!requestPermission) return true;
  return (await requestPermission().catch(() => "denied")) === "granted";
}
