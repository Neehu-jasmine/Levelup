import { call, type Dashboard } from "./api";

/** The real event the player is training for. */
export type Race = { name: string; day: string; area: string; link: string; days: number };
export type Place = { name: string; area: string; about: string; link: string };
export type Found = { events: (Place & { day: string })[]; places: Place[] };

const send = (method: string, body: unknown): RequestInit => ({ method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

export const getScout = async (): Promise<{ ready: boolean; left: number }> => (await call("/scout")).json();
export const sendScout = async (city: string): Promise<{ id: string }> => (await call("/scout", send("POST", { city }))).json();
/** `found` is null while the Scout is still searching. */
export const askScout = async (id: string): Promise<{ found: Found | null }> => (await call(`/scout/${id}`)).json();
export const chooseRace = async (search: string, link: string): Promise<Dashboard> => (await call("/race", send("PUT", { search, link }))).json();
export const dropRace = async (): Promise<Dashboard> => (await call("/race", { method: "DELETE" })).json();
