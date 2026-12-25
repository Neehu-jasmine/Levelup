import { call, type Dashboard } from "./api";
import { t } from "./text";

export type Visit = {
  id: string;
  date: string;
  entered_at: string;
  left_at: string | null;
  minutes: number | null;
  state: "open" | "done" | "short" | "unfinished";
  place: "near" | "far" | "unknown";
  photos: ("entry" | "exit")[];
  xp: number;
};
export type Visits = { open: Visit | null; done_today: boolean; this_week: number; total: number; gym_saved: boolean; history: Visit[] };
/** A visit that just ended, with the workout that was logged during it. */
export type Left = Visit & { workout: { name: string; sets: number } | null };
export type Shot = { photo: Blob; ticket: string; place: Place | null };
export type Place = { latitude: number; longitude: number; accuracy: number };

export const visitPhoto = (visit: string, end: "entry" | "exit") => `/api/v1/visits/${visit}/${end}`;
const ask = async <T>(path: string, init?: RequestInit): Promise<T> => (await call(path, init)).json();

function form({ photo, ticket, place }: Shot, remember = false) {
  const body = new FormData();
  body.append("photo", photo, "gym.jpg");
  body.append("ticket", ticket);
  if (place) for (const [name, value] of Object.entries(place)) body.append(name, String(value));
  if (remember) body.append("remember", "true");
  return { method: "POST", body };
}

export const getVisits = () => ask<Visits>("/visits");
/** The photo has to come back with this within three minutes. */
export const getTicket = async () => (await ask<{ ticket: string }>("/visits/ticket", { method: "POST" })).ticket;
export const checkIn = (shot: Shot, remember: boolean) => ask<Visits>("/visits", form(shot, remember));
export const checkOut = (visit: string, shot: Shot) => ask<{ visit: Left; dashboard: Dashboard }>(`/visits/${visit}/leave`, form(shot));
export const forgetPhotos = () => ask<Visits>("/visits/photos", { method: "DELETE" });
export const forgetGym = () => ask<Visits>("/visits/gym", { method: "DELETE" });

/** Asks the phone where it is. Null when it can't say, because a visit counts without a place too. */
export const whereAmI = (): Promise<Place | null> =>
  new Promise((resolve) => {
    if (!navigator.geolocation) return resolve(null);
    navigator.geolocation.getCurrentPosition(
      ({ coords: { latitude, longitude, accuracy } }) => resolve({ latitude, longitude, accuracy }),
      () => resolve(null),
      { enableHighAccuracy: true, timeout: 12_000, maximumAge: 30_000 },
    );
  });

const LONGEST_SIDE = 1280;

/** What the camera sees right now, as a JPEG. */
export async function snap(video: HTMLVideoElement): Promise<Blob> {
  const scale = Math.min(1, LONGEST_SIDE / Math.max(video.videoWidth, video.videoHeight));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(video.videoWidth * scale);
  canvas.height = Math.round(video.videoHeight * scale);
  canvas.getContext("2d")!.drawImage(video, 0, 0, canvas.width, canvas.height);
  const photo = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.85));
  if (!photo) throw new Error(t("The camera didn’t give a picture. Try again."));
  return photo;
}
