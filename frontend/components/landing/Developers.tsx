"use client";

import { useQuery } from "@tanstack/react-query";
import { GuardedPhoto } from "@/components/GuardedPhoto";
import { DEVELOPERS, getPhotos, STUDIES } from "@/lib/developers";
import { t } from "@/lib/text";

/** The people who made the game. Until a photo is added at /inbox, its frame shows their initials. */
export function Developers() {
  const { data: photos = {} } = useQuery({ queryKey: ["developers"], queryFn: getPhotos });
  return (
    <section id="developers" aria-labelledby="developers-title" className="bg-[#0b1a4d] px-5 py-20 text-white lg:py-28">
      <div className="mx-auto grid max-w-5xl items-center gap-12 lg:grid-cols-[1fr_1.5fr] lg:gap-16">
        <div className="grid gap-4 text-center lg:text-left">
          <h2 id="developers-title" className="font-pixel text-4xl leading-tight font-semibold lg:text-6xl lg:leading-none">{t("Meet the developers")}</h2>
          <p className="text-xl leading-snug text-[#c9d6ff]">{t("LEVELUP is made by two engineering students.")}</p>
        </div>
        <ul className="mx-auto grid w-full max-w-sm gap-10 sm:max-w-none sm:grid-cols-2 sm:gap-8">
          {DEVELOPERS.map(({ slug, name, initials }) => (
            <li key={slug} className="developer">
              <div className="relative aspect-4/5 overflow-hidden bg-[linear-gradient(#2a4a9c,#142a6b)]">
                {photos[slug] ? (
                  <GuardedPhoto src={photos[slug]} alt={name} />
                ) : (
                  <span aria-hidden className="absolute inset-0 grid place-items-center font-pixel text-8xl text-[#8fa9ee]">{initials}</span>
                )}
              </div>
              <div className="grid gap-1 px-5 pt-4 pb-6">
                <h3 className="font-pixel text-3xl leading-tight font-semibold sm:text-2xl">{name}</h3>
                {STUDIES.map((line) => <p key={line} className="text-lg leading-snug text-[#c9d6ff]">{line}</p>)}
              </div>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
