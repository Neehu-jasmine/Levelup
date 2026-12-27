"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { type FormEvent, type ReactNode, useState } from "react";
import { changePreferences, type Dashboard, forgetTalks, type Preferences, saveLogin, signOut } from "@/lib/api";
import { LANGUAGES } from "@/lib/languages";
import { GOALS, LEVELS, MINUTES, ROASTS } from "@/lib/options";
import { ChangeAvatar } from "./Avatar";
import { Choices, Limits, TrainingDays } from "./Choices";
import { LeaveGame } from "./LeaveGame";
import { LoginFields } from "./LoginFields";
import { MotivationPicker } from "./Motivation";
import { ReminderSettings } from "./Reminders";
import { forgetThisDevice } from "@/lib/reminders";
import { t } from "@/lib/text";

const KEYS = ["language", "roast_level", "goal", "dream", "fitness_level", "session_minutes", "training_days", "limits"] as const;
const preferencesOf = (player: Dashboard["player"]) => Object.fromEntries(KEYS.map((key) => [key, player[key]])) as Preferences;

export function Settings({ data }: { data: Dashboard }) {
  const { player } = data;
  const queries = useQueryClient();
  const [draft, setDraft] = useState(() => preferencesOf(player));
  const set = <K extends keyof Preferences>(key: K) => (value: Preferences[K]) => setDraft((now) => ({ ...now, [key]: value }));
  const save = useMutation({
    mutationFn: changePreferences,
    onSuccess: (fresh) => {
      queries.setQueryData(["dashboard"], fresh);
      setDraft(preferencesOf(fresh.player));
    },
  });
  const sorted = (preferences: Preferences) => JSON.stringify({ ...preferences, training_days: preferences.training_days.toSorted(), limits: preferences.limits.toSorted() });
  const changed = sorted(draft) !== sorted(preferencesOf(player));
  const tooFewDays = draft.training_days.length < 2;

  return (
    <div className="grid items-start gap-8 lg:grid-cols-[1.4fr_1fr]">
      <form
        onSubmit={(event) => {
          event.preventDefault();
          save.mutate(draft);
        }}
        className="grid gap-8"
      >
        <Choices legend={t("Roast level")} name="roast" options={player.age_band === "adult" ? ROASTS : ROASTS.slice(0, 3)} value={draft.roast_level} onChange={set("roast_level")} columns={2} />
        <Choices legend={t("Your language")} name="language" options={LANGUAGES} value={draft.language} onChange={set("language")} columns={3} />
        <Choices legend={t("Goal")} name="goal" options={GOALS} value={draft.goal} onChange={set("goal")} columns={2} />
        <label className="grid gap-2 text-lg font-bold">
          {t("What do you really want?")}
          <input value={draft.dream} onChange={(event) => set("dream")(event.target.value)} maxLength={80} autoComplete="off" className="field" />
        </label>
        <TrainingDays value={draft.training_days} onChange={set("training_days")} />
        <Choices legend={t("Time for each mission")} name="minutes" options={MINUTES} value={draft.session_minutes} onChange={set("session_minutes")} columns={4} />
        <Choices legend={t("How often do you exercise now?")} name="level" options={LEVELS} value={draft.fitness_level} onChange={set("fitness_level")} columns={3} />
        <Limits value={draft.limits} onChange={set("limits")} />
        <div className={changed ? "sticky bottom-30 z-10 justify-self-start" : "justify-self-start"}>
          <button disabled={!changed || tooFewDays || save.isPending} className={changed && !tooFewDays ? "gold-key mx-1" : "stone-key mx-1 opacity-80"}>
            {save.isPending ? t("Saving") : changed ? t("Save changes") : save.isSuccess ? t("Saved") : t("Nothing to save yet")}
          </button>
        </div>
        <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{tooFewDays ? t("Pick at least two training days.") : save.error?.message}</p>
        <p className="-mt-3 leading-relaxed text-[var(--soft)]">{t("If you’ve already started today’s mission, changes to it begin tomorrow. Your universe stays yours for the whole journey.")}</p>
      </form>

      <div className="grid gap-7">
        <MotivationPicker data={data} />
        <ReminderSettings name={data.mentor.name} />
        <Account data={data} />
        <Card title={t("What your mentor remembers")}>
          <p className="leading-snug">{t("Your mentor remembers excuses, promises and dares for 30 days. If you mention pain, illness or a hard time, those words are never saved. Your New Year promise and Dream Wall stay until you change them.")}</p>
          <Forget />
        </Card>
        <Card title={t("Your character")}>
          <div className="grid justify-items-start">
            <ChangeAvatar avatar={player.avatar} />
            <LeaveGame />
          </div>
        </Card>
      </div>
    </div>
  );
}

const Card = ({ title, children }: { title: string; children: ReactNode }) => (
  <section className="slate grid gap-4 p-6">
    <h2 className="font-pixel text-xl font-bold">{title}</h2>
    {children}
  </section>
);

function Forget() {
  const queries = useQueryClient();
  const forget = useMutation({ mutationFn: forgetTalks, onSuccess: () => queries.invalidateQueries({ queryKey: ["dashboard"] }) });
  return (
    <>
      <button type="button" disabled={forget.isPending || forget.isSuccess} onClick={() => forget.mutate()} className="stone-key mx-1 mb-2 justify-self-start">
        {forget.isSuccess ? t("Forgotten") : t("Forget it all, my promise and dreams too")}
      </button>
      <p role="alert" className="font-bold empty:hidden">{forget.error?.message}</p>
    </>
  );
}

function Account({ data }: { data: Dashboard }) {
  const { login, nickname } = data.player;
  const queries = useQueryClient();
  const router = useRouter();
  const save = useMutation({ mutationFn: saveLogin, onSuccess: (fresh) => queries.setQueryData(["dashboard"], fresh) });
  const leave = useMutation({
    mutationFn: () => forgetThisDevice().then(signOut),
    onSuccess: () => {
      queries.clear();
      router.push("/");
    },
  });
  if (login) {
    return (
      <Card title={t("Play on another device")}>
        <p className="leading-snug">{t("{nickname} is saved. Sign in anywhere as {login}.", { nickname, login })}</p>
        <button type="button" disabled={leave.isPending} onClick={() => leave.mutate()} className="stone-key mx-1 mb-2 justify-self-start">{t("Sign out here")}</button>
        <p role="alert" className="font-bold empty:hidden">{leave.error?.message}</p>
      </Card>
    );
  }
  return (
    <Card title={t("Play on another device")}>
      <p className="leading-snug">{t("Right now {nickname} lives only in this browser. Choose a login name and password to keep your character safe and play anywhere.", { nickname })}</p>
      <form
        onSubmit={(event: FormEvent<HTMLFormElement>) => {
          event.preventDefault();
          const form = new FormData(event.currentTarget);
          save.mutate({ name: String(form.get("name")), password: String(form.get("password")) });
        }}
        className="grid gap-5"
      >
        <LoginFields fresh />
        <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{save.error?.message}</p>
        <button disabled={save.isPending} className="gold-key gold-key-small mx-1 mb-2 justify-self-start">{t("Save my character")}</button>
      </form>
    </Card>
  );
}
