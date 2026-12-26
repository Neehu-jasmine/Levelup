"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type ReactNode, useState } from "react";
import { type Dashboard, feelBetter, restToday } from "@/lib/api";
import { dayAndDate, shortDay } from "@/lib/dates";
import { MUSCLES, muscleName } from "@/lib/gym";
import { type Advice, checkIn, type Cost, forgetRecovery, getRecovery, lightenMission, type Pattern, type Recovery as Numbers, type Sore } from "@/lib/recovery";
import { locale, plural, t } from "@/lib/text";
import { useVoice } from "@/lib/voice";
import { AvatarFigure } from "./Avatar";
import { DotNumber } from "./DotTimer";
import { Icon } from "./Icon";
import { Portrait } from "./Portrait";
import { Shell, type Tab } from "./Shell";

const FATIGUE = [
  { value: 1, label: "Fresh" },
  { value: 2, label: "Good" },
  { value: 3, label: "A bit tired" },
  { value: 4, label: "Tired" },
  { value: 5, label: "Exhausted" },
];
const ADVICE: Record<Advice, { label: string; text: string }> = {
  ready: { label: "Ready to train", text: "Your body has caught up. Train as planned." },
  easy: { label: "Take it easier", text: "You’re halfway back. Train, but a little less than planned." },
  rest: { label: "Recovery day", text: "Rest is today’s best training. The plan will wait." },
};
const LONGEST = 16 * 60;
const ENOUGH = 7 * 60;
const time = (minutes: number) => t("{h} h {m} min", { h: Math.floor(minutes / 60), m: minutes % 60 });
const big = (n: number) => n.toLocaleString(locale(), { maximumFractionDigits: 1 });

/** How somebody slept and feels, what that means for today, and what the last two weeks show. */
export function Recovery({ data, onTab, onBack, onGym, onTrain }: { data: Dashboard; onTab: (tab: Tab) => void; onBack: () => void; onGym: () => void; onTrain: () => void }) {
  const queries = useQueryClient();
  const { data: numbers, error, refetch } = useQuery({ queryKey: ["recovery"], queryFn: getRecovery });
  const [again, setAgain] = useState(false);
  const keep = (fresh: Numbers) => {
    queries.setQueryData(["recovery"], fresh);
    void queries.invalidateQueries({ queryKey: ["dashboard"] });
    void queries.invalidateQueries({ queryKey: ["gym"] });
    setAgain(false);
    window.scrollTo(0, 0);
  };
  const asking = numbers && (!numbers.checked || again);
  return (
    <div className="lab contents">
      <Shell data={data} tab="recovery" onTab={onTab} onBack={onBack} stage={<Pod data={data} score={numbers?.score ?? null} />}>
        <div className="relative z-10 -mt-6 grid gap-7 lg:mt-0">
          <h1 className="sr-only">{t("Recovery Lab")}</h1>
          {!numbers ? (
            <section className="slate grid justify-items-start gap-5 p-6">
              <p role={error ? "alert" : undefined} className="text-lg">{error?.message ?? t("Opening the lab.")}</p>
              {error && <button type="button" onClick={() => refetch()} className="stone-key mx-1 mb-2">{t("Try again")}</button>}
            </section>
          ) : (
            <>
              {asking ? <Questions numbers={numbers} onDone={keep} onCancel={numbers.checked ? () => setAgain(false) : undefined} /> : <Today data={data} numbers={numbers} onAgain={() => setAgain(true)} />}
              {!asking && <Plan data={data} advice={numbers.advice} onGym={onGym} onTrain={onTrain} />}
              {numbers.checked && !asking && <Opinion data={data} />}
              <Patterns numbers={numbers} />
              <TwoWeeks numbers={numbers} />
              <Notes numbers={numbers} onChange={keep} />
            </>
          )}
        </div>
      </Shell>
    </div>
  );
}

/** The healing pod: it fills up with the score. */
function Pod({ data, score }: { data: Dashboard; score: number | null }) {
  return (
    <>
      <span aria-hidden className="lab-night absolute inset-0" />
      <span aria-hidden className="pod"><i className="pod-fill" style={{ height: `${score ?? 0}%` }} />{Array.from({ length: 7 }, (_, n) => <b key={n} style={{ left: `${12 + n * 12}%`, animationDelay: `${n * -0.9}s` }} />)}</span>
      <AvatarFigure avatar={data.player.avatar} tier={data.progress.tier} />
      <span aria-hidden className="pod pod-glass" />
      <span className="absolute inset-x-0 top-0 grid justify-items-end p-4 lg:p-8"><span className="plate font-pixel font-semibold">{t("Recovery Lab")}</span></span>
    </>
  );
}

