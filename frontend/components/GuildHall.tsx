"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, type ReactNode, useCallback, useEffect, useState } from "react";
import type { Dashboard } from "@/lib/api";
import { dayAndDate, weekdays } from "@/lib/dates";
import { changeGuild, changeShares, forgetInvite, getGuild, getInvite, type Goal, type GoalKind, type Guild, type GuildBrief, guildSeen, inviteLink, joinGuild, keptInvite, leaveGuild, type Member, removeMember, renewCode, type Shares, startGuild } from "@/lib/guild";
import { plural, t } from "@/lib/text";
import { useVoice } from "@/lib/voice";
import { Art } from "./Art";
import { AvatarFace } from "./Avatar";
import { HITS } from "./Boss";
import { Icon } from "./Icon";
import { Portrait } from "./Portrait";
import { big, Wins } from "./Wins";

const REFRESH = 60_000;
const SHARES: { value: keyof Shares; label: string; note: string }[] = [
  { value: "training", label: "My training this week", note: "Which days you trained and the damage you did, with your name on it." },
  { value: "level", label: "My level and rank", note: "The number and the title, not how you earned them." },
  { value: "steps", label: "My steps this week", note: "The total from Monday on. It also counts for the squad’s step goal." },
];
const GOALS: { value: GoalKind; label: string }[] = [
  { value: "workouts", label: "Workouts together" },
  { value: "minutes", label: "Active minutes together" },
  { value: "steps", label: "Steps together" },
];

/** The Guild Hall: a private squad, its shared goals and the monster it fights together. */
export function GuildHall({ data, onTrain, onGym }: { data: Dashboard; onTrain: () => void; onGym: () => void }) {
  const { data: guild, error, refetch } = useQuery({ queryKey: ["guild"], queryFn: getGuild, refetchOnMount: "always", refetchInterval: REFRESH });
  if (guild === undefined) {
    return (
      <div className="grid justify-items-start gap-6">
        <p role={error ? "alert" : undefined} className="text-lg font-bold">{error?.message ?? t("Opening the doors of the hall.")}</p>
        {error && <button type="button" onClick={() => refetch()} className="stone-key">{t("Try again")}</button>}
      </div>
    );
  }
  return guild ? <Hall data={data} guild={guild} onTrain={onTrain} onGym={onGym} /> : <Door />;
}

/** Runs a change of the squad and puts the answer on screen. The home screen shows it too, so that is read again. */
function useChange<T>(change: (value: T) => Promise<Guild | null>, done?: () => void) {
  const queries = useQueryClient();
  return useMutation({
    mutationFn: change,
    onSuccess: (guild) => {
      queries.setQueryData(["guild"], guild);
      void queries.invalidateQueries({ queryKey: ["dashboard"] });
      done?.();
    },
  });
}

// Before the player has a squad

function Door() {
  const [invite] = useState(keptInvite);
  const [way, setWay] = useState<"join" | "start">(invite ? "join" : "start");
  return (
    <div className="grid gap-8">
      <header>
        <h1 className="font-pixel text-4xl leading-tight font-bold sm:text-6xl">{t("Guild Hall")}</h1>
        <p className="mt-1 max-w-2xl text-lg leading-snug">{t("Bring up to seven friends. You fight one monster together, and every workout you really finish hurts it.")}</p>
      </header>
      <div className="grid items-start gap-8 lg:grid-cols-[1fr_1.1fr]">
        <div className="harbour relative grid min-h-72 place-items-end justify-items-center overflow-hidden lg:min-h-[34rem]"><Art name="boss-squad" alt={t("A sea monster with eight arms")} className="kraken relative w-[84%] max-w-lg" /></div>
        <section className="slate grid gap-6 p-6">
          <div className="grid grid-cols-2 gap-3" role="group" aria-label={t("Your way in")}>
            <button type="button" aria-pressed={way === "start"} onClick={() => setWay("start")} className="chip choice min-h-13 px-3 font-pixel text-lg font-semibold">{t("Start a squad")}</button>
            <button type="button" aria-pressed={way === "join"} onClick={() => setWay("join")} className="chip choice min-h-13 px-3 font-pixel text-lg font-semibold">{t("Join a friend")}</button>
          </div>
          {way === "start" ? <Start /> : <Join first={invite ?? ""} />}
        </section>
      </div>
    </div>
  );
}

