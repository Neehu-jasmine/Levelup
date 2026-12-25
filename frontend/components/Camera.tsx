"use client";

import { useEffect, useRef, useState } from "react";
import { beep } from "@/lib/sound";
import { t } from "@/lib/text";
import { getTicket, type Shot, snap, whereAmI } from "@/lib/visits";
import { Icon } from "./Icon";

const CHOICE = "levelup-visit-place";

/** The live camera across the whole screen. There is no way to pick an old picture, on purpose. */
export function Camera({ title, gymSaved, busy, problem, onShot, onClose }: {
  title: string;
  gymSaved: boolean;
  busy: boolean;
  problem?: string;
  onShot: (shot: Shot) => void;
  onClose: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const video = useRef<HTMLVideoElement>(null);
  const [live, setLive] = useState(false);
  const [trouble, setTrouble] = useState("");
  const [taken, setTaken] = useState<{ photo: Blob; url: string; ticket: string } | null>(null);
  const [usePlace, setUsePlace] = useState(() => localStorage.getItem(CHOICE) === "yes");
  const [looking, setLooking] = useState(false);

  useEffect(() => {
    dialog.current!.showModal();
    let stream: MediaStream | null = null;
    let gone = false;
    navigator.mediaDevices?.getUserMedia({ video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 }, height: { ideal: 960 } } }).then(
      (opened) => {
        if (gone) return opened.getTracks().forEach((track) => track.stop());
        stream = opened;
        video.current!.srcObject = opened;
      },
      (error: DOMException) => setTrouble(error.name === "NotAllowedError"
        ? t("The camera is blocked. Allow it for this site in your browser’s settings, then try again.")
        : t("This device has no camera that LEVELUP can use. Open LEVELUP on a phone instead.")),
    ) ?? setTrouble(t("This device has no camera that LEVELUP can use. Open LEVELUP on a phone instead."));
    return () => {
      gone = true;
      stream?.getTracks().forEach((track) => track.stop());
    };
  }, []);
  useEffect(() => () => void (taken && URL.revokeObjectURL(taken.url)), [taken]);

  async function shoot() {
    try {
      beep(1200, 0.06);
      const [photo, ticket] = await Promise.all([snap(video.current!), getTicket()]);
      setTrouble("");
      setTaken({ photo, ticket, url: URL.createObjectURL(photo) });
    } catch (error) {
      setTrouble((error as Error).message);
    }
  }
  async function send() {
    localStorage.setItem(CHOICE, usePlace ? "yes" : "no");
    setLooking(usePlace);
    const place = usePlace ? await whereAmI() : null;
    setLooking(false);
    onShot({ photo: taken!.photo, ticket: taken!.ticket, place });
  }
  const working = busy || looking;

  return (
    <dialog ref={dialog} aria-label={title} onCancel={(event) => { event.preventDefault(); if (!working) onClose(); }} className="m-0 h-dvh max-h-none w-screen max-w-none bg-[#0a0a14] text-white">
      <div className="mx-auto grid h-full max-w-3xl grid-rows-[auto_1fr_auto]">
        <header className="flex items-center justify-between gap-4 p-4">
          <h2 className="font-pixel text-2xl leading-tight font-bold">{title}</h2>
          <button type="button" disabled={working} onClick={onClose} className="min-h-11 px-2 font-bold underline underline-offset-4">{t("Close")}</button>
        </header>
        <div className="viewfinder relative mx-4 min-h-0 overflow-hidden bg-black">
          <video ref={video} autoPlay playsInline muted onPlaying={() => setLive(true)} className="size-full object-cover" />
          {taken && <img src={taken.url} alt={t("Your photo")} className="absolute inset-0 size-full object-cover" />}
          {!live && !trouble && <p className="absolute inset-0 grid place-content-center font-bold">{t("Opening the camera")}</p>}
        </div>
        <footer className="grid gap-4 p-5 pb-8">
          <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{problem || trouble}</p>
          {taken ? (
            <>
              <label className="flex items-start gap-3 leading-snug">
                <input type="checkbox" checked={usePlace} disabled={working} onChange={(event) => setUsePlace(event.target.checked)} className="mt-0.5 size-6 shrink-0 accent-[#ffc53d]" />
                <span>{gymSaved ? t("Also check that I’m at my gym, for 10 XP more. Only the distance is kept.") : t("Also remember this place as my gym, for 10 XP more. You can delete it at any time.")}</span>
              </label>
              <div className="mx-1 grid grid-cols-2 gap-6">
                <button type="button" disabled={working} onClick={() => setTaken(null)} className="stone-key">{t("Take again")}</button>
                <button type="button" disabled={working} onClick={send} className="gold-key">{looking ? t("Checking the location") : working ? t("One moment") : t("Use this photo")}</button>
              </div>
            </>
          ) : (
            <>
              <p className="text-center leading-snug">{t("Show the entrance or the room. Please keep other people out of the picture.")}</p>
              <button type="button" disabled={!live} aria-label={t("Take the photo")} onClick={shoot} className="mic mx-auto grid size-20 place-items-center disabled:opacity-40"><Icon name="camera" className="size-9" /></button>
            </>
          )}
        </footer>
      </div>
    </dialog>
  );
}
