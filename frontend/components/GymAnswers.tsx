"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useEffect, useRef, useState } from "react";
import type { Dashboard } from "@/lib/api";
import { type Answers, type Kit, MUSCLES, type Profile, saveAnswers } from "@/lib/gym";
import type { Option } from "@/lib/options";
import { t } from "@/lib/text";
import { Choices, Limits, Ticks, TrainingDays } from "./Choices";

const FOCUSES: Option<Profile["focus"]>[] = [
  { value: "muscle", label: "Build muscle" },
  { value: "strength", label: "Get stronger" },
  { value: "fat_loss", label: "Lose fat", note: "Steady training, never a crash plan" },
  { value: "endurance", label: "Build endurance" },
  { value: "general", label: "Stay fit" },
];
const LIFTED: Option<Profile["lifted"]>[] = [
  { value: "never", label: "Never, or long ago", note: "Simple moves and light first weights" },
  { value: "some", label: "For a few months" },
  { value: "years", label: "For a year or more" },
];
const PLACES: Option<Profile["place"]>[] = [
  { value: "gym", label: "At a gym" },
  { value: "home", label: "At home" },
];
const KITS: Option<Kit>[] = [
  { value: "dumbbells", label: "Dumbbells" },
  { value: "bands", label: "Resistance bands" },
  { value: "bench", label: "A bench" },
  { value: "bar", label: "Pull-up bar" },
  { value: "barbell", label: "Barbell" },
];
const SPLITS: Option<Profile["split"]>[] = [
  { value: "auto", label: "Choose for me", note: "From your days and experience" },
  { value: "full_body", label: "Full body" },
  { value: "upper_lower", label: "Upper and lower body" },
  { value: "push_pull_legs", label: "Push, pull, legs" },
];
const LENGTHS: Option<number>[] = [30, 45, 60, 75].map((n) => ({ value: n, label: `${n} min` }));
const LAST = 3;

