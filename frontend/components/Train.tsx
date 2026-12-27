"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type ReactNode, type RefObject, useEffect, useRef, useState } from "react";
import { Figure } from "@/figure/Figure";
import { completeMission, type Dashboard, startMission } from "@/lib/api";
import { moodOf } from "@/lib/avatar";
import { nameOf, useCoach } from "@/lib/coach";
import { EFFORTS } from "@/lib/options";
import { useVoice } from "@/lib/voice";
import { useWorkout } from "@/lib/workout";
import { AvatarFace, AvatarFigure } from "./Avatar";
import { BadgeArt } from "./Badge";
import { Buddies } from "./Buddies";
import { DotTimer } from "./DotTimer";
import { GymStrip } from "./Gym";
import { Icon, type IconName } from "./Icon";
import { Portrait } from "./Portrait";
import { Shell, type Tab } from "./Shell";
import { plural, t } from "@/lib/text";

type Stage = "ready" | "working" | "skipped" | "rate" | "stopped";
/** Skipping through in less time than this is having a look, so it doesn't use up today's mission. */
const A_LOOK = 60;

export function Train({ data, onTab, onBack, onLeave, guard, onTrophies, onGym }: {
  data: Dashboard;
  onTab: (tab: Tab) => void;
  onBack: () => void;
  /** Goes back without asking. */
  onLeave: () => void;
  /** Holds what to do instead of going back while a workout is under way. */
  guard: RefObject<(() => void) | null>;
  onTrophies: () => void;
  onGym: () => void;
}) {
  const { mission, player } = data;
  const queries = useQueryClient();
  const hurt = useRef<HTMLDialogElement>(null);
  const leaving = useRef<HTMLDialogElement>(null);
  const [stage, setStage] = useState<Stage>("ready");
  const [muted, setMuted] = useState(false);
  const [before, setBefore] = useState<Dashboard | null>(null); // to show what this mission won
  const { wake, celebrate } = useVoice();
  const workout = useWorkout(mission.timeline, muted, end);
  const { index, step, phase, left, running, setRunning, jump, active, finishedSteps } = workout;
  function end() {
    setStage(active.current < A_LOOK ? "skipped" : "rate");
  }

  const { warmUp, say, explain, hush } = useCoach(mission.timeline, muted, true);
  const count = mission.timeline.length;

  const lastMain = mission.timeline.findLastIndex((step) => step.part === "main");

  // Names an exercise during the rest before it. How to do it is on the screen, and spoken when asked.
  useEffect(() => {
    if (!running) return hush();
    if (phase === "rest") {
      const next = mission.timeline[index + 1];
      if (next) void say(nameOf(next.line));
    } else if (index === 0 || mission.timeline[index - 1].rest === 0) void say(nameOf(mission.timeline[index].line));
    else if (index === Math.floor(count / 2)) void say("halfway");
    else if (index === lastMain) void say("last");
  }, [running, index, phase, mission.timeline, count, lastMain, say, hush]);

  const underWay = stage !== "ready" && stage !== "skipped" && !mission.completed;
  useEffect(() => {
    if (!underWay) return;
    guard.current = () => {
      setRunning(false);
      leaving.current!.showModal();
    };
    return () => void (guard.current = null);
  }, [underWay, guard, setRunning]);

  const begin = useMutation({
    mutationFn: () => startMission(mission.id),
    onSuccess: () => {
      setStage("working");
      window.scrollTo(0, 0);
      setRunning(true);
    },
  });
  const finish = useMutation({
    mutationFn: (effort: number) => completeMission(mission.id, { active_seconds: active.current, effort, finished_steps: finishedSteps() }),
    onSuccess: (fresh) => {
      setBefore(data);
      queries.setQueryData(["dashboard"], fresh);
      window.scrollTo(0, 0);
      if (fresh.score.won_today) void celebrate();
    },
  });

  const resting = phase === "rest";
  const shown = resting ? mission.timeline[index + 1] ?? step : step;
  const stageView = (
    <Figure
      buddy={player.buddy}
      exercise={resting ? undefined : shown.name}
      moving={resting || running || stage === "ready"}
      className="on-ground"
    />
  );

  if (stage === "skipped" && !mission.completed) {
    return (
      <Shell data={data} tab="train" onTab={onTab} onBack={onBack} stage={<AvatarFigure avatar={player.avatar} />}>
        <Centered face={<AvatarFace avatar={player.avatar} mood="ready" className="size-24" />} title={t("That was only a look around")} text={t("You skipped almost everything, so nothing was saved and today’s mission is still waiting for you.")} />
        <div className="grid justify-items-center">
          <button type="button" onClick={() => { active.current = 0; jump(0); setStage("ready"); }} className="gold-key"><Icon name="play" /> {t("Train for real")}</button>
        </div>
      </Shell>
    );
  }
  if (mission.completed || stage === "rate" || stage === "stopped") {
    return (
      <Shell data={data} tab="train" onTab={onTab} onBack={onBack} stage={<AvatarFigure avatar={player.avatar} />} bar={mission.completed}>
        {mission.completed ? (
          <>
            <Centered face={<AvatarFace avatar={player.avatar} mood={moodOf(data)} className="size-24" />} title={t("Mission done")} text={data.score.won_today ? t("You earned {xp} XP and today’s point. The next mission arrives tomorrow.", { xp: mission.xp_earned }) : t("You earned {xp} XP. The next mission arrives tomorrow.", { xp: mission.xp_earned })} />
            {before && <Won data={data} before={before} onTrophies={onTrophies} />}
            <div className="mt-8 grid"><GymStrip data={data} onOpen={onGym} /></div>
          </>
        ) : (
          <>
            <Centered
              face={<AvatarFace avatar={player.avatar} mood={stage === "stopped" ? "rest" : "happy"} className="size-24" />}
              title={stage === "stopped" ? t("Good call. Stopping is training too.") : t("That’s the last one")}
              text={stage === "stopped" ? t("You keep the XP for the time you trained. If the pain gets worse or doesn’t ease, please see a doctor. How hard was it?") : t("How hard was that?")}
            />
            <div className="grid gap-5">
              {EFFORTS.map((label, i) => (
                <button key={label} type="button" disabled={finish.isPending} onClick={() => { wake(); finish.mutate(i + 1); }} className="stone-key mx-1">
                  {t(label)}
                </button>
              ))}
              <p role="alert" className="font-bold">{finish.error?.message}</p>
            </div>
            <LeaveDialog dialog={leaving} onLeave={onLeave} />
          </>
        )}
      </Shell>
    );
  }

  const started = stage === "working";
  return (
    <Shell data={data} tab="train" onTab={onTab} onBack={onBack} stage={stageView} bar={!started}>
      <Arc data={data} index={index} onPick={started ? jump : undefined} />
      <div className="grid justify-items-center gap-3 text-center">
        <p className="font-bold text-[var(--soft)] tabular-nums">{index + 1} / {mission.timeline.length}</p>
        <h1 className="font-pixel text-3xl leading-tight font-bold">
          {resting ? t("Rest. Next: {name}", { name: t(shown.name) }) : t(step.name)}
        </h1>
        <p className="min-h-12 max-w-sm text-lg leading-snug">{t(shown.how)}</p>
        {started && (
          <button type="button" onClick={() => void explain(shown.line)} className="flex min-h-11 items-center gap-2 font-bold underline underline-offset-4">
            <Icon name="sound" className="size-5" /> {t("Hear how")}
          </button>
        )}
        <DotTimer seconds={left} slug={player.universe} className={`h-16 ${resting ? "text-[var(--soft)]" : ""}`} />

        {started ? (
          <>
            <div className="mt-4 flex items-center gap-5">
              <Round icon={muted ? "muted" : "sound"} label={muted ? t("Turn sound on") : t("Turn sound off")} onClick={() => setMuted(!muted)} />
              <Round icon="back" label={t("Previous exercise")} disabled={index === 0} onClick={() => jump(index - 1)} />
              <button type="button" aria-label={running ? t("Pause") : t("Carry on")} onClick={() => setRunning(!running)} className="gold-key w-28">
                <Icon name={running ? "pause" : "play"} className="size-7" />
              </button>
              <Round icon="next" label={t("Skip to next exercise")} onClick={() => (index + 1 < mission.timeline.length ? jump(index + 1) : (setRunning(false), end()))} />
            </div>
            <button
              type="button"
              onClick={() => {
                setRunning(false);
                hurt.current!.showModal();
              }}
              className="mt-5 min-h-12 px-6 font-pixel text-lg font-semibold underline underline-offset-4"
            >
              {t("This hurts")}
            </button>
          </>
        ) : (
          <button type="button" disabled={begin.isPending} onClick={() => { warmUp(); begin.mutate(); }} className="gold-key mt-3 px-12">
            <Icon name="play" /> {t("Start")}
          </button>
        )}
        <p role="alert" className="font-bold">{begin.error?.message}</p>
        {!started && <Buddies value={player.buddy} />}
      </div>
      {!started && <div className="mt-9 grid"><GymStrip data={data} onOpen={onGym} /></div>}
      <LeaveDialog dialog={leaving} onLeave={onLeave} />
      <HurtDialog
        dialog={hurt}
        onSkip={() => {
          if (index + 1 < mission.timeline.length) {
            jump(index + 1);
            setRunning(true);
          } else setStage("stopped");
        }}
        onStop={() => setStage("stopped")}
      />
    </Shell>
  );
}

