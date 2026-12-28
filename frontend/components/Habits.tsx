"use client";

import { useQuery } from "@tanstack/react-query";
import { type ReactNode, useEffect, useState } from "react";
import type { Dashboard } from "@/lib/api";
import { getHabits, type Habits as Numbers, HABITS, type Kind, nameOf, PARTS, type TodaysHabit } from "@/lib/habits";
import type { HabitPage } from "@/lib/navigation";
import { beep } from "@/lib/sound";
import { t } from "@/lib/text";
import { AvatarFigure } from "./Avatar";
import { HabitCalendar } from "./HabitCalendar";
import { HabitDetail, planOf } from "./HabitDetail";
import { freeParts, HabitForm } from "./HabitForm";
import { Icon, type IconName } from "./Icon";
import { QuestCard, QuestPicture } from "./QuestCard";
import { Shell, type Tab } from "./Shell";

const PAGES: { page: HabitPage; icon: IconName; label: string }[] = [
  { page: "daily", icon: "target", label: "Daily quests" },
  { page: "calendar", icon: "calendar", label: "Calendar" },
];

/** The player's habits as daily quests: today, month by month, and each one by itself. */
export function Habits({ data, page, onPage, onTab, onBack }: { data: Dashboard; page: HabitPage; onPage: (page: HabitPage) => void; onTab: (tab: Tab) => void; onBack: () => void }) {
  const { data: numbers, error, refetch } = useQuery({ queryKey: ["habits"], queryFn: getHabits });
  return (
    <Shell data={data} tab="habits" onTab={onTab} onBack={onBack} stage={<AvatarFigure avatar={data.player.avatar} tier={data.progress.tier} />}>
      <div className="relative z-10 -mt-6 grid gap-7 lg:mt-0">
        <Today data={data} />
        <nav aria-label={t("Your pages")} className="flex flex-wrap gap-3.5">
          {PAGES.map((item) => (
            <button key={item.page} type="button" aria-current={item.page === page ? "page" : undefined} onClick={() => onPage(item.page)} className="chip tab-chip flex min-h-13 grow items-center justify-center gap-2 px-3 font-pixel font-semibold sm:text-lg">
              <Icon name={item.icon} className="size-5" /> {t(item.label)}
            </button>
          ))}
        </nav>
        {page === "calendar" ? <HabitCalendar today={data.habits.day} /> : !numbers ? (
          <section className="slate grid justify-items-start gap-5 p-6">
            <p role={error ? "alert" : undefined} className="text-lg">{error?.message ?? t("Opening your habits.")}</p>
            {error && <button type="button" onClick={() => refetch()} className="stone-key mx-1 mb-2">{t("Try again")}</button>}
          </section>
        ) : <Daily data={data} numbers={numbers} onTab={onTab} />}
      </div>
    </Shell>
  );
}

