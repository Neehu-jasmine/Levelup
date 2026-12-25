import type { MissionProps } from "./Home";
import { Icon } from "./Icon";
import { t } from "@/lib/text";

export function StartButton({ data, onStart }: MissionProps) {
  if (data.mission.completed) {
    return <p className="text-lg font-bold">{t("Done for today. You earned {xp} XP.", { xp: data.mission.xp_earned })}</p>;
  }
  return (
    <button type="button" onClick={onStart} className="gold-key mx-1 mb-3">
      <Icon name="play" className="size-5" />
      {t("Start, {minutes} minutes", { minutes: data.mission.minutes })}
    </button>
  );
}

export const amount = (step: { rounds: number; seconds: number }) =>
  step.rounds > 1 ? t("{rounds} × {seconds} sec", { rounds: step.rounds, seconds: step.seconds }) : t("{n} sec", { n: step.seconds });
