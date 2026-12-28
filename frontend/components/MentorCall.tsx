"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import type { Dashboard } from "@/lib/api";
import { type CallChange, type CallLine, callMentor, getCalls, type LiveCall } from "@/lib/call";
import { t } from "@/lib/text";
import { useVoice } from "@/lib/voice";
import { Art } from "./Art";
import { Icon } from "./Icon";
import { MicOrb } from "./MicOrb";
import { MENTOR_ART } from "./Portrait";

type Stage = "ringing" | "live" | "over";

/** Rings the mentor for a real conversation. Shown only while Sarvam lets us call. */
export function MentorCall({ data, onTrain }: { data: Dashboard; onTrain: () => void }) {
  const calls = useQuery({ queryKey: ["calls"], queryFn: getCalls, staleTime: 60_000, retry: false });
  const [open, setOpen] = useState(false);
  const busy = useVoice(({ state }) => state === "thinking" || state === "recording");
  if (!calls.data?.ready) return null;
  const { left, minutes } = calls.data;
  return (
    <div className="grid justify-items-center gap-3">
      <button type="button" disabled={!left || busy} onClick={() => setOpen(true)} className="stone-key disabled:opacity-60">
        <Icon name="phone" className="size-5" /> {t("Call {name}", { name: data.mentor.name })}
      </button>
      <p className="text-center text-[var(--soft)]">
        {left
          ? t("A live call, up to {minutes} minutes. You can interrupt. Calls left today: {left}", { minutes, left })
          : t("No calls left today. Talk here instead.")}
      </p>
      {open && <CallScreen data={data} minutes={minutes} onTrain={onTrain} onClose={() => setOpen(false)} />}
    </div>
  );
}

