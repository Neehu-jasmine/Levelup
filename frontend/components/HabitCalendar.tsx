"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { dayAndDate, longDay, monthOf, weekdays } from "@/lib/dates";
import { type DayState, getMonth, type Month, type MonthDay, nameOf } from "@/lib/habits";
import { plural, t } from "@/lib/text";
import { Icon } from "./Icon";
import { QuestPicture } from "./QuestCard";

const MOST_DOTS = 8;
const WORDS: Partial<Record<DayState, string>> = { done: "Quest done", missed: "Missed", rest: "Rest day", open: "Not done yet", ahead: "Planned" };

/** The month before or after, such as 2027-01. */
function moved(month: string, by: number) {
  const [year, number] = month.split("-").map(Number);
  const all = year * 12 + number - 1 + by;
  return `${Math.floor(all / 12)}-${String((all % 12) + 1).padStart(2, "0")}`;
}

/** One month of quests, from the player's own records. Touching a day shows what was on it. */
export function HabitCalendar({ today }: { today: string }) {
  const now = today.slice(0, 7);
  const [month, setMonth] = useState(now);
  const [picked, setPicked] = useState(today);
  const { data, error, refetch, isPlaceholderData } = useQuery({ queryKey: ["habits", "month", month], queryFn: () => getMonth(month), placeholderData: keepPreviousData });
  if (!data) {
    return (
      <section className="slate grid justify-items-start gap-5 p-6">
        <p role={error ? "alert" : undefined} className="text-lg">{error?.message ?? t("Opening your calendar.")}</p>
        {error && <button type="button" onClick={() => refetch()} className="stone-key mx-1 mb-2">{t("Try again")}</button>}
      </section>
    );
  }
  const go = (by: number) => {
    const next = moved(month, by);
    setMonth(next);
    setPicked(next === now ? today : `${next}-01`);
  };
  const day = data.days.find((one) => one.day === picked);
  // Monday comes first.
  const before = (new Date(`${data.days[0].day}T00:00`).getDay() + 6) % 7;
  return (
    <>
      <section aria-label={t("Quest calendar")} aria-busy={isPlaceholderData} className="slate grid gap-4 p-4 sm:p-6">
        <div className="flex items-center justify-between gap-3">
          <button type="button" aria-label={t("Previous month")} disabled={month <= data.first} onClick={() => go(-1)} className="quest-key disabled:opacity-30"><Icon name="left" /></button>
          <h2 aria-live="polite" className="plate font-pixel text-xl font-bold">{monthOf(`${month}-01`)}</h2>
          <button type="button" aria-label={t("Next month")} disabled={month >= moved(now, 1)} onClick={() => go(1)} className="quest-key disabled:opacity-30"><Icon name="send" /></button>
        </div>
        <div className="grid grid-cols-7 gap-1 sm:gap-1.5">
          {weekdays().map((name) => <span key={name} className="truncate text-center text-xs text-[var(--soft)]">{name}</span>)}
          {data.days.map((one, n) => <Cell key={one.day} day={one} today={data.today} picked={one.day === picked} start={n ? undefined : before + 1} onPick={() => setPicked(one.day)} />)}
        </div>
        <Legend />
        <p className="leading-snug">
          <span className="font-bold">{t("{done} of {total} quests kept so far this month.", { done: data.kept, total: data.asked })}</span>{" "}
          {data.full_days > 0 && plural(data.full_days, "{n} complete day.", "{n} complete days.")}
        </p>
      </section>
      {day && <DayQuests month={data} day={day} />}
    </>
  );
}

function Cell({ day, today, picked, start, onPick }: { day: MonthDay; today: string; picked: boolean; start?: number; onPick: () => void }) {
  const { quests, state, asked, done } = day;
  const says = state === "rest" ? t("Rest day") : asked && day.day <= today ? t("{done} of {total} done", { done, total: asked }) : quests.length ? t("Planned") : t("Nothing planned");
  return (
    <button
      type="button"
      aria-pressed={picked}
      aria-current={day.day === today ? "date" : undefined}
      aria-label={`${longDay(day.day)}: ${says}`}
      style={start ? { gridColumnStart: start } : undefined}
      onClick={onPick}
      className={`day-cell day-${state}`}
    >
      <span className="font-pixel text-base leading-none font-semibold sm:text-lg">{Number(day.day.slice(8))}</span>
      {state === "rest"
        ? <Icon name="moon" className="size-4 opacity-80" />
        : <span className="flex max-w-9 flex-wrap justify-center gap-[3px]">{quests.slice(0, MOST_DOTS).map((quest) => <i key={quest.id} className={`dot dot-${quest.state}`} />)}</span>}
      <span className="mt-auto text-[.7rem] leading-none font-bold">{day.xp > 0 ? `+${day.xp}` : ""}</span>
    </button>
  );
}

const Legend = () => (
  <ul className="flex flex-wrap gap-x-4 gap-y-1.5 text-sm text-[var(--soft)]">
    {(["done", "open", "missed", "ahead"] as const).map((state) => <li key={state} className="flex items-center gap-1.5"><i className={`dot dot-${state}`} />{t(WORDS[state]!)}</li>)}
    <li className="flex items-center gap-1.5"><Icon name="moon" className="size-4" />{t("Rest day")}</li>
  </ul>
);

function DayQuests({ month, day }: { month: Month; day: MonthDay }) {
  return (
    <section aria-label={longDay(day.day)} className="grid gap-4">
      <h2 className="flex items-baseline justify-between gap-4 font-pixel text-2xl leading-tight font-bold">
        {dayAndDate(day.day)}
        {day.xp > 0 && <span className="text-lg text-[var(--accent)]">+{day.xp} XP</span>}
      </h2>
      {!day.quests.length && <p className="slate p-5 leading-snug">{day.state === "rest" ? t("A rest day. Nothing was asked of you.") : t("No quests on this day.")}</p>}
      <ul className="grid gap-5">
        {day.quests.map(({ id, state }) => {
          const habit = month.habits.find((one) => one.id === id)!;
          return (
            <li key={id} className={`quest-card flex items-center gap-3 p-3 pr-4 ${state === "done" ? "quest-done" : ""}`}>
              <span className="quest-slot grid size-12 shrink-0 place-items-center"><QuestPicture habit={habit} className="size-9" /></span>
              <span className="quest-name min-w-0 grow font-pixel text-lg leading-tight font-semibold break-words">{nameOf(habit)}</span>
              <span className="flex shrink-0 items-center gap-2 text-sm"><i className={`dot dot-${state}`} />{t(WORDS[state]!)}</span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
