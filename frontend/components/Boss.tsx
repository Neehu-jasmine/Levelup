"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { type Dashboard, getBoard, joinBoard, leaveBoard } from "@/lib/api";
import { dayAndDate } from "@/lib/dates";
import { beep } from "@/lib/sound";
import { plural, t } from "@/lib/text";
import { useVoice } from "@/lib/voice";
import { Art } from "./Art";
import { AvatarFace } from "./Avatar";
import { DotNumber } from "./DotTimer";
import { Icon } from "./Icon";
import { Portrait } from "./Portrait";

type Kind = Dashboard["boss"]["hits"][number]["kind"];
export const HITS: { value: Kind; label: string }[] = [
  { value: "mission", label: "Mission finished" },
  { value: "workout", label: "Gym workout finished" },
  { value: "part", label: "Mission partly done" },
  { value: "visit", label: "Gym visit" },
  { value: "record", label: "New personal record" },
  { value: "steps", label: "Step goal reached" },
  { value: "walk", label: "Walking mission done" },
];

export function BossStage({ data }: { data: Dashboard }) {
  const { boss, player } = data;
  return <Art name={`boss-${player.universe}`} alt={boss.name} className={`boss ${boss.beaten ? "boss-down" : ""}`} />;
}

/** This week's fight: how much health is left and what took the rest. */
export function Boss({ data, onTrain, onGym }: { data: Dashboard; onTrain: () => void; onGym: () => void }) {
  const { boss, score } = data;
  return (
    <div className="relative z-10 -mt-6 grid gap-7 lg:mt-0">
      <section className="slate grid gap-4 p-6">
        <h1 className="font-pixel text-3xl leading-tight font-bold">{boss.name}</h1>
        <p className="text-lg leading-snug">{t(boss.story)}</p>
        <Health boss={boss} />
        <p className="leading-snug">{line(data)}</p>
        {boss.last_week && <p className="leading-snug text-[var(--soft)]">{boss.last_week === "beaten" ? t("Last week: victory.") : t("Last week: it got away.")} {boss.wins > 0 && plural(boss.wins, "{n} win in all.", "{n} wins in all.")}</p>}
        {!boss.beaten && !score.resting_today && (
          <div className="mx-1 my-1 grid gap-6 sm:grid-cols-2">
            {!data.mission.completed && <button type="button" onClick={onTrain} className="gold-key"><Icon name="play" /> {t("Attack with a mission")}</button>}
            {!data.gym?.done_today && <button type="button" onClick={onGym} className={data.mission.completed ? "gold-key" : "stone-key"}><Icon name="train" /> {t("Attack at the gym")}</button>}
          </div>
        )}
      </section>
      <Commentary data={data} />
      <section aria-labelledby="hits" className="slate grid gap-4 p-6">
        <h2 id="hits" className="font-pixel text-xl leading-tight font-bold">{t("Hits this week")}</h2>
        {boss.hits.length ? (
          <ol className="grid gap-2">
            {boss.hits.toReversed().map((hit, n) => (
              <li key={n} className="flex items-center justify-between gap-4 bg-[#0003] px-4 py-2.5 shadow-[inset_0_0_0_2px_#fff1]">
                <span className="grid leading-tight"><span className="font-bold">{t(HITS.find(({ value }) => value === hit.kind)!.label)}</span><span className="text-sm text-[var(--soft)]">{dayAndDate(hit.day)}</span></span>
                <span className="font-pixel text-2xl font-bold text-[var(--accent)] tabular-nums">−{hit.damage}</span>
              </li>
            ))}
          </ol>
        ) : <p className="leading-snug">{t("None yet. It is getting comfortable.")}</p>}
        <details className="leading-snug text-[var(--soft)]">
          <summary className="cursor-pointer font-bold">{t("How the fight works")}</summary>
          <p className="mt-2">{t("A mission or a gym workout takes 100, half a mission 40, a step goal 40, a gym visit or a new record 30, and a walking mission 20. One day can take 200 at most.")}</p>
          <p className="mt-2">{t("Its health follows your training days, so keeping your plan always wins. A rest day for pain or illness makes it weaker. If it escapes, you lose nothing.")}</p>
        </details>
      </section>
      <Board data={data} />
    </div>
  );
}

