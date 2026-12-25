"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import type { ComponentType } from "react";
import { Figure } from "@/figure/Figure";
import { type Dashboard, feelBetter, type Slug } from "@/lib/api";
import { CommandMission } from "@/worlds/avengers/Mission";
import { LetterMission } from "@/worlds/harry-potter/Mission";
import { ScrollMission } from "@/worlds/naruto/Mission";
import { DISPLAY, SCENES } from "@/worlds/scenes";
import { DotNumber } from "./DotTimer";
import { FanNote } from "./FanNote";
import { LeaveGame } from "./LeaveGame";
import { Portrait } from "./Portrait";

export type MissionProps = { data: Dashboard; onStart: () => void };
const MISSIONS: Record<Slug, ComponentType<MissionProps>> = {
  naruto: ScrollMission,
  avengers: CommandMission,
  harry_potter: LetterMission,
};

export function HomeStage({ data }: { data: Dashboard }) {
  const { player, progress, mission } = data;
  const Scene = SCENES[player.universe];
  const first = mission.steps.find((step) => step.part === "main");
  return (
    <>
      <Scene className="stage-fade absolute inset-0 size-full lg:[mask-image:none]" />
      <Figure slug={player.universe} exercise={first?.name} className="absolute inset-x-0 bottom-2 mx-auto h-[78%] lg:bottom-[8%] lg:h-[66%]" />
      <header className="absolute inset-x-0 top-0 flex items-start justify-between gap-3 p-4 lg:p-8">
        <h1 className={`text-3xl leading-tight text-white [text-shadow:0_2px_10px_#1b1724aa] sm:text-4xl ${DISPLAY[player.universe]}`}>
          {player.nickname}
        </h1>
        <p className="glass rounded-full px-4 py-1.5 font-bold">{progress.rank}</p>
      </header>
    </>
  );
}

export function Home({ data, onStart }: MissionProps) {
  const Mission = MISSIONS[data.player.universe];
  return (
    <div className="relative z-10 -mt-3 grid gap-5 lg:mt-0">
      <Scoreboard data={data} />
      <Mission data={data} onStart={onStart} />
      <Progress data={data} />
      <footer className="grid justify-items-start gap-2 px-1 text-[var(--soft)]">
        <FanNote />
        <LeaveGame />
      </footer>
    </div>
  );
}

function Scoreboard({ data }: { data: Dashboard }) {
  const { score, player, mentor } = data;
  const queries = useQueryClient();
  const better = useMutation({
    mutationFn: feelBetter,
    onSuccess: (fresh) => queries.setQueryData(["dashboard"], fresh),
  });
  return (
    <section aria-label="You versus your rival" className="glass grid gap-3 rounded-3xl p-4">
      <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-3">
        <div className="flex items-center gap-3">
          <DotNumber text={String(score.you)} slug={player.universe} className="h-11 shrink-0" />
          <span className="leading-tight font-bold">You</span>
        </div>
        <span className="font-bold text-[var(--soft)]">vs</span>
        <div className="flex items-center justify-end gap-3 text-right">
          <span className="leading-tight font-bold">{mentor.name}</span>
          <DotNumber text={String(score.rival)} slug={player.universe} className="h-11 shrink-0" />
        </div>
      </div>
      <p className="leading-snug">{verdict(data)}</p>
      {score.resting_today && !data.mission.completed && (
        <button type="button" onClick={() => better.mutate()} disabled={better.isPending} className="min-h-11 justify-self-start font-bold underline underline-offset-4">
          I’m feeling better now
        </button>
      )}
      <p role="alert" className="font-bold empty:hidden">{better.error?.message}</p>
    </section>
  );
}

function verdict({ score, mission }: Dashboard) {
  if (score.resting_today && !mission.completed) return "You’re resting today. Rest never scores for your rival.";
  if (mission.completed && !score.won_today) return "You stopped before halfway, so today is a draw. Nobody scores.";
  if (mission.completed) return "Today’s point is yours. Your rival has nothing to say, for once.";
  if (score.rival > score.you) return "Your rival is ahead. Finish today’s mission to take a point back.";
  if (score.you > score.rival) return "You’re ahead. Skip today and your rival scores.";
  return "All square. Finish today’s mission and you score. Skip it and your rival does.";
}

function Progress({ data }: { data: Dashboard }) {
  const { xp, next_rank, steady_weeks, missions_completed } = data.progress;
  return (
    <section aria-label="Your rank" className="glass flex items-center gap-4 rounded-3xl p-4">
      <Portrait slug={data.player.universe} className="size-14 shrink-0" />
      <div className="grid grow gap-1.5">
        <p className="font-bold tabular-nums">
          {xp} XP from {missions_completed} {missions_completed === 1 ? "mission" : "missions"}
        </p>
        {next_rank ? (
          <>
            <div className="h-2.5 overflow-hidden rounded-full bg-[color-mix(in_srgb,var(--ink)_15%,transparent)]">
              <div className="h-full rounded-full bg-[var(--accent)]" style={{ width: `${Math.min(100, (xp / next_rank.xp) * 100)}%` }} />
            </div>
            <p className="text-sm leading-snug text-[var(--soft)]">
              {next_rank.name} at {next_rank.xp} XP
              {next_rank.steady_weeks > 0 && ` and ${next_rank.steady_weeks} steady weeks (you have ${steady_weeks})`}
            </p>
          </>
        ) : (
          <p className="text-sm">You’ve reached the highest rank.</p>
        )}
      </div>
    </section>
  );
}
