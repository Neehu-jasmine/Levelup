"use client";

import { useEffect, useRef, useState } from "react";
import { listenHandsFree } from "./handsfree";
import { musicLevel, useMusic } from "./music";
import { t } from "./text";
import { useVoice } from "./voice";

/** After this many sounds that were not meant for the mentor, the room is too loud to keep listening. */
const TOO_MUCH_NOISE = 4;
/** Half way there, the app's own music gets softer, in case that is the noise. */
const SOFTER_MUSIC = 2;

type Options = {
  /** Sends one clip to the mentor and carries out what comes back. */
  hear: (clip: Blob) => Promise<void>;
  /** True while the app itself speaks, so the microphone does not hear it. */
  noisy: () => boolean;
  /** Listening has stopped because nothing but noise came in. */
  onTooLoud?: () => void;
};

/** A microphone that stays open during a workout, on a screen that stays on. */
export function useHandsFree({ hear, noisy, onTooLoud }: Options) {
  const wake = useVoice((voice) => voice.wake);
  const [open, setOpen] = useState(false);
  const [opening, setOpening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [note, setNote] = useState("");
  const stop = useRef<(() => void) | null>(null);
  const missed = useRef(0);
  const spoken = useRef(false);
  /** The player looked at something else. Listening goes on when they come back. */
  const away = useRef(false);

  // The microphone outlives many renders, so it reaches the newest version of everything through this.
  const now = useRef({ hear, noisy, onTooLoud });
  now.current = { hear, noisy, onTooLoud };

  const close = (why = "") => {
    stop.current?.();
    stop.current = null;
    spoken.current = false;
    setOpen(false);
    setSpeaking(false);
    setNote(why);
  };

  /** True once it listens. Call it inside a tap the first time. */
  async function listen() {
    if (stop.current) return true;
    setNote("");
    setOpening(true);
    missed.current = 0;
    try {
      const started = await listenHandsFree({
        busy: () => useVoice.getState().state !== "idle" || now.current.noisy(),
        music: musicLevel,
        onSpeaking: (speaks) => {
          spoken.current = speaks;
          setSpeaking(speaks);
        },
        onLost: close,
        onClip: async (clip) => {
          const before = useVoice.getState().heard;
          useVoice.setState({ heard: "" });
          await now.current.hear(clip);
          const { heard, problem } = useVoice.getState();
          if (heard || problem) return void (missed.current = 0);
          useVoice.setState({ heard: before });
          missed.current += 1;
          if (missed.current === SOFTER_MUSIC) useMusic.getState().change("softer");
          if (missed.current < TOO_MUCH_NOISE) return;
          close(t("It is too loud here for hands-free. Tap to talk instead."));
          now.current.onTooLoud?.();
        },
      });
      if (gone.current) {
        started();
        return false;
      }
      stop.current = started;
      setOpen(true);
      // Hides the bar where notifications appear. iPhones don't let a website do this.
      if (matchMedia("(pointer: coarse)").matches) void document.documentElement.requestFullscreen?.().catch(() => {});
      return true;
    } catch (error) {
      setNote((error as Error).message);
      return false;
    } finally {
      setOpening(false);
    }
  }

  const gone = useRef(false);
  const again = useRef(listen);
  again.current = listen;
  useEffect(() => {
    gone.current = false;
    const look = () => {
      if (document.hidden && stop.current) {
        away.current = true;
        close();
      } else if (!document.hidden && away.current) {
        away.current = false;
        void again.current();
      }
    };
    const { giveWayTo } = useMusic.getState();
    giveWayTo(() => spoken.current || useVoice.getState().state !== "idle" || now.current.noisy());
    document.addEventListener("visibilitychange", look);
    return () => {
      gone.current = true;
      giveWayTo(null);
      document.removeEventListener("visibilitychange", look);
      stop.current?.();
      stop.current = null;
    };
  }, []);

  // A phone that locks itself stops listening.
  useEffect(() => {
    if (!open) return;
    const lock = navigator.wakeLock?.request("screen").catch(() => null);
    return () => {
      void lock?.then((held) => held?.release());
      if (document.fullscreenElement) void document.exitFullscreen().catch(() => {});
    };
  }, [open]);

  return { open, opening, speaking, note, setNote, listen, close, wake };
}
