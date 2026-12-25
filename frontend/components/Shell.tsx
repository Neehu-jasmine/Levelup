"use client";

import type { ReactNode } from "react";
import type { Dashboard } from "@/lib/api";
import { Icon, type IconName } from "./Icon";

export type Tab = "home" | "train" | "mentor";
const TABS: { tab: Tab; icon: IconName; label: string }[] = [
  { tab: "home", icon: "home", label: "Home" },
  { tab: "train", icon: "train", label: "Train" },
  { tab: "mentor", icon: "mentor", label: "Mentor" },
];

/** One picture and one panel: stacked on a phone, side by side on a wide screen. */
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
      <div className={`relative ${tab === "home" ? "h-[52dvh]" : "h-[42dvh]"} min-h-80 overflow-hidden lg:h-dvh`}>{stage}</div>
      <div className="relative lg:h-dvh lg:overflow-y-auto">
        <div className="mx-auto w-full max-w-xl px-4 pb-32 lg:px-8 lg:pt-10">{children}</div>
      </div>
      {bar && (
        <nav aria-label="Main" className="glass fixed bottom-4 left-1/2 z-20 flex -translate-x-1/2 gap-1 rounded-full p-1.5 lg:left-[76%]">
          {TABS.map((item) => (
            <button
              key={item.tab}
              type="button"
              aria-current={item.tab === tab ? "page" : undefined}
              onClick={() => onTab(item.tab)}
              className="grid min-h-13 min-w-22 justify-items-center rounded-full px-4 py-1.5 text-sm font-bold aria-[current]:bg-[var(--accent)] aria-[current]:text-[var(--on-accent)]"
            >
              <Icon name={item.icon} />
              {item.label}
            </button>
          ))}
        </nav>
      )}
    </main>
  );
}
