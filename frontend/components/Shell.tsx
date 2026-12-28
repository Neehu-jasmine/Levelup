"use client";

import type { ReactNode } from "react";
import type { Dashboard } from "@/lib/api";
import { BackButton } from "./BackButton";
import { Icon, type IconName } from "./Icon";
import { Corners } from "./Journey";
import { Stage } from "./Stage";
import { t } from "@/lib/text";

export type Tab = "home" | "promise" | "dreams" | "boss" | "steps" | "recovery" | "habits" | "quests" | "guild" | "journey" | "train" | "gym" | "mentor" | "you";
const TABS: { tab: Tab; icon: IconName; label: string }[] = [
  { tab: "home", icon: "home", label: "Home" },
  { tab: "journey", icon: "journey", label: "Journey" },
  { tab: "train", icon: "train", label: "Train" },
  { tab: "mentor", icon: "mentor", label: "Mentor" },
  { tab: "you", icon: "you", label: "You" },
];

/** Screens without a tab of their own. */
const OPENED_FROM: Partial<Record<Tab, Tab>> = { promise: "home", dreams: "home", boss: "home", steps: "home", recovery: "home", habits: "home", quests: "home", guild: "home", gym: "train" };

/** The training ground and one panel: stacked on a phone, side by side on a wide screen. */
export function Shell({ data, tab, onTab, onBack, stage, children, bar = true, look }: {
  data: Dashboard;
  tab: Tab;
  onTab: (tab: Tab) => void;
  onBack?: () => void;
  stage: ReactNode;
  children: ReactNode;
  bar?: boolean;
  /** Workouts are drawn as a comic page. */
  look?: "comic";
}) {
  return (
    <main data-world={data.player.universe} data-look={look} className="lg:grid lg:h-dvh lg:grid-cols-[1.1fr_1fr] lg:overflow-hidden">
      <div className={`relative ${tab === "home" || tab === "dreams" || tab === "boss" ? "h-[52dvh]" : "h-[37dvh]"} min-h-72 overflow-hidden lg:h-dvh ${onBack ? "with-back" : ""}`}>
        <Stage slug={data.player.universe}>{stage}</Stage>
        {onBack && <BackButton onClick={onBack} className="absolute top-4 left-4 z-10 lg:top-8 lg:left-8" />}
      </div>
      <div className="relative lg:h-dvh lg:overflow-y-auto">
        <div className="mx-auto w-full max-w-xl px-4 pb-32 lg:px-8 lg:pt-10">{children}</div>
      </div>
      {bar && <TabBar tab={tab} onTab={onTab} className="lg:left-[76%]" />}
    </main>
  );
}

/** One wide sheet of paper instead of the training ground. */
export function PaperShell({ data, tab, onTab, onBack, children }: { data: Dashboard; tab: Tab; onTab: (tab: Tab) => void; onBack: () => void; children: ReactNode }) {
  return (
    <main data-world={data.player.universe} className="paper-world relative">
      <Corners />
      <div className="relative z-10 mx-auto max-w-7xl px-5 pt-5 lg:px-10"><BackButton onClick={onBack} /></div>
      {children}
      <TabBar tab={tab} onTab={onTab} />
    </main>
  );
}

/** The training ground's colours across the whole screen, without the ground itself. */
export function WideShell({ data, tab, onTab, onBack, children }: { data: Dashboard; tab: Tab; onTab: (tab: Tab) => void; onBack: () => void; children: ReactNode }) {
  return (
    <main data-world={data.player.universe} className="relative">
      <div className="mx-auto max-w-6xl px-4 pt-5 pb-36 lg:px-10 lg:pt-8">
        <BackButton onClick={onBack} className="mb-6" />
        {children}
      </div>
      <TabBar tab={tab} onTab={onTab} />
    </main>
  );
}

export function TabBar({ tab, onTab, className = "" }: { tab: Tab; onTab: (tab: Tab) => void; className?: string }) {
  return (
    <nav aria-label={t("Main")} className={`slate fixed bottom-4 left-1/2 z-20 flex -translate-x-1/2 gap-0.5 p-2 sm:gap-1 sm:p-2.5 ${className}`}>
      {TABS.map((item) => (
        <button
          key={item.tab}
          type="button"
          aria-current={item.tab === (OPENED_FROM[tab] ?? tab) ? "page" : undefined}
          onClick={() => onTab(item.tab)}
          className="tab grid min-h-13 w-[clamp(3.500rem,17.500vw,4.750rem)] content-center justify-items-center gap-0.5 font-pixel text-sm font-semibold sm:w-22"
        >
          <Icon name={item.icon} />
          {t(item.label)}
        </button>
      ))}
    </nav>
  );
}
