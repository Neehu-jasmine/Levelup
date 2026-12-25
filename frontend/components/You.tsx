"use client";

import type { Dashboard } from "@/lib/api";
import { moodOf } from "@/lib/avatar";
import { AvatarFace } from "./Avatar";
import { Challenges } from "./Challenges";
import { Icon, type IconName } from "./Icon";
import { Settings } from "./Settings";
import { Stats } from "./Stats";
import { Trophies } from "./Trophies";
import { t } from "@/lib/text";

export type Page = "trophies" | "challenges" | "stats" | "settings";
const PAGES: { page: Page; icon: IconName; label: string }[] = [
  { page: "trophies", icon: "trophy", label: "Trophies" },
  { page: "challenges", icon: "target", label: "Challenges" },
  { page: "stats", icon: "chart", label: "Stats" },
  { page: "settings", icon: "settings", label: "Settings" },
];

/** The player's own corner: badges, challenges, numbers and settings. */
export function You({ data, page, onPage }: { data: Dashboard; page: Page; onPage: (page: Page) => void }) {
  const { player, progress, score } = data;
  return (
    <>
      <header className="flex items-center gap-5">
        <AvatarFace avatar={player.avatar} mood={moodOf(data)} className="size-20 sm:size-24" />
        <div className="min-w-0">
          <h1 className="font-pixel text-3xl leading-tight font-bold break-words sm:text-5xl">{player.nickname}</h1>
          <p className="mt-1 leading-snug text-[var(--soft)] sm:text-lg">{t("{rank}. {you} to you, {rival} to {name}.", { rank: progress.rank, you: score.you, rival: score.rival, name: data.mentor.name })}</p>
        </div>
      </header>
      <nav aria-label={t("Your pages")} className="mt-7 mb-9 grid grid-cols-4 gap-2.5 sm:flex sm:gap-4">
        {PAGES.map((item) => (
          <button key={item.page} type="button" aria-current={item.page === page ? "page" : undefined} onClick={() => onPage(item.page)} className="chip tab-chip grid min-h-14 content-center justify-items-center gap-0.5 px-1 font-pixel text-xs font-semibold min-[380px]:text-sm sm:flex sm:items-center sm:gap-2 sm:px-5 sm:text-lg">
            <Icon name={item.icon} className="size-5" /> {t(item.label)}
          </button>
        ))}
      </nav>
      {page === "trophies" && <Trophies data={data} />}
      {page === "challenges" && <Challenges data={data} />}
      {page === "stats" && <Stats data={data} />}
      {page === "settings" && <Settings data={data} />}
    </>
  );
}