function Start() {
  const [name, setName] = useState("");
  const [shares, setShares] = useState<Partial<Shares>>({});
  const start = useChange((chosen: Shares) => startGuild(name, chosen), forgetInvite);
  return (
    <Entry shares={shares} onShares={setShares} ready={name.trim().length > 1} busy={start.isPending} problem={start.error?.message} button={t("Open the hall")} onSubmit={start.mutate}>
      <label className="grid gap-2 font-bold">
        {t("The squad’s name")}
        <input value={name} onChange={(event) => setName(event.target.value)} maxLength={24} autoComplete="off" className="field" />
      </label>
    </Entry>
  );
}

function Join({ first }: { first: string }) {
  const [code, setCode] = useState(first);
  const [shares, setShares] = useState<Partial<Shares>>({});
  const plain = code.replace(/[^a-z0-9]/gi, "").toUpperCase();
  const invite = useQuery({ queryKey: ["invite", plain], queryFn: () => getInvite(plain), enabled: plain.length === 8, retry: false });
  const join = useChange((chosen: Shares) => joinGuild(plain, chosen), forgetInvite);
  return (
    <Entry shares={shares} onShares={setShares} ready={invite.isSuccess} busy={join.isPending} problem={join.error?.message ?? invite.error?.message} button={t("Join the squad")} onSubmit={join.mutate}>
      <label className="grid gap-2 font-bold">
        {t("Your friend’s code")}
        <input value={code} onChange={(event) => setCode(event.target.value)} maxLength={16} autoComplete="off" autoCapitalize="characters" spellCheck={false} className="field font-pixel text-2xl tracking-widest" />
      </label>
      {invite.data && <p className="flex items-baseline justify-between gap-4 bg-[#0003] px-4 py-3 shadow-[inset_0_0_0_2px_var(--accent)]"><span className="font-pixel text-2xl leading-tight font-bold">{invite.data.name}</span><span className="shrink-0">{t("{n} of {most} places taken", { n: invite.data.members, most: invite.data.most })}</span></p>}
    </Entry>
  );
}

function Entry({ shares, onShares, ready, busy, problem, button, onSubmit, children }: { shares: Partial<Shares>; onShares: (shares: Partial<Shares>) => void; ready: boolean; busy: boolean; problem?: string; button: string; onSubmit: (shares: Shares) => void; children: ReactNode }) {
  const { training, level, steps } = shares;
  const chosen = training !== undefined && level !== undefined && steps !== undefined ? { training, level, steps } : null;
  return (
    <form className="grid gap-6" onSubmit={(event: FormEvent) => { event.preventDefault(); if (ready && chosen) onSubmit(chosen); }}>
      {children}
      <Privacy shares={shares} onChange={onShares} />
      <div className="grid justify-items-start gap-3">
        <button type="submit" disabled={!ready || !chosen || busy} className="gold-key mx-1 mb-2">{button}</button>
        {!chosen && <p className="leading-snug text-[var(--soft)]">{t("Answer the three questions first. Nothing is shown unless you choose it.")}</p>}
        <p role="alert" className="font-bold empty:hidden">{problem}</p>
      </div>
    </form>
  );
}

