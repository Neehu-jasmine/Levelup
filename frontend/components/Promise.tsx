"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type ReactNode, useState } from "react";
import { type Dashboard, dropPromise, hearPromise, type Idea, type Ideas, makePromise, type Promised, readPromise } from "@/lib/api";
import { longDay } from "@/lib/dates";
import { PAGE, shrink } from "@/lib/picture";
import { LONGEST_PROMISE } from "@/lib/options";
import { useVoice } from "@/lib/voice";
import { Choices, TrainingDays } from "./Choices";
import { Icon } from "./Icon";
import { Mic } from "./Mentor";
import { SarvamSteps } from "./SarvamSteps";
import { plural, t } from "@/lib/text";

/** Evenly spread days for "four days a week", as weekdays where Monday is 0. */
const SPREAD: Record<number, number[]> = { 2: [0, 3], 3: [0, 2, 4], 4: [0, 1, 3, 5], 5: [0, 1, 2, 3, 4], 6: [0, 1, 2, 3, 4, 5], 7: [0, 1, 2, 3, 4, 5, 6] };
const BLANK: Idea = { words: "", days_per_week: null, by: null, exercise: true };

/** On the home screen: the promise and how it is going, or the invitation to make one. */
export function PromiseStrip({ data: { promise, mentor }, refused, onOpen }: { data: Dashboard; refused?: string; onOpen: () => void }) {
  return (
    <button type="button" onClick={onOpen} className="slate group grid gap-2.5 p-5 text-left">
      <span className="flex items-center justify-between gap-4">
        <span className="font-pixel text-xl leading-tight font-bold">{promise ? t("Your 2027 promise") : t("What’s your 2027 resolution?")}</span>
        <Icon name="send" className="size-5 shrink-0 transition-transform group-hover:translate-x-1" />
      </span>
      {promise ? (
        <>
          <span className="text-lg leading-snug font-medium break-words">{promise.words}</span>
          <span className="leading-snug text-[var(--soft)]">{tally(promise)}</span>
        </>
      ) : refused ? (
        <span role="alert" className="leading-snug font-bold">{refused}</span>
      ) : (
        <span className="leading-snug">{t("Say it, write it or photograph your list. {name} will hold you to it.", { name: mentor.name })}</span>
      )}
    </button>
  );
}

const days = (n: number) => plural(n, "{n} day", "{n} days");
function tally({ day, trained, missed }: Promised) {
  if (day === 0 && trained === 0) return t("Promised today. The count starts now.");
  return t("Day {day}. Trained {trained}, skipped {missed}.", { day: day + 1, trained: days(trained), missed: days(missed) });
}

export function Promises({ data, onTrain }: { data: Dashboard; onTrain: () => void }) {
  const [changing, setChanging] = useState(false);
  if (data.promise && !changing) return <Kept data={data} promise={data.promise} onTrain={onTrain} onChange={() => setChanging(true)} />;
  return <Make data={data} onDone={() => setChanging(false)} />;
}

const Panel = ({ children }: { children: ReactNode }) => <div className="slate relative z-10 -mt-10 grid w-full gap-4 p-6 lg:mt-0">{children}</div>;