function Choice({ on, onClick, children, label }: { on: boolean; onClick: () => void; children: ReactNode; label?: string }) {
  return <button type="button" aria-pressed={on} aria-label={label} onClick={onClick} className={`chip min-h-11 px-4 font-medium ${on ? "bg-[var(--accent)]! text-[var(--on-accent)]!" : ""}`}>{children}</button>;
}

function Questions({ numbers: { today }, onDone, onCancel }: { numbers: Numbers; onDone: (fresh: Numbers) => void; onCancel?: () => void }) {
  const [slept, setSlept] = useState<number | null>(today.sleep ?? 7 * 60);
  const [touched, setTouched] = useState(today.sleep !== null && !today.from_phone);
  const [fatigue, setFatigue] = useState(today.fatigue ?? 0);
  const [sore, setSore] = useState<Sore>(today.sore);
  const phone = today.from_phone && !touched;
  const save = useMutation({
    // The phone's own number stays the phone's unless the player changes it.
    mutationFn: () => checkIn({ sleep_minutes: phone ? null : slept, fatigue, sore }),
    onSuccess: onDone,
  });
  const change = (by: number) => {
    setTouched(true);
    setSlept((now) => Math.min(LONGEST, Math.max(0, (now ?? ENOUGH) + by)));
  };
  return (
    <section aria-labelledby="ask" className="slate grid gap-6 p-6">
      <h2 id="ask" className="font-pixel text-3xl leading-tight font-bold">{t("How did you wake up?")}</h2>
      <div role="group" aria-labelledby="slept" className="grid gap-3">
        <h3 id="slept" className="text-lg leading-tight font-bold">{t("Sleep last night")}</h3>
        {slept === null ? (
          <button type="button" onClick={() => change(0)} className="min-h-11 justify-self-start font-bold underline underline-offset-4">{t("I do know how long I slept")}</button>
        ) : (
          <>
            <span className="flex h-14 items-stretch bg-[#0006] shadow-[0_0_0_2px_var(--edge)]">
              <button type="button" aria-label={t("Less")} onClick={() => change(-15)} className="w-14 font-pixel text-3xl font-bold hover:bg-[#fff2]">−</button>
              <output className="grid grow place-items-center font-pixel text-2xl font-bold tabular-nums">{time(slept)}</output>
              <button type="button" aria-label={t("More")} onClick={() => change(15)} className="w-14 font-pixel text-3xl font-bold hover:bg-[#fff2]">+</button>
            </span>
            {phone ? <p className="leading-snug text-[var(--soft)]">{t("Your phone sent this. Change it if it’s wrong.")}</p>
              : <button type="button" onClick={() => { setTouched(true); setSlept(null); }} className="min-h-11 justify-self-start font-bold underline underline-offset-4">{t("I don’t know")}</button>}
          </>
        )}
      </div>
      <div role="group" aria-labelledby="fatigue" className="grid gap-3">
        <h3 id="fatigue" className="text-lg leading-tight font-bold">{t("Energy right now")}</h3>
        <div className="flex flex-wrap gap-3">{FATIGUE.map(({ value, label }) => <Choice key={value} on={fatigue === value} onClick={() => setFatigue(value)}>{t(label)}</Choice>)}</div>
      </div>
      <div role="group" aria-labelledby="sore" className="grid gap-3">
        <h3 id="sore" className="text-lg leading-tight font-bold">{t("Sore muscles")}</h3>
        <p className="leading-snug text-[var(--soft)]">{t("Tap once for a little sore, twice for very sore. Sharp pain is different: skip training and see a doctor if it stays.")}</p>
        <div className="flex flex-wrap gap-3">
          {MUSCLES.map(({ value, label }) => {
            const level = sore[value] ?? 0;
            const words = [t(label), t("{muscle}, a little", { muscle: t(label) }), t("{muscle}, very", { muscle: t(label) })][level];
            return (
              <Choice key={value} on={level > 0} label={words} onClick={() => setSore(({ [value]: _, ...rest }) => (level === 2 ? rest : { ...rest, [value]: level + 1 }))}>
                {words}
              </Choice>
            );
          })}
        </div>
      </div>
      <button type="button" disabled={!fatigue || save.isPending} onClick={() => save.mutate()} className="gold-key mx-1 disabled:opacity-50">{save.isPending ? t("Saving") : t("Check in")}</button>
      {onCancel && <button type="button" onClick={onCancel} className="min-h-11 justify-self-start font-bold underline underline-offset-4">{t("Leave it as it was")}</button>}
      <p role="alert" className="font-bold empty:hidden">{save.error?.message}</p>
      <p className="text-sm leading-snug text-[var(--soft)]">{t("Only you see this. It earns no XP, so there’s no reason to be anything but honest.")}</p>
    </section>
  );
}

