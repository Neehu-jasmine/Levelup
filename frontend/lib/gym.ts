import { call, type Dashboard } from "./api";
import type { MusicChange } from "./music";
import type { Advice, Sore } from "./recovery";

export type Focus = "muscle" | "fat_loss" | "strength" | "endurance" | "general";
export type Kit = "dumbbells" | "barbell" | "bench" | "machines" | "bands" | "bar";
export type Station =
  | "dumbbells" | "barbell" | "rack" | "bench" | "cables" | "lat_pulldown" | "chest_press"
  | "shoulder_press" | "leg_press" | "leg_extension" | "leg_curl" | "bar" | "bands";
/** `busy` has the time until which each taken piece counts as taken. */
export type Stations = { there: Station[]; busy: Partial<Record<Station, string>>; ticked: boolean };
export type Muscle = "chest" | "back" | "shoulders" | "arms" | "legs" | "glutes" | "core";
export type Split = "auto" | "full_body" | "upper_lower" | "push_pull_legs";

/** The answers of the fitness interview. */
export type Profile = {
  age: number;
  weight_kg: number | null;
  focus: Focus;
  lifted: "never" | "some" | "years";
  place: "gym" | "home";
  equipment: Kit[];
  targets: Muscle[];
  split: Split;
  minutes: number;
};
export type Answers = Profile & { training_days: number[]; limits: string[] };

/** `low` to `high` is the range of repetitions, or of seconds for an exercise that is held. */
export type Planned = { name: string; sets: number; low: number; high: number; rest: number };
export type PlanDay = { key: string; name: string; exercises: Planned[] };
export type Why = "first" | "up" | "same" | "down" | "back" | "recover" | "easy" | "sore";
export type Lift = Planned & {
  how: string;
  /** Its name in the coach's recordings. */
  line: string;
  muscle: Muscle;
  kit: Kit[];
  /** What has to be there and free. The piece people queue for comes first. */
  stations: Station[];
  held: boolean;
  step: number;
};
/** Something to do instead. `match` is how close it comes: the same movement, a close one, or only the same muscle. */
export type OtherLift = Lift & { match: "move" | "close" | "muscle" | null };
export type ReadyLift = Lift & { weight: number; why: Why };
export type ReadyDay = { key: string; name: string; minutes: number; exercises: ReadyLift[] };

export type LoggedSet = { exercise: string; number: number; reps: number; weight_kg: number };
export type OpenWorkout = { id: string; name: string; started_at: string; exercises: ReadyLift[]; sets: LoggedSet[] };

type Reps = [reps: number, weight: number];
export type LiftPoint = { date: string; reps: number; weight: number; strength: number };
export type GymLog = {
  workouts: {
    id: string;
    date: string;
    name: string;
    minutes: number;
    effort: number;
    xp: number;
    records: string[];
    volume: number;
    sets: { name: string; done: Reps[] }[];
  }[];
  total: number;
  weeks: { start: string; volume: number; sets: number; days: number }[];
  muscles: { muscle: Muscle; sets: number; last: string | null }[];
  records: (LiftPoint & { name: string })[];
  lifts: { name: string; held: boolean; points: LiftPoint[] }[];
};

export type Gym =
  | { profile: null }
  | {
      profile: Profile;
      stations: Stations;
      days: ReadyDay[];
      plan: PlanDay[];
      edited: boolean;
      next: number;
      open: OpenWorkout | null;
      done_today: string | null;
      resting: boolean;
      recovery: { advice: Advice | null; sore: Sore };
      log: GymLog;
    };
export type PlannedGym = Extract<Gym, { profile: Profile }>;

export type Summary = {
  name: string;
  minutes: number;
  sets: number;
  planned_sets: number;
  volume: number;
  records: string[];
  xp: number;
  too_fast: boolean;
  already_paid: boolean;
};

