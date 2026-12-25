"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRef } from "react";
import { changeAvatar, type Gear } from "@/lib/api";
import { AVATARS, type AvatarSlug, type Mood } from "@/lib/avatar";
import { Art } from "./Art";
import { t } from "@/lib/text";

/** The whole character, standing on a training ground. Earned gear stands beside them, and from the second rank on an aura grows behind. */
export function AvatarFigure({ avatar, tier = 1, gear = [] }: { avatar: AvatarSlug; tier?: number; gear?: Gear[] }) {
  return (
    <div className="avatar">
      {tier > 1 && <span aria-hidden className={`aura aura-${tier}`} />}
      <span aria-hidden className="avatar-shadow" />
      <Art key={avatar} name={`avatar-${avatar}`} className="avatar-body relative h-full w-auto max-w-none" />
      {gear.map(({ key, name, earned }) => earned && <Art key={key} name={`gear-${key}`} alt={t(name)} className={`gear gear-${key}`} />)}
    </div>
  );
}

/** The character's face in a small frame, with today's mood on it. */
export function AvatarFace({ avatar, mood = "ready", className = "" }: { avatar: AvatarSlug; mood?: Mood; className?: string }) {
  return (
    <span className={`face block shrink-0 overflow-hidden ${className}`}>
      <Art name={`${avatar}-${mood}`} className="size-full object-cover" />
    </span>
  );
}

export function AvatarChoice({ value, onChange, disabled = false }: { value: AvatarSlug; onChange: (avatar: AvatarSlug) => void; disabled?: boolean }) {
  return (
    <fieldset disabled={disabled}>
      <legend className="mb-2 text-lg font-bold">{t("Your avatar")}</legend>
      <div className="grid grid-cols-2 gap-3.5">
        {AVATARS.map((option) => (
          <label key={option.value} className="grid">
            <input type="radio" name="avatar" className="peer sr-only" checked={option.value === value} onChange={() => onChange(option.value)} />
            <span className="chip pick flex flex-col items-center gap-3 p-4 text-center leading-tight sm:flex-row sm:p-3 sm:pb-4 sm:text-left font-bold peer-focus-visible:outline-3 peer-focus-visible:outline-offset-4">
              <AvatarFace avatar={option.value} mood={option.value === value ? "happy" : "ready"} className="size-16 sm:size-20" />
              {t(option.label)}
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}

/** Lets someone who is already playing swap to the other avatar. */
export function ChangeAvatar({ avatar }: { avatar: AvatarSlug }) {
  const queries = useQueryClient();
  const dialog = useRef<HTMLDialogElement>(null);
  const change = useMutation({
    mutationFn: changeAvatar,
    onSuccess: (fresh) => queries.setQueryData(["dashboard"], fresh),
  });
  return (
    <>
      <button type="button" onClick={() => dialog.current!.showModal()} className="min-h-11 underline underline-offset-4">
        {t("Change my avatar")}
      </button>
      <dialog ref={dialog} aria-label={t("Change your avatar")} className="slate m-auto w-[min(30rem,calc(100vw-2rem))] p-7 backdrop:bg-black/70">
        <AvatarChoice value={avatar} disabled={change.isPending} onChange={(chosen) => change.mutate(chosen)} />
        <p role="alert" className="mt-3 font-bold empty:hidden">{change.error?.message}</p>
        <button type="button" onClick={() => dialog.current!.close()} className="gold-key gold-key-small mx-1 mt-7 mb-2">{t("Done")}</button>
      </dialog>
    </>
  );
}