function reason(cost: Cost): string {
  if (cost.reason === "sleep") return t("You slept {time}. Seven hours or more works best for most adults.", { time: time(cost.minutes) });
  if (cost.reason === "fatigue") return cost.fatigue === 5 ? t("You feel exhausted.") : cost.fatigue === 4 ? t("You feel tired.") : t("You feel a bit tired.");
  if (cost.reason === "sore") return t("Still sore: {muscles}.", { muscles: cost.muscles.map((muscle) => t(muscleName(muscle))).join(", ") });
  if (cost.reason === "hard") return t("Yesterday’s workout was hard.");
  return plural(cost.days, "You’ve trained {n} day in a row.", "You’ve trained {n} days in a row.");
}

function Today({ data, numbers, onAgain }: { data: Dashboard; numbers: Numbers; onAgain: () => void }) {
  const { score, advice, costs, resting } = numbers;
  const lit = Math.round((score ?? 0) / 5);
  return (
    <section aria-labelledby="advice" className="slate grid gap-4 p-6">
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
        <DotNumber text={String(score)} slug={data.player.universe} className="h-14 text-[var(--accent)] sm:h-16" />
        <p className="font-pixel text-xl leading-none font-bold">{t("of 100 today")}</p>
      </div>
      <span aria-hidden className="grid grid-cols-10 gap-1.5">{Array.from({ length: 20 }, (_, n) => <span key={n} className={`stone ${n < lit ? "stone-lit" : ""}`} />)}</span>
      <h2 id="advice" className="mt-1 font-pixel text-3xl leading-tight font-bold">{t(ADVICE[advice!].label)}</h2>
      <p className="text-lg leading-snug">{resting ? t("You’re resting today. Your rival can’t score.") : t(ADVICE[advice!].text)}</p>
      <ul className="grid gap-2">
        {costs.length ? costs.map((cost) => (
          <li key={cost.reason} className="flex items-center justify-between gap-4 bg-[#0003] px-4 py-2.5 shadow-[inset_0_0_0_2px_#fff1]">
            <span className="leading-snug">{reason(cost)}</span>
            <span className="shrink-0 font-pixel text-2xl font-bold tabular-nums">−{cost.points}</span>
          </li>
        )) : <li className="leading-snug text-[var(--soft)]">{t("Nothing took points away today.")}</li>}
      </ul>
      <button type="button" onClick={onAgain} className="min-h-11 justify-self-start font-bold underline underline-offset-4">{t("Change my answers")}</button>
      <p className="text-sm leading-snug text-[var(--soft)]">{t("This is a rule of thumb for planning a workout, made from your own answers. It is not a medical measurement. If you feel unwell, or stay tired for weeks, talk to a doctor.")}</p>
    </section>
  );
}

