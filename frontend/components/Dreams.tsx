"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type ReactNode, useEffect, useState } from "react";
import { type Dashboard, type Dream, dreamPicture, type Gear, pinDream, takeDreamDown } from "@/lib/api";
import { shrink, WALL } from "@/lib/picture";
import { Art } from "./Art";
import { Icon } from "./Icon";
import { plural, t } from "@/lib/text";

const MOST = 3;

const waited = (days: number) => (days === 0 ? t("Pinned today") : plural(days, "Waiting {n} day", "Waiting {n} days"));

/** On the home screen: the pictures on the wall, or the invitation to pin the first. */
export function DreamStrip({ dreams, onOpen }: { dreams: Dream[]; onOpen: () => void }) {
  const [first] = dreams;
  return (
    <button type="button" onClick={onOpen} className="slate group flex items-center gap-4 p-5 text-left">
      {first && <Photo src={dreamPicture(first.id)} className="size-20 shrink-0" />}
      <span className="grid min-w-0 grow gap-1.5">
        <span className="font-pixel text-xl leading-tight font-bold">{t("Dream Wall")}</span>
        <span className="leading-snug break-words">{first ? first.words : t("What would you love to do? Pin a picture of it.")}</span>
        {first && <span className="text-[var(--soft)]">{waited(first.days)}</span>}
      </span>
      <Icon name="send" className="size-5 shrink-0 transition-transform group-hover:translate-x-1" />
    </button>
  );
}

const Photo = ({ src, alt = "", className = "" }: { src: string; alt?: string; className?: string }) => (
  <span className={`frame block ${className}`}>
    {/* The picture is private and already small, so there is nothing for Next to optimise. */}
    {/* eslint-disable-next-line @next/next/no-img-element */}
    <img src={src} alt={alt} className="size-full object-cover" />
  </span>
);

/** Beside a roast: the player's own picture and reason, word for word. */
export const DreamQuote = ({ dream }: { dream: Dream }) => (
  <figure className="mb-2 flex items-center gap-4">
    <Photo src={dreamPicture(dream.id)} className="size-20 shrink-0" />
    <figcaption className="grid min-w-0 gap-1">
      <span className="text-[var(--soft)]">{t("You pinned this")}</span>
      <span className="leading-snug font-bold break-words">{dream.why || dream.words}</span>
    </figcaption>
  </figure>
);

export function Dreams({ data }: { data: Dashboard }) {
  const { dreams, mentor, progress } = data;
  const [adding, setAdding] = useState(false);
  const full = dreams.length >= MOST;
  return (
    <div className="relative z-10 -mt-3 grid gap-7 lg:mt-0">
      <section className="slate grid gap-3 p-6">
        <h2 className="font-pixel text-2xl leading-tight font-bold">{t("Dream Wall")}</h2>
        <p className="text-lg leading-snug">{t("Pin a picture of something you want to do: a finish line, a mountain, a dance floor, a game with your kids.")}</p>
        <p className="leading-snug text-[var(--soft)]">{t("Only you can see your pictures, and no AI looks at them. {name} knows the dream, and brings it up when you skip.", { name: mentor.name })}</p>
      </section>
      {dreams.map((dream) => <Pinned key={dream.id} dream={dream} />)}
      {adding ? (
        <Pin onDone={() => setAdding(false)} />
      ) : full ? (
        <p className="px-1 text-[var(--soft)]">{t("Your wall is full. Take one down to pin another.")}</p>
      ) : (
        <button type="button" onClick={() => setAdding(true)} className="gold-key mx-1 mb-2">
          <Icon name="camera" className="size-5" /> {dreams.length ? t("Pin another dream") : t("Pin my first dream")}
        </button>
      )}
      <GearShelf gear={progress.gear} xp={progress.xp} />
    </div>
  );
}

