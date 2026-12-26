"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Figure } from "@/figure/Figure";
import type { Buddy } from "@/figure/sprite";
import { getOthers, markBusy, MUSCLES, type Muscle, type PlannedGym, saveStations, type Station, STATIONS, stationName } from "@/lib/gym";
import { t } from "@/lib/text";
import { LiftFacts } from "./GymEditor";

/** What the player's gym has, what is taken there right now, and what they can do with the rest. */
export function GymEquipment({ gym, buddy }: { gym: PlannedGym; buddy: Buddy }) {
  const queries = useQueryClient();
  const { there, busy, ticked } = gym.stations;
  const [mine, setMine] = useState<Station[]>(there);
  const fresh = (next: PlannedGym) => {
    queries.setQueryData(["gym"], next);
    void queries.invalidateQueries({ queryKey: ["gym-others"] });
  };
  const save = useMutation({
    mutationFn: () => saveStations(mine),
    onSuccess: (next) => {
      fresh(next);
      void queries.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
  const mark = useMutation({ mutationFn: ({ station, taken }: { station: Station; taken: boolean }) => markBusy(station, taken), onSuccess: fresh });
  const changed = !ticked || mine.length !== there.length || mine.some((one) => !there.includes(one));
  const flip = (station: Station) => setMine(mine.includes(station) ? mine.filter((one) => one !== station) : [...mine, station]);

  return (
    <div className="grid items-start gap-8 lg:grid-cols-2">
      <section aria-labelledby="there" className="slate grid gap-5 p-5 sm:p-7">
        <h2 id="there" className="font-pixel text-2xl leading-tight font-bold">{t("What your gym has")}</h2>
        <p className="leading-snug">{ticked ? t("Your plan uses nothing else.") : t("You haven’t ticked anything off yet. Take away what isn’t there, and your plan will do without it.")}</p>
        <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          {STATIONS.map(({ value, label, shows }) => {
            const on = mine.includes(value);
            return (
              <li key={value}>
                <button type="button" role="checkbox" aria-checked={on} onClick={() => flip(value)} className={`grid h-full w-full content-start justify-items-center gap-2 p-3 text-center ${on ? "bg-[#0004] shadow-[inset_0_0_0_2px_var(--accent)]" : "bg-[#0002] opacity-55 shadow-[inset_0_0_0_2px_#fff2]"}`}>
                  <span className="grid size-20 place-items-center overflow-hidden"><Figure buddy={buddy} exercise={shows} moving={false} className="size-full" /></span>
                  <span className="leading-tight font-bold">{on && "✓ "}{t(label)}</span>
                </button>
              </li>
            );
          })}
        </ul>
        <button type="button" disabled={!changed || save.isPending} onClick={() => save.mutate()} className="gold-key mx-1 mb-2 disabled:opacity-50">{save.isPending ? t("Saving") : changed ? t("Save my equipment") : t("Saved")}</button>
        <p role="alert" className="font-bold empty:hidden">{save.error?.message}</p>
      </section>

      <div className="grid gap-8">
        <section aria-labelledby="taken" className="slate grid gap-4 p-5 sm:p-7">
          <h2 id="taken" className="font-pixel text-2xl leading-tight font-bold">{t("Taken right now")}</h2>
          <p className="leading-snug">{t("Tap what somebody else is using. The app forgets it after 20 minutes, and only you see it.")}</p>
          <div className="flex flex-wrap gap-3">
            {there.map((station) => (
              <button key={station} type="button" aria-pressed={station in busy} disabled={mark.isPending} onClick={() => mark.mutate({ station, taken: !(station in busy) })} className={`chip min-h-11 px-4 font-medium ${station in busy ? "bg-[#a3262c]! text-white!" : ""}`}>{t(stationName(station))}</button>
            ))}
          </div>
          <p role="alert" className="font-bold empty:hidden">{mark.error?.message}</p>
        </section>
        <Possible there={there} buddy={buddy} />
      </div>
    </div>
  );
}

/** Every exercise that suits the player with the equipment that is free now. */
function Possible({ there, buddy }: { there: Station[]; buddy: Buddy }) {
  const [muscle, setMuscle] = useState<Muscle>("chest");
  const [station, setStation] = useState<Station | "none" | "all">("all");
  const { data, error } = useQuery({ queryKey: ["gym-others", "", true], queryFn: () => getOthers("", true), staleTime: 0 });
  const found = data?.filter((lift) => lift.muscle === muscle && (station === "all" || (station === "none" ? !lift.stations.length : lift.stations.includes(station))));
  return (
    <section aria-labelledby="possible" className="slate grid gap-4 p-5 sm:p-7">
      <h2 id="possible" className="font-pixel text-2xl leading-tight font-bold">{t("What you can do now")}</h2>
      <div role="group" aria-label={t("Muscle group")} className="flex flex-wrap gap-2.5">
        {MUSCLES.map(({ value, label }) => (
          <button key={value} type="button" aria-pressed={muscle === value} aria-current={muscle === value ? "true" : undefined} onClick={() => setMuscle(value)} className="chip tab-chip min-h-11 px-3.5 pb-1 font-pixel font-semibold">{t(label)}</button>
        ))}
      </div>
      <label className="grid gap-2 font-bold">
        {t("Equipment")}
        <select value={station} onChange={(event) => setStation(event.target.value as typeof station)} className="field">
          <option value="all">{t("Anything that is free")}</option>
          <option value="none">{t("No equipment")}</option>
          {there.map((one) => <option key={one} value={one}>{t(stationName(one))}</option>)}
        </select>
      </label>
      {found?.length === 0 && <p className="text-lg leading-snug">{t("Nothing here fits you right now. Try another muscle or other equipment.")}</p>}
      <ul className="grid gap-3">{found?.map((lift) => <li key={lift.name} className="bg-[#0003]"><LiftFacts lift={lift} buddy={buddy} /></li>)}</ul>
      <p role="alert" className="font-bold empty:hidden">{error?.message}</p>
    </section>
  );
}
