import { call } from "./api";

export type DeveloperSlug = "neeha" | "ranga";
/** Names stay as they are in every language. */
export const DEVELOPERS: { slug: DeveloperSlug; name: string; initials: string }[] = [
  { slug: "neeha", name: "S. Neeha Jasmine", initials: "NJ" },
  { slug: "ranga", name: "Chinna Ranga", initials: "CR" },
];
/** Beside the name of a college, so these aren’t translated either. */
export const STUDIES = ["Student", "ECE Department, SRIT"];
/** Small on purpose, so a saved copy is of little use. */
export const PORTRAIT = { side: 640, bytes: 200_000 };

type Hung = { developer: DeveloperSlug; version: number };
const path = (slug: DeveloperSlug) => `/developers/${slug}/photo`;
const key = (secret: string) => ({ Authorization: `Bearer ${secret}` });

/** The address of each photo that is there. */
export async function getPhotos(): Promise<Partial<Record<DeveloperSlug, string>>> {
  const hung: Hung[] = await (await call("/developers", { cache: "no-store" })).json();
  return Object.fromEntries(hung.map(({ developer, version }) => [developer, `/api/v1${path(developer)}?v=${version}`]));
}
export function hangPhoto(secret: string, slug: DeveloperSlug, picture: Blob) {
  const body = new FormData();
  body.append("picture", picture, "photo.jpg");
  return call(path(slug), { method: "PUT", headers: key(secret), body });
}
export const takePhotoDown = (secret: string, slug: DeveloperSlug) => call(path(slug), { method: "DELETE", headers: key(secret) });