function line({ boss, score }: Dashboard) {
  if (boss.beaten) return t("Beaten. It crawls back on Monday.");
  if (score.resting_today) return t("You’re resting today, and that made it weaker.");
  return plural(boss.days_left, "Last day of the fight. {xp} XP if you win.", "{n} days left. {xp} XP if you win.", { xp: boss.xp });
}

function Health({ boss }: { boss: Dashboard["boss"] }) {
  return (
    <div className="flex items-center gap-4">
      <div role="meter" aria-label={t("Health of {name}", { name: boss.name })} aria-valuemin={0} aria-valuemax={boss.health} aria-valuenow={boss.left} className="h-7 grow bg-[#0008] p-1 shadow-[0_0_0_3px_#000a]">
        <span className="block h-full bg-[#ff5a4d] shadow-[inset_0_5px_0_#ffb3a3,inset_0_-5px_0_#a3202c] transition-[width] duration-1000" style={{ width: `${(boss.left / boss.health) * 100}%` }} />
      </div>
      <p className="shrink-0 font-pixel text-xl font-bold tabular-nums">{boss.left} / {boss.health}</p>
    </div>
  );
}

function Commentary({ data }: { data: Dashboard }) {
  const { state, reply, english, problem, aboutBoss } = useVoice();
  const thinking = state === "thinking";
  return (
    <section aria-live="polite" className="slate grid gap-4 p-6">
      <div className="flex items-center gap-4">
        <Portrait slug={data.player.universe} className="size-16 shrink-0" />
        <h2 className="font-pixel text-xl leading-tight font-bold">{t("{name} is commentating", { name: data.mentor.name })}</h2>
      </div>
      {thinking ? <p className="text-lg leading-snug">{t("{name} is watching the replay.", { name: data.mentor.name })}</p> : reply && <p className="text-lg leading-snug font-medium">{reply}</p>}
      {!thinking && english && <p className="text-[var(--soft)]">{t("In English: {english}", { english })}</p>}
      {problem && <p role="alert" className="font-bold">{problem}</p>}
      {data.score.resting_today ? (
        <p className="leading-snug">{t("Not today. You’re resting, and nobody gets to joke about that.")}</p>
      ) : (
        <button type="button" disabled={thinking} onClick={aboutBoss} className="stone-key mx-1 mb-2 justify-self-start"><Icon name="sound" className="size-5" /> {reply ? t("Say it again, worse") : t("Hear the commentary")}</button>
      )}
    </section>
  );
}

/** Players of the same universe by the damage they did this week. Nobody is on it without asking. */
function Board({ data }: { data: Dashboard }) {
  const queries = useQueryClient();
  const { data: board, error } = useQuery({ queryKey: ["board", data.boss.left], queryFn: getBoard, placeholderData: (before) => before });
  const change = useMutation({ mutationFn: (join: boolean) => (join ? joinBoard() : leaveBoard()), onSuccess: (fresh) => queries.setQueryData(["board", data.boss.left], fresh) });
  const rows = board ? [...board.top, ...(board.you ? [board.you] : [])] : [];
  return (
    <section aria-labelledby="board" className="slate grid gap-4 p-6">
      <h2 id="board" className="font-pixel text-xl leading-tight font-bold">{t("Strongest hitters this week")}</h2>
      {rows.length > 0 ? (
        <ol className="grid gap-2">
          {rows.map((row) => (
            <li key={row.callsign} className={`flex items-center gap-4 px-3 py-2 ${row.you ? "bg-[#ffc53d] text-[#2b1602]" : "bg-[#0003] shadow-[inset_0_0_0_2px_#fff1]"}`}>
              <span className="w-7 text-center font-pixel text-xl font-bold tabular-nums">{row.place}</span>
              <AvatarFace avatar={row.avatar} className="size-10" />
              <span className="min-w-0 grow leading-tight font-bold">{row.callsign}{row.you && ` (${t("You")})`}</span>
              <span className="font-pixel text-xl font-bold tabular-nums">{row.damage}</span>
            </li>
          ))}
        </ol>
      ) : board && <p className="leading-snug">{t("Nobody is on the board yet this week.")}</p>}
      {board && (board.callsign ? (
        <p className="leading-snug">{t("You are {name} here.", { name: board.callsign })} <button type="button" disabled={change.isPending} onClick={() => change.mutate(false)} className="min-h-11 font-bold underline underline-offset-4">{t("Leave the board")}</button></p>
      ) : (
        <>
          <p className="leading-snug">{t("Join and others see an invented name, your avatar and your damage. Never your nickname.")}</p>
          <button type="button" disabled={change.isPending} onClick={() => change.mutate(true)} className="stone-key mx-1 mb-2 justify-self-start">{t("Join the board")}</button>
        </>
      ))}
      <p role="alert" className="font-bold empty:hidden">{(error ?? change.error)?.message}</p>
    </section>
  );
}