/** How far today is. It turns gold when nothing is left. */
function Today({ data }: { data: Dashboard }) {
  const { today, day, earned } = data.habits;
  const asked = today.filter(({ state }) => state !== "rest");
  const done = asked.filter(({ state }) => state === "done").length;
  const all = asked.length > 0 && done === asked.length;
  const percent = asked.length ? Math.round((done / asked.length) * 100) : 0;
  const xp = Object.entries(earned).reduce((sum, [key, amount]) => (key.startsWith(day) ? sum + amount : sum), 0);
  const [cheer, setCheer] = useState({ all, shown: false });
  if (cheer.all !== all) setCheer({ all, shown: all });
  useEffect(() => {
    if (!cheer.shown) return;
    try {
      const timers = [523, 659, 784, 1047].map((pitch, n) => setTimeout(() => beep(pitch, 0.16), 250 + n * 110));
      return () => timers.forEach(clearTimeout);
    } catch {
      // Some browsers allow no sound.
    }
  }, [cheer.shown]);
  return (
    <section aria-labelledby="habits" className={`slate relative grid gap-3 p-6 ${cheer.shown ? "day-won" : ""}`}>
      <div className="flex items-center justify-between gap-4">
        <h1 id="habits" className="font-pixel text-3xl leading-tight font-bold">{t("Daily quests")}</h1>
        {asked.length > 0 && <p className={`plate shrink-0 font-pixel text-xl font-bold ${all ? "plate-gold" : ""}`}>{percent}%</p>}
      </div>
      {asked.length > 0 ? (
        <>
          <div role="progressbar" aria-label={t("Today’s quests")} aria-valuemin={0} aria-valuemax={asked.length} aria-valuenow={done} className="flex gap-1.5">
            {asked.map(({ id }, n) => <i key={id} className={`stone grow ${n < done ? "stone-lit" : ""}`} />)}
          </div>
          <p role="status" className="leading-snug">
            <span className="font-bold">{all ? t("Every quest done. The day is yours!") : t("{done} of {total} quests done today.", { done, total: asked.length })}</span>
            {xp > 0 && <span className="font-bold text-[var(--accent)]"> +{xp} XP</span>}
          </p>
        </>
      ) : <p className="leading-snug">{t("Small things you want to do most weeks. Miss a day and nothing is lost: your rival never scores here.")}</p>}
      {cheer.shown && <span aria-hidden className="pointer-events-none absolute -top-9 left-1/2 -translate-x-1/2">{[0, 1, 2].map((n) => <b key={n} className="star-in inline-block text-5xl text-[#ffc53d]" style={{ animationDelay: `${n * 0.15}s` }}>★</b>)}</span>}
    </section>
  );
}

function Daily({ data, numbers, onTab }: { data: Dashboard; numbers: Numbers; onTab: (tab: Tab) => void }) {
  const [form, setForm] = useState<Kind | string | null>(null); // a kind to add, or the id of a habit to change
  const [open, setOpen] = useState<string | null>(null);
  const { today, day, earned } = data.habits;
  const paid = Object.keys(earned).filter((key) => key.startsWith(day) && !key.endsWith("-all"));
  const full = paid.length >= numbers.most_quests;
  // The best paid quests of a day count, so a harder one can still take the place of an easy one.
  const least = full ? Math.min(...paid.map((key) => earned[key])) : 0;
  const pays = (habit: TodaysHabit) => earned[`${day}-${habit.id}`] ?? (habit.state === "done" ? 0 : Math.max(0, habit.xp - least));
  // The home screen's numbers change at the first tap, so they come first.
  const mine = numbers.habits.map((habit) => ({ ...habit, ...today.find(({ id }) => id === habit.id) }));
  const later = mine.filter(({ id }) => !today.some((one) => one.id === id));
  const changing = mine.find(({ id }) => id === form);
  const shown = mine.find(({ id }) => id === open);
  useEffect(() => {
    if (form) document.getElementById("quest-form")?.scrollIntoView({ block: "start" });
  }, [form]);
  if (form) {
    return (
      <div id="quest-form" className="scroll-mt-4">
        <HabitForm key={form} numbers={numbers} kind={changing?.category ?? (form as Kind)} habit={changing} onDone={() => setForm(null)} />
      </div>
    );
  }
  return (
    <>
      {PARTS.map(({ value, label }) => {
        const quests = mine.filter((habit) => habit.part === value && !later.includes(habit));
        return quests.length > 0 && (
          <Group key={value} label={t(label)} count={t("{done} of {total}", { done: quests.filter(({ state }) => state === "done").length, total: quests.filter(({ state }) => state !== "rest").length })}>
            {quests.map((habit) => <QuestCard key={habit.id} habit={habit} day={day} pays={pays(habit)} onGo={onTab} onOpen={() => setOpen(habit.id)} />)}
          </Group>
        );
      })}
      {full && !today.some((habit) => habit.state === "open" && pays(habit) > 0) && <p role="status" className="-mt-2 px-1 leading-snug text-[var(--soft)]">{t("{n} quests have paid their XP today. The rest still count for your week and your cards.", { n: numbers.most_quests })}</p>}
      {later.length > 0 && (
        <Group label={t("Other days")}>
          {later.map((habit) => (
            <button key={habit.id} type="button" onClick={() => setOpen(habit.id)} aria-label={t("Open {name}", { name: nameOf(habit) })} className="quest-card quest-rest flex items-center gap-3 p-3 text-left">
              <span className="quest-slot grid size-12 shrink-0 place-items-center"><QuestPicture habit={habit} className="size-9" /></span>
              <span className="grid min-w-0"><span className="font-pixel text-lg leading-tight font-semibold break-words">{nameOf(habit)}</span><span className="text-sm text-[var(--soft)]">{planOf(habit)}</span></span>
            </button>
          ))}
        </Group>
      )}
      <Add numbers={numbers} onPick={setForm} />
      {mine.length > 0 && <Rules numbers={numbers} />}
      {shown && <HabitDetail data={data} habit={shown} numbers={numbers} onEdit={() => { setOpen(null); setForm(shown.id); }} onClose={() => setOpen(null)} />}
    </>
  );
}

