"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import type { Dashboard } from "@/lib/api";
import { dayAndDate, shortDay } from "@/lib/dates";
import { beep } from "@/lib/sound";
import { endWalk, forgetSteps, getCode, getSteps, mayFeel, setGoal, startWalk, StepCounter, type Steps as Numbers, typeSteps, unlinkPhone } from "@/lib/steps";
import { locale, plural, t } from "@/lib/text";
import { useVoice } from "@/lib/voice";
import { AvatarFigure } from "./Avatar";
import { DotNumber } from "./DotTimer";
import { Icon } from "./Icon";
import { Portrait } from "./Portrait";
import { Shell, type Tab } from "./Shell";
import { Stepper } from "./Stepper";

const APP = "https://github.com/Neehu-jasmine/Levelup/releases/latest/download/levelup-steps.apk";
const GOALS = { min: 2000, max: 30_000, step: 500 };
const PROBLEMS = {
  permission: "The app may not read your steps yet. Open it and allow steps in Health Connect.",
  unavailable: "This phone has no Health Connect, so it can’t send steps. Use the walk counter instead.",
  update: "Health Connect needs an update. Open the app and it shows you where.",
  failed: "The last update didn’t work. Open the app to try again.",
};
const big = (n: number) => n.toLocaleString(locale());

/** Today's steps, the walk counter, the goal, what was walked before and the link to the phone. */
export function Steps({ data, onTab, onBack }: { data: Dashboard; onTab: (tab: Tab) => void; onBack: () => void }) {
  const queries = useQueryClient();
  const { data: steps, error, refetch } = useQuery({ queryKey: ["steps"], queryFn: getSteps, refetchOnWindowFocus: true });
  const [walking, setWalking] = useState(false);
  const keep = (fresh: Numbers) => {
    queries.setQueryData(["steps"], fresh);
    void queries.invalidateQueries({ queryKey: ["dashboard"] });
  };
  const stage = (
    <>
      <AvatarFigure avatar={data.player.avatar} tier={data.progress.tier} />
      {steps && !walking && (
        <div className="absolute inset-x-0 top-0 grid justify-items-end gap-2 p-4 lg:p-8">
          <span className="plate font-pixel font-semibold">{steps.streak > 0 ? plural(steps.streak, "{n} day in a row", "{n} days in a row") : t("Steps")}</span>
        </div>
      )}
    </>
  );
  return (
    <Shell data={data} tab="steps" onTab={onTab} onBack={onBack} stage={<div className={walking ? "striding contents" : "contents"}>{stage}</div>}>
      <div className="relative z-10 -mt-6 grid gap-7 lg:mt-0">
        {!steps ? (
          <section className="slate grid justify-items-start gap-5 p-6">
            <p role={error ? "alert" : undefined} className="text-lg">{error?.message ?? t("Counting your steps.")}</p>
            {error && <button type="button" onClick={() => refetch()} className="stone-key mx-1 mb-2">{t("Try again")}</button>}
          </section>
        ) : walking ? (
          <Walk data={data} steps={steps} onDone={(fresh) => { if (fresh) keep(fresh); setWalking(false); }} />
        ) : (
          <>
            {steps.goal ? <Today data={data} steps={steps} onWalk={() => setWalking(true)} /> : <Goal data={data} steps={steps} onChange={keep} first />}
            {steps.goal > 0 && <Opinion data={data} />}
            {steps.goal > 0 && <Week steps={steps} />}
            {steps.goal > 0 && <History steps={steps} />}
            <Phone data={data} steps={steps} onChange={keep} />
            {steps.goal > 0 && <Goal data={data} steps={steps} onChange={keep} />}
            <More steps={steps} onChange={keep} />
          </>
        )}
      </div>
    </Shell>
  );
}

/** Twenty stones to the goal. Each one lights up for a twentieth of it. */
function Path({ share }: { share: number }) {
  const lit = Math.floor(Math.min(1, share) * 20);
  return (
    <span aria-hidden className="grid grid-cols-10 gap-1.5">
      {Array.from({ length: 20 }, (_, n) => <span key={n} className={`stone ${n < lit ? "stone-lit" : ""} ${n % 2 ? "translate-y-1" : ""}`} />)}
    </span>
  );
}

