"use client";

import { motion, useReducedMotion, useScroll, useSpring, useTransform } from "motion/react";
import Link from "next/link";
import { useRef } from "react";
import { Art, type ArtName } from "@/components/Art";
import { SampleButton } from "@/components/SampleButton";
import type { Slug } from "@/lib/api";
import type { WorldCard } from "@/lib/worlds";
import { Island } from "./Island";
import { Particles } from "./Particles";
import { Lanterns, ShootingStars } from "./Seam";
import { languageName, t } from "@/lib/text";

const LOOK: Record<Slug, { mentor: ArtName; accent: string; air: "leaves" | "sparks" | "motes"; sky: string }> = {
  naruto: { mentor: "goro", accent: "#ffd56b", air: "leaves", sky: "sky-naruto" },
  avengers: { mentor: "vanta", accent: "#7fdcff", air: "sparks", sky: "sky-avengers" },
  harry_potter: { mentor: "quill", accent: "#ffd98a", air: "motes", sky: "sky-harry_potter" },
};

/** One universe up close: its island, its mentor and the way in. */
export function WorldSection({ world, flip }: { world: WorldCard; flip: boolean }) {
  const { mentor, accent, air, sky } = LOOK[world.slug];
  const section = useRef<HTMLElement>(null);
  const still = useReducedMotion();
  const { scrollYProgress } = useScroll({ target: section, offset: ["start end", "end start"] });
  const eased = useSpring(scrollYProgress, { stiffness: 80, damping: 24 });
  // The cloud is nearer than the island, so it travels further as the page scrolls. Phones have less room to move in.
  const islandY = useTransform(eased, (v) => (still ? "0px" : `calc(var(--swing) * ${0.5 - v})`));
  const cloudY = useTransform(eased, (v) => (still ? "0px" : `calc(var(--swing) * ${(0.5 - v) * 1.9})`));
  return (
    <section ref={section} id={world.slug} className={`world-sky relative overflow-x-clip text-white ${sky}`}>
      {world.slug === "naruto" ? <Lanterns /> : <ShootingStars />}
      <Particles kind={air} count={20} />
      <div className="relative mx-auto grid max-w-7xl items-center gap-6 px-5 pt-16 pb-24 lg:min-h-svh lg:grid-cols-2 lg:gap-14 lg:px-10 lg:py-20">
        <div className={`relative mx-auto mb-6 w-[78%] max-w-[17rem] [--swing:30px] lg:mb-0 lg:[--swing:180px] lg:w-full lg:max-w-[min(30rem,52svh)] ${flip ? "lg:order-2" : ""}`}>
          <motion.div style={{ y: islandY }}>
            <Island name={world.slug} sizes="(min-width: 1024px) 480px, 272px" drop={1.12} lazy />
          </motion.div>
          <motion.div aria-hidden style={{ y: cloudY }} className="pointer-events-none absolute inset-x-[-28%] bottom-[-6%] lg:bottom-[-2%]">
            <Art name="cloud-1" sizes="50vw" lazy className="h-auto w-full" />
          </motion.div>
        </div>
        <div className="relative grid gap-5">
          <h2 className="font-pixel text-5xl leading-none font-semibold [text-shadow:0_5px_0_#0b1238cc] lg:text-7xl" style={{ color: accent }}>{world.name}</h2>
          <p className="max-w-lg text-xl leading-snug font-medium [text-shadow:0_1px_8px_#0b123899] lg:text-2xl">{t(world.pitch)}</p>
          <div className="slate mt-20 p-5 lg:mt-24 lg:p-7">
            <div className="flex items-end gap-4">
              <Art name={mentor} lazy className="-mt-24 -ml-2 h-auto w-32 shrink-0 lg:-mt-36 lg:w-52" />
              <div className="pb-1">
                <h3 className="font-pixel text-2xl leading-tight font-semibold lg:text-3xl">{world.mentor}</h3>
                <p className="leading-snug">{t(world.manner)}</p>
              </div>
            </div>
            <p lang={world.sample.lang} className="mt-4 text-xl leading-snug font-medium">{world.sample.text}</p>
            <div className="mt-6 flex flex-wrap gap-4">
              <SampleButton slug={world.slug} mentor={world.mentor} language={languageName(world.sample.lang)} className="stone-key" />
              <Link href={`/start?world=${world.slug}`} className="gold-key gold-key-small">{t("Enter this world")}</Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
