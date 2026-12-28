"use client";

import { useQuery } from "@tanstack/react-query";
import { useReducedMotion } from "motion/react";
import { useEffect, useState } from "react";
import { Art } from "@/components/Art";
import { Icon } from "@/components/Icon";
import { getWall } from "@/lib/feedback";
import { languageOf } from "@/lib/languages";
import { t } from "@/lib/text";
import { FACES } from "./FeedbackNote";

const SECONDS = 6;
/** A note with more letters than this is set smaller and scrolls, so that it does not stretch all the others. */
const LONG = 260;

/** Real feedback, one note at a time. There is nothing here until the maker has picked the first one. */
export function Voices() {
  const { data: notes = [] } = useQuery({ queryKey: ["feedback", "wall"], queryFn: getWall });
  const still = useReducedMotion();
  const [at, setAt] = useState(0);
  const [stopped, setStopped] = useState(false);
  const [near, setNear] = useState(false);
  const running = !still && !stopped && !near && notes.length > 1;
  useEffect(() => {
    if (!running) return;
    const timer = setTimeout(() => setAt((at + 1) % notes.length), SECONDS * 1000);
    return () => clearTimeout(timer);
  }, [running, at, notes.length]);
  if (!notes.length) return null;
  const move = (by: number) => {
    setStopped(true);
    setAt((at + by + notes.length) % notes.length);
  };

  return (
    <section id="voices" aria-labelledby="voices-title" onPointerEnter={(event) => setNear(event.pointerType === "mouse")} onPointerLeave={() => setNear(false)} className="mx-auto max-w-2xl pt-16 text-white lg:pt-20">
      <h2 id="voices-title" className="mb-9 text-center font-pixel text-4xl leading-tight font-bold [text-shadow:0_4px_0_#2a1030] lg:text-5xl">{t("What people say")}</h2>
      {/* All notes share one place, so the page never jumps when a longer one comes. */}
      <ul className="grid">
        {notes.map((note, index) => (
          <li key={note.id} aria-hidden={index !== at} className={`voice note note-won col-start-1 row-start-1 grid content-center justify-items-center gap-4 p-6 pt-9 text-center sm:px-10 ${index === at ? "" : "voice-away"}`}>
            <Art name={FACES[note.about]} lazy className="face size-20" />
            <p
              lang={languageOf(note.language).code}
              tabIndex={note.words.length > LONG && index === at ? 0 : undefined}
              onScroll={() => setStopped(true)}
              className={`max-w-full leading-snug font-medium break-words whitespace-pre-line ${note.words.length > LONG ? "voice-long text-lg" : "text-xl sm:text-2xl"}`}
            >
              {note.words}
            </p>
            {note.name && <p className="font-pixel text-xl font-semibold">{note.name}</p>}
          </li>
        ))}
      </ul>
      {notes.length > 1 && (
        <div className="mt-8 flex items-center justify-center gap-6">
          <button type="button" onClick={() => move(-1)} aria-label={t("Previous note")} className="stone-key px-4"><Icon name="left" /></button>
          <span className="min-w-14 text-center font-pixel text-xl font-semibold tabular-nums">{at + 1} / {notes.length}</span>
          <button type="button" onClick={() => move(1)} aria-label={t("Next note")} className="stone-key px-4"><Icon name="left" className="size-6 rotate-180" /></button>
          {!still && <button type="button" onClick={() => setStopped(!stopped)} aria-label={stopped ? t("Play the slideshow") : t("Pause the slideshow")} className="stone-key px-4"><Icon name={stopped ? "play" : "pause"} /></button>}
        </div>
      )}
    </section>
  );
}
