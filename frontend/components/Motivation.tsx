"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { changeMotivation, type Dashboard } from "@/lib/api";
import { MOTIVATIONS } from "@/lib/options";
import { t } from "@/lib/text";
import { Choices } from "./Choices";

/** Roast Mode, Cheer Mode or Surprise Me. A tap is enough, there is nothing to save. */
export function MotivationPicker({ data }: { data: Dashboard }) {
  const queries = useQueryClient();
  const change = useMutation({ mutationFn: changeMotivation, onSuccess: (fresh) => queries.setQueryData(["dashboard"], fresh) });
  const now = change.isPending ? change.variables : data.player.motivation;
  return (
    <section className="slate grid w-full gap-4 p-6">
      <Choices legend={t("How should {name} talk to you?", { name: data.mentor.name })} name="motivation" options={MOTIVATIONS} value={now} onChange={(value) => change.mutate(value)} />
      <p className="text-sm leading-snug text-[var(--soft)]">{t("If something hurts, or you are ill or having a hard time, the jokes stop in every mode.")}</p>
      <p role="alert" className="font-bold empty:hidden">{change.error?.message}</p>
    </section>
  );
}