function Today({ data, steps, onWalk }: { data: Dashboard; steps: Numbers; onWalk: () => void }) {
  const wake = useVoice((voice) => voice.wake);
  const left = steps.goal - steps.count;
  const walked = steps.walk.done >= steps.walk.target;
  return (
    <section className="slate grid gap-4 p-6">
      <h1 className="sr-only">{t("Steps")}</h1>
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
        <DotNumber text={String(steps.count)} slug={data.player.universe} className="h-14 text-[var(--accent)] sm:h-16" />
        <p className="font-pixel text-xl leading-none font-bold">{t("of {goal} steps", { goal: big(steps.goal) })}</p>
      </div>
      <Path share={steps.count / steps.goal} />
      <p className="mt-1 text-lg leading-snug">
        {steps.paused ? t("Your goal is paused today. Rest comes first, and your streak is safe.")
          : steps.typed ? t("You typed this number in. It shows here, but only counted steps earn XP.")
            : steps.met ? t("Goal reached. {xp} XP is yours.", { xp: steps.xp })
              : t("{left} more steps and {xp} XP is yours.", { left: big(left), xp: steps.xp })}
      </p>
      {steps.count > 0 && <p className="leading-snug text-[var(--soft)]">{t("About {km} km and {kcal} kcal, worked out from an average step.", { km: steps.km.toLocaleString(locale()), kcal: big(steps.kcal) })}</p>}
      {!steps.paused && (
        <>
          <button type="button" onClick={() => { wake(); onWalk(); }} className={`${walked ? "stone-key" : "gold-key"} mx-1 my-1`}><Icon name="steps" /> {t("Start a walk")}</button>
          <p className="leading-snug">
            {walked ? t("Today’s walking mission is done. {xp} XP earned.", { xp: steps.walk.xp }) : t("Walking mission: {n} steps in one walk, for {xp} XP.", { n: big(steps.walk.target), xp: steps.walk.xp })}
          </p>
        </>
      )}
    </section>
  );
}

