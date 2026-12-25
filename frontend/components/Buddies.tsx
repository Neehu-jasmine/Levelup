"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { type Buddy, BUDDIES, face } from "@/figure/sprite";
import { changeBuddy } from "@/lib/api";
import { t } from "@/lib/text";

const NAMES: Record<Buddy, string> = { kai: "Kai", hana: "Hana", aira: "Aira", ryo: "Ryo" };

function BuddyFace({ buddy, className }: { buddy: Buddy; className: string }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const { wide, high } = face(buddy);
  useEffect(() => {
    const context = canvas.current!.getContext("2d")!;
    const { wide, high, pixels } = face(buddy);
    const picture = context.createImageData(wide, high);
    new Uint32Array(picture.data.buffer).set(pixels);
    context.putImageData(picture, 0, 0);
  }, [buddy]);
  return <canvas ref={canvas} width={wide} height={high} aria-hidden className={`object-contain [image-rendering:pixelated] ${className}`} />;
}

/** Who shows the exercises. The change is saved straight away. */
export function Buddies({ value }: { value: Buddy }) {
  const queries = useQueryClient();
  const change = useMutation({ mutationFn: changeBuddy, onSuccess: (fresh) => queries.setQueryData(["dashboard"], fresh) });
  const chosen = change.isPending ? change.variables : value;
  return (
    <fieldset className="w-full max-w-sm">
      <legend className="mx-auto mb-3 text-lg font-bold">{t("Who shows you the moves?")}</legend>
      <div className="grid grid-cols-4 gap-3">
        {BUDDIES.map((buddy) => (
          <label key={buddy} className="grid">
            <input type="radio" name="buddy" className="peer sr-only" checked={buddy === chosen} disabled={change.isPending} onChange={() => change.mutate(buddy)} />
            <span className="chip pick grid justify-items-center gap-1 px-1 pt-2 pb-3 font-bold peer-focus-visible:outline-3 peer-focus-visible:outline-offset-4">
              <BuddyFace buddy={buddy} className="h-13 w-full" />
              {NAMES[buddy]}
            </span>
          </label>
        ))}
      </div>
      <p role="alert" className="mt-3 font-bold empty:hidden">{change.error?.message}</p>
    </fieldset>
  );
}
