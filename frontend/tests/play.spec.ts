import { expect, type Page, test } from "@playwright/test";

async function newPlayer(page: Page, resolution = "", name = "Asha") {
  await page.goto("/start?world=naruto");
  await page.getByLabel("Nickname").fill(name);
  await page.getByRole("button", { name: "Next" }).click();
  await page.getByText("18 or over").click();
  await page.getByRole("button", { name: "Next" }).click();
  await page.getByLabel("What’s your 2027 resolution?").fill(resolution);
  await page.getByRole("button", { name: "Next" }).click();
  await page.locator("form .gold-key").click();
  await page.waitForURL("**/play/**");
}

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
  await skipToTheEnd(page);
  await expect(page.getByRole("heading", { name: "That was only a look around" })).toBeVisible();

  await page.getByRole("button", { name: "Train for real" }).click();
  await page.getByRole("button", { name: "Start", exact: true }).click();
  await page.getByRole("button", { name: "Pause" }).waitFor();
  for (let i = 0; i < 4; i++) await page.clock.fastForward(20_000);
  await skipToTheEnd(page);
  await page.getByRole("button", { name: "Just right" }).click();
  await expect(page.getByRole("heading", { name: "Mission done" })).toBeVisible();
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