function Privacy({ shares, onChange, disabled = false }: { shares: Partial<Shares>; onChange: (shares: Partial<Shares>) => void; disabled?: boolean }) {
  return (
    <fieldset disabled={disabled} className="grid gap-4">
      <legend className="mb-3 font-pixel text-xl leading-tight font-bold">{t("What may your squad see?")}</legend>
      {SHARES.map(({ value, label, note }) => (
        <div key={value} role="group" aria-label={t(label)} className="grid grid-cols-[1fr_auto] items-center gap-4">
          <p className="grid leading-snug"><span className="font-bold">{t(label)}</span><span className="text-sm leading-snug text-[var(--soft)]">{t(note)}</span></p>
          <span className="flex gap-2">
            {[true, false].map((answer) => <button key={String(answer)} type="button" aria-pressed={shares[value] === answer} onClick={() => onChange({ ...shares, [value]: answer })} className="chip choice min-h-11 min-w-13 px-3 font-bold">{answer ? t("Show") : t("Hide")}</button>)}
          </span>
        </div>
      ))}
      <p className="leading-snug text-[var(--soft)]">{t("They always see your nickname and avatar, and the squad’s totals. In a small squad, totals can give you away. Your sleep, recovery, injuries, rest days, age, dreams, photos and gym are never shown.")}</p>
    </fieldset>
  );
}

// Inside

function Hall({ data, guild, onTrain, onGym }: { data: Dashboard; guild: Guild; onTrain: () => void; onGym: () => void }) {
  return (
    <div className="grid gap-9">
      <header className="flex flex-wrap items-end justify-between gap-x-8 gap-y-4">
        <div>
          <p className="font-pixel text-xl font-semibold text-[var(--accent)]">{t("Guild Hall")}</p>
          <h1 className="font-pixel text-4xl leading-tight font-bold sm:text-6xl">{guild.name}</h1>
          <p className="mt-1 text-lg leading-snug">{t("{n} of {most} places taken", { n: guild.members.length, most: guild.most })}{guild.boss.wins > 0 && `. ${plural(guild.boss.wins, "One monster sunk.", "{n} monsters sunk.")}`}</p>
        </div>
        <InviteFriends guild={guild} />
      </header>
      <Arena guild={guild} />
      <div className="grid items-start gap-8 lg:grid-cols-[1.25fr_1fr]">
        <div className="grid gap-8">
          <Members guild={guild} />
          <Hits guild={guild} />
        </div>
        <div className="grid gap-8">
          <Goals goals={guild.goals} awake={guild.boss.awake} />
          <Opinion data={data} />
          {!data.score.resting_today && !guild.boss.beaten && (
            <div className="mx-1 flex flex-wrap gap-6">
              {!data.mission.completed && <button type="button" onClick={onTrain} className="gold-key"><Icon name="play" /> {t("Attack with a mission")}</button>}
              {!data.gym?.done_today && <button type="button" onClick={onGym} className={data.mission.completed ? "gold-key" : "stone-key"}><Icon name="train" /> {t("Attack at the gym")}</button>}
            </div>
          )}
          <Manage guild={guild} />
        </div>
      </div>
    </div>
  );
}

function InviteFriends({ guild }: { guild: Guild }) {
  const [copied, setCopied] = useState(false);
  if (guild.members.length >= guild.most) return null;
  async function send() {
    const url = inviteLink(guild.code);
    const text = t("Join my squad on LEVELUP. We have a sea monster to beat this week.");
    // Phones open their share sheet. Everywhere else the link is copied.
    if (navigator.share) await navigator.share({ title: guild.name, text, url }).catch(() => {});
    else {
      await navigator.clipboard.writeText(url);
      setCopied(true);
    }
  }
  return (
    <div className="grid justify-items-start gap-3 sm:justify-items-end">
      <button type="button" onClick={send} className="gold-key mx-1"><Icon name="send" /> {copied ? t("Link copied") : t("Invite a friend")}</button>
      <p className="mt-2 leading-tight">{t("Or tell them the code:")} <strong className="font-pixel text-2xl tracking-widest select-all">{guild.code.slice(0, 4)} {guild.code.slice(4)}</strong></p>
    </div>
  );
}

