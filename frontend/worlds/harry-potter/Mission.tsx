"use client";

import { motion } from "motion/react";
import type { MissionProps } from "@/components/Home";
import { StartButton } from "@/components/StartButton";
import { t } from "@/lib/text";

const times = (n: number) => (n === 1 ? t("once") : n === 2 ? t("twice") : t("{n} times", { n }));

/** A letter from the professor, written as a letter rather than a list of sets. */
export function LetterMission({ data, onStart }: MissionProps) {
  const { mission, player, mentor } = data;
  const main = mission.steps.filter((step) => step.part === "main");
  const [before, after] = t("You will do {exercises}, {seconds} seconds each time. Warm up first. I will know.", { seconds: main[0].seconds }).split("{exercises}");
  return (
    <motion.article
      aria-labelledby="mission"
      initial={{ y: 40, rotate: -3, opacity: 0 }}
      animate={{ y: 0, rotate: -0.7, opacity: 1 }}
      transition={{ type: "spring", stiffness: 70, damping: 14 }}
      className="grid gap-4 bg-[#fbf3dc] px-6 py-7 text-[#33271a] shadow-[0_12px_26px_#33271a33]"
    >
      <p className="text-lg font-semibold">{t("Dear {nickname},", { nickname: player.nickname })}</p>
      <h2 id="mission" className="font-pixel text-3xl leading-tight font-bold">{mission.title}</h2>
      <p className="text-lg leading-snug">{t(mission.briefing)}</p>
      <p className="text-lg leading-relaxed">
        {before}
        {main.map((step, index) => (
          <span key={step.name}>
            {index > 0 && ", "}
            <strong className="font-semibold underline decoration-[#8d2234] decoration-2 underline-offset-4">{t(step.name).toLowerCase()}</strong> {times(step.rounds)}
          </span>
        ))}
        {after}
      </p>
      <div className="flex items-end justify-between">
        <p className="font-pixel text-xl font-semibold">{mentor.name}</p>
        <Seal />
      </div>
      <StartButton data={data} onStart={onStart} />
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
