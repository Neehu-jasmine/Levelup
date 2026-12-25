import type { MissionProps } from "./Home";
import { Icon } from "./Icon";

export function StartButton({ data, onStart }: MissionProps) {
  if (data.mission.completed) {
    return <p className="text-lg font-bold">Done for today. You earned {data.mission.xp_earned} XP.</p>;
  }
  return (
    <button type="button" onClick={onStart} className="gold-key mx-1 mb-3">
      <Icon name="play" className="size-5" />
      Start, {data.mission.minutes} minutes
    </button>
  );
}

export const amount = (step: { rounds: number; seconds: number }) =>
  step.rounds > 1 ? `${step.rounds} × ${step.seconds} sec` : `${step.seconds} sec`;
