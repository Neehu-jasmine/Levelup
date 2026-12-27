import { call } from "./api";
import type { Language } from "./languages";

export type About = "like" | "problem" | "idea";
export type NewFeedback = { about: About; words: string; may_quote: boolean };
export type Sent = NewFeedback & { id: string; sent_at: string };
/** One message in the maker's inbox. */
export type Received = Sent & { name: string | null; plays: boolean; language: Language; shown: boolean };
/** One that its writer and the maker both agreed to show to everybody. */
export type Shown = Pick<Received, "id" | "about" | "words" | "language" | "name">;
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
export const showOnMainPage = (key: string, id: string, shown: boolean) =>
  call(`/inbox/${id}`, { method: "PUT", headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" }, body: JSON.stringify({ shown }) });
export const getWall = async (): Promise<Shown[]> => (await call("/feedback/wall", { cache: "no-store" })).json();
