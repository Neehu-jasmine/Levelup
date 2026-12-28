"use client";

import { type CSSProperties, useState } from "react";
import { amountOf, DIFFICULTY, type Difficulty, nameOf, pictureOf, type TodaysHabit, useTick } from "@/lib/habits";
import { beep } from "@/lib/sound";
import { t } from "@/lib/text";
import { DONE_AT } from "./HabitRow";
import { Icon } from "./Icon";
import type { Tab } from "./Shell";

const STARS: Record<Difficulty, number> = { easy: 1, medium: 2, hard: 3 };
const MOST_PIPS = 10;

export function QuestPicture({ habit, className = "size-12" }: { habit: Parameters<typeof pictureOf>[0]; className?: string }) {
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={pictureOf(habit)} alt="" draggable={false} className={`pixelated shrink-0 object-contain ${className}`} />;
}

export function DifficultyTag({ level }: { level: Difficulty }) {
  return (
    <span className={`quest-tag quest-${level}`}>
      <span aria-hidden className="tracking-tighter">{"★".repeat(STARS[level])}</span> <span className="first-letter:uppercase inline-block">{t(DIFFICULTY[level])}</span>
    </span>
  );
}

/** One quest of today. `pays` is what it still brings, or has brought, today. */
export function QuestCard({ habit, day, pays, onGo, onOpen }: { habit: TodaysHabit; day: string; pays: number; onGo: (tab: Tab) => void; onOpen: () => void }) {
  const tick = useTick(habit.id);
  const [wins, setWins] = useState(0);
  const { unit, target, amount, state, yesterday } = habit;
  const name = nameOf(habit);
  const [done, rest] = [state === "done", state === "rest"];
  const counting = unit === "glasses" || (unit === "times" && target > 1);
  const measured = counting || (habit.counted && unit !== "workout");
  const place = DONE_AT[habit.category];
  const set = (next: number) => {
    if (next >= target && amount < target) {
      setWins(wins + 1);
      try {
        [523, 784].forEach((pitch, n) => setTimeout(() => beep(pitch, 0.12), n * 90));
      } catch {
        // Some browsers allow no sound.
      }
    }
    tick.mutate({ day, amount: next });
  };
  const whole = amountOf(unit, target);
  const so = unit === "minutes" ? amountOf(unit, amount) : amount.toLocaleString("en-GB");
  const note = rest ? t("Rest day, so nothing is asked of you")
    : habit.fresh_start ? t("A fresh start today. One small step is enough.")
      : measured ? t("{done} of {total}", { done: so, total: whole }) : whole;

  return (
    <article aria-label={name} className={`quest-card relative ${done ? "quest-done" : ""} ${rest ? "quest-rest" : ""}`}>
      <div className="flex items-center gap-3 p-3 pr-3.5">
        <button type="button" onClick={onOpen} aria-label={t("Open {name}", { name })} className="group flex min-w-0 grow items-center gap-3 text-left">
          <span className="quest-slot grid size-16 shrink-0 place-items-center"><QuestPicture habit={habit} className="size-12 transition-transform group-hover:scale-110" /></span>
          <span className="grid min-w-0 gap-1">
            <span className="quest-name font-pixel text-xl leading-tight font-semibold break-words">{name}</span>
            <span className="flex flex-wrap items-center gap-1.5">
              <DifficultyTag level={habit.difficulty} />
              {pays > 0 && <span className={`quest-tag ${done ? "quest-paid" : ""}`}>+{pays} XP</span>}
            </span>
            {note && <span className="text-sm leading-snug text-[var(--soft)]">{note}</span>}
          </span>
        </button>
        {place ? (
          <button type="button" onClick={() => onGo(place)} aria-label={done ? t("Done for today") : t("Go and do it")} className={`quest-key ${done ? "quest-key-done" : ""}`}>
            <Icon name={done ? "check" : rest ? "moon" : "send"} />
          </button>
        ) : counting ? (
          <span role="group" aria-label={name} className="flex shrink-0 items-center gap-2">
            <button type="button" aria-label={t("Less")} disabled={amount === 0} onClick={() => set(amount - 1)} className="quest-key quest-key-less font-pixel text-2xl font-bold">−</button>
            <button type="button" aria-label={t("More")} disabled={amount >= 100} onClick={() => set(amount + 1)} className={`quest-key font-pixel text-2xl font-bold ${done ? "quest-key-done" : ""}`}>{done ? <Icon key={wins} name="check" className="stamp-in size-6" /> : "+"}</button>
          </span>
        ) : (
          <button type="button" aria-pressed={done} aria-label={t("{name}: done", { name })} onClick={() => set(done ? 0 : target)} className={`quest-key ${done ? "quest-key-done" : ""}`}>
            {done ? <Icon key={wins} name="check" className="stamp-in size-7" /> : rest ? <Icon name="moon" className="size-5 opacity-70" /> : null}
          </button>
        )}
      </div>
      {measured && !rest && <Pips done={amount} total={target} />}
      {yesterday && (
        <button type="button" disabled={tick.isPending} onClick={() => tick.mutate({ day: yesterday, amount: target })} className="mx-4 mb-2 min-h-11 font-bold underline underline-offset-4">{t("I did it yesterday too")}</button>
      )}
      {wins > 0 && done && <Win key={wins} xp={pays} />}
      <p role="alert" className="px-4 pb-3 font-bold empty:hidden">{tick.error?.message}</p>
    </article>
  );
}

/** One square for each glass. Big numbers, such as steps, fill ten squares. */
function Pips({ done, total }: { done: number; total: number }) {
  const count = Math.min(total, total > 20 ? MOST_PIPS : total);
  const lit = Math.floor((Math.min(done, total) / total) * count);
  return <span aria-hidden className="flex gap-1 px-3 pb-3">{Array.from({ length: count }, (_, n) => <i key={n} className={`stone h-2.5 grow ${n < lit ? "stone-lit" : ""}`} />)}</span>;
}

/** Sparks and the XP, flying off the card once. */
function Win({ xp }: { xp: number }) {
  return (
    // The box is cut off at the sides, so that a spark never makes the page wider.
    <span aria-hidden className="pointer-events-none absolute inset-x-0 -inset-y-24 z-10 overflow-clip"><span className="absolute top-1/2 right-10">
      {Array.from({ length: 12 }, (_, n) => <i key={n} className="quest-bit" style={{ "--a": `${n * 30}deg`, "--far": `${3 + (n % 3)}rem` } as CSSProperties} />)}
      {xp > 0 && <b className="quest-float font-pixel text-2xl whitespace-nowrap">+{xp} XP</b>}
    </span></span>
  );
}
