"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence, motion } from "motion/react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Art } from "@/components/Art";
import { AvatarFigure } from "@/components/Avatar";
import { BackButton } from "@/components/BackButton";
import { CharacterForm } from "@/components/CharacterForm";
import { Island } from "@/components/landing/Island";
import { Particles } from "@/components/landing/Particles";
import { Portrait } from "@/components/Portrait";
import { Stage } from "@/components/Stage";
import { createPlayer, getDashboard, makePromise, type NewPlayer, type Slug } from "@/lib/api";
import type { AvatarSlug } from "@/lib/avatar";
import { WORLDS, type WorldCard } from "@/lib/worlds";
import { t, useLanguage } from "@/lib/text";

const SIZES: Record<Slug, string> = {
  naruto: "w-[52%] md:w-[80%]",
  avengers: "w-[38%] md:w-[66%]",
  harry_potter: "w-[36%] md:w-[66%]",
};

export default function Start() {
  useLanguage();
  const [world, setWorld] = useState<WorldCard | null>(null);
  const [avatar, setAvatar] = useState<AvatarSlug>("headband");
  const router = useRouter();
  const queries = useQueryClient();
  // Asked under its own name, so a new visitor's "no character yet" is never shown as an error.
  const { data: before } = useQuery({ queryKey: ["before"], queryFn: () => getDashboard().catch(() => null), staleTime: 0 });
  const [again, setAgain] = useState(false);
  const atRisk = before && !before.player.login && !again ? before.player.nickname : null;

  // A link from the landing page can arrive with the universe already chosen.
  useEffect(() => {
    const slug = new URLSearchParams(window.location.search).get("world");
    const chosen = WORLDS.find((option) => option.slug === slug);
    if (chosen) setWorld(chosen);
  }, []);

  async function create(answers: Omit<NewPlayer, "universe">, resolution: string) {
    const dashboard = await createPlayer({ ...answers, universe: world!.slug });
    queries.setQueryData(["dashboard"], dashboard);
    if (resolution) {
      // The character is safe by now, so a refused promise is explained on the home screen instead.
      await makePromise({ words: resolution, by: null, training_days: answers.training_days }).then(
        (promised) => queries.setQueryData(["dashboard"], promised),
        (error: Error) => queries.setQueryData(["promise refused"], error.message),
      );
    }
    router.push("/play");
  }

  if (atRisk) return <AlreadyPlaying name={atRisk} onAgain={() => setAgain(true)} />;
  return (
    <main className="min-h-dvh">
      <AnimatePresence mode="wait" initial={false}>
        {world ? (
          <motion.div
            key={world.slug}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            data-world={world.slug}
            className="grid min-h-dvh content-start md:grid-cols-[1fr_1.1fr] md:content-stretch"
          >
            <WorldBanner world={world} avatar={avatar} />
            <CharacterForm world={world} avatar={avatar} onAvatar={setAvatar} onBack={() => setWorld(null)} onCreate={create} />
          </motion.div>
        ) : (
          <motion.div key="choose" exit={{ opacity: 0 }} className="relative min-h-dvh overflow-hidden bg-[url(/art/sky.webp)] bg-cover bg-bottom text-white">
            <Particles kind="petals" count={14} />
            <div className="relative mx-auto grid max-w-7xl gap-7 px-5 py-6 lg:px-10">
              <div className="flex items-center gap-5">
                <BackButton onClick={() => router.push("/")} />
                <Link href="/">
                  <Art name="logo" alt="LEVELUP" sizes="190px" className="h-auto w-44" />
                </Link>
              </div>
              <div className="grid gap-2">
                <h1 className="font-pixel text-4xl leading-none font-bold [text-shadow:0_4px_0_#0b1a4d] sm:text-6xl">{t("Choose your universe")}</h1>
                <p className="max-w-xl text-lg leading-snug font-medium [text-shadow:0_1px_6px_#0b1a4dcc] sm:text-xl">
                  {t("You’ll train here for your whole journey, so pick the mentor you deserve.")}
                </p>
              </div>
              <div className="grid gap-9 pb-8 md:grid-cols-3 md:gap-7">
                {WORLDS.map((option, index) => (
                  <button
                    key={option.slug}
                    type="button"
                    onClick={() => setWorld(option)}
                    style={{ backgroundImage: `url(/art/sky-${option.slug}.webp)` }}
                    className="door"
                  >
                    <span className="grid h-60 place-items-center md:h-[46svh] md:min-h-72">
                      <span className={`door-island ${SIZES[option.slug]}`}>
                        <Island name={option.slug} sizes="(min-width: 768px) 28vw, 50vw" delay={-index * 2} drop={1.15} />
                      </span>
                    </span>
                    <span className="door-words relative grid content-start gap-1.5 p-5">
                      <span className="font-pixel text-3xl font-bold">{option.name}</span>
                      <span className="leading-snug">{t(option.pitch)}</span>
                      <span className="mt-1 font-bold">{t("Your mentor: {mentor}", { mentor: option.mentor })}</span>
                    </span>
                  </button>
                ))}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </main>
  );
}

/** A second character would take the first one's place in this browser, so ask before that happens. */
function AlreadyPlaying({ name, onAgain }: { name: string; onAgain: () => void }) {
  return (
    <main className="grid min-h-dvh content-center justify-items-center bg-[url(/art/sky.webp)] bg-cover bg-bottom p-6" data-world="naruto">
      <section className="slate grid max-w-lg gap-5 p-6 text-[var(--ink)]">
        <h1 className="font-pixel text-4xl leading-none font-bold">{t("{name} is still here", { name })}</h1>
        <p className="text-lg leading-snug">{t("This browser remembers one character. If you start a new one now, {name} and everything you earned together will be lost.", { name })}</p>
        <Link href="/play" className="gold-key mx-1 justify-center">{t("Continue playing")}</Link>
        <p className="leading-snug text-[var(--soft)]">{t("To keep both, give {name} a login name in Settings first.", { name })}</p>
        <button type="button" onClick={onAgain} className="min-h-11 justify-self-start font-bold underline underline-offset-4">{t("Start again and lose {name}", { name })}</button>
      </section>
    </main>
  );
}

/** The training ground with the avatar the player has picked, and the mentor waiting for them. */
function WorldBanner({ world, avatar }: { world: WorldCard; avatar: AvatarSlug }) {
  return (
    <div className="relative h-80 overflow-hidden text-white md:sticky md:top-0 md:h-dvh">
      <Stage slug={world.slug}>
        <AvatarFigure avatar={avatar} />
      </Stage>
      <div className="plate absolute bottom-3 left-3 flex max-w-[calc(100%-1.500rem)] items-center gap-4 md:top-6 md:bottom-auto md:left-6 md:max-w-sm">
        <Portrait slug={world.slug} className="my-1.5 size-13 shrink-0 md:size-20" />
        <div>
          <p className="font-pixel text-xl leading-tight font-bold md:text-2xl">{world.mentor}</p>
          <p className="text-sm leading-snug md:text-base">{t(world.manner)}</p>
        </div>
      </div>
    </div>
  );
}
