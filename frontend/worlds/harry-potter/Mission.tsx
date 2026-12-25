"use client";

import { motion } from "motion/react";
import type { MissionProps } from "@/components/Home";
import { StartButton } from "@/components/StartButton";

const times = (n: number) => (n === 1 ? "once" : n === 2 ? "twice" : `${n} times`);

/** A letter from the professor, written as a letter rather than a list of sets. */
export function LetterMission({ data, onStart }: MissionProps) {
  const { mission, player, mentor } = data;
  const main = mission.steps.filter((step) => step.part === "main");
  return (
    <motion.article
      aria-labelledby="mission"
      initial={{ y: 40, rotate: -3, opacity: 0 }}
      animate={{ y: 0, rotate: -0.7, opacity: 1 }}
      transition={{ type: "spring", stiffness: 70, damping: 14 }}
      className="grid gap-4 bg-[#fbf3dc] px-6 py-7 font-letter shadow-[0_12px_26px_#33271a33]"
    >
      <p className="text-lg italic">Dear {player.nickname},</p>
      <h2 id="mission" className="text-4xl leading-tight">{mission.title}</h2>
      <p className="text-xl leading-snug">{mission.briefing}</p>
      <p className="text-xl leading-relaxed">
        You will do{" "}
        {main.map((step, index) => (
          <span key={step.name}>
            {index > 0 && (index === main.length - 1 ? " and " : ", ")}
            <strong className="font-normal underline decoration-[#8d2234] decoration-2 underline-offset-4">{step.name.toLowerCase()}</strong> {times(step.rounds)}
          </span>
        ))}
        , {main[0].seconds} seconds each time. Warm up first. I will know.
      </p>
      <div className="flex items-end justify-between">
        <p className="text-2xl italic">{mentor.name}</p>
        <Seal />
      </div>
      <div className="font-sans"><StartButton data={data} onStart={onStart} className="rounded-[2rem_1.4rem_2.2rem_1.6rem]" /></div>
    </motion.article>
  );
}

const Seal = () => (
  <svg viewBox="0 0 80 80" className="size-16 shrink-0" aria-hidden>
    <path d="M40 4c10-4 16 6 24 8s6 14 10 22-4 14-6 22-14 8-22 14-16-2-24-4S12 54 6 46s2-16 2-24S22 14 28 10s6-4 12-6z" fill="#8d2234" />
    <circle cx="40" cy="39" r="23" fill="none" stroke="#6d1526" strokeWidth="3" />
    <path d="M52 24C36 26 28 38 28 54c4-8 8-10 14-12 6-4 9-10 10-18zM28 54l-3 5" fill="#6d1526" stroke="#6d1526" strokeWidth="2" />
  </svg>
);
