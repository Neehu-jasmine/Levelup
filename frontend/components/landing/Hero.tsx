"use client";

import { animate, motion, type MotionValue, useMotionValue, useReducedMotion, useSpring, useTransform } from "motion/react";
import Link from "next/link";
import { type CSSProperties, type MouseEvent, type PointerEvent, type ReactNode, useRef, useState } from "react";
import { Art, type ArtName } from "@/components/Art";
import { Icon } from "@/components/Icon";
import type { Slug } from "@/lib/api";
import { WORLDS, type WorldCard } from "@/lib/worlds";
import { Island } from "./Island";
import { Particles } from "./Particles";
import { t } from "@/lib/text";

type Look = { x: MotionValue<number>; y: MotionValue<number> };
const MIST: Record<Slug, string> = { naruto: "#ffc58a", avengers: "#b8ecff", harry_potter: "#dcc6ff" };
const wait = (ms: number) => new Promise((done) => setTimeout(done, ms));

/** The player's ledge, three worlds across the water, and the way into each of them. */
export function Hero() {
  const still = useReducedMotion();
  const stage = useRef<HTMLDivElement>(null);
  const [x, y] = [useMotionValue(0), useMotionValue(0)];
  const look = { x: useSpring(x, { stiffness: 45, damping: 18 }), y: useSpring(y, { stiffness: 45, damping: 18 }) };
  const [flight, setFlight] = useState<Slug | null>(null);

  function follow(event: PointerEvent) {
    if (still || event.pointerType !== "mouse") return;
    x.set(event.clientX / window.innerWidth - 0.5);
    y.set(event.clientY / window.innerHeight - 0.5);
  }

  /** Flies towards an island, through its cloud, and comes out in its part of the page. */
  async function enter(event: MouseEvent<HTMLAnchorElement>, slug: Slug) {
    if (still || event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    if (flight) return;
    const [world, all] = [event.currentTarget.getBoundingClientRect(), stage.current!.getBoundingClientRect()];
    stage.current!.style.transformOrigin = `${world.x + world.width / 2 - all.x}px ${world.y + world.height * 0.4 - all.y}px`;
    setFlight(slug);
    await animate(stage.current!, { scale: 3.4 }, { duration: 1.15, ease: [0.6, 0, 0.75, 0.4] });
    document.getElementById(slug)!.scrollIntoView({ behavior: "instant" });
    history.replaceState(history.state, "", `#${slug}`);
    await wait(120);
    setFlight(null);
    stage.current!.style.transform = "";
  }

  return (
    <section onPointerMove={follow} className="hero relative isolate overflow-clip bg-[#1f5da6] text-white">
      <div ref={stage} className="absolute inset-0 will-change-transform">
        <Backdrop look={look} />
        <Layer look={look} depth={13} label={t("The three universes")}>
          {WORLDS.map((world, index) => (
            <Place key={world.slug} world={world} index={index} onEnter={enter} />
          ))}
        </Layer>
        <Layer look={look} depth={19}>
          <Drift name="cloud-1" className="hero-cloud-near" seconds={170} delay={-74} />
          <div className="mist hero-mist-near" />
        </Layer>
        <Layer look={look} depth={34}>
          <Art name="tree" sizes="30vw" className="hero-tree absolute h-auto max-w-none" />
          <Art name="ledge" sizes="(min-width: 900px) 95vw, 220vw" className="hero-ledge absolute h-auto max-w-none" />
        </Layer>
        <Particles kind="petals" count={18} />
        <div aria-hidden className="sunrays absolute inset-0" />
      </div>

      <div className={`hero-words relative z-10 transition-opacity duration-300 ${flight ? "opacity-0" : ""}`}>
        <h1 className="grid gap-[calc(var(--u)*18)]">
          <Art name="logo" alt="LEVELUP" sizes="(min-width: 900px) 33vw, 90vw" className="hero-logo h-auto max-w-full" />
          <span className="hero-line font-pixel leading-none font-semibold text-balance">{t("Your real life is your main quest.")}</span>
        </h1>
        <p className="hero-text">
          {t("Say your excuse out loud, in English, Hinglish or ten Indian languages. Your mentor will tear it apart, then get you moving.")}
        </p>
        <div className="grid justify-items-start gap-5">
          <Link href="/start" className="gold-key">
            <svg viewBox="0 0 11 11" className="size-5" fill="currentColor" shapeRendering="crispEdges" aria-hidden>
              <path d="M8 0h3v3h-1v1H9v1H8v1H7v1H6v1h1v1H6v1H5V9H4V8H3v1H2v1H1v1H0v-1h1V9h1V8h1V7H2V6h1V5h1v1h1V5h1V4h1V3h1V1z" />
            </svg>
            {t("Create your character")}
          </Link>
          <div className="mt-1.5 grid justify-items-start gap-3.5">
            <div className="flex gap-x-5">
              <a href="#try" className="stone-key text-center leading-tight">{t("Roast me now")}</a>
              <Link href="/how-to-play" className="stone-key text-center leading-tight">
                <Icon name="play" className="size-5 shrink-0" />
                {t("Demo video")}
              </Link>
            </div>
            <Link href="/play" className="hero-continue min-h-9 content-center font-pixel leading-tight font-semibold underline decoration-2 underline-offset-6">
              {t("Continue playing")}
            </Link>
          </div>
        </div>
      </div>

      <motion.div
        aria-hidden
        className="pointer-events-none fixed inset-0 z-50"
        style={{ background: flight ? `radial-gradient(circle, #ffffff, ${MIST[flight]})` : "#fff" }}
        initial={false}
        animate={{ opacity: flight ? 1 : 0 }}
        transition={flight ? { duration: 0.6, delay: 0.55, ease: "easeIn" } : { duration: 0.9, ease: "easeOut" }}
      />
    </section>
  );
}

/** Nearer things move further when the mouse moves, which is what gives the picture its depth. */
function Layer({ look, depth, label, children }: { look: Look; depth: number; label?: string; children: ReactNode }) {
  const x = useTransform(look.x, (v) => v * -depth * 2);
  const y = useTransform(look.y, (v) => v * -depth);
  return (
    <motion.div role={label ? "navigation" : undefined} aria-label={label} aria-hidden={label ? undefined : true} style={{ x, y }} className="pointer-events-none absolute inset-0">
      {children}
    </motion.div>
  );
}

function Backdrop({ look }: { look: Look }) {
  return (
    <>
      <div aria-hidden className="absolute inset-0 bg-[url(/art/sky.webp)] bg-cover bg-bottom" />
      <Layer look={look} depth={3}>
        <Art name="sun" className="hero-sun absolute h-auto max-w-none" />
        <Drift name="cloud-3" className="hero-cloud-far opacity-80" seconds={320} delay={-190} />
      </Layer>
      <Layer look={look} depth={4}>
        <div className="hero-sea absolute inset-x-[-4%] bg-[url(/art/sea.webp)] bg-[length:100%_100%]">
          {WORLDS.map(({ slug }) => (
            <span key={slug} className={`hero-reflection hero-reflection-${slug} absolute`}>
              <Art name={slug} sizes="15vw" className="h-auto w-full" />
            </span>
          ))}
        </div>
        <div className="mist hero-mist-far" />
      </Layer>
      <Layer look={look} depth={7}>
        {(["islet-4", "islet-3", "islet-2", "islet-1"] as const).map((name, i) => (
          <div key={name} className={`hero-${name} absolute`}>
            <Island name={name} delay={-i * 2.3} drop={1.6} />
          </div>
        ))}
        <Drift name="cloud-2" className="hero-cloud-mid opacity-90" seconds={240} delay={-60} />
      </Layer>
    </>
  );
}

function Drift({ name, className, seconds, delay }: { name: ArtName; className: string; seconds: number; delay: number }) {
  return (
    <span className={`sail absolute ${className}`} style={{ animationDuration: `${seconds}s`, animationDelay: `${delay}s` }}>
      <Art name={name} sizes="40vw" className="h-auto w-full" />
    </span>
  );
}

const DROPS: Record<Slug, number> = { naruto: 2.15, avengers: 1.52, harry_potter: 1.0 };

function Place({ world, index, onEnter }: {
  world: WorldCard;
  index: number;
  onEnter: (event: MouseEvent<HTMLAnchorElement>, slug: Slug) => void;
}) {
  return (
    <a
      href={`#${world.slug}`}
      onClick={(event) => onEnter(event, world.slug)}
      style={{ "--mist": MIST[world.slug] } as CSSProperties}
      className={`place hero-${world.slug} pointer-events-auto absolute block`}
    >
      <span className="place-lift block">
        <Island name={world.slug} sizes="(min-width: 900px) 30vw, 56vw" delay={-index * 2.7} drop={DROPS[world.slug]} />
      </span>
      <span className="nameplate absolute left-1/2 font-pixel font-semibold whitespace-nowrap">{world.name}</span>
    </a>
  );
}
