"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import type { Dashboard } from "@/lib/api";
import { shortDay, weekday } from "@/lib/dates";
import { type EffectKey, getQuests, type Quest, questsSeen, wearEffect } from "@/lib/quests";
import { beep } from "@/lib/sound";
import { locale, numbered, plural, t } from "@/lib/text";
import { useVoice } from "@/lib/voice";
import { Meter } from "./Challenges";
import { Icon, type IconName } from "./Icon";
import { KINDS, Particles } from "./landing/Particles";
import { Portrait } from "./Portrait";

const big = (n: number) => n.toLocaleString(locale());
/** What a quest asks for, as a small sign on its note. */
const SIGN = (kind: string): IconName =>
  /steps|walk/.test(kind) ? "steps" : /gym|sets|record/.test(kind) ? "train" : /dare|proud/.test(kind) ? "mentor" : /minutes|early/.test(kind) ? "chart" : "target";

/** The Quest Board: notes for today, this week and this month, and the shelf of things that stars unlock. */
export function Quests({ data, onTrain, onGym, onSteps, onMentor }: { data: Dashboard; onTrain: () => void; onGym: () => void; onSteps: () => void; onMentor: () => void }) {
  const { data: board, error, refetch } = useQuery({ queryKey: ["quests"], queryFn: getQuests, refetchOnMount: "always" });
  const start = (kind: string) => (/steps|walk/.test(kind) ? onSteps : /gym|sets|record/.test(kind) ? onGym : /dare|proud/.test(kind) ? onMentor : onTrain);
  if (!board) {
    return (
      <div className="grid justify-items-start gap-6">
        <p role={error ? "alert" : undefined} className="text-lg font-bold">{error?.message ?? t("Pinning up your quests.")}</p>
        {error && <button type="button" onClick={() => refetch()} className="stone-key">{t("Try again")}</button>}
      </div>
    );
  }
  const groups = [
    { period: "day", title: t("Today") },
    { period: "week", title: t("This week") },
    { period: "month", title: t("This month") },
  ] as const;
  const won = board.quests.filter(({ complete }) => complete).length;
  return (
    <div className="grid gap-9">
      <header className="flex flex-wrap items-end justify-between gap-x-8 gap-y-3">
        <div>
          <h1 className="font-pixel text-4xl leading-tight font-bold sm:text-6xl">{t("Quest Board")}</h1>
          <p className="mt-1 text-lg leading-snug">{t("{done} of {total} quests on the board are won.", { done: won, total: board.quests.length })}</p>
        </div>
        <p className="plate plate-gold flex items-center gap-2 font-pixel text-xl font-semibold"><Star className="size-6" /> {plural(board.stars, "{n} star", "{n} stars")}</p>
      </header>
      <div className="board grid gap-9 p-5 pt-8 sm:p-9">
        {groups.map(({ period, title }) => {
          const items = board.quests.filter((quest) => quest.period === period);
          return (
            <section key={period} aria-label={title}>
              <div className="mb-5 flex flex-wrap items-baseline justify-between gap-x-6 text-[#fff0d0] [text-shadow:0_2px_0_#2b1608]">
                <h2 className="font-pixel text-3xl leading-tight font-bold">{title}</h2>
                {items.length > 0 && <p className="font-bold">{period === "day" ? t("Until midnight") : t("Ends on {day}", { day: period === "week" ? weekday(items[0].ends) : shortDay(items[0].ends) })}</p>}
              </div>
              {items.length ? (
                <ul className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                  {items.map((quest) => <Note key={quest.key} quest={quest} onStart={start(quest.kind)} resting={board.resting} />)}
                </ul>
              ) : <p className="note max-w-md p-6 text-lg leading-snug">{t("You’re resting today. No quest is allowed to disturb you.")}</p>}
            </section>
          );
        })}
      </div>
      <div className="grid items-start gap-8 lg:grid-cols-[1.4fr_1fr]">
        <Shelf data={data} />
        <Opinion data={data} resting={board.resting} />
      </div>
      <p className="max-w-3xl leading-relaxed text-[var(--soft)]">
        {t("Quests follow your training days, your goal, your level and your step goal. Rest makes them smaller. Each one pays once, by itself, as soon as it’s done. If one runs out, you lose nothing.")}
      </p>
    </div>
  );
}

