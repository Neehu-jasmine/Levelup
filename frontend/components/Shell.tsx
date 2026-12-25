"use client";

import type { ReactNode } from "react";
import type { Dashboard } from "@/lib/api";
import { Icon, type IconName } from "./Icon";
import { Corners } from "./Journey";
import { Stage } from "./Stage";

export type Tab = "home" | "journey" | "train" | "mentor";
const TABS: { tab: Tab; icon: IconName; label: string }[] = [
  { tab: "home", icon: "home", label: "Home" },
  { tab: "journey", icon: "journey", label: "Journey" },
  { tab: "train", icon: "train", label: "Train" },
  { tab: "mentor", icon: "mentor", label: "Mentor" },
];

/** The training ground and one panel: stacked on a phone, side by side on a wide screen. */
export function Shell({ data, tab, onTab, stage, children, bar = true }: {
  data: Dashboard;
  tab: Tab;
  onTab: (tab: Tab) => void;
  stage: ReactNode;
  children: ReactNode;
  bar?: boolean;
}) {
  return (
    <main data-world={data.player.universe} className="lg:grid lg:h-dvh lg:grid-cols-[1.1fr_1fr] lg:overflow-hidden">
      <div className={`relative ${tab === "home" ? "h-[52dvh]" : "h-[37dvh]"} min-h-72 overflow-hidden lg:h-dvh`}>
        <Stage slug={data.player.universe}>{stage}</Stage>
      </div>
      <div className="relative lg:h-dvh lg:overflow-y-auto">
        <div className="mx-auto w-full max-w-xl px-4 pb-32 lg:px-8 lg:pt-10">{children}</div>
      </div>
      {bar && <TabBar tab={tab} onTab={onTab} className="lg:left-[76%]" />}
    </main>
  );
}

/** One wide sheet of paper instead of the training ground. */
export function PaperShell({ data, tab, onTab, children }: { data: Dashboard; tab: Tab; onTab: (tab: Tab) => void; children: ReactNode }) {
  return (
    <main data-world={data.player.universe} className="paper-world relative">
      <Corners />
      {children}
      <TabBar tab={tab} onTab={onTab} />
    </main>
  );
}

function TabBar({ tab, onTab, className = "" }: { tab: Tab; onTab: (tab: Tab) => void; className?: string }) {
  return (
    <nav aria-label="Main" className={`slate fixed bottom-4 left-1/2 z-20 flex -translate-x-1/2 gap-1 p-2.5 ${className}`}>
      {TABS.map((item) => (
        <button
          key={item.tab}
          type="button"
          aria-current={item.tab === tab ? "page" : undefined}
          onClick={() => onTab(item.tab)}
          className="tab grid min-h-13 w-19 content-center justify-items-center gap-0.5 font-pixel text-sm font-semibold sm:w-22"
        >
          <Icon name={item.icon} />
          {item.label}
        </button>
      ))}
    </nav>
  );
}
