import type { Slug } from "@/lib/api";
import { Art, type ArtName } from "./Art";

export const MENTOR_ART: Record<Slug, ArtName> = { naruto: "goro", avengers: "vanta", harry_potter: "quill" };

/** The mentor's face in a small frame. */
export function Portrait({ slug, className = "" }: { slug: Slug; className?: string }) {
  return (
    <span className={`tile grid overflow-hidden ${className}`}>
      <Art name={MENTOR_ART[slug]} className={`h-full w-full object-cover ${slug === "avengers" ? "object-contain p-0.5" : "origin-top scale-110 object-top"}`} />
    </span>
  );
}
