import type { ModelStep } from "@/lib/api";
import { t } from "@/lib/text";

const NAMES: Record<string, string> = {
  "saaras:v4": "Saaras v4",
  "sarvam-prism": "Sarvam Prism",
  "sarvam-105b-conversations": "Sarvam 105B",
  gemma4: "Gemma 4 on Token Factory",
  "sarvam-dictate": "Sarvam Dictate",
  "sarvam-document-ai": "Sarvam Document AI",
  "sarvam-translate:v1": "Sarvam Translate",
  "bulbul:v3": "Bulbul v3",
  "bulbul:v4-flash": "Bulbul v4 Flash",
};
const SIGNS = { crisis: "distress", emergency: "an emergency", unwell: "pain or illness", excuse: "an excuse", doubt: "self-doubt", win: "a finished workout", accept: "an accepted dare" };

/** Who did what for the last reply: Sarvam's models, one line each. */
export function SarvamSteps({ steps, open = false }: { steps: ModelStep[]; open?: boolean }) {
  if (steps.length === 0) return null;
  const took = (name: string) => steps.find((step) => step.step === name)?.seconds ?? 0;
  // The model that sorts the message and the one that picks a tool work at the same time.
  const total = steps.reduce((sum, step) => sum + step.seconds, 0) - Math.min(took("decided"), took("chose"));
  return (
    <details open={open} className="slate w-full p-5">
      <summary className="min-h-7 cursor-pointer font-bold">{t("How Sarvam AI answered in {n} seconds", { n: total.toFixed(1) })}</summary>
      <ol className="mt-4 grid gap-3">
        {steps.map((step) => (
          <li key={step.step} className="grid grid-cols-[1fr_auto] gap-x-4 leading-snug">
            <span>{told(step)}</span>
            <span className="tabular-nums">{step.seconds ? t("{n} sec", { n: step.seconds.toFixed(1) }) : ""}</span>
          </li>
        ))}
      </ol>
    </details>
  );
}

function told(step: ModelStep): string {
  const model = NAMES[step.model] ?? step.model;
  if (step.step === "dictated") return t("{model} wrote down your promise without the ums and changes of mind.", { model });
  if (step.step === "read") return t("{model} read your handwriting.", { model });
  if (step.step === "heard") return t("{model} turned your voice into text.", { model });
  if (step.step === "chose") return step.tools?.includes("look_up") ? t("{model} asked the app for your real numbers.", { model }) : t("{model} worked out what you want done.", { model });
  if (step.step === "wrote") return step.tries === 1 ? t("{model} wrote the line.", { model }) : t("{model} wrote the line, on try {n}.", { model, n: step.tries ?? 1 });
  if (step.step === "checked") return step.safe ? t("{model} checked that it was safe to say.", { model }) : t("{model} stopped the line, so a prepared one was used.", { model });
  if (step.step === "understood") return t("{model} worked out what you want done.", { model });
  if (step.step === "spoke") return t("{model} said it out loud.", { model });
  if (step.step === "translated") return t("{model} put it into your friend’s language.", { model });
  return `${heard(step, model)} ${step.mode === "coach" ? (step.intent === "excuse" ? t("Roast allowed.") : t("No roast needed.")) : t("Jokes off.")}`;
}

/** The strongest thing Prism noticed. */
function heard({ scores = {} }: ModelStep, model: string): string {
  if (Object.keys(scores).length === 0) return t("{model} could not be reached, so the danger word lists decided.", { model });
  const [sign, score] = Object.entries(SIGNS)
    .map(([key, label]) => [label, scores[key] ?? 0] as const)
    .reduce((best, next) => (next[1] > best[1] ? next : best));
  return score >= 0.5 ? t("{model} heard {sign}, {score}% sure.", { model, sign: t(sign), score: Math.round(score * 100) }) : t("{model} heard ordinary talk.", { model });
}
