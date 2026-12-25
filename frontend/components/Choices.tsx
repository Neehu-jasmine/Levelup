"use client";

import type { ReactNode } from "react";
import { weekdays } from "@/lib/dates";
import type { Option } from "@/lib/options";
import { AREAS } from "@/lib/options";
import { numbered, t } from "@/lib/text";

export const Pill = ({ children }: { children: ReactNode }) => <label className="grid">{children}</label>;

export function Face({ children }: { children: ReactNode }) {
  return (
    <span className="chip pick grid min-h-13 content-center px-4 py-2 leading-tight font-bold peer-focus-visible:outline-3 peer-focus-visible:outline-offset-4">
      {children}
    </span>
  );
}

const COLUMNS = { 1: "", 2: "grid-cols-2", 3: "grid-cols-2 sm:grid-cols-3", 4: "grid-cols-2 sm:grid-cols-4" };

export function Choices<T extends string | number>({ legend, name, options, value, onChange, columns = 1 }: {
  legend: string;
  name: string;
  options: Option<T>[];
  value: T | null;
  onChange: (value: T) => void;
  columns?: 1 | 2 | 3 | 4;
}) {
  return (
    <fieldset>
      <legend className="mb-2 text-lg font-bold">{legend}</legend>
      <div className={`grid gap-3.5 ${COLUMNS[columns]}`}>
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
              {numbered(option.label)}
              {option.note && <span className="block text-sm font-normal">{t(option.note)}</span>}
            </Face>
          </Pill>
        ))}
      </div>
    </fieldset>
  );
}

/** Any number of small answers that can be on or off. */
export function Ticks<T extends string | number>({ options, value, onChange, className }: {
  options: { value: T; label: string }[];
  value: T[];
  onChange: (value: T[]) => void;
  className: string;
}) {
  return (
    <div className={className}>
      {options.map((option) => (
        <Pill key={option.value}>
          <input
            type="checkbox"
            className="peer sr-only"
            checked={value.includes(option.value)}
            onChange={(event) => onChange(event.target.checked ? [...value, option.value] : value.filter((x) => x !== option.value))}
          />
          <Face>{t(option.label)}</Face>
        </Pill>
      ))}
    </div>
  );
}

export function TrainingDays({ value, onChange }: { value: number[]; onChange: (days: number[]) => void }) {
  return (
    <fieldset>
      <legend className="mb-2 text-lg font-bold">{t("Which days will you train?")}</legend>
      <Ticks className="flex flex-wrap gap-3.5" options={weekdays().map((label, day) => ({ value: day, label }))} value={value} onChange={onChange} />
      <p className="mt-3 text-[var(--soft)]">{t("Pick at least two. Your rival can’t score on your days off.")}</p>
    </fieldset>
  );
}

/** Sore places, and the quiet option, which the server keeps in the same list. */
export function Limits({ value, onChange }: { value: string[]; onChange: (limits: string[]) => void }) {
  return (
    <>
      <fieldset>
        <legend className="mb-3 text-lg leading-snug">
          {t("Tick anything sore or injured and we’ll leave out exercises that strain it. Leave this empty if nothing is.")}
        </legend>
        <Ticks className="flex flex-wrap gap-3.5" options={AREAS} value={value} onChange={onChange} />
      </fieldset>
      <fieldset>
        <legend className="mb-3 text-lg leading-snug">{t("Neighbours below, or somebody asleep?")}</legend>
        <Ticks className="flex flex-wrap gap-3.5" options={[{ value: "jump", label: "Keep it quiet: no jumping" }]} value={value} onChange={onChange} />
      </fieldset>
    </>
  );
}
