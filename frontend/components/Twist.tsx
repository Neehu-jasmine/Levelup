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
