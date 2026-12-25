import type { AvatarSlug } from "./avatar";

export type Slug = "naruto" | "avengers" | "harry_potter";
export type Language = "english" | "hindi" | "telugu" | "hinglish";

export type Step = {
  name: string;
  how: string;
  part: "warm-up" | "main" | "cool-down";
  seconds: number;
  rest: number;
  rounds: number;
};
export type TimelineStep = Omit<Step, "rounds">;

export type JourneyDay = {
  day: number;
  date: string;
  state: "done" | "today" | "ahead";
  missions: { key: string; title: string; xp: number; done: boolean }[];
};
export type Journey = {
  days: JourneyDay[];
  earned: number;
  total: number;
  review: { minutes: number; workouts: number; first_effort: number; last_effort: number } | null;
};

export type Dashboard = {
  player: { nickname: string; avatar: AvatarSlug; universe: Slug; language: Language; roast_level: number };
  progress: {
    xp: number;
    missions_completed: number;
    steady_weeks: number;
    tier: number;
    rank: string;
    next_rank: { name: string; xp: number; steady_weeks: number } | null;
  };
  score: { you: number; rival: number; won_today: boolean; resting_today: boolean };
  mentor: { name: string; greeting: string };
  journey: Journey;
  mission: {
    id: string;
    category: string;
    title: string;
    briefing: string;
    minutes: number;
    steps: Step[];
    timeline: TimelineStep[];
    completed: boolean;
    xp_earned: number | null;
  };
};

export type NewPlayer = {
  universe: Slug;
  avatar: AvatarSlug;
  nickname: string;
  language: Language;
  roast_level: number;
  goal: string;
  dream: string;
  fitness_level: string;
  session_minutes: number;
  age_band: string;
  limits: string[];
  timezone: string;
};

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

export async function call(path: string, init?: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, init);
  } catch {
    throw new ApiError("Can't reach the server. Check your connection and try again.", 0);
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const message = typeof body?.detail === "string" ? body.detail : "Something went wrong. Try again.";
    throw new ApiError(message, response.status);
  }
  return response;
}

const json = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const getDashboard = async (): Promise<Dashboard> => (await call("/dashboard")).json();
export const createPlayer = async (player: NewPlayer): Promise<Dashboard> =>
  (await call("/players", json(player))).json();
export const startMission = (id: string) => call(`/missions/${id}/start`, { method: "POST" });
export const completeMission = async (
  id: string,
  result: { active_seconds: number; effort: number; finished_steps: number[] },
): Promise<Dashboard> => (await call(`/missions/${id}/complete`, json(result))).json();
export const reviewJourney = async (): Promise<Dashboard> =>
  (await call("/journey/review", { method: "POST" })).json();
export const feelBetter = async (): Promise<Dashboard> =>
  (await call("/rest", { method: "DELETE" })).json();
export const changeAvatar = async (avatar: AvatarSlug): Promise<Dashboard> =>
  (await call("/players/me/avatar", { ...json({ avatar }), method: "PUT" })).json();
export const deletePlayer = () => call("/players/me", { method: "DELETE" });
export const sayText = (text: string) => call("/companion/text", json({ text }));
export function sayClip(clip: Blob) {
  const body = new FormData();
  body.append("clip", clip, "clip");
  return call("/companion/voice", { method: "POST", body });
}
