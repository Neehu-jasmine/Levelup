"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { type About, getInbox, type Received, showOnMainPage } from "@/lib/feedback";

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
