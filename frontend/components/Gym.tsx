"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type ReactNode, type RefObject, useEffect, useRef, useState } from "react";
import { Figure } from "@/figure/Figure";
import type { Dashboard } from "@/lib/api";
import { getGym, type Lift, muscleName, type PlannedGym, type ReadyDay, resetPlan, startWorkout, type Why } from "@/lib/gym";
import type { GymPage } from "@/lib/navigation";
import { plural, t } from "@/lib/text";
import { useVoice } from "@/lib/voice";
import { CheckIn } from "./CheckIn";
import { GymAnswers } from "./GymAnswers";
import { GymEditor } from "./GymEditor";
import { GymEquipment } from "./GymEquipment";
import { GymLog } from "./GymLog";
import { GymWorkout } from "./GymWorkout";
import { Icon, type IconName } from "./Icon";
import { Portrait } from "./Portrait";
import { type Tab, WideShell } from "./Shell";

const PAGES: { page: GymPage; icon: IconName; label: string }[] = [
  { page: "plan", icon: "train", label: "My plan" },
  { page: "visit", icon: "camera", label: "Check in" },
  { page: "kit", icon: "target", label: "Equipment" },
  { page: "log", icon: "chart", label: "My log" },
];
const REASONS: Record<Why, string> = {
  first: "A light first weight. Go up if it feels easy.",
  up: "Up from last time. You earned it.",
  same: "Same as last time. Fill the whole range first.",
  down: "A little lighter, so every rep is a good one.",
  back: "Lighter after your break. It comes back fast.",
  recover: "Kept easy so you recover from last time.",
  easy: "Less than planned, because you’re not fully recovered.",
  sore: "Less than planned, because this muscle is still sore.",
};

/** The gym: the interview, the plan, the workout under way and everything that was logged. */
export function Gym({ data, page, onPage, onTab, onBack, onLeave, guard, onTrophies }: {
  data: Dashboard;
  page: GymPage;
  onPage: (page: GymPage) => void;
  onTab: (tab: Tab) => void;
  onBack: () => void;
  onLeave: () => void;
  guard: RefObject<(() => void) | null>;
  onTrophies: () => void;
}) {
  const { data: gym, error, refetch } = useQuery({ queryKey: ["gym"], queryFn: getGym });
  const [working, setWorking] = useState(false);
  const wide = (children: ReactNode) => <WideShell data={data} tab="gym" onTab={onTab} onBack={onBack}>{children}</WideShell>;

  if (page === "visit") return <CheckIn data={data} onTab={onTab} onBack={onBack} onPlan={() => onPage("plan")} onTrophies={onTrophies} />;
  if (!gym) {
    return wide(error ? (
      <div className="grid justify-items-start gap-6">
        <p role="alert" className="text-lg font-bold">{error.message}</p>
        <button type="button" onClick={() => refetch()} className="stone-key">{t("Try again")}</button>
      </div>
    ) : <p className="text-lg">{t("Setting up the gym.")}</p>);
  }
  if (!gym.profile || page === "answers") return wide(<GymAnswers data={data} profile={gym.profile} onDone={() => onPage("plan")} />);
  if (page === "edit") return wide(<GymEditor gym={gym} buddy={data.player.buddy} onDone={() => onPage("plan")} />);
  if (working) {
    return <GymWorkout data={data} gym={gym} onTab={onTab} onBack={onBack} onLeave={onLeave} guard={guard} onTrophies={onTrophies} onDone={() => setWorking(false)} />;
  }
  return wide(
    <>
      <h1 className="font-pixel text-3xl leading-tight font-bold sm:text-5xl">{t("Your gym")}</h1>
      <nav aria-label={t("Your pages")} className="mt-5 mb-8 flex flex-wrap gap-4">
        {PAGES.map((item) => (
          <button key={item.page} type="button" aria-current={item.page === page ? "page" : undefined} onClick={() => onPage(item.page)} className="chip tab-chip flex min-h-13 items-center gap-2 px-5 font-pixel text-lg font-semibold">
            <Icon name={item.icon} className="size-5" /> {t(item.label)}
          </button>
        ))}
      </nav>
      {page === "kit" ? <GymEquipment gym={gym} buddy={data.player.buddy} /> : page === "log" ? <GymLog log={gym.log} slug={data.player.universe} /> : <Plan data={data} gym={gym} onPage={onPage} onWork={() => setWorking(true)} />}
    </>,
  );
}

