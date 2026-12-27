"use client";

import { useRef, useState } from "react";
import type { Badge, Dashboard } from "@/lib/api";
import { longDay } from "@/lib/dates";
import { BadgeArt, RARITY } from "./Badge";
import { CardBook } from "./CardBook";
import { t } from "@/lib/text";

export function Trophies({ data }: { data: Dashboard }) {
  const { badges, player } = data;
  const [open, setOpen] = useState<Badge>(badges[0]);
  const dialog = useRef<HTMLDialogElement>(null);
  const earned = badges.filter((badge) => badge.earned_on).length;
  return (
    <div className="grid gap-8">
      <RankPath data={data} />
      <CardBook data={data} />
      <section aria-labelledby="trophies">
        <h2 id="trophies" className="font-pixel text-2xl font-bold">
          {earned === 0 ? t("Your shelf is waiting") : t("{done} of {total} badges earned", { done: earned, total: badges.length })}
        </h2>
        <ul className="mt-5 grid grid-cols-2 gap-x-4 gap-y-6 sm:grid-cols-3 lg:grid-cols-5">
          {badges.map((badge) => (
            <li key={badge.key} className="grid">
              <button
                type="button"
                onClick={() => {
                  setOpen(badge);
                  dialog.current!.showModal();
                }}
                className="slate group grid content-start justify-items-center gap-1 p-4 pb-5 text-center"
              >
                <BadgeArt slug={player.universe} badge={badge} className="h-auto w-full max-w-36 transition-transform duration-300 group-hover:-translate-y-1.5 group-hover:scale-105" />
                <span className="font-pixel text-lg leading-tight font-bold">{badge.name}</span>
                <span className="text-sm font-semibold" style={{ color: RARITY[badge.rarity].color }}>
                  {t(RARITY[badge.rarity].label)}
                  <span className="sr-only">, {badge.earned_on ? t("Earned") : t("Not earned yet")}</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      </section>
      <dialog
        ref={dialog}
        aria-labelledby="badge-name"
        onClick={(event) => event.target === event.currentTarget && event.currentTarget.close()}
        className="slate m-auto w-[min(26rem,calc(100vw-2rem))] backdrop:bg-black/75"
      >
        <div className="grid justify-items-center gap-3 p-7 text-center">
          <BadgeArt slug={player.universe} badge={open} className="h-auto w-56" />
          <h2 id="badge-name" className="font-pixel text-3xl leading-tight font-bold">{open.name}</h2>
          <p className="font-bold" style={{ color: RARITY[open.rarity].color }}>{t(RARITY[open.rarity].label)}</p>
          <p className="text-lg leading-snug">{t(open.story)}</p>
          <p className="leading-snug text-[var(--soft)]">
            {open.earned_on ? t("Earned on {date}", { date: longDay(open.earned_on) }) : t("Not earned yet")}. {t(open.condition)}.
          </p>
          <button type="button" autoFocus onClick={() => dialog.current!.close()} className="stone-key mt-3 mb-2">{t("Close")}</button>
        </div>
      </dialog>
    </div>
  );
}

/** All five ranks of this universe, with the player's place on the way. */
function RankPath({ data }: { data: Dashboard }) {
  const { ranks, progress } = data;
  const { next_rank, tier, xp, steady_weeks } = progress;
  return (
    <section aria-labelledby="ranks" className="slate grid gap-5 p-5 sm:p-7">
      <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
        <h2 id="ranks" className="font-pixel text-2xl font-bold">{progress.rank}</h2>
        <p className="font-bold tabular-nums">{xp} XP</p>
      </div>
      <ol className="grid grid-cols-5 gap-1.5 sm:gap-2.5">
        {ranks.map((rank, n) => (
          <li key={rank} aria-current={n + 1 === tier ? "step" : undefined} className="grid content-start gap-2">
            <span className={`h-4 shadow-[0_0_0_2px_#0009] ${n + 1 <= tier ? "bg-[var(--accent)]" : "bg-[#0007]"}`} />
            <span className={`text-xs leading-tight sm:text-base ${n + 1 === tier ? "font-bold" : "text-[var(--soft)]"}`}>{rank}</span>
          </li>
        ))}
      </ol>
      <p className="leading-snug">
        {next_rank
          ? next_rank.steady_weeks > 0
            ? t("{name} at {xp} XP and {weeks} steady weeks (you have {have})", { name: next_rank.name, xp: next_rank.xp, weeks: next_rank.steady_weeks, have: steady_weeks })
            : t("{name} at {xp} XP", { name: next_rank.name, xp: next_rank.xp })
          : t("You’ve reached the highest rank.")}
      </p>
    </section>
  );
}
