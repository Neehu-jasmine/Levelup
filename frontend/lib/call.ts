"use client";

import type { ConversationAgent } from "@sarvam/voice-agents-sdk/browser";
import { call } from "./api";
import type { Language } from "./languages";
import { t } from "./text";
import type { TalkAction } from "./voice";

export type CallLine = { from: "you" | "mentor"; text: string };
type Ready = { ready: boolean; left: number; minutes: number };
type Started = { id: string; facts: Record<string, string>; resting: boolean };
/** Something the mentor changed during the call, in the player's language. */
export type CallChange = { text: string; action: TalkAction | null };
type Heard = { mode: "coach" | "support" | "emergency" | "crisis"; help: string | null };

type Listener = {
  onAnswer: () => void;
  onSpeaking: (mentor: boolean) => void;
  onLine: (line: CallLine) => void;
  /** Everything that the mentor has changed so far. */
  onChanges: (changes: CallChange[]) => void;
  /** Something the player said needs real help, which stays on the screen. */
  onHelp: (help: string) => void;
  onEnd: () => void;
};
export type LiveCall = { hangUp: () => void; mute: (muted: boolean) => void };

/** Voice Agents calls languages by name. Hinglish is Hindi there. */
const SPOKEN: Record<Language, string> = {
  english: "English", hinglish: "Hindi", hindi: "Hindi", telugu: "Telugu", tamil: "Tamil", kannada: "Kannada",
  malayalam: "Malayalam", marathi: "Marathi", bengali: "Bengali", gujarati: "Gujarati", punjabi: "Punjabi", odia: "Odia",
};
/** The app writes Hinglish in Latin letters, which a Hindi voice reads badly. These are only heard and captioned. */
const HINGLISH = {
  fresh: "{name}, मैं {mentor} हूँ। आज training की, या फिर कोई नया बहाना ready है?",
  resting: "{name}, मैं {mentor} हूँ। पता है आज तुम rest पर हो, और rest भी count होता है। कैसा feel हो रहा है?",
};
const RATE = 16000;
/** The mentor's last words may still be playing when the line closes. */
const LAST_WORDS = 3000;
const PATIENCE = 15_000;
/** How often the app asks what the mentor has changed. Sarvam tells only our server. */
const LOOK = 2000;

export const getCalls = async (): Promise<Ready> => (await call("/calls")).json();

function opening(language: Language, resting: boolean, name: string, mentor: string): string {
  if (language === "hinglish") return HINGLISH[resting ? "resting" : "fresh"].replace("{name}", name).replace("{mentor}", mentor);
  return resting
    ? t("{name}, this is {mentor}. I know you are resting today, and that counts. How are you feeling?", { name, mentor })
    : t("{name}, this is {mentor}. Have you trained today, or do you have a fresh excuse ready?", { name, mentor });
}

/** Rings the mentor. The agent runs at Sarvam, and our server hands out one private address for each call. */
export async function callMentor(language: Language, on: Listener): Promise<LiveCall> {
  try {
    // Asked for first, so that a blocked microphone never uses up a call.
    (await navigator.mediaDevices.getUserMedia({ audio: true })).getTracks().forEach((track) => track.stop());
  } catch {
    throw new Error(t("The microphone is blocked. Allow it in your browser, or type instead."));
  }
  const [{ ConversationAgent, BrowserAudioInterface, AgentState, InteractionType }, { id, facts, resting }] = await Promise.all([
    import("@sarvam/voice-agents-sdk/browser"),
    call("/calls", { method: "POST" }).then((answer): Promise<Started> => answer.json()),
  ]);
  let over = false;
  let answer = () => {};
  const answered = new Promise<true>((resolve) => (answer = () => resolve(true)));

  const check = async (text: string) => {
    const answer = await call(`/calls/${id}/heard`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: text.slice(0, 500) }),
    }).catch(() => null);
    const heard: Heard | null = answer && (await answer.json());
    if (heard?.help) on.onHelp(heard.help);
  };

  const agent: ConversationAgent = new ConversationAgent({
    apiKey: "", // The key is on our server, which stands in for Sarvam at `baseUrl`.
    baseUrl: `/api/v1/calls/${id}/`,
    platform: "browser",
    audioInterface: new BrowserAudioInterface(RATE),
    config: {
      org_id: "-",
      workspace_id: "-",
      app_id: "-",
      user_identifier_type: "custom",
      user_identifier: id,
      interaction_type: InteractionType.CALL,
      input_sample_rate: RATE,
      output_sample_rate: RATE,
      agent_variables: facts,
      initial_language_name: SPOKEN[language] as never,
      initial_bot_message: opening(language, resting, facts.player_name, facts.mentor_name),
    },
    stateCallback: (state) => {
      if (![AgentState.IDLE, AgentState.CONNECTING, AgentState.ERROR].includes(state)) answer();
      on.onSpeaking(state === AgentState.SPEAKING);
    },
    transcriptCallback: async ({ role, content }) => {
      if (!content?.trim()) return;
      const from = role === "user" ? "you" : "mentor";
      on.onLine({ from, text: content.trim() });
      if (from === "you") void check(content.trim());
    },
  });

  let seen = 0;
  const look = async () => {
    const changes: CallChange[] | null = await call(`/calls/${id}/changes`)
      .then((answer) => answer.json())
      .catch(() => null);
    if (!changes || changes.length <= seen) return;
    seen = changes.length;
    on.onChanges(changes);
  };
  let looking: ReturnType<typeof setInterval> | undefined;

  const end = () => {
    if (over) return;
    over = true;
    clearInterval(looking);
    void agent.stop().catch(() => {});
    // The last change may have been made just before the goodbye. Nobody waits long for it.
    void Promise.race([look(), new Promise((resolve) => setTimeout(resolve, LOOK))]).then(on.onEnd);
  };
  try {
    await agent.start();
    // Sarvam's own waitForConnect also says yes while the line is still opening, even if it then drops.
    const dropped = agent.waitForDisconnect().then(() => false);
    const late = new Promise<false>((resolve) => setTimeout(() => resolve(false), PATIENCE));
    if (!(await Promise.race([answered, dropped, late]))) throw new Error(t("Your mentor didn’t pick up. Try again in a moment."));
  } catch (problem) {
    over = true;
    void agent.stop().catch(() => {});
    throw problem;
  }
  on.onAnswer();
  looking = setInterval(() => void look(), LOOK);
  void agent.waitForDisconnect().then(() => setTimeout(end, over ? 0 : LAST_WORDS));
  return { hangUp: end, mute: (muted) => (muted ? agent.mute() : agent.unmute()) };
}
