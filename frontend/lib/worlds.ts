import type { Slug } from "./api";

/** What the landing and onboarding pages need to know about a universe before sign-in. */
export type WorldCard = {
  slug: Slug;
  name: string;
  role: string;
  pitch: string;
  mentor: string;
  manner: string;
  sample: { text: string; lang: string };
  enter: string;
};

export const WORLDS: WorldCard[] = [
  {
    slug: "naruto",
    name: "Naruto",
    role: "Shinobi in training",
    pitch: "Report to the training ground at dusk and climb from Academy Student to Kage-Level.",
    mentor: "Captain Goro",
    manner: "Gruff. Blunt. Hides how much he believes in you.",
    sample: {
      text: "మూడ్ లేదా? మూడ్‌ని ఎవరు అడిగారు? నిన్ను అడిగా. లే.",
      lang: "te",
    },
    enter: "Walk through the gate",
  },
  {
    slug: "avengers",
    name: "Avengers",
    role: "Recruit",
    pitch: "Enter the command room and work your way from Recruit to Earth’s Defender.",
    mentor: "VANTA",
    manner: "Cold. Calm. Has already logged your excuse.",
    sample: {
      text: "Monday. Interesting. I had already typed that in for you. Surprise me. Stand up.",
      lang: "en",
    },
    enter: "Begin the protocol",
  },
  {
    slug: "harry_potter",
    name: "Harry Potter",
    role: "First-year student",
    pitch: "Take your seat in the study and rise from First-Year Student to Champion.",
    mentor: "Professor Quill",
    manner: "High-pitched. Exasperated. Has reheated your chai twice.",
    sample: {
      text: "Mood nahi hai? Maine chai banayi! Do baar! Chai bhi time par aa gayi! Utho, utho!",
      lang: "hi-Latn",
    },
    enter: "Take your seat",
  },
];
