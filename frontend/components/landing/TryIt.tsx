"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Face, Pill } from "@/components/Choices";
import { Icon } from "@/components/Icon";
import { Mic, TypeInstead } from "@/components/Mentor";
import { Portrait } from "@/components/Portrait";
import { RoastCard } from "@/components/RoastCard";
import { SarvamSteps } from "@/components/SarvamSteps";
import type { Slug } from "@/lib/api";
import { LANGUAGES, languageOf } from "@/lib/languages";
import { useVoice } from "@/lib/voice";
import { WORLDS } from "@/lib/worlds";
import { setLanguage, t, useLanguage } from "@/lib/text";

/** Say an excuse and get a real answer, before making a character. */
export function TryIt() {
  const [universe, setUniverse] = useState<Slug>("naruto");
  const language = useLanguage();
  const { state, heard, reply, english, mode, intent, problem, steps, type, hush } = useVoice();
  const mentor = WORLDS.find((world) => world.slug === universe)!.mentor;
  const busy = state === "thinking" || state === "recording";

  useEffect(() => {
    useVoice.setState({ guest: { universe, language } });
  }, [universe, language]);
  // On a phone the suggestions sit below the answer, so bring the answer back into view.
  const answer = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (state === "thinking") answer.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [state]);
  useEffect(
    () => () => {
      hush();
      useVoice.setState({ guest: null });
    },
    [hush],
  );

  return (
    <section id="try" data-world={universe} aria-labelledby="try-title" className="!min-h-0 ![background-attachment:scroll]">
      <div className="mx-auto grid max-w-6xl gap-10 px-5 py-16 lg:grid-cols-[1fr_1.1fr] lg:gap-16 lg:px-10 lg:py-20">
        <div className="grid content-start gap-8">
          <div>
            <h2 id="try-title" className="font-pixel text-4xl leading-tight font-semibold lg:text-6xl">{t("What’s your excuse today?")}</h2>
            <p className="mt-3 text-xl leading-snug">{t("Say it or type it, no sign-up needed. Your mentor answers out loud in a few seconds. LEVELUP keeps nothing you say here.")}</p>
          </div>
          <fieldset>
            <legend className="mb-3 text-lg font-bold">{t("Who gets to hear it?")}</legend>
            <div className="grid grid-cols-3 gap-4">
              {WORLDS.map((world) => (
                <label key={world.slug} className="cursor-pointer">
                  <input type="radio" name="try-mentor" className="peer sr-only" checked={universe === world.slug} disabled={busy} onChange={() => { hush(); setUniverse(world.slug); }} />
                  <span className="chip pick grid h-full content-start justify-items-center gap-2 px-1 py-3 text-center leading-tight font-bold">
                    <Portrait slug={world.slug} className="size-16 sm:size-20" />
                    {world.mentor}
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
          <fieldset>
            <legend className="mb-3 text-lg font-bold">{t("In which language?")} <span className="font-normal">{languageOf(language).note ?? "English"}</span></legend>
            <div className="grid grid-cols-3 gap-3.5">
              {LANGUAGES.map((option) => (
                <Pill key={option.value}>
                  <input type="radio" name="try-language" className="peer sr-only" checked={language === option.value} disabled={busy} onChange={() => setLanguage(option.value)} aria-label={option.note ?? option.label} />
                  <Face>{option.label}</Face>
                </Pill>
              ))}
            </div>
          </fieldset>
        </div>

        <div className="grid grid-cols-[100%] content-start justify-items-center gap-5">
          <div ref={answer} aria-live="polite" className="slate scroll-mt-4 grid min-h-36 w-full content-center gap-3 p-6">
            {heard && <p className="text-[var(--soft)]">{t("You: {heard}", { heard })}</p>}
            {state === "thinking" && <p className="text-lg">{t("{name} is choosing words.", { name: mentor })}</p>}
            {reply && <p className="text-xl leading-snug font-medium">{reply}</p>}
            {english && <p className="text-[var(--soft)]">{t("In English: {english}", { english })}</p>}
            {!heard && !reply && !problem && state !== "thinking" && <p className="text-xl leading-snug font-medium">{t("{mentor} is waiting. Tap the microphone, say why you’re not training today, then tap again.", { mentor })}</p>}
            {problem && <p className="font-bold">{problem}</p>}
            {reply && mode === "coach" && intent === "excuse" && <RoastCard key={heard} universe={universe} mentor={mentor} excuse={heard} />}
          </div>
          {reply && mode === "coach" && (
            <Link href={`/start?world=${universe}`} className="gold-key">
              <Icon name="play" className="size-5" /> {t("Prove {mentor} wrong", { mentor })}
            </Link>
          )}
          <SarvamSteps steps={steps} open />
          <Mic />
          <div className="flex w-full flex-wrap justify-center gap-2.5">
            {languageOf(language).chips.map((chip) => (
              <button key={chip} type="button" disabled={busy} onClick={() => type(chip)} className="chip min-h-11 px-4 font-medium disabled:opacity-60">{chip}</button>
            ))}
          </div>
          <TypeInstead busy={busy} />
        </div>
      </div>
    </section>
  );
}
