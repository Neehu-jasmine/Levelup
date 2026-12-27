"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRef, useState } from "react";
import { type About, getMine, sendFeedback, takeBack } from "@/lib/feedback";
import type { Option } from "@/lib/options";
import { t } from "@/lib/text";
import { Choices } from "./Choices";
import { Icon } from "./Icon";

export const ABOUT: Option<About>[] = [
  { value: "like", label: "Something I like" },
  { value: "problem", label: "Something is broken" },
  { value: "idea", label: "I have an idea" },
];

/** A button that opens a sheet where players tell the maker what they think of the game. */
export function Feedback({ adult, nickname }: { adult: boolean; nickname: string }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" onClick={() => { setOpen(true); dialog.current!.showModal(); }} className="stone-key mx-1 mt-6 inline-flex items-center gap-2">
        <Icon name="pen" className="size-5" /> {t("Write feedback")}
      </button>
      <dialog ref={dialog} onClose={() => setOpen(false)} aria-labelledby="feedback-title" className="slate m-auto max-h-[92dvh] w-[calc(100%-2rem)] max-w-lg overflow-y-auto p-6 backdrop:bg-black/70 sm:p-7">
        <h2 id="feedback-title" className="font-pixel text-2xl font-bold">{t("What do you think of LEVELUP?")}</h2>
        {open && <Sheet adult={adult} nickname={nickname} onClose={() => dialog.current!.close()} />}
      </dialog>
    </>
  );
}

function Sheet({ adult, nickname, onClose }: { adult: boolean; nickname: string; onClose: () => void }) {
  const queries = useQueryClient();
  const [about, setAbout] = useState<About>("like");
  const [words, setWords] = useState("");
  const [quote, setQuote] = useState(false);
  const send = useMutation({
    mutationFn: sendFeedback,
    onSuccess: () => {
      setWords("");
      setQuote(false);
      void queries.invalidateQueries({ queryKey: ["feedback"] });
    },
  });

  if (send.isSuccess) {
    return (
      <div className="mt-4 grid gap-5">
        {send.data.help && <p role="alert" className="leading-relaxed font-bold">{send.data.help}</p>}
        <p role="status" className="text-lg leading-snug">{t("Sent. Thank you, this makes the game better.")}</p>
        <div className="flex flex-wrap gap-5 pb-2">
          <button type="button" autoFocus onClick={onClose} className="gold-key gold-key-small mx-1">{t("Done")}</button>
          <button type="button" onClick={() => send.reset()} className="min-h-11 font-bold underline underline-offset-4">{t("Write another")}</button>
        </div>
        <Mine />
      </div>
    );
  }
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        send.mutate({ about, words, may_quote: quote });
      }}
      className="mt-2 grid gap-5"
    >
      <p className="leading-snug text-[var(--soft)]">{t("Only the maker of LEVELUP can read this, with your nickname. Your mentor never sees it.")}</p>
      <Choices legend={t("What is it about?")} name="about" options={ABOUT} value={about} onChange={setAbout} />
      <label className="grid gap-2 text-lg font-bold">
        {t("Your feedback")}
        <textarea required value={words} onChange={(event) => setWords(event.target.value)} maxLength={1000} rows={4} className="field resize-y py-3 font-normal" />
      </label>
      {adult && (
        <label className="flex min-h-11 items-start gap-3 leading-snug">
          <input type="checkbox" checked={quote} onChange={(event) => setQuote(event.target.checked)} className="mt-0.5 size-5 shrink-0 accent-[var(--accent)]" />
          {t("You may show this in public, with my nickname {nickname}.", { nickname })}
        </label>
      )}
      <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{send.error?.message}</p>
      <div className="flex flex-wrap gap-5 pb-2">
        <button disabled={!words.trim() || send.isPending} className="gold-key gold-key-small mx-1 disabled:opacity-60">{send.isPending ? t("Sending") : t("Send feedback")}</button>
        <button type="button" onClick={onClose} className="min-h-11 font-bold underline underline-offset-4">{t("Close")}</button>
      </div>
      <Mine />
    </form>
  );
}

/** What this player has sent, so they can change their mind. */
function Mine() {
  const queries = useQueryClient();
  const { data } = useQuery({ queryKey: ["feedback"], queryFn: getMine });
  const remove = useMutation({ mutationFn: takeBack, onSuccess: () => queries.invalidateQueries({ queryKey: ["feedback"] }) });
  if (!data?.length) return null;
  return (
    <section aria-labelledby="sent-feedback" className="grid gap-3 border-t-2 border-white/20 pt-4">
      <h3 id="sent-feedback" className="font-bold">{t("What you’ve sent")}</h3>
      <ul className="grid gap-3">
        {data.map((one) => (
          <li key={one.id} className="flex items-start justify-between gap-4 leading-snug">
            <span className="min-w-0 break-words whitespace-pre-line">{one.words}{one.may_quote && <span className="block text-sm text-[var(--soft)]">{t("May be shown in public")}</span>}</span>
            <button type="button" disabled={remove.isPending} onClick={() => remove.mutate(one.id)} aria-label={t("Delete: {words}", { words: one.words })} className="min-h-11 shrink-0 underline underline-offset-4">{t("Delete it")}</button>
          </li>
        ))}
      </ul>
      <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{remove.error?.message}</p>
    </section>
  );
}
