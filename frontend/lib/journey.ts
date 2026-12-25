import type { ArtName } from "@/components/Art";

/** The first four days as the player reads about them. What counts, and for how much, is decided by the server. */
export const JOURNEY: { art: ArtName; title: string; text: string; missions: number }[] = [
  { art: "day-0", title: "The Awakening", missions: 2, text: "Your fitness adventure begins. Finish a short first workout and find your baseline." },
  { art: "day-1", title: "Ignition", missions: 5, text: "Start building momentum with beginner-friendly strength and endurance missions." },
  { art: "day-2", title: "The Training Grounds", missions: 6, text: "Push your limits with a balanced mix of strength, mobility and cardio." },
  { art: "day-3", title: "First Breakthrough", missions: 4, text: "Take on the challenge, look back at your progress and reach your first milestone." },
];
export const JOURNEY_XP = 450;
