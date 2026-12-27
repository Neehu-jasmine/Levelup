"use client";

import { useMutation } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { getCardLine, type Slug } from "@/lib/api";
import { drawCard, shareCard } from "@/lib/card";
import { canShare } from "@/lib/picture-file";
import { useVoice } from "@/lib/voice";
import { Icon } from "./Icon";
import { t } from "@/lib/text";

/** Turns an excuse into a picture for friends. The player sees it first, and only they can send it. */
export function RoastCard({ universe, mentor, excuse }: { universe: Slug; mentor: string; excuse: string }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const guest = useVoice((voice) => voice.guest);
  const [picture, setPicture] = useState<{ blob: Blob; url: string; line: string } | null>(null);
  const make = useMutation({
    mutationFn: async () => {
      const line = await getCardLine(excuse, guest);
      const blob = await drawCard({ universe, mentor, excuse, line });
      return { blob, line, url: URL.createObjectURL(blob) };
    },
    onSuccess: setPicture,
  });
  const send = useMutation({ mutationFn: shareCard });
  useEffect(() => () => {
    if (picture) URL.revokeObjectURL(picture.url);
  }, [picture]);

  function open() {
    dialog.current!.showModal();
    if (!picture) make.mutate();
  }
  return (
    <>
      <button type="button" onClick={open} className="min-h-11 justify-self-start font-bold underline underline-offset-4">
        {t("Make a roast card for your friends")}
      </button>
      <dialog ref={dialog} aria-labelledby="card-title" className="slate m-auto w-[min(26rem,calc(100vw-2rem))] p-6 backdrop:bg-black/70">
        <h2 id="card-title" className="font-pixel text-2xl font-bold">{t("Your roast card")}</h2>
        <p className="mt-1 leading-snug text-[var(--soft)]">{t("Only your excuse is on it. Nobody sees it until you send it.")}</p>
        <div aria-live="polite" className="mt-4 grid aspect-[4/5] place-items-center overflow-hidden bg-[var(--deep)]">
          {make.isPending ? (
            <p className="text-lg">{t("{mentor} is writing.", { mentor })}</p>
          ) : make.error ? (
            <p role="alert" className="p-6 text-center text-lg font-bold">{make.error.message}</p>
          ) : picture && (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={picture.url} alt={t("{excuse}. {mentor} answers: {line}", { excuse, mentor, line: picture.line })} className="size-full object-cover" />
          )}
        </div>
        <div className="mx-1 mt-5 grid gap-5 pb-2">
          {picture && !make.isPending && (
            <button type="button" disabled={send.isPending} onClick={() => send.mutate(picture.blob)} className="gold-key gold-key-small">
              <Icon name="send" className="size-5" /> {canShare() ? t("Share") : t("Save the picture")}
            </button>
          )}
          <p role="alert" className="font-bold empty:hidden">{send.error?.message}</p>
          <div className="flex justify-between gap-5">
            <button type="button" disabled={make.isPending} onClick={() => make.mutate()} className="min-h-11 font-bold underline underline-offset-4 disabled:opacity-60">{t("Write another")}</button>
            <button type="button" onClick={() => dialog.current!.close()} className="min-h-11 font-bold underline underline-offset-4">{t("Close")}</button>
          </div>
        </div>
      </dialog>
    </>
  );
}