const send = (method: string, body?: unknown): RequestInit => ({
  method,
  ...(body !== undefined && { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
});
const ask = async <T>(path: string, init?: RequestInit): Promise<T> => (await call(path, init)).json();
const setPath = (workout: string, exercise: string, number: number) => `/workouts/${workout}/sets/${encodeURIComponent(exercise)}/${number}`;

export const getGym = () => ask<Gym>("/gym");
export const saveAnswers = (answers: Answers) => ask<PlannedGym>("/gym/profile", send("PUT", answers));
export const savePlan = (days: PlanDay[]) => ask<PlannedGym>("/gym/plan", send("PUT", { days }));
export const resetPlan = () => ask<PlannedGym>("/gym/plan", send("DELETE"));
/** What can stand in for an exercise, or everything that suits the player. */
/** With `free`, only fair swaps on equipment that nobody is using now. */
export const getOthers = (insteadOf: string, free = false) => ask<OtherLift[]>(`/gym/exercises?instead_of=${encodeURIComponent(insteadOf)}&free=${free}`);
export const saveStations = (stations: Station[]) => ask<PlannedGym>("/gym/stations", send("PUT", { stations }));
export const markBusy = (station: Station, busy: boolean) => ask<PlannedGym>(`/gym/stations/${station}/busy`, send("PUT", { busy }));
export const startWorkout = (day: string) => ask<PlannedGym>("/workouts", send("POST", { day }));
export const swapLift = (workout: string, old: string, next: string) => ask<PlannedGym>(`/workouts/${workout}/swap`, send("POST", { old, new: next }));
export const logSet = (workout: string, { exercise, number, reps, weight_kg }: LoggedSet) =>
  call(setPath(workout, exercise, number), send("PUT", { reps, weight: weight_kg }));
export const dropSet = (workout: string, exercise: string, number: number) => call(setPath(workout, exercise, number), send("DELETE"));
export const finishWorkout = (workout: string, result: { effort: number; hurt?: boolean }) =>
  ask<{ summary: Summary | null; dashboard: Dashboard }>(`/workouts/${workout}/finish`, send("POST", result));
/** What the mentor does after hearing an order in a workout. `ask` waits for a yes before anything is saved. */
export type LiveAction = {
  do:
    | "ask" | "saved" | "undone" | "dropped" | "open" | "how" | "rest" | "stop_rest" | "finish" | "swapped" | "hurt" | "none"
    | "music" | "rate"
    // Only in a mission.
    | "skip" | "previous" | "again" | "more_time" | "pause" | "resume";
  kind?: "log" | "undo" | "swap";
  exercise?: string;
  number?: number;
  reps?: number | null;
  weight?: number | null;
  held?: boolean;
  /** How long to rest now. */
  seconds?: number;
  /** The exercise that comes next, once this one is done. */
  open?: string;
  open_workout?: OpenWorkout | null;
  change?: MusicChange;
  /** How hard it was, from 1 to 5. */
  effort?: number;
};
export const sayOrder = (workout: string, exercise: string, text: string) => call(`/workouts/${workout}/say`, send("POST", { exercise, text }));
export function speakOrder(workout: string, exercise: string, clip: Blob) {
  const body = new FormData();
  body.append("clip", clip, "clip");
  body.append("exercise", exercise);
  return call(`/workouts/${workout}/hear`, { method: "POST", body });
}
export const answerOrder = (workout: string, yes: boolean) =>
  ask<{ action: LiveAction; text: string; open: OpenWorkout | null }>(`/workouts/${workout}/answer`, send("POST", { yes }));
export const dropWorkout = (workout: string) => call(`/workouts/${workout}`, send("DELETE"));

export const MUSCLES: { value: Muscle; label: string }[] = [
  { value: "chest", label: "Chest" },
  { value: "back", label: "Back" },
  { value: "shoulders", label: "Shoulders" },
  { value: "arms", label: "Arms" },
  { value: "legs", label: "Legs" },
  { value: "glutes", label: "Glutes" },
  { value: "core", label: "Core" },
];
/** Every piece of equipment the exercises use, with one exercise that shows it. */
export const STATIONS: { value: Station; label: string; shows: string }[] = [
  { value: "dumbbells", label: "Dumbbells", shows: "Dumbbell curls" },
  { value: "bench", label: "Bench", shows: "Dumbbell bench press" },
  { value: "barbell", label: "Barbell", shows: "Barbell deadlifts" },
  { value: "rack", label: "Squat rack", shows: "Barbell squats" },
  { value: "cables", label: "Cable machine", shows: "Triceps pushdowns" },
  { value: "lat_pulldown", label: "Lat pulldown machine", shows: "Lat pulldowns" },
  { value: "chest_press", label: "Chest press machine", shows: "Machine chest press" },
  { value: "shoulder_press", label: "Shoulder press machine", shows: "Machine shoulder press" },
  { value: "leg_press", label: "Leg press machine", shows: "Leg press" },
  { value: "leg_extension", label: "Leg extension machine", shows: "Leg extensions" },
  { value: "leg_curl", label: "Leg curl machine", shows: "Leg curls" },
  { value: "bar", label: "Pull-up bar", shows: "Pull-ups" },
  { value: "bands", label: "Resistance bands", shows: "Band rows" },
];
export const stationName = (station: Station) => STATIONS.find(({ value }) => value === station)!.label;
export const muscleName = (muscle: Muscle) => MUSCLES.find(({ value }) => value === muscle)!.label;
