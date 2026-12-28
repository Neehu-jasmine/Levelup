"use client";

import { skipToken, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import type { ComponentType } from "react";
import { type Dashboard, feelBetter, type Slug } from "@/lib/api";
import { moodOf } from "@/lib/avatar";
import { CommandMission } from "@/worlds/avengers/Mission";
import { LetterMission } from "@/worlds/harry-potter/Mission";
import { ScrollMission } from "@/worlds/naruto/Mission";
import { AvatarFace, AvatarFigure } from "./Avatar";
import { BadgeArt, wornBadge } from "./Badge";
import { BossStrip } from "./Boss";
import { VisitStrip } from "./CheckIn";
import { DotNumber } from "./DotTimer";
import { DreamStrip } from "./Dreams";
import { FanNote } from "./FanNote";
import { InviteStrip } from "./GuildHall";
import { Icon } from "./Icon";
import { JourneyStrip } from "./Journey";
import { Places } from "./Places";
import { Portrait } from "./Portrait";
import { PromiseStrip } from "./Promise";
import { Air } from "./Quests";
import { ReminderStrip } from "./Reminders";
import type { Tab } from "./Shell";
import { StepStrip } from "./Steps";
import { Today } from "./Today";
import { FitNote, TwistNote } from "./Twist";
import { plural, t } from "@/lib/text";

export type MissionProps = { data: Dashboard; onStart: () => void };
const MISSIONS: Record<Slug, ComponentType<MissionProps>> = {
  naruto: ScrollMission,
  avengers: CommandMission,
  harry_potter: LetterMission,
};

export function HomeStage({ data, exit = false }: { data: Dashboard; exit?: boolean }) {
  const { player, progress } = data;
  const badge = wornBadge(data.badges);
  return (
    <>
      <Air effect={data.quests.effect} />
      <AvatarFigure avatar={player.avatar} tier={progress.tier} gear={progress.gear} />
      <header className="absolute inset-x-0 top-0 flex items-start justify-between gap-3 p-4 lg:p-8">
        <div className="grid justify-items-start gap-3">
          <h1 className="beside-back font-pixel text-3xl leading-tight font-bold text-white [text-shadow:0_3px_0_#0b1238] sm:text-4xl">
            {player.nickname}
          </h1>
          {exit && <Link href="/" className="plate flex min-h-11 items-center gap-2 font-pixel font-semibold"><Icon name="left" className="size-5" /> {t("Main page")}</Link>}
        </div>
        <div className="grid justify-items-end gap-2">
          <p className="plate font-pixel font-semibold">{t("Level {n}", { n: progress.level })}, {progress.rank}</p>
          {badge && <BadgeArt slug={player.universe} badge={badge} className="size-20 sm:size-28" />}
        </div>
      </header>
    </>
  );
}

type HomeProps = MissionProps & { onVisit: () => void; onSave: () => void; onGo: (tab: Tab) => void };

export function Home({ data, onStart, onVisit, onSave, onGo }: HomeProps) {
  const Mission = MISSIONS[data.player.universe];
  // Set by /start when the resolution written there could not be kept. It may be a safety message, so it goes first.
  const { data: refused } = useQuery<string>({ queryKey: ["promise refused"], queryFn: skipToken });
  const promise = <PromiseStrip data={data} refused={refused} onOpen={() => onGo("promise")} />;
  return (
    <div className="relative z-10 -mt-3 grid gap-7 lg:mt-0">
      {refused && !data.promise && promise}
      <InviteStrip data={data} onOpen={() => onGo("guild")} />
      {data.comeback && <Comeback data={data} />}
      <TwistNote mission={data.mission} cheer={data.player.motivation === "cheer"} className="-mb-2" />
      <FitNote mission={data.mission} className="mt-7 -mb-2 lg:mt-0" />
      {/* A new plan starts the card afresh, because it may have fewer exercises to point at. */}
      <Mission key={data.mission.twists.join()} data={data} onStart={onStart} />
      <Today data={data} onGo={onGo} />
      {(!refused || data.promise) && promise}
      <Places data={data} onGo={onGo} onVisit={onVisit} />
      <Scoreboard data={data} />
      <ReminderStrip data={data} />
      <BossStrip data={data} onOpen={() => onGo("boss")} />
      <JourneyStrip journey={data.journey} onOpen={() => onGo("journey")} />
      {!data.player.login && data.progress.xp > 0 && <SaveStrip name={data.player.nickname} onOpen={onSave} />}
      {/* These three have a place on the map above, and a card only once there is something to tell. */}
      {data.steps.goal > 0 && <StepStrip data={data} onOpen={() => onGo("steps")} />}
      {data.visit.since && <VisitStrip data={data} onOpen={onVisit} />}
      {data.dreams.length > 0 && <DreamStrip dreams={data.dreams} onOpen={() => onGo("dreams")} />}
      <Progress data={data} />
      <footer className="grid justify-items-start gap-2 px-1 text-[var(--soft)]">
        <FanNote />
      </footer>
    </div>
  );
}

/** Guests are kept by a cookie, which a cleared browser forgets. A login name brings them back anywhere. */
function SaveStrip({ name, onOpen }: { name: string; onOpen: () => void }) {
  return (
    <button type="button" onClick={onOpen} className="slate group grid gap-3 p-5 text-left">
      <span className="flex items-center justify-between gap-4">
        <span className="flex items-center gap-3 font-pixel text-xl leading-tight font-bold"><Icon name="save" /> {t("Keep {name} safe", { name })}</span>
        <Icon name="send" className="size-5 shrink-0 transition-transform group-hover:translate-x-1" />
      </span>
      <span className="leading-snug">{t("Your progress is saved, but only this browser can open it. Add a login name and you can play from any phone.")}</span>
    </button>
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
    <section aria-label={t("You versus your rival")} className="slate grid gap-3 p-5">
      <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-3">
        <div className="flex items-center gap-4.5">
          <AvatarFace avatar={player.avatar} mood={moodOf(data)} className="size-14" />
          <DotNumber text={String(score.you)} slug={player.universe} className="h-11 shrink-0" />
        </div>
        <span className="font-bold text-[var(--soft)]">vs</span>
        <div className="flex items-center justify-end gap-4.5">
          <DotNumber text={String(score.rival)} slug={player.universe} className="h-11 shrink-0" />
          <Portrait slug={player.universe} className="size-14 shrink-0" />
        </div>
      </div>
      <p className="-mt-1 flex justify-between gap-4 text-sm leading-tight font-bold"><span>{t("You")}</span><span>{mentor.name}</span></p>
      <p className="leading-snug">{verdict(data)}</p>
      {score.resting_today && !data.mission.completed && (
        <button type="button" onClick={() => better.mutate()} disabled={better.isPending} className="min-h-11 justify-self-start font-bold underline underline-offset-4">
          {t("I’m feeling better now")}
        </button>
      )}
      <p role="alert" className="font-bold empty:hidden">{better.error?.message}</p>
    </section>
  );
}

/** After time away: three short missions, with the mentor's welcome. */
function Comeback({ data }: { data: Dashboard }) {
  const { title, done, of, after_rest } = data.comeback!;
  const finished = done === of;
  return (
    <section aria-labelledby="comeback" className="slate grid gap-3 p-5">
      <div className="flex items-center justify-between gap-4">
        <h2 id="comeback" className="font-pixel text-xl leading-tight font-bold">{title}</h2>
        <p className={`plate shrink-0 font-pixel font-semibold ${finished ? "plate-gold" : ""}`}>{done} / {of}</p>
      </div>
      {done === 0 && !after_rest && <p className="text-lg leading-snug">{data.mentor.greeting}</p>}
      <p className="leading-snug">
        {finished
          ? t("You’re back. The comeback is complete and your usual missions return tomorrow.")
          : after_rest && done === 0
            ? t("Welcome back. Start gently: three short missions, and stop if anything hurts.")
            : t("Three short missions, each a little longer than the last. Nothing you earned was lost.")}
      </p>
    </section>
  );
}

function verdict({ score, mission }: Dashboard) {
  if (score.resting_today && !mission.completed) return t("You’re resting today. Rest never scores for your rival.");
  if (mission.completed && !score.won_today) return t("You stopped before halfway, so today is a draw. Nobody scores.");
  if (mission.completed) return t("Today’s point is yours. Your rival has nothing to say, for once.");
  if (!score.training_day) return t("Today is a day off, so your rival can’t score. You still can.");
  if (score.rival > score.you) return t("Your rival is ahead. Finish today’s mission to take a point back.");
  if (score.you > score.rival) return t("You’re ahead. Skip today and your rival scores.");
  return t("All square. Finish today’s mission and you score. Skip it and your rival does.");
}

function Progress({ data }: { data: Dashboard }) {
  const { xp, level, level_from, level_to, next_rank, steady_weeks, missions_completed } = data.progress;
  return (
    <section aria-label={t("Your rank")} className="slate flex items-center gap-4 p-5">
      <AvatarFace avatar={data.player.avatar} mood={moodOf(data)} className="size-16" />
      <div className="grid grow gap-1.5">
        <p className="font-bold tabular-nums">
          {plural(missions_completed, "{xp} XP from {n} mission", "{xp} XP from {n} missions", { xp })}
        </p>
        <div className="flex items-center gap-3">
          <span className="font-pixel text-lg leading-none font-bold">{t("Level {n}", { n: level })}</span>
          <span className="h-4 grow bg-[#0007] p-[3px] shadow-[0_0_0_2px_#0009]"><span className="block h-full bg-[var(--accent)] shadow-[inset_0_3px_0_#fff6] transition-[width] duration-1000" style={{ width: `${((xp - level_from) / (level_to - level_from)) * 100}%` }} /></span>
        </div>
        <p className="text-sm leading-snug text-[var(--soft)]">
          {!next_rank ? t("You’ve reached the highest rank.")
            : next_rank.steady_weeks > 0
              ? t("{name} at {xp} XP and {weeks} steady weeks (you have {have})", { name: next_rank.name, xp: next_rank.xp, weeks: next_rank.steady_weeks, have: steady_weeks })
              : t("{name} at {xp} XP", { name: next_rank.name, xp: next_rank.xp })}
        </p>
      </div>
    </section>
  );
}