function Note({ quest, onStart, resting }: { quest: Quest; onStart: () => void; resting: boolean }) {
  const { kind, title, objective, complete, xp } = quest;
  return (
    <li className={`note grid grid-rows-[auto_1fr_auto_auto] gap-3 p-5 pt-6 ${complete ? "note-won" : ""}`}>
      <div className="flex items-start justify-between gap-3">
        <h3 className="flex items-start gap-2 font-pixel text-xl leading-tight font-bold"><Icon name={SIGN(kind)} className="mt-0.5 size-5 shrink-0" /> {title}</h3>
        <span className="shrink-0 font-pixel text-lg leading-tight font-bold whitespace-nowrap text-[#9a3412]">{xp} XP</span>
      </div>
      <p className="leading-snug">{numbered(objective)}</p>
      <Meter challenge={quest} />
      {complete ? <span className="stamp justify-self-end">{t("Won")}</span>
        : !resting && <button type="button" onClick={onStart} className="min-h-11 justify-self-start font-bold underline underline-offset-4">{t("Go for it")}</button>}
    </li>
  );
}

/** What the stars unlock: things in the air over the player's own training ground. */
function Shelf({ data: { quests: { stars, effect, effects } } }: { data: Dashboard }) {
  const queries = useQueryClient();
  const wear = useMutation({ mutationFn: wearEffect, onSuccess: (fresh) => queries.setQueryData(["dashboard"], fresh) });
  const next = effects.find(({ earned }) => !earned);
  return (
    <section aria-labelledby="shelf" className="slate grid gap-5 p-6">
      <h2 id="shelf" className="font-pixel text-2xl leading-tight font-bold">{t("What your stars unlock")}</h2>
      <p className="leading-snug">{next ? plural(next.stars - stars, "One more star unlocks this for your home screen: {name}.", "{n} more stars unlock this for your home screen: {name}.", { name: t(next.name) }) : t("Everything is unlocked. Wear what you like.")}</p>
      <ul className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        {effects.map(({ key, name, stars: need, earned }) => (
          <li key={key} className="grid">
            <button type="button" disabled={!earned || wear.isPending} aria-pressed={effect === key} onClick={() => wear.mutate(effect === key ? "none" : key)} className={`grid content-start gap-2 p-2 text-left ${effect === key ? "shadow-[0_0_0_3px_var(--accent)]" : "shadow-[0_0_0_2px_#fff2]"}`}>
              <span className={`relative block aspect-square overflow-hidden bg-[linear-gradient(#0b1238,#3b2a6b)] ${earned ? "" : "opacity-45 grayscale"}`}><Sample effect={key} /></span>
              <span className="leading-tight font-bold">{t(name)}</span>
              <span className="flex items-center gap-1 text-sm leading-tight text-[var(--soft)]">{earned ? (effect === key ? t("On. Tap to take it off.") : t("Tap to use it")) : <><Star className="size-4" /> {need}</>}</span>
            </button>
          </li>
        ))}
      </ul>
      <p role="alert" className="font-bold empty:hidden">{wear.error?.message}</p>
    </section>
  );
}

/** A still picture of an effect, small enough for a tile. */
function Sample({ effect }: { effect: EffectKey }) {
  if (effect === "aurora") return <Air effect={effect} />;
  const { colors } = KINDS[effect];
  return Array.from({ length: 11 }, (_, i) => {
    const size = 5 + ((i * 7) % 4) * 2;
    return <i key={i} aria-hidden className="absolute" style={{ left: `${(i * 61.8 + 9) % 92}%`, top: `${(i * 37 + 8) % 90}%`, width: size, height: size, background: colors[i % colors.length], rotate: effect === "petals" ? `${i * 34}deg` : undefined, boxShadow: `0 0 ${size}px ${colors[i % colors.length]}` }} />;
  });
}

export function Air({ effect }: { effect: EffectKey | "none" }) {
  if (effect === "none") return null;
  if (effect === "aurora") return <span aria-hidden className="aurora"><i /><i /><i /></span>;
  return <Particles kind={effect} count={18} />;
}

