"use client";

import { create } from "zustand";
import { ApiError, type Guest, hearAboutBoss, hearAboutGym, hearAboutQuests, hearAboutRecovery, hearAboutSquad, hearAboutSteps, hearReport, hearVictory, sayClip, sayText, type ModelStep } from "./api";
import type { LiveAction } from "./gym";
import { t } from "./text";

export type VoiceState = "idle" | "recording" | "thinking" | "speaking";
type Mode = "coach" | "support" | "emergency" | "crisis";
type Intent = "excuse" | "doubt" | "win" | "accept" | "talk";

type Voice = {
  state: VoiceState;
  heard: string;
  reply: string;
  /** The reply in English, when it was in another language. */
  english: string;
  mode: Mode | null;
  intent: Intent | null;
  /** Said in Cheer Mode, so nothing around it teases either. */
  cheer: boolean;
  /** The mentor changed today's mission because of this excuse. */
  twist: string | null;
  /** The dream the mentor just threw back, to show beside the reply. */
  dream: string | null;
  problem: string;
  /** What each Sarvam model did for the last reply. */
  steps: ModelStep[];
  /** Set on the front page, where nobody has a character yet. */
  guest: Guest | null;
  /** Records until `send`. The mentor answers, unless `then` wants the recording for itself. */
  listen: (then?: (clip: Blob) => Promise<void>) => Promise<void>;
  send: () => void;
  type: (text: string) => Promise<void>;
  /** Lets sound play later without another tap. Call it inside a tap. */
  wake: () => void;
  /** The mentor reacts to a mission, or the dare on the front page, that was just finished. */
  celebrate: () => Promise<void>;
  /** The mentor on what was done, left out or skipped at the gym. */
  aboutGym: () => Promise<void>;
  /** The mentor comments on this week’s boss. */
  aboutBoss: () => Promise<void>;
  /** The mentor on today’s steps. */
  aboutSteps: () => Promise<void>;
  /** The mentor in front of the Quest Board. */
  aboutQuests: () => Promise<void>;
  /** The mentor on how much of the squad's work is the player's. */
  aboutSquad: () => Promise<void>;
  /** The mentor on how recovered the player is. */
  aboutRecovery: () => Promise<void>;
  /** The mentor reads out how the promise is going. */
  report: () => Promise<void>;
  /** An order during a gym workout. The app does what comes back in `act` before the mentor speaks. */
  order: (ask: () => Promise<Response>, act: (action: LiveAction) => void, muted: boolean) => Promise<void>;
  hush: () => void;
};

const LONGEST_CLIP = 25_000;
const SHORTEST_CLIP = 400;

let recorder: MediaRecorder | null = null;
let wanted = false;
let player: HTMLAudioElement | null = null;

