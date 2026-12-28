"use client";

import type { ReactNode } from "react";
import type { Dashboard } from "@/lib/api";
import { t } from "@/lib/text";
import { useVoice } from "@/lib/voice";
import { ComicPanel } from "./Comic";
import { Icon } from "./Icon";
import { MicOrb } from "./MicOrb";
import { MusicKeys } from "./MusicKeys";

type Props = {
  data: Dashboard;
  figure: ReactNode;
  /** Such as "3 / 14". */
  place: string;
  name: string;
  left: number;
  resting: boolean;
  running: boolean;
  speaking: boolean;
  onPause: () => void;
  onHurt: () => void;
  onEnd: () => void;
};

/** A mission for a phone that lies on the floor: only what can be read from there, and no menus. */
export function HandsFree({ data, figure, place, name, left, resting, running, speaking, onPause, onHurt, onEnd }: Props) {
  const { universe } = data.player;
  return (
    <section aria-label={t("Hands-free workout")} className="fixed inset-0 z-30 flex flex-col overflow-y-auto bg-[var(--paper)] p-3 lg:grid lg:p-6 lg:grid-cols-2 lg:overflow-hidden">
      <div className="comic-hands grid min-h-80 grow basis-0"><ComicPanel figure={figure} name={name} left={left} resting={resting} paused={!running} /></div>
      <div className="grid content-center justify-items-center gap-3 px-4 pt-4 pb-6 text-center lg:gap-6 lg:px-10">
        <p className="font-bold text-[var(--soft)] tabular-nums">{place}</p>
        <Listening speaking={speaking} />
        <p className="max-w-sm leading-snug text-[var(--soft)]">{t("Say “next”, “pause”, “how do I do this?”, “how much is left?” or “change the music”.")}</p>
        <MusicKeys universe={universe} className="justify-center" />
        <div className="mt-2 flex flex-wrap items-center justify-center gap-x-6 gap-y-3">
          <button type="button" aria-label={running ? t("Pause") : t("Carry on")} onClick={onPause} className="gold-key w-28"><Icon name={running ? "pause" : "play"} className="size-7" /></button>
          <button type="button" onClick={onHurt} className="min-h-12 font-pixel text-lg font-semibold underline underline-offset-4">{t("This hurts")}</button>
          <button type="button" onClick={onEnd} className="min-h-12 font-pixel text-lg font-semibold underline underline-offset-4">{t("Turn hands-free off")}</button>
        </div>
      </div>
    </section>
  );
}

/** What the open microphone is doing, what it heard and what the mentor said. */
export function Listening({ speaking }: { speaking: boolean }) {
  const { state, heard, reply, problem } = useVoice();
  const doing = speaking ? t("I hear you") : state === "thinking" ? t("Thinking") : state === "speaking" ? t("Speaking") : t("Listening. Just talk.");
  return (
    <div className="flex min-h-24 w-full max-w-md items-center gap-4 text-left">
      <MicOrb state={speaking ? "recording" : state} className="size-20 shrink-0" />
      <div aria-live="polite" className="grid min-w-0 grow gap-1 leading-snug">
        <p role="status" className="font-pixel text-lg font-semibold">{doing}</p>
        {heard && <p className="text-[var(--soft)]">{t("You: {heard}", { heard })}</p>}
        {(problem || reply) && <p className="font-medium">{problem || reply}</p>}
      </div>
    </div>
  );
}
