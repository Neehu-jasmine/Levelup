"use client";

import Link from "next/link";
import { Fragment } from "react";
import { FanNote } from "@/components/FanNote";
import { Developers } from "@/components/landing/Developers";
import { FeedbackNote } from "@/components/landing/FeedbackNote";
import { Hero } from "@/components/landing/Hero";
import { QuestTrail } from "@/components/landing/QuestTrail";
import { Birds, Seam } from "@/components/landing/Seam";
import { TryIt } from "@/components/landing/TryIt";
import { WorldSection } from "@/components/landing/WorldSection";
import { JourneyPreview } from "@/components/Journey";
import { WORLDS } from "@/lib/worlds";
import { t, useLanguage } from "@/lib/text";

/** Clouds catch less light in the evening skies than in the blue one. */
const DIM = [0.42, 0.8, 0.75];

export default function Landing() {
  useLanguage();
  return (
    <main className="landing-sky relative isolate overflow-x-clip">
      <QuestTrail />
      <Hero />
      <Seam front />
      <TryIt />
      {WORLDS.map((world, index) => (
        <Fragment key={world.slug}>
          <Seam dim={DIM[index]} flip={index % 2 === 0} />
          <WorldSection world={world} flip={index % 2 === 1} />
        </Fragment>
      ))}
      <Seam />
      <JourneyPreview />
      <Seam flip />
      <Rules />
      <Developers />
      <FeedbackNote />
    </main>
  );
}

function Rules() {
  return (
    <section id="rules" className="rules-sky relative overflow-hidden text-white">
      <Birds />
      <div className="mx-auto grid max-w-6xl gap-8 px-5 py-20 md:grid-cols-2">
        <div className="slate grid content-start gap-3 p-6 lg:p-8">
          <h2 className="font-pixel text-3xl leading-tight font-semibold lg:text-4xl">{t("Your excuses get no mercy")}</h2>
          <p className="text-lg leading-relaxed">
            {t("Choose how hard the jokes land, from friendly teasing to Final Boss. They go after what you did or didn’t do. Never your body, your ability or who you are.")}
          </p>
        </div>
        <div className="slate grid content-start gap-3 p-6 lg:p-8">
          <h2 className="font-pixel text-3xl leading-tight font-semibold lg:text-4xl">{t("You do")}</h2>
          <p className="text-lg leading-relaxed">
            {t("Say you’re hurt, ill or worn out and the jokes stop at once. Your mentor will tell you to rest, and mean it. LEVELUP is a game, not medical advice.")}
          </p>
        </div>
        <Link href="/start" className="gold-key justify-self-start">{t("Create your character")}</Link>
        <footer className="self-center text-white"><FanNote /></footer>
      </div>
    </section>
  );
}