function Arena({ guild: { boss, members } }: { guild: Guild }) {
  return (
    <section aria-label={boss.name} className="harbour relative grid overflow-hidden lg:grid-cols-[1.15fr_1fr]">
      <div className="relative grid min-h-80 content-end justify-items-center overflow-hidden pt-8 lg:min-h-[30rem]">
        <Art name="boss-squad" alt={boss.name} className={`kraken relative w-[88%] max-w-xl ${boss.beaten ? "kraken-down" : ""}`} />
        <div aria-hidden className="deck absolute inset-x-0 bottom-0 flex items-end justify-center gap-1 px-4 sm:gap-3">
          {members.map((member) => <Art key={member.id} name={`avatar-${member.avatar}`} className="crew h-24 w-auto sm:h-32" />)}
        </div>
      </div>
      <div className="relative grid content-center gap-4 bg-[#07142e] p-6 sm:p-8">
        <h2 className="font-pixel text-3xl leading-tight font-bold sm:text-4xl">{boss.name}</h2>
        <p className="text-lg leading-snug">{t(boss.story)}</p>
        {boss.awake ? (
          <>
            <div className="flex items-center gap-4">
              <div role="meter" aria-label={t("Health of {name}", { name: boss.name })} aria-valuemin={0} aria-valuemax={boss.health} aria-valuenow={boss.left} className="h-8 grow bg-[#0008] p-1 shadow-[0_0_0_3px_#000a]">
                <span className="block h-full bg-[#2fd6bd] shadow-[inset_0_5px_0_#b5fff0,inset_0_-5px_0_#0f7466] transition-[width] duration-1000" style={{ width: `${(boss.left / boss.health) * 100}%` }} />
              </div>
              <p className="shrink-0 font-pixel text-xl font-bold tabular-nums">{big(boss.left)} / {big(boss.health)}</p>
            </div>
            <p className="leading-snug font-bold">{boss.beaten ? t("Sunk. Everyone who was here got {xp} XP. The next one comes on Monday.", { xp: boss.xp }) : plural(boss.days_left, "Last day. Everyone gets {xp} XP if it sinks.", "{n} days left. Everyone gets {xp} XP if it sinks.", { xp: boss.xp })}</p>
          </>
        ) : <p className="leading-snug font-bold">{t("It’s asleep. It wakes up when a second person joins, because one alone can’t beat it.")}</p>}
        <details className="leading-snug text-[var(--soft)]">
          <summary className="cursor-pointer font-bold">{t("How the fight works")}</summary>
          <p className="mt-2">{t("A mission or a gym workout takes 100, half a mission 40, a step goal 40, a gym visit or a new record 30, and a walking mission 20. One person can take 200 a day at most, and only what you do after joining counts.")}</p>
          <p className="mt-2">{t("Its health follows everyone’s training days, with room for a day off. If somebody needs to rest, nobody here is told. If it escapes, you lose nothing.")}</p>
        </details>
      </div>
    </section>
  );
}

function Members({ guild }: { guild: Guild }) {
  const names = weekdays();
  // Those who show their training first, by damage. The others stay in the order they came.
  const sorted = guild.members.toSorted((a, b) => (b.training?.points ?? -1) - (a.training?.points ?? -1));
  return (
    <section aria-labelledby="members" className="slate grid gap-4 p-6">
      <h2 id="members" className="font-pixel text-2xl leading-tight font-bold">{t("The squad this week")}</h2>
      <ol className="grid gap-3">
        {sorted.map((member) => <Row key={member.id} member={member} place={member.training ? 1 + sorted.filter((other) => (other.training?.points ?? -1) > member.training!.points).length : null} names={names} hidden={member.you && !guild.shares.training} />)}
      </ol>
    </section>
  );
}