function Group({ label, count, children }: { label: string; count?: string; children: ReactNode }) {
  const [open, setOpen] = useState(true);
  return (
    <section aria-label={label} className="grid gap-5">
      <h2 className="-mb-1">
        <button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className="flex min-h-11 w-full items-center gap-3">
          <span className="plate font-pixel text-lg leading-none font-bold uppercase">{label}</span>
          <span aria-hidden className="h-0.5 grow bg-[var(--edge)] opacity-50" />
          {count && <span className="font-pixel text-lg">{count}</span>}
          <svg aria-hidden viewBox="0 0 12 8" className={`w-4 fill-[var(--accent)] transition-transform ${open ? "" : "-rotate-90"}`}><path d="M0 0h4v2h4V0h4v4h-2v2H8v2H4V6H2V4H0z" /></svg>
        </button>
      </h2>
      {open && children}
    </section>
  );
}

function Add({ numbers, onPick }: { numbers: Numbers; onPick: (kind: Kind) => void }) {
  if (!numbers.room) return null;
  const free = HABITS.filter(({ value }) => freeParts(numbers, value).length > 0);
  return (
    <section aria-labelledby="add" className="slate grid gap-4 p-5 sm:p-6">
      <h2 id="add" className="font-pixel text-2xl leading-tight font-bold">{numbers.habits.length ? t("Add another habit") : t("Pick your first habit")}</h2>
      <div className="grid gap-3.5 sm:grid-cols-2">
        {free.map(({ value, label, note }) => (
          <button key={value} type="button" onClick={() => onPick(value)} className="chip flex min-h-16 items-center gap-3 px-3 py-2.5 text-left">
            <QuestPicture habit={{ category: value, icon: "star" }} className="size-10" />
            <span className="grid"><span className="leading-tight font-bold">{t(label)}</span><span className="text-sm leading-snug text-[var(--soft)]">{t(note)}</span></span>
          </button>
        ))}
      </div>
    </section>
  );
}

const Rules = ({ numbers: { quest_xp, most_quests, full_day, xp, most_paid } }: { numbers: Numbers }) => (
  <section aria-label={t("How quests pay")} className="grid gap-2 px-1 leading-snug text-[var(--soft)]">
    <p>{t("An easy quest earns {easy} XP, a medium one {medium} and a hard one {hard}, for up to {n} quests a day. Finish every quest of a day, {all} or more, for {bonus} XP on top.", { ...quest_xp, n: most_quests, all: full_day.quests, bonus: full_day.xp })}</p>
    <p>{t("A habit you keep for a whole week, on three days or more, earns {xp} XP, for up to {n} habits a week.", { xp, n: most_paid })}</p>
    <p>{t("Exercise and walking already earn XP from the workout and the steps. Sleep earns none, so there’s no reason to be anything but honest.")}</p>
    <p>{t("Miss a day and nothing is lost: your rival never scores here. Rest days ask for nothing.")}</p>
  </section>
);
