"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type ReactNode, useEffect, useRef } from "react";
import type { Dashboard, Slug } from "@/lib/api";
import { beep } from "@/lib/sound";
import { locale, t } from "@/lib/text";

export const big = (n: number) => n.toLocaleString(locale());

/** Opens by itself when something was won, and tells the server once the player has seen it. */
export function Wins({ world, title, won, top, seen, onOpen, children }: {
  world: Slug;
  title: string;
  won: { title: string; xp: number }[];
  top: ReactNode;
  seen: () => Promise<Dashboard>;
  onOpen?: () => void;
  children?: ReactNode;
}) {
  const queries = useQueryClient();
  const dialog = useRef<HTMLDialogElement>(null);
  const { mutate, reset, isPending, isSuccess } = useMutation({ mutationFn: seen, onSuccess: (fresh) => queries.setQueryData(["dashboard"], fresh) });
  const waiting = won.length > 0 && !isPending && !isSuccess;
  useEffect(() => {
    if (!waiting || dialog.current!.open) return;
    dialog.current!.showModal();
    onOpen?.();
    try {
      [659, 784, 988, 1319].forEach((pitch, n) => setTimeout(() => beep(pitch, 0.16), n * 110));
    } catch {
      // Some browsers allow sound only after a tap.
    }
  }, [waiting, onOpen]);
  useEffect(() => {
    if (!won.length) reset();
  }, [won.length, reset]);
  const close = () => {
    dialog.current!.close();
    mutate();
  };
  return (
    <dialog ref={dialog} data-world={world} aria-label={title} onCancel={(event) => { event.preventDefault(); close(); }} className="celebration m-auto max-h-[92dvh] w-[min(26rem,calc(100vw-2rem))] !bg-none !bg-transparent backdrop:bg-black/80">
      <div className="grid justify-items-center gap-5 pt-6 text-center">
        {top}
        <section className="slate relative grid w-full gap-4 p-6">
          <h2 className="font-pixel text-4xl leading-tight font-bold">{title}</h2>
          <ul className="grid gap-2 text-left">
            {won.slice(0, 6).map(({ title, xp }, n) => <li key={n} className="flex items-baseline justify-between gap-4 bg-[#0003] px-4 py-2.5 shadow-[inset_0_0_0_2px_#fff1]"><span className="font-bold">{title}</span><span className="shrink-0 font-pixel text-lg font-bold text-[var(--accent)]">+{big(xp)} XP</span></li>)}
          </ul>
          {children}
          <button type="button" autoFocus onClick={close} className="gold-key mx-auto mt-1 mb-2">{t("Carry on")}</button>
        </section>
      </div>
    </dialog>
  );
}
