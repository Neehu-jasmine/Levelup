"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type RefObject, useEffect, useMemo, useRef, useState } from "react";
import { Figure } from "@/figure/Figure";
import type { Dashboard } from "@/lib/api";
import { useCoach } from "@/lib/coach";
import { dropSet, dropWorkout, finishWorkout, type Lift, type LiveAction, type LoggedSet, logSet, markBusy, muscleName, type OpenWorkout, type PlannedGym, type Station, stationName, type Summary, swapLift } from "@/lib/gym";
import { useMusic } from "@/lib/music";
import { EFFORTS } from "@/lib/options";
import { beep } from "@/lib/sound";
import { plural, t } from "@/lib/text";
import { useVoice } from "@/lib/voice";
import { AvatarFace, AvatarFigure } from "./Avatar";
import { DotTimer } from "./DotTimer";
import { target } from "./Gym";
import { LiftPicker } from "./GymEditor";
import { Icon } from "./Icon";
import { LiveMentor } from "./LiveMentor";
import { Shell, type Tab } from "./Shell";
import { Stepper } from "./Stepper";
import { Centered, Won } from "./Train";

const MOST_SETS = 12;

type Props = {
  data: Dashboard;
  gym: PlannedGym;
  onTab: (tab: Tab) => void;
  onBack: () => void;
  onLeave: () => void;
  guard: RefObject<(() => void) | null>;
  onTrophies: () => void;
  onDone: () => void;
};

export function GymWorkout(props: Props) {
  const { data, gym, onTab, onBack, onTrophies, onDone, guard } = props;
  const queries = useQueryClient();
  const [rating, setRating] = useState(false);
  const [over, setOver] = useState<{ summary: Summary | null; before: Dashboard } | null>(null);
  const { wake, aboutGym } = useVoice();
  const finish = useMutation({
    mutationFn: (result: { effort: number; hurt?: boolean }) => finishWorkout(gym.open!.id, result),
    onSuccess: ({ summary, dashboard }, { hurt }) => {
      setOver({ summary, before: data });
      queries.setQueryData(["dashboard"], dashboard);
      void queries.invalidateQueries({ queryKey: ["gym"] });
      window.scrollTo(0, 0);
      if (summary && !hurt) void aboutGym();
    },
  });

  const handsFree = useRef(false);
  const working = Boolean(gym.open) && !over;
  useEffect(() => {
    if (working) return () => useMusic.getState().stop();
  }, [working]);

  // The phone's back button returns to the plan. Every set is already saved.
  useEffect(() => {
    guard.current = () => (rating ? setRating(false) : onDone());
    return () => void (guard.current = null);
  }, [guard, onDone, rating]);

  const { player } = data;
  if (over) {
    const { summary, before } = over;
    return (
      <Shell data={data} tab="gym" onTab={onTab} onBack={onDone} stage={<AvatarFigure avatar={player.avatar} />}>
        <Centered
          face={<AvatarFace avatar={player.avatar} mood={summary ? "happy" : "rest"} className="size-24" />}
          title={summary ? t("Workout done") : t("Good call. Stopping is training too.")}
          text={summary ? won(summary) : t("Today is a rest day now. If the pain gets worse or doesn’t ease, please see a doctor.")}
        />
        {summary && <Result summary={summary} />}
        {summary && <div className="mt-7"><Won data={data} before={before} onTrophies={onTrophies} /></div>}
        <button type="button" onClick={onDone} className="stone-key mx-1 mt-8 mb-3">{t("Back to my plan")}</button>
      </Shell>
    );
  }
  if (!gym.open) return null;
  if (rating) {
    return (
      <Shell data={data} tab="gym" onTab={onTab} onBack={onBack} stage={<AvatarFigure avatar={player.avatar} />} bar={false}>
        <Centered face={<AvatarFace avatar={player.avatar} mood="happy" className="size-24" />} title={t("How hard was that?")} text={t("Be honest. It decides your next weights.")} />
        <div className="grid gap-5">
          {EFFORTS.map((label, i) => (
            <button key={label} type="button" disabled={finish.isPending} onClick={() => { wake(); finish.mutate({ effort: i + 1 }); }} className="stone-key mx-1">{t(label)}</button>
          ))}
          <p role="alert" className="font-bold">{finish.error?.message}</p>
          {handsFree.current && (
            <LiveMentor data={data} workout={gym.open} exercise={gym.open.exercises[0].name} muted={false} noisy={() => false} handsFree={handsFree} rating onAction={(action) => {
              if (action.do === "rate" && !finish.isPending) finish.mutate({ effort: action.effort! });
              if (action.do === "hurt") finish.mutate({ effort: 5, hurt: true });
            }} />
          )}
        </div>
      </Shell>
    );
  }
  return <Working {...props} handsFree={handsFree} workout={gym.open} onRate={() => { window.scrollTo(0, 0); setRating(true); }} onHurt={() => finish.mutate({ effort: 5, hurt: true })} />;
}

