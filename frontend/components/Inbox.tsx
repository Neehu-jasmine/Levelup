"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { DEVELOPERS, type DeveloperSlug, getPhotos, hangPhoto, PORTRAIT, takePhotoDown } from "@/lib/developers";
import { type About, getInbox, type Received, showOnMainPage } from "@/lib/feedback";
import { shrink } from "@/lib/picture";
import { GuardedPhoto } from "./GuardedPhoto";

const TITLES: Record<About, string> = { like: "Likes", problem: "Broken", idea: "Idea" };

/** Where the maker reads all feedback. In English only, because no player ever opens it. */
export function Inbox() {
  const [key, setKey] = useState("");
  const inbox = useQuery({ queryKey: ["inbox", key], queryFn: () => getInbox(key), enabled: key !== "", retry: false });
  return (
    <main className="min-h-dvh bg-[url(/art/sky.webp)] bg-cover bg-fixed bg-bottom p-5 text-white">
      <div className="mx-auto grid max-w-2xl gap-6 py-6">
        <h1 className="font-pixel text-4xl font-bold [text-shadow:0_4px_0_#0b1a4d]">What people think</h1>
        {inbox.data ? (
          <>
            <Portraits secret={key} />
            <p className="text-lg font-bold" role="status">
              {inbox.data.length === 0 ? "Nobody has written yet." : `${inbox.data.length} so far, newest first.`}
            </p>
            <ul className="grid gap-5">
              {inbox.data.map((one) => <Message key={one.id} one={one} secret={key} />)}
            </ul>
          </>
        ) : (
          <form
            onSubmit={(event) => {
              event.preventDefault();
              const typed = String(new FormData(event.currentTarget).get("key")).trim();
              if (typed === key) void inbox.refetch();
              else setKey(typed);
            }}
            className="slate grid gap-5 p-6"
          >
            <label className="grid gap-2 text-lg font-bold">
              Your key
              <input name="key" type="password" required autoComplete="current-password" className="field" />
            </label>
            <p className="leading-snug text-[var(--soft)]">It’s called FEEDBACK_KEY, on the Environment page of your service on Render.</p>
            <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{inbox.error?.message}</p>
            <button disabled={inbox.isFetching} className="gold-key gold-key-small mx-1 mb-2 justify-self-start">Open the inbox</button>
          </form>
        )}
      </div>
    </main>
  );
}

function Message({ one, secret }: { one: Received; secret: string }) {
  const queries = useQueryClient();
  const show = useMutation({
    mutationFn: () => showOnMainPage(secret, one.id, !one.shown),
    onSuccess: () => queries.invalidateQueries({ queryKey: ["inbox"] }),
  });
  return (
    <li className="slate grid gap-2 p-5">
      <p className="font-pixel text-lg font-semibold">{TITLES[one.about]} · {one.name ?? "Somebody"}</p>
      <p className="text-lg leading-snug break-words whitespace-pre-line">{one.words}</p>
      <p className="text-sm text-[var(--soft)]">
        {new Date(one.sent_at).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit", hour12: true })}, {one.plays ? "a player" : "a visitor on the main page"}, <span className="capitalize">{one.language}</span>
      </p>
      {one.may_quote ? (
        <>
          <p className="font-bold text-[#9cf0b0]">{one.shown ? "Everybody can see this on the main page." : one.name ? "You may quote this with their name." : "You may quote this without a name."}</p>
          <button type="button" disabled={show.isPending} onClick={() => show.mutate()} className={`${one.shown ? "stone-key" : "gold-key gold-key-small"} mx-1 mt-2 mb-2 justify-self-start`}>
            {one.shown ? "Take off the main page" : "Show on the main page"}
          </button>
          <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{show.error?.message}</p>
        </>
      ) : (
        <p className="font-bold text-[#ffb3a3]">Private. Don’t quote this.</p>
      )}
    </li>
  );
}

/** The photos under “Meet the developers”. They are saved in the game's database only. */
function Portraits({ secret }: { secret: string }) {
  const { data: photos = {} } = useQuery({ queryKey: ["developers"], queryFn: getPhotos });
  return (
    <section aria-labelledby="portraits-title" className="slate grid gap-5 p-6">
      <h2 id="portraits-title" className="font-pixel text-2xl font-semibold">Developers’ photos</h2>
      <p className="leading-snug text-[var(--soft)]">Everybody can see these on the main page as soon as you add them. A website can’t block screenshots, so only add a photo its owner is happy to make public.</p>
      <ul className="grid gap-6 sm:grid-cols-2">
        {DEVELOPERS.map(({ slug, name }) => <Portrait key={slug} slug={slug} name={name} src={photos[slug]} secret={secret} />)}
      </ul>
    </section>
  );
}

function Portrait({ slug, name, src, secret }: { slug: DeveloperSlug; name: string; src?: string; secret: string }) {
  const queries = useQueryClient();
  const onSuccess = () => queries.invalidateQueries({ queryKey: ["developers"] });
  const hang = useMutation({ mutationFn: async (file: File) => hangPhoto(secret, slug, await shrink(file, PORTRAIT)), onSuccess });
  const takeDown = useMutation({ mutationFn: () => takePhotoDown(secret, slug), onSuccess });
  return (
    <li className="grid content-start gap-3">
      <p className="text-lg font-bold">{name}</p>
      <div className="relative grid aspect-4/5 max-w-48 place-items-center bg-[#0006]">{src ? <GuardedPhoto src={src} alt={name} /> : "No photo yet"}</div>
      <label className="grid gap-2">
        {src ? "Change the photo" : "Add a photo"}
        <input
          type="file"
          accept="image/*"
          disabled={hang.isPending}
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) hang.mutate(file);
            event.target.value = "";
          }}
          className="w-full text-sm file:mr-3 file:min-h-11 file:bg-[#ffc53d] file:px-4 file:font-bold file:text-[#3a1a02]"
        />
      </label>
      {src && <button type="button" disabled={takeDown.isPending} onClick={() => takeDown.mutate()} className="stone-key mx-1 mb-2 justify-self-start">Remove the photo</button>}
      <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{(hang.error ?? takeDown.error)?.message}</p>
    </li>
  );
}
