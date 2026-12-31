"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { type ReactNode, useRef, useState } from "react";
import { type Dashboard, type Journey, type JourneyDay, reviewJourney } from "@/lib/api";
import { type AvatarSlug, moodOf } from "@/lib/avatar";
import { dayAndDate } from "@/lib/dates";
import { EFFORTS } from "@/lib/options";
import { JOURNEY, JOURNEY_XP } from "@/lib/journey";
import { Art } from "./Art";
import { AvatarFace } from "./Avatar";
import { Icon } from "./Icon";
import { t } from "@/lib/text";


/** The four days, waiting for a player: shown on the landing page. */
export function JourneyPreview() {
  return (
    <section id="journey" className="game-paper morning-paper relative">
      <Corners />
      <div className="relative mx-auto max-w-7xl px-5 py-20 lg:px-10">
        <Heading reward={t("Total reward: {xp} XP", { xp: JOURNEY_XP })} level={2} />
        <ol className="mt-9 grid gap-6 sm:grid-cols-2 xl:grid-cols-4">
          {JOURNEY.map((chapter, n) => (
            <li key={chapter.title} className="grid">
              <Link href="/start" className="day-card group">
                <Face n={n} when="" count={t("{n} missions", { n: chapter.missions })} />
              </Link>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

/** The same four days for someone playing, with their own dates, ticks and XP. */
export function JourneyBoard({ data, onTrain, onMentor }: { data: Dashboard; onTrain: () => void; onMentor: () => void }) {
  const { journey } = data;
  const [open, setOpen] = useState(0);
  const dialog = useRef<HTMLDialogElement>(null);
  const go = (then: () => void) => () => {
    dialog.current!.close();
    then();
  };
  return (
    <div className="relative mx-auto max-w-7xl px-4 pt-10 pb-36 lg:px-10 lg:pt-14">
      <Heading face={<AvatarFace avatar={data.player.avatar} mood={moodOf(data)} className="size-16 sm:size-20 lg:size-24" />} reward={t("{earned} of {total} XP earned", { earned: journey.earned, total: journey.total })} level={1} />
      <ol className="mt-8 grid gap-6 sm:grid-cols-2 xl:grid-cols-4">
        {journey.days.map((item) => (
          <li key={item.day} className="grid">
            <button
              type="button"
              onClick={() => {
                setOpen(item.day);
                dialog.current!.showModal();
              }}
              className={`day-card group text-left ${item.state === "today" ? "day-card-today" : ""}`}
            >
              <Face n={item.day} when={dayAndDate(item.date)} state={item.state} count={t("{done} of {total} missions", { done: done(item), total: item.missions.length })} />
            </button>
          </li>
        ))}
      </ol>
      <p className="mt-7 max-w-2xl leading-relaxed">
        {t("Miss a day or need to rest? The journey waits for you, and the dates move along.")}
      </p>
      <dialog
        ref={dialog}
        aria-labelledby="day-title"
        onClick={(event) => event.target === event.currentTarget && event.currentTarget.close()}
        className="game-paper m-auto max-h-[calc(100dvh-2rem)] w-[min(32rem,calc(100vw-2rem))] overflow-y-auto text-[#1b1f5e] shadow-[0_0_0_4px_#1b1f5e,0_24px_60px_#0009] backdrop:bg-[#0a1236cc]"
      >
        <DayDetail avatar={data.player.avatar} item={journey.days[open]} journey={journey} onTrain={go(onTrain)} onMentor={go(onMentor)} onClose={() => dialog.current!.close()} />
      </dialog>
    </div>
  );
}

const done = (item: JourneyDay) => item.missions.filter((mission) => mission.done).length;

function Heading({ reward, level, face }: { reward: string; level: 1 | 2; face?: ReactNode }) {
  const Title = level === 1 ? "h1" : "h2";
  return (
    <header className="flex flex-wrap items-center justify-between gap-x-8 gap-y-5">
      <div>
        <p className="font-pixel text-sm tracking-wider uppercase">LEVELUP / {t("Workout Journey")}</p>
        <Title className="mt-1 flex items-center gap-4 font-pixel text-5xl leading-none font-bold lg:text-6xl">
          <span className="uppercase">{t("Day 0 to Day 3")}</span> <Dumbbell className="w-14 shrink-0 lg:w-16" />
        </Title>
        <p className="mt-3 max-w-2xl text-lg leading-snug font-medium">
          {t("Your first four days of fitness adventure. Build the foundation, gain momentum and earn your first milestone!")}
        </p>
      </div>
      <div className="flex items-center gap-5">
        {face}
        <p className="reward flex items-center gap-3 font-pixel text-base font-semibold tabular-nums min-[380px]:text-lg"><Star /> {reward}</p>
      </div>
    </header>
  );
}

function Face({ n, when, count, state }: { n: number; when: string; count: string; state?: JourneyDay["state"] }) {
  const { art, title, text } = JOURNEY[n];
  return (
    <>
      <span className="relative block overflow-hidden">
        <Art name={art} lazy sizes="(min-width: 1280px) 300px, (min-width: 640px) 46vw, 92vw" className={`h-auto w-full transition-transform duration-500 group-hover:scale-105 ${state === "ahead" ? "brightness-[.62] saturate-[.7]" : ""}`} />
        {state === "ahead" && <Badge><Lock /> {t("Locked")}</Badge>}
        {state === "today" && <Badge className="bg-[#ffc53d] text-[#2b1602]">{t("Today")}</Badge>}
        {state === "done" && <Badge className="bg-[#2f9a5c] text-white">{t("Workout done")}</Badge>}
      </span>
      <span className="flex grow flex-col p-4 pt-3.5">
        <span className="flex items-center gap-2 font-pixel text-sm font-medium tracking-wide uppercase"><Calendar /> {t("Day {n}", { n })}{when && ` · ${when}`}</span>
        <span className="mt-2 font-pixel text-2xl leading-none font-bold">{title}</span>
        <span className="mt-2.5 leading-snug">{t(text)}</span>
        <span className="mt-auto flex items-center justify-between gap-3 pt-4">
          <span className="flex items-center gap-2 font-pixel font-semibold tabular-nums"><Dumbbell className="w-7" /> {count}</span>
          <span className="arrow-key grid size-10 place-items-center"><Icon name="send" className="size-5" /></span>
        </span>
      </span>
    </>
  );
}

const Badge = ({ children, className = "bg-[#142152] text-white" }: { children: ReactNode; className?: string }) => (
  <span className={`absolute top-3 left-3 flex items-center gap-1.5 px-2.5 py-1 font-pixel text-sm font-semibold shadow-[0_0_0_3px_#0a1236] ${className}`}>{children}</span>
);

function DayDetail({ avatar, item, journey, onTrain, onMentor, onClose }: {
  avatar: AvatarSlug;
  item: JourneyDay;
  journey: Journey;
  onTrain: () => void;
  onMentor: () => void;
  onClose: () => void;
}) {
  const { art, title, text } = JOURNEY[item.day];
  const queries = useQueryClient();
  const look = useMutation({
    mutationFn: reviewJourney,
    onSuccess: (fresh) => queries.setQueryData(["dashboard"], fresh),
  });
  const waiting = (key: string) => item.missions.some((mission) => mission.key === key && !mission.done);
  const reviewed = item.day === 3 && journey.review && !waiting("review");
  return (
    <>
      <Art name={art} sizes="512px" className="h-auto w-full" />
      <div className="grid gap-4 p-5 sm:p-6">
        <div>
          <p className="flex items-center gap-2 font-pixel text-sm uppercase"><Calendar /> {t("Day {day} · {date}", { day: item.day, date: dayAndDate(item.date) })}</p>
          <h2 id="day-title" className="mt-1 font-pixel text-3xl leading-tight font-bold">{title}</h2>
          <p className="mt-1 leading-snug">{t(text)}</p>
        </div>
        <ul className="grid">
          {item.missions.map((mission) => (
            <li key={mission.key} className="flex items-center gap-3 border-t-2 border-[#1b1f5e26] py-2.5">
              <span className={`grid size-7 shrink-0 place-items-center shadow-[inset_0_0_0_3px_#1b1f5e] ${mission.done ? "bg-[#2f9a5c] text-white" : "bg-white"}`}>
                {mission.done && <Tick />}
              </span>
              <span className="grow leading-tight font-semibold">{t(mission.title)}<span className="sr-only">, {mission.done ? t("done") : t("not done yet")}</span></span>
              <span className="shrink-0 font-pixel font-semibold tabular-nums">{mission.xp} XP</span>
            </li>
          ))}
        </ul>
        {reviewed && <Milestone review={journey.review!} avatar={avatar} />}
        <p role="alert" className="font-bold text-[#b3262b] empty:hidden">{look.error?.message}</p>
        <div className="grid justify-items-stretch gap-6 px-1 pb-3 sm:flex sm:flex-wrap sm:gap-4">
          {item.state === "today" && <button type="button" onClick={onTrain} className="gold-key gold-key-small">{t("Start the workout")}</button>}
          {item.state !== "ahead" && waiting("mentor") && <button type="button" onClick={onMentor} className="stone-key">{t("Talk to your mentor")}</button>}
          {item.state === "done" && waiting("review") && <button type="button" disabled={look.isPending} onClick={() => look.mutate()} className="gold-key gold-key-small">{t("See how far you’ve come")}</button>}
          <button type="button" onClick={onClose} className="min-h-12 px-2 font-pixel font-semibold underline underline-offset-4">{t("Close")}</button>
        </div>
        {item.state === "ahead" && <p className="-mt-3 leading-snug">{item.day > 0 ? t("Opens on {date}, once the Day {n} workout is done.", { date: dayAndDate(item.date), n: item.day - 1 }) : t("Opens on {date}.", { date: dayAndDate(item.date) })}</p>}
      </div>
    </>
  );
}

const showMe = (box: HTMLElement | null) => box?.scrollIntoView({ block: "center" });

function Milestone({ review, avatar }: { review: NonNullable<Journey["review"]>; avatar: AvatarSlug }) {
  return (
    <div ref={showMe} className="flex items-center gap-4 bg-[#142152] p-4 text-white shadow-[inset_0_0_0_3px_#ffc53d]">
      <AvatarFace avatar={avatar} mood="happy" className="size-20" />
      <div>
      <p className="font-pixel text-xl font-bold text-[#ffc53d]">{t("Your first milestone")}</p>
      <p className="mt-1 leading-relaxed">
        {t("You trained for {minutes} minutes across {workouts} workouts. Day 0 felt: {first}. Day 3 felt: {last}.", { minutes: review.minutes, workouts: review.workouts, first: t(EFFORTS[review.first_effort - 1]), last: t(EFFORTS[review.last_effort - 1]) })}
      </p>
      </div>
    </div>
  );
}

/** On the home screen: where the player is on the journey, and the way to it. */
export function JourneyStrip({ journey, onOpen }: { journey: Journey; onOpen: () => void }) {
  const today = journey.days.find((item) => item.state === "today") ?? journey.days.find((item) => item.state === "done" && done(item) < item.missions.length) ?? journey.days.find((item) => item.state === "ahead");
  if (!today) return null;
  return (
    <button type="button" onClick={onOpen} className="day-card day-card-row group text-left">
      <Art name={JOURNEY[today.day].art} sizes="160px" className="h-full w-24 shrink-0 object-cover min-[380px]:w-32" />
      <span className="grid grow content-center gap-1 p-3.5">
        <span className="font-pixel text-sm">{t("Day {day} of your journey", { day: today.day })}</span>
        <span className="font-pixel text-xl leading-tight font-bold">{JOURNEY[today.day].title}</span>
        <span className="text-sm font-semibold tabular-nums">{t("{done} of {total} missions done", { done: done(today), total: today.missions.length })}</span>
      </span>
      <span className="arrow-key mr-3 grid size-10 shrink-0 place-items-center self-center"><Icon name="send" className="size-5" /></span>
    </button>
  );
}

/** Mossy stone in the corners of the paper. */
export const Corners = () => (
  <div aria-hidden className="pointer-events-none absolute inset-0 overflow-hidden">
    <Art name="corner" lazy sizes="190px" className="absolute top-0 right-0 h-auto w-24 lg:w-44" />
    <Art name="corner" lazy sizes="190px" className="absolute bottom-0 left-0 h-auto w-24 rotate-180 lg:w-44" />
  </div>
);

// Small pictures made of squares, one letter for each colour.
const COLORS: Record<string, string> = { k: "#1b1f5e", s: "#8f98b8", l: "#d5dbec", w: "#a9683c", y: "#ffc53d", o: "#e8891c", r: "#e23a35", c: "#fff8e6", g: "#ffffff" };

function Pixels({ rows, className }: { rows: string[]; className: string }) {
  return (
    <svg viewBox={`0 0 ${rows[0].length} ${rows.length}`} className={className} shapeRendering="crispEdges" aria-hidden>
      {rows.flatMap((row, y) => [...row].map((letter, x) => COLORS[letter] && <path key={`${x} ${y}`} d={`M${x} ${y}h1v1h-1z`} fill={COLORS[letter]} />))}
    </svg>
  );
}
const Dumbbell = ({ className }: { className: string }) => (
  <Pixels className={className} rows={[".kkk........kkk.", "kklsk......klskk", "klsskkkkkkkklssk", "klsskwwwwwwklssk", "klsskkkkkkkklssk", "kklsk......klskk", ".kkk........kkk."]} />
);
const Calendar = () => (
  <Pixels className="size-5 shrink-0" rows={[".k......k.", "krrkrrkrrk", "krrrrrrrrk", "kkkkkkkkkk", "kcccccccck", "kckckckcck", "kcccccccck", "kckckcccck", "kcccccccck", "kkkkkkkkkk"]} />
);
const Star = () => (
  <Pixels className="size-8 shrink-0" rows={[".....kk.....", "....kyyk....", "....kyyk....", "kkkkyyyykkkk", "kyygyyyyyyok", ".kygyyyyyok.", "..kyyyyyok..", "..kyyyyyok..", ".kyyyooyyok.", ".kyookkooyk.", ".kkk....kkk."]} />
);
const Lock = () => <Pixels className="w-3.5" rows={["..ggg..", ".g...g.", ".g...g.", "ggggggg", "ggg.ggg", "ggg.ggg", "ggggggg"]} />;
const Tick = () => <Pixels className="w-4" rows={[".......g", "......gg", "g....gg.", "gg..gg..", ".gggg...", "..gg...."]} />;