function Row({ member, place, names, hidden }: { member: Member; place: number | null; names: string[]; hidden: boolean }) {
  const { nickname, avatar, you, leader, training, level, steps } = member;
  const facts = [level && `${t("Level {n}", { n: level.level })}, ${level.rank}`, steps !== null && t("{n} steps", { n: big(steps) })].filter(Boolean);
  return (
    <li className={`grid gap-3 p-3 ${you ? "bg-[#fff1] shadow-[inset_0_0_0_3px_var(--accent)]" : "bg-[#0003] shadow-[inset_0_0_0_2px_#fff1]"}`}>
      <div className="flex items-center gap-3">
        <span className="w-6 shrink-0 text-center font-pixel text-2xl font-bold tabular-nums">{place}</span>
        <AvatarFace avatar={avatar} className="size-12" />
        <p className="grid min-w-0 grow leading-tight">
          <span className="truncate font-pixel text-xl font-bold">{nickname}{you && ` (${t("You")})`}</span>
          <span className="text-sm text-[var(--soft)]">{[leader && t("Leader"), ...facts].filter(Boolean).join(" · ")}</span>
        </p>
        {training && <span className="shrink-0 font-pixel text-2xl font-bold text-[var(--accent)] tabular-nums">{big(training.points)}</span>}
      </div>
      {training ? (
        <ol className="grid grid-cols-7 gap-1.5 text-center text-xs leading-tight">
          {training.days.map((done, n) => <li key={n} className="grid gap-1"><span className={`h-3 ${done ? "bg-[var(--accent)]" : "bg-[#0006]"}`} />{names[n]}{done && <span className="sr-only">{t("trained")}</span>}</li>)}
        </ol>
      ) : <p className="text-sm leading-snug text-[var(--soft)]">{t("Keeps their training private.")}</p>}
      {hidden && <p className="text-sm leading-snug text-[var(--soft)]">{t("Only you can see this line. To the others it says that you keep it private.")}</p>}
    </li>
  );
}

function Goals({ goals, awake }: { goals: Goal[]; awake: boolean }) {
  return (
    <section aria-labelledby="goals" className="slate grid gap-5 p-6">
      <h2 id="goals" className="font-pixel text-2xl leading-tight font-bold">{t("Goals you share")}</h2>
      <ul className="grid gap-5">
        {goals.map(({ kind, done, target, complete, xp }) => {
          const label = t(GOALS.find(({ value }) => value === kind)!.label);
          return (
            <li key={kind} className="grid gap-2">
              <p className="flex items-baseline justify-between gap-4"><span className="font-bold">{label}</span><span className="shrink-0 font-pixel text-lg font-bold text-[var(--accent)]">{complete ? t("Won") : t("{xp} XP each", { xp })}</span></p>
              <div className="flex items-center gap-4">
                <div role="meter" aria-label={label} aria-valuemin={0} aria-valuemax={target} aria-valuenow={done} className="h-6 grow bg-[#0006] p-1 shadow-[0_0_0_2px_#0008]"><span className={`block h-full transition-[width] duration-700 ${complete ? "bg-[#58d68d]" : "bg-[var(--accent)]"}`} style={{ width: `${(done / target) * 100}%` }} /></div>
                <p className="shrink-0 font-bold tabular-nums">{big(done)} / {big(target)}</p>
              </div>
            </li>
          );
        })}
      </ul>
      <p className="leading-snug text-[var(--soft)]">{awake ? t("Everybody in the squad is paid when a goal is reached, once a week each.") : t("These start paying when there are two of you.")}</p>
    </section>
  );
}

function Hits({ guild: { boss } }: { guild: Guild }) {
  return (
    <section aria-labelledby="squad-hits" className="slate grid gap-4 p-6">
      <h2 id="squad-hits" className="font-pixel text-2xl leading-tight font-bold">{t("Latest hits")}</h2>
      {boss.hits.length ? (
        <ol className="grid gap-2">
          {boss.hits.map((hit, n) => (
            <li key={n} className="flex items-center justify-between gap-4 bg-[#0003] px-4 py-2.5 shadow-[inset_0_0_0_2px_#fff1]">
              <span className="grid min-w-0 leading-tight"><span className="truncate font-bold">{hit.you ? t("You") : hit.who ?? t("Somebody in the squad")}</span><span className="text-sm text-[var(--soft)]">{t(HITS.find(({ value }) => value === hit.kind)!.label)}, {dayAndDate(hit.day)}</span></span>
              <span className="shrink-0 font-pixel text-2xl font-bold text-[var(--accent)] tabular-nums">−{hit.damage}</span>
            </li>
          ))}
        </ol>
      ) : <p className="leading-snug">{t("Not one yet. The first workout writes its name here.")}</p>}
    </section>
  );
}

