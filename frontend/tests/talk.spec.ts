import { expect, type Page, test } from "@playwright/test";
import { newPlayer } from "./player";

async function tell(page: Page, words: string) {
  await page.getByLabel("Type to your mentor").fill(words);
  await page.getByRole("button", { name: "Send" }).click();
}

/** Counts how often the mentor’s voice was fetched. */
function voices(page: Page) {
  const heard: string[] = [];
  page.on("request", (request) => request.url().includes("/companion/audio/") && heard.push(request.url()));
  return heard;
}

test("a habit is marked by telling the mentor, and taken back", async ({ page }) => {
  await newPlayer(page);
  await page.request.post("/api/v1/habits", { data: { category: "water", target: 8, days: [0, 1, 2, 3, 4, 5, 6] } });
  const drunk = async () => (await (await page.request.get("/api/v1/dashboard")).json()).habits.today[0].amount;
  await page.goto("/play#mentor");
  await tell(page, "I drank three glasses of water");
  await expect(page.getByText("Tomorrow has resigned. Shoes on!")).toBeVisible();
  expect(await drunk()).toBe(3);
  await page.getByText(/How Sarvam AI answered/).click();
  await expect(page.getByText("Sarvam 105B worked out what you want done.")).toBeVisible();
  await page.getByRole("button", { name: "That was wrong. Take it back." }).click();
  await expect(page.getByText("No problem. It is off the list again.")).toBeVisible();
  expect(await drunk()).toBe(0);
});

test("the workout starts by itself when the mentor is asked", async ({ page }) => {
  await newPlayer(page);
  await page.goto("/play#mentor");
  await tell(page, "Start my workout");
  await expect(page).toHaveURL(/#train/);
  await expect(page.getByRole("button", { name: "Pause" })).toBeVisible();
});

test("the mentor offers a smaller step, and only a yes changes the plan", async ({ page }) => {
  await newPlayer(page);
  const real = await (await page.request.get("/api/v1/dashboard")).json();
  const offer = { key: "mission-1", text: "Shall I make today only 4 minutes?" };
  await page.route("**/api/v1/dashboard", (route) => route.fulfill({ json: { ...real, mentor: { ...real.mentor, offer } } }));
  let said: unknown;
  await page.route("**/api/v1/offer", (route) => {
    said = route.request().postDataJSON();
    return route.fulfill({ json: real });
  });
  await page.goto("/play#mentor");
  await expect(page.getByText(offer.text)).toBeVisible();
  await page.getByRole("button", { name: "Yes, make it smaller" }).click();
  await expect(page.getByText(offer.text)).toBeHidden();
  expect(said).toEqual({ key: "mission-1", yes: true });
});

test("the mentor hands a card over aloud, unless the sound is off", async ({ page }) => {
  const heard = voices(page);
  await newPlayer(page);
  const answer = await page.request.post("/api/v1/habits", { data: { category: "meditation", target: 5, times: 3 } });
  const { habits } = await answer.json();
  await page.request.put(`/api/v1/habits/${habits.today[0].id}/log`, { data: { day: habits.day, amount: 5 } });
  await page.reload();
  const reveal = page.getByRole("dialog", { name: "Achievement unlocked" });
  await expect(reveal.getByText("First Mission! This card is yours, and you earned it. On to the next one.")).toBeVisible();
  await expect.poll(() => heard.length).toBe(1);
  await reveal.getByRole("button", { name: "Turn sound off" }).click();
  await page.reload();
  await expect(reveal.getByRole("button", { name: "Turn sound on" })).toBeVisible();
  await page.waitForTimeout(2000);
  expect(heard.length).toBe(1);
});
