import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { dayAndDate, longDay } from "@/lib/dates";
import { askScout, chooseRace, dropRace, getScout, type Place, type Race, sendScout } from "@/lib/scout";
import { plural, t } from "@/lib/text";
import { Icon } from "./Icon";

/** Real events and places to train, found on the web by an agent on Sarvam's Managed Agents. */
export function Scout({ race }: { race: Race | null }) {
  const queries = useQueryClient();
  const [city, setCity] = useState("");
  const { data: scout } = useQuery({ queryKey: ["scout"], queryFn: getScout });
  const sending = useMutation({ mutationFn: sendScout, onSuccess: () => queries.invalidateQueries({ queryKey: ["scout"] }) });
  const search = sending.data?.id;
  const { data: answer, error } = useQuery({
    queryKey: ["scout", search],
    queryFn: () => askScout(search ?? ""),
    enabled: Boolean(search),
    retry: false,
    refetchOnWindowFocus: false,
    refetchInterval: ({ state }) => (state.data?.found || state.error ? false : 2500),
  });
  const keep = { onSuccess: (fresh: unknown) => queries.setQueryData(["dashboard"], fresh) };
  const choose = useMutation({ mutationFn: (link: string) => chooseRace(search ?? "", link), ...keep });
  const drop = useMutation({ mutationFn: dropRace, ...keep });

  if (!scout?.ready && !race) return null;
  const found = answer?.found;
  const looking = sending.isPending || (Boolean(search) && !found && !error);
  const problem = sending.error ?? error ?? choose.error ?? drop.error;
  const submit = (event: FormEvent) => {
    event.preventDefault();
    sending.mutate(city);
  };
  return (
    <section aria-labelledby="scout" className="slate grid gap-6 p-6 sm:p-8">
      <div className="max-w-2xl">
        <h2 id="scout" className="font-pixel text-3xl leading-tight font-bold">{t("A quest in the real world")}</h2>
        <p className="mt-2 text-lg leading-snug">{t("The Scout searches the web for real runs and free places to train near you. Pick one, and your mentor will know the date.")}</p>
      </div>
      {race && <Countdown race={race} busy={drop.isPending} onDrop={() => drop.mutate()} />}
      {scout?.ready && (
        <form onSubmit={submit} className="flex flex-wrap items-end gap-4">
          <label className="grid min-w-0 flex-1 basis-60 gap-2 font-bold sm:max-w-sm">{t("Your city or town")}
            <input value={city} onChange={(event) => setCity(event.target.value)} minLength={2} maxLength={60} required autoComplete="address-level2" className="field" />
          </label>
          <button type="submit" disabled={looking} className="stone-key mb-1"><Icon name="journey" className="size-5" /> {t("Send the Scout")}</button>
        </form>
      )}
      {scout?.ready && !found && !looking && <p className="leading-snug text-[var(--soft)]">{t("Only the name of the city is sent, never yours. New searches left today: {left}", { left: scout.left })}</p>}
      <div aria-live="polite" className="grid gap-6 empty:hidden">
        {looking && <p className="flex items-center gap-3 text-lg font-bold"><Icon name="steps" className="size-7 shrink-0 animate-pulse text-[var(--accent)]" /> {t("The Scout is reading the web. This takes about half a minute.")}</p>}
        {found && found.events.length + found.places.length === 0 && <p className="text-lg font-bold">{t("The Scout came back with nothing for this place. Try the nearest big city.")}</p>}
        {found && found.events.length > 0 && (
          <div>
            <h3 className="mb-4 font-pixel text-2xl leading-tight font-bold">{t("Events you can train for")}</h3>
            <ul className="grid gap-5 lg:grid-cols-3">
              {found.events.map((event) => (
                <Card key={event.link} place={event} day={event.day}>
                  {race?.link === event.link ? <p className="font-bold">{t("You’re training for this one.")}</p>
                    : <button type="button" disabled={choose.isPending} onClick={() => choose.mutate(event.link)} className="stone-key mx-1 mb-1 justify-self-start"><Icon name="target" className="size-5" /> {t("Train for this")}</button>}
                </Card>
              ))}
            </ul>
          </div>
        )}
        {found && found.places.length > 0 && (
          <div>
            <h3 className="mb-4 font-pixel text-2xl leading-tight font-bold">{t("Places to train for free")}</h3>
            <ul className="grid gap-5 lg:grid-cols-3">{found.places.map((place) => <Card key={place.name} place={place} />)}</ul>
          </div>
        )}
        {found && found.events.length + found.places.length > 0 && <p className="leading-snug text-[var(--soft)]">{t("Found by an AI on public web pages. Open the page and check the date, the price and the place before you pay or travel.")}</p>}
      </div>
      <p role="alert" className="font-bold empty:hidden">{problem?.message}</p>
    </section>
  );
}

function Card({ place, day, children }: { place: Place; day?: string; children?: React.ReactNode }) {
  return (
    <li className="note grid grid-rows-[1fr_auto] gap-4 p-5 pt-6">
      <div className="grid content-start gap-2">
        {day && <p className="font-pixel text-xl leading-tight font-bold text-[#9a3412]">{dayAndDate(day)}</p>}
        <h4 className="font-pixel text-xl leading-tight font-bold break-words">{place.name}</h4>
        <p className="leading-snug font-bold">{place.area}</p>
        <p className="leading-snug">{place.about}</p>
      </div>
      <div className="grid gap-3">
        <a href={place.link} target="_blank" rel="noopener noreferrer nofollow" className="flex min-h-11 items-center break-all font-bold underline underline-offset-4">{t("Open {site}", { site: new URL(place.link).hostname.replace(/^www\./, "") })}</a>
        {children}
      </div>
    </li>
  );
}

function Countdown({ race, busy, onDrop }: { race: Race; busy: boolean; onDrop: () => void }) {
  return (
    <div className="plate grid gap-x-8 gap-y-3 p-5 sm:grid-cols-[auto_1fr] sm:items-center">
      <p className="font-pixel text-4xl leading-none font-bold">{race.days === 0 ? t("It’s today!") : plural(race.days, "{n} day to go", "{n} days to go")}</p>
      <div>
        <p className="font-pixel text-xl leading-tight font-bold break-words">{race.name}</p>
        <p className="leading-snug">{longDay(race.day)}, {race.area}</p>
        <p className="mt-2 flex flex-wrap gap-x-6">
          <a href={race.link} target="_blank" rel="noopener noreferrer nofollow" className="flex min-h-11 items-center font-bold underline underline-offset-4">{t("Open the page")}</a>
          <button type="button" disabled={busy} onClick={onDrop} className="min-h-11 font-bold underline underline-offset-4">{t("Stop training for it")}</button>
        </p>
      </div>
    </div>
  );
}