/** Counts steps live with the motion sensor. The screen has to stay on, so it asks the phone for that. */
function Walk({ data, steps, onDone }: { data: Dashboard; steps: Numbers; onDone: (fresh?: Numbers) => void }) {
  const [count, setCount] = useState(0);
  const [seconds, setSeconds] = useState(0);
  const [sensor, setSensor] = useState<"asking" | "on" | "none">("asking");
  const walk = useRef<string | null>(null);
  const finish = useMutation({ mutationFn: () => endWalk(walk.current!, count), onSuccess: onDone });
  const { target } = steps.walk;

  useEffect(() => {
    const counter = new StepCounter();
    const started = performance.now();
    let felt = false;
    let over = false;
    let light: WakeLockSentinel | null = null;
    const feel = ({ accelerationIncludingGravity: pull, timeStamp }: DeviceMotionEvent) => {
      if (pull?.x == null || pull.y == null || pull.z == null) return;
      if (!felt) setSensor("on");
      felt = true;
      counter.feel(pull.x, pull.y, pull.z, timeStamp);
      setCount(counter.count);
    };
    const keepLight = () => {
      if (document.visibilityState !== "visible") return;
      navigator.wakeLock?.request("screen").then((lock) => { light = lock; if (over) void lock.release(); }, () => {});
    };
    void (async () => {
      try {
        if (!(await mayFeel())) return setSensor("none");
        walk.current = await startWalk();
      } catch {
        return setSensor("none");
      }
      if (over) return;
      window.addEventListener("devicemotion", feel);
      keepLight();
      document.addEventListener("visibilitychange", keepLight);
    })();
    const clock = setInterval(() => {
      const now = Math.floor((performance.now() - started) / 1000);
      setSeconds(now);
      if (now >= 4 && !felt) setSensor((state) => (state === "asking" && walk.current ? "none" : state));
    }, 1000);
    return () => {
      over = true;
      clearInterval(clock);
      window.removeEventListener("devicemotion", feel);
      document.removeEventListener("visibilitychange", keepLight);
      void light?.release();
    };
  }, []);

  const reached = count >= target;
  useEffect(() => {
    if (reached) [523, 659, 784].forEach((pitch, n) => setTimeout(() => beep(pitch, 0.18), n * 140));
  }, [reached]);

  if (sensor === "none") {
    return (
      <section className="slate grid gap-4 p-6">
        <h1 className="font-pixel text-2xl leading-tight font-bold">{t("This device can’t feel you walk")}</h1>
        <p className="text-lg leading-snug">{t("Computers have no motion sensor. Open LEVELUP on your phone and start the walk there. If this is a phone, allow motion sensors for this site in your browser.")}</p>
        <button type="button" onClick={() => onDone()} className="stone-key mx-1 mb-2">{t("Back to my steps")}</button>
      </section>
    );
  }
  return (
    <section className="slate grid justify-items-center gap-4 p-6 text-center">
      <h1 className="font-pixel text-2xl leading-tight font-bold">{reached ? t("Mission done. Keep going if you like.") : t("Walk.")}</h1>
      <DotNumber text={String(count)} slug={data.player.universe} className="h-28 text-[var(--accent)]" />
      <p className="font-pixel text-lg leading-none font-bold tabular-nums">{t("of {goal} steps", { goal: big(target) })}, {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, "0")}</p>
      <div className="w-full"><Path share={count / target} /></div>
      <p className="leading-snug text-[var(--soft)]">{t("Keep this screen on, with the phone in your hand or pocket. It starts to count after six steps. Watch the road, and stop if something hurts.")}</p>
      <button type="button" disabled={finish.isPending || !walk.current} onClick={() => (count ? finish.mutate() : onDone())} className="gold-key mx-1 my-1">{t("End the walk")}</button>
      <p role="alert" className="font-bold empty:hidden">{finish.error?.message}</p>
      {finish.error && <button type="button" onClick={() => onDone()} className="min-h-11 font-bold underline underline-offset-4">{t("Back to my steps")}</button>}
    </section>
  );
}

function Opinion({ data }: { data: Dashboard }) {
  const { state, reply, english, problem, aboutSteps } = useVoice();
  const thinking = state === "thinking";
  return (
    <section aria-live="polite" className="slate grid gap-4 p-6">
      <div className="flex items-center gap-4">
        <Portrait slug={data.player.universe} className="size-16 shrink-0" />
        <h2 className="font-pixel text-xl leading-tight font-bold">{t("{name} counted too", { name: data.mentor.name })}</h2>
      </div>
      {thinking ? <p className="text-lg leading-snug">{t("{name} is inspecting your shoes.", { name: data.mentor.name })}</p> : reply && <p className="text-lg leading-snug font-medium">{reply}</p>}
      {!thinking && english && <p className="text-[var(--soft)]">{t("In English: {english}", { english })}</p>}
      {problem && <p role="alert" className="font-bold">{problem}</p>}
      {data.score.resting_today ? (
        <p className="leading-snug">{t("Not today. You’re resting, and nobody gets to joke about that.")}</p>
      ) : (
        <button type="button" disabled={thinking} onClick={aboutSteps} className="stone-key mx-1 mb-2 justify-self-start"><Icon name="sound" className="size-5" /> {reply ? t("Say it again, worse") : t("Hear the verdict")}</button>
      )}
    </section>
  );
}

