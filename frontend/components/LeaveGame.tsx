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
      <dialog ref={dialog} aria-labelledby="leave-title" className="m-auto max-w-sm rounded-lg bg-paper p-6 font-sans text-ink backdrop:bg-ink/80">
        <h2 id="leave-title" className="text-2xl font-bold">Delete your character?</h2>
        <p className="mt-2 leading-relaxed">
          This removes your profile, your missions and anything you ticked as sore. It can’t be undone.
        </p>
        <p role="alert" className="mt-2 font-bold text-verdict">{leave.error?.message}</p>
        <div className="mt-4 flex gap-3">
          <button type="button" autoFocus onClick={() => dialog.current!.close()} className="min-h-12 grow rounded-md border-2 border-ink px-4 font-bold">
            Keep it
          </button>
          <button type="button" disabled={leave.isPending} onClick={() => leave.mutate()} className="min-h-12 grow rounded-md bg-verdict px-4 font-bold text-white">
            Delete it
          </button>
        </div>
      </dialog>
    </>
  );
}
