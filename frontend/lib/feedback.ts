import { call } from "./api";

export type About = "like" | "problem" | "idea";
export type NewFeedback = { about: About; words: string; may_quote: boolean };
export type Sent = NewFeedback & { id: string; sent_at: string };
/** One message in the maker's inbox. */
export type Received = Sent & { nickname: string; universe: string; language: string };

export const getMine = async (): Promise<Sent[]> => (await call("/feedback")).json();
/** `help` holds the emergency numbers when the words sound like danger. */
export const sendFeedback = async (feedback: NewFeedback): Promise<{ help: string | null }> =>
  (await call("/feedback", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(feedback) })).json();
export const takeBack = (id: string) => call(`/feedback/${id}`, { method: "DELETE" });
export const getInbox = async (key: string): Promise<Received[]> =>
  (await call("/inbox", { headers: { Authorization: `Bearer ${key}` }, cache: "no-store" })).json();