function Week({ steps: { week, best_streak } }: { steps: Numbers }) {
  return (
    <section aria-labelledby="step-week" className="slate grid gap-3 p-6">
      <div className="flex items-start justify-between gap-4">
        <h2 id="step-week" className="font-pixel text-xl leading-tight font-bold">{t("This week’s walk")}</h2>
        <p className={`plate shrink-0 font-pixel font-semibold ${week.complete ? "plate-gold" : ""}`}>{week.complete ? t("Done") : `${week.xp} XP`}</p>
      </div>
      <span className="block h-5 bg-[#0008] p-[3px] shadow-[0_0_0_2px_#000a]"><span className="block h-full bg-[var(--accent)] shadow-[inset_0_3px_0_#fff6]" style={{ width: `${Math.min(1, week.done / Math.max(1, week.target)) * 100}%` }} /></span>
      <p className="font-bold tabular-nums">{t("{done} of {target} steps", { done: big(week.done), target: big(week.target) })}</p>
      <p className="leading-snug text-[var(--soft)]">{t("Five good days are enough, and rest days make it smaller.")} {best_streak > 1 && plural(best_streak, "Best run: {n} day.", "Best run: {n} days.")}</p>
    </section>
  );
}

function History({ steps }: { steps: Numbers }) {
  const [month, setMonth] = useState(false);
  const days = month ? steps.days : steps.days.slice(-7);
  const most = Math.max(...days.map(({ count, goal }) => Math.max(count, goal)), 1);
  return (
    <section aria-labelledby="step-days" className="slate grid gap-4 p-6">
      <h2 id="step-days" className="font-pixel text-xl leading-tight font-bold">{t("Your days")}</h2>
      <div role="group" aria-labelledby="step-days" className="flex gap-3">
        {[false, true].map((long) => <button key={String(long)} type="button" aria-current={month === long ? "true" : undefined} onClick={() => setMonth(long)} className="chip tab-chip min-h-11 px-4 pb-1 font-pixel font-semibold">{long ? t("30 days") : t("7 days")}</button>)}
      </div>
      <ol className={`grid h-48 grid-flow-col auto-cols-fr ${month ? "gap-[2px]" : "gap-2"}`}>
        {days.map((day, n) => (
          <li key={day.day} title={`${dayAndDate(day.day)}: ${big(day.count)}`} className="grid min-w-0 grid-rows-[1fr_auto] gap-2 text-center">
            <span className="relative flex flex-col justify-end border-b-2 border-[var(--soft)]/50">
              {!month && <span className="mb-1 text-xs font-bold tabular-nums" aria-hidden>{day.count ? big(day.count) : ""}</span>}
              <span className={`block w-full ${day.met ? "bg-[var(--accent)]" : "bg-[var(--soft)]/60"}`} style={{ height: `${(day.count / most) * 82}%` }} />
              {day.goal > 0 && !day.rested && <span aria-hidden className="absolute inset-x-0 border-t-2 border-dashed border-white/50" style={{ bottom: `${(day.goal / most) * 82}%` }} />}
              <span className="sr-only">{dayAndDate(day.day)}: {t("{done} of {target} steps", { done: big(day.count), target: big(day.goal) })}{day.rested && `, ${t("Rest day")}`}</span>
            </span>
            <span aria-hidden className="min-h-8 text-xs leading-tight whitespace-nowrap text-[var(--soft)]">{!month ? <span className="whitespace-normal">{day.rested ? t("Rest day") : shortDay(day.day)}</span> : n % 7 === 1 && <span className="absolute -translate-x-1/2">{shortDay(day.day)}</span>}</span>
          </li>
        ))}
      </ol>
      <p className="leading-snug text-[var(--soft)]">{t("The bright bars reached the goal, the dashed line.")} {steps.average > 0 && plural(steps.goals_met, "In 30 days: {average} steps on an average day, and {n} goal reached.", "In 30 days: {average} steps on an average day, and {n} goals reached.", { average: big(steps.average) })}</p>
    </section>
  );
}

