"use client";

import { useReducedMotion } from "motion/react";
import { useEffect, useRef, useState } from "react";

/** Where the trail passes in each section: how far down it, and how far across on a laptop and on a phone. */
const WAY: Record<string, [down: number, laptop: number, phone: number][]> = {
  try: [[0, 48.3, 97], [.55, 48.3, 97], [.92, 48.3, 97]],
  naruto: [[.08, 46, 60], [.35, 48, 3], [.7, 48.5, 3], [.95, 62, 3]],
  avengers: [[.06, 70, 40], [.3, 53, 97], [.7, 52, 97], [.94, 40, 97]],
  harry_potter: [[.05, 30, 60], [.32, 47.5, 3], [.72, 48.5, 3], [.95, 70, 3]],
  journey: [[.04, 60, 40], [.1, 50, 1.8], [.24, 97.5, 1.8], [.8, 97.5, 1.8], [.97, 80, 2]],
  rules: [[.1, 50, 50], [.5, 50, 97.5], [.85, 50, 97.5]],
  developers: [[.05, 77, 97], [.2, 79, 97], [.4, 50, 97], [.8, 50, 50], [.97, 18, 3]],
  feedback: [[.1, 18, 3], [.42, 18, 3]],
};
const GAP = 40;
/** The trail is lit down to this part of the screen. */
const HEAD = 0.6;

type Dot = { x: number; y: number };

/** The way through all the worlds. It lights up as the reader comes past, behind a small star that flies ahead. */
export function QuestTrail() {
  const still = useReducedMotion();
  const box = useRef<HTMLDivElement>(null);
  const star = useRef<HTMLDivElement>(null);
  const [dots, setDots] = useState<Dot[]>([]);

  // The sections grow and shrink with the language and with what the mentor answers, so the way is measured again each time.
  useEffect(() => {
    const page = box.current!.parentElement!;
    const measure = () => {
      const next = lay(page);
      setDots((old) => (old.length === next.length && old.every((dot, i) => dot.x === next[i].x && dot.y === next[i].y) ? old : next));
    };
    const watch = new ResizeObserver(measure);
    watch.observe(page);
    return () => watch.disconnect();
  }, []);

  // Everything that moves rests while its section is off the screen, which keeps scrolling smooth on phones.
  useEffect(() => {
    const watch = new IntersectionObserver((seen) => seen.forEach(({ target, isIntersecting }) => target.classList.toggle("off-screen", !isIntersecting)), { rootMargin: "25% 0px" });
    for (const part of box.current!.parentElement!.children) if (part !== box.current) watch.observe(part);
    return () => watch.disconnect();
  }, []);

  useEffect(() => {
    if (!dots.length || still) return;
    const steps = box.current!.querySelectorAll("i");
    let [frame, at, lit] = [0, -1, 0];
    const place = () => {
      const top = window.scrollY; // the main page starts at the top of the document
      const goal = Math.max(0, dots.findLastIndex((dot) => dot.y <= top + window.innerHeight * HEAD));
      at = at < 0 || Math.abs(goal - at) > 60 ? goal : at + (goal - at) * 0.13;
      if (Math.abs(goal - at) < 0.02) at = goal;
      const [here, next] = [dots[Math.floor(at)], dots[Math.min(dots.length - 1, Math.floor(at) + 1)]];
      const part = at % 1;
      star.current!.style.transform = `translate(${here.x + (next.x - here.x) * part}px, ${here.y + (next.y - here.y) * part}px)`;
      star.current!.style.opacity = "1";
      const now = Math.floor(at) + 1;
      for (; lit < now; lit++) steps[lit].className = "lit";
      for (; lit > now; lit--) steps[lit - 1].className = "";
      frame = at === goal ? 0 : requestAnimationFrame(place);
    };
    const wake = () => { frame ||= requestAnimationFrame(place); };
    wake();
    window.addEventListener("scroll", wake, { passive: true });
    return () => {
      window.removeEventListener("scroll", wake);
      cancelAnimationFrame(frame);
    };
  }, [dots, still]);

  return (
    <div ref={box} aria-hidden className="quest-trail">
      {dots.map((dot, i) => <i key={i} style={{ left: dot.x, top: dot.y }} />)}
      <div ref={star} className="guide-star"><b /></div>
    </div>
  );
}

/** Steps at even distances along a soft curve through every point of the way. */
function lay(page: HTMLElement): Dot[] {
  const [origin, wide] = [page.getBoundingClientRect(), page.clientWidth];
  const points = Object.entries(WAY).flatMap(([id, places]) => {
    const section = page.querySelector(`#${id}`)!.getBoundingClientRect();
    return places.map(([down, laptop, phone]) => ({ x: (wide * (wide < 1024 ? phone : laptop)) / 100, y: section.top - origin.top + section.height * down }));
  });
  // It ends between the two players who look over the last note.
  const end = page.querySelector(".note-spot")!.getBoundingClientRect();
  const goal = end.top - origin.top - 130;
  while (points.at(-1)!.y > goal - 150) points.pop(); // without any notes to show, the last section is much shorter
  points.push({ x: wide / 2, y: goal });

  const dots: Dot[] = [];
  let last: Dot | undefined;
  for (let n = 0; n < points.length - 1; n++) {
    const [from, to] = [points[n], points[n + 1]];
    for (let y = from.y; y < to.y; y += 2) {
      const part = (y - from.y) / (to.y - from.y);
      const x = from.x + (to.x - from.x) * part * part * (3 - 2 * part);
      if (last && Math.hypot(x - last.x, y - last.y) < GAP) continue;
      last = { x: Math.round(x), y: Math.round(y) };
      dots.push(last);
    }
  }
  return dots;
}