/** What the advice does to today's training. */
function Plan({ data, advice, onGym, onTrain }: { data: Dashboard; advice: Advice | null; onGym: () => void; onTrain: () => void }) {
  const queries = useQueryClient();
  const onSuccess = (fresh: Dashboard) => {
    queries.setQueryData(["dashboard"], fresh);
    void queries.invalidateQueries({ queryKey: ["recovery"] });
    void queries.invalidateQueries({ queryKey: ["gym"] });
  };
  const lighten = useMutation({ mutationFn: lightenMission, onSuccess });
  const rest = useMutation({ mutationFn: restToday, onSuccess });
  const better = useMutation({ mutationFn: feelBetter, onSuccess });
  const { mission, gym, score } = data;
  const busy = lighten.isPending || rest.isPending || better.isPending;
  const lighter = mission.twists.includes("easy");
  return (
    <section aria-labelledby="today" className="slate grid gap-5 p-6">
      <h2 id="today" className="font-pixel text-2xl leading-tight font-bold">{t("What changes today")}</h2>
      {score.resting_today ? (
        <>
          <p className="text-lg leading-snug">{t("A recovery day. Nothing is asked of you, your streak is safe and your rival can’t score.")}</p>
          <button type="button" disabled={busy} onClick={() => better.mutate()} className="stone-key mx-1 mb-1 justify-self-start">{t("I’m feeling better now")}</button>
        </>
      ) : (
        <>
          {gym && !gym.done_today && (
            <div className="grid gap-3">
              <p className="leading-snug"><span className="font-bold">{t(gym.name)}.</span> {advice === "ready" ? t("Your gym plan stays as it is.") : advice === "easy" ? t("Your gym plan already has one set less for each exercise, and no weight goes up.") : t("If you do go, your gym plan is down to two light sets for each exercise.")}</p>
              <button type="button" onClick={onGym} className={`${advice === "ready" ? "gold-key" : "stone-key"} mx-1 mb-1 justify-self-start`}><Icon name="train" /> {t("Open the gym plan")}</button>
            </div>
          )}
          {!mission.completed && (
            <div className="grid gap-3">
              <p className="leading-snug"><span className="font-bold">{t(mission.title)}, {t("{n} min", { n: mission.minutes })}.</span> {lighter ? t("Half the rounds, because you’re not fully recovered.") : advice === "ready" ? t("Today’s mission stays as it is.") : t("Today’s mission can be cut to half its rounds.")}</p>
              {advice === "ready" || lighter ? <button type="button" onClick={onTrain} className="stone-key mx-1 mb-1 justify-self-start"><Icon name="play" /> {t("Go to the mission")}</button>
                : <button type="button" disabled={busy} onClick={() => lighten.mutate()} className="stone-key mx-1 mb-1 justify-self-start">{t("Make the mission lighter")}</button>}
            </div>
          )}
          {advice === "rest" && !mission.completed && !gym?.done_today && (
            <div className="grid gap-3">
              <p className="leading-snug">{t("Or stop here. A recovery day keeps your streak, and your rival can’t score on it.")}</p>
              <button type="button" disabled={busy} onClick={() => rest.mutate()} className="gold-key mx-1 mb-1 justify-self-start">{t("Take a recovery day")}</button>
            </div>
          )}
          {mission.completed && (!gym || gym.done_today) && <p className="text-lg leading-snug">{t("Today’s training is done. Eat, drink and sleep: that’s when it pays off.")}</p>}
        </>
      )}
      <p role="alert" className="font-bold empty:hidden">{(lighten.error ?? rest.error ?? better.error)?.message}</p>
    </section>
  );
}

function Opinion({ data }: { data: Dashboard }) {
  const { state, reply, english, problem, aboutRecovery } = useVoice();
  const thinking = state === "thinking";
  if (data.score.resting_today) return null;
  return (
    <section aria-live="polite" className="slate grid gap-4 p-6">
      <div className="flex items-center gap-4">
        <Portrait slug={data.player.universe} className="size-16 shrink-0" />
        <h2 className="font-pixel text-xl leading-tight font-bold">{t("{name} read the advice", { name: data.mentor.name })}</h2>
      </div>
      {thinking ? <p className="text-lg leading-snug">{t("{name} is thinking it over.", { name: data.mentor.name })}</p> : reply ? <p className="text-lg leading-snug font-medium">{reply}</p> : <p className="leading-snug text-[var(--soft)]">{t("Only the advice. Your sleep, your energy and your sore muscles are never sent.")}</p>}
      {!thinking && english && <p className="text-[var(--soft)]">{t("In English: {english}", { english })}</p>}
      {problem && <p role="alert" className="font-bold">{problem}</p>}
      <button type="button" disabled={thinking} onClick={aboutRecovery} className="stone-key mx-1 mb-2 justify-self-start"><Icon name="sound" className="size-5" /> {t("Hear your mentor")}</button>
    </section>
  );
}