/** The promise that was made, and the mentor's report on it. */
function Kept({ data, promise, onTrain, onChange }: { data: Dashboard; promise: Promised; onTrain: () => void; onChange: () => void }) {
  const { state, reply, english, problem, steps, report, hush } = useVoice();
  const queries = useQueryClient();
  const drop = useMutation({ mutationFn: dropPromise, onSuccess: (fresh) => queries.setQueryData(["dashboard"], fresh) });
  const resting = data.score.resting_today;
  return (
    <div className="grid gap-6">
      <Panel>
        <h2 className="font-pixel text-xl font-bold">{t("Your 2027 promise")}</h2>
        <p className="text-2xl leading-snug font-bold break-words">{promise.words}</p>
        <p className="leading-snug text-[var(--soft)]">
          {t("Promised to {name} on {date}.", { name: data.mentor.name, date: longDay(promise.made_on) })} {promise.by && t("Due by {date}.", { date: longDay(promise.by) })}
        </p>
        <dl className="grid grid-cols-3 gap-3">
          <Count label={t("Day")} value={promise.day + 1} />
          <Count label={t("Trained")} value={promise.trained} />
          <Count label={t("Skipped")} value={promise.missed} />
        </dl>
        <p className="text-sm leading-snug text-[var(--soft)]">{t("Days off and rest for pain or illness never count as skipped.")}</p>
      </Panel>

      <section aria-live="polite" className="slate grid gap-4 p-6">
        <h2 className="font-pixel text-xl font-bold">{t("Promise report")}</h2>
        {state === "thinking" ? (
          <p className="text-lg">{t("{name} is going through your week.", { name: data.mentor.name })}</p>
        ) : reply ? (
          <>
            <p className="text-lg leading-snug font-medium">{reply}</p>
            {english && <p className="text-[var(--soft)]">{t("In English: {english}", { english })}</p>}
          </>
        ) : (
          <p className="leading-snug">{resting ? t("You’re resting today. The report can wait.") : t("What you promised beside what you did in the last seven days, read out by {name}.", { name: data.mentor.name })}</p>
        )}
        {problem && <p role="alert" className="font-bold">{problem}</p>}
        <div className="mx-1 mb-2 flex flex-wrap gap-x-6 gap-y-5">
          <button type="button" disabled={resting || state === "thinking"} onClick={report} className={`${reply ? "stone-key" : "gold-key gold-key-small"} grow disabled:opacity-60`}>
            <Icon name="sound" className="size-5" /> {reply ? t("Hear it again") : t("Hear my report")}
          </button>
          {reply && !data.mission.completed && (
            <button type="button" onClick={onTrain} className="gold-key gold-key-small grow">
              <Icon name="play" className="size-5" /> {t("Keep it. {minutes} minutes", { minutes: data.mission.minutes })}
            </button>
          )}
        </div>
      </section>
      <SarvamSteps steps={steps} />

      <div className="mx-1 mb-2 flex flex-wrap gap-x-6 gap-y-5">
        <button type="button" onClick={() => { hush(); onChange(); }} className="stone-key">{t("Change my promise")}</button>
        <button type="button" disabled={drop.isPending} onClick={() => { hush(); drop.mutate(); }} className="stone-key">{t("Delete it")}</button>
      </div>
      <p role="alert" className="font-bold empty:hidden">{drop.error?.message}</p>
    </div>
  );
}

const Count = ({ label, value }: { label: string; value: number }) => (
  <div className="plate grid justify-items-center">
    <dt className="order-2 text-sm">{label}</dt>
    <dd className="font-pixel text-3xl leading-none font-bold tabular-nums">{value}</dd>
  </div>
);

