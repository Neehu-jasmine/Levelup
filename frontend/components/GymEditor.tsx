"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type RefObject, useRef, useState } from "react";
import { Figure } from "@/figure/Figure";
import type { Buddy } from "@/figure/sprite";
import { getOthers, type Lift, muscleName, type PlanDay, type PlannedGym, type Planned, savePlan, stationName } from "@/lib/gym";
import { t } from "@/lib/text";
import { target } from "./Gym";
import { Stepper } from "./Stepper";

const MOST_DAYS = 7;
const MOST_LIFTS = 12;

/** Every day of the plan, to change by hand. Nothing is saved until the end. */
export function GymEditor({ gym, buddy, onDone }: { gym: PlannedGym; buddy: Buddy; onDone: () => void }) {
  const queries = useQueryClient();
  const [days, setDays] = useState<PlanDay[]>(gym.plan);
  const [at, setAt] = useState(gym.next);
  /** The exercise that is being replaced. Empty when one is added. */
  const [replacing, setReplacing] = useState<string | null>(null);
  const picker = useRef<HTMLDialogElement>(null);
  const day = days[at];
  const change = (next: Partial<PlanDay>) => setDays(days.map((one, n) => (n === at ? { ...one, ...next } : one)));
  const save = useMutation({
    mutationFn: () => savePlan(days),
    onSuccess: (fresh) => {
      queries.setQueryData(["gym"], fresh);
      void queries.invalidateQueries({ queryKey: ["dashboard"] });
      onDone();
    },
  });
  const pick = (name: string) => {
    setReplacing(name);
    picker.current!.showModal();
  };
  const empty = days.some((one) => !one.exercises.length || !one.name.trim());

  function addDay() {
    const key = Array.from({ length: MOST_DAYS + 1 }, (_, n) => `mine-${n + 1}`).find((free) => days.every((one) => one.key !== free))!;
    setDays([...days, { key, name: t("Day {n}", { n: days.length + 1 }), exercises: [] }]);
    setAt(days.length);
  }
  function take({ name, sets, low, high, rest }: Lift) {
    const lift = { name, sets, low, high, rest };
    change({ exercises: replacing ? day.exercises.map((one) => (one.name === replacing ? lift : one)) : [...day.exercises, lift] });
    picker.current!.close();
  }

  return (
    <div className="mx-auto grid max-w-3xl gap-7">
      <h1 className="font-pixel text-3xl leading-tight font-bold sm:text-4xl">{t("Change the plan")}</h1>
      <div role="group" aria-label={t("Days of your plan")} className="flex flex-wrap gap-3">
        {days.map((one, n) => (
          <button key={one.key} type="button" aria-current={n === at ? "true" : undefined} onClick={() => setAt(n)} className="chip tab-chip min-h-11 px-3.5 pb-1 font-pixel font-semibold">{t(one.name)}</button>
        ))}
        {days.length < MOST_DAYS && <button type="button" onClick={addDay} className="chip min-h-11 px-3.5 pb-1 font-pixel font-semibold">+ {t("Add a day")}</button>}
      </div>
      <label className="grid gap-2 text-lg font-bold">
        {t("Name of this day")}
        <input value={t(day.name)} onChange={(event) => change({ name: event.target.value })} maxLength={24} autoComplete="off" className="field" />
      </label>
      <ol className="grid gap-5">
        {day.exercises.map((lift, n) => (
          <EditedLift
            key={lift.name}
            lift={lift}
            buddy={buddy}
            onChange={(next) => change({ exercises: day.exercises.map((one, i) => (i === n ? next : one)) })}
            onSwap={() => pick(lift.name)}
            onRemove={() => change({ exercises: day.exercises.filter((_, i) => i !== n) })}
          />
        ))}
      </ol>
      <div className="mx-1 flex flex-wrap gap-x-6 gap-y-6">
        {day.exercises.length < MOST_LIFTS && <button type="button" onClick={() => pick("")} className="stone-key">{t("Add an exercise")}</button>}
        {days.length > 1 && (
          <button
            type="button"
            onClick={() => {
              setDays(days.filter((_, n) => n !== at));
              setAt(Math.max(0, at - 1));
            }}
            className="stone-key"
          >
            {t("Delete this day")}
          </button>
        )}
      </div>
      <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{empty ? t("Every day needs a name and at least one exercise.") : save.error?.message}</p>
      <div className="mx-1 mb-3 flex gap-6">
        <button type="button" onClick={onDone} className="stone-key">{t("Cancel")}</button>
        <button type="button" disabled={empty || save.isPending} onClick={() => save.mutate()} className="gold-key grow disabled:opacity-60">{save.isPending ? t("Saving") : t("Save my plan")}</button>
      </div>
      <LiftPicker dialog={picker} insteadOf={replacing} taken={day.exercises.map(({ name }) => name)} buddy={buddy} onPick={take} />
    </div>
  );
}

