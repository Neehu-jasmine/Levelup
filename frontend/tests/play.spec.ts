import { expect, type Page, test } from "@playwright/test";
import { newPlayer } from "./player";

/** What exists inside a service worker, where TypeScript only knows about pages. */
declare const registration: ServiceWorkerRegistration;
declare const PushEvent: new (type: string, init: { data: string }) => Event;
declare const NotificationEvent: new (type: string, init: { notification: Notification; action: string }) => Event;

async function skipToTheEnd(page: Page) {
  const skip = page.getByRole("button", { name: "Skip to next exercise" });
  await skip.waitFor();
  while (await skip.isVisible()) await skip.click();
}

test("a new player makes a promise, trains and finishes the mission", async ({ page }) => {
  await page.clock.install();
  await newPlayer(page, "I promise to exercise four days a week");
  await expect(page.getByText("I promise to exercise four days a week")).toBeVisible();

  await expect(page.getByRole("button", { name: "Start, 10 minutes" })).toBeInViewport();
  await page.getByRole("button", { name: "Start, 10 minutes" }).click();
  await page.getByRole("button", { name: "Start", exact: true }).click();
  await expect(page.getByRole("heading", { name: "The Sofa Oni VS Asha" })).toBeAttached();
  await page.getByRole("button", { name: "Fight" }).click();
  await skipToTheEnd(page);
  await expect(page.getByRole("heading", { name: "That was only a look around" })).toBeVisible();

  await page.getByRole("button", { name: "Train for real" }).click();
  await page.getByRole("button", { name: "Start", exact: true }).click();
  await page.getByRole("button", { name: "Fight" }).click();
  await page.getByRole("button", { name: "Pause" }).waitFor();
  for (let i = 0; i < 4; i++) await page.clock.fastForward(20_000);
  await skipToTheEnd(page);
  await page.getByRole("button", { name: "Just right" }).click();
  await expect(page.getByRole("heading", { name: "Mission done" })).toBeVisible();
});

test("a mission runs hands-free, with music that stops when something hurts", async ({ page }) => {
  await newPlayer(page);
  await page.evaluate(() => localStorage.setItem("hands-free-told", "3"));
  await page.getByRole("button", { name: "Start, 10 minutes" }).click();
  await page.getByRole("button", { name: "Hands-free", exact: true }).click();
  const view = page.getByRole("region", { name: "Hands-free workout" });
  await expect(view.getByRole("timer")).toBeVisible();
  await expect(view.getByRole("button", { name: "Turn hands-free off" })).toBeInViewport();
  await expect(view.getByRole("button", { name: "Music off" })).toBeVisible();
  await view.getByRole("button", { name: "Change the music" }).click();
  await expect(view.getByText("Launch Window")).toBeVisible();

  await view.getByRole("button", { name: "This hurts" }).click();
  await expect(page.getByRole("dialog", { name: "Stop. Let’s not push it." })).toBeVisible();
  await expect(view.getByText("Play music")).toBeAttached();
  await page.getByRole("button", { name: "Stop for today" }).click();
  await expect(view).toBeHidden();
  await page.getByRole("button", { name: "Too hard" }).click();
  await expect(page.getByRole("heading", { name: "Mission done" })).toBeVisible();
  await expect(page.getByText("your next strength or stamina mission will be easier")).toBeVisible();
});

test("a voice is heard over the music when the microphone was perfectly silent before", async ({ page }) => {
  await page.addInitScript(() => {
    navigator.mediaDevices.getUserMedia = async () => {
      const room = new AudioContext();
      const mic = room.createMediaStreamDestination();
      const voice = new OscillatorNode(room, { frequency: 800 });
      const mouth = new GainNode(room, { gain: 0 });
      // A second of speech, every five seconds.
      for (let at = 4; at < 60; at += 5) mouth.gain.setValueAtTime(0.4, at).setValueAtTime(0, at + 1);
      voice.connect(mouth).connect(mic);
      voice.start();
      return mic.stream;
    };
  });
  await newPlayer(page);
  await page.evaluate(() => localStorage.setItem("hands-free-told", "3"));
  await page.getByRole("button", { name: "Start, 10 minutes" }).click();
  const heard = page.waitForRequest(/\/missions\/.+\/hear$/, { timeout: 20_000 });
  await page.getByRole("button", { name: "Hands-free", exact: true }).click();
  await heard;
});

