import type { ReactNode } from "react";
import type { Slug } from "@/lib/api";
import { Particles } from "./landing/Particles";
import { Art } from "./Art";

const AIR = { naruto: "leaves", avengers: "sparks", harry_potter: "motes" } as const;

/** A universe's training ground. Its size follows the box it is in, and `.on-ground` stands on its floor. */
export function Stage({ slug, children }: { slug: Slug; children?: ReactNode }) {
  return (
    <div className="stage absolute inset-0 overflow-hidden bg-cover bg-bottom" style={{ backgroundImage: `url(/art/sky-${slug}.webp)` }}>
      <Art name={`ground-${slug}`} sizes="(min-width: 1024px) 110vw, 220vw" className="stage-ground absolute bottom-0 left-1/2 h-auto max-w-none -translate-x-1/2" />
      <Particles kind={AIR[slug]} count={12} />
      {children}
    </div>
  );
}
