import type { CSSProperties } from "react";
import type { Dashboard } from "@/lib/api";
import { plural, t } from "@/lib/text";
import { Icon, type IconName } from "./Icon";
import type { Tab } from "./Shell";

type Place = { tab: Tab; name: string; news: string; icon: IconName; color: string };

function places({ quests, mission, gym, recovery, guild, mentor, progress }: Dashboard): Place[] {
  const boss = guild?.boss;
  return [
    { tab: "quests", name: t("Quest Board"), news: plural(quests.stars, "{n} star", "{n} stars"), icon: "target", color: "#f0b25a" },
    { tab: "train", name: t("Training Grounds"), news: mission.completed || gym?.done_today ? t("Done for today") : t("{n} min", { n: mission.minutes }), icon: "train", color: "#ff8a5c" },
    { tab: "recovery", name: t("Recovery Lab"), news: recovery.score === null ? t("Check in") : t("{n} of 100", { n: recovery.score }), icon: "moon", color: "#7be8cf" },
    { tab: "guild", name: t("Guild Hall"), news: !boss ? t("Bring friends") : boss.beaten ? t("Monster sunk") : boss.awake ? t("Monster at {n}%", { n: Math.max(1, Math.round((boss.left / boss.health) * 100)) }) : t("Invite a friend"), icon: "journey", color: "#67b7ff" },
    { tab: "mentor", name: t("AI Mentor"), news: mentor.name, icon: "mentor", color: "#c6a0ff" },
    { tab: "you", name: t("Your Progress"), news: t("Level {n}", { n: progress.level }), icon: "chart", color: "#ffd23f" },
  ];
}

/** Every part of the game, one tap away, each in its own colour. */
export function Places({ data, onGo }: { data: Dashboard; onGo: (tab: Tab) => void }) {
  return (
    <nav aria-label={t("Places")} className="grid grid-cols-3 gap-3.5">
      {places(data).map(({ tab, name, news, icon, color }) => (
        <button key={tab} type="button" onClick={() => onGo(tab)} style={{ "--place": color } as CSSProperties} className="place grid min-w-0 content-start gap-1 p-3 text-left">
          <Icon name={icon} className="size-7 text-[var(--place)]" />
          <span className="font-pixel text-base leading-tight font-bold break-words sm:text-lg">{name}</span>
          <span className="text-sm leading-tight text-[var(--soft)]">{news}</span>
        </button>
      ))}
    </nav>
  );
}
