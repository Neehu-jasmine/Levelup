"use client";

import { useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useEffect, useState } from "react";
import type { Dashboard } from "@/lib/api";
import { languageOf } from "@/lib/languages";
import { useVoice } from "@/lib/voice";
import { DreamQuote } from "./Dreams";
import { Icon } from "./Icon";
import { Art } from "./Art";
import { MENTOR_ART } from "./Portrait";
import { RoastCard } from "./RoastCard";
import { SarvamSteps } from "./SarvamSteps";
import { Translated } from "./Translated";
import { TwistNote } from "./Twist";
import { t } from "@/lib/text";

const STATUS = { idle: "Tap to talk", recording: "Tap to send", thinking: "Thinking", speaking: "Tap to answer back" };

export function MentorStage({ data }: { data: Dashboard }) {
  const { universe } = data.player;
  const state = useVoice((voice) => voice.state);
  return (
    <>
      <div className={`mentor mentor-${universe} ${state === "speaking" ? "mentor-talking" : ""}`}>
        <Art name={MENTOR_ART[universe]} alt={data.mentor.name} className="h-full w-auto max-w-none" />
      </div>
      <h1 className="beside-back absolute top-4 left-4 font-pixel text-3xl font-bold text-white [text-shadow:0_3px_0_#0b1238] lg:top-8 lg:left-8 lg:text-5xl">
        {data.mentor.name}
      </h1>
    </>
  );
}

export function Mentor({ data, onTrain }: { data: Dashboard; onTrain: () => void }) {
  const { player, mentor, mission } = data;
  const { state, heard, reply, english, mode, intent, twist, dream, problem, steps, type } = useVoice();
  const { dare, ask, chips } = languageOf(player.language);
  const { universe } = player;
  const accepted = intent === "accept";
  const queries = useQueryClient();
  const thrown = data.dreams.find(({ id }) => id === dream);
  const busy = state === "thinking" || state === "recording";

  // A talk can finish a journey mission, and being told to rest changes the score, so fetch them again.
  useEffect(() => {
    if (mode) void queries.invalidateQueries({ queryKey: ["dashboard"] });
  }, [mode, queries]);

  return (
    <div className="grid grid-cols-[100%] justify-items-center gap-4">
      <div aria-live="polite" className="slate relative z-10 -mt-10 grid min-h-28 w-full content-center gap-3 p-6 lg:mt-0">
        {heard && <p className="text-[var(--soft)]">{t("You: {heard}", { heard })}</p>}
        {state === "thinking" && <p className="text-lg">{t("{name} is choosing words.", { name: mentor.name })}</p>}
        {(reply || (!heard && state !== "thinking")) && <p className="text-lg leading-snug font-medium">{reply || mentor.greeting}</p>}
        {english && <p className="text-[var(--soft)]">{t("In English: {english}", { english })}</p>}
        {thrown && <DreamQuote dream={thrown} />}
        {twist && <TwistNote mission={mission} className="mb-2" />}
        {problem && <p className="font-bold">{problem}</p>}
        {reply && mode === "coach" && !mission.completed && (
          <div className="mx-1 mb-2 flex flex-wrap gap-x-6 gap-y-5">
            <button type="button" onClick={onTrain} className="gold-key gold-key-small grow">
              <Icon name="play" className="size-5" /> {accepted ? t("Start now. {minutes} minutes", { minutes: mission.minutes }) : t("Prove it. {minutes} minutes", { minutes: mission.minutes })}
            </button>
            {!accepted && (
              <button type="button" disabled={busy} onClick={() => type(dare)} className="stone-key grow normal-case disabled:opacity-60">
                {dare}
              </button>
            )}
          </div>
        )}
        {reply && mode === "coach" && intent === "excuse" && <RoastCard key={heard} universe={universe} mentor={mentor.name} excuse={heard} />}
        {reply && mode === "coach" && state !== "thinking" && <Translated key={reply} line={reply} spoken={player.language} />}
      </div>

      <SarvamSteps steps={steps} />
      <Mic />

      <div className="-mx-4 flex w-screen gap-2 overflow-x-auto px-4 py-2 [scrollbar-width:none] lg:mx-0 lg:w-full lg:flex-wrap lg:justify-center lg:px-0">
        {[...chips, ask].map((chip) => (
          <button key={chip} type="button" disabled={busy} onClick={() => type(chip)} className="chip min-h-11 shrink-0 px-4 font-medium disabled:opacity-60">
            {chip}
          </button>
        ))}
      </div>
      <TypeInstead busy={busy} />
    </div>
  );
}

