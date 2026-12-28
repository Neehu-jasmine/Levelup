import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { call } from "./api";
import { locale, t } from "./text";

/** What the server knows. `times` are the reminders of one day, such as 18:00. */
export type Reminders = { key: string; on: boolean; hour: number; times: string[] };
/** needs_install: an iPhone only allows this for a site on its Home Screen. */
export type Support = "yes" | "blocked" | "needs_install" | "no";

/** Such as “6:00 pm”, in the player's language. */
export const clock = (time: string) => {
  const [hours, minutes] = time.split(":").map(Number);
  return new Date(2000, 0, 1, hours, minutes).toLocaleTimeString(locale(), { hour: "numeric", minute: "2-digit", hour12: true });
};

const put = (path: string, body: unknown, method = "PUT") =>
  call(path, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

const getReminders = async (): Promise<Reminders> => (await call("/reminders")).json();
const choose = async (on: boolean, hour: number): Promise<Reminders> => (await put("/reminders", { on, hour })).json();
const testReminder = () => call("/reminders/test", { method: "POST" });

function support(): Support {
  if ("serviceWorker" in navigator && "PushManager" in window && "Notification" in window) {
    return Notification.permission === "denied" ? "blocked" : "yes";
  }
  return /iPhone|iPad/.test(navigator.userAgent) || (navigator.userAgent.includes("Mac") && navigator.maxTouchPoints > 1) ? "needs_install" : "no";
}

async function subscription() {
  if (!("serviceWorker" in navigator)) return null;
  const worker = await navigator.serviceWorker.getRegistration("/");
  return (await worker?.pushManager?.getSubscription()) ?? null;
}

const bytes = (key: string) => Uint8Array.from(atob(key.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));

async function subscribe(key: string) {
  if ((await Notification.requestPermission()) !== "granted") {
    throw new Error(t("Your browser said no. Allow notifications for this site, then try again."));
  }
  await navigator.serviceWorker.register("/sw.js");
  const worker = await navigator.serviceWorker.ready;
  const options = { userVisibleOnly: true, applicationServerKey: bytes(key) };
  const found = await worker.pushManager.subscribe(options).catch(async () => {
    // A subscription made with an older key is in the way.
    await (await worker.pushManager.getSubscription())?.unsubscribe();
    return worker.pushManager.subscribe(options).catch(() => {
      throw new Error(t("This browser couldn’t turn reminders on. Chrome on Android works best."));
    });
  });
  await put("/reminders/device", found.toJSON());
}

/** Before signing out or deleting the character, so this phone stops hearing about it. */
export async function forgetThisDevice() {
  try {
    const found = await subscription();
    if (!found) return;
    await put("/reminders/device/forget", { endpoint: found.endpoint }, "POST");
    await found.unsubscribe();
  } catch {
    // Signing out matters more. A phone that no longer listens is forgotten by the server later.
  }
}

/** Takes the mentor's reminder off the screen, because there is nothing left to remind them of. */
export async function clearReminders() {
  if (!("serviceWorker" in navigator)) return;
  const worker = await navigator.serviceWorker.getRegistration("/");
  for (const one of (await worker?.getNotifications?.({ tag: "mentor" })) ?? []) one.close();
}

/** The reminders on this device: `here` is true when they are on and this phone will really get them. */
export function useReminders() {
  const queries = useQueryClient();
  const [able, setAble] = useState<Support | null>(null);
  useEffect(() => setAble(support()), []);
  const { data } = useQuery({ queryKey: ["reminders"], queryFn: getReminders });
  const { data: listening = false } = useQuery({
    queryKey: ["reminders", "here"],
    enabled: data !== undefined,
    queryFn: async () => {
      const found = await subscription();
      if (!found || Notification.permission !== "granted") return false;
      // Someone else may have played here before, and browsers sometimes change the address.
      if (data!.on) await put("/reminders/device", found.toJSON());
      else await found.unsubscribe();
      return data!.on;
    },
  });
  const done = (fresh: Reminders, here: boolean) => {
    queries.setQueryData(["reminders"], fresh);
    queries.setQueryData(["reminders", "here"], here);
  };
  const turnOn = useMutation({
    mutationFn: async (hour: number) => {
      await subscribe(data!.key);
      return choose(true, hour);
    },
    onSuccess: (fresh) => done(fresh, true),
    onSettled: () => setAble(support()),
  });
  const turnOff = useMutation({
    mutationFn: async () => {
      const fresh = await choose(false, data!.hour);
      await (await subscription())?.unsubscribe();
      return fresh;
    },
    onSuccess: (fresh) => done(fresh, false),
  });
  const setHour = useMutation({ mutationFn: (hour: number) => choose(true, hour), onSuccess: (fresh) => done(fresh, true) });
  const test = useMutation({ mutationFn: testReminder });
  return { data, able, here: Boolean(data?.on && listening), turnOn, turnOff, setHour, test };
}
