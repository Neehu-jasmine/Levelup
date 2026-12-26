"use client";

import { useCallback, useEffect, useRef } from "react";
import { coachLine, type TimelineStep } from "./api";
import { SILENCE } from "./voice";

/** The mentor's voice during a workout: each exercise the first time it comes up, and a word at half-time. */
export function useCoach(timeline: TimelineStep[], muted: boolean) {
  const audio = useRef<HTMLAudioElement | null>(null);
  const clips = useRef(new Map<string, Promise<string | null>>());
  const said = useRef(new Set<string>());

  const clip = useCallback((line: string) => {
    // A missing voice must never stop a workout: the words are on the screen.
    const found = clips.current.get(line) ?? coachLine(line).then(URL.createObjectURL, () => null);
    clips.current.set(line, found);
    return found;
  }, []);

  useEffect(() => {
    const kept = clips.current;
    void clip(timeline[0].line);
    return () => {
      audio.current?.pause();
      for (const url of kept.values()) void url.then((found) => found && URL.revokeObjectURL(found));
      kept.clear();
    };
  }, [timeline, clip]);

  const mutedNow = useRef(muted);
  useEffect(() => {
    mutedNow.current = muted;
    if (muted) audio.current?.pause();
  }, [muted]);

  /** Call inside the tap that starts the workout, or Safari keeps the voice silent. */
  const warmUp = useCallback(() => {
    audio.current ??= new Audio();
    audio.current.src = SILENCE;
    audio.current.play().catch(() => {});
    void (async () => {
      for (const line of [...new Set(timeline.map((step) => step.line)), "halfway", "last"]) await clip(line);
    })();
  }, [timeline, clip]);

  /** Says each line once in a workout. */
  const say = useCallback(
    async (line: string) => {
      if (mutedNow.current || said.current.has(line)) return;
      said.current.add(line);
      const url = await clip(line);
      const speaker = audio.current;
      if (!url || !speaker || mutedNow.current) return;
      speaker.src = url;
      speaker.play().catch(() => {});
    },
    [clip],
  );

  const hush = useCallback(() => audio.current?.pause(), []);
  const talking = useCallback(() => Boolean(audio.current && !audio.current.paused), []);
  return { warmUp, say, hush, talking };
}
