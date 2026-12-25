import Link from "next/link";
import { FanNote } from "@/components/FanNote";
import { Portrait } from "@/components/Portrait";
import { SampleButton } from "@/components/SampleButton";
import { WORLDS } from "@/lib/worlds";
import { DISPLAY, SCENES } from "@/worlds/scenes";

export default function Landing() {
  return (
    <main>
      <header className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5">
        <span className="text-xl font-extrabold [font-stretch:125%]">LEVELUP</span>
        <Link href="/play" className="rounded-md px-3 py-2 font-medium underline underline-offset-4">
          Continue playing
        </Link>
      </header>

      <section className="mx-auto grid max-w-6xl gap-6 px-5 pt-8 pb-12 md:grid-cols-[3fr_2fr] md:items-end md:pt-14">
        <h1 className="text-5xl leading-[.95] font-extrabold [font-stretch:115%] sm:text-6xl lg:text-7xl">
          Your real life is your main quest.
        </h1>
        <div className="grid justify-items-start gap-5">
          <p className="text-lg leading-snug text-ink-soft">
            Say your excuse out loud, in English, Hindi, Telugu or Hinglish. Your mentor will tear
            it apart, then get you moving.
          </p>
          <Link href="/start" className="rounded-md bg-verdict px-6 py-3.5 text-lg font-bold text-white hover:bg-ink">
            Create your character
          </Link>
        </div>
      </section>

      <section aria-label="The three universes" className="grid md:grid-cols-3">
        {WORLDS.map((world) => {
          const Scene = SCENES[world.slug];
          return (
            <article key={world.slug} className="flex flex-col bg-ink text-paper">
              <div className="relative h-72 md:h-[26rem]">
                <Scene className="absolute inset-0 size-full" />
                <h2 className={`absolute top-5 left-5 text-3xl text-white [text-shadow:0_2px_10px_#1d1a26] ${DISPLAY[world.slug]}`}>
                  {world.name}
                </h2>
              </div>
              <div className="flex grow flex-col gap-4 p-5 pb-8">
                <div className="flex items-center gap-4">
                  <Portrait slug={world.slug} className="size-16 shrink-0" />
                  <div>
                    <h3 className="text-xl font-bold">{world.mentor}</h3>
                    <p className="leading-snug text-paper/80">{world.manner}</p>
                  </div>
                </div>
                <p lang={world.sample.lang} className="grow text-lg leading-snug">
                  {world.sample.text}
                </p>
                <SampleButton
                  slug={world.slug}
                  mentor={world.mentor}
                  language={world.sample.language}
                  className="flex min-h-12 items-center gap-3 self-start rounded-md bg-paper px-4 font-bold text-ink hover:bg-white"
                />
              </div>
            </article>
          );
        })}
      </section>

      <section className="mx-auto grid max-w-6xl gap-10 px-5 py-16 md:grid-cols-2">
        <div className="grid content-start gap-3">
          <h2 className="text-3xl font-bold">Your excuses get no mercy</h2>
          <p className="text-lg leading-relaxed text-ink-soft">
            Choose how hard the jokes land, from friendly teasing to Final Boss. They go after what
            you did or didn’t do. Never your body, your ability or who you are.
          </p>
        </div>
        <div className="grid content-start gap-3">
          <h2 className="text-3xl font-bold">You do</h2>
          <p className="text-lg leading-relaxed text-ink-soft">
            Say you’re hurt, ill or worn out and the jokes stop at once. Your mentor will tell you to
            rest, and mean it. LEVELUP is a game, not medical advice.
          </p>
        </div>
      </section>

      <footer className="mx-auto max-w-6xl px-5 pb-10 text-ink-soft">
        <FanNote />
      </footer>
    </main>
  );
}
