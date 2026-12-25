"use client";

import { useEffect, useRef, useState } from "react";
import { t } from "@/lib/text";

let playing: HTMLAudioElement | null = null;

/** Plays a recorded line from a mentor. Starting one stops any other. */
export function SampleButton({ slug, mentor, language, className }: {
  slug: string;
  mentor: string;
  language: string;
  className: string;
}) {
  const audio = useRef<HTMLAudioElement>(null);
  const [on, setOn] = useState(false);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    const element = audio.current;
    return () => element?.pause();
  }, []);

  function toggle() {
    const element = audio.current!;
    if (on) return element.pause();
    if (playing !== element) playing?.pause();
    playing = element;
    element.currentTime = 0;
    element.play().catch(() => setFailed(true));
  }

  return (
    <>
      <button type="button" onClick={toggle} className={className}>
        <svg viewBox="0 0 16 16" className="size-4 shrink-0" fill="currentColor" aria-hidden>
          {on ? <path d="M3 2h4v12H3zM9 2h4v12H9z" /> : <path d="M3 1.500v13l11-6.500z" />}
        </svg>
        {failed ? t("Sound unavailable") : on ? t("Stop") : t("Hear {mentor} in {language}", { mentor, language })}
      </button>
      <audio
        ref={audio}
        src={`/voices/${slug}.mp3`}
        preload="none"
        onPlay={() => setOn(true)}
        onPause={() => setOn(false)}
        onEnded={() => setOn(false)}
      />
    </>
  );
}