function Pinned({ dream }: { dream: Dream }) {
  const queries = useQueryClient();
  const down = useMutation({ mutationFn: takeDreamDown, onSuccess: (fresh) => queries.setQueryData(["dashboard"], fresh) });
  return (
    <figure className="slate grid gap-4 p-5">
      <Photo src={dreamPicture(dream.id)} alt="" className="aspect-[4/3] w-full" />
      <figcaption className="grid gap-2">
        <span className="font-pixel text-2xl leading-tight font-bold break-words">{dream.words}</span>
        {dream.why && <span className="text-lg leading-snug break-words">{dream.why}</span>}
        <span className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
          <span className="plate font-pixel font-semibold">{waited(dream.days)}</span>
          <button type="button" disabled={down.isPending} onClick={() => down.mutate(dream.id)} className="min-h-11 font-bold underline underline-offset-4">{t("Take it down")}</button>
        </span>
        <span role="alert" className="font-bold empty:hidden">{down.error?.message}</span>
      </figcaption>
    </figure>
  );
}

function Pin({ onDone }: { onDone: () => void }) {
  const queries = useQueryClient();
  const [words, setWords] = useState("");
  const [why, setWhy] = useState("");
  const [picture, setPicture] = useState<{ blob: Blob; url: string } | null>(null);
  const choose = useMutation({
    mutationFn: (file: File) => shrink(file, WALL),
    onSuccess: (blob) => setPicture({ blob, url: URL.createObjectURL(blob) }),
  });
  const pin = useMutation({
    mutationFn: pinDream,
    onSuccess: (fresh) => {
      queries.setQueryData(["dashboard"], fresh);
      onDone();
    },
  });
  useEffect(() => () => {
    if (picture) URL.revokeObjectURL(picture.url);
  }, [picture]);
  const ready = picture && words.trim().length >= 3;
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        if (ready) pin.mutate({ words: words.trim(), why: why.trim(), picture: picture.blob });
      }}
      className="slate grid gap-6 p-6"
    >
      {picture && <Photo src={picture.url} alt={t("The picture you chose")} className="aspect-[4/3] w-full" />}
      <label className={`${picture ? "stone-key" : "gold-key gold-key-small"} mx-1 focus-within:outline-3 focus-within:outline-offset-4`}>
        <Icon name="camera" className="size-5" /> {picture ? t("Choose another") : t("Choose a picture")}
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          className="sr-only"
          onChange={(event) => {
            const file = event.target.files?.[0];
            event.target.value = "";
            if (file) choose.mutate(file);
          }}
        />
      </label>
      <Field label={t("What will you do?")}>
        <input value={words} onChange={(event) => setWords(event.target.value)} maxLength={80} placeholder={t("Climb Kedarkantha")} autoComplete="off" className="field" />
      </Field>
      <Field label={t("Why does it matter to you?")}>
        <textarea value={why} onChange={(event) => setWhy(event.target.value)} maxLength={140} rows={2} placeholder={t("My father climbed it at my age")} className="field resize-none py-3 leading-snug" />
      </Field>
      <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{pin.error?.message ?? choose.error?.message}</p>
      <div className="mx-1 mb-2 flex flex-wrap gap-x-6 gap-y-5">
        <button disabled={!ready || pin.isPending} className="gold-key gold-key-small grow disabled:opacity-60">{pin.isPending ? t("Pinning it") : t("Pin it")}</button>
        <button type="button" onClick={onDone} className="stone-key">{t("Cancel")}</button>
      </div>
    </form>
  );
}

const Field = ({ label, children }: { label: string; children: ReactNode }) => (
  <label className="grid gap-2 text-lg font-bold">
    {label}
    {children}
  </label>
);

/** What the avatar has earned on the way, and what comes next. */
function GearShelf({ gear, xp }: { gear: Gear[]; xp: number }) {
  const next = gear.find((item) => !item.earned);
  return (
    <section aria-labelledby="gear" className="slate grid gap-4 p-6">
      <h2 id="gear" className="font-pixel text-xl font-bold">{t("Your gear")}</h2>
      <ul className="grid grid-cols-5 gap-2.5">
        {gear.map((item) => (
          <li key={item.key} className="plate grid aspect-square place-items-center p-2">
            <Art name={`gear-${item.key}`} alt={item.earned ? t("{name}, earned", { name: t(item.name) }) : t("{name} at {xp} XP", { name: t(item.name), xp: item.xp })} className={`max-h-full w-auto object-contain ${item.earned ? "" : "badge-locked"}`} />
          </li>
        ))}
      </ul>
      <p className="leading-snug">{next ? t("Next: {name} in {xp} XP. It will stand beside you.", { name: t(next.name), xp: next.xp - xp }) : t("You’ve earned everything. It all stands beside you.")}</p>
    </section>
  );
}
