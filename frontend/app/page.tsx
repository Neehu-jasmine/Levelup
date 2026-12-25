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

/** The ordinary world ends at a ledge. Three others are waiting across the water. */
function Opening() {
  return (
    <section className="sky relative flex min-h-[60rem] flex-col overflow-hidden xl:h-svh xl:min-h-[47rem]">
      <div aria-hidden className="absolute inset-0">
        <div className="stars absolute inset-x-0 top-0 h-[21%] xl:h-[28%]" />
        <Art name="moon" className="absolute top-[64%] left-1/2 h-auto w-[560px] max-w-none -translate-1/2 xl:top-[41%] xl:left-[70%] xl:w-[872px]" />
        <Art name="birds" className="absolute top-[49%] left-[8%] h-auto w-[114px] xl:top-[5%] xl:left-[59%] xl:w-[152px]" />
        <Cloud name="cloud-2" className="top-[10%] hidden w-[196px] opacity-80 xl:block" seconds={260} delay={-120} />
        <Cloud name="cloud-1" className="top-[70%] w-[282px]" seconds={210} delay={-70} />
        <div className="pixel absolute inset-x-0 bottom-0 h-[22%] bg-[url(/art/sea.png)] bg-[length:960px_max(260px,100%)]">
          <Art name="glitter" className="absolute top-0 left-1/2 h-auto w-[390px] max-w-none -translate-x-1/2 xl:left-[70%] xl:w-[520px]" />
        </div>
      </div>

      <header className="relative z-10 mx-auto flex w-full max-w-7xl items-center justify-end px-5 pt-5 xl:hidden">
        <Link href="/play" className="min-h-11 content-center px-2 font-pixel text-lg font-semibold underline decoration-2 underline-offset-6 [text-shadow:0_2px_#100d33]">
          Continue playing
        </Link>
      </header>

      <div className="relative z-10 mx-auto w-full max-w-7xl px-5 xl:px-10">
        <div className="grid justify-items-start gap-5 xl:mt-[12vh] xl:max-w-[29rem]">
          <Art name="logo" alt="LEVELUP" className="h-auto w-[340px] max-w-full xl:w-[425px]" />
          <h1 className="font-pixel text-4xl leading-none font-semibold [text-shadow:0_4px_#100d33] xl:text-5xl">
            Your real life is your main quest.
          </h1>
          <p className="text-lg leading-snug xl:text-xl">
            Say your excuse out loud, in English, Hindi, Telugu or Hinglish. Your mentor will tear
            it apart, then get you moving.
          </p>
          <div className="mt-1 flex items-center gap-7">
            <Link href="/start" className="key shrink-0">Create your character</Link>
            <Link href="/play" className="hidden min-h-11 shrink-0 content-center font-pixel text-lg font-semibold underline decoration-2 underline-offset-6 [text-shadow:0_2px_#100d33] xl:block">
              Continue playing
            </Link>
          </div>
        </div>
      </div>

      <nav aria-label="The three universes" className="absolute inset-x-0 top-[29.500rem] mx-auto h-60 max-w-md xl:top-0 xl:right-0 xl:left-[41%] xl:mx-0 xl:h-[76%] xl:max-w-none">
        <Island world={WORLDS[0]} className="top-[16%] left-[3%] w-[93px] xl:top-[7%] xl:left-[1%] xl:w-[248px]" delay="-1s" fall="left-[31%] top-[63%]" />
        <Island world={WORLDS[1]} className="top-[-6%] left-[37%] w-[105px] xl:top-[7%] xl:left-[34%] xl:w-[280px]" delay="-3s" fall="left-[60%] top-[69%]" />
        <Island world={WORLDS[2]} className="top-[2%] right-[3%] w-[94px] xl:top-[5%] xl:right-[4%] xl:w-[250px]" delay="-2s" fall="left-[38%] top-[60%]" />
      </nav>
      <Cloud name="cloud-3" className="pointer-events-none hidden w-[350px] xl:top-[62%] xl:block" seconds={170} delay={-104} />
      <div aria-hidden className="pointer-events-none absolute inset-0">
        <Art name="tree" className="absolute -right-56 -bottom-72 hidden h-auto w-[460px] max-w-none xl:block" />
        <Art name="ledge" className="absolute -bottom-14 left-[calc(45%_-_738px)] h-auto w-[960px] max-w-none xl:-bottom-28 xl:w-[1280px] xl:left-[calc(50%_-_1010px)]" />
      </div>
    </section>
  );
}

function Cloud({ name, className, seconds, delay }: { name: ArtName; className: string; seconds: number; delay: number }) {
  return (
    <span aria-hidden className={`sail absolute ${className}`} style={{ animationDuration: `${seconds}s`, animationDelay: `${delay}s` }}>
      <Art name={name} className="h-auto w-full" />
    </span>
  );
}

function Island({ world, className, delay, fall }: { world: WorldCard; className: string; delay: string; fall: string }) {
  return (
    <a href={`#${world.slug}`} className={`group absolute grid justify-items-center ${className}`}>
      <span className="bob relative block w-full" style={{ animationDelay: delay }}>
        <Art name={`${world.slug}-far`} className="h-auto w-full group-hover:brightness-110" />
        <span aria-hidden className={`fall absolute ${fall}`} />
      </span>
      <span className="absolute top-full bg-deep px-2 py-0.5 font-pixel text-sm font-semibold whitespace-nowrap text-cream group-hover:bg-marigold group-hover:text-deep xl:-mt-10 xl:px-3 xl:py-1 xl:text-xl">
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
      <div className="relative mx-auto grid max-w-7xl items-center gap-7 px-5 py-14 lg:grid-cols-2 lg:gap-16 lg:px-10 lg:py-20">
        <div className={`grid justify-items-center ${flip ? "lg:order-2" : ""}`}>
          <Art name={world.slug} className="bob h-auto w-[200px] lg:w-[400px]" />
        </div>
        <div className="grid gap-6">
          <div className="grid gap-3">
            <h2 className="font-pixel text-5xl leading-none font-semibold lg:text-7xl" style={{ color: look.accent }}>{world.name}</h2>
            <p className="max-w-lg text-xl leading-snug">{world.pitch}</p>
          </div>
          <div className="panel mt-16 p-5 pt-4 lg:mt-32 lg:p-7">
            <div className="flex items-end gap-4">
              <Art name={look.mentor} className="-mt-24 -ml-1 h-auto w-[107px] shrink-0 lg:-mt-40 lg:w-[214px]" />
              <div className="pb-1">
                <h3 className="font-pixel text-2xl leading-tight font-semibold lg:text-3xl">{world.mentor}</h3>
                <p className="leading-snug">{world.manner}</p>
              </div>
            </div>
            <p lang={world.sample.lang} className="mt-4 text-xl leading-snug font-medium">{world.sample.text}</p>
            <SampleButton slug={world.slug} mentor={world.mentor} language={world.sample.language} className="key key-quiet mt-5 px-4 text-base lg:px-6 lg:text-lg" />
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