/** Straight after a mission: the mentor has to react, and new badges and challenges drop in. */
/** `silent` leaves out what the mentor says, for screens that show it themselves. */
export function Won({ data, before, onTrophies, silent = false }: { data: Dashboard; before: Dashboard; onTrophies: () => void; silent?: boolean }) {
  const { state, reply, problem } = useVoice();
  const had = new Set(before.badges.flatMap((badge) => (badge.earned_on ? [badge.key] : [])));
  const badges = data.badges.filter((badge) => badge.earned_on && !had.has(badge.key));
  const open = new Set(before.challenges.flatMap((challenge) => (challenge.complete ? [] : [challenge.key])));
  const challenges = data.challenges.filter((challenge) => challenge.complete && open.has(challenge.key));
  return (
    <div className="grid gap-7">
      {!silent && (state === "thinking" || reply || problem) && (
        <div aria-live="polite" className="slate flex items-center gap-5 p-5">
          <Portrait slug={data.player.universe} className="size-16 shrink-0 sm:size-20" />
          <p className="text-lg leading-snug font-medium">{reply || problem || t("{name} is checking the log twice.", { name: data.mentor.name })}</p>
        </div>
      )}
      {badges.length > 0 && (
        <section aria-label={t("New badges")} className="slate grid gap-4 p-6 text-center">
          <h2 className="font-pixel text-2xl font-bold">{plural(badges.length, "A new badge", "{n} new badges")}</h2>
          <ul className="flex flex-wrap justify-center gap-4">
            {badges.map((badge, n) => (
              <li key={badge.key} className="w-32">
                <span className="badge-in block" style={{ animationDelay: `${0.3 + n * 0.25}s` }}><BadgeArt slug={data.player.universe} badge={badge} className="h-auto w-full" /></span>
                <span className="font-pixel text-lg leading-tight font-bold">{badge.name}</span>
              </li>
            ))}
          </ul>
          <button type="button" onClick={onTrophies} className="gold-key gold-key-small mx-auto mt-2 mb-2">{t("See my Trophy Room")}</button>
        </section>
      )}
      {challenges.map((challenge) => (
        <p key={challenge.key} className="slate p-5 text-lg leading-snug">{t("{name} is complete. You won {xp} XP more.", { name: challenge.title, xp: challenge.xp })}</p>
      ))}
    </div>
  );
}