function Opinion({ data, resting }: { data: Dashboard; resting: boolean }) {
  const { state, reply, english, problem, aboutQuests } = useVoice();
  const thinking = state === "thinking";
  return (
    <section aria-live="polite" className="slate grid gap-4 p-6">
      <div className="flex items-center gap-4">
        <Portrait slug={data.player.universe} className="size-16 shrink-0" />
        <h2 className="font-pixel text-xl leading-tight font-bold">{t("{name} guards the board", { name: data.mentor.name })}</h2>
      </div>
      {thinking ? <p className="text-lg leading-snug">{t("{name} is counting the notes.", { name: data.mentor.name })}</p> : reply && <p className="text-lg leading-snug font-medium">{reply}</p>}
      {!thinking && english && <p className="text-[var(--soft)]">{t("In English: {english}", { english })}</p>}
      {problem && <p role="alert" className="font-bold">{problem}</p>}
      {resting ? <p className="leading-snug">{t("Not today. You’re resting, and nobody gets to joke about that.")}</p>
        : <button type="button" disabled={thinking} onClick={aboutQuests} className="stone-key mx-1 mb-2 justify-self-start"><Icon name="sound" className="size-5" /> {reply ? t("Say it again, worse") : t("Hear the verdict")}</button>}
    </section>
  );
}

function Star({ className = "" }: { className?: string }) {
  return <svg viewBox="0 0 11 11" className={className} fill="currentColor" shapeRendering="crispEdges" aria-hidden><path d="M5 0h1v2h1v2h4v1h-1v1h-1v1h-1v2h1v2h-2v-1h-1v-1h-1v1h-1v1h-2v-2h1v-2h-1v-1h-1v-1h-1v-1h4v-2h1z" /></svg>;
}

/** Opens by itself when quests were won, with the stars flying in and anything they unlocked. */
export function QuestWins({ data }: { data: Dashboard }) {
  const { won, unlocked } = data.quests;
  const queries = useQueryClient();
  const dialog = useRef<HTMLDialogElement>(null);
  const seen = useMutation({ mutationFn: questsSeen, onSuccess: (fresh) => queries.setQueryData(["dashboard"], fresh) });
  const waiting = won.length > 0 && !seen.isPending && !seen.isSuccess;
  useEffect(() => {
    if (!waiting || dialog.current!.open) return;
    dialog.current!.showModal();
    void queries.invalidateQueries({ queryKey: ["quests"] });
    try {
      [659, 784, 988, 1319].forEach((pitch, n) => setTimeout(() => beep(pitch, 0.16), n * 110));
    } catch {
      // Some browsers allow sound only after a tap.
    }
  }, [waiting, queries]);
  const reset = seen.reset;
  useEffect(() => {
    if (!won.length) reset();
  }, [won.length, reset]);
  const close = () => {
    dialog.current!.close();
    seen.mutate();
  };
  return (
    <dialog ref={dialog} data-world={data.player.universe} aria-labelledby="quest-won" onCancel={(event) => { event.preventDefault(); close(); }} className="celebration m-auto max-h-[92dvh] w-[min(26rem,calc(100vw-2rem))] !bg-none !bg-transparent backdrop:bg-black/80">
      <div className="grid justify-items-center gap-5 pt-6 text-center">
        <span aria-hidden className="flex items-end justify-center gap-3 text-[#ffd23f]">
          {won.slice(0, 5).map((_, n) => <span key={n} className="star-in" style={{ animationDelay: `${n * 0.16}s` }}><Star className={n === 0 ? "size-24" : "size-14"} /></span>)}
        </span>
        <section className="slate relative grid w-full gap-4 p-6">
          <h2 id="quest-won" className="font-pixel text-4xl leading-tight font-bold">{plural(won.length, "Quest won", "{n} quests won")}</h2>
          <ul className="grid gap-2 text-left">
            {won.slice(0, 6).map(({ title, xp }, n) => <li key={n} className="flex items-baseline justify-between gap-4 bg-[#0003] px-4 py-2.5 shadow-[inset_0_0_0_2px_#fff1]"><span className="font-bold">{title}</span><span className="shrink-0 font-pixel text-lg font-bold text-[var(--accent)]">+{big(xp)} XP</span></li>)}
          </ul>
          {unlocked.map((name) => <p key={name} className="text-lg leading-snug font-bold">{t("Unlocked: {name}. Put it on at the Quest Board.", { name: t(name) })}</p>)}
          <button type="button" autoFocus onClick={close} className="gold-key mx-auto mt-1 mb-2">{t("Carry on")}</button>
        </section>
      </div>
    </dialog>
  );
}