function Opinion({ data }: { data: Dashboard }) {
  const { state, reply, english, problem, aboutSquad } = useVoice();
  const thinking = state === "thinking";
  return (
    <section aria-live="polite" className="slate grid gap-4 p-6">
      <div className="flex items-center gap-4">
        <Portrait slug={data.player.universe} className="size-16 shrink-0" />
        <h2 className="font-pixel text-xl leading-tight font-bold">{t("{name} on your share of the work", { name: data.mentor.name })}</h2>
      </div>
      {thinking ? <p className="text-lg leading-snug">{t("{name} is counting who did what.", { name: data.mentor.name })}</p> : reply && <p className="text-lg leading-snug font-medium">{reply}</p>}
      {!thinking && english && <p className="text-[var(--soft)]">{t("In English: {english}", { english })}</p>}
      {problem && <p role="alert" className="font-bold">{problem}</p>}
      {data.score.resting_today ? <p className="leading-snug">{t("Not today. You’re resting, and nobody gets to joke about that.")}</p>
        : <button type="button" disabled={thinking} onClick={aboutSquad} className="stone-key mx-1 mb-2 justify-self-start"><Icon name="sound" className="size-5" /> {reply ? t("Say it again, worse") : t("Hear the verdict")}</button>}
    </section>
  );
}

function Manage({ guild }: { guild: Guild }) {
  const [name, setName] = useState(guild.name);
  const [pace, setPace] = useState(guild.pace);
  const share = useChange(changeShares);
  const change = useChange(() => changeGuild(name, pace));
  const renew = useChange(() => renewCode());
  const remove = useChange(removeMember);
  const leave = useChange(() => leaveGuild());
  const problem = [share, change, renew, remove, leave].find(({ error }) => error)?.error?.message;
  const others = guild.members.filter(({ you }) => !you);
  return (
    <section aria-labelledby="manage" className="slate grid gap-5 p-6">
      <h2 id="manage" className="font-pixel text-2xl leading-tight font-bold">{t("Privacy and squad")}</h2>
      <Privacy shares={share.isPending ? share.variables : guild.shares} disabled={share.isPending} onChange={(shares) => share.mutate(shares as Shares)} />
      {guild.leader && (
        <details className="border-t-2 border-[#fff2] pt-5">
          <summary className="min-h-11 cursor-pointer font-pixel text-xl leading-tight font-bold">{t("Lead the squad")}</summary>
          <form className="mt-3 grid gap-5" onSubmit={(event) => { event.preventDefault(); change.mutate(undefined); }}>
            <label className="grid gap-2 font-bold">{t("The squad’s name")}<input value={name} onChange={(event) => setName(event.target.value)} maxLength={24} autoComplete="off" className="field" /></label>
            <fieldset>
              <legend className="mb-2 font-bold">{t("Workouts a week for each person")}</legend>
              <div className="grid grid-cols-6 gap-2">{[1, 2, 3, 4, 5, 6].map((n) => <button key={n} type="button" aria-pressed={pace === n} onClick={() => setPace(n)} className="chip choice min-h-11 font-bold">{n}</button>)}</div>
            </fieldset>
            <button type="submit" disabled={change.isPending || (name === guild.name && pace === guild.pace)} className="stone-key mx-1 mb-1 justify-self-start">{change.isSuccess && name === guild.name && pace === guild.pace ? t("Saved") : t("Save")}</button>
          </form>
          <div className="mt-6 grid gap-3">
            {others.map((member) => <Sure key={member.id} label={t("Remove {name}", { name: member.nickname })} question={t("Remove {name}? The invite code changes too, so they can’t come back with the old one.", { name: member.nickname })} yes={t("Yes, remove")} busy={remove.isPending} onYes={() => remove.mutate(member.id)} />)}
            <Sure label={t("Make a new invite code")} question={t("Make a new code? The old link stops working.")} yes={t("Yes, a new code")} busy={renew.isPending} onYes={() => renew.mutate(undefined)} />
          </div>
        </details>
      )}
      <div className="border-t-2 border-[#fff2] pt-3">
        <Sure label={t("Leave the squad")} question={t("Leave the squad? You keep all your XP and badges. Your hits this week leave with you.")} yes={t("Yes, leave")} busy={leave.isPending} onYes={() => leave.mutate(undefined)} />
      </div>
      <p role="alert" className="font-bold empty:hidden">{problem}</p>
    </section>
  );
}

