"use client";

import Link from "next/link";
import { FanNote } from "@/components/FanNote";
import { Developers } from "@/components/landing/Developers";
import { FeedbackNote } from "@/components/landing/FeedbackNote";
import { Hero } from "@/components/landing/Hero";
import { TryIt } from "@/components/landing/TryIt";
import { WorldSection } from "@/components/landing/WorldSection";
import { JourneyPreview } from "@/components/Journey";
import { WORLDS } from "@/lib/worlds";
import { t, useLanguage } from "@/lib/text";

export default function Landing() {
  useLanguage();
  return (
    <main className="overflow-x-clip bg-[#123f78]">
      <Hero />
      <TryIt />
      {WORLDS.map((world, index) => (
        <WorldSection key={world.slug} world={world} flip={index % 2 === 1} />
      ))}
      <JourneyPreview />
      <Rules />
      <Developers />
      <FeedbackNote />
    </main>
  );
}

function Rules() {
  return (
    <section className="relative overflow-hidden bg-[url(/art/sky.webp)] bg-cover bg-bottom text-white">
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
        <footer className="self-center text-[#0f2350]"><FanNote /></footer>
      </div>
    </section>
  );
}
