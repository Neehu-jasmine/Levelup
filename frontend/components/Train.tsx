"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type ReactNode, type RefObject, useEffect, useRef, useState } from "react";
import { Figure } from "@/figure/Figure";
import { completeMission, type Dashboard, type MissionPlace, speakInMission, startMission } from "@/lib/api";
import { moodOf } from "@/lib/avatar";
import { nameOf, useCoach } from "@/lib/coach";
import type { LiveAction } from "@/lib/gym";
import { useMusic } from "@/lib/music";
import { EFFORTS } from "@/lib/options";
import { beep } from "@/lib/sound";
import { useHandsFree } from "@/lib/useHandsFree";
import { useVoice } from "@/lib/voice";
import { useWorkout } from "@/lib/workout";
import { AvatarFace, AvatarFigure } from "./Avatar";
import { BadgeArt } from "./Badge";
import { Buddies } from "./Buddies";
import { BackButton } from "./BackButton";
import { ComicOpening, ComicPanel, ComicStrip } from "./Comic";
import { GymStrip } from "./Gym";
import { HandsFree, Listening } from "./HandsFree";
import { Icon, type IconName } from "./Icon";
import { MusicKeys } from "./MusicKeys";
import { Portrait } from "./Portrait";
import { Shell, type Tab, TabBar } from "./Shell";
import { NextFit } from "./Twist";
import { Versus } from "./Versus";
import { plural, t } from "@/lib/text";

