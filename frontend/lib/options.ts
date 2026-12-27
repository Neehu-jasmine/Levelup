import type { Motivation } from "./api";

/** How a finished mission felt, from 1 to 5. */
export const EFFORTS = ["Very easy", "Easy", "Just right", "Hard", "Too hard"];
/** The choices a player makes when they create a character, and can change later. */
export type Option<T> = { value: T; label: string; note?: string };

export const AGES: Option<string>[] = [
  { value: "teen", label: "13 to 17", note: "Gentler roasts" },
  { value: "adult", label: "18 or over" },
];
export const ROASTS: Option<number>[] = [
  { value: 1, label: "Friendly Teasing", note: "A smile and a nudge" },
  { value: 2, label: "Savage Best Friend", note: "Knows exactly what you’re doing" },
  { value: 3, label: "Ruthless Rival", note: "Enjoys your slump a little too much" },
  { value: 4, label: "Final Boss", note: "Zero mercy. Will call you lazy to your face. 18 and over" },
];
export const MOTIVATIONS: Option<Motivation>[] = [
  { value: "roast", label: "Roast Mode", note: "Teases what you do and what you put off" },
  { value: "cheer", label: "Cheer Mode", note: "Warm words only. Never a joke about you" },
  { value: "surprise", label: "Surprise Me", note: "Reads your day: cheers after a break, may tease on a good one" },
];
export const GOALS: Option<string>[] = [
  { value: "habit", label: "Just get moving" },
  { value: "strength", label: "Get stronger" },
  { value: "stamina", label: "Last longer" },
  { value: "flexibility", label: "Loosen up" },
];
export const LEVELS: Option<string>[] = [
  { value: "beginner", label: "New to this" },
  { value: "regular", label: "Once or twice a week" },
  { value: "advanced", label: "Most days" },
];
export const MINUTES: Option<number>[] = [10, 15, 20, 30].map((n) => ({ value: n, label: `${n} min` }));
export const AREAS: Option<string>[] = [
  { value: "knee", label: "Knees" },
  { value: "ankle", label: "Ankles" },
  { value: "back", label: "Back" },
  { value: "shoulder", label: "Shoulders" },
  { value: "wrist", label: "Wrists" },
];

/** The server refuses longer ones. */
export const LONGEST_PROMISE = 160;
