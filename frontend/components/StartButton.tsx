import type { MissionProps } from "./Home";
import { Icon } from "./Icon";

export function StartButton({ data, onStart, className = "rounded-full" }: MissionProps & { className?: string }) {
  if (data.mission.completed) {
    return <p className="text-lg font-bold">Done for today. You earned {data.mission.xp_earned} XP.</p>;
  }
  return (
    <button type="button" onClick={onStart} className={`flex min-h-14 w-full items-center justify-center gap-3 bg-[var(--accent)] px-6 text-xl font-bold text-[var(--on-accent)] hover:brightness-110 ${className}`}>
      <Icon name="play" className="size-5" />
      Start, {data.mission.minutes} minutes
    </button>
  );
}

export const amount = (step: { rounds: number; seconds: number }) =>
  step.rounds > 1 ? `${step.rounds} × ${step.seconds} sec` : `${step.seconds} sec`;
