"use client";

import { create } from "zustand";
import { ApiError, hearVictory, sayClip, sayText } from "./api";

export type VoiceState = "idle" | "recording" | "thinking" | "speaking";
type Mode = "coach" | "support" | "emergency" | "crisis";
type Intent = "excuse" | "doubt" | "win" | "accept" | "talk";

type Voice = {
  state: VoiceState;
  heard: string;
  reply: string;
  mode: Mode | null;
  intent: Intent | null;
  problem: string;
  listen: () => Promise<void>;
  send: () => void;
  type: (text: string) => Promise<void>;
  /** Lets sound play later without another tap. Call it inside a tap. */
  wake: () => void;
  /** The mentor reacts to a mission that was just finished. */
  celebrate: () => Promise<void>;
  hush: () => void;
};

const LONGEST_CLIP = 25_000;
const SHORTEST_CLIP = 400;

let recorder: MediaRecorder | null = null;
let wanted = false;
let player: HTMLAudioElement | null = null;

export const useVoice = create<Voice>((set, get) => {
  async function converse(ask: () => Promise<Response>) {
    set({ state: "thinking", heard: "", reply: "", mode: null, intent: null, problem: "" });
    try {
      const response = await ask();
      for await (const { name, data } of readEvents(response)) {
        if (name === "transcript") set({ heard: data.text });
        if (name === "audio") void speak(data.url);
        if (name === "reply") set({ reply: data.text, mode: data.mode as Mode, intent: data.intent as Intent });
        if (name === "error") set({ problem: data.message });
      }
    } catch (error) {
      // 409: this mission has been celebrated already, so there is nothing to say.
      if (!(error instanceof ApiError && error.status === 409)) set({ problem: (error as Error).message });
    }
    if (get().state === "thinking") set({ state: "idle" });
  }

  async function speak(url: string) {
    const audio = player!;
    audio.onplaying = () => set({ state: "speaking" });
    audio.onended = audio.onpause = () => {
      if (get().state === "speaking") set({ state: "idle" });
    };
    try {
      const response = await fetch(url);
      if (!response.ok) throw new Error((await response.json()).detail);
      await playAsItArrives(audio, response);
    } catch (error) {
      if ((error as Error).name === "AbortError") return;
      set({
        problem:
          (error as Error).name === "NotAllowedError"
            ? "Your browser blocked the sound. Tap the page once, then try again."
            : (error as Error).message,
      });
    }
  }

  return {
    state: "idle",
    heard: "",
    reply: "",
    mode: null,
    intent: null,
    problem: "",

    async listen() {
      if (recorder || get().state === "thinking") return;
      wanted = true;
      wakePlayer();
      let mic: MediaStream;
      try {
        mic = await navigator.mediaDevices.getUserMedia({ audio: true });
      } catch {
        set({ problem: "The microphone is blocked. Allow it in your browser, or type instead." });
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
          set({ state: "idle", problem: "That was too short. Tap, speak, then tap again." });
          return;
        }
        void converse(() => sayClip(new Blob(chunks, { type: current.mimeType })));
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
      await converse(() => sayText(text));
    },

    wake: wakePlayer,
    celebrate: () => converse(hearVictory),

    hush() {
      wanted = false;
      if (recorder?.state === "recording") {
        recorder.onstop = null;
        recorder.stream.getTracks().forEach((track) => track.stop());
        recorder = null;
      }
      player?.pause();
      set({ state: "idle", heard: "", reply: "", mode: null, intent: null, problem: "" });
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
const SILENCE =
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
