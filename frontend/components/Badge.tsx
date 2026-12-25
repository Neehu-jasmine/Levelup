import type { Badge, Rarity, Slug } from "@/lib/api";
import { Art, type ArtName } from "./Art";

export const RARITY: Record<Rarity, { label: string; color: string }> = {
  common: { label: "Common", color: "#e0a06c" },
  uncommon: { label: "Uncommon", color: "#c9d6ee" },
  rare: { label: "Rare", color: "#ffc53d" },
  epic: { label: "Epic", color: "#cfa6ff" },
  legendary: { label: "Legendary", color: "#ffe27a" },
};

export function BadgeArt({ slug, badge, className = "" }: { slug: Slug; badge: Pick<Badge, "key" | "earned_on">; className?: string }) {
  return (
    <Art
      lazy
      name={`badge-${slug}-${badge.key}` as ArtName}
      className={`${className} ${badge.earned_on ? "drop-shadow-[0_8px_10px_#0008]" : "badge-locked"}`}
    />
  );
}

/** The rank badge the player wears: the highest they have earned, or their first badge. */
export const wornBadge = (badges: Badge[]) =>
  badges.findLast((badge) => badge.key.startsWith("rank_") && badge.earned_on) ?? badges.find((badge) => badge.key === "first" && badge.earned_on);