export const Centered = ({ face, title, text }: { face: ReactNode; title: string; text: string }) => (
  <div className="grid justify-items-center gap-3 py-5 text-center">
    {face}
    <h1 className="font-pixel text-3xl leading-tight font-bold">{title}</h1>
    <p className="text-lg leading-snug">{text}</p>
  </div>
);

function Round({ icon, label, onClick, disabled }: { icon: IconName; label: string; onClick: () => void; disabled?: boolean }) {
  return (
    <button type="button" aria-label={label} disabled={disabled} onClick={onClick} className="stone-key size-13 disabled:opacity-40">
      <Icon name={icon} />
    </button>
  );
}

const DROPS = [40, 12, 0, 12, 40];

/** Five round pictures on a curve, with the current exercise at the top. */
function Arc({ data, index, onPick }: { data: Dashboard; index: number; onPick?: (index: number) => void }) {
  const { timeline } = data.mission;
  return (
    <div className="relative z-10 -mt-14 mb-2 grid h-35 grid-cols-5 lg:mt-0">
      {DROPS.map((drop, slot) => {
        const at = index + slot - 2;
        const item = timeline[at];
        if (!item) return <span key={slot} />;
        const now = slot === 2;
        return (
          <button
            key={slot}
            type="button"
            disabled={!onPick || now}
            aria-current={now ? "step" : undefined}
            onClick={() => onPick?.(at)}
            style={{ marginTop: drop }}
            className="grid content-start justify-items-center gap-1 self-start"
          >
            <span className={`grid place-items-center tile overflow-hidden ${now ? "tile-now size-18" : "size-14"}`}>
              <Figure buddy={data.player.buddy} exercise={item.name} moving={false} className="size-[88%]" />
            </span>
            <span className={`text-xs leading-tight ${now ? "font-bold" : "text-[var(--soft)]"}`}>{t(item.name)}</span>
          </button>
        );
      })}
    </div>
  );
}