/** Tap to start and tap to send, or hold it down and let go. */
export function Mic({ onClip }: { onClip?: (clip: Blob) => Promise<void> }) {
  const { state, listen, send } = useVoice();
  const [pressedAt, setPressedAt] = useState(0);
  const live = state === "recording" || state === "speaking";

  function press() {
    if (state === "recording") return send();
    setPressedAt(Date.now());
    void listen(onClip);
  }
  function letGo() {
    if (pressedAt && Date.now() - pressedAt > 600) send();
    setPressedAt(0);
  }
  return (
    <button
      type="button"
      disabled={state === "thinking"}
      onPointerDown={(event) => {
        event.currentTarget.setPointerCapture(event.pointerId);
        press();
      }}
      onPointerUp={letGo}
      onPointerCancel={letGo}
      onKeyDown={(event) => {
        if (![" ", "Enter"].includes(event.key)) return;
        event.preventDefault();
        if (!event.repeat) press();
      }}
      onKeyUp={(event) => [" ", "Enter"].includes(event.key) && letGo()}
      onContextMenu={(event) => event.preventDefault()}
      className="grid touch-none justify-items-center gap-1 font-pixel text-lg font-semibold select-none [-webkit-touch-callout:none]"
    >
      <span className="relative grid size-36 place-items-center">
        <svg viewBox="0 0 144 144" className={`rays absolute inset-0 size-full ${live ? "rays-live" : ""}`} stroke="var(--accent)" strokeWidth="1.500" aria-hidden>
          {Array.from({ length: 72 }, (_, i) => {
            const inner = 52, outer = 58 + ((i * 7) % 5) * (live ? 3 : 1.6);
            const [sin, cos] = [Math.sin((i * Math.PI) / 36), Math.cos((i * Math.PI) / 36)];
            const at = (radius: number) => [(72 + radius * sin).toFixed(2), (72 - radius * cos).toFixed(2)];
            return <path key={i} d={`M${at(inner).join(" ")}L${at(outer).join(" ")}`} />;
          })}
        </svg>
        <span className={`grid size-24 place-items-center mic ${state === "recording" ? "breathe mic-live" : ""}`}>
          <Icon name={state === "recording" ? "send" : "mentor"} className="size-9" />
        </span>
      </span>
      {t(STATUS[state])}
    </button>
  );
}

export function TypeInstead({ busy }: { busy: boolean }) {
  const type = useVoice((voice) => voice.type);
  const [text, setText] = useState("");
  function submit(event: FormEvent) {
    event.preventDefault();
    if (!text.trim() || busy) return;
    void type(text.trim());
    setText("");
  }
  return (
    <form onSubmit={submit} className="slate flex w-full items-center p-3 pl-5">
      <input value={text} onChange={(event) => setText(event.target.value)} maxLength={500} aria-label={t("Type to your mentor")} placeholder={t("Or type your excuse")} autoComplete="off" className="min-h-11 w-full min-w-0 bg-transparent text-lg placeholder:text-[var(--soft)]" />
      <button disabled={busy} aria-label={t("Send")} className="grid size-11 shrink-0 place-items-center bg-[var(--accent)] text-[var(--on-accent)] disabled:opacity-60">
        <Icon name="send" />
      </button>
    </form>
  );
}
