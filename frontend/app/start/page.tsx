"use client";

import { useQueryClient } from "@tanstack/react-query";
import { AnimatePresence, motion } from "motion/react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { CharacterForm } from "@/components/CharacterForm";
import { Portrait } from "@/components/Portrait";
import { createPlayer, type NewPlayer } from "@/lib/api";
import { WORLDS, type WorldCard } from "@/lib/worlds";
import { DISPLAY, SCENES } from "@/worlds/scenes";

export default function Start() {
  const [world, setWorld] = useState<WorldCard | null>(null);
  const router = useRouter();
  const queries = useQueryClient();

  // A link from the landing page can arrive with the universe already chosen.
  useEffect(() => {
    const slug = new URLSearchParams(window.location.search).get("world");
    const chosen = WORLDS.find((option) => option.slug === slug);
    if (chosen) setWorld(chosen);
  }, []);

  async function create(answers: Omit<NewPlayer, "universe">) {
    const dashboard = await createPlayer({ ...answers, universe: world!.slug });
    queries.setQueryData(["dashboard"], dashboard);
    router.push("/play");
  }

  return (
    <main className="min-h-dvh">
      <AnimatePresence mode="wait" initial={false}>
        {world ? (
          <motion.div
            key={world.slug}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="grid min-h-dvh md:grid-cols-[2fr_3fr]"
          >
            <WorldBanner world={world} />
            <CharacterForm world={world} onBack={() => setWorld(null)} onCreate={create} />
          </motion.div>
        ) : (
          <motion.div key="choose" exit={{ opacity: 0 }} className="mx-auto grid max-w-6xl gap-6 px-5 py-6">
            <Link href="/" className="justify-self-start text-xl font-extrabold [font-stretch:125%]">
              LEVELUP
            </Link>
            <div className="grid gap-2">
              <h1 className="text-4xl font-extrabold [font-stretch:112%] sm:text-5xl">Choose your universe</h1>
              <p className="text-lg text-ink-soft">
                You’ll train here for your whole journey, so pick the mentor you deserve.
              </p>
            </div>
            <div className="grid gap-4 md:grid-cols-3">
              {WORLDS.map((option) => {
                const Scene = SCENES[option.slug];
                return (
                  <button
                    key={option.slug}
                    type="button"
                    onClick={() => setWorld(option)}
                    className="group relative flex min-h-64 flex-col justify-end overflow-hidden rounded-lg bg-ink text-left text-white md:min-h-[32rem]"
                  >
                    <Scene className="absolute inset-0 size-full transition-transform duration-500 group-hover:scale-105" />
                    <span className="relative grid gap-1.5 bg-ink/90 p-5">
                      <span className={`text-3xl ${DISPLAY[option.slug]}`}>{option.name}</span>
                      <span className="leading-snug">{option.pitch}</span>
                      <span className="mt-1 font-bold">Your mentor: {option.mentor}</span>
                    </span>
                  </button>
                );
              })}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </main>
  );
}

function WorldBanner({ world }: { world: WorldCard }) {
  const Scene = SCENES[world.slug];
  return (
    <div className="relative h-44 overflow-hidden text-white md:sticky md:top-0 md:h-dvh">
      <Scene className="absolute inset-0 size-full" />
      <div className="absolute inset-x-0 bottom-0 flex items-center gap-4 bg-ink/90 p-4 md:p-6">
        <Portrait slug={world.slug} className="size-14 shrink-0 md:size-20" />
        <div>
          <p className={`text-xl md:text-2xl ${DISPLAY[world.slug]}`}>{world.mentor}</p>
          <p className="text-sm leading-snug md:text-base">{world.manner}</p>
        </div>
      </div>
    </div>
  );
}
