"use client";

import { create } from "zustand";
import type { Slug } from "./api";
import { onlyVoices } from "./handsfree";

/** Original loops, made by art/music.py. Half a second on both sides hides the repeat. */
const TRACKS: Record<Slug, { name: string; seconds: number }> = {
  naruto: { name: "Dusk Sprint", seconds: 53.333333 },
  avengers: { name: "Launch Window", seconds: 59.076916 },
  harry_potter: { name: "Moonlit Gallop", seconds: 55.652177 },
};
const ORDER = Object.keys(TRACKS) as Slug[];
const LEAD_IN = 0.5;
const LOUDNESS = [0.1, 0.22, 0.4, 0.75];
/** What is left of the music while somebody speaks. */
const UNDER_A_VOICE = 0.1;
const DURING_REST = 0.55;
/** The microphone hears the speaker a little late, so the loudest moment of this long counts. */
const LOOKS_BACK = 8;

export type MusicChange = "on" | "off" | "next" | "louder" | "softer";

type Music = {
  playing: boolean;
  track: Slug;
  /** Place in LOUDNESS. */
  volume: number;
  /** Starts the music of a universe, or goes on with the last one. Call it once inside a tap. */
  start: (track?: Slug) => void;
  stop: () => void;
  change: (what: MusicChange) => void;
  /** Softer and darker between two exercises. */
  rest: (resting: boolean) => void;
  /** The music gives way as long as this says so. */
  giveWayTo: (somebodySpeaks: (() => boolean) | null) => void;
};

let context: AudioContext | null = null;
let out: { dark: BiquadFilterNode; gain: GainNode; ears: AnalyserNode } | null = null;
let source: AudioBufferSourceNode | null = null;
let watch: ReturnType<typeof setInterval> | undefined;
let resting = false;
let speaks: (() => boolean) | null = null;
const loaded = new Map<Slug, Promise<AudioBuffer>>();
const lately: number[] = [];

function connect() {
  context ??= new AudioContext();
  void context.resume();
  if (out) return context;
  out = { dark: context.createBiquadFilter(), gain: context.createGain(), ears: context.createAnalyser() };
  out.dark.type = "lowpass";
  out.dark.frequency.value = 18_000;
  out.gain.gain.value = 0;
  out.ears.fftSize = 2048;
  out.dark.connect(out.gain).connect(context.destination);
  onlyVoices(out.gain).connect(out.ears);
  return context;
}

function load(track: Slug) {
  const found =
    loaded.get(track) ??
    fetch(`/music/${track}.mp3`)
      .then((response) => (response.ok ? response.arrayBuffer() : Promise.reject(new Error("no music"))))
      .then((bytes) => context!.decodeAudioData(bytes));
  loaded.set(track, found);
  found.catch(() => loaded.delete(track));
  return found;
}

export const trackName = (track: Slug) => TRACKS[track].name;

/** How loud the music is right now where voices are, from 0 to 1. */
export function musicLevel() {
  if (!out || !source) return 0;
  const wave = new Float32Array(out.ears.fftSize);
  out.ears.getFloatTimeDomainData(wave);
  lately.push(Math.sqrt(wave.reduce((sum, x) => sum + x * x, 0) / wave.length));
  if (lately.length > LOOKS_BACK) lately.shift();
  return Math.max(...lately);
}

export const useMusic = create<Music>((set, get) => {
  function settle() {
    if (!context || !out) return;
    const now = context.currentTime;
    const voice = speaks?.() ?? false;
    const loud = get().playing ? LOUDNESS[get().volume] * (voice ? UNDER_A_VOICE : resting ? DURING_REST : 1) : 0;
    out.gain.gain.setTargetAtTime(loud, now, voice ? 0.04 : 0.25);
    out.dark.frequency.setTargetAtTime(resting ? 1_400 : 18_000, now, 0.3);
  }

  async function play(track: Slug) {
    const speaker = connect();
    set({ playing: true, track });
    try {
      const sound = await load(track);
      if (!get().playing || get().track !== track) return;
      source?.stop();
      source = speaker.createBufferSource();
      source.buffer = sound;
      source.loop = true;
      source.loopStart = LEAD_IN;
      source.loopEnd = LEAD_IN + TRACKS[track].seconds;
      source.connect(out!.dark);
      source.start(0, LEAD_IN);
      clearInterval(watch);
      watch = setInterval(settle, 100);
    } catch {
      // A workout goes on without music.
      if (get().track === track) set({ playing: false });
    }
  }

  return {
    playing: false,
    track: "naruto",
    volume: 2,
    start: (track) => void play(track ?? get().track),
    stop() {
      set({ playing: false });
      clearInterval(watch);
      settle();
      source?.stop(context!.currentTime + 1);
      source = null;
      lately.length = 0;
    },
    change(what) {
      const { playing, track, volume, start, stop } = get();
      if (what === "on" && !playing) start();
      if (what === "off" && playing) stop();
      if (what === "next") start(ORDER[(ORDER.indexOf(track) + 1) % ORDER.length]);
      if (what === "louder" || what === "softer") {
        set({ volume: Math.min(LOUDNESS.length - 1, Math.max(0, volume + (what === "louder" ? 1 : -1))) });
      }
    },
    rest: (now) => void (resting = now),
    giveWayTo: (now) => void (speaks = now),
  };
});
