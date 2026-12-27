"use client";

import { t } from "./text";

const LOOK_EVERY = 50; // ms
/** Shorter sounds are clinks, beeps and breaths. A quick “next” is not much longer. */
const SHORTEST_SPEECH = 200;
const SILENCE_ENDS_IT = 900;
const LONGEST = 12_000;
/** The recorder starts afresh this often while nobody speaks, so a clip never carries minutes of silence. */
const FRESH_START = 4_000;
/** A voice has to be this much louder than what the microphone picks up of the app's own music. */
const OVER_THE_MUSIC = 1.8;
/** For this long after the music first plays into an open microphone, it only learns how the music sounds from here. */
const GETS_USED_TO_MUSIC = 1_000;

/** The share of the music that comes back through the microphone. Learned once, then followed. */
let leak = 0;
let known = false;

/** Leaves out the drums, the bass and the hiss. Voices live in between. */
export function onlyVoices(sound: AudioNode): AudioNode {
  const low = new BiquadFilterNode(sound.context, { type: "highpass", frequency: 300 });
  const high = new BiquadFilterNode(sound.context, { type: "lowpass", frequency: 3_400 });
  return sound.connect(low).connect(high);
}

type Listener = {
  /** The microphone stays open, but nothing is recorded while this is true. */
  busy: () => boolean;
  /** How loud the app's music is, from 0 to 1. */
  music: () => number;
  onSpeaking: (speaking: boolean) => void;
  onClip: (clip: Blob) => void;
  onLost: (problem: string) => void;
};

/**
 * Listens until it is stopped and hands over one clip each time somebody speaks.
 * The browser itself decides what is speech, by loudness against the noise of the room.
 */
export async function listenHandsFree({ busy, music, onSpeaking, onClip, onLost }: Listener): Promise<() => void> {
  let mic: MediaStream;
  try {
    mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
  } catch {
    throw new Error(t("The microphone is blocked. Allow it in your browser, or type instead."));
  }
  const context = new AudioContext();
  const ears = context.createAnalyser();
  ears.fftSize = 2048;
  onlyVoices(context.createMediaStreamSource(mic)).connect(ears);
  await context.resume();
  const wave = new Float32Array(ears.fftSize);
  const mimeType = ["audio/webm;codecs=opus", "audio/mp4"].find((type) => MediaRecorder.isTypeSupported(type));

  let recorder: MediaRecorder | null = null;
  let began = 0;
  let spoken = 0;
  let quietSince = 0;
  let speaking = false;
  let room = 0.01;
  let musicSince = 0;
  let loudest = 0; // The music's usual level, which is slow to forget.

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
    const playing = music();
    if (busy()) return end(false);
    if (!recorder) chunks = begin();
    ears.getFloatTimeDomainData(wave);
    const loudness = Math.sqrt(wave.reduce((sum, x) => sum + x * x, 0) / wave.length);
    const now = Date.now();
    loudest = Math.max(playing, loudest * 0.995);
    // While the music gives way to a voice, the room's own noise would pass for a lot of music.
    const audible = playing > Math.max(0.005, loudest / 2);
    // A share of nothing counts too: with earphones or a good noise filter, no music comes back at all.
    const share = audible ? loudness / playing : 0;
    musicSince = audible ? musicSince || now : 0;
    known ||= audible && now - musicSince >= GETS_USED_TO_MUSIC;
    const learning = audible && !known;
    if (learning) leak = Math.max(leak, share);
    const loud = !learning && loudness > Math.max(0.01, room * 2.5, playing * leak * OVER_THE_MUSIC);
    // Slowly enough that a voice over the music is never taken for the music.
    if (audible && !learning && !speaking) leak += (share - leak) * (loud ? 0.01 : 0.03);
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