type Stage = "ready" | "versus" | "working" | "skipped" | "rate" | "stopped";
/** Skipping through in less time than this is having a look, so it doesn't use up today's mission. */
const A_LOOK = 60;
/** The mentor explains hands-free this often on a device, then takes it as known. */
const EXPLAINED = 3;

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
  const hurting = useRef(false); // Whether something hurt, because then the next mission may not get harder.
  const { wake, celebrate, order } = useVoice();
  const workout = useWorkout(mission.timeline, muted, end);
  const { index, step, phase, left, running, setRunning, jump, extend, active, finishedSteps } = workout;
  function end() {
    setStage(active.current < A_LOOK ? "skipped" : "rate");
  }

  const { warmUp, say, explain, tell, hush, talking } = useCoach(mission.timeline, muted, true);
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

  const underWay = stage !== "ready" && stage !== "versus" && stage !== "skipped" && !mission.completed;
  useEffect(() => {
    if (!underWay) return;
    guard.current = () => {
      setRunning(false);
      leaving.current!.showModal();
    };
    return () => void (guard.current = null);
  }, [underWay, guard, setRunning]);

  const over = stage === "rate" || stage === "stopped";
  const place: MissionPlace = { at: index, phase: over ? "over" : phase, left, running };
  const hands = useHandsFree({
    hear: (clip) => order(() => speakInMission(mission.id, place, clip), obey, muted),
    noisy: talking,
    onTooLoud: () => void explain("too-loud"),
  });
  const { start: startMusic, stop: stopMusic, rest: calmMusic, change: changeMusic } = useMusic();
  const [explaining, setExplaining] = useState(false);
  const rated = useRef(false); // Whether the mentor has asked how hard it was.

  // The braces matter: newer browsers return a promise from scrollTo, and React would call it as a clean-up.
  useEffect(() => { window.scrollTo(0, 0); }, [stage]);
  useEffect(() => stopMusic, [stopMusic]);
  useEffect(() => calmMusic(phase === "rest" || !running), [calmMusic, phase, running]);
  // Nobody looks at the clock, so the last three seconds can be heard.
  useEffect(() => {
    if (hands.open && running && !muted && left > 0 && left <= 3) beep(587, 0.08);
  }, [hands.open, running, muted, left]);
  useEffect(() => {
    if (!over || !hands.open || rated.current) return;
    rated.current = true;
    void explain("how-hard");
  }, [over, hands.open, explain]);

  const skip = () => (index + 1 < count ? jump(index + 1) : (setRunning(false), end()));
  const stopWhatHurts = () => {
    hurting.current = true;
    setStage("stopped");
  };
  const skipWhatHurts = () => {
    hurting.current = true;
    if (index + 1 < count) {
      jump(index + 1);
      setRunning(true);
    } else setStage("stopped");
  };

  /** Does what the player said. */
  function obey(action: LiveAction) {
    const inPain = hurt.current?.open;
    if (action.do === "music") changeMusic(action.change!);
    if (action.do === "hurt") {
      setRunning(false);
      stopMusic();
      if (!over && !inPain) hurt.current?.showModal();
    }
    if (action.do === "rate" && !finish.isPending) finish.mutate(action.effort!);
    if (over) return;
    if (action.do === "finish") {
      hurt.current?.close();
      rated.current = true; // The answer to this order asks already.
      setRunning(false);
      if (inPain) stopWhatHurts();
      else end();
    }
    // While something hurts, going on always means leaving that exercise out.
    if (inPain) {
      if (action.do !== "skip" && action.do !== "resume") return;
      hurt.current!.close();
      return skipWhatHurts();
    }
    if (action.do === "skip") skip();
    if (action.do === "previous") jump(resting ? index : Math.max(0, index - 1));
    if (action.do === "again") jump(index);
    if (action.do === "more_time") extend(action.seconds!);
    if (action.do === "pause") setRunning(false);
    if (["resume", "skip", "previous", "again"].includes(action.do) && !(action.do === "skip" && index + 1 >= count)) setRunning(true);
  }

  async function startHandsFree() {
    wake();
    warmUp();
    setMuted(false);
    startMusic(player.universe);
    if (!(await hands.listen())) return stopMusic();
    const told = Number(localStorage.getItem("hands-free-told") ?? 0);
    if (told < EXPLAINED) {
      setExplaining(true);
      await tell("hands-free");
      setExplaining(false);
      localStorage.setItem("hands-free-told", String(told + 1));
    }
    begin.mutate();
  }

  const begin = useMutation({
    mutationFn: () => startMission(mission.id),
    onSuccess: () => {
      setStage("working");
      window.scrollTo(0, 0);
      setRunning(true);
    },
  });
  // They told the mentor to start, so nobody has to tap here again.
  const asked = useRef(false);
  useEffect(() => {
    const { starting } = useVoice.getState();
    if (starting?.tab !== "train" || asked.current) return;
    asked.current = true;
    useVoice.setState({ starting: null });
    if (mission.completed || data.score.resting_today) return;
    if (starting.aloud) void startHandsFree();
    else begin.mutate();
  });
  // A boss that is already beaten, or a day of rest, needs no fight.
  const fights = !data.boss.beaten && !data.score.resting_today;
  const finish = useMutation({
    mutationFn: (effort: number) => completeMission(mission.id, { active_seconds: active.current, effort, finished_steps: finishedSteps(), hurt: hurting.current }),
    onSuccess: (fresh) => {
      setBefore(data);
      hands.close();
      stopMusic();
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
      <Shell look="comic" data={data} tab="train" onTab={onTab} onBack={onBack} stage={<AvatarFigure avatar={player.avatar} />}>
        <Centered face={<AvatarFace avatar={player.avatar} mood="ready" className="size-24" />} title={t("That was only a look around")} text={t("You skipped almost everything, so nothing was saved and today’s mission is still waiting for you.")} />
        <div className="grid justify-items-center">
          <button type="button" onClick={() => { active.current = 0; jump(0); setStage("ready"); }} className="gold-key"><Icon name="play" /> {t("Train for real")}</button>
        </div>
      </Shell>
    );
  }
  if (mission.completed || stage === "rate" || stage === "stopped") {
    return (
      <Shell look="comic" data={data} tab="train" onTab={onTab} onBack={onBack} stage={<AvatarFigure avatar={player.avatar} />} bar={mission.completed}>
        {mission.completed ? (
          <>
            <Centered face={<AvatarFace avatar={player.avatar} mood={moodOf(data)} className="size-24" />} title={t("Mission done")} text={data.score.won_today ? t("You earned {xp} XP and today’s point. The next mission arrives tomorrow.", { xp: mission.xp_earned }) : t("You earned {xp} XP. The next mission arrives tomorrow.", { xp: mission.xp_earned })} />
            <NextFit fit={mission.fit} />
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
              {hands.open && <Listening speaking={hands.speaking} />}
            </div>
            <LeaveDialog dialog={leaving} onLeave={onLeave} />
          </>
        )}
      </Shell>
    );
  }

  if (stage === "versus") {
    return <Versus data={data} starting={begin.isPending} problem={begin.error?.message} onBack={() => setStage("ready")} onFight={() => { warmUp(); begin.mutate(); }} />;
  }

  const started = stage === "working";
  const drawn = started ? finishedSteps() : [];
  const pick = started ? jump : undefined;
  const problem = hands.note || begin.error?.message;
  return (
    <main data-world={player.universe} data-look="comic" className="comic-page">
      <div className={`comic-sheet ${started ? "" : "comic-sheet-ready"}`}>
        <header className="flex items-center gap-4">
          <BackButton onClick={onBack} />
          <p className="min-w-0 grow truncate font-pixel text-xl font-bold sm:text-2xl">{started ? mission.title : player.nickname}</p>
          <p className="shrink-0 font-pixel text-xl font-bold tabular-nums sm:text-2xl">{index + 1} / {count}</p>
        </header>
        <div className="comic-panels">
          {index === 0 ? <ComicOpening data={data} /> : <ComicStrip data={data} from={index - 2} to={index} finished={drawn} onPick={pick} />}
          <ComicPanel figure={stageView} name={t(shown.name)} left={left} resting={resting} paused={!running}>
            <p>{t(shown.how)}</p>
            {started && (
              <button type="button" onClick={() => void explain(shown.line)} className="flex min-h-11 shrink-0 items-center gap-2 font-bold underline underline-offset-4">
                <Icon name="sound" className="size-5" /> {t("Hear how")}
              </button>
            )}
          </ComicPanel>
          {started && <ComicStrip data={data} from={index + 1} to={index + 3} finished={drawn} onPick={pick} />}
        </div>
        {started ? (
          <div className="grid content-center justify-items-center gap-3">
            {!hands.open && <MusicKeys universe={player.universe} className="justify-center" />}
            <button type="button" disabled={hands.opening} onClick={() => { wake(); void hands.listen(); }} className="flex min-h-11 items-center gap-2 font-bold underline underline-offset-4">
              <Icon name="mentor" className="size-5" /> {t("Go hands-free")}
            </button>
            <p role="alert" className="font-bold">{problem}</p>
            <div className="comic-actions">
              <button type="button" aria-label={running ? t("Pause") : t("Carry on")} onClick={() => setRunning(!running)} className="gold-key">
                <Icon name={running ? "pause" : "play"} className="size-7" /> {running ? t("Pause") : t("Carry on")}
              </button>
              <button
                type="button"
                onClick={() => {
                  setRunning(false);
                  hurt.current!.showModal();
                }}
                className="stone-key"
              >
                {t("This hurts")}
              </button>
              <div className="col-span-2 flex justify-center gap-5">
                <Round icon="back" label={t("Previous exercise")} disabled={index === 0} onClick={() => jump(index - 1)} />
                <Round icon={muted ? "muted" : "sound"} label={muted ? t("Turn sound on") : t("Turn sound off")} onClick={() => { setMuted(!muted); if (!muted) stopMusic(); }} />
                <Round icon="next" label={t("Skip to next exercise")} onClick={skip} />
              </div>
            </div>
          </div>
        ) : (
          <div className="grid content-center justify-items-center gap-5 pb-28 text-center lg:pb-0">
            <div className="grid w-full grid-cols-2 gap-4">
              <button type="button" disabled={begin.isPending || hands.opening || explaining} onClick={() => { warmUp(); if (fights) setStage("versus"); else begin.mutate(); }} className="gold-key">
                <Icon name="play" /> {t("Start")}
              </button>
              <button type="button" disabled={begin.isPending || hands.opening || explaining} onClick={() => void startHandsFree()} className="stone-key">
                <Icon name="mentor" /> {explaining ? t("Listen to your mentor") : t("Hands-free")}
              </button>
            </div>
            <p role="alert" className="font-bold empty:hidden">{problem}</p>
            <p className="max-w-md text-sm leading-snug text-[var(--soft)]">{t("Put the phone down. Your mentor leads, music plays and you answer by voice. What you say goes to Sarvam AI.")} {t("Switch on Do Not Disturb first: a website can’t silence other apps.")}</p>
            <ComicStrip data={data} from={1} to={3} finished={[]} />
            <Buddies value={player.buddy} />
            <div className="grid w-full"><GymStrip data={data} onOpen={onGym} /></div>
          </div>
        )}
      </div>
      {!started && <TabBar tab="train" onTab={onTab} />}
      {started && hands.open && (
        <HandsFree
          data={data}
          figure={stageView}
          place={`${index + 1} / ${count}`}
          name={t(shown.name)}
          left={left}
          resting={resting}
          running={running}
          speaking={hands.speaking}
          onPause={() => setRunning(!running)}
          onHurt={() => {
            setRunning(false);
            stopMusic();
            hurt.current!.showModal();
          }}
          onEnd={() => hands.close()}
        />
      )}
      <LeaveDialog dialog={leaving} onLeave={onLeave} />
      <HurtDialog
        dialog={hurt}
        onSkip={skipWhatHurts}
        onStop={stopWhatHurts}
      />
    </main>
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
    <button type="button" aria-label={label} disabled={disabled} onClick={onClick} className="stone-key size-13 px-0 disabled:opacity-40">
      <Icon name={icon} className="size-6 shrink-0" />
    </button>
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
