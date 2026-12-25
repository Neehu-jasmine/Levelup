"use client";

import { useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useEffect, useState } from "react";
import type { Dashboard, Language } from "@/lib/api";
import { useVoice } from "@/lib/voice";
import { DISPLAY, SCENES } from "@/worlds/scenes";
import { Icon } from "./Icon";
import { Portrait } from "./Portrait";

const CHIPS: Record<Language, string[]> = {
  english: ["I’ll start tomorrow", "Not in the mood", "I had no time", "I don’t think I can do it", "My knee hurts"],
  hindi: ["कल से पक्का", "आज मन नहीं है", "समय नहीं मिला", "मुझसे नहीं होगा", "घुटने में दर्द है"],
  telugu: ["రేపటి నుంచి పక్కా", "ఈరోజు మూడ్ లేదు", "టైమ్ దొరకలేదు", "ఇది నేను చేయలేనేమో", "మోకాలు నొప్పిగా ఉంది"],
  hinglish: ["कल से pakka", "Mood नहीं है यार", "Time नहीं मिला", "मुझसे नहीं होगा", "Knee में pain है"],
};
const STATUS = { idle: "Tap to talk", recording: "Tap to send", thinking: "Thinking", speaking: "Tap to answer back" };

export function MentorStage({ data }: { data: Dashboard }) {
  const { universe } = data.player;
  const state = useVoice((voice) => voice.state);
  const Scene = SCENES[universe];
  return (
    <>
      <Scene className="stage-fade absolute inset-0 size-full lg:[mask-image:none]" />
      <div className="absolute inset-0 grid place-items-center">
        <Portrait slug={universe} talking={state === "speaking"} className="h-[66%] max-w-[80%] rounded-full shadow-[0_0_0_10px_#ffffff66]" />
      </div>
      <h1 className={`absolute top-4 left-4 text-2xl text-white [text-shadow:0_2px_10px_#1b1724aa] lg:top-8 lg:left-8 lg:text-4xl ${DISPLAY[universe]}`}>
        {data.mentor.name}
      </h1>
    </>
  );
}

export function Mentor({ data, onTrain }: { data: Dashboard; onTrain: () => void }) {
  const { player, mentor, mission } = data;
  const { state, heard, reply, mode, problem, type } = useVoice();
  const queries = useQueryClient();
  const busy = state === "thinking" || state === "recording";

  // Being told to rest changes the score and today's plan, so fetch them again.
  useEffect(() => {
    if (mode && mode !== "coach") void queries.invalidateQueries({ queryKey: ["dashboard"] });
  }, [mode, queries]);

  return (
    <div className="grid grid-cols-[100%] justify-items-center gap-4">
      <div aria-live="polite" className="glass relative z-10 -mt-14 grid min-h-32 w-full content-center gap-3 rounded-3xl p-5 lg:mt-0">
        {heard && <p className="text-[var(--soft)]">You: {heard}</p>}
        {state === "thinking" && <p className="text-lg">{mentor.name} is choosing words.</p>}
        {(reply || (!heard && state !== "thinking")) && <p className="text-lg leading-snug font-medium">{reply || mentor.greeting}</p>}
        {problem && <p className="font-bold">{problem}</p>}
        {reply && mode === "coach" && !mission.completed && (
          <button type="button" onClick={onTrain} className="flex min-h-13 items-center justify-center gap-3 rounded-full bg-[var(--accent)] px-5 text-lg font-bold text-[var(--on-accent)]">
            <Icon name="play" className="size-5" /> Prove it. {mission.minutes} minutes
          </button>
        )}
      </div>

      <Mic />

      <div className="-mx-4 flex w-screen gap-2 overflow-x-auto px-4 py-2 [scrollbar-width:none] lg:mx-0 lg:w-full lg:flex-wrap lg:justify-center lg:px-0">
        {CHIPS[player.language].map((chip) => (
          <button key={chip} type="button" disabled={busy} onClick={() => type(chip)} className="glass min-h-11 shrink-0 rounded-full px-4 font-medium hover:bg-white disabled:opacity-60">
            {chip}
          </button>
        ))}
      </div>
      <TypeInstead busy={busy} />
    </div>
  );
}

/** Tap to start and tap to send, or hold it down and let go. */
function Mic() {
  const { state, listen, send } = useVoice();
  const [pressedAt, setPressedAt] = useState(0);
  const live = state === "recording" || state === "speaking";

  function press() {
    if (state === "recording") return send();
    setPressedAt(Date.now());
    void listen();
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
      className="grid touch-none justify-items-center gap-1 font-bold select-none [-webkit-touch-callout:none]"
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
        <span className={`grid size-24 place-items-center rounded-full ${state === "recording" ? "breathe bg-[var(--accent)] text-[var(--on-accent)]" : "bg-[var(--glow)] text-[#2a1d2b]"}`}>
          <Icon name={state === "recording" ? "send" : "mentor"} className="size-9" />
        </span>
      </span>
      {STATUS[state]}
    </button>
  );
}

function TypeInstead({ busy }: { busy: boolean }) {
  const type = useVoice((voice) => voice.type);
  const [text, setText] = useState("");
  function submit(event: FormEvent) {
    event.preventDefault();
    if (!text.trim() || busy) return;
    void type(text.trim());
    setText("");
  }
  return (
    <form onSubmit={submit} className="glass flex w-full items-center rounded-full p-1.5 pl-5">
      <input value={text} onChange={(event) => setText(event.target.value)} maxLength={500} aria-label="Type to your mentor" placeholder="Or type your excuse" autoComplete="off" className="min-h-11 w-full min-w-0 bg-transparent text-lg placeholder:text-[var(--soft)]" />
      <button disabled={busy} aria-label="Send" className="grid size-11 shrink-0 place-items-center rounded-full bg-[var(--accent)] text-[var(--on-accent)] disabled:opacity-60">
        <Icon name="send" />
      </button>
    </form>
  );
}
