"use client";

import { type PointerEvent, useState } from "react";
import type { Slug } from "@/lib/api";
import { shortDay } from "@/lib/dates";
import { type GymLog as Log, type LiftPoint, muscleName } from "@/lib/gym";
import { EFFORTS } from "@/lib/options";
import { plural, t } from "@/lib/text";
import { DotNumber } from "./DotTimer";
import { Bars, Panel, Weeks } from "./Stats";

/** Everything the player lifted: this week, records, strength over time and each workout. */
export function GymLog({ log, slug }: { log: Log; slug: Slug }) {
  if (!log.total) return <p className="slate max-w-2xl p-7 text-lg leading-snug">{t("Finish your first gym workout and your numbers start here. Your mentor has already bet against it.")}</p>;
  const week = log.weeks[log.weeks.length - 1];
  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <div className="grid grid-cols-2 gap-5 sm:grid-cols-4 lg:col-span-2">
        {[
          [week.days, t("gym days this week")],
          [week.sets, t("sets this week")],
          [week.volume, t("kg lifted this week")],
          [log.total, t("gym workouts in all")],
        ].map(([number, label]) => (
          <div key={label} className="slate grid content-start gap-3 p-5">
            <DotNumber text={String(number)} slug={slug} className="h-9 max-w-full justify-self-start sm:h-11" />
            <p className="leading-tight font-bold">{label}</p>
          </div>
        ))}
      </div>
      <Strength lifts={log.lifts} />
      <Panel title={t("Sets each week")}><Weeks weeks={log.weeks.map(({ start, sets }) => ({ start, value: sets }))} spoken={(n) => plural(n, "{n} set", "{n} sets")} /></Panel>
      <Panel title={t("Muscles this week")}>
        <Bars unit="sets" rows={log.muscles.map(({ muscle, sets }) => [t(muscleName(muscle)), sets])} />
      </Panel>
      <Panel title={t("Your best sets")} className="lg:col-span-2">
        <ul className="grid gap-x-8 gap-y-3 sm:grid-cols-2">
          {log.records.map((record) => (
            <li key={record.name} className="flex items-baseline justify-between gap-4 border-b-2 border-[#fff1] pb-2">
              <span className="leading-tight font-bold">{t(record.name)}<span className="block text-sm font-normal text-[var(--soft)]">{shortDay(record.date)}</span></span>
              <span className="shrink-0 font-bold tabular-nums">{best(record, heldLift(log, record.name))}</span>
            </li>
          ))}
        </ul>
      </Panel>
      <section aria-labelledby="gym-days" className="grid gap-4 lg:col-span-2">
        <h2 id="gym-days" className="font-pixel text-2xl font-bold">{t("Your workouts")}</h2>
        {log.workouts.map((workout) => (
          <details key={workout.id} className="slate p-5">
            <summary className="flex cursor-pointer flex-wrap items-baseline justify-between gap-x-5 gap-y-1">
              <span className="font-pixel text-xl leading-tight font-bold">{t(workout.name)}</span>
              <span className="text-[var(--soft)] tabular-nums">{shortDay(workout.date)}, {t("{n} min", { n: workout.minutes })}, {workout.xp} XP</span>
            </summary>
            <ul className="mt-4 grid gap-2.5">
              {workout.sets.map(({ name, done }) => (
                <li key={name} className="leading-snug">
                  <span className="font-bold">{t(name)}</span>{workout.records.includes(name) && <span className="ml-2 font-bold text-[var(--accent)]">{t("Record")}</span>}
                  <span className="block text-[var(--soft)] tabular-nums">{done.map(([reps, weight]) => (weight ? `${reps} × ${weight} kg` : reps)).join(", ")}</span>
                </li>
              ))}
            </ul>
            <p className="mt-3 text-[var(--soft)]">{t(EFFORTS[workout.effort - 1])}</p>
          </details>
        ))}
      </section>
    </div>
  );
}