function Goal({ data, steps, onChange, first = false }: { data: Dashboard; steps: Numbers; onChange: (fresh: Numbers) => void; first?: boolean }) {
  const [goal, setNew] = useState(steps.goal_tomorrow ?? (steps.goal || steps.suggested));
  const save = useMutation({ mutationFn: setGoal, onSuccess: onChange });
  return (
    <section aria-labelledby="step-goal" className="slate grid gap-4 p-6">
      <h2 id="step-goal" className="font-pixel text-2xl leading-tight font-bold">{first ? t("How many steps a day?") : t("Your step goal")}</h2>
      {first && <p className="text-lg leading-snug">{t("{name} says {n}, and bets that the sofa wins anyway.", { name: data.mentor.name, n: big(steps.suggested) })}</p>}
      <Stepper label={t("Steps a day")} value={goal} onChange={setNew} {...GOALS} />
      {first && <p className="leading-snug text-[var(--soft)]">{t("Pick what fits your body today. If a doctor told you to walk less, listen to the doctor.")}</p>}
      {steps.goal_tomorrow && <p className="leading-snug">{t("From tomorrow your goal is {goal}. Today’s stays, so nobody can buy an easy win.", { goal: big(steps.goal_tomorrow) })}</p>}
      <button type="button" disabled={save.isPending || (!first && goal === (steps.goal_tomorrow ?? steps.goal))} onClick={() => save.mutate(goal)} className={`${first ? "gold-key" : "stone-key"} mx-1 mb-2 justify-self-start`}>{first ? t("Take the bet") : t("Save my goal")}</button>
      <p role="alert" className="font-bold empty:hidden">{save.error?.message}</p>
    </section>
  );
}

/** The Android app reads Health Connect, which a website may not do. */
function Phone({ data, steps: { phone }, onChange }: { data: Dashboard; steps: Numbers; onChange: (fresh: Numbers) => void }) {
  const code = useMutation({ mutationFn: getCode });
  const unlink = useMutation({ mutationFn: unlinkPhone, onSuccess: onChange });
  return (
    <section aria-labelledby="step-phone" className="slate grid gap-4 p-6">
      <h2 id="step-phone" className="font-pixel text-xl leading-tight font-bold">{phone ? t("Your phone is linked") : t("Count all day with your Android phone")}</h2>
      {phone ? (
        <>
          <p className="leading-snug">{phone.problem ? t(PROBLEMS[phone.problem]) : phone.last_sync ? t("Last update: {time}.", { time: moment(phone.last_sync) }) : t("Open the app once to send your first steps.")}</p>
          <button type="button" disabled={unlink.isPending} onClick={() => unlink.mutate()} className="min-h-11 justify-self-start font-bold underline underline-offset-4">{t("Unlink my phone")}</button>
        </>
      ) : (
        <>
          <p className="leading-snug">{t("The small LEVELUP Steps app reads the steps your phone already counts and sends them here. It sees nothing else, so even {name} can’t snoop.", { name: data.mentor.name })}</p>
          <ol className="grid list-decimal gap-3 pl-6 leading-snug marker:font-bold">
            <li><a href={APP} className="font-bold underline underline-offset-4">{t("Download the app")}</a>. {t("Android asks before it installs an app from outside the Play Store.")}</li>
            <li>{t("Get your code here, then open the app with it.")}</li>
            <li>{t("Allow the app to read your steps.")}</li>
          </ol>
          {code.data ? (
            <div className="grid justify-items-start gap-4">
              <p className="bg-[#0006] px-5 py-3 font-pixel text-4xl font-bold tracking-[.18em] shadow-[0_0_0_2px_var(--edge)] select-all">{code.data}</p>
              <a href={`levelup://link?code=${code.data}`} className="gold-key mx-1">{t("Open the app with this code")}</a>
              <p className="text-sm leading-snug text-[var(--soft)]">{t("The code works once, for ten minutes.")}</p>
            </div>
          ) : (
            <button type="button" disabled={code.isPending} onClick={() => code.mutate()} className="stone-key mx-1 mb-2 justify-self-start">{t("Get my code")}</button>
          )}
          <p className="text-sm leading-snug text-[var(--soft)]">{t("On an iPhone, use the walk counter. Apple Health can only be read by an app from the App Store.")}</p>
        </>
      )}
      <p role="alert" className="font-bold empty:hidden">{(code.error ?? unlink.error)?.message}</p>
    </section>
  );
}

const moment = (iso: string) => {
  const date = new Date(iso);
  const time = date.toLocaleTimeString(locale(), { hour: "numeric", minute: "2-digit" });
  return date.toDateString() === new Date().toDateString() ? time : `${shortDay(iso.slice(0, 10))}, ${time}`;
};

