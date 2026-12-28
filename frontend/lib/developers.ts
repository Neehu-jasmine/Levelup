/**
 * The profiles under “Meet the developers” on the main page. Change them here, and nowhere else.
 * Every line marked with “?” may be left out, and then the page doesn't show it.
 * Avatars are in frontend/public/developers, 840 wide and 828 high, with an empty nameplate.
 */
export type Developer = {
  name: string;
  role: string;
  /** On the nameplate that is drawn in the avatar. */
  short: string;
  avatar: string;
  intro?: string;
  education?: string[];
  motivation?: string;
  contributions?: string[];
  technologies?: string[];
  interests?: string[];
  linkedin?: string;
  github?: string;
};

export const COLLEGE = "Srinivasa Ramanujan Institute of Technology";

export const DEVELOPERS: Developer[] = [
  {
    name: "Neeha Jasmine",
    short: "Neeha Jasmine",
    role: "Founder & Developer",
    avatar: "/developers/neeha.webp",
    intro: "ECE student exploring AI and software development",
    education: ["B.Tech Electronics & Communication Engineering, SRIT", "BS degree in Electronic Systems, IIT Madras"],
    motivation: "Building technology that solves real-world problems",
    technologies: ["Python", "Sarvam AI", "Verilog", "HTML", "CSS", "JavaScript"],
    interests: ["AI", "VLSI", "Embedded systems", "Fitness technology"],
    linkedin: "https://www.linkedin.com/in/neeha-jasmine-b4a7262b2",
    github: "https://github.com/Neehu-jasmine",
  },
  {
    name: "Chinna Ranga Julappa Gari",
    short: "Chinna Ranga",
    role: "Co-Developer",
    avatar: "/developers/ranga.webp",
    intro: "A fellow developer and builder of LEVELUP, focused on turning ideas into a smooth, impactful and user-friendly experience.",
    technologies: ["Python", "React", "JavaScript", "Databases"],
    interests: ["Web development", "AI tools", "Product development"],
    linkedin: "https://www.linkedin.com/in/chinna-ranga-julappa-gari-4b6451334/",
  },
];
