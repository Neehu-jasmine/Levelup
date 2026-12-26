import { call, type Dashboard, type Slug } from "./api";
import type { AvatarSlug } from "./avatar";

export type GoalKind = "workouts" | "minutes" | "steps";
export type Shares = { training: boolean; level: boolean; steps: boolean };
export type SquadBoss = { name: string; story: string; awake: boolean; health: number; left: number; beaten: boolean; days_left: number; xp: number };
export type SquadHit = { day: string; kind: Dashboard["boss"]["hits"][number]["kind"]; damage: number; who: string | null; you: boolean };
export type Goal = { kind: GoalKind; done: number; target: number; complete: boolean; xp: number };
/** Everything a member keeps to themselves is null. */
export type Member = {
  id: string;
  nickname: string;
  avatar: AvatarSlug;
  universe: Slug;
  you: boolean;
  leader: boolean;
  training: { points: number; days: boolean[] } | null;
  level: { level: number; rank: string } | null;
  steps: number | null;
};
export type Guild = {
  name: string;
  code: string;
  pace: number;
  leader: boolean;
  most: number;
  shares: Shares;
  boss: SquadBoss & { hits: SquadHit[]; wins: number };
  goals: Goal[];
  members: Member[];
};
export type GuildBrief = { name: string; members: number; boss: SquadBoss; won: { kind: GoalKind | "boss"; xp: number }[] };
export type Invite = { name: string; code: string; members: number; most: number };

const ask = async <T>(path: string, method = "GET", body?: unknown): Promise<T> =>
  (await call(path, { method, ...(body ? { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {}) })).json();
const hall = async (path = "", method = "GET", body?: unknown) => (await ask<{ guild: Guild | null }>(`/guild${path}`, method, body)).guild;

export const getGuild = () => hall();
export const startGuild = (name: string, shares: Shares) => hall("", "POST", { name, shares });
export const joinGuild = (code: string, shares: Shares) => hall("/join", "POST", { code, shares });
export const changeGuild = (name: string, pace: number) => hall("", "PUT", { name, pace });
export const leaveGuild = () => hall("", "DELETE");
export const changeShares = (shares: Shares) => hall("/shares", "PUT", shares);
export const renewCode = () => hall("/code", "POST");
export const removeMember = (id: string) => hall(`/members/${id}`, "DELETE");
export const getInvite = (code: string) => ask<Invite>(`/guild/invite/${encodeURIComponent(code)}`);
export const guildSeen = () => ask<Dashboard>("/guild/seen", "POST");

const SAVED = "levelup-invite";
/** An invite link ends in ?squad=CODE. It is kept until it is used, because a friend may have to make a character first. */
export function keepInvite() {
  const url = new URL(window.location.href);
  const code = url.searchParams.get("squad");
  if (!code) return;
  localStorage.setItem(SAVED, code.slice(0, 40));
  url.searchParams.delete("squad");
  window.history.replaceState(window.history.state, "", url);
}
export const keptInvite = () => localStorage.getItem(SAVED);
export const forgetInvite = () => localStorage.removeItem(SAVED);
export const inviteLink = (code: string) => `${window.location.origin}/play/?squad=${code}#guild`;