function Plan({ data, gym, onPage, onWork }: { data: Dashboard; gym: PlannedGym; onPage: (page: GymPage) => void; onWork: () => void }) {
  const queries = useQueryClient();
  const [picked, setPicked] = useState(gym.days[gym.next].key);
  const day = gym.days.find(({ key }) => key === picked) ?? gym.days[gym.next];
  const begin = useMutation({
    mutationFn: () => startWorkout(day.key),
    onSuccess: (fresh) => {
      queries.setQueryData(["gym"], fresh);
      window.scrollTo(0, 0);
      onWork();
    },
  });
  // They told the mentor to start, so nobody has to tap here again.
  const asked = useRef(false);
  useEffect(() => {
    if (useVoice.getState().starting?.tab !== "gym" || asked.current) return;
    asked.current = true;
    useVoice.setState({ starting: null });
    if (gym.open) onWork();
    else if (!gym.resting && day.exercises.length) begin.mutate();
  });
  const reset = useMutation({ mutationFn: resetPlan, onSuccess: (fresh) => queries.setQueryData(["gym"], fresh) });
  return (
    <div className="grid items-start gap-8 lg:grid-cols-[1.5fr_1fr]">
      <div className="grid gap-6">
        {gym.open ? (
          <section className="slate grid gap-4 p-6">
            <h2 className="font-pixel text-2xl leading-tight font-bold">{t("{name} is still open", { name: t(gym.open.name) })}</h2>
            <p className="text-lg leading-snug">{plural(gym.open.sets.length, "{n} set is saved. Carry on where you stopped.", "{n} sets are saved. Carry on where you stopped.")}</p>
            <button type="button" onClick={onWork} className="gold-key mx-1 mb-2 justify-self-start"><Icon name="play" /> {t("Carry on")}</button>
          </section>
        ) : (
          <section aria-labelledby="gym-day" className="slate grid gap-5 p-5 sm:p-7">
            <div role="group" aria-label={t("Days of your plan")} className="flex flex-wrap gap-3">
              {gym.days.map((one, n) => (
                <button key={one.key} type="button" aria-current={one === day ? "true" : undefined} onClick={() => setPicked(one.key)} className="chip tab-chip min-h-11 px-3.5 pb-1 font-pixel font-semibold">
                  {t(one.name)}{n === gym.next && <span className="sr-only"> ({t("Next up")})</span>}
                </button>
              ))}
            </div>
            <div className="flex flex-wrap items-baseline justify-between gap-x-5">
              <h2 id="gym-day" className="font-pixel text-3xl leading-tight font-bold">{t(day.name)}</h2>
              <p className="font-bold text-[var(--soft)]">{t("About {minutes} min", { minutes: day.minutes })}</p>
            </div>
            {(gym.recovery.advice === "easy" || gym.recovery.advice === "rest") && <p className="border-l-4 border-[#7be8cf] pl-4 leading-snug font-bold">{gym.recovery.advice === "rest" ? t("Your recovery is low today. Resting is the better plan, and this workout is down to two light sets each.") : t("You’re not fully recovered, so this workout is a little shorter today.")}</p>}
            <Lifts day={day} data={data} />
            {gym.done_today && <p className="leading-snug">{t("You’ve finished {name} today. One workout a day earns XP, so rest up.", { name: t(gym.done_today) })}</p>}
            {gym.resting ? (
              <p className="text-lg leading-snug font-bold">{t("You’re resting today. Your plan will wait for you.")}</p>
            ) : (
              <button type="button" disabled={begin.isPending || !day.exercises.length} onClick={() => begin.mutate()} className={`${gym.done_today ? "stone-key" : "gold-key"} mx-1 mb-2`}>
                <Icon name="play" /> {t("Start {name}", { name: t(day.name) })}
              </button>
            )}
            <p role="alert" className="font-bold empty:hidden">{begin.error?.message}</p>
          </section>
        )}
      </div>
      <div className="grid gap-6">
        <GymTalk data={data} logged={gym.log.total > 0} />
        <section className="slate grid gap-5 p-6">
          <h2 className="font-pixel text-xl font-bold">{t("Make it yours")}</h2>
          <p className="leading-snug">{gym.edited ? t("You changed this plan yourself. The weights still follow what you log.") : t("Weights go up when you fill every set, and come down after a hard day or a long break.")}</p>
          <div className="mx-1 mb-2 grid justify-items-start gap-6">
            <button type="button" onClick={() => onPage("edit")} className="stone-key">{t("Change the plan")}</button>
            <button type="button" onClick={() => onPage("answers")} className="stone-key">{t("Change my answers")}</button>
            {gym.edited && <button type="button" disabled={reset.isPending} onClick={() => reset.mutate()} className="min-h-11 font-bold underline underline-offset-4">{t("Go back to the plan from my answers")}</button>}
          </div>
          <p role="alert" className="font-bold empty:hidden">{reset.error?.message}</p>
        </section>
      </div>
    </div>
  );
}