function LeaveDialog({ dialog, onLeave }: { dialog: RefObject<HTMLDialogElement | null>; onLeave: () => void }) {
  return (
    <dialog ref={dialog} aria-labelledby="leave-workout" className="slate m-auto max-w-sm p-7 backdrop:bg-black/70">
      <h2 id="leave-workout" className="font-pixel text-2xl font-bold">{t("Leave this workout?")}</h2>
      <p className="mt-2 leading-relaxed">{t("It isn’t saved yet. Next time you’ll start again from the first exercise.")}</p>
      <div className="mt-6 grid gap-6 pb-2">
        <button type="button" autoFocus onClick={() => dialog.current!.close()} className="gold-key gold-key-small">{t("Stay here")}</button>
        <button type="button" onClick={onLeave} className="stone-key">{t("Leave")}</button>
      </div>
    </dialog>
  );
}

function HurtDialog({ dialog, onSkip, onStop }: { dialog: RefObject<HTMLDialogElement | null>; onSkip: () => void; onStop: () => void }) {
  const choose = (then: () => void) => () => {
    dialog.current!.close();
    then();
  };
  return (
    <dialog ref={dialog} aria-labelledby="hurt-title" className="m-auto max-w-sm slate p-7 backdrop:bg-black/70">
      <h2 id="hurt-title" className="font-pixel text-2xl font-bold">{t("Stop. Let’s not push it.")}</h2>
      <p className="mt-2 leading-relaxed">
        {t("If you have chest pain, feel faint or can’t catch your breath, call 112 now. Otherwise, take a breath. Stopping here is a good decision, not a failure.")}
      </p>
      <div className="mt-6 grid gap-6 pb-2">
        <button type="button" autoFocus onClick={choose(onStop)} className="gold-key gold-key-small">
          {t("Stop for today")}
        </button>
        <button type="button" onClick={choose(onSkip)} className="stone-key">
          {t("I’m okay, skip this exercise")}
        </button>
      </div>
    </dialog>
  );
}
