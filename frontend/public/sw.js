// Runs in the background, also when the game is closed. It only shows the mentor's reminders.

const GAME = "/play/";
const TAG = "mentor";

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

self.addEventListener("push", (event) => {
  const { title, body, universe, language, kind, start, rest, rested, tag = TAG } = event.data.json();
  const quiet = kind === "hello" || kind === "quest";
  event.waitUntil(
    self.registration.showNotification(title, {
      body,
      lang: language,
      icon: `/icons/${universe}.png`,
      badge: "/icons/badge.png",
      // One tag, so a new reminder takes the place of the last one, and still makes a sound.
      // Each habit has a tag of its own.
      tag,
      renotify: true,
      requireInteraction: !quiet,
      vibrate: kind === "last" ? [200, 100, 200, 100, 400] : [200, 100, 200],
      actions: quiet || kind === "farewell" ? [] : [{ action: "start", title: start }, { action: "rest", title: rest }],
      data: { title, universe, language, rested },
    }),
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(event.action === "rest" ? restToday(event.notification.data) : openGame());
});

async function openGame() {
  const open = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
  const game = open.find((page) => new URL(page.url).pathname.startsWith(GAME));
  return game ? game.focus() : self.clients.openWindow(GAME);
}

async function restToday({ title, universe, language, rested }) {
  const answer = await fetch("/api/v1/rest", { method: "POST" }).catch(() => null);
  if (!answer?.ok) return openGame();
  return self.registration.showNotification(title, { body: rested, lang: language, icon: `/icons/${universe}.png`, badge: "/icons/badge.png", tag: TAG, silent: true });
}