/** On the home screen: the boss and what is left of it. */
export function BossStrip({ data, onOpen }: { data: Dashboard; onOpen: () => void }) {
  const { boss, player } = data;
  return (
    <button type="button" onClick={onOpen} className="slate group grid grid-cols-[7.5rem_1fr] items-center gap-4 p-5 text-left sm:grid-cols-[9rem_1fr]">
      <Art name={`boss-${player.universe}`} className={`h-auto w-full transition-transform group-hover:-translate-y-1 ${boss.beaten ? "opacity-60 grayscale" : ""}`} />
      <span className="grid min-w-0 gap-2.5">
        <span className="flex items-start justify-between gap-3">
          <span className="font-pixel text-xl leading-tight font-bold">{boss.name}</span>
          <Icon name="send" className="mt-0.5 size-5 shrink-0 transition-transform group-hover:translate-x-1" />
        </span>
        <span className="block h-5 bg-[#0008] p-[3px] shadow-[0_0_0_2px_#000a]"><span className="block h-full bg-[#ff5a4d] shadow-[inset_0_3px_0_#ffb3a3]" style={{ width: `${(boss.left / boss.health) * 100}%` }} /></span>
        <span className="leading-snug">{line(data)}</span>
      </span>
    </button>
  );
}

/** Fills the screen once when a level or the weekly boss falls, wherever the player is. */
export function Celebration({ data }: { data: Dashboard }) {
  const { boss, player, progress } = data;
  const seen = useRef({ level: progress.level, beaten: boss.beaten });
  const dialog = useRef<HTMLDialogElement>(null);
  const [won, setWon] = useState<"level" | "boss" | null>(null);
  const [next, setNext] = useState(false);
  useEffect(() => {
    const before = seen.current;
    seen.current = { level: progress.level, beaten: boss.beaten };
    const level = progress.level > before.level;
    const down = boss.beaten && !before.beaten;
    if (!level && !down) return;
    setWon(down ? "boss" : "level");
    setNext(down && level);
  }, [progress.level, boss.beaten]);
  useEffect(() => {
    if (!won) return;
    if (!dialog.current!.open) dialog.current!.showModal();
    try {
      [523, 659, 784, 1047].forEach((pitch, n) => setTimeout(() => beep(pitch, 0.2), n * 130));
    } catch {
      // Some browsers allow sound only after a tap.
    }
  }, [won]);
  const close = () => {
    if (won === "boss" && next) return setWon("level");
    dialog.current!.close();
    setWon(null);
  };
  return (
    <dialog ref={dialog} data-world={player.universe} aria-labelledby="won" onCancel={(event) => { event.preventDefault(); close(); }} className="celebration m-auto w-[min(26rem,calc(100vw-2rem))] overflow-visible !bg-none !bg-transparent backdrop:bg-black/80">
      {won && (
        <div key={won} className="grid justify-items-center gap-5 text-center">
          <span aria-hidden className="burst" />
          {won === "boss" ? <Art name={`boss-${player.universe}`} className="boss-falls h-auto w-64" /> : <DotNumber text={String(progress.level)} slug={player.universe} className="badge-in h-36 text-[var(--accent)]" />}
          <section className="slate relative grid w-full gap-3 p-6">
            <h2 id="won" className="font-pixel text-4xl leading-tight font-bold">{won === "boss" ? t("{name} is down", { name: boss.name }) : t("Level {n}", { n: progress.level })}</h2>
            <p className="text-lg leading-snug">{won === "boss" ? t("{xp} XP and a week of silence from {name}.", { xp: boss.xp, name: data.mentor.name }) : t("{n} XP to the next one.", { n: progress.level_to - progress.xp })}</p>
            <button type="button" autoFocus onClick={close} className="gold-key mx-auto mt-2 mb-2">{t("Carry on")}</button>
          </section>
        </div>
      )}
    </dialog>
  );
}
