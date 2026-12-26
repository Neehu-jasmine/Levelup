"use client";

import { t } from "./text";

const LOOK_EVERY = 50; // ms
/** Shorter sounds are clinks, beeps and breaths. */
const SHORTEST_SPEECH = 350;
const SILENCE_ENDS_IT = 900;
const LONGEST = 12_000;
/** The recorder starts afresh this often while nobody speaks, so a clip never carries minutes of silence. */
const FRESH_START = 4_000;

type Listener = {
  /** The microphone stays open, but nothing is recorded while this is true. */
  busy: () => boolean;
  onSpeaking: (speaking: boolean) => void;
  onClip: (clip: Blob) => void;
  onLost: (problem: string) => void;
};

/**
 * Listens until it is stopped and hands over one clip each time somebody speaks.
 * The browser itself decides what is speech, by loudness against the noise of the room.
 */
export async function listenHandsFree({ busy, onSpeaking, onClip, onLost }: Listener): Promise<() => void> {
  let mic: MediaStream;
  try {
    mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
  } catch {
    throw new Error(t("The microphone is blocked. Allow it in your browser, or type instead."));
  }
  const context = new AudioContext();
  const ears = context.createAnalyser();
  ears.fftSize = 2048;
  context.createMediaStreamSource(mic).connect(ears);
  await context.resume();
  const wave = new Float32Array(ears.fftSize);
  const mimeType = ["audio/webm;codecs=opus", "audio/mp4"].find((type) => MediaRecorder.isTypeSupported(type));

  let recorder: MediaRecorder | null = null;
  let began = 0;
  let spoken = 0;
  let quietSince = 0;
  let speaking = false;
  let room = 0.01;

  const begin = () => {
    const chunks: Blob[] = [];
    const current = new MediaRecorder(mic, mimeType ? { mimeType } : {});
    current.ondataavailable = ({ data }) => chunks.push(data);
    current.start();
    recorder = current;
    began = Date.now();
    spoken = 0;
    speaking = false;
    return chunks;
  };
  let chunks: Blob[] = [];
  const end = (use: boolean) => {
    const [current, parts] = [recorder, chunks];
    recorder = null;
    if (speaking) onSpeaking(false);
    speaking = false;
    if (!current || current.state === "inactive") return;
    current.onstop = () => use && onClip(new Blob(parts, { type: current.mimeType }));
    current.stop();
  };

  const look = setInterval(() => {
    if (busy()) return end(false);
    if (!recorder) chunks = begin();
    ears.getFloatTimeDomainData(wave);
    const loudness = Math.sqrt(wave.reduce((sum, x) => sum + x * x, 0) / wave.length);
    const now = Date.now();
    const loud = loudness > Math.max(0.012, room * 2.5);
    // The room's noise is learned quickly when it gets quieter, slowly when it gets louder.
    room += (loudness - room) * (loudness < room ? 0.2 : 0.004);
    if (loud) {
      spoken += LOOK_EVERY;
      quietSince = now;
      if (!speaking && spoken >= SHORTEST_SPEECH) onSpeaking((speaking = true));
    } else if (!speaking && now - quietSince > SILENCE_ENDS_IT) {
      spoken = 0;
      if (now - began > FRESH_START) end(false);
    }
    if (speaking && (now - quietSince > SILENCE_ENDS_IT || now - began > LONGEST)) end(true);
  }, LOOK_EVERY);

  const stop = () => {
    clearInterval(look);
    end(false);
    mic.getTracks().forEach((track) => track.stop());
    void context.close().catch(() => {});
  };
  mic.getTracks()[0].onended = () => {
    stop();
    onLost(t("The microphone was turned off."));
  };
  return stop;
}
