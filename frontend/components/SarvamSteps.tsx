import type { ModelStep } from "@/lib/api";

const NAMES: Record<string, string> = {
  "saaras:v4": "Saaras v4",
  "sarvam-prism": "Sarvam Prism",
  "sarvam-105b-conversations": "Sarvam 105B",
  gemma4: "Gemma 4 on Token Factory",
  "sarvam-dictate": "Sarvam Dictate",
  "sarvam-document-ai": "Sarvam Document AI",
  "bulbul:v3": "Bulbul v3",
  "bulbul:v4-flash": "Bulbul v4 Flash",
};
const SIGNS = { crisis: "distress", emergency: "an emergency", unwell: "pain or illness", excuse: "an excuse", doubt: "self-doubt", win: "a finished workout", accept: "an accepted dare" };

/** Who did what for the last reply: Sarvam's models, one line each. */
export function SarvamSteps({ steps, open = false }: { steps: ModelStep[]; open?: boolean }) {
  if (steps.length === 0) return null;
  const total = steps.reduce((sum, step) => sum + step.seconds, 0);
  return (
    <details open={open} className="slate w-full p-5">
      <summary className="min-h-7 cursor-pointer font-bold">How Sarvam AI answered in {total.toFixed(1)} seconds</summary>
      <ol className="mt-4 grid gap-3">
        {steps.map((step) => (
          <li key={step.step} className="grid grid-cols-[1fr_auto] gap-x-4 leading-snug">
            <span><strong>{NAMES[step.model] ?? step.model}</strong> {told(step)}</span>
            <span className="tabular-nums">{step.seconds ? `${step.seconds.toFixed(1)} s` : ""}</span>
          </li>
        ))}
      </ol>
    </details>
  );
}

function told(step: ModelStep): string {
  if (step.step === "dictated") return "wrote down your promise without the ums and changes of mind.";
  if (step.step === "read") return "read your handwriting.";
  if (step.step === "heard") return "turned your voice into text.";
  if (step.step === "wrote") return step.tries === 1 ? "wrote the line." : `wrote the line, on try ${step.tries}.`;
  if (step.step === "checked") return step.safe ? "checked that it was safe to say." : "stopped the line, so a prepared one was used.";
  if (step.step === "spoke") return "said it out loud.";
  return `${sign(step)} ${step.mode === "coach" ? (step.intent === "excuse" ? "Roast allowed." : "No roast needed.") : "Jokes off."}`;
}

/** The strongest thing Prism noticed. */
function sign({ scores = {} }: ModelStep): string {
  if (Object.keys(scores).length === 0) return "could not be reached, so the danger word lists decided.";
  const [name, score] = Object.entries(SIGNS)
    .map(([key, label]) => [label, scores[key] ?? 0] as const)
    .reduce((best, next) => (next[1] > best[1] ? next : best));
  return score >= 0.5 ? `was ${Math.round(score * 100)}% sure it heard ${name}.` : "heard ordinary talk.";
}
