"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { type Dashboard, restToday, type Slug } from "@/lib/api";
import { dayAndDate } from "@/lib/dates";
import { beep } from "@/lib/sound";
import { locale, plural, t } from "@/lib/text";
import { checkIn, checkOut, forgetGym, forgetPhotos, getVisits, type Left, type Shot, type Visit, visitPhoto, type Visits } from "@/lib/visits";
import { useVoice } from "@/lib/voice";
import { AvatarFigure } from "./Avatar";
import { Camera } from "./Camera";
import { DotNumber } from "./DotTimer";
import { GymTalk } from "./Gym";
import { Icon } from "./Icon";
import { Shell, type Tab } from "./Shell";
import { Won } from "./Train";

/** The gym's front door: a photo on the way in, a photo on the way out, and the server's clock between. */
export function CheckIn({ data, onTab, onBack, onPlan, onTrophies }: { data: Dashboard; onTab: (tab: Tab) => void; onBack: () => void; onPlan: () => void; onTrophies: () => void }) {
  const queries = useQueryClient();
  const { data: visits, error, refetch } = useQuery({ queryKey: ["visits"], queryFn: getVisits });
  const [camera, setCamera] = useState(false);
  const [over, setOver] = useState<{ visit: Left; before: Dashboard } | null>(null);
  const { wake, aboutGym } = useVoice();
  const keep = (fresh: Visits) => queries.setQueryData(["visits"], fresh);

  const enter = useMutation({
    mutationFn: (shot: Shot) => checkIn(shot, !visits!.gym_saved),
    onSuccess: (fresh) => {
      keep(fresh);
      setOver(null);
      setCamera(false);
      window.scrollTo(0, 0);
      [523, 659, 784].forEach((pitch, n) => setTimeout(() => beep(pitch, 0.18), n * 140));
      void queries.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
  const leave = useMutation({
    mutationFn: (shot: Shot) => checkOut(visits!.open!.id, shot),
    onSuccess: ({ visit, dashboard }) => {
      setOver({ visit, before: data });
      setCamera(false);
      window.scrollTo(0, 0);
      queries.setQueryData(["dashboard"], dashboard);
      void queries.invalidateQueries({ queryKey: ["visits"] });
      [784, 659, 523].forEach((pitch, n) => setTimeout(() => beep(pitch, 0.18), n * 140));
      // After a very short visit the app first asks whether something hurts.
      if (visit.state === "done" && !dashboard.score.resting_today) void aboutGym();
    },
  });
  const sending = visits?.open ? leave : enter;
  const open = visits?.open;

  return (
    <Shell data={data} tab="gym" onTab={onTab} onBack={onBack} stage={<><Gate slug={data.player.universe} open={!!open} /><AvatarFigure key={open ? "in" : "out"} avatar={data.player.avatar} tier={data.progress.tier} /></>}>
      <div className="relative z-10 -mt-6 grid gap-7 lg:mt-0">
        {!visits ? (
          <section className="slate grid justify-items-start gap-5 p-6">
            <p role={error ? "alert" : undefined} className="text-lg">{error?.message ?? t("Unlocking the door.")}</p>
            {error && <button type="button" onClick={() => refetch()} className="stone-key mx-1 mb-2">{t("Try again")}</button>}
          </section>
        ) : over && !open ? (
          <Summary data={data} visit={over.visit} before={over.before} onTrophies={onTrophies} />
        ) : open ? (
          <section className="slate badge-in grid justify-items-center gap-4 p-6 text-center">
            <h1 className="font-pixel text-3xl leading-tight font-bold">{t("You’re in")}</h1>
            <p className="text-lg leading-snug">{t("Checked in at {time}.", { time: clock(open.entered_at) })} {placeLine(open)}</p>
            <Since moment={open.entered_at} slug={data.player.universe} />
            <div className="mx-1 mt-1 mb-2 grid w-full gap-6">
              <button type="button" onClick={onPlan} className="gold-key"><Icon name="train" /> {t("Go to my workout")}</button>
              <button type="button" onClick={() => { wake(); setCamera(true); }} className="stone-key"><Icon name="camera" /> {t("Check out")}</button>
            </div>
            <p className="text-sm leading-snug text-[var(--soft)]">{t("Stay at least 15 minutes to earn XP. A visit nobody checks out of ends by itself after 5 hours, without XP.")}</p>
          </section>
        ) : (
          <section className="slate grid justify-items-center gap-4 p-6 text-center">
            <h1 className="font-pixel text-3xl leading-tight font-bold">{visits.done_today ? t("See you tomorrow") : t("At the gym?")}</h1>
            {data.score.resting_today ? (
              <p className="text-lg leading-snug">{t("You’re resting today. The gym will still be there tomorrow.")}</p>
            ) : visits.done_today ? (
              <p className="text-lg leading-snug">{t("You’ve already checked in and out today.")}</p>
            ) : (
              <>
                <p className="text-lg leading-snug">{t("Take one photo at the door. {name} will stop saying you never go.", { name: data.mentor.name })}</p>
                <button type="button" onClick={() => { wake(); setCamera(true); }} className="gold-key check-key mx-1 my-2"><Icon name="camera" className="size-8" /> {t("Check in")}</button>
              </>
            )}
          </section>
        )}
        {(open || over) && !(over?.visit.state === "short" && data.score.resting_today) && <GymTalk data={data} logged />}
        {visits && <History visits={visits} onChange={keep} />}
      </div>
      {camera && visits && (
        <Camera
          title={open ? t("Check out") : t("Check in")}
          gymSaved={visits.gym_saved}
          busy={sending.isPending}
          problem={sending.error?.message}
          onShot={(shot) => sending.mutate(shot)}
          onClose={() => { sending.reset(); setCamera(false); }}
        />
      )}
    </Shell>
  );
}

/** Two sliding doors under a lit sign. They open while the player is checked in. */
function Gate({ slug, open }: { slug: Slug; open: boolean }) {
  return (
    <div aria-hidden className={`gate ${open ? "gate-open" : ""}`}>
      <span className="gate-sign"><DotNumber text="GYM" slug={slug} className="h-full" /></span>
      <span className="gate-hall"><i /><i /></span>
      <span className="gate-leaf" />
      <span className="gate-leaf" />
    </div>
  );
}

function Summary({ data, visit, before, onTrophies }: { data: Dashboard; visit: Left; before: Dashboard; onTrophies: () => void }) {
  const queries = useQueryClient();
  const hush = useVoice((voice) => voice.hush);
  const rest = useMutation({
    mutationFn: restToday,
    onSuccess: (fresh) => {
      hush();
      queries.setQueryData(["dashboard"], fresh);
    },
  });
  const short = visit.state === "short";
  if (short && data.score.resting_today) {
    return (
      <section className="slate grid gap-3 p-6 text-center">
        <h1 className="font-pixel text-3xl leading-tight font-bold">{t("Good call. Stopping is training too.")}</h1>
        <p className="text-lg leading-snug">{t("Today is a rest day now. If the pain gets worse or doesn’t ease, please see a doctor.")}</p>
      </section>
    );
  }
  return (
    <>
      <section className="slate badge-in grid justify-items-center gap-4 p-6 text-center">
        <h1 className="font-pixel text-3xl leading-tight font-bold">{short ? t("That was quick") : t("Checked out")}</h1>
        <DotNumber text={String(visit.minutes)} slug={data.player.universe} className="h-20" />
        <p className="-mt-1 font-bold">{plural(visit.minutes ?? 0, "minute at the gym", "minutes at the gym")}</p>
        <p className="text-lg leading-snug">{t("In at {start}, out at {end}.", { start: clock(visit.entered_at), end: clock(visit.left_at!) })} {placeLine(visit)}</p>
        <p className="leading-snug">
          {visit.workout ? t("You finished {name}: {n} sets logged.", { name: t(visit.workout.name), n: visit.workout.sets }) : t("No finished workout was logged during this visit.")}
        </p>
        <p className={`plate font-pixel text-xl font-semibold ${visit.xp ? "plate-gold" : ""}`}>{visit.xp ? t("+{xp} XP", { xp: visit.xp }) : t("No XP this time")}</p>
        {!visit.xp && <p className="leading-snug">{short ? t("Visits under 15 minutes earn no XP. You can check in again today.") : t("Your phone was far from your gym, so this visit earns no XP. Is this a new gym? Delete the old place below.")}</p>}
        {short && (
          <button type="button" disabled={rest.isPending} onClick={() => rest.mutate()} className="min-h-11 font-bold underline underline-offset-4">{t("I left because something hurts")}</button>
        )}
        <p role="alert" className="font-bold empty:hidden">{rest.error?.message}</p>
      </section>
      <Won data={data} before={before} onTrophies={onTrophies} silent />
    </>
  );
}

function History({ visits, onChange }: { visits: Visits; onChange: (fresh: Visits) => void }) {
  const photos = useMutation({ mutationFn: forgetPhotos, onSuccess: onChange });
  const gym = useMutation({ mutationFn: forgetGym, onSuccess: onChange });
  return (
    <>
      {visits.history.length > 0 && (
        <section aria-labelledby="visits" className="slate grid gap-4 p-6">
          <div className="flex items-baseline justify-between gap-4">
            <h2 id="visits" className="font-pixel text-xl leading-tight font-bold">{t("My visits")}</h2>
            <p className="font-bold tabular-nums">{t("{week} this week, {total} in all", { week: visits.this_week, total: visits.total })}</p>
          </div>
          <ol className="grid gap-3">
            {visits.history.map((visit) => (
              <li key={visit.id} className="flex items-center gap-3 bg-[#0003] p-3 shadow-[inset_0_0_0_2px_#fff1]">
                {visit.photos.map((end) => (
                  <a key={end} href={visitPhoto(visit.id, end)} target="_blank" rel="noreferrer" className="shrink-0">
                    <img src={visitPhoto(visit.id, end)} alt={end === "entry" ? t("Your photo on the way in") : t("Your photo on the way out")} loading="lazy" className="size-14 object-cover shadow-[0_0_0_2px_var(--edge)]" />
                  </a>
                ))}
                <span className="grid min-w-0 grow leading-tight">
                  <span className="font-bold">{dayAndDate(visit.date)}</span>
                  <span className="text-sm text-[var(--soft)]">{visit.state === "unfinished" ? t("Never checked out") : plural(visit.minutes ?? 0, "{n} minute", "{n} minutes")}</span>
                </span>
                {visit.xp > 0 && <span className="shrink-0 font-pixel text-lg font-semibold text-[var(--accent)]">{t("+{xp} XP", { xp: visit.xp })}</span>}
              </li>
            ))}
          </ol>
        </section>
      )}
      <details className="slate p-6">
        <summary className="cursor-pointer font-pixel text-xl leading-tight font-bold">{t("What is checked and kept")}</summary>
        <ul className="mt-4 grid list-disc gap-2 pl-5 leading-snug">
          <li>{t("The server writes down the time. Each photo has to be new and taken just now.")}</li>
          <li>{t("Nobody looks for faces, and no AI model is shown your photos.")}</li>
          <li>{t("Only you can open them. They are deleted after 30 days.")}</li>
          <li>{t("Your location is used only if you allow it. We keep where your gym is and how far away you were.")}</li>
          <li>{t("A photo can’t prove that you trained. It only makes pretending harder than going.")}</li>
        </ul>
        <div className="mt-4 flex flex-wrap gap-x-6">
          {visits.history.some((visit) => visit.photos.length) && <button type="button" disabled={photos.isPending} onClick={() => photos.mutate()} className="min-h-11 font-bold underline underline-offset-4">{t("Delete my gym photos")}</button>}
          {visits.gym_saved && <button type="button" disabled={gym.isPending} onClick={() => gym.mutate()} className="min-h-11 font-bold underline underline-offset-4">{t("Delete my gym’s place")}</button>}
        </div>
        <p role="alert" className="font-bold empty:hidden">{(photos.error ?? gym.error)?.message}</p>
      </details>
    </>
  );
}

function Since({ moment, slug }: { moment: string; slug: Slug }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  const seconds = Math.max(0, Math.floor((now - Date.parse(moment)) / 1000));
  const two = (n: number) => String(n).padStart(2, "0");
  const time = `${seconds >= 3600 ? `${Math.floor(seconds / 3600)}:` : ""}${two(Math.floor(seconds / 60) % 60)}:${two(seconds % 60)}`;
  return <div role="timer" aria-label={t("Time at the gym")}><DotNumber text={time} slug={slug} className="h-16 text-[var(--accent)]" /></div>;
}

const clock = (moment: string) => new Date(moment).toLocaleTimeString(locale(), { hour: "numeric", minute: "2-digit" });
const placeLine = ({ place }: Visit) => (place === "near" ? t("You were at your gym.") : place === "far" ? t("Your phone was far from your gym.") : "");

/** On the home screen: the big key for the gym door. */
export function VisitStrip({ data: { visit, mentor, score }, onOpen }: { data: Dashboard; onOpen: () => void }) {
  if (visit.done_today || (score.resting_today && !visit.since)) return null;
  return (
    <section className="slate grid gap-4 p-5">
      <p className="text-lg leading-snug font-medium">{visit.since ? t("You’re at the gym since {time}. Don’t forget to check out.", { time: clock(visit.since) }) : t("At the gym? Prove it. {name} doesn’t believe you.", { name: mentor.name })}</p>
      <button type="button" onClick={onOpen} className="gold-key mx-1 mb-2"><Icon name="camera" /> {visit.since ? t("Check out") : t("Check in")}</button>
    </section>
  );
}