/** A step that asks once more before it happens. */
function Sure({ label, question, yes, busy, onYes }: { label: string; question: string; yes: string; busy: boolean; onYes: () => void }) {
  const [asking, setAsking] = useState(false);
  if (!asking) return <button type="button" onClick={() => setAsking(true)} className="min-h-11 justify-self-start text-left font-bold underline underline-offset-4">{label}</button>;
  return (
    <div className="grid gap-4 bg-[#0003] p-4 shadow-[inset_0_0_0_2px_#fff2]">
      <p className="leading-snug font-bold">{question}</p>
      <div className="flex flex-wrap gap-4">
        <button type="button" disabled={busy} onClick={() => { onYes(); setAsking(false); }} className="chip min-h-11 px-4 font-bold">{yes}</button>
        <button type="button" autoFocus onClick={() => setAsking(false)} className="chip min-h-11 px-4 font-bold">{t("No, go back")}</button>
      </div>
    </div>
  );
}

// Elsewhere in the game

export function GuildStrip({ data: { guild }, onOpen }: { data: Dashboard; onOpen: () => void }) {
  const [invited, setInvited] = useState(false);
  useEffect(() => setInvited(keptInvite() !== null), []);
  return (
    <button type="button" onClick={onOpen} className="slate group grid grid-cols-[auto_1fr_auto] items-center gap-4 p-5 text-left">
      <Art name="boss-squad" className={`w-20 ${guild?.boss.beaten ? "opacity-50 grayscale" : ""}`} />
      <span className="grid gap-2">
        <span className="font-pixel text-xl leading-tight font-bold">{guild?.name ?? t("Guild Hall")}</span>
        {guild?.boss.awake && !guild.boss.beaten && <span className="h-5 bg-[#0006] p-1 shadow-[0_0_0_2px_#0008]"><span className="block h-full bg-[#2fd6bd]" style={{ width: `${(guild.boss.left / guild.boss.health) * 100}%` }} /></span>}
        <span className="leading-snug">{line(guild, invited)}</span>
      </span>
      <Icon name="send" className="size-5 shrink-0 transition-transform group-hover:translate-x-1" />
    </button>
  );
}

function line(guild: GuildBrief | null, invited: boolean) {
  if (!guild) return invited ? t("A friend’s invite is waiting for you.") : t("Fight a sea monster with your friends.");
  if (!guild.boss.awake) return t("The hall is ready. Invite a friend to wake the monster.");
  if (guild.boss.beaten) return t("Your squad sank the monster this week.");
  return plural(guild.boss.days_left, "Last day to sink the monster together.", "{n} days left to sink the monster together.");
}

const WON: { value: GoalKind | "boss"; label: string }[] = [{ value: "boss", label: "The monster is sunk" }, ...GOALS];

/** Opens by itself when the squad has won something, also if that happened while the player was away. */
export function GuildWins({ data, guild }: { data: Dashboard; guild: GuildBrief }) {
  const queries = useQueryClient();
  const refresh = useCallback(() => void queries.invalidateQueries({ queryKey: ["guild"] }), [queries]);
  const boss = guild.won.some(({ kind }) => kind === "boss");
  return (
    <Wins
      world={data.player.universe}
      title={boss ? t("{name} is down", { name: guild.boss.name }) : t("Your squad did it")}
      won={guild.won.map(({ kind, xp }) => ({ title: t(WON.find(({ value }) => value === kind)!.label), xp }))}
      seen={guildSeen}
      onOpen={refresh}
      top={boss ? <Art name="boss-squad" className="boss-falls h-auto w-72" /> : <span aria-hidden className="flex justify-center"><Art name={`avatar-${data.player.avatar}`} className="badge-in h-52 w-auto" /></span>}
    >
      <p className="leading-snug">{t("Everybody in {name} got this.", { name: guild.name })}</p>
    </Wins>
  );
}
