import { useCallback, useEffect, useRef, useState } from "react";
import type { Tab } from "@/components/Shell";
import type { Page } from "@/components/You";

export type View = { tab: Tab; page: Page };
const HOME: View = { tab: "home", page: "trophies" };
const TABS: Tab[] = ["home", "promise", "dreams", "journey", "train", "mentor", "you"];
const PAGES: Page[] = ["trophies", "challenges", "stats", "settings"];

/** The address ends in #train, or #you/stats, so a reload stays on the same screen. */
function read(): View {
  const [tab, page] = window.location.hash.slice(1).split("/");
  return { tab: TABS.find((item) => item === tab) ?? HOME.tab, page: PAGES.find((item) => item === page) ?? HOME.page };
}
const same = (a: View, b: View) => a.tab === b.tab && (a.tab !== "you" || a.page === b.page);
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

  const go = useCallback((tab: Tab, page: Page = HOME.page) => {
    const next = { tab, page };
    if (same(next, now.current.view)) return;
    window.history.pushState({ levelup: depth() + 1 }, "", `#${tab}${tab === "you" ? `/${page}` : ""}`);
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
