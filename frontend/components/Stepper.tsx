import { t } from "@/lib/text";

/** A number with a key on each side, big enough for a tired thumb. It can also be typed. */
export function Stepper({ label, value, onChange, step = 1, min, max, unit = "", compact = false }: {
  label: string;
  value: number;
  onChange: (value: number) => void;
  step?: number;
  min: number;
  max: number;
  unit?: string;
  /** Hides the label from the eye. */
  compact?: boolean;
}) {
  const change = (next: number) => onChange(Math.min(max, Math.max(min, Math.round(next * 100) / 100)));
  return (
    <div role="group" aria-label={label} className="grid content-start gap-1">
      {!compact && <span className="text-sm leading-tight font-bold text-[var(--soft)]">{label}</span>}
      <span className="flex h-12 items-stretch bg-[#0006] shadow-[0_0_0_2px_var(--edge)]">
        <button type="button" aria-label={t("Less")} disabled={value <= min} onClick={() => change(value - step)} className="w-10 shrink-0 font-pixel text-2xl font-bold hover:bg-[#fff2] disabled:opacity-30">−</button>
        <span className="flex min-w-0 grow items-center justify-center">
          <input
            aria-label={label}
            inputMode="decimal"
            value={value}
            onFocus={(event) => event.target.select()}
            onChange={(event) => {
              const typed = Number(event.target.value.replace(",", "."));
              if (!Number.isNaN(typed)) onChange(Math.min(max, typed));
            }}
            onBlur={() => change(value)}
            className="w-full min-w-0 bg-transparent text-center text-xl font-bold tabular-nums outline-none focus:bg-[#fff2]"
          />
          {unit && <span className="shrink-0 pr-1 text-sm text-[var(--soft)]">{unit}</span>}
        </span>
        <button type="button" aria-label={t("More")} disabled={value >= max} onClick={() => change(value + step)} className="w-10 shrink-0 font-pixel text-2xl font-bold hover:bg-[#fff2] disabled:opacity-30">+</button>
      </span>
    </div>
  );
}
