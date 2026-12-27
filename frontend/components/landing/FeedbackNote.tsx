"use client";

import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { Art, type ArtName } from "@/components/Art";
import { ABOUT } from "@/components/Feedback";
import { type About, sendNote } from "@/lib/feedback";
import { t, useLanguage } from "@/lib/text";
import { Voices } from "./Voices";

export const FACES: Record<About, ArtName> = { like: "headphones-happy", problem: "headphones-fierce", idea: "headband-ready" };

/** The last thing on the main page: a paper note where anybody can say what they think. */
export function FeedbackNote() {
  const language = useLanguage();
  const [about, setAbout] = useState<About>("like");
  const [words, setWords] = useState("");
  const [name, setName] = useState("");
  const [quote, setQuote] = useState(false);
  const send = useMutation({ mutationFn: sendNote, onSuccess: () => { setWords(""); setQuote(false); } });
  const hop = send.isSuccess ? "peek-happy" : "";

  return (
    <section id="feedback" aria-labelledby="note-title" className="relative isolate overflow-hidden bg-[url(/art/sky-naruto.webp)] bg-cover bg-bottom px-5 pb-36 lg:pb-44">
      <Art name="ledge" lazy sizes="150vw" className="grass -z-10" />
      <Voices />
      <div className="note-spot relative mx-auto mt-72 max-w-xl">
        <Art name="avatar-headband" lazy className={`peek left-[6%] sm:left-[12%] ${hop}`} />
        <Art name="avatar-headphones" lazy className={`peek peek-girl right-[6%] sm:right-[12%] ${hop}`} />
        <div className="note p-6 pt-9 [--deep:#4a2b12] [--edge:#b9783a] [--panel:#7a4a24] sm:p-9">
          <h2 id="note-title" className="font-pixel text-3xl leading-tight font-bold sm:text-4xl">{t("Psst. What do you think of LEVELUP?")}</h2>
          {send.isSuccess ? (
            <div className="mt-4 grid gap-6">
              {send.data.help && <p role="alert" className="leading-relaxed font-bold">{send.data.help}</p>}
              <p role="status" className="text-xl leading-snug">{t("We got your note. Thank you, you made our day!")}</p>
              <button type="button" onClick={() => send.reset()} className="stone-key mx-1 mb-2 justify-self-start">{t("Write another")}</button>
            </div>
          ) : (
            <form
              onSubmit={(event) => {
                event.preventDefault();
                send.mutate({ about, words, name, language, may_quote: quote });
              }}
              className="mt-3 grid gap-6"
            >
              <p className="text-lg leading-snug">{t("Write what’s on your mind, no sign-up needed. Only the maker of LEVELUP can read it, unless you tick the box below.")}</p>
              <fieldset>
                <legend className="sr-only">{t("What is it about?")}</legend>
                <div className="grid grid-cols-3 gap-3.5">
                  {ABOUT.map((option) => (
                    <label key={option.value} className="grid cursor-pointer">
                      <input type="radio" name="note-about" className="peer sr-only" checked={option.value === about} onChange={() => setAbout(option.value)} />
                      <span className="chip pick grid content-start justify-items-center gap-2 px-1.5 pt-3 pb-4 text-center text-sm leading-tight font-bold peer-focus-visible:outline-3 peer-focus-visible:outline-offset-4 sm:text-base">
                        <Art name={FACES[option.value]} lazy className="size-16 sm:size-20" />
                        {t(option.label)}
                      </span>
                    </label>
                  ))}
                </div>
              </fieldset>
              <label className="grid gap-3 text-lg font-bold">
                {t("Your feedback")}
                <textarea required value={words} onChange={(event) => setWords(event.target.value)} maxLength={1000} rows={4} className="field resize-y py-3" />
              </label>
              <label className="grid gap-3 text-lg font-bold">
                {t("Your name, if you like")}
                <input value={name} onChange={(event) => setName(event.target.value)} maxLength={30} autoComplete="off" className="field" />
              </label>
              <label className="flex min-h-11 items-start gap-3 leading-snug">
                <input type="checkbox" checked={quote} onChange={(event) => setQuote(event.target.checked)} className="mt-0.5 size-5 shrink-0 accent-[#d9531e]" />
                {t("I’m 18 or over, and you may show this in public with the name I wrote.")}
              </label>
              <p role="alert" className="font-bold text-[#a3211c] empty:hidden">{send.error?.message}</p>
              <button disabled={!words.trim() || send.isPending} className="gold-key mx-1 mb-2 justify-self-start">{send.isPending ? t("Sending") : t("Send feedback")}</button>
            </form>
          )}
        </div>
      </div>
    </section>
  );
}
