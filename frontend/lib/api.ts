import type { AchievementCard } from "./achievements";
import type { GuildBrief } from "./guild";
import type { Collection } from "./quests";
import type { Today } from "./habits";
import type { Race } from "./scout";
import type { Buddy } from "@/figure/sprite";
import type { AvatarSlug } from "./avatar";
import type { Language } from "./languages";
import { numbered, t } from "./text";

export type Slug = "naruto" | "avengers" | "harry_potter";

export type Step = {
  name: string;
  how: string;
  /** Its name in the coach's recordings. */
  line: string;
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

export type Rarity = "common" | "uncommon" | "rare" | "epic" | "legendary";
export type BadgeKey = "first" | "gym_first" | "record" | "steps" | "five_days" | "workouts_10" | "boss" | "dare" | "quests" | "journey" | "comeback" | "week" | "month" | "rank_2" | "rank_3" | "rank_4" | "rank_5";
export type Badge = { key: BadgeKey; name: string; story: string; rarity: Rarity; condition: string; earned_on: string | null };
export type Challenge = {
  key: string;
  kind: string;
  title: string;
  period: "week" | "month";
  objective: string;
  done: number;
  target: number;
  xp: number;
  ends: string;
  complete: boolean;
};

/** The one New Year promise, and the real days since it was made. */
export type Promised = { words: string; by: string | null; made_on: string; day: number; trained: number; missed: number };
/** Something the player wants to do. Its picture is at `dreamPicture(id)`, for them alone. */
export type Dream = { id: string; words: string; why: string; days: number };
export const dreamPicture = (id: string) => `/api/v1/dreams/${id}/picture`;
export type GearKey = "shaker" | "mat" | "dumbbell" | "watch" | "pack";
export type Gear = { key: GearKey; name: string; xp: number; earned: boolean };
/** A resolution that was heard or read, for the player to correct and confirm. */
export type Idea = { words: string; days_per_week: number | null; by: string | null; exercise: boolean };
export type Ideas = { ideas: Idea[]; steps: ModelStep[] };

/** What a player can change at any time in Settings. */
export type Preferences = {
  language: Language;
  roast_level: number;
  goal: string;
  dream: string;
  fitness_level: string;
  session_minutes: number;
  training_days: number[];
  limits: string[];
};

/** Excuses that change today's mission until they stop being true. */
export type TwistKind = "no_time" | "weather" | "no_equipment" | "no_space";

export type Stats = {
  minutes: number;
  missions: number;
  streak: number;
  best_streak: number;
  longest: number;
  weeks: { start: string; minutes: number }[];
  kinds: Record<"strength" | "stamina" | "mobility" | "gym", number>;
  efforts: { date: string; effort: number }[];
  excuses: Record<"later" | "no_mood" | "tired" | "other" | TwistKind, number>;
  dares: { accepted: number; kept: number };
  rest_days: number;
};

/** How the mentor speaks to somebody who is well. */
export type Motivation = "roast" | "cheer" | "surprise";

export type Dashboard = {
  player: Preferences & {
    motivation: Motivation;
    nickname: string;
    avatar: AvatarSlug;
    buddy: Buddy;
    universe: Slug;
    age_band: "teen" | "adult";
    login: string | null;
    joined: string;
  };
  progress: {
    xp: number;
    level: number;
    /** The XP where this level began and where the next one does. */
    level_from: number;
    level_to: number;
    missions_completed: number;
    steady_weeks: number;
    tier: number;
    gear: Gear[];
    rank: string;
    next_rank: { name: string; xp: number; steady_weeks: number } | null;
  };
  score: { you: number; rival: number; won_today: boolean; resting_today: boolean; training_day: boolean };
  /** `offer` is a smaller step the mentor suggests, for the player to take or leave. */
  mentor: { name: string; greeting: string; offer: { key: string; text: string } | null };
  journey: Journey;
  promise: Promised | null;
  dreams: Dream[];
  gym: { name: string; minutes: number; exercises: number; under_way: string | null; done_today: string | null } | null;
  visit: { since: string | null; done_today: boolean };
  steps: { count: number; goal: number; met: boolean; paused: boolean };
  habits: Today;
  recovery: { score: number | null; advice: "ready" | "easy" | "rest" | null; resting: boolean };
  /** `welcome` until they have seen the screen that greets them. */
  comeback: { title: string; done: number; of: number; after_rest: boolean; welcome: boolean } | null;
  boss: {
    name: string;
    story: string;
    health: number;
    left: number;
    beaten: boolean;
    hits: { day: string; kind: "mission" | "part" | "workout" | "visit" | "record" | "steps" | "walk"; damage: number }[];
    days_left: number;
    xp: number;
    last_week: "beaten" | "escaped" | null;
    wins: number;
  };
  challenges: Challenge[];
  quests: Collection;
  race: Race | null;
  guild: GuildBrief | null;
  badges: Badge[];
  /** Achievement cards the player has not watched being unlocked. */
  cards: AchievementCard[];
  ranks: string[];
  mission: {
    id: string;
    category: string;
    title: string;
    briefing: string;
    minutes: number;
    steps: Step[];
    timeline: TimelineStep[];
    /** What excuses changed, and “easy” when the player was not recovered. */
    twists: (TwistKind | "easy")[];
    completed: boolean;
    xp_earned: number | null;
    /** Why today is harder or easier than last time, and what today’s rating does to the next one. */
    fit: { why: "easy" | "hard" | null; next: "harder" | "easier" | null; stretch?: boolean; work?: number; rest?: number };
  };
};

export type BoardRow = { callsign: string; damage: number; avatar: AvatarSlug; place: number; you: boolean };
export type Board = { callsign: string | null; top: BoardRow[]; you: BoardRow | null };

/** What one Sarvam model did for a reply. */
export type ModelStep = {
  step: "dictated" | "read" | "heard" | "decided" | "chose" | "understood" | "wrote" | "checked" | "spoke" | "translated";
  model: string;
  seconds: number;
  mode?: string;
  intent?: string;
  scores?: Record<string, number>;
  tries?: number;
  safe?: boolean;
  /** What the mentor wanted to look up or do. */
  tools?: string[];
};

export type NewPlayer = Preferences & {
  universe: Slug;
  avatar: AvatarSlug;
  nickname: string;
  age_band: string;
  timezone: string;
};

export type Login = { name: string; password: string };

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
    throw new ApiError(t("Can't reach the server. Check your connection and try again."), 0);
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const message = typeof body?.detail === "string" ? numbered(body.detail) : t("Something went wrong. Try again.");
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
/** Where the player is in a mission, for the mentor who listens. */
export type MissionPlace = { at: number; phase: "work" | "rest" | "over"; left: number; running: boolean };
export const sayInMission = (id: string, place: MissionPlace, text: string) => call(`/missions/${id}/say`, json({ ...place, text }));
export function speakInMission(id: string, place: MissionPlace, clip: Blob) {
  const body = new FormData();
  body.append("clip", clip, "clip");
  for (const [name, value] of Object.entries(place)) body.append(name, String(value));
  return call(`/missions/${id}/hear`, { method: "POST", body });
}
export const completeMission = async (
  id: string,
  result: { active_seconds: number; effort: number; finished_steps: number[]; hurt: boolean },
): Promise<Dashboard> => (await call(`/missions/${id}/complete`, json(result))).json();
export const reviewJourney = async (): Promise<Dashboard> =>
  (await call("/journey/review", { method: "POST" })).json();
export const restoreMission = async (id: string): Promise<Dashboard> =>
  (await call(`/missions/${id}/restore`, { method: "POST" })).json();
export const feelBetter = async (): Promise<Dashboard> =>
  (await call("/rest", { method: "DELETE" })).json();
export const restToday = async (): Promise<Dashboard> => (await call("/rest", { method: "POST" })).json();
export const changeBuddy = async (buddy: Buddy): Promise<Dashboard> =>
  (await call("/players/me/buddy", { ...json({ buddy }), method: "PUT" })).json();
export const changeAvatar = async (avatar: AvatarSlug): Promise<Dashboard> =>
  (await call("/players/me/avatar", { ...json({ avatar }), method: "PUT" })).json();
export const changeMotivation = async (motivation: Motivation): Promise<Dashboard> =>
  (await call("/players/me/motivation", { ...json({ motivation }), method: "PUT" })).json();
export const changePreferences = async (preferences: Preferences): Promise<Dashboard> =>
  (await call("/players/me", { ...json(preferences), method: "PUT" })).json();
export const getStats = async (): Promise<Stats> => (await call("/stats")).json();
export const saveLogin = async (login: Login): Promise<Dashboard> =>
  (await call("/login", { ...json(login), method: "PUT" })).json();
export const signIn = (login: Login) => call("/session", json(login));
export const signOut = () => call("/session", { method: "DELETE" });
export const forgetTalks = () => call("/memory", { method: "DELETE" });
export const hearVictory = (guest: Guest | null) =>
  guest ? call("/try/victory", json(guest)) : call("/companion/victory", { method: "POST" });
const upload = (path: string, name: string, file: Blob) => {
  const body = new FormData();
  body.append(name, file, name);
  return call(path, { method: "POST", body });
};
export const hearPromise = async (clip: Blob): Promise<Ideas> => (await upload("/promise/voice", "clip", clip)).json();
export const readPromise = async (picture: Blob): Promise<Ideas> => (await upload("/promise/photo", "picture", picture)).json();
export const makePromise = async (promise: { words: string; by: string | null; training_days: number[] }): Promise<Dashboard> =>
  (await call("/promise", { ...json(promise), method: "PUT" })).json();
export const dropPromise = async (): Promise<Dashboard> => (await call("/promise", { method: "DELETE" })).json();
export async function pinDream({ words, why, picture }: { words: string; why: string; picture: Blob }): Promise<Dashboard> {
  const body = new FormData();
  body.append("picture", picture, "dream.jpg");
  body.append("words", words);
  body.append("why", why);
  return (await call("/dreams", { method: "POST", body })).json();
}
export const takeDreamDown = async (id: string): Promise<Dashboard> => (await call(`/dreams/${id}`, { method: "DELETE" })).json();
export const answerOffer = async (answer: { key: string; yes: boolean }): Promise<Dashboard> => (await call("/offer", json(answer))).json();
export const hearAboutCard = (key: string) => call("/companion/achievement", json({ key }));
export const hearAboutGym = () => call("/companion/gym", { method: "POST" });
export const hearAboutBoss = () => call("/companion/boss", { method: "POST" });
export const hearAboutQuests = () => call("/companion/quests", { method: "POST" });
export const hearAboutSquad = () => call("/companion/guild", { method: "POST" });
export const hearAboutRecovery = () => call("/companion/recovery", { method: "POST" });
export const hearAboutSteps = () => call("/companion/steps", { method: "POST" });
export const getBoard = async (): Promise<Board> => (await call("/board")).json();
export const joinBoard = async (): Promise<Board> => (await call("/board", { method: "PUT" })).json();
export const leaveBoard = async (): Promise<Board> => (await call("/board", { method: "DELETE" })).json();
export const hearReport = () => call("/promise/report", { method: "POST" });
export const deletePlayer = () => call("/players/me", { method: "DELETE" });
/** Someone trying a mentor from the front page, before they have a character. */
export type Guest = { universe: Slug; language: Language };
/** The words for a roast card, from the excuse alone. */
export const getCardLine = async (text: string, guest: Guest | null): Promise<string> =>
  (await (await call(guest ? "/try/card" : "/card", json({ text, ...guest }))).json()).line;
/** The mentor’s last line for a friend who reads another language. */
export const translateLine = async (text: string, to: Language, said_in: Language): Promise<{ line: string; step: ModelStep }> =>
  (await call("/companion/translate", json({ text, to, said_in }))).json();
export const sayText = (text: string, guest: Guest | null) =>
  guest ? call("/try/text", json({ text, ...guest })) : call("/companion/text", json({ text }));
export function sayClip(clip: Blob, guest: Guest | null) {
  const body = new FormData();
  body.append("clip", clip, "clip");
  if (guest) for (const [name, value] of Object.entries(guest)) body.append(name, value);
  return call(guest ? "/try/voice" : "/companion/voice", { method: "POST", body });
}
export const coachLine = async (line: string): Promise<Blob> => (await call(`/coach/${line}`)).blob();
