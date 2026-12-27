"use client";

import type { Slug } from "@/lib/api";
import { trackName, useMusic } from "@/lib/music";
import { t } from "@/lib/text";
import { Icon } from "./Icon";

/** The workout music: on or off, and another tune. */
export function MusicKeys({ universe, className = "" }: { universe: Slug; className?: string }) {
  const { playing, track, start, change } = useMusic();
  return (
    <div className={`flex flex-wrap items-center gap-2 ${className}`}>
      <button type="button" aria-pressed={playing} onClick={() => (playing ? change("off") : start(universe))} className="chip flex min-h-11 items-center gap-2 px-4 font-medium">
        <Icon name="music" className="size-5" /> {playing ? t("Music off") : t("Play music")}
      </button>
      {playing && (
        <button type="button" onClick={() => change("next")} className="chip min-h-11 px-4 font-medium">
          {t("Change the music")}
        </button>
      )}
      {playing && <span className="text-sm text-[var(--soft)]">{trackName(track)}</span>}
    </div>
  );
}
