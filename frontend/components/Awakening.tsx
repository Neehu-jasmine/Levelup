"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { Dashboard } from "@/lib/api";
import { longDay } from "@/lib/dates";
import { getWelcome, welcomeSeen } from "@/lib/recovery";
import { plural, t } from "@/lib/text";
import { AvatarFigure } from "./Avatar";
import { Icon } from "./Icon";
import { Shell, type Tab } from "./Shell";

/** The second awakening: what is still theirs, and three small days that lead back in. Opens once. */
export function Awakening({ data, onTab }: { data: Dashboard; onTab: (tab: Tab) => void }) {
  const queries = useQueryClient();
  const { player, progress, comeback } = data;
  const { data: story } = useQuery({ queryKey: ["comeback"], queryFn: getWelcome });
  const enter = useMutation({
    mutationFn: (_: Tab) => welcomeSeen(),
    onSuccess: (fresh, tab) => {
      queries.setQueryData(["dashboard"], fresh);
      onTab(tab);
    },
  });
  const kept = story && [
    [progress.xp, "XP"],
    [story.missions, plural(story.missions, "mission finished", "missions finished")],
    [story.workouts, plural(story.workouts, "gym workout", "gym workouts")],
    [story.records, plural(story.records, "personal record", "personal records")],
    [story.badges, plural(story.badges, "trophy", "trophies")],
    [story.minutes, plural(story.minutes, "minute trained", "minutes trained")],
  ].filter(([n]) => Number(n) > 0);
  const stage = (
    <>
      <span aria-hidden className="dawn absolute inset-0" />
      <AvatarFigure avatar={player.avatar} tier={progress.tier} gear={progress.gear} />
      <span className="absolute inset-x-0 top-0 grid justify-items-start p-4 lg:p-8"><span className="plate plate-gold font-pixel font-semibold">{comeback!.title}</span></span>
    </>
  );
  return (
    <Shell data={data} tab="home" onTab={onTab} stage={stage} bar={false}>
      <div className="relative z-10 -mt-6 grid gap-7 lg:mt-0">
        <section className="slate grid gap-4 p-6">
          <h1 className="font-pixel text-4xl leading-tight font-bold">{t("Your journey isn’t over.")}</h1>
          <p className="text-lg leading-snug">{comeback!.after_rest ? t("Good to see you, {name}. You rested when you needed to, and that was the right call. Let’s start gently.", { name: player.nickname }) : t("Good to see you, {name}. Every player needs a comeback arc. Let’s begin with one small mission.", { name: player.nickname })}</p>
          <button type="button" disabled={enter.isPending} onClick={() => enter.mutate("train")} className="gold-key mx-1 mt-1"><Icon name="play" /> {story ? t("Start with {n} minutes", { n: story.plan[0] }) : t("Start small")}</button>
          <button type="button" disabled={enter.isPending} onClick={() => enter.mutate("home")} className="min-h-11 justify-self-start font-bold underline underline-offset-4">{t("Look around first")}</button>
          <p role="alert" className="font-bold empty:hidden">{enter.error?.message}</p>
        </section>
        {story && (
          <>
            <section aria-labelledby="kept" className="slate grid gap-4 p-6">
              <h2 id="kept" className="font-pixel text-2xl leading-tight font-bold">{t("All of this is still yours")}</h2>
              <p className="text-lg leading-snug">{progress.rank}, {t("Level {n}", { n: progress.level })}</p>
              {kept!.length > 0 && (
                <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  {kept!.map(([n, label]) => <div key={label} className="grid gap-1 bg-[#0003] p-4 shadow-[inset_0_0_0_2px_#fff1]"><dd className="order-first font-pixel text-3xl leading-none font-bold text-[var(--accent)] tabular-nums">{n}</dd><dt className="text-sm leading-tight">{label}</dt></div>)}
                </dl>
              )}
              {story.last_day && <p className="leading-snug text-[var(--soft)]">{t("Your last training was on {day}. It still counts.", { day: longDay(story.last_day) })}</p>}
            </section>
            <section aria-labelledby="way-back" className="slate grid gap-4 p-6">
              <h2 id="way-back" className="font-pixel text-2xl leading-tight font-bold">{t("Your way back in three days")}</h2>
              <ol className="grid gap-3">
                {story.plan.map((minutes, n) => (
                  <li key={n} className="flex items-center gap-4 bg-[#0003] px-4 py-3 shadow-[inset_0_0_0_2px_#fff1]">
                    <span className="grid size-10 shrink-0 place-items-center bg-[var(--accent)] font-pixel text-2xl font-bold text-[var(--on-accent)]">{n + 1}</span>
                    <span className="leading-snug"><span className="font-bold">{t("{n} min", { n: minutes })}.</span> {[t("Easy exercises, just to wake up."), t("Easy again. No rush."), t("Your usual mission, without the hardest exercises.")][n]}</span>
                  </li>
                ))}
              </ol>
              <p className="leading-snug">{t("Any three training days will do, and a gym workout counts too. The gym starts you with less weight and one set less.")}</p>
            </section>
          </>
        )}
      </div>
    </Shell>
  );
}
