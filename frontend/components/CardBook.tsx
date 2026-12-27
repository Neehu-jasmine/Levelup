"use client";

import { useQuery } from "@tanstack/react-query";
import { useRef, useState } from "react";
import { type AchievementCard, getCollection, LINES, messageOf, ruleOf } from "@/lib/achievements";
import type { Dashboard } from "@/lib/api";
import { longDay } from "@/lib/dates";
import { t } from "@/lib/text";
import { CardFace, CardTools, ownerOf } from "./Achievement";
import { RARITY } from "./Badge";
import { Icon } from "./Icon";

/** Every achievement card there is, line by line, with how far the player has come. */
export function CardBook({ data }: { data: Dashboard }) {
  const { data: book, error, refetch } = useQuery({ queryKey: ["cards"], queryFn: getCollection, refetchOnMount: "always" });
  const [open, setOpen] = useState<AchievementCard | null>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  const owner = ownerOf(data);
  if (!book) {
    return (
      <section className="slate grid justify-items-start gap-4 p-6">
        <p role={error ? "alert" : undefined} className="text-lg">{error?.message ?? t("Opening your card collection.")}</p>
        {error && <button type="button" onClick={() => refetch()} className="stone-key mx-1 mb-2">{t("Try again")}</button>}
      </section>
    );
  }
  const have = book.cards.filter(({ unlocked }) => unlocked).length;
  const done = (card: AchievementCard) => Math.min(book.counts[card.line], card.milestone);
  return (
    <section aria-labelledby="cards">
      <h2 id="cards" className="font-pixel text-2xl font-bold">{t("Achievement cards")}</h2>
      <p className="mt-1 leading-snug text-[var(--soft)]">{t("{done} of {total} cards in your collection", { done: have, total: book.cards.length })}</p>
      <div className="mt-6 grid gap-9">
        {LINES.map(({ value, label }) => (
          <section key={value} aria-label={t(label)}>
            <h3 className="font-pixel text-xl leading-tight font-bold">{t(label)}</h3>
            <p className="mb-4 leading-snug text-[var(--soft)]">{ruleOf[value]()}</p>
            <ul className="grid grid-cols-2 gap-x-4 gap-y-6 sm:grid-cols-3 lg:grid-cols-5">
              {book.cards.filter((card) => card.line === value).map((card) => (
                <li key={card.key} className="grid">
                  <button type="button" onClick={() => { setOpen(card); dialog.current!.showModal(); }} className="group grid content-start gap-2.5 text-center">
                    <span className={`relative block w-full transition-transform duration-300 group-hover:-translate-y-1.5 ${card.unlocked ? "drop-shadow-[0_8px_10px_#0008]" : ""}`}>
                      <CardFace card={card} owner={owner} scale={0.5} className={card.unlocked ? "" : "card-locked"} />
                      {!card.unlocked && <span aria-hidden className="absolute inset-0 grid place-items-center pb-[45%]"><span className="plate"><Icon name="lock" className="size-8" /></span></span>}
                    </span>
                    <span className="font-pixel text-lg leading-tight font-bold">{card.title}</span>
                    {card.unlocked
                      ? <span className="text-sm leading-snug text-[var(--soft)]">{longDay(card.unlocked.on)}</span>
                      : <Progress done={done(card)} total={card.milestone} />}
                  </button>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
      <dialog
        ref={dialog}
        aria-labelledby="card-name"
        onClose={() => setOpen(null)}
        onClick={(event) => event.target === event.currentTarget && event.currentTarget.close()}
        className="slate m-auto max-h-[96dvh] w-[min(28rem,calc(100vw-1.5rem))] backdrop:bg-black/80"
      >
        {open && (
          <div className="grid justify-items-center gap-4 p-6 text-center">
            <h2 id="card-name" className="font-pixel text-3xl leading-tight font-bold">{open.title}</h2>
            <p className="-mt-3 font-bold" style={{ color: RARITY[open.rarity].color }}>{t(RARITY[open.rarity].label)}</p>
            {open.unlocked ? (
              <>
                <CardTools card={open} owner={owner} face={<div className="w-[min(17rem,40dvh)]"><CardFace card={open} owner={owner} /></div>} />
                <p className="leading-snug">{messageOf(open)} {t("Unlocked on {date}", { date: longDay(open.unlocked.on) })}.</p>
              </>
            ) : (
              <>
                <div className="w-48"><CardFace card={open} owner={owner} scale={0.5} className="card-locked" /></div>
                <p className="leading-snug">{ruleOf[open.line]()}</p>
                <div className="w-full"><Progress done={done(open)} total={open.milestone} /></div>
                {open.xp > 0 && <p className="font-bold text-[var(--accent)]">+{open.xp} XP</p>}
              </>
            )}
            <button type="button" onClick={() => dialog.current!.close()} className="min-h-11 font-bold underline underline-offset-4">{t("Close")}</button>
          </div>
        )}
      </dialog>
    </section>
  );
}

function Progress({ done, total }: { done: number; total: number }) {
  return (
    <span className="grid gap-1.5">
      <span className="block h-3.5 bg-[#0007] p-[3px] shadow-[0_0_0_2px_#0009]"><span className="block h-full bg-[var(--accent)]" style={{ width: `${(done / total) * 100}%` }} /></span>
      <span className="text-sm leading-tight font-bold tabular-nums">{t("{done} of {total}", { done, total })}</span>
    </span>
  );
}
