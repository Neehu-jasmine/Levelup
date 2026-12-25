import type { ComponentType } from "react";
import type { Slug } from "@/lib/api";
import { CommandScene } from "./avengers/Scene";
import { StudyScene } from "./harry-potter/Scene";
import { VillageScene } from "./naruto/Scene";

export const SCENES: Record<Slug, ComponentType<{ className?: string }>> = {
  naruto: VillageScene,
  avengers: CommandScene,
  harry_potter: StudyScene,
};

/** Lettering that belongs to each universe. */
export const DISPLAY: Record<Slug, string> = {
  naruto: "font-brush",
  avengers: "font-console font-semibold [font-stretch:125%]",
  harry_potter: "font-letter",
};
