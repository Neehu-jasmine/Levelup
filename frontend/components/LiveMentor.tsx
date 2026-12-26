"use client";

import { useEffect, useRef, useState } from "react";
import type { Dashboard } from "@/lib/api";
import { answerOrder, type LiveAction, type OpenWorkout, sayOrder, speakOrder } from "@/lib/gym";
import { listenHandsFree } from "@/lib/handsfree";
import { t } from "@/lib/text";
import { useVoice } from "@/lib/voice";
import { Mic } from "./Mentor";
import { MicOrb } from "./MicOrb";
import { SarvamSteps } from "./SarvamSteps";

/** After this many sounds that were not meant for the mentor, the room is too loud to keep listening. */
const TOO_MUCH_NOISE = 4;

const YES = { undo: "Take it back", log: "Save it", swap: "Swap" };
const NO = { undo: "Keep it", log: "Don’t save it", swap: "I’ll wait" };

type Props = {
  data: Dashboard;
  workout: OpenWorkout;
  exercise: string;
  muted: boolean;
  /** True while the app itself makes sound, so the microphone does not hear it. */
  noisy: () => boolean;
  onAction: (action: LiveAction) => void;
};

/** The mentor beside the player during a gym workout: sets, timer and questions by voice. */
export function LiveMentor({ data, workout, exercise, muted, noisy, onAction }: Props) {
  const { state, heard, reply, english, problem, steps, order, wake } = useVoice();
  const [pending, setPending] = useState<LiveAction | null>(null);
  const [open, setOpen] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [asked, setAsked] = useState(false);
  const [note, setNote] = useState("");
  const stop = useRef<(() => void) | null>(null);
  const missed = useRef(0);
  const busy = state === "thinking" || state === "recording" || asked;

  const act = (action: LiveAction) => {
    if (action.do === "ask") setPending(action);
    else if (action.do !== "none") setPending(null);
    onAction(action);
  };
  const send = async (ask: () => Promise<Response>) => {
    setNote("");
    await order(ask, act, muted);
  };
  const hear = (clip: Blob) => send(() => speakOrder(workout.id, exercise, clip));
  // The talk button already says "thinking" while it hands its recording over, and an order waits for no one else.
  const tapped = (clip: Blob) => {
    useVoice.setState({ state: "idle" });
    return hear(clip);
  };

  // The microphone outlives many renders, so it reaches the newest version of everything through this.
  const now = useRef({ hear, noisy });
  now.current = { hear, noisy };

  const close = (why = "") => {
    stop.current?.();
    stop.current = null;
    setOpen(false);
    setSpeaking(false);
    setNote(why);
  };

  async function listen() {
    wake();
    setNote("");
    setAsked(true);
    missed.current = 0;
    try {
      stop.current = await listenHandsFree({
        busy: () => useVoice.getState().state !== "idle" || now.current.noisy(),
        onSpeaking: setSpeaking,
        onLost: close,
        onClip: async (clip) => {
          const before = useVoice.getState().heard;
          useVoice.setState({ heard: "" });
          await now.current.hear(clip);
          const { heard, problem } = useVoice.getState();
          if (heard || problem) return void (missed.current = 0);
          useVoice.setState({ heard: before });
          missed.current += 1;
          if (missed.current >= TOO_MUCH_NOISE) close(t("It is too loud here for hands-free. Tap to talk instead."));
        },
      });
      setOpen(true);
    } catch (error) {
      setNote((error as Error).message);
    }
    setAsked(false);
  }

  useEffect(() => {
    const away = () => document.hidden && stop.current && close();
    document.addEventListener("visibilitychange", away);
    return () => {
      document.removeEventListener("visibilitychange", away);
      stop.current?.();
    };
  }, []);

  // A phone that locks itself stops listening.
  useEffect(() => {
    if (!open) return;
    const lock = navigator.wakeLock?.request("screen").catch(() => null);
    return () => void lock?.then((held) => held?.release());
  }, [open]);

  async function answer(yes: boolean) {
    setAsked(true);
    try {
      const { action, text, open } = await answerOrder(workout.id, yes);
      useVoice.setState({ heard: "", reply: text, english: "", problem: "", steps: [] });
      act({ ...action, open_workout: open });
      if (action.do === "none") setPending(null);
    } catch (error) {
      setNote((error as Error).message);
    }
    setAsked(false);
  }

  const listening = speaking ? t("I hear you") : state === "thinking" ? t("Thinking") : state === "speaking" ? t("Speaking") : t("Listening. Just talk.");
  return (
    <section aria-label={t("Live Mentor")} className="slate grid gap-4 p-4">
      <div className="flex items-center gap-4">
        {open ? (
          <div className="grid w-28 shrink-0 justify-items-center text-center font-pixel leading-tight font-semibold">
            <MicOrb state={speaking ? "recording" : state} className="size-28" />
            <span role="status">{listening}</span>
          </div>
        ) : (
          <div className="w-28 shrink-0 leading-tight"><Mic onClip={tapped} size="size-28" /></div>
        )}
        <div aria-live="polite" className="grid min-w-0 grow gap-2">
          <h2 className="font-pixel text-xl leading-none font-bold">{data.mentor.name}</h2>
          {heard && <p className="leading-snug text-[var(--soft)]">{t("You: {heard}", { heard })}</p>}
          <p className="text-lg leading-snug font-medium">{reply || t("Tell me what you lifted. I keep the log.")}</p>
          {english && <p className="text-sm leading-snug text-[var(--soft)]">{t("In English: {english}", { english })}</p>}
          {(note || problem) && <p role="alert" className="font-bold">{note || problem}</p>}
        </div>
      </div>

      {pending && (pending.kind !== "log" || pending.reps) && (
        <div className="badge-in grid grid-cols-2 gap-5 px-1 pb-1">
          <button type="button" disabled={busy} onClick={() => answer(true)} className="gold-key gold-key-small">{t(YES[pending.kind!])}</button>
          <button type="button" disabled={busy} onClick={() => answer(false)} className="stone-key">{t(NO[pending.kind!])}</button>
        </div>
      )}

      <div className="-mx-4 flex gap-2 overflow-x-auto px-4 [scrollbar-width:none]">
        {[t("Start my rest timer"), t("What’s my next exercise?"), t("Somebody is using it"), t("Repeat the instructions"), t("How many exercises are left?"), t("How much XP is this worth?")].map((words) => (
          <button key={words} type="button" disabled={busy} onClick={() => { wake(); void send(() => sayOrder(workout.id, exercise, words)); }} className="chip min-h-11 shrink-0 px-4 font-medium disabled:opacity-60">{words}</button>
        ))}
      </div>

      <button type="button" role="switch" aria-checked={open} disabled={asked || state === "recording"} onClick={() => (open ? close() : void listen())} className="flex min-h-12 items-center justify-between gap-4 text-left">
        <span className="grid leading-snug"><strong>{t("Hands-free")}</strong><span className="text-sm text-[var(--soft)]">{t("Listens until you turn it off, and sends what it hears to Sarvam AI.")}</span></span>
        <span className={`relative h-8 w-14 shrink-0 shadow-[0_0_0_2px_#0009] ${open ? "bg-[var(--accent)]" : "bg-[#0007]"}`}><span className={`absolute top-1 left-1 size-6 bg-white transition-transform ${open ? "translate-x-6" : ""}`} /></span>
      </button>
      <SarvamSteps steps={steps} />
    </section>
  );
}
