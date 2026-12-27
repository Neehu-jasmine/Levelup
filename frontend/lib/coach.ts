"use client";

import { useCallback, useEffect, useRef } from "react";
import { coachLine, type TimelineStep } from "./api";
import { SILENCE } from "./voice";

/** The recording that only announces an exercise. */
export const nameOf = (line: string) => `${line}-name`;

/** The mentor's voice during a workout. With `namesFirst`, how to do an exercise is only fetched when somebody asks. */
export function useCoach(timeline: TimelineStep[], muted: boolean, namesFirst = false) {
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
    void clip(namesFirst ? nameOf(timeline[0].line) : timeline[0].line);
    return () => {
      audio.current?.pause();
      for (const url of kept.values()) void url.then((found) => found && URL.revokeObjectURL(found));
      kept.clear();
    };
  }, [timeline, clip, namesFirst]);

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
      for (const line of [...new Set(timeline.map((step) => (namesFirst ? nameOf(step.line) : step.line))), "halfway", "last"]) await clip(line);
    })();
  }, [timeline, clip, namesFirst]);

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

  /** Says how to do an exercise, as often as somebody asks. */
  const explain = useCallback(
    (line: string) => {
      said.current.delete(line);
      return say(line);
    },
    [say],
  );

  /** Says a line and waits until it is over, or was cut short. */
  const tell = useCallback(
    async (line: string) => {
      await explain(line);
      const speaker = audio.current;
      if (!speaker || speaker.paused || speaker.error) return;
      await new Promise((over) => {
        speaker.addEventListener("pause", over, { once: true });
        speaker.addEventListener("error", over, { once: true });
      });
    },
    [explain],
  );

  const hush = useCallback(() => audio.current?.pause(), []);
  // A recording that can't be played never pauses either, and must not keep the microphone waiting.
  const talking = useCallback(() => Boolean(audio.current && !audio.current.paused && !audio.current.error), []);
  return { warmUp, say, explain, tell, hush, talking };
}