export const useVoice = create<Voice>((set, get) => {
  const quiet = { heard: "", reply: "", english: "", mode: null, intent: null, cheer: false, twist: null, dream: null, problem: "", steps: [] };
  let voiceDelay = 0; // seconds from asking for the voice to hearing it
  const timed = (steps: ModelStep[]) => steps.map((step) => (step.step === "spoke" ? { ...step, seconds: voiceDelay } : step));

  async function converse(ask: () => Promise<Response>) {
    voiceDelay = 0;
    set({ ...quiet, state: "thinking" });
    try {
      const response = await ask();
      for await (const { name, data } of readEvents(response)) {
        if (name === "transcript") set({ heard: data.text });
        if (name === "audio") void speak(data.url);
        if (name === "reply") set({ reply: data.text, mode: data.mode as Mode, intent: data.intent as Intent, cheer: Boolean(data.cheer), twist: data.twist, dream: data.dream });
        if (name === "steps") set({ steps: timed((data as unknown as { steps: ModelStep[] }).steps) });
        if (name === "english") set({ english: data.text });
        if (name === "error") set({ problem: t(data.message) });
      }
    } catch (error) {
      // 409: this mission has been celebrated already, so there is nothing to say.
      if (!(error instanceof ApiError && error.status === 409)) set({ problem: (error as Error).message });
    }
    if (get().state === "thinking") set({ state: "idle" });
  }

  async function speak(url: string) {
    const audio = player!;
    const asked = performance.now();
    audio.onplaying = () => {
      voiceDelay ||= Math.round((performance.now() - asked) / 100) / 10;
      set({ state: "speaking", steps: timed(get().steps) });
    };
    audio.onended = audio.onpause = () => {
      if (get().state === "speaking") set({ state: "idle" });
    };
    try {
      const response = await fetch(url);
      if (!response.ok) throw new Error(t((await response.json()).detail));
      await playAsItArrives(audio, response);
    } catch (error) {
      if ((error as Error).name === "AbortError") return;
      set({
        problem:
          (error as Error).name === "NotAllowedError"
            ? t("Your browser blocked the sound. Tap the page once, then try again.")
            : (error as Error).message,
      });
    }
  }

  /** Ends only when the mentor has started to speak, so that an open microphone never hears the first word. */
  async function order(ask: () => Promise<Response>, act: (action: LiveAction) => void, muted: boolean) {
    if (get().state === "thinking") return;
    voiceDelay = 0;
    let voice: Promise<void> | undefined;
    // What was said last stays on the screen until there is something new: most sounds in a gym are not for the mentor.
    set({ state: "thinking", problem: "" });
    try {
      for await (const { name, data } of readEvents(await ask())) {
        if (name === "transcript") set({ ...quiet, heard: data.text });
        if (name === "action") act(data as unknown as LiveAction);
        if (name === "audio" && !muted) voice = speak(data.url);
        if (name === "reply") set({ reply: data.text, mode: data.mode as Mode });
        if (name === "steps") set({ steps: timed((data as unknown as { steps: ModelStep[] }).steps) });
        if (name === "english") set({ english: data.text });
        if (name === "error") set({ problem: t(data.message) });
      }
    } catch (error) {
      set({ problem: (error as Error).message });
    }
    await voice;
    if (get().state === "thinking") set({ state: "idle" });
  }

  return {
    state: "idle",
    ...quiet,
    guest: null,

    async listen(then) {
      if (recorder || get().state === "thinking") return;
      wanted = true;
      wakePlayer();
      let mic: MediaStream;
      try {
        mic = await navigator.mediaDevices.getUserMedia({ audio: true });
      } catch {
        set({ problem: t("The microphone is blocked. Allow it in your browser, or type instead.") });
        return;
      }
      const stopMic = () => mic.getTracks().forEach((track) => track.stop());
      if (!wanted) return stopMic();

      const chunks: Blob[] = [];
      const started = Date.now();
      const mimeType = ["audio/webm;codecs=opus", "audio/mp4"].find((type) =>
        MediaRecorder.isTypeSupported(type),
      );
      const current = new MediaRecorder(mic, mimeType ? { mimeType } : {});
      recorder = current;
      const limit = setTimeout(() => get().send(), LONGEST_CLIP);
      current.ondataavailable = (event) => chunks.push(event.data);
      current.onstop = () => {
        clearTimeout(limit);
        stopMic();
        recorder = null;
        if (Date.now() - started < SHORTEST_CLIP) {
          set({ state: "idle", problem: t("That was too short. Tap, speak, then tap again.") });
          return;
        }
        const clip = new Blob(chunks, { type: current.mimeType });
        if (!then) return void converse(() => sayClip(clip, get().guest));
        set({ state: "thinking" });
        void then(clip).finally(() => get().state === "thinking" && set({ state: "idle" }));
      };
      current.start();
      set({ state: "recording", problem: "" });
    },

    send() {
      wanted = false;
      if (recorder?.state === "recording") recorder.stop();
    },

    async type(text) {
      if (get().state === "thinking" || get().state === "recording") return;
      wakePlayer();
      await converse(() => sayText(text, get().guest));
    },

    wake: wakePlayer,
    order,
    celebrate: () => converse(() => hearVictory(get().guest)),
    async aboutGym() {
      wakePlayer();
      await converse(hearAboutGym);
    },
    async aboutBoss() {
      wakePlayer();
      await converse(hearAboutBoss);
    },
    async aboutQuests() {
      wakePlayer();
      await converse(hearAboutQuests);
    },
    async aboutSquad() {
      wakePlayer();
      await converse(hearAboutSquad);
    },
    async aboutRecovery() {
      wakePlayer();
      await converse(hearAboutRecovery);
    },
    async aboutSteps() {
      wakePlayer();
      await converse(hearAboutSteps);
    },
    async report() {
      wakePlayer();
      await converse(hearReport);
    },

    hush() {
      wanted = false;
      if (recorder?.state === "recording") {
        recorder.onstop = null;
        recorder.stream.getTracks().forEach((track) => track.stop());
        recorder = null;
      }
      player?.pause();
      set({ ...quiet, state: "idle" });
    },
  };
});

/** Called inside a tap, because Safari only lets an audio element play if a tap started it. */
function wakePlayer() {
  player ??= new Audio();
  player.pause();
  player.src = SILENCE;
  player.play().catch(() => {});
}
export const SILENCE =
  "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YQAAAAA=";

async function playAsItArrives(audio: HTMLAudioElement, response: Response) {
  if (!window.MediaSource?.isTypeSupported("audio/mpeg")) {
    audio.src = URL.createObjectURL(await response.blob());
    return audio.play();
  }
  const source = new MediaSource();
  audio.src = URL.createObjectURL(source);
  const playing = audio.play();
  await once(source, "sourceopen");
  const buffer = source.addSourceBuffer("audio/mpeg");
  const reader = response.body!.getReader();
  for (;;) {
    const { done, value } = await reader.read();
    if (done || source.readyState !== "open") break;
    buffer.appendBuffer(value);
    await once(buffer, "updateend");
  }
  if (source.readyState === "open") source.endOfStream();
  return playing;
}

const once = (target: EventTarget, name: string) =>
  new Promise((resolve) => target.addEventListener(name, resolve, { once: true }));

async function* readEvents(response: Response) {
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return;
    buffer += value;
    const events = buffer.split("\n\n");
    buffer = events.pop()!;
    for (const event of events) {
      const [name, data] = event.split("\n");
      yield {
        name: name.slice("event: ".length),
        data: JSON.parse(data.slice("data: ".length)) as Record<string, string>,
      };
    }
  }
}