const heldLift = (log: Log, name: string) => log.lifts.find((lift) => lift.name === name)!.held;
const best = ({ reps, weight }: { reps: number; weight: number }, held: boolean) =>
  weight ? `${reps} × ${weight} kg` : held ? t("{n} seconds", { n: reps }) : t("{n} reps", { n: reps });

const WIDE = 520;
const HIGH = 200;
const EDGE = 14;

/** The best set of each workout for one exercise, as a line. Point at a day to read it. */
function Strength({ lifts }: { lifts: Log["lifts"] }) {
  const [name, setName] = useState(() => (lifts.find((lift) => lift.points.some(({ weight }) => weight > 0)) ?? lifts[0]).name);
  const [near, setNear] = useState<number | null>(null);
  const { points, held } = lifts.find((lift) => lift.name === name) ?? lifts[0];
  const heavy = points.some(({ weight }) => weight > 0);
  const value = (point: LiftPoint) => (heavy ? point.strength : point.reps);
  const top = Math.max(...points.map(value));
  const low = Math.min(...points.map(value));
  const room = top - low || top || 1;
  const x = (n: number) => (points.length === 1 ? WIDE / 2 : EDGE + (n / (points.length - 1)) * (WIDE - EDGE * 2));
  const y = (point: LiftPoint) => HIGH - 24 - ((value(point) - low) / room) * (HIGH - 56);
  const shown = Math.min(near ?? points.length - 1, points.length - 1);
  const find = (event: PointerEvent<SVGSVGElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const spot = ((event.clientX - box.left) / box.width) * WIDE;
    setNear(points.reduce((found, _, n) => (Math.abs(x(n) - spot) < Math.abs(x(found) - spot) ? n : found), 0));
  };
  return (
    <Panel title={t("Your strength over time")} className="lg:col-span-2">
      <label className="grid gap-2 font-bold sm:max-w-sm">
        <span className="sr-only">{t("Exercise")}</span>
        <select value={name} onChange={(event) => { setName(event.target.value); setNear(null); }} className="field">
          {lifts.map((lift) => <option key={lift.name} value={lift.name}>{t(lift.name)}</option>)}
        </select>
      </label>
      <p className="mt-5 text-lg leading-snug" aria-live="polite">
        <span className="font-pixel text-2xl font-bold">{best(points[shown], held)}</span> <span className="text-[var(--soft)]">{shortDay(points[shown].date)}</span>
      </p>
      <svg viewBox={`0 0 ${WIDE} ${HIGH}`} className="mt-2 w-full touch-pan-y" role="img" aria-label={points.map((point) => `${shortDay(point.date)}: ${best(point, held)}`).join("; ")} onPointerMove={find} onPointerDown={find} onPointerLeave={() => setNear(null)}>
        <path d={`M${EDGE} ${HIGH - 24}H${WIDE - EDGE}`} stroke="var(--soft)" strokeOpacity=".5" strokeWidth="2" />
        <path d={`M${x(shown)} 12V${HIGH - 24}`} stroke="var(--soft)" strokeOpacity=".5" strokeWidth="1.500" />
        <path d={points.map((point, n) => `${n ? "L" : "M"}${x(n)} ${y(point)}`).join("")} fill="none" stroke="var(--accent)" strokeWidth="3" />
        {points.map((point, n) => <rect key={n} x={x(n) - 5} y={y(point) - 5} width="10" height="10" fill={n === shown ? "#fff" : "var(--accent)"} stroke="var(--deep)" strokeWidth="2" />)}
        <text x={x(0)} y={HIGH - 4} fill="var(--soft)" fontSize="15" textAnchor={points.length === 1 ? "middle" : "start"}>{shortDay(points[0].date)}</text>
        {points.length > 1 && <text x={x(points.length - 1)} y={HIGH - 4} fill="var(--soft)" fontSize="15" textAnchor="end">{shortDay(points[points.length - 1].date)}</text>}
      </svg>
      <p className="mt-3 text-sm leading-snug text-[var(--soft)]">{heavy ? t("Each point is your best set that day. More weight or more reps both lift the line.") : t("Each point is your best set that day.")}</p>
    </Panel>
  );
}
