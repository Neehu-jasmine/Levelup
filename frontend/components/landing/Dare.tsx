"use client";

import { useEffect, useRef, useState } from "react";
import { DotTimer } from "@/components/DotTimer";
import { Figure } from "@/figure/Figure";
import type { Slug, TimelineStep } from "@/lib/api";
import { t } from "@/lib/text";
import { useWorkout } from "@/lib/workout";

/** Matches DARE in backend/levelup/guests.py, which every roast on the front page ends on. */
export const DARE_SECONDS = 30;
const DARE: TimelineStep[] = [
  { name: "March on the spot", how: "Lift your knees and swing your arms.", line: "march-on-the-spot", part: "main", seconds: DARE_SECONDS, rest: 0 },
];

/** Half a minute of real movement, so a visitor can prove the mentor wrong before making a character. */
export function Dare({ universe, onDone, onHurt, onLeave }: { universe: Slug; onDone: () => void; onHurt: () => void; onLeave: () => void }) {
  const [hurt, setHurt] = useState(false);
  const { step, left, running, setRunning } = useWorkout(DARE, false, onDone);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    setRunning(true);
    box.current!.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [setRunning]);

  if (hurt) {
    return (
      <div role="alert" className="slate grid w-full justify-items-center gap-4 p-6 text-center">
        <p className="font-pixel text-2xl leading-tight font-bold">{t("Stop. Let’s not push it.")}</p>
        <p className="leading-relaxed">{t("If you have chest pain, feel faint or can’t catch your breath, call 112 now. Otherwise, take a breath. Stopping here is a good decision, not a failure.")}</p>
        <button type="button" onClick={onLeave} className="stone-key mb-2">{t("Close")}</button>
      </div>
    );
  }
  return (
    <div ref={box} className="slate grid w-full justify-items-center gap-3 p-6 text-center">
      <Figure buddy="kai" exercise={step.name} moving={running} className="h-52 w-auto" />
      <p className="font-pixel text-2xl leading-tight font-bold">{t(step.name)}</p>
      <p className="leading-snug">{t(step.how)}</p>
      <DotTimer seconds={left} slug={universe} className="h-14" />
      <div className="flex flex-wrap justify-center gap-x-8">
        <button type="button" onClick={() => { setRunning(false); setHurt(true); onHurt(); }} className="min-h-12 font-bold underline underline-offset-4">{t("This hurts")}</button>
        <button type="button" onClick={onLeave} className="min-h-12 font-bold underline underline-offset-4">{t("Not now")}</button>
      </div>
    </div>
  );
}
