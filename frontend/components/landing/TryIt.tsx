"use client";

import Link from "next/link";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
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
import { NightStars, ShootingStars } from "./Seam";
import { Dare, DARE_SECONDS } from "./Dare";

/** Say an excuse and get a real answer, before making a character. */
export function TryIt() {
  const [universe, setUniverse] = useState<Slug>("naruto");
  const language = useLanguage();
  const { state, heard, reply, english, mode, intent, problem, steps, type, hush, wake, celebrate } = useVoice();
  const [daring, setDaring] = useState(false);
  const [unwell, setUnwell] = useState(false); // somebody who said they are hurt is not dared again
  const won = intent === "win";
  const mentor = WORLDS.find((world) => world.slug === universe)!.mentor;
  const busy = state === "thinking" || state === "recording" || daring;

  // Before the page can be tapped, or a very quick tap is taken for a player who is not signed in.
  useLayoutEffect(() => {
    useVoice.setState({ guest: { universe, language } });
  }, [universe, language]);
  useEffect(() => {
    if (mode && mode !== "coach") setUnwell(true);
  }, [mode]);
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
    <section id="try" data-world={universe} aria-labelledby="try-title" className="try-sky relative !min-h-0 overflow-hidden ![background:none]">
      <NightStars />
      <ShootingStars count={2} />
      <div className="relative mx-auto grid max-w-6xl grid-cols-[100%] gap-6 px-5 py-9 lg:grid-cols-[1fr_1.1fr] lg:gap-16 lg:px-10 lg:py-20">
        <div className="contents content-start gap-8 lg:grid">
          <div className="order-1">
            <h2 id="try-title" className="font-pixel text-4xl leading-tight font-semibold lg:text-6xl">{t("What’s your excuse today?")}</h2>
            <p className="mt-2 text-lg leading-snug lg:mt-3 lg:text-xl">{t("Say it or type it, no sign-up needed. Your mentor answers out loud in a few seconds. LEVELUP keeps nothing you say here.")}</p>
          </div>
          <fieldset className="order-2">
            <legend className="mb-3 text-lg font-bold">{t("Who gets to hear it?")}</legend>
            <div className="grid grid-cols-3 gap-4">
              {WORLDS.map((world) => (
                <label key={world.slug} className="cursor-pointer">
                  <input type="radio" name="try-mentor" className="peer sr-only" checked={universe === world.slug} disabled={busy} onChange={() => { hush(); setUniverse(world.slug); }} />
                  <span className="chip pick grid h-full content-start justify-items-center gap-2 px-1 py-3 text-center leading-tight font-bold">
                    <Portrait slug={world.slug} className="size-13 sm:size-20" />
                    {world.mentor}
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
          {/* On a phone the languages are one row to swipe, so that the microphone is on the first screen. */}
          <fieldset className="order-3 min-w-0">
            <legend className="mb-3 text-lg font-bold">{t("In which language?")} <span className="font-normal">{languageOf(language).note ?? "English"}</span></legend>
            <div className="relative -mx-5 flex gap-3.5 overflow-x-auto px-6 py-1 whitespace-nowrap [scrollbar-width:none] lg:mx-0 lg:grid lg:grid-cols-3 lg:p-0">
              {LANGUAGES.map((option) => (
                <Pill key={option.value}>
                  <input type="radio" name="try-language" className="peer sr-only" checked={language === option.value} disabled={busy} onChange={() => setLanguage(option.value)} aria-label={option.note ?? option.label} />
                  <Face>{option.label}</Face>
                </Pill>
              ))}
            </div>
          </fieldset>
        </div>

        <div className="grid grid-cols-[100%] order-4 content-start justify-items-center gap-5">
          <div ref={answer} aria-live="polite" className="slate scroll-mt-4 grid w-full content-center gap-3 p-4 lg:min-h-36 lg:p-6">
            {heard && <p className="text-[var(--soft)]">{t("You: {heard}", { heard })}</p>}
            {state === "thinking" && <p className="text-lg">{t("{name} is choosing words.", { name: mentor })}</p>}
            {reply && <p className="text-xl leading-snug font-medium">{reply}</p>}
            {english && <p className="text-[var(--soft)]">{t("In English: {english}", { english })}</p>}
            {!heard && !reply && !problem && state !== "thinking" && <p className="text-lg leading-snug font-medium lg:text-xl">{t("{mentor} is waiting. Tap the microphone, say why you’re not training today, then tap again.", { mentor })}</p>}
            {problem && <p className="font-bold">{problem}</p>}
            {reply && mode === "coach" && intent === "excuse" && <RoastCard key={heard} universe={universe} mentor={mentor} excuse={heard} />}
          </div>
          {daring && (
            <Dare universe={universe} onDone={() => { setDaring(false); void celebrate(); }} onHurt={() => setUnwell(true)} onLeave={() => setDaring(false)} />
          )}
          {reply && mode === "coach" && !daring && (
            <div className="mb-2 flex w-full flex-wrap justify-center gap-x-6 gap-y-6">
              {!won && !unwell && (
                <button type="button" disabled={busy} onClick={() => { wake(); setDaring(true); }} className="gold-key">
                  <Icon name="play" className="size-5" /> {t("Prove it. {n} seconds", { n: DARE_SECONDS })}
                </button>
              )}
              <Link href={`/start?world=${universe}`} className={won || unwell ? "gold-key" : "stone-key"}>{t("Create your character")}</Link>
            </div>
          )}
          {!daring && (
            <>
              <SarvamSteps steps={steps} open />
              <Mic />
              <div className="flex w-full flex-wrap justify-center gap-2.5">
                {languageOf(language).chips.map((chip) => (
                  <button key={chip} type="button" disabled={busy} onClick={() => type(chip)} className="chip min-h-11 px-4 font-medium disabled:opacity-60">{chip}</button>
                ))}
              </div>
              <TypeInstead busy={busy} />
            </>
          )}
        </div>
      </div>
    </section>
  );
}