function habit(pattern: Pattern): [string, string] {
  switch (pattern.kind) {
    case "short_nights": return [t("{n} of your last {of} nights were under seven hours.", pattern), t("Try to be in bed half an hour earlier tonight.")];
    case "tired_days": return [t("You felt tired on {n} of your last {of} check-ins.", pattern), t("Plan an easier week. If it goes on, talk to a doctor.")];
    case "no_rest_day": return [t("You trained on {n} of the last {of} days.", pattern), t("Muscles grow on days off. Leave at least one free this week.")];
    case "all_hard": return [t("Your last three workouts all felt hard."), t("Make the next one easy, so the one after it can be good.")];
    case "always_sore": return [t("{muscle}: sore on {n} of your last {of} check-ins.", { ...pattern, muscle: t(muscleName(pattern.muscle)) }), t("Give it a few easy days. If it hurts, see a doctor.")];
    case "sleep_helps": return [t("After short nights your tiredness is {bad} of 5. After longer ones it is {good}.", { bad: big(pattern.bad), good: big(pattern.good) }), t("Sleep is your strongest supplement, and it’s free.")];
  }
}

function Patterns({ numbers: { patterns, days } }: { numbers: Numbers }) {
  const known = days.filter(({ fatigue }) => fatigue !== null).length;
  return (
    <section aria-labelledby="patterns" className="slate grid gap-4 p-6">
      <h2 id="patterns" className="font-pixel text-2xl leading-tight font-bold">{t("What keeps you from recovering")}</h2>
      {patterns.length ? (
        <ul className="grid gap-4">
          {patterns.map((pattern) => {
            const [seen, tip] = habit(pattern);
            return <li key={pattern.kind} className="border-l-4 border-[var(--accent)] pl-4 leading-snug"><p className="font-bold">{seen}</p><p>{tip}</p></li>;
          })}
        </ul>
      ) : <p className="leading-snug">{known < 3 ? t("Check in on three days or more, and habits that hold you back show up here.") : t("No bad habit in the last two weeks. Keep it that way.")}</p>}
    </section>
  );
}

const MARKS = [
  { key: "effort", label: "Trained" },
  { key: "rested", label: "Rest day" },
] as const;

function TwoWeeks({ numbers }: { numbers: Numbers }) {
  const [picked, setPicked] = useState(numbers.days.length - 1);
  const { days, average_sleep, trained, last_rest } = numbers;
  if (days.every(({ score, sleep, effort }) => score === null && sleep === null && effort === null)) return null;
  const day = days[picked];
  const longest = Math.max(ENOUGH + 60, ...days.map(({ sleep }) => sleep ?? 0));
  const charts = [
    { key: "score", label: "Recovery, out of 100", height: (one: typeof day) => one.score ?? 0, line: null },
    { key: "sleep", label: "Sleep, with a line at seven hours", height: (one: typeof day) => ((one.sleep ?? 0) / longest) * 100, line: (ENOUGH / longest) * 100 },
  ];
  return (
    <section aria-labelledby="fortnight" className="slate grid gap-5 p-6">
      <h2 id="fortnight" className="font-pixel text-2xl leading-tight font-bold">{t("Your last two weeks")}</h2>
      <dl className="grid grid-cols-3 gap-3">
        {[
          [average_sleep === null ? "–" : time(average_sleep), t("average sleep this week")],
          [String(trained), t("days trained in the last seven")],
          [last_rest === null ? "–" : String(last_rest), t("days since your last day off")],
        ].map(([number, label]) => (
          <div key={label} className="grid content-start gap-1 bg-[#0003] p-3 shadow-[inset_0_0_0_2px_#fff1]"><dd className="order-first font-pixel text-xl leading-tight font-bold tabular-nums">{number}</dd><dt className="text-sm leading-tight text-[var(--soft)]">{label}</dt></div>
        ))}
      </dl>
      {charts.map(({ key, label, height, line }) => (
        <div key={key} className="grid gap-2">
          <h3 className="font-bold">{t(label)}</h3>
          <div className="relative grid h-24 grid-flow-col auto-cols-fr items-end gap-[3px] border-b-2 border-[var(--soft)]/50">
            {line !== null && <span aria-hidden className="absolute inset-x-0 border-t-2 border-dashed border-white/50" style={{ bottom: `${line}%` }} />}
            {days.map((one, n) => (
              <button key={one.day} type="button" tabIndex={key === "score" ? 0 : -1} aria-pressed={n === picked} aria-label={dayAndDate(one.day)} onClick={() => setPicked(n)} onPointerEnter={() => setPicked(n)} className="flex h-full items-end">
                <span className={`block w-full ${n === picked ? "bg-[var(--accent)]" : "bg-[var(--soft)]/60"}`} style={{ height: `${height(one)}%` }} />
              </button>
            ))}
          </div>
        </div>
      ))}
      <div aria-hidden className="-mt-3 grid grid-flow-col auto-cols-fr gap-[3px]">
        {days.map((one) => <span key={one.day} className={`h-2.5 ${one.effort !== null ? "bg-[var(--gold,#ffc53d)]" : one.rested ? "shadow-[inset_0_0_0_2px_var(--soft)]" : ""}`} />)}
      </div>
      <p aria-hidden className="flex flex-wrap gap-x-5 text-sm text-[var(--soft)]">{MARKS.map(({ key, label }) => <span key={key} className="flex items-center gap-2"><span className={`size-2.5 ${key === "effort" ? "bg-[#ffc53d]" : "shadow-[inset_0_0_0_2px_var(--soft)]"}`} />{t(label)}</span>)}</p>
      <p aria-live="polite" className="leading-snug"><span className="font-bold">{dayAndDate(day.day)}.</span> {[
        day.score !== null && t("Recovery {n} of 100", { n: day.score }),
        day.sleep !== null && t("slept {time}", { time: time(day.sleep) }),
        day.effort !== null && t("trained"),
        day.rested && t("rested"),
      ].filter(Boolean).join(", ") || t("Nothing was noted that day.")}</p>
    </section>
  );
}

