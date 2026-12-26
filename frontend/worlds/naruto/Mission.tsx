"use client";

import { motion } from "motion/react";
import { plural, t } from "@/lib/text";
import type { MissionProps } from "@/components/Home";
import { amount, StartButton } from "@/components/StartButton";

/** A mission scroll that unrolls. */
export function ScrollMission({ data, onStart }: MissionProps) {
  const { mission } = data;
  const main = mission.steps.filter((step) => step.part === "main");
  return (
    <section aria-labelledby="mission">
      <Rod />
      <motion.div
        initial={{ clipPath: "inset(0 0 100% 0)" }}
        animate={{ clipPath: "inset(0 0 0% 0)" }}
        transition={{ duration: 0.9, ease: [0.3, 0, 0.1, 1], delay: 0.2 }}
        className="mx-3 grid gap-5 bg-[#fdf3dc] px-5 py-6 text-[#2a1d2b]"
      >
        <div>
          <h2 id="mission" className="font-pixel text-3xl leading-tight font-bold">{mission.title}</h2>
          <p className="mt-2 text-lg leading-snug">{t(mission.briefing)}</p>
        </div>
        <StartButton data={data} onStart={onStart} />
        <details>
          <summary className="min-h-11 cursor-pointer py-2.5 font-bold">{plural(main.length, "{n} exercise", "{n} exercises")}</summary>
          <ol className="grid">
            {main.map((step) => (
              <li key={step.name} className="flex justify-between gap-4 border-t border-[#2a1d2b33] py-2.5">
                <span className="font-bold">{t(step.name)}</span>
                <span className="shrink-0 tabular-nums">{amount(step)}</span>
              </li>
            ))}
          </ol>
        </details>
      </motion.div>
      <Rod />
    </section>
  );
}

const Rod = () => (
  <div aria-hidden className="relative z-10 flex h-6 items-center">
    <span className="h-7 w-3.5 bg-[#c8371f]" />
    <span className="h-5 grow bg-[#5b3524]" />
    <span className="h-7 w-3.5 bg-[#c8371f]" />
  </div>
);
