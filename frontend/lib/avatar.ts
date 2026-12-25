import type { Dashboard } from "./api";

export type AvatarSlug = "headband" | "headphones";
/** ready: a day like any other. fierce: the rival is ahead. */
export type Mood = "ready" | "happy" | "fierce" | "rest";

export const AVATARS: { value: AvatarSlug; label: string }[] = [
  { value: "headband", label: "Red headband" },
  { value: "headphones", label: "Headphones" },
];

/** How the player's avatar feels about today. */
export function moodOf({ score, mission }: Dashboard): Mood {
  if (score.resting_today && !mission.completed) return "rest";
  if (mission.completed) return score.won_today ? "happy" : "ready";
  return score.rival > score.you ? "fierce" : "ready";
}