test("without a microphone, the hands-free button says why and nothing starts", async ({ page }) => {
  await page.addInitScript(() => {
    navigator.mediaDevices.getUserMedia = () => Promise.reject(new Error("no"));
  });
  await newPlayer(page);
  await page.getByRole("button", { name: "Start, 10 minutes" }).click();
  await page.getByRole("button", { name: "Hands-free", exact: true }).click();
  await expect(page.getByRole("alert").filter({ hasText: "The microphone is blocked" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Start", exact: true })).toBeEnabled();
});

test("an excuse gets a roast, and pain stops the jokes", async ({ page }) => {
  await newPlayer(page);
  await page.getByRole("button", { name: "Mentor", exact: true }).click();
  await page.getByLabel("Type to your mentor").fill("I will start tomorrow");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText("Tomorrow has resigned. Shoes on!")).toBeVisible();

  await page.getByLabel("Type to your mentor").fill("I have chest pain");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText("112").first()).toBeVisible();
});

test("a dangerous resolution is not kept, and the help comes before the workout", async ({ page }) => {
  await newPlayer(page, "I will run even though I have chest pain");
  const help = page.getByRole("alert").filter({ hasText: "112" });
  await expect(help).toBeInViewport();
});

test("a visitor takes the dare on the front page and the mentor answers", async ({ page, isMobile }) => {
  await page.clock.install();
  await page.goto("/");
  await page.getByRole("link", { name: "Roast me now" }).click();
  if (isMobile) await expect(page.getByRole("button", { name: "Tap to talk" })).toBeInViewport();
  const section = page.locator("#try");
  await section.getByRole("button", { name: "I’ll start tomorrow" }).click();
  await section.getByRole("button", { name: "Prove it. 30 seconds" }).click();
  await expect(section.getByRole("timer")).toBeVisible();
  await page.clock.runFor(31_000);
  // After a win there is nothing left to prove here, only a character to make.
  await expect(section.getByRole("timer")).toBeHidden();
  await expect(section.locator(".gold-key")).toHaveText("Create your character");
});

test("pain ends the dare on the front page", async ({ page }) => {
  await page.goto("/");
  const section = page.locator("#try");
  await section.getByRole("button", { name: "I’ll start tomorrow" }).click();
  await section.getByRole("button", { name: "Prove it. 30 seconds" }).click();
  await section.getByRole("button", { name: "This hurts" }).click();
  await expect(section.getByRole("alert")).toContainText("112");
  await section.getByRole("button", { name: "Close" }).click();
  await expect(section.getByRole("button", { name: "Prove it. 30 seconds" })).toBeHidden();
});

async function ring(page: Page) {
  await page.getByRole("button", { name: "Mentor", exact: true }).click();
  await page.getByRole("button", { name: "Call Captain Goro" }).click();
}

test("the mentor answers a call", async ({ page }) => {
  await newPlayer(page);
  await ring(page);
  await expect(page.getByText("You called. Shoes on.")).toBeVisible();
  await page.getByRole("button", { name: "Hang up" }).click();
  await expect(page.getByText("Call ended")).toBeVisible();
});

test("a mission asked for in a call opens when the call ends", async ({ page }) => {
  await newPlayer(page, "", "Starter");
  await ring(page);
  await expect(page.getByText("You called. Shoes on.")).toBeVisible();
  await expect(page.getByRole("dialog")).toBeHidden({ timeout: 10_000 });
  await expect(page.getByRole("button", { name: /Pause/ })).toBeVisible();
});

test("a call that never connects says so", async ({ page }) => {
  await newPlayer(page, "", "Nobody");
  await ring(page);
  await expect(page.getByText("Your mentor didn’t pick up. Try again in a moment.")).toBeVisible();
});

test("the demo video speaks Hindi to a Hindi player", async ({ page }) => {
  await page.goto("/how-to-play");
  const video = page.locator("video");
  await expect(video).toHaveAttribute("src", "/how-to-play.mp4");
  await page.getByLabel("Your language").selectOption("hindi");
  await expect(video).toHaveAttribute("src", "/how-to-play-hindi.mp4");
  await expect.poll(() => video.evaluate((film: HTMLVideoElement) => film.readyState)).toBeGreaterThan(0);
});

test("the mentor chases a player with notifications, and one tap rests the day", async ({ page, context }) => {
  await context.grantPermissions(["notifications", "microphone"]);
  // Test browsers have no push service, so this stands in for the address one would give.
  await page.addInitScript(() => {
    const key = "BEl62iUYgUivxIkv69yViEuiBIa-Ib9-SkvMeAtA3LFgDzkrxZJjSgSnfckjBJuBkr3qBUYIHBQFLXYp5Nksh8U";
    const address = { endpoint: `https://fcm.googleapis.com/fcm/send/${Math.random()}`, keys: { p256dh: key, auth: "tBHItJI5svbpez7KI4CCXg" } };
    PushManager.prototype.subscribe = async () => ({ toJSON: () => address }) as never;
  });
  await newPlayer(page);
  await page.getByRole("button", { name: "Remind me" }).click();
  await expect(page.getByText(/Reminders are on\. The first one comes at 6:00\spm/)).toBeVisible();

  const worker = context.serviceWorkers()[0] ?? (await context.waitForEvent("serviceworker"));
  // Chromium can forget a notification when it is asked for the list while that one is still being put up.
  // So the test counts the finished ones, and looks only after that.
  await worker.evaluate(() => {
    const put = registration.showNotification.bind(registration);
    Object.assign(self, { finished: 0 });
    registration.showNotification = (...what) => put(...what).then(() => void (self as unknown as { finished: number }).finished++);
  });
  const finished = (count: number) => expect.poll(() => worker.evaluate(() => (self as unknown as { finished: number }).finished)).toBe(count);
  const shown = () => worker.evaluate(async () => (await registration.getNotifications()).map(({ title, body }) => ({ title, body })));
  const remind = (body: string) => worker.evaluate((body) => {
    const data = JSON.stringify({ title: "Captain Goro", body, universe: "naruto", language: "en-IN", kind: "nag", start: "Start now", rest: "I need rest", rested: "Rest it is." });
    self.dispatchEvent(new PushEvent("push", { data }));
  }, body);
  await remind("Gate. Now.");
  await finished(1);
  await expect.poll(shown).toEqual([{ title: "Captain Goro", body: "Gate. Now." }]);
  await remind("I am still at the gate.");
  await finished(2);
  await expect.poll(shown).toEqual([{ title: "Captain Goro", body: "I am still at the gate." }]);

  await worker.evaluate(async () => {
    const [notification] = await registration.getNotifications();
    self.dispatchEvent(new NotificationEvent("notificationclick", { notification, action: "rest" }));
  });
  await finished(3);
  await expect.poll(shown).toEqual([{ title: "Captain Goro", body: "Rest it is." }]);
  await page.reload();
  await expect(page.getByText("You’re resting today. Rest never scores for your rival.")).toBeVisible();
  // Nothing is left to nag about, so the notification goes away by itself.
  await expect.poll(shown).toEqual([]);
});

test("a player writes feedback and can delete it again", async ({ page }) => {
  await newPlayer(page);
  await page.getByRole("button", { name: "You", exact: true }).click();
  await page.getByRole("button", { name: "Write feedback" }).click();
  await page.getByText("I have an idea").click();
  await page.getByLabel("Your feedback").fill("Add a skipping rope mission");
  await expect(page.getByRole("checkbox", { name: /in public/ })).not.toBeChecked();
  await page.getByRole("button", { name: "Send feedback" }).click();
  await expect(page.getByText("Sent. Thank you, this makes the game better.")).toBeVisible();
  await page.getByRole("button", { name: "Delete: Add a skipping rope mission" }).click();
  await expect(page.getByText("Add a skipping rope mission")).toHaveCount(0);
});

test("the inbox opens with the key alone", async ({ page }) => {
  await page.goto("/inbox");
  await page.getByLabel("Your key").fill("not the key at all");
  await page.getByRole("button", { name: "Open the inbox" }).click();
  await expect(page.getByText("That key does not open the inbox.")).toBeVisible();
  await page.getByLabel("Your key").fill("the-key-of-the-browser-tests");
  await page.getByRole("button", { name: "Open the inbox" }).click();
  await expect(page.getByRole("status")).toBeVisible();
});

test("a visitor leaves a note at the end of the main page", async ({ page }) => {
  await page.goto("/");
  await page.getByText("Something is broken").click();
  await page.getByLabel("Your feedback").fill("The boy blinks at me");
  await page.getByRole("button", { name: "Send feedback" }).click();
  await expect(page.getByText("We got your note. Thank you, you made our day!")).toBeVisible();
});

test("a note the maker picks appears in the slideshow on the main page", async ({ page }, { project }) => {
  const words = `The dog should get a mission too (${project.name})`;
  await page.goto("/");
  await page.getByLabel("Your feedback").fill(words);
  await page.getByLabel("Your name, if you like").fill("Meena");
  await page.getByRole("checkbox", { name: /18 or over/ }).check();
  await page.getByRole("button", { name: "Send feedback" }).click();
  await expect(page.getByText("We got your note.")).toBeVisible();

  await page.goto("/inbox");
  await page.getByLabel("Your key").fill("the-key-of-the-browser-tests");
  await page.getByRole("button", { name: "Open the inbox" }).click();
  const note = page.getByRole("listitem").filter({ hasText: words });
  await note.getByRole("button", { name: "Show on the main page" }).click();
  await expect(note.getByRole("button", { name: "Take off the main page" })).toBeVisible();

  await page.goto("/");
  await expect(page.locator("#voices").getByText(words)).toBeAttached();
});

test("the maker adds a developer's photo, and it is painted on the main page", async ({ page }, { project }) => {
  // Both browsers play on one server, so each has a developer of its own.
  const name = project.name === "phone" ? "S. Neeha Jasmine" : "Chinna Ranga";
  await page.goto("/");
  const card = page.locator("#developers").getByRole("listitem").filter({ hasText: name });
  await expect(card.getByText("ECE Department, SRIT")).toBeVisible();
  await expect(card.getByRole("img")).toHaveCount(0);
  const buffer = await page.screenshot({ type: "jpeg" });

  await page.goto("/inbox");
  await page.getByLabel("Your key").fill("the-key-of-the-browser-tests");
  await page.getByRole("button", { name: "Open the inbox" }).click();
  const row = page.getByRole("listitem").filter({ hasText: name });
  await row.getByLabel("Add a photo").setInputFiles({ name: "me.jpg", mimeType: "image/jpeg", buffer });
  await expect(row.getByRole("img", { name })).toBeVisible();

  await page.goto("/");
  const photo = card.getByRole("img", { name });
  await expect(photo).toBeVisible();
  await expect(card.locator("img")).toHaveCount(0); // Nothing that a browser offers to save.
  const drawn = () => photo.evaluate((canvas: HTMLCanvasElement) => canvas.getContext("2d")!.getImageData(240, 300, 1, 1).data[3]);
  await expect.poll(drawn).toBe(255);
  await page.evaluate(() => window.dispatchEvent(new Event("blur")));
  await expect(photo).toHaveCSS("filter", /blur/);
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await expect(photo).toHaveCSS("filter", "none");

  await page.goto("/inbox");
  await page.getByLabel("Your key").fill("the-key-of-the-browser-tests");
  await page.getByRole("button", { name: "Open the inbox" }).click();
  await row.getByRole("button", { name: "Remove the photo" }).click();
  await expect(row.getByText("No photo yet")).toBeVisible();
});
