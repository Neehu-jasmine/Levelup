import { call } from "./api";
import type { Language } from "./languages";

export type About = "like" | "problem" | "idea";
export type NewFeedback = { about: About; words: string; may_quote: boolean };
export type Sent = NewFeedback & { id: string; sent_at: string };
/** One message in the maker's inbox. */
export type Received = Sent & { name: string | null; plays: boolean; language: string };
export type Note = NewFeedback & { name: string; language: Language };

export const getMine = async (): Promise<Sent[]> => (await call("/feedback")).json();
/** `help` holds the emergency numbers when the words sound like danger. */
const post = async (path: string, body: NewFeedback): Promise<{ help: string | null }> =>
  (await call(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })).json();
export const sendFeedback = (feedback: NewFeedback) => post("/feedback", feedback);
/** From somebody on the main page, who may not have a character. */
export const sendNote = (note: Note) => post("/feedback/visitor", note);
export const takeBack = (id: string) => call(`/feedback/${id}`, { method: "DELETE" });
export const getInbox = async (key: string): Promise<Received[]> =>
  (await call("/inbox", { headers: { Authorization: `Bearer ${key}` }, cache: "no-store" })).json();