function Notes({ numbers, onChange }: { numbers: Numbers; onChange: (fresh: Numbers) => void }) {
  const [sure, setSure] = useState(false);
  const forget = useMutation({ mutationFn: forgetRecovery, onSuccess: (fresh) => { setSure(false); onChange(fresh); } });
  return (
    <section className="slate grid gap-4 p-6 leading-snug">
      <details>
        <summary className="cursor-pointer font-bold">{t("How the points work")}</summary>
        <p className="mt-2 text-[var(--soft)]">{t("You start at 100. Short sleep takes 10, 22 or 35, tiredness 10, 30 or 45, a little sore 5 and very sore 12 for each muscle up to 25, a hard day before 8 or 15, and 3 or more training days in a row 8 or 15. From 75 you’re ready, from 45 take it easier, below that rest.")}</p>
      </details>
      <details>
        <summary className="cursor-pointer font-bold">{t("Sleep from your Android phone")}</summary>
        <p className="mt-2 text-[var(--soft)]">{numbers.phone_sleep ? t("Linked. The last sleep arrived on {day}.", { day: shortDay(numbers.phone_sleep.slice(0, 10)) }) : t("The LEVELUP Steps app can send your sleep too, if a watch or sleep app saves it in Health Connect. Link it on the Steps page and tap “Send my sleep too”. On an iPhone, type it here.")}</p>
      </details>
      {sure ? (
        <div className="grid justify-items-start gap-4">
          <p>{t("Every check-in and every night will be deleted for good.")}</p>
          <button type="button" disabled={forget.isPending} onClick={() => forget.mutate()} className="stone-key mx-1">{t("Yes, delete it")}</button>
          <button type="button" onClick={() => setSure(false)} className="min-h-11 font-bold underline underline-offset-4">{t("Keep it")}</button>
        </div>
      ) : <button type="button" onClick={() => setSure(true)} className="min-h-11 justify-self-start font-bold underline underline-offset-4">{t("Delete my recovery history")}</button>}
      <p role="alert" className="font-bold empty:hidden">{forget.error?.message}</p>
    </section>
  );
}

/** Recovery on the home screen. */
export function RecoveryStrip({ data: { recovery }, onOpen }: { data: Dashboard; onOpen: () => void }) {
  const { score, advice, resting } = recovery;
  return (
    <button type="button" onClick={onOpen} className="lab slate group grid gap-3 p-5 text-left">
      <span className="flex items-center justify-between gap-4">
        <span className="flex items-center gap-3 font-pixel text-xl leading-tight font-bold"><Icon name="moon" /> {advice ? t(ADVICE[advice].label) : t("How did you wake up?")}</span>
        <Icon name="send" className="size-5 shrink-0 transition-transform group-hover:translate-x-1" />
      </span>
      {score !== null && <span aria-hidden className="grid grid-cols-10 gap-1.5">{Array.from({ length: 10 }, (_, n) => <span key={n} className={`stone ${n < Math.round(score / 10) ? "stone-lit" : ""}`} />)}</span>}
      <span className="leading-snug">{resting ? t("You’re resting today. Your rival can’t score.") : advice ? t(ADVICE[advice].text) : t("Tell the Recovery Lab how you slept, and today’s workout fits how you feel.")}</span>
    </button>
  );
}
