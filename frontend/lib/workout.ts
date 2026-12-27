"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { TimelineStep } from "./api";
import { beep } from "./sound";

type Clock = { index: number; phase: "work" | "rest"; left: number };

/** Runs through a mission's timeline. Only time spent with the clock running counts as active. */
export function useWorkout(timeline: TimelineStep[], muted: boolean, onEnd: () => void) {
  const [clock, setClock] = useState<Clock>({ index: 0, phase: "work", left: timeline[0].seconds });
  const [running, setRunning] = useState(false);
  const active = useRef(0);
  const worked = useRef<number[]>([]); // seconds of real work on each step
  const clockNow = useRef(clock);
  const latest = useRef({ muted, onEnd });
  latest.current = { muted, onEnd };

  const show = useCallback((next: Clock) => {
    clockNow.current = next;
    setClock(next);
  }, []);

  const advance = useCallback(() => {
    const { index, phase } = clockNow.current;
    const step = timeline[index];
    const say = (pitch: number) => !latest.current.muted && beep(pitch);
    if (phase === "work" && step.rest > 0) {
      say(440);
      show({ index, phase: "rest", left: step.rest });
    } else if (index + 1 < timeline.length) {
      say(880);
      show({ index: index + 1, phase: "work", left: timeline[index + 1].seconds });
    } else {
      say(1175);
      setRunning(false);
      latest.current.onEnd();
    }
  }, [timeline, show]);

  useEffect(() => {
    if (!running) return;
    // Phones slow timers in the background, so count real time rather than ticks.
    let last = performance.now();
    let spare = 0;
    const timer = setInterval(() => {
      const now = performance.now();
      spare += (now - last) / 1000;
      last = now;
      while (spare >= 1) {
        spare -= 1;
        active.current += 1;
        const { left, ...rest } = clockNow.current;
        if (rest.phase === "work") worked.current[rest.index] = (worked.current[rest.index] ?? 0) + 1;
        if (left > 1) show({ ...rest, left: left - 1 });
        else {
          advance();
          if (spare > 5) spare = 0;
        }
      }
    }, 200);
    return () => clearInterval(timer);
  }, [running, advance, show]);

  const jump = (index: number) => {
    if (index < 0 || index >= timeline.length) return;
    show({ index, phase: "work", left: timeline[index].seconds });
  };
  const extend = (seconds: number) => show({ ...clockNow.current, left: clockNow.current.left + seconds });
  /** Steps done for at least half their time. */
  const finishedSteps = () =>
    timeline.flatMap((step, index) => ((worked.current[index] ?? 0) * 2 >= step.seconds ? [index] : []));
  return { ...clock, finishedSteps, step: timeline[clock.index], running, setRunning, jump, extend, active };
}
