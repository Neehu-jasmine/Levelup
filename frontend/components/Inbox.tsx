"use client";

import { useMutation } from "@tanstack/react-query";
import { type About, getInbox } from "@/lib/feedback";

const TITLES: Record<About, string> = { like: "Likes", problem: "Broken", idea: "Idea" };

/** Where the maker reads all feedback. In English only, because no player ever opens it. */
export function Inbox() {
  const open = useMutation({ mutationFn: getInbox });
  return (
    <main className="min-h-dvh bg-[url(/art/sky.webp)] bg-cover bg-fixed bg-bottom p-5 text-white">
      <div className="mx-auto grid max-w-2xl gap-6 py-6">
        <h1 className="font-pixel text-4xl font-bold [text-shadow:0_4px_0_#0b1a4d]">Players’ feedback</h1>
        {open.data ? (
          <>
            <p className="text-lg font-bold" role="status">
              {open.data.length === 0 ? "Nobody has written yet." : `${open.data.length} so far, newest first.`}
            </p>
            <ul className="grid gap-5">
              {open.data.map((one) => (
                <li key={one.id} className="slate grid gap-2 p-5">
                  <p className="font-pixel text-lg font-semibold">{TITLES[one.about]} · {one.name ?? "Somebody"}</p>
                  <p className="text-lg leading-snug break-words whitespace-pre-line">{one.words}</p>
                  <p className="text-sm text-[var(--soft)]">
                    {new Date(one.sent_at).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit", hour12: true })}, {one.plays ? "a player" : "a visitor on the main page"}, <span className="capitalize">{one.language}</span>
                  </p>
                  <p className={`font-bold ${one.may_quote ? "text-[#9cf0b0]" : "text-[#ffb3a3]"}`}>{one.may_quote ? one.name ? "You may quote this with their name." : "You may quote this without a name." : "Private. Don’t quote this."}</p>
                </li>
              ))}
            </ul>
          </>
        ) : (
          <form
            onSubmit={(event) => {
              event.preventDefault();
              open.mutate(String(new FormData(event.currentTarget).get("key")).trim());
            }}
            className="slate grid gap-5 p-6"
          >
            <label className="grid gap-2 text-lg font-bold">
              Your key
              <input name="key" type="password" required autoComplete="current-password" className="field" />
            </label>
            <p className="leading-snug text-[var(--soft)]">It’s called FEEDBACK_KEY, on the Environment page of your service on Render.</p>
            <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{open.error?.message}</p>
            <button disabled={open.isPending} className="gold-key gold-key-small mx-1 mb-2 justify-self-start">Open the inbox</button>
          </form>
        )}
      </div>
    </main>
  );
}