/** Say it, photograph it or write it. Whichever way, the player confirms the words first. */
function Make({ data, onDone }: { data: Dashboard; onDone: () => void }) {
  const [found, setFound] = useState<Ideas | null>(null);
  const [chosen, setChosen] = useState<Idea | null>(null);
  const { state, problem: micProblem } = useVoice();
  const spoken = useMutation({ mutationFn: hearPromise, onSuccess: take });
  const photo = useMutation({ mutationFn: async (file: File) => readPromise(await shrink(file, PAGE)), onSuccess: take });
  const busy = state !== "idle" || photo.isPending;
  const problem = micProblem || spoken.error?.message || photo.error?.message;

  function take(ideas: Ideas) {
    setFound(ideas);
    setChosen(ideas.ideas.length === 1 ? ideas.ideas[0] : null);
  }
  function again() {
    setFound(null);
    setChosen(null);
    spoken.reset();
    photo.reset();
  }

  if (chosen) return <Confirm key={chosen.words} data={data} idea={chosen} steps={found?.steps ?? []} onBack={again} onDone={onDone} />;
  if (found) {
    return (
      <div className="grid gap-6">
        <Panel>
          <Choices
            legend={t("Which one do you promise?")}
            name="idea"
            options={found.ideas.map((idea, n) => ({ value: n, label: idea.words }))}
            value={null}
            onChange={(n) => setChosen(found.ideas[n])}
          />
          <p className="leading-snug text-[var(--soft)]">{t("Pick one. {name} can only count training days, so a promise about exercise works best.", { name: data.mentor.name })}</p>
        </Panel>
        <SarvamSteps steps={found.steps} />
        <button type="button" onClick={again} className="stone-key mx-1 mb-2 justify-self-start">{t("Start again")}</button>
      </div>
    );
  }
  return (
    <div className="grid grid-cols-[100%] justify-items-center gap-6">
      <Panel>
        <h2 className="font-pixel text-2xl leading-tight font-bold">{t("What’s your 2027 resolution?")}</h2>
        <p className="text-lg leading-snug">{t("Say it out loud. {name} will keep it, with today’s date, and bring it up the next time you make an excuse.", { name: data.mentor.name })}</p>
        <p className="leading-snug text-[var(--soft)]">{t("Try “I’ll exercise four days a week and run a 5K by March.”")}</p>
        {photo.isPending && <p className="font-bold" role="status">{t("Reading your handwriting. This can take half a minute.")}</p>}
        <p role="alert" className="font-bold empty:hidden">{!busy && problem}</p>
      </Panel>
      {!photo.isPending && <Mic onClip={async (clip) => void (await spoken.mutateAsync(clip).catch(() => null))} />}
      <div className="flex w-full flex-wrap justify-center gap-x-6 gap-y-5">
        <label className={`stone-key focus-within:outline-3 focus-within:outline-offset-4 ${busy ? "opacity-60" : ""}`}>
          <Icon name="camera" className="size-5" /> {t("Photograph my list")}
          <input
            type="file"
            accept="image/jpeg,image/png"
            disabled={busy}
            className="sr-only"
            onChange={(event) => {
              const file = event.target.files?.[0];
              event.target.value = "";
              if (file) photo.mutate(file);
            }}
          />
        </label>
        <button type="button" disabled={busy} onClick={() => setChosen(BLANK)} className="stone-key disabled:opacity-60">
          <Icon name="pen" className="size-5" /> {t("Write it")}
        </button>
      </div>
      <p className="max-w-md text-center text-sm leading-snug text-[var(--soft)]">{t("Your picture is sent to Sarvam to be read. LEVELUP never saves it.")}</p>
      {data.promise && <button type="button" onClick={onDone} className="min-h-11 font-bold underline underline-offset-4">{t("Keep my current promise")}</button>}
    </div>
  );
}

function Confirm({ data, idea, steps, onBack, onDone }: { data: Dashboard; idea: Idea; steps: Ideas["steps"]; onBack: () => void; onDone: () => void }) {
  const queries = useQueryClient();
  const [words, setWords] = useState(idea.words);
  const [by, setBy] = useState(idea.by ?? "");
  const [training, setTraining] = useState(idea.days_per_week ? SPREAD[idea.days_per_week] : data.player.training_days);
  const save = useMutation({
    mutationFn: makePromise,
    onSuccess: (fresh) => {
      queries.setQueryData(["dashboard"], fresh);
      onDone();
    },
  });
  const ready = words.trim().length >= 3 && training.length >= 2;
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        if (ready) save.mutate({ words: words.trim(), by: by || null, training_days: training });
      }}
      className="grid gap-7"
    >
      <Panel>
        <label className="grid gap-2 text-lg font-bold">
          {t("I promise {name}", { name: data.mentor.name })}
          <textarea value={words} onChange={(event) => setWords(event.target.value.replace(/\n/g, " "))} maxLength={LONGEST_PROMISE} rows={3} autoFocus={!idea.words} placeholder={t("I will exercise four days a week")} className="field resize-none py-3 leading-snug" />
        </label>
        <label className="grid gap-2 text-lg font-bold">
          {t("By when, if there’s a date")}
          <input type="date" value={by} onChange={(event) => setBy(event.target.value)} className="field" />
        </label>
      </Panel>
      <TrainingDays value={training} onChange={setTraining} />
      <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{save.error?.message}</p>
      <div className="mx-1 mb-2 flex flex-wrap gap-x-6 gap-y-5">
        <button disabled={!ready || save.isPending} className="gold-key grow disabled:opacity-60">{save.isPending ? t("Checking it") : t("I promise")}</button>
        <button type="button" onClick={onBack} className="stone-key">{t("Start again")}</button>
      </div>
      <SarvamSteps steps={steps} />
    </form>
  );
}