function EditedLift({ lift, buddy, onChange, onSwap, onRemove }: { lift: Planned; buddy: Buddy; onChange: (lift: Planned) => void; onSwap: () => void; onRemove: () => void }) {
  return (
    <li className="slate grid gap-4 p-5">
      <div className="flex items-center gap-4">
        <span className="tile grid size-16 shrink-0 place-items-center overflow-hidden"><Figure buddy={buddy} exercise={lift.name} moving={false} className="size-[92%]" /></span>
        <h2 className="grow text-lg leading-tight font-bold">{t(lift.name)}</h2>
      </div>
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <Stepper label={t("Sets")} value={lift.sets} min={1} max={8} onChange={(sets) => onChange({ ...lift, sets })} />
        <Stepper label={t("From")} value={lift.low} min={1} max={lift.high} onChange={(low) => onChange({ ...lift, low })} />
        <Stepper label={t("To")} value={lift.high} min={lift.low} max={300} onChange={(high) => onChange({ ...lift, high })} />
        <Stepper label={t("Rest in seconds")} value={lift.rest} min={15} max={300} step={15} onChange={(rest) => onChange({ ...lift, rest })} />
      </div>
      <div className="flex gap-7">
        <button type="button" onClick={onSwap} className="min-h-11 font-bold underline underline-offset-4">{t("Swap")}</button>
        <button type="button" onClick={onRemove} className="min-h-11 font-bold underline underline-offset-4">{t("Remove")}</button>
      </div>
    </li>
  );
}

const MATCHES = { move: "Same movement", close: "Very close movement", muscle: "Same muscle" };

/** Only exercises that suit the player's equipment and spare their sore places. With `free`, only
 * fair swaps that nobody else is using now. */
export function LiftPicker({ dialog, insteadOf, taken, buddy, onPick, free = false }: { dialog: RefObject<HTMLDialogElement | null>; insteadOf: string | null; taken: string[]; buddy: Buddy; onPick: (lift: Lift) => void; free?: boolean }) {
  const { data: others, error } = useQuery({ queryKey: ["gym-others", insteadOf, free], queryFn: () => getOthers(insteadOf!, free), enabled: insteadOf !== null, staleTime: free ? 0 : undefined });
  const left = others?.filter(({ name }) => !taken.includes(name));
  return (
    <dialog ref={dialog} aria-labelledby="pick-lift" onClick={(event) => event.target === event.currentTarget && event.currentTarget.close()} className="slate m-auto max-h-[85dvh] w-[min(34rem,calc(100vw-1.5rem))] overflow-y-auto backdrop:bg-black/75">
      <div className="grid gap-4 p-5">
        <h2 id="pick-lift" className="font-pixel text-2xl leading-tight font-bold">{insteadOf ? t("Instead of {name}", { name: t(insteadOf) }) : t("Add an exercise")}</h2>
        {left?.length === 0 && <p className="text-lg leading-snug">{free ? t("Nothing that is free now is a fair swap. Do this one later.") : t("Nothing else suits your equipment and spares your sore places.")}</p>}
        <ul className="grid gap-3">
          {left?.map((lift) => (
            <li key={lift.name}>
              <button type="button" onClick={() => onPick(lift)} className="block w-full bg-[#0003] text-left hover:bg-[#fff2]"><LiftFacts lift={lift} buddy={buddy} note={lift.match ? t(MATCHES[lift.match]) : undefined} /></button>
            </li>
          ))}
        </ul>
        <p role="alert" className="font-bold empty:hidden">{error?.message}</p>
        <button type="button" onClick={() => dialog.current!.close()} className="stone-key mx-1 mb-2 justify-self-start">{t("Close")}</button>
      </div>
    </dialog>
  );
}

/** One exercise with everything needed to do it. */
export function LiftFacts({ lift, buddy, note }: { lift: Lift; buddy: Buddy; note?: string }) {
  return (
    <span className="flex items-start gap-4 p-3">
      <span className="tile grid size-16 shrink-0 place-items-center overflow-hidden"><Figure buddy={buddy} exercise={lift.name} moving={false} className="size-[92%]" /></span>
      <span className="grid gap-1">
        <span className="text-lg leading-tight font-bold">{t(lift.name)}</span>
        <span className="text-sm leading-tight text-[var(--soft)]">{[note, t(muscleName(lift.muscle)), ...lift.stations.map((one) => t(stationName(one)))].filter(Boolean).join(", ")}</span>
        <span className="leading-tight font-bold tabular-nums">{target(lift)}. {t("Rest {seconds} seconds between sets.", { seconds: lift.rest })}</span>
        <span className="leading-snug">{t(lift.how)}</span>
      </span>
    </span>
  );
}
