"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type RefObject, useRef, useState } from "react";
import { Figure } from "@/figure/Figure";
import { completeMission, type Dashboard, startMission } from "@/lib/api";
import { useWorkout } from "@/lib/workout";
import { DISPLAY, SCENES } from "@/worlds/scenes";
import { DotTimer } from "./DotTimer";
import { Icon, type IconName } from "./Icon";
import { Shell, type Tab } from "./Shell";

type Stage = "ready" | "working" | "rate" | "stopped";
const EFFORTS = ["Very easy", "Easy", "Just right", "Hard", "Too hard"];

export function Train({ data, onTab }: { data: Dashboard; onTab: (tab: Tab) => void }) {
  const { mission, player } = data;
  const queries = useQueryClient();
  const hurt = useRef<HTMLDialogElement>(null);
  const [stage, setStage] = useState<Stage>("ready");
  const [muted, setMuted] = useState(false);
  const workout = useWorkout(mission.timeline, muted, () => setStage("rate"));
  const { index, step, phase, left, running, setRunning, jump, active } = workout;

  const begin = useMutation({
    mutationFn: () => startMission(mission.id),
    onSuccess: () => {
      setStage("working");
      window.scrollTo(0, 0);
      setRunning(true);
    },
  });
  const finish = useMutation({
    mutationFn: (effort: number) => completeMission(mission.id, { active_seconds: active.current, effort }),
    onSuccess: (fresh) => {
      queries.setQueryData(["dashboard"], fresh);
      onTab("home");
    },
  });

  const resting = phase === "rest";
  const shown = resting ? mission.timeline[index + 1] ?? step : step;
  const Scene = SCENES[player.universe];
  const stageView = (
    <>
      <Scene className="stage-fade absolute inset-0 size-full lg:[mask-image:none]" />
      <Figure
        slug={player.universe}
        exercise={shown.name}
        moving={!resting && (running || stage === "ready")}
        className="absolute inset-x-0 bottom-[20%] mx-auto h-[78%] lg:bottom-[10%] lg:h-[70%]"
      />
    </>
  );

  if (mission.completed || stage === "rate" || stage === "stopped") {
    return (
      <Shell data={data} tab="train" onTab={onTab} stage={stageView} bar={mission.completed}>
        {mission.completed ? (
          <Centered title="Mission done" text={`You earned ${mission.xp_earned} XP${data.score.won_today ? " and today’s point" : ""}. The next mission arrives tomorrow.`} />
        ) : (
          <>
            <Centered
              title={stage === "stopped" ? "Good call. Stopping is training too." : "That’s the last one"}
              text={stage === "stopped" ? "You keep the XP for the time you trained. If the pain gets worse or doesn’t ease, please see a doctor. How hard was it?" : "How hard was that?"}
            />
            <div className="grid gap-2">
              {EFFORTS.map((label, i) => (
                <button key={label} type="button" disabled={finish.isPending} onClick={() => finish.mutate(i + 1)} className="glass min-h-14 rounded-2xl text-lg font-bold hover:bg-white">
                  {label}
                </button>
              ))}
              <p role="alert" className="font-bold">{finish.error?.message}</p>
            </div>
          </>
        )}
      </Shell>
    );
  }

  const started = stage === "working";
  return (
    <Shell data={data} tab="train" onTab={onTab} stage={stageView} bar={!started}>
      <Arc data={data} index={index} onPick={started ? jump : undefined} />
      <div className="grid justify-items-center gap-3 text-center">
        <p className="font-bold text-[var(--soft)] tabular-nums">{index + 1} of {mission.timeline.length}</p>
        <h1 className={`text-3xl leading-tight ${DISPLAY[player.universe]}`}>
          {resting ? `Rest. Next: ${shown.name}` : step.name}
        </h1>
        <p className="min-h-12 max-w-sm text-lg leading-snug">{shown.how}</p>
        <DotTimer seconds={left} slug={player.universe} className={`h-16 ${resting ? "text-[var(--soft)]" : ""}`} />

        {started ? (
          <>
            <div className="mt-3 flex items-center gap-3">
              <Round icon={muted ? "muted" : "sound"} label={muted ? "Turn sound on" : "Turn sound off"} onClick={() => setMuted(!muted)} />
              <Round icon="back" label="Previous exercise" disabled={index === 0} onClick={() => jump(index - 1)} />
              <button type="button" aria-label={running ? "Pause" : "Carry on"} onClick={() => setRunning(!running)} className="grid h-16 w-28 place-items-center rounded-full bg-[var(--ink)] text-[var(--glow)]">
                <Icon name={running ? "pause" : "play"} className="size-7" />
              </button>
              <Round icon="next" label="Skip to next exercise" onClick={() => (index + 1 < mission.timeline.length ? jump(index + 1) : (setRunning(false), setStage("rate")))} />
            </div>
            <button
              type="button"
              onClick={() => {
                setRunning(false);
                hurt.current!.showModal();
              }}
              className="glass mt-3 min-h-12 rounded-full px-6 font-bold"
            >
              This hurts
            </button>
          </>
        ) : (
          <button type="button" disabled={begin.isPending} onClick={() => begin.mutate()} className="mt-3 flex min-h-16 items-center gap-3 rounded-full bg-[var(--ink)] px-10 text-xl font-bold text-[var(--glow)]">
            <Icon name="play" /> Start
          </button>
        )}
        <p role="alert" className="font-bold">{begin.error?.message}</p>
      </div>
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

const Centered = ({ title, text }: { title: string; text: string }) => (
  <div className="grid gap-2 py-5 text-center">
    <h1 className="text-3xl leading-tight font-extrabold">{title}</h1>
    <p className="text-lg leading-snug">{text}</p>
  </div>
);

function Round({ icon, label, onClick, disabled }: { icon: IconName; label: string; onClick: () => void; disabled?: boolean }) {
  return (
    <button type="button" aria-label={label} disabled={disabled} onClick={onClick} className="glass grid size-13 place-items-center rounded-full disabled:opacity-40">
      <Icon name={icon} />
    </button>
  );
}

const DROPS = [40, 12, 0, 12, 40];

/** Five round pictures on a curve, with the current exercise at the top. */
function Arc({ data, index, onPick }: { data: Dashboard; index: number; onPick?: (index: number) => void }) {
  const { timeline } = data.mission;
  return (
    <div className="relative z-10 -mt-16 mb-1 grid h-33 grid-cols-5 lg:mt-0">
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
            <span className={`grid place-items-center overflow-hidden rounded-full border-3 bg-[var(--glow)] ${now ? "size-18 border-[var(--accent)]" : "size-14 border-white"}`}>
              <Figure slug={data.player.universe} exercise={item.name} moving={false} className="size-[88%]" />
            </span>
            <span className={`text-xs leading-tight ${now ? "font-bold" : ""}`}>{item.name}</span>
          </button>
        );
      })}
    </div>
  );
}

function HurtDialog({ dialog, onSkip, onStop }: { dialog: RefObject<HTMLDialogElement | null>; onSkip: () => void; onStop: () => void }) {
  const choose = (then: () => void) => () => {
    dialog.current!.close();
    then();
  };
  return (
    <dialog ref={dialog} aria-labelledby="hurt-title" className="m-auto max-w-sm rounded-3xl bg-white p-6 text-[var(--ink)] backdrop:bg-black/60">
      <h2 id="hurt-title" className="text-2xl font-extrabold">Stop. Let’s not push it.</h2>
      <p className="mt-2 leading-relaxed">
        If you have chest pain, feel faint or can’t catch your breath, call 112 now. Otherwise, take a
        breath. Stopping here is a good decision, not a failure.
      </p>
      <div className="mt-5 grid gap-2">
        <button type="button" autoFocus onClick={choose(onStop)} className="min-h-13 rounded-full bg-[var(--accent)] font-bold text-[var(--on-accent)]">
          Stop for today
        </button>
        <button type="button" onClick={choose(onSkip)} className="min-h-13 rounded-full border-2 border-[var(--ink)] font-bold">
          I’m okay, skip this exercise
        </button>
      </div>
    </dialog>
  );
}