/** Typing a number by hand, the rules, and deleting it all. */
function More({ steps, onChange }: { steps: Numbers; onChange: (fresh: Numbers) => void }) {
  const [typed, setTyped] = useState("");
  const type = useMutation({ mutationFn: typeSteps, onSuccess: (fresh) => { setTyped(""); onChange(fresh); } });
  const forget = useMutation({ mutationFn: forgetSteps, onSuccess: onChange });
  const [sure, setSure] = useState(false);
  return (
    <section className="slate grid gap-4 p-6 leading-snug">
      <details>
        <summary className="cursor-pointer font-bold">{t("Type today’s steps in")}</summary>
        <form onSubmit={(event) => { event.preventDefault(); if (typed) type.mutate(Number(typed)); }} className="mt-3 grid gap-4">
          <p className="text-[var(--soft)]">{t("From a watch or another app. Typed steps show in your history but earn no XP, because no sensor of ours saw them.")}</p>
          <label className="grid gap-1 font-bold">{t("Steps today")}<input inputMode="numeric" value={typed} onChange={(event) => setTyped(event.target.value.replace(/\D/g, "").slice(0, 5))} className="field" /></label>
          <button type="submit" disabled={!typed || type.isPending} className="stone-key mx-1 mb-2 justify-self-start">{t("Save")}</button>
          <p role="alert" className="font-bold empty:hidden">{type.error?.message}</p>
        </form>
      </details>
      <details>
        <summary className="cursor-pointer font-bold">{t("How steps count")}</summary>
        <p className="mt-2 text-[var(--soft)]">{t("The phone and the walk counter often see the same steps, so the bigger number counts, never the sum. A goal pays once a day and hurts the boss by 40, a walking mission by 20.")}</p>
        <p className="mt-2 text-[var(--soft)]">{t("Numbers nobody could walk are refused. No sensor can prove who carried the phone, so the prizes stay small.")}</p>
      </details>
      {(steps.goal > 0 || steps.phone) && (sure ? (
        <div className="grid gap-3">
          <p className="font-bold">{t("Delete every step, walk and goal, and unlink the phone? Your XP stays.")}</p>
          <div className="flex flex-wrap gap-6">
            <button type="button" disabled={forget.isPending} onClick={() => forget.mutate()} className="min-h-11 font-bold underline underline-offset-4">{t("Yes, delete")}</button>
            <button type="button" onClick={() => setSure(false)} className="min-h-11 font-bold underline underline-offset-4">{t("Keep them")}</button>
          </div>
          <p role="alert" className="font-bold empty:hidden">{forget.error?.message}</p>
        </div>
      ) : <button type="button" onClick={() => setSure(true)} className="min-h-11 justify-self-start font-bold underline underline-offset-4">{t("Delete my steps")}</button>)}
    </section>
  );
}

/** On the home screen: today's steps, or the invitation to pick a goal. */
export function StepStrip({ data: { steps, mentor }, onOpen }: { data: Dashboard; onOpen: () => void }) {
  return (
    <button type="button" onClick={onOpen} className="slate group grid gap-3 p-5 text-left">
      <span className="flex items-center justify-between gap-4">
        <span className="flex items-center gap-3 font-pixel text-xl leading-tight font-bold"><Icon name="steps" /> {steps.goal ? t("{done} of {target} steps", { done: big(steps.count), target: big(steps.goal) }) : t("Count your steps")}</span>
        <Icon name="send" className="size-5 shrink-0 transition-transform group-hover:translate-x-1" />
      </span>
      {steps.goal > 0 && <Path share={steps.count / steps.goal} />}
      <span className="leading-snug">
        {!steps.goal ? t("{name} bets that your thumb walks more than you do.", { name: mentor.name })
          : steps.paused ? t("Your goal is paused today. Rest comes first, and your streak is safe.")
            : steps.met ? t("Goal reached. Your shoes have asked for a day off.")
              : t("{name} has put money on the sofa.", { name: mentor.name })}
      </span>
    </button>
  );
}