function CallScreen({ data, minutes, onTrain, onClose }: { data: Dashboard; minutes: number; onTrain: () => void; onClose: () => void }) {
  const { player, mentor, mission } = data;
  const queries = useQueryClient();
  const hush = useVoice((voice) => voice.hush);
  const dialog = useRef<HTMLDialogElement>(null);
  const live = useRef<LiveCall | null>(null);
  const [stage, setStage] = useState<Stage>("ringing");
  const [talking, setTalking] = useState(false);
  const [muted, setMuted] = useState(false);
  const [lines, setLines] = useState<CallLine[]>([]);
  const [changes, setChanges] = useState<CallChange[]>([]);
  const [help, setHelp] = useState("");
  const [problem, setProblem] = useState("");
  const [seconds, setSeconds] = useState(0);

  useEffect(() => {
    dialog.current?.showModal();
    hush();
    let gone = false;
    // React runs effects twice in development. Waiting a moment makes sure that only one call is paid for.
    const ring = setTimeout(async () => {
      try {
        const line = await callMentor(player.language, {
          onAnswer: () => !gone && setStage("live"),
          onSpeaking: setTalking,
          onLine: (line) => setLines((before) => [...before, line].slice(-4)),
          onChanges: (made) => {
            setChanges(made);
            void queries.invalidateQueries({ queryKey: ["dashboard"] });
            void queries.invalidateQueries({ queryKey: ["habits"] });
          },
          onHelp: setHelp,
          onEnd: () => {
            setStage("over");
            void queries.invalidateQueries({ queryKey: ["calls"] });
            void queries.invalidateQueries({ queryKey: ["dashboard"] });
          },
        });
        if (gone) line.hangUp();
        live.current = line;
      } catch (error) {
        setProblem(error instanceof Error ? error.message : t("Something went wrong. Try again."));
        setStage("over");
        void queries.invalidateQueries({ queryKey: ["calls"] });
      }
    }, 50);
    return () => {
      gone = true;
      clearTimeout(ring);
      live.current?.hangUp();
    };
  }, [hush, player.language, queries]);

  useEffect(() => {
    if (stage !== "live") return;
    const began = Date.now();
    const clock = setInterval(() => {
      const passed = Math.floor((Date.now() - began) / 1000);
      setSeconds(passed);
      if (passed >= minutes * 60) live.current?.hangUp();
    }, 500);
    return () => clearInterval(clock);
  }, [stage, minutes]);

  // "Start my workout" opens it once the mentor has said goodbye. Whoever needs help reads that first.
  const next = changes.at(-1)?.action;
  useEffect(() => {
    if (stage !== "over" || help || next?.do !== "open") return;
    useVoice.setState({ action: next, starting: next.start ? { tab: next.tab, aloud: false } : null });
    onClose();
  }, [stage, help, next, onClose]);

  const time = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
  const now = { ringing: t("Ringing"), live: talking ? t("{name} is speaking", { name: mentor.name }) : muted ? t("You are muted") : t("Listening to you"), over: problem ? t("No answer") : t("Call ended") };
  return (
    <dialog
      ref={dialog}
      data-world={player.universe}
      aria-labelledby="call-title"
      onCancel={(event) => {
        event.preventDefault();
        if (stage === "over") onClose();
      }}
      className="slate m-auto h-fit !min-h-0 max-h-[94dvh] w-[min(28rem,calc(100vw-2rem))] overflow-y-auto p-6 backdrop:bg-black/80"
    >
      <div className="grid justify-items-center gap-4 text-center">
        <span className="tile grid size-28 overflow-hidden">
          <Art name={MENTOR_ART[player.universe]} className={`h-full w-full ${player.universe === "avengers" ? "object-contain p-1" : "object-cover object-top"}`} />
        </span>
        <h2 id="call-title" className="font-pixel text-3xl font-bold">{mentor.name}</h2>
        <p role="status" className="text-[var(--soft)]">
          {now[stage]} {stage !== "ringing" && !problem && <span className="tabular-nums">· {time}</span>}
        </p>
        {stage !== "over" && <MicOrb state={stage === "ringing" ? "thinking" : talking ? "speaking" : muted ? "idle" : "recording"} className="size-32" />}
        {help && <p role="alert" className="w-full border-4 border-[#ff5c5c] p-4 text-left text-lg font-bold">{help}</p>}
        {problem && <p className="font-bold">{problem}</p>}
        {changes.length > 0 && (
          <ul aria-live="polite" className="grid w-full gap-2 text-left">
            {changes.map(({ text }, i) => (
              <li key={i} className="tile flex items-center gap-3 p-3 font-bold">
                <Icon name="check" className="size-5 shrink-0" /> {text}
              </li>
            ))}
          </ul>
        )}
        {lines.length > 0 && (
          <ul className="grid w-full gap-2 text-left">
            {lines.map(({ from, text }, i) => (
              <li key={`${i}${text}`} className={from === "you" ? "text-[var(--soft)]" : "text-lg leading-snug font-medium"}>
                {from === "you" ? t("You: {heard}", { heard: text }) : text}
              </li>
            ))}
          </ul>
        )}
        {stage === "ringing" && <p className="text-[var(--soft)]">{t("Sarvam hears this call live and answers it. Your nickname, goal and today’s plan are shared for it, and your training record when you ask about it.")}</p>}
        <div className="flex w-full flex-wrap justify-center gap-x-6 gap-y-5 py-2">
          {stage === "live" && (
            <button
              type="button"
              aria-pressed={muted}
              onClick={() => {
                live.current?.mute(!muted);
                setMuted(!muted);
              }}
              className="stone-key"
            >
              <Icon name={muted ? "mic_off" : "mentor"} className="size-5" /> {muted ? t("Unmute") : t("Mute")}
            </button>
          )}
          {stage === "live" && (
            <button type="button" onClick={() => live.current?.hangUp()} className="stone-key">
              <Icon name="hang_up" className="size-5" /> {t("Hang up")}
            </button>
          )}
          {stage === "over" && !help && !problem && !mission.completed && !data.score.resting_today && (
            <button
              type="button"
              onClick={() => {
                onClose();
                onTrain();
              }}
              className="gold-key gold-key-small"
            >
              <Icon name="play" className="size-5" /> {t("Start now. {minutes} minutes", { minutes: mission.minutes })}
            </button>
          )}
          {stage !== "live" && (
            <button type="button" onClick={onClose} className="stone-key">{stage === "over" ? t("Close") : t("Cancel")}</button>
          )}
        </div>
      </div>
    </dialog>
  );
}
