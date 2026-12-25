"use client";

import { type FormEvent, type ReactNode, useEffect, useRef, useState } from "react";
import type { Language, NewPlayer } from "@/lib/api";
import type { WorldCard } from "@/lib/worlds";

type Option<T> = { value: T; label: string; note?: string };

const LANGUAGES: Option<Language>[] = [
  { value: "english", label: "English" },
  { value: "hindi", label: "हिन्दी", note: "Hindi" },
  { value: "telugu", label: "తెలుగు", note: "Telugu" },
  { value: "hinglish", label: "Hinglish", note: "Hindi + English" },
];
const AGES: Option<string>[] = [
  { value: "teen", label: "13 to 17", note: "Gentler roasts" },
  { value: "adult", label: "18 or over" },
];
const ROASTS: Option<number>[] = [
  { value: 1, label: "Friendly Teasing", note: "A smile and a nudge" },
  { value: 2, label: "Savage Best Friend", note: "Knows exactly what you’re doing" },
  { value: 3, label: "Ruthless Rival", note: "Enjoys your slump a little too much" },
  { value: 4, label: "Final Boss", note: "Zero mercy. Will call you lazy to your face. 18 and over" },
];
const GOALS: Option<string>[] = [
  { value: "habit", label: "Just get moving" },
  { value: "strength", label: "Get stronger" },
  { value: "stamina", label: "Last longer" },
  { value: "flexibility", label: "Loosen up" },
];
const LEVELS: Option<string>[] = [
  { value: "beginner", label: "New to this" },
  { value: "regular", label: "Once or twice a week" },
  { value: "advanced", label: "Most days" },
];
const MINUTES: Option<number>[] = [10, 15, 20, 30].map((n) => ({ value: n, label: `${n} min` }));
const AREAS: Option<string>[] = [
  { value: "knee", label: "Knees" },
  { value: "ankle", label: "Ankles" },
  { value: "back", label: "Back" },
  { value: "shoulder", label: "Shoulders" },
  { value: "wrist", label: "Wrists" },
];
const LAST = 3;

export function CharacterForm({ world, onBack, onCreate }: {
  world: WorldCard;
  onBack: () => void;
  onCreate: (answers: Omit<NewPlayer, "universe">) => Promise<void>;
}) {
  const [step, setStep] = useState(0);
  const [nickname, setNickname] = useState("");
  const [language, setLanguage] = useState<Language>("english");
  const [age, setAge] = useState<string | null>(null);
  const [roast, setRoast] = useState(3);
  const [goal, setGoal] = useState("habit");
  const [dream, setDream] = useState("");
  const [level, setLevel] = useState("beginner");
  const [minutes, setMinutes] = useState(10);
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
    setProblem("");
    if (step < LAST) return setStep(step + 1);

    setSending(true);
    try {
      await onCreate({
        nickname: nickname.trim(),
        language,
        roast_level: roast,
        goal,
        dream: dream.trim(),
        fitness_level: level,
        session_minutes: minutes,
        age_band: age!,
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
    <form onSubmit={next} className="mx-auto flex w-full max-w-xl flex-col gap-7 p-5 md:justify-center md:p-10">
      <div className="grid gap-2">
        <p className="text-ink-soft">Question {step + 1} of {LAST + 1}</p>
        <h1 ref={heading} tabIndex={-1} className="text-3xl font-extrabold outline-none [font-stretch:110%]">
          {titles[step]}
        </h1>
      </div>

      {step === 0 && (
        <>
          <label className="grid gap-2 text-lg font-bold">
            Nickname
            <input
              value={nickname}
              onChange={(event) => setNickname(event.target.value)}
              maxLength={20}
              autoComplete="nickname"
              className="min-h-12 rounded-md border-2 border-ink bg-white px-3 text-lg font-normal"
            />
          </label>
          <Choices legend="Your mentor speaks" name="language" options={LANGUAGES} value={language} onChange={setLanguage} columns={2} />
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
              className="min-h-12 rounded-md border-2 border-ink bg-white px-3 text-lg font-normal placeholder:text-ink-soft"
            />
            <span id="dream-note" className="text-base font-normal text-ink-soft">
              Your mentor will throw this back at you when you skip.
            </span>
          </label>
          <Choices legend="How often do you exercise now?" name="level" options={LEVELS} value={level} onChange={setLevel} />
          <Choices legend="Time for each mission" name="minutes" options={MINUTES} value={minutes} onChange={setMinutes} columns={4} />
        </>
      )}
      {step === 3 && (
        <>
          <fieldset className="grid gap-3">
            <legend className="mb-3 text-lg leading-snug">
              Tick anything sore or injured and we’ll leave out exercises that strain it. Leave this
              empty if nothing is.
            </legend>
            <div className="flex flex-wrap gap-2">
              {AREAS.map((area) => (
                <Pill key={area.value}>
                  <input
                    type="checkbox"
                    className="peer sr-only"
                    checked={limits.includes(area.value)}
                    onChange={(event) =>
                      setLimits(event.target.checked ? [...limits, area.value] : limits.filter((x) => x !== area.value))
                    }
                  />
                  <Face>{area.label}</Face>
                </Pill>
              ))}
            </div>
          </fieldset>
          <p className="leading-relaxed text-ink-soft">
            What you tick is saved with your character, used only to choose exercises, and never
            joked about. You can delete everything from your dashboard. If you have a medical
            condition, check with a doctor before you start.
          </p>
        </>
      )}

      <div className="grid gap-3">
        <p role="alert" className="min-h-6 font-bold text-verdict">{problem}</p>
        <div className="flex gap-3">
          <button type="button" onClick={back} className="min-h-12 rounded-md border-2 border-ink px-5 font-bold hover:bg-white">
            Back
          </button>
          <button disabled={sending} className="min-h-12 grow rounded-md bg-ink px-5 text-lg font-bold text-white hover:bg-verdict disabled:bg-ink-soft">
            {step < LAST ? "Next" : sending ? "Creating your character" : world.enter}
          </button>
        </div>
      </div>
    </form>
  );
}

const Pill = ({ children }: { children: ReactNode }) => <label className="grid">{children}</label>;

function Face({ children }: { children: ReactNode }) {
  return (
    <span className="grid min-h-12 content-center rounded-md border-2 border-ink/25 bg-white px-4 py-2 leading-tight font-bold peer-checked:border-ink peer-checked:bg-ink peer-checked:text-white peer-focus-visible:outline-3 peer-focus-visible:outline-offset-2 hover:border-ink">
      {children}
    </span>
  );
}

const COLUMNS = { 1: "", 2: "grid-cols-2", 4: "grid-cols-4" };

function Choices<T extends string | number>({ legend, name, options, value, onChange, columns = 1 }: {
  legend: string;
  name: string;
  options: Option<T>[];
  value: T | null;
  onChange: (value: T) => void;
  columns?: 1 | 2 | 4;
}) {
  return (
    <fieldset>
      <legend className="mb-2 text-lg font-bold">{legend}</legend>
      <div className={`grid gap-2 ${COLUMNS[columns]}`}>
        {options.map((option) => (
          <Pill key={option.value}>
            <input
              type="radio"
              name={name}
              className="peer sr-only"
              checked={option.value === value}
              onChange={() => onChange(option.value)}
            />
            <Face>
              {option.label}
              {option.note && <span className="block text-sm font-normal">{option.note}</span>}
            </Face>
          </Pill>
        ))}
      </div>
    </fieldset>
  );
}
