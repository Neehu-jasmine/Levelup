"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useRef } from "react";
import { deletePlayer } from "@/lib/api";

export function LeaveGame() {
  const dialog = useRef<HTMLDialogElement>(null);
  const router = useRouter();
  const queries = useQueryClient();
  const leave = useMutation({
    mutationFn: deletePlayer,
    onSuccess: () => {
      queries.removeQueries({ queryKey: ["dashboard"] });
      router.push("/");
    },
  });
  return (
    <>
      <button type="button" onClick={() => dialog.current!.showModal()} className="min-h-11 underline underline-offset-4">
        Delete my character
      </button>
      <dialog ref={dialog} aria-labelledby="leave-title" className="slate m-auto max-w-sm p-7 backdrop:bg-black/70">
        <h2 id="leave-title" className="font-pixel text-2xl font-bold">Delete your character?</h2>
        <p className="mt-2 leading-relaxed">
          This removes your profile, your missions and anything you ticked as sore. It can’t be undone.
        </p>
        <p role="alert" className="mt-2 font-bold text-[#ff9a8a]">{leave.error?.message}</p>
        <div className="mt-5 flex gap-6 pb-2">
          <button type="button" autoFocus onClick={() => dialog.current!.close()} className="stone-key grow">
            Keep it
          </button>
          <button type="button" disabled={leave.isPending} onClick={() => leave.mutate()} className="stone-key danger-key grow">
            Delete it
          </button>
        </div>
      </dialog>
    </>
  );
}
