import type { Slug } from "./api";

/** What the landing and onboarding pages need to know about a universe before sign-in. */
export type WorldCard = {
  slug: Slug;
  name: string;
  role: string;
  pitch: string;
  mentor: string;
  manner: string;
  sample: { text: string; lang: string; language: string };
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
      text: "మూడ్ లేదా? మూడ్‌కి శుభలేఖ పంపాలా? బొట్టు పెట్టి పిలవాలా? కుక్కర్ కూడా ఈరోజు నీకంటే ఎక్కువ కష్టపడింది! లే ముందు!",
      lang: "te",
      language: "Telugu",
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
      text: "Analysis complete. You have said Monday eleven times. The aunty next door has opened a betting pool on it, and she is now a rich woman. Stand up. Ruin her investment.",
      lang: "en",
      language: "English",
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
      text: "Mood nahi hai? Maine tumhare liye chai banayi, thandi ho gayi! Phir banayi, phir thandi! Woh chai tumse zyada baar present hui hai! Utho, utho!",
      lang: "hi-Latn",
      language: "Hinglish",
    },
    enter: "Take your seat",
  },
];
