"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { BackButton } from "@/components/BackButton";
import { Icon } from "@/components/Icon";
import { Particles } from "@/components/landing/Particles";
import { GUIDE } from "@/lib/guide";
import { LANGUAGES, type Language } from "@/lib/languages";
import { setLanguage, t, useLanguage } from "@/lib/text";

const LINES = GUIDE.flatMap(({ lines }) => lines);
/** Dubbed from the English video by Sarvam Content Studio, with the same timing. The rest hear English. */
const DUBBED: Partial<Record<Language, string>> = { hindi: "/how-to-play-hindi.mp4", hinglish: "/how-to-play-hindi.mp4", telugu: "/how-to-play-telugu.mp4" };
const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;

/** A video that shows a new player around. What it says is written under it in the player's own language. */
export default function HowToPlay() {
  const language = useLanguage();
  const router = useRouter();
  const video = useRef<HTMLVideoElement>(null);
  const [now, setNow] = useState(0);
  const film = DUBBED[language] ?? "/how-to-play.mp4";
  const part = Math.max(0, GUIDE.findLastIndex(({ at }) => now >= at));
  const line = LINES.findLast(({ at }) => now >= at) ?? LINES[0];

  function watch(from: number) {
    const player = video.current!;
    player.currentTime = from;
    setNow(from);
    // The list is below the video on a phone.
    player.scrollIntoView({ block: "nearest", behavior: "smooth" });
    void player.play().catch(() => {});
  }

  return (
    <main className="relative min-h-dvh overflow-x-clip bg-[url(/art/sky.webp)] bg-cover bg-fixed bg-bottom text-white">
      <Particles kind="petals" count={10} />
      <div className="relative mx-auto grid max-w-5xl gap-x-14 gap-y-7 px-5 py-6 lg:grid-cols-[28rem_1fr] lg:py-8">
        <header className="grid gap-4 lg:col-start-2">
          <div className="flex items-center justify-between gap-4">
            <BackButton onClick={() => router.push("/")} />
            <select aria-label={t("Your language")} value={language} onChange={(event) => void setLanguage(event.target.value as Language)} className="plate min-h-12 font-bold">
              {LANGUAGES.map(({ value, label }) => <option key={value} value={value} className="bg-white text-black">{label}</option>)}
            </select>
          </div>
          <h1 className="font-pixel text-4xl leading-none font-bold [text-shadow:0_4px_0_#0b1a4d] sm:text-5xl">{t("How to play")}</h1>
        </header>

        <div className="grid content-start justify-items-center gap-5 lg:col-start-1 lg:row-span-2 lg:row-start-1">
          <video
            ref={video}
            src={film}
            onLoadedMetadata={(event) => { if (now) event.currentTarget.currentTime = now; }}
            poster="/how-to-play.webp"
            controls
            controlsList="nofullscreen nodownload"
            disablePictureInPicture
            playsInline
            preload="metadata"
            aria-label={t("How to play")}
            onTimeUpdate={(event) => setNow(event.currentTarget.currentTime)}
            className="aspect-[1/2] h-auto w-[min(100%,calc((100svh-13rem)/2),23rem)] min-w-64 bg-[#1b1030] shadow-[0_0_0_4px_#0a1236,0_0_0_8px_#4d67bb,0_0_0_12px_#0a1236,0_18px_0_8px_#0006]"
          />
          <p className="slate mt-4 grid min-h-28 w-full max-w-md content-center px-5 py-4 text-lg leading-snug font-medium">{t(line.text)}</p>
        </div>

        <div className="grid content-start gap-7">
          <ol className="grid gap-3.5" aria-label={t("Parts of the video")}>
            {GUIDE.map(({ at, label }, n) => (
              <li key={label}>
                <button type="button" aria-current={n === part ? "true" : undefined} onClick={() => watch(at)} className={`plate ${n === part ? "plate-gold" : ""} flex min-h-12 w-full cursor-pointer items-center gap-4 text-left text-lg leading-tight font-bold hover:brightness-110`}>
                  <Icon name="play" className="size-5 shrink-0" />
                  <span className="grow">{t(label)}</span>
                  <span className="font-normal tabular-nums">{clock(at)}</span>
                </button>
              </li>
            ))}
          </ol>
          <div className="mx-1 flex flex-wrap gap-x-7 gap-y-6 pb-2">
            <Link href="/start" className="gold-key">{t("Create your character")}</Link>
            <Link href="/#try" className="stone-key">{t("Roast me now")}</Link>
          </div>
          <p className="plate text-sm leading-snug">{t("This is the real app with a sample player. The voices are computer-made, and waiting times are cut short.")}{language in DUBBED && ` ${t("Dubbed from English by Sarvam Content Studio.")}`}</p>
        </div>
      </div>
    </main>
  );
}
