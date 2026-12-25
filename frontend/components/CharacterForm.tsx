"use client";

import { type FormEvent, useEffect, useRef, useState } from "react";
import type { NewPlayer } from "@/lib/api";
import type { AvatarSlug } from "@/lib/avatar";
import { LANGUAGES, type Language } from "@/lib/languages";
import { AGES, GOALS, LEVELS, MINUTES, ROASTS } from "@/lib/options";
import type { WorldCard } from "@/lib/worlds";
import { AvatarChoice } from "./Avatar";
import { Choices, Limits, TrainingDays } from "./Choices";

const LAST = 3;

export function CharacterForm({ world, avatar, onAvatar, onBack, onCreate }: {
  world: WorldCard;
  avatar: AvatarSlug;
  onAvatar: (avatar: AvatarSlug) => void;
  onBack: () => void;
  onCreate: (answers: Omit<NewPlayer, "universe">) => Promise<void>;
}) {
  const [step, setStep] = useState(0);
  const [nickname, setNickname] = useState("");
  const [language, setLanguage] = useState<Language>("english");
  // The front page passes on the language somebody tried there.
  useEffect(() => {
    const tried = new URLSearchParams(window.location.search).get("language");
    if (LANGUAGES.some((option) => option.value === tried)) setLanguage(tried as Language);
  }, []);
  const [age, setAge] = useState<string | null>(null);
  const [roast, setRoast] = useState(3);
  const [goal, setGoal] = useState("habit");
  const [dream, setDream] = useState("");
  const [level, setLevel] = useState("beginner");
  const [minutes, setMinutes] = useState(10);
  const [days, setDays] = useState<number[]>([0, 1, 2, 3, 4, 5, 6]);
  const [limits, setLimits] = useState<string[]>([]);
  const [problem, setProblem] = useState("");
  const [sending, setSending] = useState(false);

  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => heading.current?.focus(), [step]);

  function back() {
    setProblem("");
    if (step === 0) onBack();
    else setStep(step - 1);
  }

  async function next(event: FormEvent) {
    event.preventDefault();
    if (step === 0 && !nickname.trim()) return setProblem("Your mentor needs something to call you.");
    if (step === 1 && !age) return setProblem("Choose your age group to continue.");
    if (step === 2 && days.length < 2) return setProblem("Pick at least two training days.");
    setProblem("");
    if (step < LAST) return setStep(step + 1);

    setSending(true);
    try {
      await onCreate({
        avatar,
        nickname: nickname.trim(),
        language,
        roast_level: roast,
        goal,
        dream: dream.trim(),
        fitness_level: level,
        session_minutes: minutes,
        age_band: age!,
        training_days: days,
        limits,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      });
    } catch (error) {
      setProblem((error as Error).message);
      setSending(false);
    }
  }

  const titles = [
    `${world.mentor} wants to know who you are`,
    "How hard should the roasts hit?",
    "What are you training for?",
    "Anything to go easy on?",
  ];

  return (
    <form onSubmit={next} className="mx-auto flex w-full max-w-2xl flex-col gap-7 p-5 md:justify-center md:p-10">
      <div className="grid gap-2">
        <p className="text-[var(--soft)]">Question {step + 1} of {LAST + 1}</p>
        <h1 ref={heading} tabIndex={-1} className="font-pixel text-3xl leading-tight font-bold outline-none lg:text-4xl">
          {titles[step]}
        </h1>
      </div>

      {step === 0 && (
        <>
          <AvatarChoice value={avatar} onChange={onAvatar} />
          <label className="grid gap-2 text-lg font-bold">
            Nickname
            <input
              value={nickname}
              onChange={(event) => setNickname(event.target.value)}
              maxLength={20}
              autoComplete="nickname"
              className="field"
            />
          </label>
          <Choices legend="Your mentor speaks" name="language" options={LANGUAGES} value={language} onChange={setLanguage} columns={3} />
        </>
      )}
      {step === 1 && (
        <>
          <Choices
            legend="Your age"
            name="age"
            options={AGES}
            value={age}
            columns={2}
            onChange={(value) => {
              setAge(value);
              setRoast(value === "adult" ? 4 : 2);
            }}
          />
          <Choices
            legend="Roast level"
            name="roast"
            options={age === "adult" ? ROASTS : ROASTS.slice(0, 3)}
            value={roast}
            onChange={setRoast}
          />
        </>
      )}
      {step === 2 && (
        <>
          <Choices legend="Goal" name="goal" options={GOALS} value={goal} onChange={setGoal} columns={2} />
          <label className="grid gap-2 text-lg font-bold">
            What do you really want? (optional)
            <input
              value={dream}
              onChange={(event) => setDream(event.target.value)}
              maxLength={80}
              autoComplete="off"
              placeholder="Run a 10K in March"
              aria-describedby="dream-note"
              className="field"
            />
            <span id="dream-note" className="text-base font-normal text-[var(--soft)]">
              Your mentor will throw this back at you when you skip.
            </span>
          </label>
          <Choices legend="How often do you exercise now?" name="level" options={LEVELS} value={level} onChange={setLevel} />
          <Choices legend="Time for each mission" name="minutes" options={MINUTES} value={minutes} onChange={setMinutes} columns={4} />
          <TrainingDays value={days} onChange={setDays} />
        </>
      )}
      {step === 3 && (
        <>
          <Limits value={limits} onChange={setLimits} />
          <p className="leading-relaxed text-[var(--soft)]">
            What you tick is saved with your character, used only to choose exercises, and never
            joked about. You can change this or delete everything in Settings. If you have a medical
            condition, check with a doctor before you start.
          </p>
        </>
      )}

      <div className="grid gap-3">
        <p role="alert" className="min-h-6 font-bold text-[#ffb3a3]">{problem}</p>
        <div className="flex gap-6 px-1 pb-4">
          <button type="button" onClick={back} className="stone-key">
            Back
          </button>
          <button disabled={sending} className="gold-key grow">
            {step < LAST ? "Next" : sending ? "Creating your character" : world.enter}
          </button>
        </div>
      </div>
    </form>
  );
}