/** The fitness interview: four short pages, and a plan at the end. */
export function GymAnswers({ data, profile, onDone }: { data: Dashboard; profile: Profile | null; onDone: () => void }) {
  const { player, mentor } = data;
  const teen = player.age_band === "teen";
  const queries = useQueryClient();
  const [step, setStep] = useState(0);
  const [problem, setProblem] = useState("");
  const [age, setAge] = useState(profile ? String(profile.age) : "");
  const [weight, setWeight] = useState(profile?.weight_kg ? String(profile.weight_kg) : "");
  const [draft, setDraft] = useState<Answers>(() => ({
    focus: "general", lifted: "never", place: "gym", equipment: [], targets: [], split: "auto", minutes: 45,
    ...profile, age: 0, weight_kg: null, training_days: player.training_days, limits: player.limits,
  }));
  const set = <K extends keyof Answers>(key: K) => (value: Answers[K]) => setDraft((now) => ({ ...now, [key]: value }));
  const save = useMutation({
    mutationFn: saveAnswers,
    onSuccess: (gym) => {
      queries.setQueryData(["gym"], gym);
      void queries.invalidateQueries({ queryKey: ["dashboard"] });
      onDone();
    },
  });

  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    heading.current?.focus();
    window.scrollTo(0, 0);
  }, [step]);

  function next(event: FormEvent) {
    event.preventDefault();
    const years = Number(age);
    const kilos = weight.trim() ? Number(weight.replace(",", ".")) : null;
    if (step === 1 && (!Number.isInteger(years) || years < (teen ? 13 : 18) || years > (teen ? 17 : 100))) {
      return setProblem(teen ? t("Your character is set to 13 to 17, so your age has to be in that range.") : t("Your character is set to 18 or over, so your age has to be 18 to 100."));
    }
    if (step === 1 && kilos !== null && !(kilos >= 25 && kilos <= 300)) return setProblem(t("Write your weight in kilograms, or leave it empty."));
    if (step === 2 && draft.training_days.length < 2) return setProblem(t("Pick at least two training days."));
    setProblem("");
    if (step < LAST) return setStep(step + 1);
    save.mutate({ ...draft, age: years, weight_kg: kilos });
  }

  const titles = [t("What are you building?"), t("Where do you start from?"), t("How does your week look?"), t("Anything to go easy on?")];
  return (
    <form onSubmit={next} className="mx-auto grid max-w-2xl gap-7">
      <div className="grid gap-2">
        <p className="text-[var(--soft)]">{t("Question {step} of {last}", { step: step + 1, last: LAST + 1 })}</p>
        <h1 ref={heading} tabIndex={-1} className="font-pixel text-3xl leading-tight font-bold outline-none lg:text-4xl">{titles[step]}</h1>
        {step === 0 && !profile && <p className="text-lg leading-snug">{t("Answer four short pages and you get a gym plan of your own. {name} will notice every set you leave out.", { name: mentor.name })}</p>}
      </div>
      {step === 0 && (
        <>
          <Choices legend={t("Your main goal")} name="focus" options={teen ? FOCUSES.filter(({ value }) => value !== "fat_loss") : FOCUSES} value={draft.focus} onChange={set("focus")} columns={2} />
          <fieldset>
            <legend className="mb-2 text-lg font-bold">{t("Muscles you want more of (optional)")}</legend>
            <Ticks className="flex flex-wrap gap-3.5" options={MUSCLES} value={draft.targets} onChange={set("targets")} />
          </fieldset>
        </>
      )}
      {step === 1 && (
        <>
          <div className="grid gap-5 sm:grid-cols-2">
            <label className="grid content-start gap-2 text-lg font-bold">
              {t("Your age")}
              <input value={age} onChange={(event) => setAge(event.target.value)} inputMode="numeric" maxLength={3} autoComplete="off" className="field" />
            </label>
            <label className="grid content-start gap-2 text-lg font-bold">
              {t("Your weight in kg (optional)")}
              <input value={weight} onChange={(event) => setWeight(event.target.value)} inputMode="decimal" maxLength={5} autoComplete="off" aria-describedby="weight-note" className="field" />
            </label>
          </div>
          <p id="weight-note" className="-mt-3 leading-snug text-[var(--soft)]">{t("Your weight is used only to estimate calories. Your mentor never sees it and never jokes about it.")}</p>
          <Choices legend={t("Have you trained with weights?")} name="lifted" options={LIFTED} value={draft.lifted} onChange={set("lifted")} />
          <Choices legend={t("Where will you train?")} name="place" options={PLACES} value={draft.place} onChange={set("place")} columns={2} />
          {draft.place === "home" && (
            <fieldset>
              <legend className="mb-2 text-lg font-bold">{t("What do you have at home?")}</legend>
              <Ticks className="flex flex-wrap gap-3.5" options={KITS} value={draft.equipment} onChange={set("equipment")} />
              <p className="mt-3 text-[var(--soft)]">{t("Nothing at all is fine. The floor is free.")}</p>
            </fieldset>
          )}
        </>
      )}
      {step === 2 && (
        <>
          <TrainingDays value={draft.training_days} onChange={set("training_days")} />
          <Choices legend={t("Time for each workout")} name="length" options={LENGTHS} value={draft.minutes} onChange={set("minutes")} columns={4} />
          <Choices legend={t("How to divide the week")} name="split" options={SPLITS} value={draft.split} onChange={set("split")} columns={2} />
          <p className="-mt-3 leading-snug text-[var(--soft)]">{t("You can change every day of the plan yourself afterwards.")}</p>
        </>
      )}
      {step === 3 && (
        <>
          <Limits value={draft.limits} onChange={set("limits")} />
          <p className="leading-relaxed text-[var(--soft)]">{t("What you tick is saved with your character, used only to choose exercises, and never joked about. You can change this or delete everything in Settings. If you have a medical condition, check with a doctor before you start.")}</p>
        </>
      )}
      <div className="grid gap-3">
        <p role="alert" className="min-h-6 font-bold text-[#ffb3a3]">{problem || save.error?.message}</p>
        <div className="flex gap-6 px-1 pb-4">
          {step > 0 && <button type="button" onClick={() => setStep(step - 1)} className="stone-key">{t("Go back")}</button>}
          <button disabled={save.isPending} className="gold-key grow">{step < LAST ? t("Next") : save.isPending ? t("Building your plan") : t("Build my plan")}</button>
        </div>
      </div>
    </form>
  );
}
