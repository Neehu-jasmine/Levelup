"use client";

import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { type Dashboard, getStats, type Stats as Numbers } from "@/lib/api";
import { shortDay } from "@/lib/dates";
import { EFFORTS } from "@/lib/options";
import { DotNumber } from "./DotTimer";
import { plural, t } from "@/lib/text";

const EXCUSES = { later: "“I’ll do it later”", no_time: "“I had no time”", no_mood: "“Not in the mood”", weather: "“The weather”", no_equipment: "“I have no equipment”", no_space: "“There’s no space”", tired: "“I was tired”", other: "Something more creative" };
const KINDS = { strength: "Strength", stamina: "Stamina", mobility: "Mobility", gym: "Gym" };

export function Stats({ data }: { data: Dashboard }) {
  const { data: stats, error, refetch } = useQuery({ queryKey: ["stats", data.progress], queryFn: getStats });
  if (error) {
    return (
      <div className="grid justify-items-start gap-6">
        <p role="alert" className="text-lg font-bold">{error.message}</p>
        <button type="button" onClick={() => refetch()} className="stone-key">{t("Try again")}</button>
      </div>
    );
  }
  if (!stats) return <p className="text-lg">{t("Counting your reps.")}</p>;
  if (stats.missions === 0) {
    return <p className="slate p-7 text-lg leading-snug">{t("Finish your first mission and your numbers start here. An empty chart is just a chart with potential.")}</p>;
  }
  const slug = data.player.universe;
  const excuses = Object.values(stats.excuses).reduce((a, b) => a + b, 0);
  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <div className="grid grid-cols-2 gap-5 sm:grid-cols-4 lg:col-span-2">
        {[
          [stats.minutes, t("minutes trained")],
          [stats.missions, plural(stats.missions, "mission done", "missions done")],
          [stats.streak, t("training days in a row")],
          [stats.best_streak, t("best run of days")],
        ].map(([number, label]) => (
          <div key={label} className="slate grid content-start gap-3 p-5">
            <DotNumber text={String(number)} slug={slug} className="h-10 justify-self-start sm:h-12" />
            <p className="leading-tight font-bold">{label}</p>
          </div>
        ))}
      </div>
      <Panel title={t("Minutes each week")} className="lg:col-span-2"><Weeks weeks={stats.weeks.map(({ start, minutes }) => ({ start, value: minutes }))} spoken={(n) => t("{n} min", { n })} /></Panel>
      <Panel title={t("What you trained")}><Bars unit="min" rows={Object.entries(KINDS).map(([key, label]) => [t(label), stats.kinds[key as keyof Numbers["kinds"]]])} /></Panel>
      <Panel title={t("How hard it felt")}><Efforts efforts={stats.efforts} /></Panel>
      <Panel title={t("Your favourite excuses")}>
        {excuses ? (
          <Bars unit="days" rows={Object.entries(EXCUSES).map(([key, label]) => [t(label), stats.excuses[key as keyof Numbers["excuses"]]])} />
        ) : (
          <p className="text-lg leading-snug">{t("None on record. Your mentor finds this suspicious.")}</p>
        )}
      </Panel>
      <Panel title={t("Dares")}>
        <p className="text-lg leading-snug">
          {stats.dares.accepted
            ? t("You said “watch me” on {accepted} and kept your word on {kept}.", { accepted: days(stats.dares.accepted), kept: days(stats.dares.kept) })
            : t("Tell your mentor “watch me”, finish that day’s mission, and it is counted here.")}
        </p>
        <p className="mt-3 text-lg leading-snug">
          {stats.rest_days ? t("You rested on {days} when you needed to. That counts as training well.", { days: days(stats.rest_days) }) : t("Rest days will show here too. They never count against you.")}
        </p>
      </Panel>
    </div>
  );
}

const days = (n: number) => plural(n, "{n} day", "{n} days");

const UNITS = {
  min: (n: number) => t("{n} min", { n }),
  days,
  sets: (n: number) => plural(n, "{n} set", "{n} sets"),
};

export const Panel = ({ title, className = "", children }: { title: string; className?: string; children: ReactNode }) => (
  <section className={`slate p-6 ${className}`}>
    <h2 className="mb-5 font-pixel text-xl font-bold">{title}</h2>
    {children}
  </section>
);

/** One bar for each of the last eight weeks. */
export function Weeks({ weeks, spoken }: { weeks: { start: string; value: number }[]; spoken: (value: number) => string }) {
  const most = Math.max(...weeks.map((week) => week.value), 1);
  return (
    <ol className="grid h-56 grid-cols-[repeat(8,minmax(0,1fr))] gap-1.5 sm:gap-4">
      {weeks.map((week, n) => (
        <li key={week.start} className="grid grid-rows-[1fr_auto] gap-2 text-center">
          <span className="flex flex-col justify-end border-b-2 border-[var(--soft)]/50">
            <span className="mb-1 font-bold tabular-nums"><span aria-hidden>{week.value || ""}</span><span className="sr-only">{spoken(week.value)}</span></span>
            <span className="mx-auto w-full max-w-10 bg-[var(--accent)]" style={{ height: `${(week.value / most) * 80}%` }} />
          </span>
          <span className="min-h-8 text-xs leading-tight text-[var(--soft)] sm:text-sm">
            {n === weeks.length - 1 ? t("This week") : shortDay(week.start)}
          </span>
        </li>
      ))}
    </ol>
  );
}

export function Bars({ rows, unit }: { rows: [string, number][]; unit: keyof typeof UNITS }) {
  const most = Math.max(...rows.map(([, value]) => value), 1);
  return (
    <ul className="grid gap-4">
      {rows.map(([label, value]) => (
        <li key={label} className="grid gap-1.5">
          <span className="flex justify-between gap-4 leading-tight"><span className="font-bold">{label}</span><span className="shrink-0 tabular-nums">{UNITS[unit](value)}</span></span>
          <span className="block h-3 bg-[#0005]"><span className="block h-full bg-[var(--accent)]" style={{ width: `${(value / most) * 100}%` }} /></span>
        </li>
      ))}
    </ul>
  );
}

/** One square for each of the last ten missions, higher when it felt harder. */
function Efforts({ efforts }: { efforts: Numbers["efforts"] }) {
  return (
    <ol className="grid h-44 grid-flow-col justify-start gap-1.5 sm:gap-2" aria-label={t("The last ten missions, oldest first")}>
      {efforts.map(({ date, effort }) => (
        <li key={date} title={`${shortDay(date)}: ${t(EFFORTS[effort - 1])}`} className="grid w-[clamp(1rem,5vw,1.750rem)] grid-rows-5 gap-1.5">
          {EFFORTS.map((_, n) => <span key={n} className={5 - n <= effort ? "bg-[var(--accent)]" : "bg-[#0005]"} />)}
          <span className="sr-only">{shortDay(date)}: {t(EFFORTS[effort - 1])}</span>
        </li>
      ))}
      <li aria-hidden className="ml-2 flex flex-col justify-between text-sm text-[var(--soft)]"><span>{t("Too hard")}</span><span>{t("Just right")}</span><span>{t("Very easy")}</span></li>
    </ol>
  );
}
