"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import type { AchievementCard } from "@/lib/achievements";
import { headlineOf } from "@/lib/achievements";
import { CARD, drawCardOn, drawPicture, type Format, type Owner, SIZES } from "@/lib/achievement-art";
import type { Dashboard } from "@/lib/api";
import { asFile, canCopy, canShare, copy, download, share } from "@/lib/picture-file";
import { currentLanguage, t } from "@/lib/text";
import { Icon } from "./Icon";

export const ownerOf = ({ player }: Dashboard): Owner => ({ name: player.nickname, avatar: player.avatar, universe: player.universe });

const FORMATS: { value: Format; label: string }[] = [
  { value: "story", label: "Story" },
  { value: "square", label: "Square" },
  { value: "sticker", label: "Sticker" },
];

/** One card, drawn as soon as it comes near the screen. */
export function CardFace({ card, owner, scale = 1, className = "" }: { card: AchievementCard; owner: Owner; scale?: number; className?: string }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [near, setNear] = useState(false);
  const [failed, setFailed] = useState(false);
  const { name, avatar, universe } = owner;
  const language = currentLanguage();
  useEffect(() => {
    const watcher = new IntersectionObserver(([entry]) => entry.isIntersecting && setNear(true), { rootMargin: "300px" });
    watcher.observe(canvas.current!);
    return () => watcher.disconnect();
  }, []);
  useEffect(() => {
    if (!near) return;
    setFailed(false);
    drawCardOn(canvas.current!, card, { name, avatar, universe }, scale).catch(() => setFailed(true));
  }, [near, card, name, avatar, universe, scale, language]);
  return (
    <>
      <canvas ref={canvas} role="img" aria-label={`${headlineOf(card)}. ${card.title}`} width={CARD.width * scale} height={CARD.height * scale} className={`block h-auto w-full ${className}`} />
      {failed && <span role="alert" className="font-bold">{t("The picture couldn’t be drawn.")}</span>}
    </>
  );
}

/** The card, the three pictures that can be made of it, and the ways to keep or send one. */
export function CardTools({ card, owner, face }: { card: AchievementCard; owner: Owner; face: React.ReactNode }) {
  const [format, setFormat] = useState<Format | null>(null);
  const chosen = format ?? "story";
  const language = currentLanguage();
  // Made before anybody taps, because phones only open the share sheet straight after a tap.
  const { data: picture, error, refetch } = useQuery({
    queryKey: ["card picture", card, owner, chosen, language],
    queryFn: () => drawPicture(card, owner, chosen),
    staleTime: Infinity,
    gcTime: 60_000,
    retry: false,
  });
  const [url, setUrl] = useState<string>();
  useEffect(() => {
    if (!picture) return setUrl(undefined);
    const made = URL.createObjectURL(picture);
    setUrl(made);
    return () => URL.revokeObjectURL(made);
  }, [picture]);
  const file = picture && asFile(picture, `levelup-${card.key}-${chosen}.png`);
  const send = useMutation({
    mutationFn: async (): Promise<"sent" | "copied" | null> => {
      if (!canShare(file)) {
        await copy(picture!);
        return "copied";
      }
      const words = t("I unlocked {title} in LEVELUP.", { title: card.title });
      return (await share(file!, `${words} ${location.origin}`)) ? "sent" : null;
    },
  });
  const { reset } = send;
  useEffect(reset, [chosen, card, reset]);
  const [width, height] = SIZES[chosen];
  return (
    <>
      <div className="grid w-full place-items-center">
        {!format ? face : url
          // eslint-disable-next-line @next/next/no-img-element
          ? <img src={url} width={width} height={height} alt={t("{title} as a picture to share", { title: card.title })} className={`h-auto max-h-[44dvh] w-auto max-w-full ${format === "sticker" ? "sticker-ground" : ""}`} />
          : <p className="grid h-72 place-items-center text-lg">{t("Drawing your card.")}</p>}
      </div>
      <fieldset className="w-full">
        <legend className="mb-2 font-bold">{t("Picture for")}</legend>
        <div className="grid grid-cols-3 gap-3">
          {FORMATS.map(({ value, label }) => (
            <label key={value} className="grid">
              <input type="radio" name={`format-${card.key}`} className="peer sr-only" checked={value === chosen} onChange={() => setFormat(value)} onClick={() => setFormat(value)} />
              <span className="chip pick grid min-h-12 place-items-center px-2 pb-1 text-center leading-tight font-bold peer-focus-visible:outline-3 peer-focus-visible:outline-offset-4">{t(label)}</span>
            </label>
          ))}
        </div>
      </fieldset>
      <div className="flex w-full flex-wrap justify-center gap-5 pb-2">
        <button type="button" disabled={!file} onClick={() => download(file!)} className="gold-key gold-key-small disabled:opacity-60"><Icon name="download" className="size-5" /> {t("Download")}</button>
        {(canShare() || canCopy()) && (
          <button type="button" disabled={!file || send.isPending} onClick={() => send.mutate()} className="stone-key disabled:opacity-60">
            <Icon name={canShare() ? "share" : "copy"} className="size-5" /> {canShare() ? t("Share") : t("Copy picture")}
          </button>
        )}
      </div>
      <p role="status" className="font-bold empty:hidden">{send.data === "copied" ? t("Copied. Paste it into a chat or a post.") : ""}</p>
      <p role="alert" className="font-bold empty:hidden">{error?.message ?? (send.error ? t("That didn’t work. Download the picture instead.") : "")}</p>
      {error && <button type="button" onClick={() => refetch()} className="min-h-11 font-bold underline underline-offset-4">{t("Try again")}</button>}
    </>
  );
}