function Lifts({ day, data }: { day: ReadyDay; data: Dashboard }) {
  const [open, setOpen] = useState("");
  return (
    <ol className="grid gap-3">
      {day.exercises.map((lift) => (
        <li key={lift.name} className="bg-[#0003] shadow-[inset_0_0_0_2px_#fff1]">
          <button type="button" aria-expanded={open === lift.name} onClick={() => setOpen(open === lift.name ? "" : lift.name)} className="flex w-full items-center gap-4 p-3 text-left">
            <span className="tile grid size-16 shrink-0 place-items-center overflow-hidden"><Figure buddy={data.player.buddy} exercise={lift.name} moving={open === lift.name} className="size-[92%]" /></span>
            <span className="grid min-w-0 grow gap-0.5">
              <span className="text-lg leading-tight font-bold">{t(lift.name)}</span>
              <span className="leading-tight tabular-nums">{target(lift)}</span>
              <span className="text-sm leading-tight text-[var(--soft)]">{t(muscleName(lift.muscle))}</span>
            </span>
          </button>
          {open === lift.name && (
            <div className="grid gap-2 px-4 pb-4 leading-snug">
              <p>{t(lift.how)}</p>
              {(lift.weight > 0 || lift.why === "easy" || lift.why === "sore") && <p className="text-[var(--soft)]">{t(REASONS[lift.why])}</p>}
              <p className="text-[var(--soft)]">{t("Rest {seconds} seconds between sets.", { seconds: lift.rest })}</p>
            </div>
          )}
        </li>
      ))}
    </ol>
  );
}

/** Such as “3 × 8 to 12, 10 kg each”. */
export function target({ sets, low, high, held, weight = 0, kit }: Lift & { weight?: number }) {
  const range = low === high ? String(low) : t("{low} to {high}", { low, high });
  const work = held ? t("{sets} × {range} seconds", { sets, range }) : t("{sets} × {range} reps", { sets, range });
  return weight > 0 ? `${work}, ${kilos(weight, kit.includes("dumbbells"))}` : work;
}
export const kilos = (weight: number, each = false) => (each ? t("{weight} kg per dumbbell", { weight }) : t("{weight} kg", { weight }));

/** The mentor on the plan: impressed, unimpressed or quiet, by what was really logged. */
export function GymTalk({ data, logged }: { data: Dashboard; logged: boolean }) {
  const { state, reply, english, problem, aboutGym } = useVoice();
  const thinking = state === "thinking";
  return (
    <section aria-live="polite" className="slate grid gap-4 p-6">
      <div className="flex items-center gap-4">
        <Portrait slug={data.player.universe} className="size-16 shrink-0" />
        <h2 className="font-pixel text-xl leading-tight font-bold">{logged ? t("{name} has seen your log", { name: data.mentor.name }) : t("{name} has seen your plan", { name: data.mentor.name })}</h2>
      </div>
      {thinking ? <p className="text-lg leading-snug">{t("{name} is checking the log twice.", { name: data.mentor.name })}</p> : reply && <p className="text-lg leading-snug font-medium">{reply}</p>}
      {!thinking && english && <p className="text-[var(--soft)]">{t("In English: {english}", { english })}</p>}
      {problem && <p role="alert" className="font-bold">{problem}</p>}
      {data.score.resting_today ? (
        <p className="leading-snug">{t("Not today. You’re resting, and nobody gets to joke about that.")}</p>
      ) : (
        <button type="button" disabled={thinking} onClick={aboutGym} className="stone-key mx-1 mb-2 justify-self-start"><Icon name="sound" className="size-5" /> {reply ? t("Say it again, worse") : t("Hear the verdict")}</button>
      )}
    </section>
  );
}

/** On the home and training screens: what waits at the gym, or the invitation to get a plan. */
export function GymStrip({ data: { gym, mentor }, onOpen }: { data: Dashboard; onOpen: () => void }) {
  const line = !gym ? t("Four short pages, and you get a gym plan of your own.")
    : gym.done_today ? t("{name} is done for today.", { name: t(gym.done_today) })
      : gym.under_way ? t("{name} is still open. Your sets are saved.", { name: t(gym.under_way) })
        : t("{exercises} exercises, about {minutes} minutes. {name} expects you to skip it.", { exercises: gym.exercises, minutes: gym.minutes, name: mentor.name });
  return (
    <button type="button" onClick={onOpen} className="slate group grid gap-2 p-5 text-left">
      <span className="flex items-center justify-between gap-4">
        <span className="flex items-center gap-3 font-pixel text-xl leading-tight font-bold"><Icon name="train" /> {gym ? t("Gym: {name}", { name: t(gym.under_way ?? gym.done_today ?? gym.name) }) : t("Get a gym plan")}</span>
        <Icon name="send" className="size-5 shrink-0 transition-transform group-hover:translate-x-1" />
      </span>
      <span className="leading-snug">{line}</span>
    </button>
  );
}
