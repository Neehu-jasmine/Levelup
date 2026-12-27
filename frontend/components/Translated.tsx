"use client";

import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { translateLine } from "@/lib/api";
import { type Language, languageOf, LANGUAGES } from "@/lib/languages";
import { t } from "@/lib/text";
import { useVoice } from "@/lib/voice";

/** What the mentor just said, for a friend who reads another language. */
export function Translated({ line, spoken }: { line: string; spoken: Language }) {
  // Sarvam Translate has no Hinglish, and Hinglish already counts as Hindi.
  const choices = LANGUAGES.filter(({ value }) => value !== "hinglish" && value !== spoken && !(spoken === "hinglish" && value === "hindi"));
  const [to, setTo] = useState<Language>(choices[0].value);
  const translate = useMutation({
    mutationFn: () => translateLine(line, to, spoken),
    onSuccess: ({ step }) => useVoice.setState(({ steps }) => ({ steps: [...steps.filter((old) => old.step !== "translated"), step] })),
  });
  return (
    <details>
      <summary className="min-h-11 cursor-pointer content-center font-bold underline underline-offset-4">{t("Translate this for a friend")}</summary>
      <div className="mt-2 grid gap-4 pb-2">
        <div className="mx-1 flex flex-wrap gap-4">
          <select aria-label={t("Your friend’s language")} value={to} disabled={translate.isPending} onChange={(event) => { setTo(event.target.value as Language); translate.reset(); }} className="field min-w-0 grow basis-40">
            {choices.map(({ value, label }) => <option key={value} value={value}>{label}</option>)}
          </select>
          <button type="button" disabled={translate.isPending} onClick={() => translate.mutate()} className="stone-key disabled:opacity-60">
            {translate.isPending ? t("Translating") : t("Translate")}
          </button>
        </div>
        <div aria-live="polite">
          {translate.data && <p lang={languageOf(to).code} className="text-lg leading-snug font-medium">{translate.data.line}</p>}
          {translate.error && <p className="font-bold">{translate.error.message}</p>}
        </div>
      </div>
    </details>
  );
}
