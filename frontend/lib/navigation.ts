import { useCallback, useEffect, useRef, useState } from "react";
import type { Tab } from "@/components/Shell";
import type { Page as YourPage } from "@/components/You";

export type GymPage = "plan" | "visit" | "log" | "answers" | "edit" | "kit";
export type HabitPage = "daily" | "calendar";
type Page = YourPage | GymPage | HabitPage;

export type View = { tab: Tab; page: Page };
const TABS: Tab[] = ["home", "promise", "dreams", "boss", "steps", "recovery", "habits", "quests", "guild", "journey", "train", "gym", "mentor", "you"];
/** Tabs with pages of their own. The first one opens when none is named. */
const PAGES: Partial<Record<Tab, Page[]>> = {
  you: ["trophies", "stats", "settings"],
  habits: ["daily", "calendar"],
  gym: ["plan", "visit", "log", "answers", "edit", "kit"],
};
const first = (tab: Tab): Page => PAGES[tab]?.[0] ?? "trophies";

/** The address ends in #train, or #you/stats, so a reload stays on the same screen. */
function read(): View {
  const [name, page] = window.location.hash.slice(1).split("/");
  const tab = TABS.find((item) => item === name) ?? "home";
  return { tab, page: PAGES[tab]?.find((item) => item === page) ?? first(tab) };
}
const same = (a: View, b: View) => a.tab === b.tab && (!PAGES[a.tab] || a.page === b.page);
/** How many screens of the game are behind this one. */
const depth = (): number => window.history.state?.levelup ?? 0;

/**
 * Which screen of the game is open. Every change goes into the browser's history, so the back button
 * on screen and the one on the phone do the same thing. While `guard` holds a function, going back
 * calls it instead of leaving.
 */
export function useView() {
  const [view, setView] = useState(read);
  const guard = useRef<(() => void) | null>(null);
  const now = useRef({ view, depth: depth() });

  const show = useCallback((next: View) => {
    now.current = { view: next, depth: depth() };
    setView(next);
  }, []);

  const go = useCallback((tab: Tab, page: Page = first(tab)) => {
    const next = { tab, page };
    if (same(next, now.current.view)) return;
    window.history.pushState({ levelup: depth() + 1 }, "", `#${tab}${PAGES[tab] ? `/${page}` : ""}`);
    show(next);
  }, [show]);

  const leave = useCallback(() => {
    guard.current = null;
    if (depth() > 0) window.history.back();
    else go("home");
  }, [go]);

  const back = useCallback(() => (guard.current ? guard.current() : leave()), [leave]);

  useEffect(() => {
    function moved() {
      const next = read();
      if (!window.location.pathname.startsWith("/play") || same(next, now.current.view)) return;
      if (!guard.current) return show(next);
      window.history.go(now.current.depth - depth());
      guard.current();
    }
    window.addEventListener("popstate", moved);
    return () => window.removeEventListener("popstate", moved);
  }, [show]);

  return { view, go, back, leave, guard };
}
