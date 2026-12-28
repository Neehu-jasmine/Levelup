"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type Dashboard, restoreMission, type TwistKind } from "@/lib/api";
import { t } from "@/lib/text";

const CHANGES: Record<TwistKind | "easy", string> = {
  easy: "Half the rounds, because you’re not fully recovered.",
  no_time: "Four minutes, start to finish.",
  weather: "Every move happens indoors.",
  no_equipment: "You need a wall, a chair and the floor.",
  no_space: "Quiet moves that fit in one corner.",
};

/** What today's excuses did to today's mission, and the way back to the full one. */
export function TwistNote({ mission, cheer = false, className = "" }: { mission: Dashboard["mission"]; cheer?: boolean; className?: string }) {
  const queries = useQueryClient();
  const restore = useMutation({
    mutationFn: () => restoreMission(mission.id),
    onSuccess: (fresh) => queries.setQueryData(["dashboard"], fresh),
  });
  if (!mission.twists.length || mission.completed) return null;
  const replanned = mission.twists.some((twist) => twist !== "weather");
  return (
    <div className={`grid justify-items-start gap-1 border-l-4 border-[var(--accent)] pl-4 ${className}`}>
      <p className="font-pixel text-xl leading-tight font-bold">{mission.twists.every((twist) => twist === "easy") ? t("Recovery comes first") : cheer ? t("A mission that fits today") : replanned ? t("Your excuse changed the mission") : t("The weather can’t help you")}</p>
      <p className="leading-snug">{mission.twists.map((twist) => t(CHANGES[twist])).join(" ")}</p>
      {replanned && (
        <button type="button" disabled={restore.isPending} onClick={() => restore.mutate()} className="min-h-11 font-bold underline underline-offset-4">
          {t("Bring back the full mission")}
        </button>
      )}
      <p role="alert" className="font-bold empty:hidden">{restore.error?.message}</p>
    </div>
  );
}

/** Why today's mission is harder or easier than the last one: the player said how that one felt. */
export function FitNote({ mission, className = "" }: { mission: Dashboard["mission"]; className?: string }) {
  const { why, stretch, work, rest } = mission.fit;
  if (!why || mission.twists.length > 0) return null;
  return (
    <div className={`grid gap-1 border-l-4 border-[var(--accent)] pl-4 ${className}`}>
      <p className="font-pixel text-xl leading-tight font-bold">
        {why === "easy"
          ? stretch ? t("Your last stretch felt easy") : t("Your last workout felt easy")
          : stretch ? t("Your last stretch felt too hard") : t("Your last workout felt too hard")}
      </p>
      <p className="leading-snug">{t("So each round is now {work} seconds, with {rest} seconds of rest.", { work: work!, rest: rest! })}</p>
    </div>
  );
}

/** Straight after the rating: what it changes. */
export function NextFit({ fit }: { fit: Dashboard["mission"]["fit"] }) {
  if (!fit.next) return null;
  return (
    <p className="slate mb-7 p-5 text-lg leading-snug">
      {fit.next === "harder"
        ? fit.stretch ? t("That felt easy, so your next stretching mission will be harder.") : t("That felt easy, so your next strength or stamina mission will be harder.")
        : fit.stretch ? t("That felt too hard, so your next stretching mission will be easier.") : t("That felt too hard, so your next strength or stamina mission will be easier.")}
    </p>
  );
}
