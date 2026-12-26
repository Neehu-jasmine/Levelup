"use client";

import { useEffect, useState } from "react";
import type { Dashboard } from "@/lib/api";
import { clearReminders, type Reminders, useReminders } from "@/lib/reminders";
import { locale, t } from "@/lib/text";
import { Portrait } from "./Portrait";

const NOT_NOW = "levelup-reminders-later";
const HOURS = Array.from({ length: 15 }, (_, n) => n + 6);
const STAGES = [
  { label: "The call", note: "Your mission is ready." },
  { label: "The nagging", note: "Louder, because you didn’t move." },
  { label: "Last call", note: "Midnight is close, and so is your rival’s point." },
];

/** Such as “6:00 pm”, in the player's language. */
const clock = (time: string) => {
  const [hours, minutes] = time.split(":").map(Number);
  return new Date(2000, 0, 1, hours, minutes).toLocaleTimeString(locale(), { hour: "numeric", minute: "2-digit", hour12: true });
};

/** On the home screen, under the score the reminders are about. Gone once it is answered. */
export function ReminderStrip({ data }: { data: Dashboard }) {
  const { data: plan, able, here, turnOn } = useReminders();
  const [later, setLater] = useState(true);
  const over = data.score.won_today || data.score.resting_today;
  useEffect(() => setLater(localStorage.getItem(NOT_NOW) !== null), []);
  useEffect(() => void (over && clearReminders()), [over]);
  if (turnOn.isSuccess && here && plan) {
    return <p role="status" className="slate p-5 leading-snug font-bold">{t("Reminders are on. The first one comes at {time} on your training days.", { time: clock(plan.times[0]) })}</p>;
  }
  if (!plan || able !== "yes" || here || later) return null;
  return (
    <section aria-labelledby="reminders" className="slate grid gap-4 p-5">
      <div className="flex items-center gap-4">
        <Portrait slug={data.player.universe} className="size-14 shrink-0" />
        <div className="grid gap-1">
          <h2 id="reminders" className="font-pixel text-xl leading-tight font-bold">{t("Let {name} chase you", { name: data.mentor.name })}</h2>
          <p className="leading-snug">{t("Notifications on this device that don’t give up until you train.")}</p>
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-5 pb-1">
        <button type="button" disabled={turnOn.isPending} onClick={() => turnOn.mutate(plan.hour)} className="gold-key gold-key-small mx-1">{t("Remind me")}</button>
        <button type="button" onClick={() => { localStorage.setItem(NOT_NOW, "1"); setLater(true); }} className="min-h-11 font-bold underline underline-offset-4">{t("Not now")}</button>
      </div>
      <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{turnOn.error?.message}</p>
    </section>
  );
}

/** In Settings: on or off, the time, and what a day of reminders looks like. */
export function ReminderSettings({ name }: { name: string }) {
  const { data: plan, able, here, turnOn, turnOff, setHour, test } = useReminders();
  if (!plan || !able) return null;
  const problem = turnOn.error ?? turnOff.error ?? setHour.error ?? test.error;
  return (
    <section aria-labelledby="reminder-settings" className="slate grid gap-4 p-6">
      <h2 id="reminder-settings" className="font-pixel text-xl font-bold">{t("Reminders")}</h2>
      <p className="leading-snug">{t("{name} sends notifications on your training days until you train. Never on days off, never on rest days, and never after 9 at night. After 7 missed days they stop until you open the game again.", { name })}</p>
      {here ? (
        <>
          <label className="grid gap-2 font-bold">
            {t("First reminder")}
            <select value={plan.hour} disabled={setHour.isPending} onChange={(event) => setHour.mutate(Number(event.target.value))} className="field">
              {HOURS.map((hour) => <option key={hour} value={hour}>{clock(`${hour}:00`)}</option>)}
            </select>
          </label>
          <Day times={plan.times} />
          <div className="flex flex-wrap gap-4 pb-2">
            <button type="button" disabled={test.isPending} onClick={() => test.mutate()} className="stone-key mx-1">{test.isSuccess ? t("Sent. Send another") : t("Send me one now")}</button>
            <button type="button" disabled={turnOff.isPending} onClick={() => turnOff.mutate()} className="min-h-11 font-bold underline underline-offset-4">{t("Turn reminders off")}</button>
          </div>
        </>
      ) : able === "yes" ? (
        <button type="button" disabled={turnOn.isPending} onClick={() => turnOn.mutate(plan.hour)} className="gold-key gold-key-small mx-1 mb-2 justify-self-start">{t("Turn on for this device")}</button>
      ) : (
        <p className="leading-snug font-bold">
          {able === "blocked"
            ? t("Notifications are blocked for this site. Allow them in your browser’s site settings, then come back.")
            : able === "needs_install"
              ? t("On an iPhone, tap Share, then Add to Home Screen, and open LEVELUP from there. Then you can turn reminders on.")
              : t("This browser can’t get reminders.")}
        </p>
      )}
      <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{problem?.message}</p>
    </section>
  );
}

/** Late starters get two reminders instead of three, so the last one is always the last call. */
function Day({ times }: { times: Reminders["times"] }) {
  const stages = times.length === STAGES.length ? STAGES : [STAGES[0], STAGES[2]];
  return (
    <ol className="grid gap-2.5">
      {stages.map(({ label, note }, n) => (
        <li key={label} className="grid grid-cols-[5.500rem_1fr] gap-3 leading-snug">
          <span className="font-pixel font-semibold tabular-nums">{clock(times[n])}</span>
          <span><b className="block">{t(label)}</b>{t(note)}</span>
        </li>
      ))}
    </ol>
  );
}
