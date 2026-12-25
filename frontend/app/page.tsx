import Link from "next/link";
import { Art, type ArtName } from "@/components/Art";
import { FanNote } from "@/components/FanNote";
import { SampleButton } from "@/components/SampleButton";
import type { Slug } from "@/lib/api";
import { WORLDS, type WorldCard } from "@/lib/worlds";

const LOOK: Record<Slug, { mentor: ArtName; text: string; accent: string }> = {
  naruto: { mentor: "goro", text: "#fff3d6", accent: "#ffd15c" },
  avengers: { mentor: "vanta", text: "#eef6fa", accent: "#ffb62e" },
  harry_potter: { mentor: "quill", text: "#fff3d6", accent: "#ffcf6b" },
};

export default function Landing() {
  return (
    <main className="overflow-x-clip bg-night text-cream">
      <Opening />
      {WORLDS.map((world, index) => (
        <World key={world.slug} world={world} flip={index % 2 === 1} />
      ))}
      <Rules />
    </main>
  );
}

/** A real terrace in a real city, with three worlds waiting above it. */
function Opening() {
  return (
    <section className="sky relative flex min-h-[58rem] flex-col overflow-hidden lg:h-svh lg:min-h-[47rem]">
      <div aria-hidden className="stars absolute inset-x-0 top-0 h-1/2" />
      <div aria-hidden className="absolute inset-0">
        <Cloud name="cloud-3" className="top-[17%] hidden w-72 lg:block" seconds={190} delay={-150} />
        <Cloud name="cloud-1" className="top-[64%] w-72 lg:hidden" seconds={150} delay={-48} />
        <Cloud name="cloud-2" className="top-[8%] hidden w-44 opacity-80 lg:block" seconds={240} delay={-200} />
        <div className="pixel absolute inset-x-0 bottom-16 h-[140px] bg-[url(/art/skyline-far.png)] bg-[length:960px_140px] opacity-70" />
        <div className="pixel absolute inset-x-0 bottom-0 h-[116px] bg-[url(/art/skyline-near.png)] bg-[length:960px_116px]" />
      </div>

      <header className="relative z-10 mx-auto flex w-full max-w-7xl items-center justify-end px-5 pt-5 lg:px-10">
        <Link href="/play" className="min-h-11 content-center px-2 font-pixel text-lg font-semibold underline decoration-2 underline-offset-6">
          Continue playing
        </Link>
      </header>

      <div className="relative z-10 mx-auto w-full max-w-7xl px-5 lg:px-10">
        <div className="grid justify-items-start gap-5 lg:mt-[8vh] lg:max-w-[27rem]">
          <Art name="logo" alt="LEVELUP" className="h-auto w-[340px] max-w-full lg:w-[425px]" />
          <h1 className="font-pixel text-4xl leading-none font-semibold [text-shadow:0_4px_#100d33] lg:text-5xl">
            Your real life is your main quest.
          </h1>
          <p className="text-lg leading-snug lg:text-xl">
            Say your excuse out loud, in English, Hindi, Telugu or Hinglish. Your mentor will tear
            it apart, then get you moving.
          </p>
          <Link href="/start" className="key mt-1">Create your character</Link>
        </div>
      </div>

      <nav aria-label="The three universes" className="absolute inset-x-0 top-[30rem] mx-auto h-72 max-w-md lg:top-[4%] lg:right-[2%] lg:left-auto lg:mx-0 lg:h-[70%] lg:w-[58%] lg:max-w-none">
        <Island world={WORLDS[0]} className="top-[14%] left-[3%] w-28 lg:top-[17%] lg:left-0 lg:w-[clamp(11rem,17vw,18rem)]" delay="-1s" />
        <Island world={WORLDS[1]} className="top-[-8%] left-[37%] w-24 lg:top-[2%] lg:left-[38%] lg:w-[clamp(9rem,13vw,14rem)]" delay="-3s" />
        <Island world={WORLDS[2]} className="top-0 right-[2%] w-28 lg:top-[6%] lg:right-0 lg:w-[clamp(11rem,16.500vw,17.500rem)]" delay="-2s" />
      </nav>
      <div aria-hidden className="pointer-events-none absolute -bottom-52 left-1/2 w-[344px] -translate-x-1/2 lg:-bottom-[26rem] lg:left-[69%] lg:w-[602px]">
        <Art name="rooftop" className="h-auto w-full" />
      </div>
    </section>
  );
}

