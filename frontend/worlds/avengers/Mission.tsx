"use client";

import { useState } from "react";
import { t } from "@/lib/text";
import type { MissionProps } from "@/components/Home";
import { amount, StartButton } from "@/components/StartButton";
import type { Step } from "@/lib/api";

const seconds = (step: Step) => step.rounds * (step.seconds + step.rest);

/** A tactical dial. Each arc is as long as the time that part takes; tap one to read its orders. */
export function CommandMission({ data, onStart }: MissionProps) {
  const { mission } = data;
  const [chosen, setChosen] = useState(() => mission.steps.findIndex((step) => step.part === "main"));
  const step = mission.steps[chosen];
  const total = mission.steps.reduce((sum, item) => sum + seconds(item), 0);
  const point = (turn: number) => `${200 + 158 * Math.sin(turn * 2 * Math.PI)} ${200 - 158 * Math.cos(turn * 2 * Math.PI)}`;
  let start = 0;

  return (
    <section aria-labelledby="mission" className="grid slate gap-5 p-6">
      <div>
        <h2 id="mission" className="font-pixel text-3xl leading-tight font-bold">{mission.title}</h2>
        <p className="mt-1.5 text-lg leading-snug">{t(mission.briefing)}</p>
      </div>
      <div className="grid grid-cols-[2fr_3fr] items-center gap-4">
        <svg viewBox="0 0 400 400" className="w-full" aria-hidden>
          <circle cx="200" cy="200" r="118" fill="none" stroke="#3d5260" strokeWidth="2" />
          <path d="M200 82v236M82 200h236" stroke="#3d5260" strokeWidth="2" />
          {mission.steps.map((item, index) => {
            const from = start;
            start += seconds(item) / total;
            return (
              <path
                key={item.part + item.name}
                d={`M${point(from + 0.006)}A158 158 0 ${start - from > 0.5 ? 1 : 0} 1 ${point(start - 0.006)}`}
                fill="none"
                strokeWidth={index === chosen ? 60 : 40}
                stroke={index === chosen ? "#ffb62e" : item.part === "main" ? "#a7bac4" : "#546a77"}
                className="cursor-pointer"
                onClick={() => setChosen(index)}
              />
            );
          })}
          <circle cx="200" cy="200" r="70" fill="#0b2247" />
          <text x="200" y="226" textAnchor="middle" fill="#ffb62e" fontSize="76" fontWeight="600">{mission.minutes}</text>
        </svg>
        <div aria-live="polite">
          <h3 className="font-pixel text-xl leading-tight font-semibold">{t(step.name)}</h3>
          <p className="font-medium text-[#ffb62e] tabular-nums">{amount(step)}</p>
          <p className="mt-1 leading-snug">{t(step.how)}</p>
        </div>
      </div>
      <div className="flex flex-wrap gap-3">
        {mission.steps.map((item, index) => item.part === "main" && (
          <button key={item.name} type="button" aria-pressed={index === chosen} onClick={() => setChosen(index)} className="chip min-h-11 px-3 font-medium aria-pressed:text-[#ffc53d]">
            {t(item.name)}
          </button>
        ))}
      </div>
      <StartButton data={data} onStart={onStart} />
    </section>
  );
}