function won({ xp, too_fast, already_paid }: Summary) {
  if (too_fast) return t("These sets were logged faster than anyone can lift them, so this workout earns no XP. It is still in your log.");
  if (already_paid) return t("It’s in your log. You had already earned today’s gym XP.");
  return t("You earned {xp} XP. Your next weights are ready.", { xp });
}

function Result({ summary }: { summary: Summary }) {
  return (
    <div className="grid gap-5">
      <dl className="grid grid-cols-3 gap-3">
        {[
          [t("minutes"), summary.minutes],
          [t("of {n} sets", { n: summary.planned_sets }), summary.sets],
          [t("kg lifted in all"), summary.volume],
        ].map(([label, value]) => (
          <div key={label} className="plate grid content-start justify-items-center py-3 text-center">
            <dt className="order-2 text-sm leading-tight">{label}</dt>
            <dd className="font-pixel text-3xl leading-none font-bold tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>
      {summary.records.length > 0 && (
        <section className="slate badge-in grid gap-2 p-5 text-center">
          <h2 className="font-pixel text-2xl font-bold text-[var(--accent)]">{plural(summary.records.length, "New personal record", "{n} new personal records")}</h2>
          <p className="text-lg leading-snug font-bold">{summary.records.map((name) => t(name)).join(", ")}</p>
        </section>
      )}
    </div>
  );
}

function Working({ data, onTab, onBack, onDone, workout, handsFree, onRate, onHurt }: Props & { workout: OpenWorkout; handsFree: RefObject<boolean>; onRate: () => void; onHurt: () => void }) {
  const queries = useQueryClient();
  const { exercises, sets } = workout;
  const doneOf = (name: string) => sets.filter((set) => set.exercise === name);
  const [at, setAt] = useState(() => Math.max(0, exercises.findIndex((lift) => doneOf(lift.name).length < lift.sets)));
  const lift = exercises[at];
  const done = doneOf(lift.name);
  const [extra, setExtra] = useState<Record<string, number>>({});
  const [muted, setMuted] = useState(false);
  const [rest, setRest] = useState<{ until: number; left: number } | null>(null);
  const hurt = useRef<HTMLDialogElement>(null);
  const picker = useRef<HTMLDialogElement>(null);
  const [swapping, setSwapping] = useState<string | null>(null);
  /** True when the swap is asked for because somebody else is on the equipment. */
  const [taken, setTaken] = useState(false);

  const lines = useMemo(() => exercises.map(({ name, how, line }) => ({ name, how, line, part: "main" as const, seconds: 0, rest: 0 })), [exercises]);
  const { warmUp, say, explain, talking } = useCoach(lines, muted);
  const heard = useRef(false);
  const hearHow = () => {
    if (!heard.current) warmUp();
    heard.current = true;
    void say(lift.line);
  };

  const quiet = useRef(muted);
  quiet.current = muted;
  const until = rest?.until;
  useEffect(() => useMusic.getState().rest(Boolean(until)), [until]);
  useEffect(() => {
    if (!until) return;
    const timer = setInterval(() => {
      const left = Math.ceil((until - Date.now()) / 1000);
      if (left > 0) return setRest({ until, left });
      if (!quiet.current) beep(880, 0.3);
      setRest(null);
    }, 250);
    return () => clearInterval(timer);
  }, [until]);

  const keep = (next: LoggedSet[]) =>
    queries.setQueryData<PlannedGym>(["gym"], (now) => now && { ...now, open: now.open && { ...now.open, sets: next } });
  const save = useMutation({
    mutationFn: (set: LoggedSet) => logSet(workout.id, set),
    onSuccess: (_, set) => {
      const others = sets.filter((one) => one.exercise !== set.exercise || one.number !== set.number);
      keep([...others, set].toSorted((a, b) => a.number - b.number));
      if (others.length === sets.length && done.length + 1 < rows) setRest({ until: Date.now() + lift.rest * 1000, left: lift.rest });
    },
  });
  const drop = useMutation({
    mutationFn: (number: number) => dropSet(workout.id, lift.name, number),
    onSuccess: (_, number) => keep(sets.filter((one) => one.exercise !== lift.name || one.number !== number)),
  });
  const swap = useMutation({
    mutationFn: (next: Lift) => swapLift(workout.id, lift.name, next.name),
    onSuccess: (fresh) => queries.setQueryData(["gym"], fresh),
  });
  const busy = useMutation({
    mutationFn: (station: Station) => markBusy(station, true),
    onSuccess: (fresh) => {
      queries.setQueryData(["gym"], fresh);
      void queries.invalidateQueries({ queryKey: ["gym-others"] });
      setTaken(true);
      setSwapping(lift.name);
      picker.current!.showModal();
    },
  });
  const quit = useMutation({
    mutationFn: () => dropWorkout(workout.id),
    onSuccess: () => {
      void queries.invalidateQueries({ queryKey: ["gym"] });
      void queries.invalidateQueries({ queryKey: ["dashboard"] });
      onDone();
    },
  });

  const rows = Math.min(MOST_SETS, Math.max(lift.sets, ...done.map(({ number }) => number)) + (extra[lift.name] ?? 0));
  const next = Array.from({ length: rows }, (_, n) => n + 1).find((number) => done.every((set) => set.number !== number)) ?? rows;
  const planned = exercises.reduce((sum, one) => sum + one.sets, 0);
  const counted = exercises.reduce((sum, one) => sum + Math.min(one.sets, doneOf(one.name).length), 0);
  const problem = save.error ?? drop.error ?? swap.error ?? busy.error ?? quit.error;
  const move = (to: number) => {
    setAt(to);
    setRest(null);
    window.scrollTo(0, 0);
  };

  /** Does on the screen what the mentor was told. */
  const obey = (action: LiveAction) => {
    if (action.open_workout) queries.setQueryData<PlannedGym>(["gym"], (now) => now && { ...now, open: action.open_workout! });
    const to = exercises.findIndex(({ name }) => name === (action.do === "open" ? action.exercise : action.open));
    if (action.do === "saved") beep(660);
    if (to >= 0) move(to);
    if (action.seconds) setRest({ until: Date.now() + action.seconds * 1000, left: action.seconds });
    if (action.do === "stop_rest") setRest(null);
    if (action.do === "finish") onRate();
    if (action.do === "hurt") {
      useMusic.getState().stop();
      hurt.current!.showModal();
    }
  };

  return (
    <Shell data={data} tab="gym" onTab={onTab} onBack={onBack} bar={false} stage={<Figure buddy={data.player.buddy} exercise={lift.name} moving={!rest} className="on-ground" />}>
      <div className="relative z-10 -mt-6 grid gap-6 lg:mt-0">
        <header className="slate grid gap-3 p-4">
          <div className="flex items-center justify-between gap-4">
            <h1 className="font-pixel text-xl leading-tight font-bold">{t(workout.name)}</h1>
            <Elapsed since={workout.started_at} />
          </div>
          <ol className="flex gap-1.5" aria-label={t("Exercises in this workout")}>
            {exercises.map((one, n) => {
              const part = Math.min(1, doneOf(one.name).length / one.sets);
              return (
                <li key={one.name} className="grow">
                  <button type="button" aria-label={`${t(one.name)}, ${t("{done} of {total} sets", { done: doneOf(one.name).length, total: one.sets })}`} aria-current={n === at ? "step" : undefined} onClick={() => move(n)} className="block w-full py-2.5">
                    <span className={`block h-4 bg-[#0007] ${n === at ? "shadow-[0_0_0_2px_#fff]" : "shadow-[0_0_0_2px_#0009]"}`}><span className="block h-full bg-[var(--accent)]" style={{ width: `${part * 100}%` }} /></span>
                  </button>
                </li>
              );
            })}
          </ol>
        </header>

        <section aria-labelledby="lift" className="grid gap-2 text-center">
          <p className="text-sm font-bold text-[var(--soft)]">{at + 1} / {exercises.length}, {t(muscleName(lift.muscle))}</p>
          <h2 id="lift" className="font-pixel text-3xl leading-tight font-bold">{t(lift.name)}</h2>
          <p className="font-bold tabular-nums">{target(lift)}</p>
          <p className="mx-auto max-w-sm text-lg leading-snug">{t(lift.how)}</p>
          <div className="flex flex-wrap justify-center gap-x-6">
            <button type="button" onClick={hearHow} className="flex min-h-11 items-center gap-2 font-bold underline underline-offset-4"><Icon name="sound" className="size-5" /> {t("Hear how")}</button>
            {!done.length && <button type="button" onClick={() => { setTaken(false); setSwapping(lift.name); picker.current!.showModal(); }} className="min-h-11 font-bold underline underline-offset-4">{t("Swap")}</button>}
            <button type="button" onClick={() => { setMuted(!muted); if (!muted) useMusic.getState().stop(); }} className="flex min-h-11 items-center gap-2 font-bold underline underline-offset-4"><Icon name={muted ? "muted" : "sound"} className="size-5" /> {muted ? t("Turn sound on") : t("Turn sound off")}</button>
          </div>
          {!done.length && lift.stations.length > 0 && (
            <div className="flex flex-wrap justify-center gap-3">
              {lift.stations.map((station) => (
                <button key={station} type="button" disabled={busy.isPending} onClick={() => busy.mutate(station)} className="chip min-h-11 px-4 font-medium disabled:opacity-60">{t("{name}: taken?", { name: t(stationName(station)) })}</button>
              ))}
            </div>
          )}
        </section>

        <LiveMentor data={data} workout={workout} exercise={lift.name} muted={muted} noisy={talking} onAction={obey} onTooLoud={() => void explain("too-loud")} handsFree={handsFree} />

        {rest && (
          <section className="slate badge-in grid justify-items-center gap-3 p-5 text-center" aria-label={t("Rest")}>
            <p className="font-pixel text-xl font-bold">{t("Rest")}</p>
            <DotTimer seconds={rest.left} slug={data.player.universe} className="h-14 text-[var(--accent)]" />
            <button type="button" onClick={() => setRest(null)} className="min-h-11 font-bold underline underline-offset-4">{t("I’m ready now")}</button>
          </section>
        )}

        <ol className="grid gap-4" key={lift.name}>
          {Array.from({ length: rows }, (_, n) => {
            const number = n + 1;
            const logged = done.find((set) => set.number === number);
            const last = done.findLast((set) => set.number < number);
            if (!logged && number > next) return <li key={number} className="px-4 py-1 font-pixel text-lg text-[var(--soft)]">{t("Set {n}", { n: number })}</li>;
            return (
              <SetRow
                key={number}
                number={number}
                lift={lift}
                logged={logged}
                first={last ? { reps: last.reps, weight: last.weight_kg } : { reps: lift.high, weight: lift.weight }}
                busy={save.isPending || drop.isPending}
                onSave={(reps, weight_kg) => { beep(660); save.mutate({ exercise: lift.name, number, reps, weight_kg }); }}
                onDrop={() => drop.mutate(number)}
              />
            );
          })}
        </ol>
        {rows < MOST_SETS && done.length >= lift.sets && (
          <button type="button" onClick={() => setExtra({ ...extra, [lift.name]: (extra[lift.name] ?? 0) + 1 })} className="min-h-11 justify-self-center font-bold underline underline-offset-4">{t("Add one more set")}</button>
        )}
        <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{problem?.message}</p>

        <div className="mx-1 grid gap-6">
          {at + 1 < exercises.length ? (
            <button type="button" onClick={() => move(at + 1)} className={done.length >= lift.sets ? "gold-key" : "stone-key"}>{t("Next: {name}", { name: t(exercises[at + 1].name) })}</button>
          ) : null}
          <button type="button" disabled={!sets.length} onClick={onRate} className={`${counted === planned || at + 1 === exercises.length ? "gold-key" : "stone-key"} disabled:opacity-50`}>
            {counted < planned ? t("Finish now, {n} sets left", { n: planned - counted }) : t("Finish workout")}
          </button>
        </div>
        <div className="flex flex-wrap justify-center gap-x-8">
          <button type="button" onClick={() => hurt.current!.showModal()} className="min-h-12 font-pixel text-lg font-semibold underline underline-offset-4">{t("This hurts")}</button>
          {!sets.length && <button type="button" disabled={quit.isPending} onClick={() => quit.mutate()} className="min-h-12 font-pixel text-lg font-semibold underline underline-offset-4">{t("Not now")}</button>}
        </div>
      </div>

      <LiftPicker dialog={picker} insteadOf={swapping} free={taken} taken={exercises.map(({ name }) => name)} buddy={data.player.buddy} onPick={(next) => { picker.current!.close(); swap.mutate(next); }} />
      <dialog ref={hurt} aria-labelledby="hurt-title" className="slate m-auto max-w-sm p-7 backdrop:bg-black/70">
        <h2 id="hurt-title" className="font-pixel text-2xl font-bold">{t("Stop. Let’s not push it.")}</h2>
        <p className="mt-2 leading-relaxed">{t("If you have chest pain, feel faint or can’t catch your breath, call 112 now. Otherwise, take a breath. Stopping here is a good decision, not a failure.")}</p>
        <div className="mt-6 grid gap-6 pb-2">
          <button type="button" autoFocus onClick={() => { hurt.current!.close(); onHurt(); }} className="gold-key gold-key-small">{t("Stop for today")}</button>
          <button type="button" onClick={() => { hurt.current!.close(); if (at + 1 < exercises.length) move(at + 1); }} className="stone-key">{t("I’m okay, skip this exercise")}</button>
        </div>
      </dialog>
    </Shell>
  );
}

function Elapsed({ since }: { since: string }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  const seconds = Math.max(0, Math.floor((now - Date.parse(since)) / 1000));
  return <p role="timer" className="plate shrink-0 font-pixel font-semibold tabular-nums">{Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, "0")}</p>;
}

/** One set: what was lifted, and the key that saves it. A saved set can be opened again. */
function SetRow({ number, lift, logged, first, busy, onSave, onDrop }: {
  number: number;
  lift: OpenWorkout["exercises"][number];
  logged?: LoggedSet;
  first: { reps: number; weight: number };
  busy: boolean;
  onSave: (reps: number, weight: number) => void;
  onDrop: () => void;
}) {
  const [typed, setTyped] = useState<{ reps?: number; weight?: number }>({});
  const [open, setOpen] = useState(false);
  const reps = typed.reps ?? logged?.reps ?? first.reps;
  const weight = typed.weight ?? logged?.weight_kg ?? first.weight;
  const unit = lift.held ? t("Seconds") : t("Reps");
  const loaded = lift.step > 0;
  if (logged && !open) {
    return (
      <li className="flex min-h-14 items-center gap-4 bg-[#0004] px-4 shadow-[inset_0_0_0_2px_var(--accent)]">
        <span className="grid size-8 shrink-0 place-items-center bg-[var(--accent)] font-pixel text-lg font-bold text-[var(--on-accent)]">✓</span>
        <span className="grow text-lg font-bold tabular-nums">{lift.held ? t("{n} seconds", { n: logged.reps }) : t("{n} reps", { n: logged.reps })}{logged.weight_kg > 0 && `, ${t("{weight} kg", { weight: logged.weight_kg })}`}</span>
        <button type="button" onClick={() => setOpen(true)} className="min-h-11 font-bold underline underline-offset-4">{t("Change")}</button>
      </li>
    );
  }
  return (
    <li className="slate grid gap-3 p-4">
      <p className="font-pixel text-lg leading-none font-bold">{t("Set {n}", { n: number })}</p>
      <div className="flex items-end gap-3">
        <div className={`grid grow gap-3 ${loaded ? "grid-cols-2" : ""}`}>
          <Stepper label={unit} value={reps} min={1} max={600} step={lift.held ? 5 : 1} onChange={(reps) => setTyped({ ...typed, reps })} />
          {loaded && <Stepper label={t("kg")} value={weight} min={0} max={500} step={lift.step} onChange={(weight) => setTyped({ ...typed, weight })} />}
        </div>
        <button type="button" aria-label={t("Save set {n}", { n: number })} disabled={busy || reps < 1} onClick={() => { onSave(reps, weight); setOpen(false); setTyped({}); }} className="gold-key mb-1 min-h-11 px-4 text-2xl">✓</button>
      </div>
      {logged && <button type="button" disabled={busy} onClick={() => { onDrop(); setOpen(false); setTyped({}); }} className="min-h-11 justify-self-start font-bold underline underline-offset-4">{t("Take this set back")}</button>}
    </li>
  );
}