function Cloud({ name, className, seconds, delay }: { name: ArtName; className: string; seconds: number; delay: number }) {
  return (
    <span className={`sail absolute ${className}`} style={{ animationDuration: `${seconds}s`, animationDelay: `${delay}s` }}>
      <Art name={name} className="h-auto w-full" />
    </span>
  );
}

function Island({ world, className, delay }: { world: WorldCard; className: string; delay: string }) {
  return (
    <a href={`#${world.slug}`} className={`group absolute grid justify-items-center ${className}`}>
      <span className="bob block w-full" style={{ animationDelay: delay }}>
        <Art name={world.slug} className="h-auto w-full group-hover:brightness-110" />
      </span>
      <span className="absolute bottom-[8%] bg-deep px-2 py-0.5 font-pixel text-sm font-semibold whitespace-nowrap text-cream group-hover:bg-marigold group-hover:text-deep lg:px-3 lg:py-1 lg:text-xl">
        {world.name}
      </span>
    </a>
  );
}

function World({ world, flip }: { world: WorldCard; flip: boolean }) {
  const look = LOOK[world.slug];
  return (
    <section id={world.slug} style={{ backgroundImage: `url(/art/sky-${world.slug}.png)`, color: look.text }} className="pixel relative overflow-hidden bg-[length:8px_100%]">
      <div aria-hidden className="stars absolute inset-x-0 top-0 h-2/3 opacity-60" />
      <div className="relative mx-auto grid max-w-7xl items-center gap-8 px-5 py-14 lg:grid-cols-2 lg:gap-16 lg:px-10 lg:py-20">
        <div className={`grid justify-items-center ${flip ? "lg:order-2" : ""}`}>
          <Art name={world.slug} className="bob h-auto w-64 lg:w-[388px]" />
        </div>
        <div className="grid gap-6">
          <div className="grid gap-3">
            <h2 className="font-pixel text-5xl leading-none font-semibold lg:text-7xl" style={{ color: look.accent }}>{world.name}</h2>
            <p className="max-w-lg text-xl leading-snug">{world.pitch}</p>
          </div>
          <div className="panel mt-24 p-5 pt-4 lg:mt-28 lg:p-7">
            <div className="flex items-end gap-4">
              <Art name={look.mentor} className="-mt-32 -ml-1 h-44 w-auto shrink-0 lg:-mt-36 lg:h-52" />
              <div className="pb-1">
                <h3 className="font-pixel text-2xl leading-tight font-semibold lg:text-3xl">{world.mentor}</h3>
                <p className="leading-snug">{world.manner}</p>
              </div>
            </div>
            <p lang={world.sample.lang} className="mt-4 text-xl leading-snug font-medium">{world.sample.text}</p>
            <SampleButton slug={world.slug} mentor={world.mentor} language={world.sample.language} className="key key-quiet mt-5 text-lg" />
          </div>
        </div>
      </div>
    </section>
  );
}

function Rules() {
  return (
    <>
      <div aria-hidden className="edge bg-[#6f7f97]" />
      <section className="bg-cream text-deep">
        <div className="mx-auto grid max-w-6xl gap-12 px-5 py-16 md:grid-cols-2 lg:gap-20">
          <div className="grid content-start gap-3">
            <h2 className="font-pixel text-4xl leading-tight font-semibold">Your excuses get no mercy</h2>
            <p className="text-lg leading-relaxed">
              Choose how hard the jokes land, from friendly teasing to Final Boss. They go after what
              you did or didn’t do. Never your body, your ability or who you are.
            </p>
          </div>
          <div className="grid content-start gap-3">
            <h2 className="font-pixel text-4xl leading-tight font-semibold">You do</h2>
            <p className="text-lg leading-relaxed">
              Say you’re hurt, ill or worn out and the jokes stop at once. Your mentor will tell you
              to rest, and mean it. LEVELUP is a game, not medical advice.
            </p>
          </div>
          <Link href="/start" className="key justify-self-start">Create your character</Link>
          <footer className="self-center"><FanNote /></footer>
        </div>
      </section>
    </>
  );
}
