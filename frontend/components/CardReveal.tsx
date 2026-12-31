"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type CSSProperties, useCallback, useEffect, useRef, useState } from "react";
import { type AchievementCard, cardsSeen, messageOf } from "@/lib/achievements";
import { THEMES } from "@/lib/achievement-art";
import type { Dashboard } from "@/lib/api";
import { beep } from "@/lib/sound";
import { useVoice } from "@/lib/voice";
import { t } from "@/lib/text";
import { CardFace, CardTools, ownerOf } from "./Achievement";
import { Art } from "./Art";
import { big } from "./Wins";

const AFTER_OTHERS = 500;
const AFTER_FANFARE = 1300;
const SILENT = "cards-silent";

/** Opens by itself when a card was unlocked. It waits for other windows, and for a day without pain. */
export function CardReveal({ data, onCollection }: { data: Dashboard; onCollection: () => void }) {
  const queries = useQueryClient();
  const dialog = useRef<HTMLDialogElement>(null);
  const title = useRef<HTMLHeadingElement>(null);
  const [cards, setCards] = useState<AchievementCard[]>([]);
  const [at, setAt] = useState(0);
  const done = useRef(new Set<string>());
  const handOver = useVoice((voice) => voice.handOver);
  const [silent, setSilent] = useState(() => localStorage.getItem(SILENT) !== null);
  /** The mentor's own words for the card with this key. */
  const [words, setWords] = useState({ key: "", said: "" });
  const { mutate } = useMutation({
    mutationFn: cardsSeen,
    onSuccess: (fresh) => {
      // Seeing a card changes no habit, and one may have been ticked since this was asked.
      queries.setQueryData<Dashboard>(["dashboard"], (old) => ({ ...fresh, habits: old?.habits ?? fresh.habits }));
      return queries.invalidateQueries({ queryKey: ["cards"] });
    },
    onError: (_, keys) => keys.forEach((key) => done.current.delete(key)),
  });
  const resting = data.score.resting_today;
  const waiting = data.cards;
  const open = useCallback(() => {
    const fresh = waiting.filter(({ key }) => !done.current.has(key));
    if (!fresh.length || resting || document.querySelector("dialog[open]")) return;
    fresh.forEach(({ key }) => done.current.add(key));
    setCards(fresh);
    setAt(0);
    dialog.current!.showModal();
  }, [waiting, resting]);
  useEffect(() => {
    let timer = window.setTimeout(open, AFTER_OTHERS);
    const again = () => {
      clearTimeout(timer);
      timer = window.setTimeout(open, AFTER_OTHERS);
    };
    document.addEventListener("close", again, true); // Closing a window does not bubble.
    return () => {
      clearTimeout(timer);
      document.removeEventListener("close", again, true);
    };
  }, [open]);
  const card = cards[at];
  useEffect(() => {
    if (!card) return;
    // Starts at the top of the window. Focus on a button further down would scroll the title away.
    title.current?.focus({ preventScroll: true });
    try {
      const timers = [392, 523, 659, 784, 1047, 1319].map((pitch, n) => setTimeout(() => beep(pitch, 0.18), 500 + n * 120));
      return () => timers.forEach(clearTimeout);
    } catch {
      // Some browsers allow sound only after a tap.
    }
  }, [card]);
  const key = card?.key;
  useEffect(() => {
    if (!key || silent) return;
    let stop: (() => void) | undefined;
    const timer = setTimeout(() => (stop = handOver(key, (said) => setWords({ key, said }))), AFTER_FANFARE);
    return () => {
      clearTimeout(timer);
      stop?.();
    };
  }, [key, silent, handOver]);
  const turnVoice = () => {
    if (silent) localStorage.removeItem(SILENT);
    else localStorage.setItem(SILENT, "1");
    setSilent(!silent);
  };
  const close = () => {
    dialog.current!.close();
    mutate(cards.map(({ key }) => key));
    setCards([]);
  };
  const last = at === cards.length - 1;
  return (
    <dialog ref={dialog} data-world={data.player.universe} aria-labelledby="unlocked" onCancel={(event) => { event.preventDefault(); close(); }} className="celebration m-auto max-h-dvh w-[min(27rem,100vw)] overflow-x-hidden !bg-none !bg-transparent px-4 py-4 backdrop:bg-black/90">
      {card && (
        <div key={card.key} style={{ "--card": THEMES[card.line].bright, "--card-mid": THEMES[card.line].mid, "--card-dark": THEMES[card.line].dark } as CSSProperties} className="grid justify-items-center gap-4 text-center">
          <h2 ref={title} tabIndex={-1} id="unlocked" className="unlock-title outline-none font-pixel text-3xl leading-tight font-bold text-white uppercase sm:text-4xl">{t("Achievement unlocked")}</h2>
          <CardTools card={card} owner={ownerOf(data)} face={(
            <div className="unlock w-[min(17.5rem,72vw,32dvh)]">
              <span aria-hidden className="burst unlock-rays" />
              <span aria-hidden className="unlock-flash" />
              {Array.from({ length: 18 }, (_, n) => <i key={n} aria-hidden className="unlock-bit" style={{ "--a": `${n * 20}deg`, "--far": `${9 + ((n * 7) % 5) * 1.6}rem`, animationDelay: `${1.05 + (n % 3) * 0.05}s` } as CSSProperties} />)}
              <div className="unlock-card">
                <CardFace card={card} owner={ownerOf(data)} />
                <span aria-hidden className="unlock-back"><Art name="logo" className="h-auto w-3/4" /></span>
              </div>
            </div>
          )} />
          <section className="unlock-words slate grid w-full gap-1.5 px-5 py-4">
            <p className="text-lg leading-snug font-bold">{words.key === card.key ? words.said : `${messageOf(card)} ${t("Keep going, Champion!")}`}</p>
            {card.xp > 0 && <p className="font-pixel text-2xl font-bold text-[var(--accent)]">+{big(card.xp)} XP</p>}
            <p className="text-sm leading-snug text-[var(--soft)]">{t("Nobody sees this card until you send it.")}</p>
            <div className="mt-1 flex flex-wrap items-center justify-center gap-x-6">
              {!last && <button type="button" onClick={() => setAt(at + 1)} className="min-h-11 font-bold underline underline-offset-4">{t("Next card, {n} of {total}", { n: at + 2, total: cards.length })}</button>}
              <button type="button" onClick={() => { close(); onCollection(); }} className="min-h-11 font-bold underline underline-offset-4">{t("See my cards")}</button>
              <button type="button" onClick={turnVoice} className="min-h-11 font-bold underline underline-offset-4">{silent ? t("Turn sound on") : t("Turn sound off")}</button>
              <button type="button" onClick={close} className="min-h-11 font-bold underline underline-offset-4">{t("Carry on")}</button>
            </div>
          </section>
        </div>
      )}
    </dialog>
  );
}
