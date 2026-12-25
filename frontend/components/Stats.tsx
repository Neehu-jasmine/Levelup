"use client";

import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { type Dashboard, getStats, type Stats as Numbers } from "@/lib/api";
import { shortDay } from "@/lib/dates";
import { DotNumber } from "./DotTimer";

const EXCUSES = { later: "“I’ll do it later”", no_time: "“I had no time”", no_mood: "“Not in the mood”", weather: "“The weather”", no_equipment: "“I have no equipment”", no_space: "“There’s no space”", other: "Something more creative" };
const KINDS = { strength: "Strength", stamina: "Stamina", mobility: "Mobility" };
const EFFORTS = ["Very easy", "Easy", "Just right", "Hard", "Too hard"];

export function Stats({ data }: { data: Dashboard }) {
  const { data: stats, error, refetch } = useQuery({ queryKey: ["stats", data.progress], queryFn: getStats });
  if (error) {
    return (
      <div className="grid justify-items-start gap-6">
        <p role="alert" className="text-lg font-bold">{error.message}</p>
        <button type="button" onClick={() => refetch()} className="stone-key">Try again</button>
      </div>
    );
  }
  if (!stats) return <p className="text-lg">Counting your reps.</p>;
  if (stats.missions === 0) {
    return <p className="slate p-7 text-lg leading-snug">Finish your first mission and your numbers start here. An empty chart is just a chart with potential.</p>;
  }
  const slug = data.player.universe;
  const excuses = Object.values(stats.excuses).reduce((a, b) => a + b, 0);
  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <div className="grid grid-cols-2 gap-5 sm:grid-cols-4 lg:col-span-2">
        {[
          [stats.minutes, "minutes trained"],
          [stats.missions, stats.missions === 1 ? "mission done" : "missions done"],
          [stats.streak, "training days in a row"],
          [stats.best_streak, "best run of days"],
        ].map(([number, label]) => (
          <div key={label} className="slate grid content-start gap-3 p-5">
            <DotNumber text={String(number)} slug={slug} className="h-10 justify-self-start sm:h-12" />
            <p className="leading-tight font-bold">{label}</p>
          </div>
        ))}
      </div>
      <Panel title="Minutes each week" className="lg:col-span-2"><Weeks weeks={stats.weeks} /></Panel>
      <Panel title="What you trained"><Bars unit="min" rows={Object.entries(KINDS).map(([key, label]) => [label, stats.kinds[key as keyof Numbers["kinds"]]])} /></Panel>
      <Panel title="How hard it felt"><Efforts efforts={stats.efforts} /></Panel>
      <Panel title="Your favourite excuses">
        {excuses ? (
          <Bars unit="days" rows={Object.entries(EXCUSES).map(([key, label]) => [label, stats.excuses[key as keyof Numbers["excuses"]]])} />
        ) : (
          <p className="text-lg leading-snug">None on record. Your mentor finds this suspicious.</p>
        )}
      </Panel>
      <Panel title="Dares">
        <p className="text-lg leading-snug">
          {stats.dares.accepted
            ? `You said “watch me” on ${days(stats.dares.accepted)} and kept your word on ${stats.dares.kept}.`
            : "Tell your mentor “watch me”, finish that day’s mission, and it is counted here."}
        </p>
        <p className="mt-3 text-lg leading-snug">
          {stats.rest_days ? `You rested on ${days(stats.rest_days)} when you needed to. That counts as training well.` : "Rest days will show here too. They never count against you."}
        </p>
      </Panel>
    </div>
  );
}

const days = (n: number) => `${n} ${n === 1 ? "day" : "days"}`;

const Panel = ({ title, className = "", children }: { title: string; className?: string; children: ReactNode }) => (
  <section className={`slate p-6 ${className}`}>
    <h2 className="mb-5 font-pixel text-xl font-bold">{title}</h2>
    {children}
  </section>
);

function Weeks({ weeks }: { weeks: Numbers["weeks"] }) {
  const most = Math.max(...weeks.map((week) => week.minutes), 1);
  return (
    <ol className="grid h-56 grid-cols-[repeat(8,minmax(0,1fr))] gap-1.5 sm:gap-4">
      {weeks.map((week, n) => (
        <li key={week.start} className="grid grid-rows-[1fr_auto] gap-2 text-center">
          <span className="flex flex-col justify-end border-b-2 border-[var(--soft)]/50">
            <span className="mb-1 font-bold tabular-nums">{week.minutes || ""}<span className="sr-only">{week.minutes ? " minutes" : "0 minutes"}</span></span>
            <span className="mx-auto w-full max-w-10 bg-[var(--accent)]" style={{ height: `${(week.minutes / most) * 80}%` }} />
          </span>
          <span className="text-xs leading-tight text-[var(--soft)] sm:text-sm">
            <span className="sr-only">Week of </span>{n === weeks.length - 1 ? "This week" : shortDay(week.start)}
          </span>
        </li>
      ))}
    </ol>
  );
}

function Bars({ rows, unit }: { rows: [string, number][]; unit: "min" | "days" }) {
  const most = Math.max(...rows.map(([, value]) => value), 1);
  return (
    <ul className="grid gap-4">
      {rows.map(([label, value]) => (
        <li key={label} className="grid gap-1.5">
          <span className="flex justify-between gap-4 leading-tight"><span className="font-bold">{label}</span><span className="shrink-0 tabular-nums">{unit === "days" ? days(value) : `${value} min`}</span></span>
          <span className="block h-3 bg-[#0005]"><span className="block h-full bg-[var(--accent)]" style={{ width: `${(value / most) * 100}%` }} /></span>
        </li>
      ))}
    </ul>
  );
}

/** One square for each of the last ten missions, higher when it felt harder. */
function Efforts({ efforts }: { efforts: Numbers["efforts"] }) {
  return (
    <ol className="grid h-44 grid-flow-col justify-start gap-1.5 sm:gap-2" aria-label="The last ten missions, oldest first">
      {efforts.map(({ date, effort }) => (
        <li key={date} title={`${shortDay(date)}: ${EFFORTS[effort - 1]}`} className="grid w-[clamp(1rem,5vw,1.750rem)] grid-rows-5 gap-1.5">
          {EFFORTS.map((_, n) => <span key={n} className={5 - n <= effort ? "bg-[var(--accent)]" : "bg-[#0005]"} />)}
          <span className="sr-only">{shortDay(date)}: {EFFORTS[effort - 1]}</span>
        </li>
      ))}
      <li aria-hidden className="ml-2 flex flex-col justify-between text-sm text-[var(--soft)]"><span>Too hard</span><span>Just right</span><span>Very easy</span></li>
    </ol>
  );
}
